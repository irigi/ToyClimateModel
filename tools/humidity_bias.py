"""Step 2a of the owner decision of 2026-12-08: relative humidity (and q, T) of a run against
ERA5, NCEP/NCAR R1 and NCEP-DOE R2, by pressure level, latitude band and season. Diagnosis only.

    .venv/bin/python -I tools/humidity_bias.py out/<run> --out <dir> [--years 2 3] [--lon-stride 1] [--fig <png>]

Model: every snapshot of the chosen model years (default: year 2 to the end), T and q interpolated
in ln p from the σ levels to the 13 ERA5 pressure levels above the column's surface, then relative
humidity q / q_sat(T, p) under three saturation rules, averaged per calendar month (mean of the
instantaneous ratio, as the reanalysis monthly means are):
- `model`: the model's own curve, one saturation curve over liquid with fixed L (Thatcher &
  Jablonowski 2016, eq. 1; crates/toyclim-core/src/physics/condensation.rs), q_s = ε e_s / p;
- `water`: Tetens over water (IFS Cy41r2 Part IV eq. 7.5, Buck 1981 constants), q_s by eq. 7.4;
- `mixed`: the IFS mixed phase e_s = α e_w + (1 − α) e_i (eqs. 7.5, 7.6, 7.90; ice: Alduchov &
  Eskridge 1996 constants; α = ((T − 250.16)/(273.16 − 250.16))², 0 below 250.16 K, 1 above 273.16 K).

References (nearest grid point, months 1-12):
- ERA5 1990-2019 (WeatherBench 2 climatology, tools/era5_wb2.py): its own relative humidity,
  "calculated with respect to saturation over mixed phase" (ERA5 data documentation, Guideline 10),
  i.e. the `mixed` rule; and its T and q.
- NCEP R1 1991-2020 `rhum` (1000-300 hPa) and NCEP-DOE R2 `rhum` (1000-100 hPa) as stored; their
  saturation convention is not stated in the files and was not verified (see docs/progress.md).

Stratosphere (owner decision on question 25, 2026-12-08: ERA5 primary, 100-10 hPa first): when
`reference/derived/era5_wb2_strat_monthly.npz` exists (tools/era5_strat.py: 48-hour samples of 10
years, 70-10 hPa), its 70, 30, 20 and 10 hPa levels are added to the 13 climatology levels (50 hPa
stays the 1990-2019 climatology). ERA5 RH there is computed from its T and q with the mixed rule.
Temperature is also compared with NCEP/NCAR R1 and NCEP-DOE R2 1991-2020 (`air`, 1000-10 hPa, as
stored), reported beside ERA5.

Output: `humidity_bias.json` / `.txt` in --out: per season (ann, DJF, JJA), surface (all, land,
ocean), band and level the model's mean RH under each rule and the references' RH, plus
q_model / q_ERA5 − 1 and T_model − T_ERA5; the global precipitable water of the run's climatology
map against ERA5's total column water vapour.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402
import clear_sky_reference as cr  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
ERA5 = ROOT / "reference" / "derived" / "era5_wb2_monthly.npz"
ERA5_STRAT = ROOT / "reference" / "derived" / "era5_wb2_strat_monthly.npz"
EPS_IFS = 0.621981
T0, TICE = 273.16, 250.16


def es_tetens(t, ice):
    a3, a4 = (22.587, -0.7) if ice else (17.502, 32.19)
    return 611.21 * np.exp(a3 * (t - T0) / (t - a4))


def qsat_ifs(t, p, rule):
    """IFS Cy41r2 Part IV eqs. 7.4-7.6, 7.90; p [Pa]."""
    ew = es_tetens(t, False)
    if rule == "water":
        es = ew
    else:
        a = np.clip((t - TICE) / (T0 - TICE), 0.0, 1.0) ** 2
        es = a * ew + (1.0 - a) * es_tetens(t, True)
    es = np.minimum(es, 0.5 * p)
    return EPS_IFS * es / (p - (1.0 - EPS_IFS) * es)


def qsat_model(t, p, rd=287.04):
    """TJ16 eq. 1 with the model's water constants (condensation.rs)."""
    return rd / 461.5 * 610.78 / p * np.exp(-(2.5e6 / 461.5) * (1.0 / t - 1.0 / 273.16))


def interp_levels(p_col, x_col, p_target):
    """ln-p interpolation of (nlev, ncol) top-first columns to target pressures; NaN outside."""
    lp, lt = np.log(p_col), np.log(p_target)
    out = np.full((len(p_target), x_col.shape[1]), np.nan)
    for c in range(x_col.shape[1]):
        out[:, c] = np.interp(lt, lp[:, c], x_col[:, c], left=np.nan, right=np.nan)
    return out


def month_of(step, dt):
    return int(((step * dt) % ra.YEAR) / (ra.YEAR / 12.0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--years", type=int, nargs=2, help="first and last model year (1-based), inclusive")
    ap.add_argument("--lon-stride", type=int, default=1)
    ap.add_argument("--fig")
    a = ap.parse_args()
    run = ra.Run(a.run)
    steps = run.steps
    if a.years:
        lo, hi = (a.years[0] - 1) * ra.YEAR - 1.0, a.years[1] * ra.YEAR + 1.0
        steps = [s for s in steps if lo <= s * run.dt <= hi]
    e5 = dict(np.load(ERA5))
    if ERA5_STRAT.exists():
        st = np.load(ERA5_STRAT)
        add = [k for k, x in enumerate(st["level"]) if x not in e5["level"]]
        lev_all = np.concatenate([st["level"][add], e5["level"]]).astype(float)
        order = np.argsort(lev_all)
        e5["level"] = lev_all[order]
        for key in ("t", "q"):
            e5[key] = np.concatenate([st[key][:, add], e5[key]], axis=1)[:, order]
        p_add = (st["level"][add].astype(float) * 100.0)[None, :, None, None]
        rh_add = st["q"][:, add] / qsat_ifs(st["t"][:, add].astype(float), p_add, "mixed")
        e5["rh"] = np.concatenate([rh_add * (100.0 if e5["rh"].max() > 5 else 1.0), e5["rh"]], axis=1)[:, order]
    lev = e5["level"].astype(float)  # hPa, top first
    pt = lev * 100.0
    lons = list(range(0, len(run.lon), a.lon_stride))
    nlat, nlon, nl = len(run.lat), len(lons), len(lev)
    land = run.f("land", run.steps[-1]).astype(float)[:, lons] > 0.5
    rules = ["model", "water", "mixed"]
    acc = {k: np.zeros((12, nl, nlat, nlon)) for k in rules + ["q", "t"]}
    cnt = np.zeros((12, nl, nlat, nlon))
    sig = 0.5 * (run.half[1:] + run.half[:-1])
    for s in steps:
        mo = month_of(s, run.dt)
        t = run.f("t", s)[:, :, lons].astype(float)
        q = np.maximum(run.f("q", s)[:, :, lons].astype(float), 0.0)
        ps = run.f("ps", s)[:, lons].astype(float)
        pcol = sig[:, None, None] * ps[None]  # σ p_s at full levels (as the physics)
        sh = (len(sig), nlat * nlon)
        ti = interp_levels(pcol.reshape(sh), t.reshape(sh), pt).reshape(nl, nlat, nlon)
        qi = interp_levels(pcol.reshape(sh), q.reshape(sh), pt).reshape(nl, nlat, nlon)
        ok = np.isfinite(ti)
        pp = pt[:, None, None] * np.ones_like(ti)
        with np.errstate(invalid="ignore", over="ignore"):
            r = {"model": qi / qsat_model(ti, pp), "water": qi / qsat_ifs(ti, pp, "water"),
                 "mixed": qi / qsat_ifs(ti, pp, "mixed")}
        for k in rules:
            acc[k][mo][ok] += r[k][ok]
        acc["q"][mo][ok] += qi[ok]
        acc["t"][mo][ok] += ti[ok]
        cnt[mo][ok] += 1
    with np.errstate(invalid="ignore"):
        mod = {k: np.where(cnt > 0, v / np.maximum(cnt, 1), np.nan) for k, v in acc.items()}

    # references on the model columns (nearest point)
    la5, lo5 = e5["lat"].astype(float), e5["lon"].astype(float)
    r1, la1, lo1, lev1 = cr.load("ncep_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    r2, la2, lo2, lev2 = cr.load("ncep2_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    t1, la1t, lo1t, lev1t = cr.load("ncep_air_p", "air", "air.mon.ltm.1991-2020.nc")
    t2, la2t, lo2t, lev2t = cr.load("ncep2_air_p", "air", "air.mon.ltm.1991-2020.nc")
    t1, t2 = cr.kelvin(t1), cr.kelvin(t2)
    ref = {k: np.full((12, nl, nlat, nlon), np.nan)
           for k in ("era5_rh", "era5_q", "era5_t", "r1_rh", "r2_rh", "r1_t", "r2_t")}
    k1t = [int(np.where(np.isclose(lev1t, x))[0][0]) if np.isclose(lev1t, x).any() else -1 for x in lev]
    k2t = [int(np.where(np.isclose(lev2t, x))[0][0]) if np.isclose(lev2t, x).any() else -1 for x in lev]
    k1 = [int(np.where(np.isclose(lev1, x))[0][0]) if np.isclose(lev1, x).any() else -1 for x in lev]
    k2 = [int(np.where(np.isclose(lev2, x))[0][0]) if np.isclose(lev2, x).any() else -1 for x in lev]
    for j in range(nlat):
        for ii, i in enumerate(lons):
            j5, i5 = cr.nearest(la5, lo5, run.lat[j], run.lon[i])
            j1, i1 = cr.nearest(la1, lo1, run.lat[j], run.lon[i])
            j2, i2 = cr.nearest(la2, lo2, run.lat[j], run.lon[i])
            ref["era5_rh"][:, :, j, ii] = e5["rh"][:, :, j5, i5] / (100.0 if e5["rh"].max() > 5 else 1.0)
            ref["era5_q"][:, :, j, ii] = e5["q"][:, :, j5, i5]
            ref["era5_t"][:, :, j, ii] = e5["t"][:, :, j5, i5]
            j1t, i1t = cr.nearest(la1t, lo1t, run.lat[j], run.lon[i])
            j2t, i2t = cr.nearest(la2t, lo2t, run.lat[j], run.lon[i])
            for kk in range(nl):
                if k1t[kk] >= 0:
                    ref["r1_t"][:, kk, j, ii] = t1[:, k1t[kk], j1t, i1t]
                if k2t[kk] >= 0:
                    ref["r2_t"][:, kk, j, ii] = t2[:, k2t[kk], j2t, i2t]
                if k1[kk] >= 0:
                    ref["r1_rh"][:, kk, j, ii] = r1[:, k1[kk], j1, i1] / 100.0
                if k2[kk] >= 0:
                    ref["r2_rh"][:, kk, j, ii] = r2[:, k2[kk], j2, i2] / 100.0
    under = ~np.isfinite(mod["t"])
    for v in ref.values():
        v[under] = np.nan

    shape = (12, nl, nlat, nlon)
    w = np.broadcast_to(run.w[None, None, :, None], shape)
    latg = np.broadcast_to(run.lat[None, None, :, None], shape)
    landg = np.broadcast_to(land[None, None], shape)
    seasons = {"ann": list(range(12)), "DJF": [11, 0, 1], "JJA": [5, 6, 7]}

    def avg(x, sel):
        ok = sel & np.isfinite(x)
        return float((x * w)[ok].sum() / w[ok].sum()) if ok.any() else None

    def ratio(m, r, sel):
        ok = sel & np.isfinite(m) & np.isfinite(r)
        return float((m * w)[ok].sum() / (r * w)[ok].sum() - 1.0) if ok.any() else None

    res = {"run": str(a.run), "snapshots": len(steps), "levels_hpa": lev.tolist(),
           "bands": [b for b, _, _ in ra.BANDS], "by": {}}
    for sname, months in seasons.items():
        msk = np.zeros(shape, bool)
        msk[months] = True
        for surf, sm in (("all", np.ones(shape, bool)), ("land", landg), ("ocean", ~landg)):
            for bname, lo, hi in [("global", -91, 91)] + ra.BANDS:
                sel = msk & sm & (latg >= lo) & (latg < hi)
                rows = []
                for k, pl in enumerate(lev):
                    s = sel.copy()
                    s[:, :k] = False
                    s[:, k + 1:] = False
                    rows.append({"p": float(pl), **{f"rh_{r}": avg(mod[r], s) for r in rules},
                                 "rh_era5": avg(ref["era5_rh"], s), "rh_r1": avg(ref["r1_rh"], s),
                                 "rh_r2": avg(ref["r2_rh"], s), "q_era5": ratio(mod["q"], ref["era5_q"], s),
                                 "dT_era5": avg(mod["t"] - ref["era5_t"], s),
                                 "dT_r1": avg(mod["t"] - ref["r1_t"], s), "dT_r2": avg(mod["t"] - ref["r2_t"], s),
                                 "q_model": avg(mod["q"], s), "q_era5_abs": avg(ref["era5_q"], s)})
                res["by"][f"{sname}/{surf}/{bname}"] = rows
    clim = pathlib.Path(a.run) / "climatology" / "mean_pw.npy"
    gw = np.cos(np.radians(la5))[:, None] * np.ones((1, len(lo5)))
    res["pw"] = {"era5_tcwv_global": float((e5["tcwv"].mean(0) * gw).sum() / gw.sum())}
    if clim.exists():
        pw = np.load(clim)
        res["pw"]["model_global"] = float((pw.reshape(nlat, -1).mean(1) * run.w).sum() / run.w.sum())
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "humidity_bias.json").write_text(json.dumps(res, indent=1))

    lines = [f"{a.run}: {len(steps)} snapshots; RH in % (model under rules model / water / mixed; ERA5 mixed; "
             "R1, R2 as stored); q/ERA5 − 1; T − ERA5 / R1 / R2 [K]"]
    for key in ("ann/all", "DJF/all", "JJA/all"):
        for b in ["global"] + res["bands"]:
            lines.append(f"\n{key}/{b} | p | RH model | RH water | RH mixed | ERA5 | R1 | R2 | q/ERA5−1 | T−ERA5 | T−R1 | T−R2")
            for r in res["by"][f"{key}/{b}"]:
                f = lambda x, fm="{:.0f}", s=100: "" if x is None else fm.format(s * x)  # noqa: E731
                lines.append(f"{key}/{b} | {r['p']:.0f} | {f(r['rh_model'])} | {f(r['rh_water'])} | {f(r['rh_mixed'])} | "
                             f"{f(r['rh_era5'])} | {f(r['rh_r1'])} | {f(r['rh_r2'])} | {f(r['q_era5'], '{:+.0f}')} | "
                             f"{f(r['dT_era5'], '{:+.1f}', 1)} | {f(r['dT_r1'], '{:+.1f}', 1)} | "
                             f"{f(r['dT_r2'], '{:+.1f}', 1)}")
    lines.append(f"\nPW: {res['pw']}")
    (out / "humidity_bias.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:40]))

    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        zon = lambda x: np.nanmean(np.nanmean(x, axis=3), axis=0)  # noqa: E731
        fig, ax = plt.subplots(2, 3, figsize=(16, 8.5), sharex=True, sharey=True)
        panels = [(zon(mod["mixed"]), "model RH, mixed rule", "rh"), (zon(ref["era5_rh"]), "ERA5 RH (mixed)", "rh"),
                  (zon(mod["mixed"]) - zon(ref["era5_rh"]), "model (mixed) − ERA5", "d"),
                  (zon(mod["model"]) - zon(mod["mixed"]), "model's own rule − mixed rule (same state)", "d"),
                  (zon(mod["mixed"]) - zon(ref["r1_rh"]), "model (mixed) − R1 (as stored)", "d"),
                  (zon(mod["mixed"]) - zon(ref["r2_rh"]), "model (mixed) − R2 (as stored)", "d")]
        for x, (fld, title, kind) in zip(ax.flat, panels):
            if kind == "rh":
                cs = x.contourf(run.lat, lev, 100 * fld, levels=np.arange(0, 105, 10), cmap="YlGnBu")
            else:
                cs = x.contourf(run.lat, lev, 100 * fld, levels=np.arange(-40, 45, 5), cmap="BrBG", extend="both")
            fig.colorbar(cs, ax=x, label="% RH")
            x.set_title(title, fontsize=10)
            x.set_ylim(1000, 100)
            x.set_yscale("log")
            x.set_yticks([1000, 850, 700, 500, 300, 200, 100])
            x.set_yticklabels(["1000", "850", "700", "500", "300", "200", "100"])
        for x in ax[:, 0]:
            x.set_ylabel("p [hPa]")
        for x in ax[1]:
            x.set_xlabel("latitude [°]")
        fig.suptitle(f"Relative humidity, annual zonal mean: {pathlib.Path(a.run).name} ({len(steps)} snapshots) "
                     "against ERA5 1990–2019, NCEP R1 and R2 1991–2020")
        fig.tight_layout()
        fig.savefig(a.fig, dpi=100)


if __name__ == "__main__":
    main()
