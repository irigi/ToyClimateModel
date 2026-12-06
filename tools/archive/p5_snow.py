#!/usr/bin/env python3
"""P5 step 1b (owner decision of 2026-12-02): is the February NH snow-cover deficit too little
snow mass (too warm, too little snowfall) or the cover formula (S_c, `snow_cover_scale`)?
Report only; no run.

    .venv/bin/python -I tools/p5_snow.py out/<run> [--json out.json] [--png fig.png]

Model: the run's monthly climatology (`snw`, `tas`, `precip`, `ts`; climatology window) and its
orography. Cover f = S / (S + S_c), S_c = 15 kg m⁻², on the monthly-mean S, as the scorecard
counts it (`scorecard.earth_amip`).

References (regridded to the run's grid with `fetch_reference.to_fine` + `box_average`):
- cover: Rutgers NH snow cover (`reference/derived/t<T>/snc.npy`, the scorecard's reference);
- mass: NCEP/NCAR reanalysis 1 `weasd` (water equivalent of accumulated snow depth,
  kg m⁻²), long-term monthly means 1981–2010, downloaded 2026-12-03 from
  https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis.derived/surface_gauss/
  weasd.sfc.mon.ltm.1981-2010.nc (Kalnay et al. 1996; public domain). A reanalysis snow field
  (the R1 snow analysis is built from observed cover with an assumed depth): a crude
  reference for the mass, used only for its order of magnitude by region;
- 2 m temperature: NCEP/NCAR R1 (`tas.npy`), with the scorecard's 6.5 K/km correction to the
  reference orography; precipitation: GPCP (`pr.npy`).

Tests by region (NH land, February; precipitation November–February):
1. extent: model, Rutgers, and the model formula applied to the NCEP mass
   (Σ area · land · S_NCEP / (S_NCEP + S_c)): if the formula on the reference mass gives the
   Rutgers extent, the formula is not the cause;
2. mass: area-mean S, model and NCEP; the share of land where the model has S < 5 kg m⁻²
   while Rutgers has cover ≥ 0.5;
3. warmth and snowfall: February T2m bias against NCEP (lapse-corrected) and the NDJF
   precipitation ratio model / GPCP; snowfall itself is not saved, so the cold-season
   precipitation of cells below freezing is its stand-in.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fetch_reference as fr  # noqa: E402

SC = 15.0
REGIONS = [("NH land 30–90°N", 30, 90, None), ("30–40°N", 30, 40, None),
           ("40–50°N", 40, 50, None), ("50–60°N", 50, 60, None), ("60–70°N", 60, 70, None),
           ("70–90°N", 70, 90, None),
           ("N America 30–75°N", 30, 75, (190, 310)), ("Eurasia 30–75°N", 30, 75, (340, 190))]


def weasd(trunc):
    import netCDF4
    f = ROOT / "reference/raw/ncep_weasd/weasd.sfc.mon.ltm.1981-2010.nc"
    with netCDF4.Dataset(f) as d:
        v = d.variables["weasd"]
        v.set_auto_mask(False)
        a = np.asarray(v[:], float)
        fill = getattr(v, "missing_value", None)
        if fill is not None:
            a = np.where(np.isclose(a, fill), np.nan, a)
        a = np.where(np.abs(a) > 1e10, np.nan, a)
        lat, lon = np.asarray(d.variables["lat"][:]), np.asarray(d.variables["lon"][:])
    a = np.nan_to_num(a, nan=0.0)
    return fr.box_average(fr.to_fine(a, lat, lon), trunc)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--json")
    ap.add_argument("--png")
    a = ap.parse_args()
    run = ROOT / a.run
    meta = json.loads((run / "meta.json").read_text())
    trunc = meta["truncation"]
    latd = np.degrees(np.asarray(meta["grid"]["lat"]))
    lond = np.degrees(np.asarray(meta["grid"]["lon"]))
    nlon = len(lond)
    mu_edges = None  # noqa: F841
    import scorecard
    wts = scorecard.area_weights(np.radians(latd), nlon)
    area = wts * 4 * np.pi * meta["planet"]["radius"] ** 2
    ref = ROOT / "reference/derived" / f"t{trunc}"
    R = lambda k: np.load(ref / f"{k}.npy").astype(float)  # noqa: E731
    M = lambda k: np.load(run / "climatology" / f"monthly_{k}.npy").astype(float)  # noqa: E731
    land = R("land")
    snw, tas, pr = M("snw"), M("tas"), M("precip") * 86400
    snc = np.nan_to_num(R("snc"))
    tref, pref = R("tas"), R("pr")
    orog_f = sorted(run.glob("fields/orog_*.npy"))
    zmod = np.load(orog_f[0]).reshape(len(latd), nlon) if orog_f else R("orog")
    lapse = 0.0065 * (zmod - R("orog_tas_ref"))
    sn = weasd(trunc)
    fm = snw / (snw + SC)
    fn = sn / (sn + SC)
    LAT = np.broadcast_to(latd[:, None], land.shape)
    LON = np.broadcast_to(lond[None, :], land.shape)
    ndjf = [10, 11, 0, 1]
    out = {"run": a.run, "S_c": SC, "regions": {}}
    for name, lo, hi, lon in REGIONS:
        m = (LAT >= lo) & (LAT <= hi) & (land > 0)
        if lon is not None:
            l0, l1 = lon
            m &= ((LON >= l0) & (LON <= l1)) if l0 < l1 else ((LON >= l0) | (LON <= l1))
        wl = area * land * m
        r = {}
        for mo, tag in ((1, "Feb"), (0, "Jan"), (2, "Mar")):
            r[f"extent_model_{tag}"] = float(np.sum(wl * fm[mo]) / 1e12)
            r[f"extent_rutgers_{tag}"] = float(np.sum(area * m * snc[mo]) / 1e12)
            r[f"extent_formula_on_ncep_{tag}"] = float(np.sum(wl * fn[mo]) / 1e12)
            r[f"S_model_{tag}"] = float(np.sum(wl * snw[mo]) / np.sum(wl))
            r[f"S_ncep_{tag}"] = float(np.sum(wl * sn[mo]) / np.sum(wl))
        mo = 1
        covered = m & (snc[mo] >= 0.5)
        wc = area * land * covered
        r["rutgers_ge05_area"] = float(np.sum(wc) / 1e12)
        r["share_rutgers_ge05_with_S_model_lt5"] = float(
            np.sum(wc * (snw[mo] < 5)) / max(np.sum(wc), 1e-9))
        r["share_rutgers_ge05_with_S_ncep_lt5"] = float(
            np.sum(wc * (sn[mo] < 5)) / max(np.sum(wc), 1e-9))
        r["S_model_on_rutgers_ge05"] = float(np.sum(wc * snw[mo]) / max(np.sum(wc), 1e-9))
        r["S_ncep_on_rutgers_ge05"] = float(np.sum(wc * sn[mo]) / max(np.sum(wc), 1e-9))
        r["f_model_on_rutgers_ge05"] = float(np.sum(wc * fm[mo]) / max(np.sum(wc), 1e-9))
        r["snc_on_rutgers_ge05"] = float(np.sum(wc * snc[mo]) / max(np.sum(wc), 1e-9))
        d = tas[mo] + lapse - tref[mo]
        r["tas_bias_Feb_K"] = float(np.sum(wl * d) / np.sum(wl))
        r["tas_model_Feb_K"] = float(np.sum(wl * (tas[mo] + lapse)) / np.sum(wl))
        r["tas_ref_Feb_K"] = float(np.sum(wl * tref[mo]) / np.sum(wl))
        r["tas_bias_on_rutgers_ge05_K"] = float(np.sum(wc * d) / max(np.sum(wc), 1e-9))
        dj = np.mean([tas[k] + lapse - tref[k] for k in (11, 0, 1)], axis=0)
        r["tas_bias_DJF_K"] = float(np.sum(wl * dj) / np.sum(wl))
        pm = np.mean(pr[ndjf], axis=0)
        pg = np.mean(pref[ndjf], axis=0)
        r["precip_NDJF_model"] = float(np.sum(wl * pm) / np.sum(wl))
        r["precip_NDJF_gpcp"] = float(np.sum(wl * pg) / np.sum(wl))
        cold = np.mean(tas[ndjf], axis=0) < 273.15
        r["precip_NDJF_model_cold"] = float(np.sum(wl * cold * pm) / max(np.sum(wl * cold), 1e-9))
        r["precip_NDJF_gpcp_cold"] = float(np.sum(wl * cold * pg) / max(np.sum(wl * cold), 1e-9))
        r["land_area"] = float(np.sum(wl) / 1e12)
        out["regions"][name] = r
    # where the February deficit sits: model - Rutgers by latitude band
    print(f"{a.run}: S_c {SC} kg m⁻²; February unless named")
    hdr = ("region", "land Mkm²", "ext model / Rutgers / formula on NCEP S",
           "S model / NCEP", "on Rutgers ≥ 0.5: S model / NCEP, f model / snc",
           "share S<5 (model / NCEP)", "T2m bias Feb / DJF", "P NDJF model / GPCP (cold cells)")
    print(" | ".join(hdr))
    for name, r in out["regions"].items():
        print(f"{name} | {r['land_area']:.1f} | {r['extent_model_Feb']:.1f} / "
              f"{r['extent_rutgers_Feb']:.1f} / {r['extent_formula_on_ncep_Feb']:.1f} | "
              f"{r['S_model_Feb']:.1f} / {r['S_ncep_Feb']:.1f} | "
              f"{r['S_model_on_rutgers_ge05']:.1f} / {r['S_ncep_on_rutgers_ge05']:.1f}, "
              f"{r['f_model_on_rutgers_ge05']:.2f} / {r['snc_on_rutgers_ge05']:.2f} | "
              f"{r['share_rutgers_ge05_with_S_model_lt5']:.2f} / "
              f"{r['share_rutgers_ge05_with_S_ncep_lt5']:.2f} | "
              f"{r['tas_bias_Feb_K']:+.1f} / {r['tas_bias_DJF_K']:+.1f} | "
              f"{r['precip_NDJF_model']:.2f} / {r['precip_NDJF_gpcp']:.2f} "
              f"({r['precip_NDJF_model_cold']:.2f} / {r['precip_NDJF_gpcp_cold']:.2f})")
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        nh = latd > 20
        fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
        wl = area * land
        ext = lambda f: np.sum((wl * f)[nh], axis=1) / 1e12  # noqa: E731
        ax[0].plot(latd[nh], ext(fm[1]), label="model f(S)")
        ax[0].plot(latd[nh], np.sum((area * snc[1])[nh], axis=1) / 1e12, label="Rutgers")
        ax[0].plot(latd[nh], ext(fn[1]), "--", label="f(S_NCEP)")
        ax[0].set_title("February snow-covered area per row [Mkm²]")
        ax[0].set_xlabel("latitude")
        ax[0].legend()
        sm = lambda f: np.sum((wl * f)[nh], axis=1) / np.maximum(np.sum(wl[nh], axis=1), 1)  # noqa
        ax[1].semilogy(latd[nh], np.maximum(sm(snw[1]), 0.1), label="model S")
        ax[1].semilogy(latd[nh], np.maximum(sm(sn[1]), 0.1), label="NCEP R1 S")
        ax[1].set_title("February land-mean snow mass [kg m⁻²]")
        ax[1].set_xlabel("latitude")
        ax[1].legend()
        d = tas[1] + lapse - tref[1]
        ax[2].plot(latd[nh], sm(d), label="T2m bias Feb [K]")
        pm, pg = np.mean(pr[ndjf], axis=0), np.mean(pref[ndjf], axis=0)
        ax[2].plot(latd[nh], sm(pm) - sm(pg), label="P NDJF model − GPCP [mm/day]")
        ax[2].axhline(0, color="k", lw=0.5)
        ax[2].set_title("land, by row")
        ax[2].set_xlabel("latitude")
        ax[2].legend()
        fig.suptitle(f"{a.run}: February NH snow")
        fig.tight_layout()
        fig.savefig(ROOT / a.png, dpi=110)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
