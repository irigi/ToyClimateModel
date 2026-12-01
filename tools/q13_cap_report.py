"""Report table of the low-cloud thickness round (P4 question 13, owner decision after the v4
analysis, 2026-11-29, steps 3–4).

    .venv/bin/python -I tools/q13_cap_report.py <run> [<run> ...] --labels s1 a b ...
        [--lwp-json label=path ...] [--json out.json] [--fig out.png]

Per run (year-2 climatology, or the run's own climatology window):
- P4 criteria 1–2 (albedo, OLR, net TOA, SW / LW CRE), cover, the shape row (the test of
  `tools/scorecard.py` earth_energy, applied to the zonal-mean cover) and the energy closure;
- cover by band against CERES EBAF Ed4.1 and the band error (`tools/cre_bands.py`), the
  20°S–20°N net CRE (CERES −14.6 at T21 / −14.4 at T42), 32–57°N cover against CERES;
- winter low cover over the ocean, 40–60°N DJF and 40–60°S JJA, raw maximum-random cover of the
  levels with p > 680 hPa from the `cl` snapshots, against CALIPSO-GOCCP over the ocean
  (`tools/q13_v4.py`, `goccp_band`);
- grid-mean liquid water path by band against Cloud_cci (`tools/water_path.py`; runs without
  `cldwp` snapshots take the offline reconstruction from `--lwp-json label=<size json>`);
- global precipitation and the precipitation map correlation against GPCP, the annual Hadley
  cells by sign at σ 0.7, the winter near-surface ocean RH (`tools/bl_humidity.py`);
- the monsoon shift: JJA precipitation in the north-west Pacific box 10–30°N, 100–160°E (land
  and ocean, against GPCP), and the 10–30°N JJA band;
- the jets: 200 hPa zonal-mean wind maxima per hemisphere in DJF and JJA (`u200` monthly maps).
"""

import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bl_humidity  # noqa: E402
import cre_bands  # noqa: E402
import scorecard  # noqa: E402
import water_path as wp  # noqa: E402
from q13_step1 import SEAS, Run, gpcp, seasonal, wmean  # noqa: E402
from q13_v4 import goccp_band, low_cover  # noqa: E402

DAY = 86400.0


def shape_test(latd, z):
    """The shape row of P4 criterion 3 (as `scorecard.earth_energy`): a maximum within 15° of
    the equator; in 40–70° of each hemisphere a local maximum not on the band's poleward row;
    the 15–35° minimum below both. Returns (pass, notes)."""
    latd, z = np.asarray(latd), np.asarray(z)

    def band(lo, hi):
        return (np.abs(latd) >= lo) & (np.abs(latd) <= hi)

    eq = z[np.abs(latd) <= 15].max()
    ok_all, notes = True, []
    for hem, sgn in (("N", 1), ("S", -1)):
        h = sgn * latd > 0
        sub = z[h & band(15, 35)].min()
        st = h & band(40, 70)
        zs, ls = z[st], np.abs(latd[st])
        k = int(np.argmax(zs))
        local = ls[k] < ls.max() and zs[k] > zs[ls == ls.max()][0]
        ok = local and sub < eq and sub < zs[k]
        notes.append(f"{hem}: min {sub:.3f}, max {zs[k]:.3f} at {ls[k]:.1f}° (local {local}), "
                     f"ITCZ {eq:.3f}")
        ok_all = ok_all and ok
    return ok_all, notes


def winter_low(run):
    """Raw low cover (p > 680 hPa, maximum-random) over the ocean, 40–60°N DJF, 40–60°S JJA."""
    out = {}
    for name, lo, hi, s in (("40–60°N DJF", 40, 60, "DJF"), ("40–60°S JJA", -60, -40, "JJA")):
        rows = np.where((run.lat >= lo) & (run.lat <= hi))[0]
        acc, wsum = 0.0, 0.0
        for t, f in run.snaps("cl"):
            if t < run.year or run.month_of(t) not in SEAS[s]:
                continue
            st = int(f.stem.split("_")[-1])
            cl = np.load(f).astype(float).reshape(-1, run.nlat, run.nlon)
            ps = np.load(run.path / "fields" / f"ps_{st:06d}.npy").astype(float).reshape(
                run.nlat, run.nlon)
            for i in rows:
                oc = run.ocean[i]
                c = cl[:, i, oc]
                p = run.sigma[:, None] * ps[i, oc][None, :]
                lc = low_cover(c, p)
                acc += run.w[i] * float(np.sum(lc))
                wsum += run.w[i] * float(np.sum(oc))
        out[name] = acc / wsum
    return out


def jets(run):
    u = run.monthly("u200")
    res = {}
    for s in ("DJF", "JJA"):
        z = seasonal(u, s).mean(axis=1)
        for hem, sel in (("N", run.lat > 0), ("S", run.lat < 0)):
            k = int(np.argmax(np.where(sel, z, -1e9)))
            res[f"{s} {hem}"] = (float(z[k]), float(run.lat[k]))
    return res


def monsoon(run):
    P = run.monthly("precip") * DAY
    obs = gpcp(run)
    lon = run.lon
    box = ((run.lat >= 10) & (run.lat <= 30))[:, None] & ((lon >= 100) & (lon <= 160))[None, :]
    band = ((run.lat >= 10) & (run.lat <= 30))[:, None] & np.ones((1, run.nlon), bool)
    pj, oj = seasonal(P, "JJA"), seasonal(obs, "JJA")
    return {"nwp_land": wmean(pj, run.w, box & ~run.ocean),
            "nwp_ocean": wmean(pj, run.w, box & run.ocean),
            "nwp_land_gpcp": wmean(oj, run.w, box & ~run.ocean),
            "nwp_ocean_gpcp": wmean(oj, run.w, box & run.ocean),
            "band_10_30N": wmean(pj, run.w, band), "band_10_30N_gpcp": wmean(oj, run.w, band)}


def one(path, lwp_json=None):
    run = Run(path)
    meta, c, info, diag = scorecard.load(run.path)
    m = scorecard.world_metrics(run.path, meta, c, info, diag)
    scorecard.earth_energy(run.path, meta, c, info, diag, m)
    ee = m["earth_energy"]
    ok_shape, notes = shape_test(ee["lat"], ee["zonal_clt"])
    lat, z, trunc = cre_bands.zonal_run(run.path)
    b = cre_bands.bands(lat, z)
    cz = cre_bands.bands(lat, cre_bands.zonal_ceres(trunc, len(lat)))
    area = {n: np.sin(np.radians(hi)) - np.sin(np.radians(lo)) for n, lo, hi in cre_bands.BANDS[:-1]}
    e2 = sum(area[n] * ((b[n]["sw"] - cz[n]["sw"]) ** 2 + (b[n]["lw"] - cz[n]["lw"]) ** 2)
             for n in area)
    band_err = float(np.sqrt(e2 / (2 * sum(area.values()))))
    bh = bl_humidity.model(run.path)
    r = {
        "albedo": ee["planetary_albedo"], "olr": ee["olr_W_m2"], "net_toa": ee["net_toa_W_m2"],
        "sw_cre": ee["sw_cre_W_m2"], "lw_cre": ee["lw_cre_W_m2"], "cover": ee["total_cloud_cover"],
        "closure": m.get("energy_closure_atm_W_m2"),
        "crit12": (0.27 <= ee["planetary_albedo"] <= 0.33 and 228 <= ee["olr_W_m2"] <= 250
                   and abs(ee["net_toa_W_m2"]) <= 8 and -60 <= ee["sw_cre_W_m2"] <= -30
                   and 15 <= ee["lw_cre_W_m2"] <= 35),
        "shape": ok_shape, "shape_notes": notes, "zonal_clt": ee["zonal_clt"], "lat": ee["lat"],
        "bands": b, "ceres_bands": cz, "band_error": band_err,
        "trop_net_cre": b["20°S–20°N"]["net"],
        "cover_32_57N": bh["clt_online"]["32–57°N"], "ceres_32_57N": bh["ceres_clt"]["32–57°N"],
        "winter_low": winter_low(run),
        "precip": bh["global"]["precip"], "precip_corr": bh["precip_map_corr"],
        "hadley": bh["hadley_cells"]["ann"],
        "rh_winter": (bh["rh_low"]["DJF"]["40–60°N"], bh["rh_low"]["JJA"]["40–60°S"]),
        "rh_ocean": bh["global"]["rh_low_ocean"],
        "monsoon": monsoon(run), "jets": jets(run),
        "low_cover_annual": bh["low_cover"],
    }
    if (run.path / "fields").glob("cldwp_*.npy") and any((run.path / "fields").glob("cldwp_*.npy")):
        mw = wp.model(run.path)
        r["lwp"] = {n: wp.band_mean(mw["lat"], mw["lwp"], lo, hi) * 1e3 for n, lo, hi in wp.BANDS}
        r["iwp"] = {n: wp.band_mean(mw["lat"], mw["iwp"], lo, hi) * 1e3 for n, lo, hi in wp.BANDS}
        r["zonal_lwp"] = list(mw["lwp"] * 1e3)
    elif lwp_json:
        d = json.loads(pathlib.Path(lwp_json).read_text())["variants"]["all"]
        r["lwp"], r["iwp"], r["zonal_lwp"] = d["lwp"], d["iwp"], d["zonal_lwp"]
        r["lwp_note"] = "offline reconstruction (no cldwp snapshots)"
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--labels", nargs="+")
    ap.add_argument("--lwp-json", nargs="*", default=[])
    ap.add_argument("--json")
    ap.add_argument("--fig")
    a = ap.parse_args()
    labels = a.labels or [pathlib.Path(r).name for r in a.runs]
    lj = dict(x.split("=", 1) for x in a.lwp_json)
    rs = {l: one(ROOT / p, lj.get(l)) for l, p in zip(labels, a.runs)}
    run0 = Run(ROOT / a.runs[0])
    gl = {"N": goccp_band(40, 60, "DJF", ocean=True), "S": goccp_band(-60, -40, "JJA", ocean=True)}
    obs = wp.obs(ROOT / "reference/raw/cloud_cci")
    ok = np.isfinite(obs["lwp"])
    olwp = {n: wp.band_mean(obs["lat"][ok], obs["lwp"][ok], lo, hi) * 1e3 for n, lo, hi in wp.BANDS}
    oiwp = {n: wp.band_mean(obs["lat"][ok], obs["iwp"][ok], lo, hi) * 1e3 for n, lo, hi in wp.BANDS}
    ce = next(iter(rs.values()))["ceres_bands"]
    yn = lambda x: "yes" if x else "**no**"  # noqa: E731
    print("\n### Criteria 1–2, cover, shape, closure\n")
    print("| run | albedo | OLR | net TOA | SW / LW CRE | crit. 1–2 | cover | shape | closure |")
    print("|---" * 9 + "|")
    for l, r in rs.items():
        print(f"| {l} | {r['albedo']:.3f} | {r['olr']:.1f} | {r['net_toa']:+.2f} | "
              f"{r['sw_cre']:.1f} / {r['lw_cre']:.1f} | {yn(r['crit12'])} | {r['cover']:.3f} | "
              f"{yn(r['shape'])} | {r['closure']:.2f} |")
    print("\nShape notes: " + "; ".join(f"{l}: " + " / ".join(r["shape_notes"]) for l, r in rs.items()))
    print("\n### Cover by band against CERES, band error, tropical net CRE\n")
    bn = [b[0] for b in cre_bands.BANDS]
    print("| run | " + " | ".join(bn) + " | band error | 20°S–20°N net CRE | 32–57°N cover − CERES |")
    print("|---" * (len(bn) + 4) + "|")
    print("| CERES | " + " | ".join(f"{ce[b]['clt']:.3f}" for b in bn)
          + f" | — | {ce['20°S–20°N']['net']:.1f} | — |")
    for l, r in rs.items():
        print(f"| {l} | " + " | ".join(f"{r['bands'][b]['clt']:.3f}" for b in bn)
              + f" | {r['band_error']:.2f} | {r['trop_net_cre']:.1f} | "
              f"{r['cover_32_57N'] - r['ceres_32_57N']:+.3f} |")
    print(f"\n### Winter low cover (ocean) against GOCCP, water paths against Cloud_cci [g m⁻²]\n")
    lb = [b[0] for b in wp.BANDS]
    print("| run | low 40–60°N DJF (GOCCP {:.3f}) | low 40–60°S JJA ({:.3f}) | ".format(gl["N"], gl["S"])
          + " | ".join(f"LWP {b}" for b in lb) + " |")
    print("|---" * (len(lb) + 3) + "|")
    print("| Cloud_cci liquid (ice) | — | — | " + " | ".join(f"{olwp[b]:.1f} ({oiwp[b]:.1f})" for b in lb) + " |")
    for l, r in rs.items():
        cells = (" | ".join(f"{r['lwp'][b]:.1f} ({r['iwp'][b]:.1f}); ×{r['lwp'][b] / olwp[b]:.1f}"
                            for b in lb) if "lwp" in r else " | ".join("—" for _ in lb))
        print(f"| {l} | {r['winter_low']['40–60°N DJF']:.3f} | {r['winter_low']['40–60°S JJA']:.3f}"
              f" | {cells} |")
    print("\n### Precipitation, Hadley, RH, monsoon, jets\n")
    m0 = next(iter(rs.values()))["monsoon"]
    print(f"| run | P global (GPCP 2.69) | P corr | Hadley N / S (NCEP 6.24 / 8.16) | RH 40–60°N DJF / "
          f"S JJA (ICOADS 0.802 / 0.819) | RH ocean | NW Pacific JJA land / ocean (GPCP "
          f"{m0['nwp_land_gpcp']:.2f} / {m0['nwp_ocean_gpcp']:.2f}) | 10–30°N JJA (GPCP "
          f"{m0['band_10_30N_gpcp']:.2f}) | u200 max DJF N / S, JJA N / S [m/s at °] |")
    print("|---" * 9 + "|")
    for l, r in rs.items():
        mo, j = r["monsoon"], r["jets"]
        print(f"| {l} | {r['precip']:.2f} | {r['precip_corr']:.3f} | {r['hadley']['pos_1e10_kg_s']:.2f} / "
              f"{r['hadley']['neg_1e10_kg_s']:.2f} | {r['rh_winter'][0]:.3f} / {r['rh_winter'][1]:.3f} | "
              f"{r['rh_ocean']:.3f} | {mo['nwp_land']:.2f} / {mo['nwp_ocean']:.2f} | "
              f"{mo['band_10_30N']:.2f} | " + ", ".join(
                  f"{j[k][0]:.1f} at {j[k][1]:.0f}" for k in ("DJF N", "DJF S", "JJA N", "JJA S")) + " |")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rs, indent=1, default=float))
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
        lat0 = np.asarray(next(iter(rs.values()))["lat"])
        cz = cre_bands.zonal_ceres(run0.meta["truncation"], len(lat0))
        ax[0].plot(lat0, cz["clt"], "k", lw=2, label="CERES")
        ax[1].plot(lat0, cz["net"], "k", lw=2, label="CERES")
        ax[2].plot(obs["lat"][ok], obs["lwp"][ok] * 1e3, "k", lw=2, label="Cloud_cci liquid")
        for l, r in rs.items():
            la = np.asarray(r["lat"])
            ax[0].plot(la, r["zonal_clt"], label=l)
            lat_r, zr, _ = cre_bands.zonal_run(ROOT / a.runs[labels.index(l)])
            ax[1].plot(lat_r, zr["net"], label=l)
            if "zonal_lwp" in r:
                ax[2].plot(la, r["zonal_lwp"], label=l)
        ax[0].set(title="total cloud cover", xlabel="latitude")
        ax[1].set(title="net CRE [W m⁻²]", xlabel="latitude")
        ax[2].set(title="grid-mean liquid water path [g m⁻²]", xlabel="latitude")
        for x in ax:
            x.grid(alpha=0.3)
            x.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(a.fig, dpi=110)


if __name__ == "__main__":
    main()
