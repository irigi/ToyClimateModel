"""Offline clear-sky effect of the Earth aerosol option at the top and the surface, the scheme against RRTMG
(owner decision of 2026-12-09, ruling 4 and step 2). Diagnosis only; nothing is fitted here.

    .rrtmg/bin/python -I tools/aerosol_offline.py out/<run> --out <dir> [--snapshots 8] [--lon-stride 8]
        [--procs 2]

Columns: the clear-sky columns of `tools/heating_rates.py` (`build_columns`: snapshots of years 2 on,
every `--lon-stride`-th longitude, every latitude, the run's Sun, rebuilt surface albedo; Gaussian
weights, so the means are diurnal and seasonal means). The aerosol is the same everywhere: MACv2 global
annual means (`tools/macv2_aerosol.py`, Kinne 2019) with the profile d tau / d sigma ~ sigma^m, m 3.19.

- scheme: the run's `[radiation]` shortwave ozone knobs, without and with `aerosol_*` (the keys printed by
  `tools/macv2_aerosol.py`);
- RRTMG (climlab, CO2 400 ppm, APE ozone at the column latitude as `tools/radiation_attrib.py`): without
  aerosol and with the MACv2 global means in each of its 14 shortwave bands (`iaer` 10: tau, SSA, g per
  band and layer) and its 16 longwave bands (absorption optical depth tau (1 - SSA) per band; RRTMG's
  longwave does not scatter), on the same profile. Two shortwave variants: `held` (SSA and g held at their
  1.46 um values beyond 1.5 um, as the scheme's band values) and `files` (the file values, whose SSA at
  1.78-3.47 um is 0.02-0.37; see `tools/macv2_aerosol.py`).

Reported: area-weighted global means of the change (with - without) of the net shortwave at the top, the
OLR, the net at the top (SW net - OLR), the net shortwave at the surface and the surface LW down.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import heating_rates as hr  # noqa: E402
import macv2_aerosol as mac  # noqa: E402
import radiation_attrib as ra  # noqa: E402

AER = {"aerosol_tau": [0.1346, 0.0809], "aerosol_ssa": [0.9176, 0.9566], "aerosol_g": [0.7136, 0.6942],
       "aerosol_lw_tau": 0.0200, "aerosol_exp": 3.19}
MAC = pathlib.Path(__file__).resolve().parent.parent / "reference/raw/macv2/ssp_30bands"
# climlab's band order: shortwave 820-2600 (band 29) then 2600-3250 ... 38000-50000 cm-1; MACv2 centres [nm]
SW_NM = [8000, 3470, 2790, 2320, 2050, 1780, 1460, 1270, 1000, 700, 550, 400, 300, 230]
LW_NM = [90000, 30000, 18000, 15100, 13200, 11200, 9750, 8850, 7850, 7000, 6150, 5200, 4600, 4200, 4000, 3600]


def spectra():
    def get(pre, nm):
        return mac.gmean(MAC / f"gt_{pre}_{nm:05d}nm.nc")
    sw = np.array([get("t", nm) for nm in SW_NM])  # rows: aod, ssa, g
    lw = np.array([get("i", nm) for nm in LW_NM])
    held = sw.copy()
    beyond = np.array([nm > 1500 for nm in SW_NM])
    i146 = SW_NM.index(1460)
    held[beyond, 1] = sw[i146, 1]
    held[beyond, 2] = sw[i146, 2]
    return {"files": sw, "held": held}, lw[:, 0] * (1.0 - lw[:, 1])


SPEC, LW_ABS = None, None


def profile(ph, m):
    s = ph / ph[-1]
    return s[1:] ** (m + 1) - s[:-1] ** (m + 1)


def rrtmg(c):
    import climlab
    p = 0.5 * (c["ph"][1:] + c["ph"][:-1]) / 100.0
    o3 = ra.ozone_profile(c["lat"], p)
    w = profile(c["ph"], AER["aerosol_exp"])
    av, an = c["albedo"]
    out = {}
    for tag in ("none", "held", "files"):
        kw = {}
        if tag != "none":
            s = SPEC[tag]
            kw = {"iaer": 10, "tauaer": s[:, 0:1] * w[None, :], "ssaaer": s[:, 1:2] * np.ones_like(w)[None, :],
                  "asmaer": s[:, 2:3] * np.ones_like(w)[None, :]}
        if c["s0"] > 0.0:
            r = climlab.radiation.RRTMG_SW(state=ra._domain(c["ph"], c["t"], c["ts"]), specific_humidity=c["q"].copy(),
                                           insolation=c["s0"], coszen=c["mu0"], asdir=av, asdif=av, aldir=an,
                                           aldif=an, **kw)
            r.absorber_vmr["CO2"] = ra.CO2 * 1e-6
            r.absorber_vmr["O3"] = o3
            r.compute_diagnostics()
            net = np.asarray(r.diagnostics["SW_flux_net_clr"]).ravel()
            out[f"sw_toa_{tag}"], out[f"sw_sfc_{tag}"] = float(net[0]), float(net[-1])
        else:
            out[f"sw_toa_{tag}"] = out[f"sw_sfc_{tag}"] = 0.0
    for tag in ("none", "aer"):
        kw = {"tauaer": LW_ABS[:, None] * w[None, :]} if tag == "aer" else {}
        r = climlab.radiation.RRTMG_LW(state=ra._domain(c["ph"], c["t"], c["ts"]), specific_humidity=c["q"].copy(),
                                       **kw)
        r.absorber_vmr["CO2"] = ra.CO2 * 1e-6
        r.absorber_vmr["O3"] = o3
        r.compute_diagnostics()
        d = r.diagnostics
        out[f"olr_{tag}"] = float(np.asarray(d["OLRclr"]).ravel()[0])
        out[f"dn_{tag}"] = float(np.asarray(d["LW_flux_down_clr"]).ravel()[-1])
    return out


def scheme(cols, knobs):
    r = ra.toyclim(cols, knobs)
    return {"sw_toa": np.array([x["sw_net"][0] for x in r]), "sw_sfc": np.array([x["sw_net"][-1] for x in r]),
            "olr": np.array([x["olr"] for x in r]), "dn": np.array([x["lw_down_sfc"] for x in r])}


def main():
    global SPEC, LW_ABS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshots", type=int, default=8)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    SPEC, LW_ABS = spectra()
    run = ra.Run(a.run)
    cols, lat, w = hr.build_columns(run, a.snapshots, a.lon_stride)
    w = w / w.sum()
    print(f"{len(cols)} columns, {sum(c['s0'] > 0 for c in cols)} sunlit", flush=True)
    kn = ra.sw_knobs(run.meta)
    s0, s1 = scheme(cols, kn), scheme(cols, {**kn, **AER})
    R = ra._pool_map(rrtmg, cols, a.procs)
    R = {k: np.array([x[k] for x in R]) for k in R[0]}

    def gm(x):
        return float((w * x).sum())
    res = {"columns": len(cols), "aerosol": AER,
           "scheme": {"d_sw_toa": gm(s1["sw_toa"] - s0["sw_toa"]), "d_olr": gm(s1["olr"] - s0["olr"]),
                      "d_sw_sfc": gm(s1["sw_sfc"] - s0["sw_sfc"]), "d_dn_sfc": gm(s1["dn"] - s0["dn"])}}
    for tag in ("held", "files"):
        res[f"rrtmg_{tag}"] = {"d_sw_toa": gm(R[f"sw_toa_{tag}"] - R["sw_toa_none"]),
                               "d_olr": gm(R["olr_aer"] - R["olr_none"]),
                               "d_sw_sfc": gm(R[f"sw_sfc_{tag}"] - R["sw_sfc_none"]),
                               "d_dn_sfc": gm(R["dn_aer"] - R["dn_none"])}
    for v in res.values():
        if isinstance(v, dict) and "d_sw_toa" in v:
            v["d_net_toa"] = v["d_sw_toa"] - v["d_olr"]
    res["clear_sky_reference"] = {"sw_toa_rrtmg_none": gm(R["sw_toa_none"]), "olr_rrtmg_none": gm(R["olr_none"]),
                                  "sw_toa_scheme_none": gm(s0["sw_toa"]), "olr_scheme_none": gm(s0["olr"])}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "aerosol_offline.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
