#!/usr/bin/env python3
"""Attribution of the net TOA change once the vegetation is on (coordinator ruling 3 of 2026-12-20, PV T42 acceptance).
Analysis of saved output only; one thread; no run.

    .venv/bin/python -I tools/veg_toa_attrib.py --seg1 out/pv/t42_acc_s1 --veg out/pv/t42_veg_year5 \
        --gate /home/blue-whale/Projects/ToyClimateModel/out/q56/t42_gate_x81 [--fig out.png]

Periods (time means of the climatology, 6-hourly samples, annual mean = mean of the 12 calendar months):
- G: the gate run of x81 (vegetation off, fixed land: albedo 0.15 / 0.30, z0 0.1 m, bucket 150), years 2-6;
- M1: segment 1, days 0-1461 = half bare (days 0-730.5) and half vegetated (730.5-1461, the diagnosed start's fractions);
- V: a copy of segment 2's climatology after its first model year (days 1461-~1821, jump 1's fractions);
- B = 2 M1 - V: the bare years, **an estimate** that takes V for the vegetated half of segment 1 (the fractions differ:
  the diagnosed start also had Antarctica vegetated). The global net TOA of B and V is checked against the exact
  cumulative values of diagnostics.csv.
Terms: clear-sky SW = asr_cs, clear-sky LW = -olr_cs, SW CRE = asr - asr_cs, LW CRE = olr_cs - olr; contributions to the
global mean from land cells (land fraction > 0.5) and from the other cells; they add to the global change.
Land albedo: (1) the clear-sky TOA albedo 1 - asr_cs/rsdt of land cells (measured, includes the atmosphere); (2) the
surface albedo from the model's own formulas (surface/albedo.rs, surface/vegetation/cover.rs) evaluated on monthly means
of f, v, snow and T_s (an estimate: the formula is not linear in the snow).
Classes as tools/veg_compare.py (forest f >= 0.5; desert v < 0.2; else grass), on V's fractions.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import veg_compare as vc  # noqa: E402

# model knobs, transcribed from the code (file:line in the progress entry of 2026-12-20)
LAND = (0.15, 0.30)          # surface/albedo.rs:47
SNOW_DRY = (0.96, 0.68)      # surface/albedo.rs:48
SNOW_MELT = (0.10, 0.15)     # surface/albedo.rs (snow_melt), loss per K above T_melt - 1 K
SC_LAND = 8.8                # surface/albedo.rs:52, S/(S + 8.8)
TREE = (0.05, 0.23)          # surface/vegetation/mod.rs:145 (BATS)
GRASS = (0.10, 0.30)         # surface/vegetation/mod.rs:146 (BATS)
Z0_TREE, K_CANOPY = 1.0, 10.0  # surface/vegetation/mod.rs:147,153
RHO_SNOW = 330.0             # surface/mod.rs:184
T_MELT = 273.15


def vis_fraction(t=5772.0):
    c2 = 1.438776877e-2
    x = c2 / (0.7e-6 * t)
    s = 0.0
    for n in range(1, 200):
        s += np.exp(-n * x) / n * (x**3 + 3 * x * x / n + 6 * x / n**2 + 6 / n**3)
    return 15 / np.pi**4 * s


def clim(run, name):
    d = pathlib.Path(run) / "climatology"
    m = np.load(d / f"monthly_{name}.npy").astype(np.float64)
    if np.isfinite(m).all() and (np.abs(m).sum(axis=(1, 2)) > 0).all():
        return m.mean(axis=0), m
    return np.load(d / f"mean_{name}.npy").astype(np.float64), m


def surface_albedo(f, v, snow, ts, vf, band=None):
    """Broadband land albedo from the model's formulas (vegetation on), and the PV-off form (f = v = 0 is the same as
    PV-off: bare land blended with snow by S/(S + S_c))."""
    sg = snow / (snow + SC_LAND)
    d = snow / RHO_SNOW
    st = np.where(d > 0, d / (K_CANOPY * Z0_TREE + d), 0.0)
    melt = np.clip(ts - (T_MELT - 1.0), 0.0, 1.0)
    out = []
    for b in (0, 1):
        sn = SNOW_DRY[b] - SNOW_MELT[b] * melt
        a_t = TREE[b] * (1 - st) + sn * st
        a_g = GRASS[b] * (1 - sg) + sn * sg
        a_b = LAND[b] * (1 - sg) + sn * sg
        out.append(f * a_t + (v - f) * a_g + (1 - v) * a_b)
    if band is not None:
        return out[band]
    return vf * out[0] + (1 - vf) * out[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seg1", required=True)
    ap.add_argument("--veg", required=True)
    ap.add_argument("--gate", required=True)
    ap.add_argument("--trunc", type=int, default=42)
    ap.add_argument("--fig")
    ap.add_argument("--json")
    a = ap.parse_args()
    land = vc.last(a.seg1, "land")[0]
    nlat, nlon = land.shape
    wg = vc.gaussian_weights(nlat, nlon) / nlon / 2.0  # sums to 1
    L = land > 0.5
    names = ["asr", "asr_cs", "olr", "olr_cs", "rsdt", "clt", "evap", "precip", "ts", "tas", "mrso", "snw", "lhf"]
    per = {}
    for key, run in (("G", a.gate), ("M1", a.seg1), ("V", a.veg)):
        per[key] = {n: clim(run, n) for n in names}
    extra = {}
    for key, run in (("M1", a.seg1), ("V", a.veg)):
        extra[key] = {n: clim(run, n) for n in ("treefrac", "vegfrac", "mrsofc")}
    # B = 2 M1 - V
    per["B"] = {n: (2 * per["M1"][n][0] - per["V"][n][0], 2 * per["M1"][n][1] - per["V"][n][1]) for n in names}

    def terms(p):
        asr, asr_cs, olr, olr_cs = (p[n][0] for n in ("asr", "asr_cs", "olr", "olr_cs"))
        return {"net": asr - olr, "cs_sw": asr_cs, "cs_lw": -olr_cs, "cre_sw": asr - asr_cs, "cre_lw": olr_cs - olr}

    T = {k: terms(per[k]) for k in per}
    res = {}
    print("global means (W m-2): net TOA  G {:+.2f}  B(est) {:+.2f}  V {:+.2f}  M1 {:+.2f}".format(
        *[(T[k]["net"] * wg).sum() for k in ("G", "B", "V", "M1")]))
    for pair in (("V", "B"), ("V", "G"), ("B", "G")):
        x, y = pair
        print(f"\n{x} - {y}: contribution to the global mean (W m-2): land cells | other cells | total")
        res[f"{x}-{y}"] = {}
        for t in ("net", "cs_sw", "cs_lw", "cre_sw", "cre_lw"):
            d = (T[x][t] - T[y][t]) * wg
            res[f"{x}-{y}"][t] = [float(d[L].sum()), float(d[~L].sum()), float(d.sum())]
            print(f"  {t:7s} {d[L].sum():+7.3f} | {d[~L].sum():+7.3f} | {d.sum():+7.3f}")
    # land means (land fraction x area) of the hydrology and cloud
    wl = vc.gaussian_weights(nlat, nlon) * land
    lm = lambda x: float((x * wl).sum() / wl.sum())  # noqa: E731
    print("\nland means (area x land fraction):        G        B(est)   V")
    for n, s, u in (("evap", 86400, "mm/day"), ("precip", 86400, "mm/day"), ("lhf", 1, "W m-2"), ("mrso", 1, "kg m-2"),
                    ("clt", 100, "%"), ("tas", 1, "K"), ("snw", 1, "kg m-2")):
        g, b, v = (lm(per[k][n][0]) * s for k in ("G", "B", "V"))
        print(f"  {n:7s} {u:7s} {g:9.3f} {b:9.3f} {v:9.3f}")
        res[f"land_{n}"] = [g, b, v]
    cap_v = lm(extra["V"]["mrsofc"][0])
    print(f"  bucket capacity: G 150 (fixed), B 100 (bare), V {cap_v:.1f} kg m-2")
    # albedo by class
    f = extra["V"]["treefrac"][1]
    v = extra["V"]["vegfrac"][1]
    fa, va = f.mean(axis=0), v.mean(axis=0)
    cls = np.where(land > 0, vc.classify(fa, va), 0)
    ref = np.load(vc.ROOT / "reference" / "derived" / f"t{a.trunc}" / "potveg_class.npy")
    cls = np.where(ref > 0, cls, 0)  # permanent ice and polar desert left out, as in the score
    vf = vis_fraction()
    seasons = {"annual": list(range(12)), "DJF": [11, 0, 1], "JJA": [5, 6, 7]}
    print(f"\nland albedo by class of V (visible fraction {vf:.3f}); NH cells for DJF/JJA, |lat| > 0 annual; "
          "clear-sky TOA albedo 1 - asr_cs/rsdt (measured) and model-formula surface albedo (estimate)")
    lat = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(nlat)[0][::-1]))[:, None] * np.ones((1, nlon))
    res["albedo"] = {}
    for key in ("G", "V"):
        asr_cs_m, rsdt_m = per[key]["asr_cs"][1], per[key]["rsdt"][1]
        snw_m, ts_m = per[key]["snw"][1], per[key]["ts"][1]
        for s, months in seasons.items():
            sel_lat = (lat > 20) if s != "annual" else (np.abs(lat) < 70)
            rs = rsdt_m[months].sum(axis=0)
            toa = np.where(rs > 0, 1 - asr_cs_m[months].sum(axis=0) / np.where(rs > 0, rs, 1), np.nan)
            toa = np.where(np.isfinite(toa), toa, 0.0)
            ok = rs > 0
            if key == "V":
                sa = np.mean([surface_albedo(f[m], v[m], snw_m[m], ts_m[m], vf) for m in months], axis=0)
            else:
                sa = np.mean([surface_albedo(0 * f[m], 0 * v[m], snw_m[m], ts_m[m], vf) for m in months], axis=0)
            for i, n in enumerate(vc.NAMES):
                sel = (cls == i + 1) & L & sel_lat & ok
                if wl[sel].sum() == 0:
                    continue
                w = wl * sel
                r = [float((toa * w).sum() / w.sum()), float((sa * w).sum() / w.sum())]
                res["albedo"][f"{key}_{s}_{n}"] = r
                print(f"  {key} {s:6s} {n:6s}: clear-sky TOA {r[0]:.3f}  surface (formula) {r[1]:.3f}")
    # snow-covered forest in the visible band (compare Moody et al. 2007: 0.47 um white-sky albedo with snow,
    # evergreen needleleaf 0.36, mixed forest 0.39; snow-free winter evergreen needleleaf 0.03)
    for key in ("G", "V"):
        snw_m, ts_m = per[key]["snw"][1], per[key]["ts"][1]
        vals, wts, cov = [], [], []
        for m in (11, 0, 1):
            ff, vv = (f[m], v[m]) if key == "V" else (0 * f[m], 0 * v[m])
            sa = surface_albedo(ff, vv, snw_m[m], ts_m[m], vf, band=0)
            sel = (cls == 1) & L & (lat > 20) & (snw_m[m] > 10.0)
            vals.append((sa * wl * sel).sum())
            wts.append((wl * sel).sum())
        r = float(sum(vals) / sum(wts))
        res["albedo"][f"{key}_DJF_forest_snow_visible"] = r
        print(f"  {key} DJF forest cells with snow > 10 kg m-2, visible band (formula): {r:.3f}")
    # where the clear-sky SW change sits (latitude bands, contribution to the global mean)
    for x, y in (("V", "G"), ("V", "B")):
        d = (T[x]["cs_sw"] - T[y]["cs_sw"]) * wg
        parts = []
        for lo, hi in ((-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90)):
            b = (lat >= lo) & (lat < hi)
            parts.append(f"{lo:+d}..{hi:+d} land {d[b & L].sum():+.2f} other {d[b & ~L].sum():+.2f}")
        print(f"  cs_sw {x}-{y} by band: " + "; ".join(parts))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(2, 2, figsize=(14, 7), constrained_layout=True)
        roll = lambda x: np.roll(x, nlon // 2, axis=1)  # noqa: E731
        for ax, (x, y, t) in zip(axs.flat, [("V", "B", "cs_sw"), ("V", "B", "net"), ("V", "G", "cs_sw"),
                                            ("V", "G", "net")]):
            d = T[x][t] - T[y][t]
            im = ax.imshow(roll(d), cmap="RdBu_r", vmin=-30, vmax=30, extent=[-180, 180, -90, 90], aspect="auto")
            ax.contour(np.linspace(-180, 180, nlon), lat[:, 0], roll(land), levels=[0.5], colors="k", linewidths=0.5)
            ax.set_title(f"{t} {x} - {y}: global {(d * wg).sum():+.2f} W m-2")
        fig.colorbar(im, ax=axs, shrink=0.6, label="W m-2")
        fig.suptitle("PV T42: TOA change with vegetation (B = bare years estimated as 2 M1 - V; G = gate, vegetation off)")
        fig.savefig(a.fig, dpi=90)


if __name__ == "__main__":
    main()
