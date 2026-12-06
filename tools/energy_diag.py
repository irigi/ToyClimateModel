#!/usr/bin/env python3
"""Energy-balance diagnosis of an Earth AMIP run against CERES EBAF (owner decision of
2026-12-05, step 3a).

    python tools/energy_diag.py out/<run> [--ocean-ref W_M2 --ocean-ref-src TEXT] [--json out.json]

Model: the online climatology's annual means `mean_{rsdt,asr,asr_cs,olr,olr_cs}.npy` (and
`mean_surface_heat.npy` if present). CERES EBAF Ed4.1 (2001-2020, `reference/derived/t<N>/
{rsdt,rsut,rsutcs,rlut,rlutcs}_ceres.npy`, monthly, averaged over the 12 months; written by
tools/fetch_reference.py at the run's truncation). Net TOA N = S - R - OLR with S the
insolation and R the reflected SW. The difference model - CERES is split exactly into

    dN = dS (1 - a_m)  +  S_c (a_cs,c - a_cs,m)  +  S_c [(a_cs,m - a_m) - (a_cs,c - a_c)]
         -  dOLR_cs  +  dCRE_LW

per cell, a = R/S the albedo (insolation, sampling included; clear-sky SW reflection; SW cloud
effect; clear-sky OLR; LW cloud effect, CRE_LW = OLR_cs - OLR). The albedo form keeps the
diurnal aliasing of the 6-hourly climatology samples (fixed UTC hours) out of the cloud and
clear-sky terms. Clear-sky SW = dS - dR_cs, clear-sky LW = -dOLR_cs,
cloud = dCRE_SW + dCRE_LW. Printed globally, for the seven latitude bands of tools/cre_bands.py
(contribution to the global mean and band mean) and for ocean vs land (land fraction of
reference/derived/t<N>/land.npy > 0.5).

Closure: the parts sum to dN by construction on the maps; the check that matters is the maps'
model N against the run's net TOA from the time integral `cum_toa_net` of diagnostics.csv over
the climatology window (every step vs the climatology samples). Reported as `closure`.

Surface: the ocean-area mean of `surface_heat` (net energy flux into the surface, last physics
step, sampled with the climatology) over cells with land fraction < 0.5, against a published
estimate given with --ocean-ref.
"""
import argparse
import csv
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANDS = [("90-65S", -90, -65), ("65-40S", -65, -40), ("40-20S", -40, -20), ("20S-20N", -20, 20),
         ("20-40N", 20, 40), ("40-65N", 40, 65), ("65-90N", 65, 90)]
PARTS = ["insolation", "clear_sw_refl", "cre_sw", "clear_olr", "cre_lw"]


def weights(nlat, nlon):
    _, w = np.polynomial.legendre.leggauss(nlat)
    return np.repeat(w[::-1][:, None], nlon, 1) / nlon / 2.0  # sums to 1


def fields_model(c):
    m = {k: np.load(c / f"mean_{k}.npy") for k in ["rsdt", "asr", "asr_cs", "olr", "olr_cs"]}
    s = m["rsdt"]
    return {"S": s, "R": s - m["asr"], "Rcs": s - m["asr_cs"], "OLR": m["olr"], "OLRcs": m["olr_cs"]}


def fields_ceres(t):
    d = ROOT / f"reference/derived/t{t}"
    g = {k: np.load(d / f"{k}_ceres.npy").mean(axis=0) for k in ["rsdt", "rsut", "rsutcs", "rlut", "rlutcs"]}
    return {"S": g["rsdt"], "R": g["rsut"], "Rcs": g["rsutcs"], "OLR": g["rlut"], "OLRcs": g["rlutcs"]}


def parts(m, o):
    """Exact split per cell. SW in albedo form (alpha = R/S): with the model's insolation sampled
    at fixed UTC hours (climatology every 6 h) the diurnal cycle aliases by longitude; this form
    puts all of it into the insolation term, d(ASR) = dS (1 - alpha_m) + S_c (alpha_c - alpha_m),
    and splits the albedo change into clear sky and clouds."""
    sm, sc = m["S"], o["S"]
    with np.errstate(invalid="ignore", divide="ignore"):
        am, acsm = np.where(sm > 0, m["R"] / sm, 0.0), np.where(sm > 0, m["Rcs"] / sm, 0.0)
        ac, acsc = np.where(sc > 0, o["R"] / sc, 0.0), np.where(sc > 0, o["Rcs"] / sc, 0.0)
    p = {"insolation": (sm - sc) * (1.0 - am),
         "clear_sw_refl": sc * (acsc - acsm),
         "cre_sw": sc * ((acsm - am) - (acsc - ac)),
         "clear_olr": -(m["OLRcs"] - o["OLRcs"]), "cre_lw": (m["OLRcs"] - m["OLR"]) - (o["OLRcs"] - o["OLR"])}
    p["dN"] = (sm - m["R"] - m["OLR"]) - (sc - o["R"] - o["OLR"])
    # polar-night cells where one side has S = 0: the identity still holds with alpha = 0
    return p


def mean(x, w, sel=None):
    if sel is None:
        return float((x * w).sum())
    return float((x * w)[sel].sum() / w[sel].sum())


def toa_rate(run, start_s):
    with open(run / "diagnostics.csv") as fh:
        rows = [r for r in csv.DictReader(fh)]
    t = np.array([float(r["time_s"]) for r in rows])
    c = np.array([float(r["cum_toa_net"]) for r in rows])
    i0 = int(np.searchsorted(t, start_s))
    area = 4 * np.pi * 6.371e6 ** 2
    return float((c[-1] - c[i0]) / (t[-1] - t[i0]) / area), float(t[i0]), float(t[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=pathlib.Path)
    ap.add_argument("--ocean-ref", type=float)
    ap.add_argument("--ocean-ref-src", default="")
    ap.add_argument("--json")
    a = ap.parse_args()
    meta = json.loads((a.run / "meta.json").read_text())
    t = meta["truncation"]
    c = a.run / "climatology"
    m, o = fields_model(c), fields_ceres(t)
    nlat, nlon = m["S"].shape
    w = weights(nlat, nlon)
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    lat2 = np.repeat(lat[:, None], nlon, 1)
    land = np.load(ROOT / f"reference/derived/t{t}/land.npy") > 0.5
    p = parts(m, o)
    out = {"run": str(a.run), "truncation": t}
    nm = mean(m["S"] - m["R"] - m["OLR"], w)
    nc = mean(o["S"] - o["R"] - o["OLR"], w)
    out["N_model_maps"], out["N_ceres"] = nm, nc
    out["global"] = {k: mean(p[k], w) for k in PARTS + ["dN"]}
    out["global"]["sum_parts"] = sum(out["global"][k] for k in PARTS)
    # closure against the step-by-step time integral over the climatology window
    cfg = meta.get("config", {})
    start = cfg.get("climatology", {}).get("start")
    try:
        # the config echo stores durations in seconds; a case file may say "<n>day"
        s0 = (float(start[:-3]) * 86400.0 if isinstance(start, str) and start.endswith("day")
              else float(start or 0.0))
        rate, t0, t1 = toa_rate(a.run, s0)
        out["N_model_diag"], out["diag_window_days"] = rate, [t0 / 86400, t1 / 86400]
        out["closure"] = {"maps_vs_diag": nm - rate,
                          "parts_vs_diag_minus_ceres": out["global"]["sum_parts"] - (rate - nc)}
    except (KeyError, FileNotFoundError, ValueError) as e:
        out["closure"] = {"error": str(e)}
    out["bands"] = {}
    for name, lo, hi in BANDS:
        sel = (lat2 >= lo) & (lat2 < hi)
        out["bands"][name] = {
            "area": float(w[sel].sum()),
            "contrib": {k: float((p[k] * w)[sel].sum()) for k in PARTS + ["dN"]},
            "mean": {k: mean(p[k], w, sel) for k in PARTS + ["dN"]},
        }
    out["surface_type"] = {}
    for name, sel in [("ocean", ~land), ("land", land)]:
        out["surface_type"][name] = {
            "area": float(w[sel].sum()),
            "contrib": {k: float((p[k] * w)[sel].sum()) for k in PARTS + ["dN"]},
            "mean": {k: mean(p[k], w, sel) for k in PARTS + ["dN"]},
        }
    if (c / "mean_surface_heat.npy").exists():
        sh = np.load(c / "mean_surface_heat.npy")
        out["ocean_surface_net"] = mean(sh, w, ~land)
        out["global_surface_net"] = mean(sh, w)
        out["ocean_surface_net_bands"] = {n: mean(sh, w, ~land & (lat2 >= lo) & (lat2 < hi))
                                          for n, lo, hi in BANDS}
        if a.ocean_ref is not None:
            out["ocean_ref"] = {"value": a.ocean_ref, "source": a.ocean_ref_src,
                                "diff": out["ocean_surface_net"] - a.ocean_ref}

    g = out["global"]
    print(f"run {a.run} (T{t}); net TOA: model maps {nm:+.2f}, CERES {nc:+.2f}, difference {g['dN']:+.2f} W/m2")
    if "N_model_diag" in out:
        cl = out["closure"]
        print(f"  model net TOA from cum_toa_net, days {out['diag_window_days'][0]:.0f}-{out['diag_window_days'][1]:.0f}: "
              f"{out['N_model_diag']:+.2f}; maps - diag {cl['maps_vs_diag']:+.3f}; "
              f"parts - (diag - CERES) {cl['parts_vs_diag_minus_ceres']:+.3f} (limit 0.5)")
    print("| region | area | insolation | clear-sky SW refl. | SW CRE | clear-sky OLR | LW CRE | dN |")
    print("|---|---|---|---|---|---|---|---|")
    print("| global | 1.000 | " + " | ".join(f"{g[k]:+.2f}" for k in PARTS + ["dN"]) + " |")
    for grp in ["bands", "surface_type"]:
        for n, r in out[grp].items():
            print(f"| {n} (contribution) | {r['area']:.3f} | " + " | ".join(f"{r['contrib'][k]:+.2f}" for k in PARTS + ["dN"]) + " |")
    print("band and surface means (W/m2 of the region):")
    for grp in ["bands", "surface_type"]:
        for n, r in out[grp].items():
            print(f"| {n} (mean) | {r['area']:.3f} | " + " | ".join(f"{r['mean'][k]:+.2f}" for k in PARTS + ["dN"]) + " |")
    if "ocean_surface_net" in out:
        s = f"surface net into the ocean (ocean-area mean): {out['ocean_surface_net']:+.2f} W/m2; global surface net {out['global_surface_net']:+.2f}"
        if "ocean_ref" in out:
            s += f"; published {a.ocean_ref:+.2f} ({a.ocean_ref_src}), diff {out['ocean_ref']['diff']:+.2f}"
        print(s)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
