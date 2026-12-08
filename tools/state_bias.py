"""Step 3e of the owner decision of 2026-12-07: where the model's excess moisture and cold bias sit
(levels, regions, seasons) against the two reanalyses of step 1b. Diagnosis only.

    .rrtmg/bin/python -I tools/state_bias.py out/<run> --ref-cache <dir>/model_monthly.npz --out <dir> [--fig <png>]

Model: monthly means of the run's snapshots of years 2 on (the cache written by
`tools/clear_sky_reference.py`, every 8th longitude, all latitudes), interpolated in ln p from its
σ levels to the reanalysis pressure levels above its own surface. References: NCEP/NCAR R1 1991–2020
monthly long-term means (T 1000–10 hPa, q 1000–300 hPa) and NCEP-DOE R2 1991–2020 (T 1000–10 hPa; q
from RH·q_sat over ice below 0 °C, 1000–100 hPa, the rule chosen in step 1b), nearest grid point.
Output: annual and seasonal (DJF, JJA) biases per level and latitude band, land and ocean apart:
T (model − ref) [K] and q as model / ref − 1; precipitable water 1000–300 hPa; a cross-section figure.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402
import clear_sky_reference as cr  # noqa: E402


def interp_to(p_model, x_model, p_target):
    """ln-p interpolation of a top-first column to target levels; NaN below the lowest model level."""
    lp = np.log(p_model)
    out = np.interp(np.log(p_target), lp, x_model, left=np.nan, right=np.nan)
    out[p_target > p_model[-1]] = np.nan
    out[p_target < p_model[0]] = np.nan
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--ref-cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fig")
    ap.add_argument("--lon-stride", type=int, default=8)
    a = ap.parse_args()
    run = ra.Run(a.run)
    z = np.load(a.ref_cache)
    m = {k: z[k] for k in ("t", "q", "ps", "ts")}
    lons = list(range(0, len(run.lon), a.lon_stride))
    land = run.f("land", run.steps[-1]).astype(float)[:, lons] > 0.5

    t1, la1, lo1, lev = cr.load("ncep_air_p", "air", "air.mon.ltm.1991-2020.nc")
    q1, _, _, lev_q1 = cr.load("ncep_shum_p", "shum", "shum.mon.ltm.1991-2020.nc")
    t2, _, _, lev2 = cr.load("ncep2_air_p", "air", "air.mon.ltm.1991-2020.nc")
    rh2, _, _, lev_rh2 = cr.load("ncep2_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    t1, q1, t2 = cr.kelvin(t1), cr.kgkg(q1), cr.kelvin(t2)
    assert np.allclose(lev, lev2)
    nq1 = len(lev_q1)
    q2 = rh2 / 100.0 * cr.qsat(t2[:, :len(lev_rh2)], lev_rh2[None, :, None, None], True)
    nq2 = int((lev_rh2 >= 100.0).sum())

    nm, nlat, nlon, nl = 12, len(run.lat), len(lons), len(lev)
    shape = (nm, nl, nlat, nlon)
    mt, mq, r1t, r1q, r2t, r2q = (np.full(shape, np.nan) for _ in range(6))
    for mo in range(nm):
        for j in range(nlat):
            for ii, i in enumerate(lons):
                jn, inn = cr.nearest(la1, lo1, run.lat[j], run.lon[i])
                ph = run.half * m["ps"][mo, 0, j, ii]
                p = 0.5 * (ph[1:] + ph[:-1]) / 100.0
                mt[mo, :, j, ii] = interp_to(p, m["t"][mo, :, j, ii], lev)
                mq[mo, :, j, ii] = interp_to(p, np.maximum(m["q"][mo, :, j, ii], 0.0), lev)
                r1t[mo, :, j, ii] = t1[mo, :, jn, inn]
                r1q[mo, :nq1, j, ii] = q1[mo, :, jn, inn]
                r2t[mo, :, j, ii] = t2[mo, :, jn, inn]
                r2q[mo, :nq2, j, ii] = q2[mo, :nq2, jn, inn]
    under = np.isnan(mt)
    for x in (r1t, r1q, r2t, r2q):
        x[under] = np.nan

    w = np.broadcast_to(run.w[None, None, :, None], shape)
    latg = np.broadcast_to(run.lat[None, None, :, None], shape)
    landg = np.broadcast_to(land[None, None], shape)
    seasons = {"ann": list(range(12)), "DJF": [11, 0, 1], "JJA": [5, 6, 7]}

    def avg(x, sel):
        ok = sel & np.isfinite(x)
        return float((x * w)[ok].sum() / w[ok].sum()) if ok.any() else float("nan")

    def ratio(mod, ref, sel):
        ok = sel & np.isfinite(mod) & np.isfinite(ref)
        return float((mod * w)[ok].sum() / (ref * w)[ok].sum() - 1.0) if ok.any() else float("nan")

    res = {"levels_hpa": lev.tolist(), "bands": [b for b, _, _ in ra.BANDS], "by": {}}
    for sname, months in seasons.items():
        msk = np.zeros(shape, bool)
        msk[months] = True
        for surf, sm in (("all", np.ones(shape, bool)), ("land", landg), ("ocean", ~landg)):
            for bname, lo, hi in [("global", -91, 91)] + ra.BANDS:
                sel = msk & sm & (latg >= lo) & (latg < hi)
                rows = []
                for k, pl in enumerate(lev):
                    sk = np.zeros(shape, bool)
                    sk[:, k] = True
                    s = sel & sk
                    rows.append({"p": float(pl), "dT_r1": avg(mt - r1t, s), "dT_r2": avg(mt - r2t, s),
                                 "q_r1": ratio(mq, r1q, s), "q_r2": ratio(mq, r2q, s)})
                res["by"][f"{sname}/{surf}/{bname}"] = rows
    # precipitable water 1000-300 hPa (on the R1 q levels, trapezoid in p) [kg m-2]
    pq = lev[:nq1] * 100.0

    def pw(q):
        qq = np.nan_to_num(q[:, :nq1])
        return -np.trapezoid(qq, pq, axis=1) / 9.80665
    pw_m, pw_1, pw_2 = pw(np.where(np.isfinite(r1q), mq, np.nan)), pw(r1q), pw(np.where(np.isfinite(r1q), r2q, np.nan))
    w3 = np.broadcast_to(run.w[None, :, None], pw_m.shape)
    lat3 = np.broadcast_to(run.lat[None, :, None], pw_m.shape)
    land3 = np.broadcast_to(land[None], pw_m.shape)
    res["pw"] = {}
    for sname, months in seasons.items():
        for bname, lo, hi in [("global", -91, 91)] + ra.BANDS:
            for surf, sm in (("all", np.ones(pw_m.shape, bool)), ("land", land3), ("ocean", ~land3)):
                s = np.zeros(pw_m.shape, bool)
                s[months] = True
                s &= sm & (lat3 >= lo) & (lat3 < hi)
                f = lambda x: float((x * w3)[s].sum() / w3[s].sum())  # noqa: E731
                res["pw"][f"{sname}/{surf}/{bname}"] = {"model": f(pw_m), "r1": f(pw_1), "r2": f(pw_2)}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "state_bias.json").write_text(json.dumps(res, indent=1))

    lines = ["Annual, all surfaces: T bias model − R1 / model − R2 [K] and q model/ref − 1 [%] by level and band"]
    for key, fmt in [("dT_r1", "{:+.1f}"), ("dT_r2", "{:+.1f}"), ("q_r1", "{:+.0%}"), ("q_r2", "{:+.0%}")]:
        lines.append(f"\n{key} | p [hPa] | global | " + " | ".join(res["bands"]))
        for k, pl in enumerate(lev):
            vals = [res["by"][f"ann/all/{b}"][k][key] for b in ["global"] + res["bands"]]
            if all(np.isnan(vals)):
                continue
            lines.append(f"{key} | {pl:.0f} | " + " | ".join("" if np.isnan(v) else fmt.format(v) for v in vals))
    lines.append("\nPW 1000–300 hPa [kg m⁻²]: model / R1 / R2")
    for sname in seasons:
        for surf in ("all", "land", "ocean"):
            lines.append(f"{sname} {surf}: " + "; ".join(
                f"{b} {res['pw'][f'{sname}/{surf}/{b}']['model']:.1f}/{res['pw'][f'{sname}/{surf}/{b}']['r1']:.1f}/"
                f"{res['pw'][f'{sname}/{surf}/{b}']['r2']:.1f}" for b in ["global"] + res["bands"]))
    (out / "state_bias.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
        zon = lambda x: np.nanmean(np.nanmean(x, axis=3), axis=0)  # noqa: E731
        for c, (ref_t, ref_q, name) in enumerate([(r1t, r1q, "NCEP/NCAR R1"), (r2t, r2q, "NCEP-DOE R2")]):
            dt = zon(mt - ref_t)
            with np.errstate(invalid="ignore", divide="ignore"):
                qr = zon(np.where(np.isfinite(ref_q), mq, np.nan)) / zon(ref_q) - 1.0
            a0 = ax[0, c]
            cs = a0.contourf(run.lat, lev, dt, levels=np.arange(-6, 6.5, 1), cmap="RdBu_r", extend="both")
            fig.colorbar(cs, ax=a0, label="K")
            a0.set(title=f"T: model − {name}, annual zonal mean", ylabel="p [hPa]", ylim=(1000, 10), yscale="log")
            a1 = ax[1, c]
            cs = a1.contourf(run.lat, lev, 100 * qr, levels=np.arange(-60, 65, 10), cmap="BrBG", extend="both")
            fig.colorbar(cs, ax=a1, label="%")
            a1.set(title=f"q: model / {name} − 1, annual zonal mean", ylabel="p [hPa]", xlabel="latitude [°]",
                   ylim=(1000, 100 if c else 300), yscale="log")
        for x in ax.flat:
            x.set_yticks([1000, 850, 700, 500, 300, 200, 100, 50, 20, 10])
            x.set_yticklabels(["1000", "850", "700", "500", "300", "200", "100", "50", "20", "10"])
        fig.suptitle(f"State bias of {run.path.name} (T42 gate A, years 2+) against two reanalyses, 1991–2020")
        fig.tight_layout()
        fig.savefig(a.fig, dpi=110)


if __name__ == "__main__":
    main()
