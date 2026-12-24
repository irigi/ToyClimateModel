#!/usr/bin/env python3
"""Reading B of docs/plans/sea-air-dryness.md: the BOMEX runs of crates/toyclim-core/examples/bomex.rs beside the band of
the 11 large-eddy models of Siebesma et al. (2003; files doi:10.5281/zenodo.20273966 in out/sea-air/ref/bomex).

    .venv/bin/python -I tools/bomex_read.py         # out/sea-air/bomex/B1..B4.csv -> bomex.txt, bomex.json

Rule of the plan with its correction of 2026-12-24: flux = the files' `wqt` (1e-5 m/s, the total); the column's mass flux over
its own air density at that height; hours 3-6; q of the lowest two layers, mean of hours 5 and 6; band = lowest to highest
model, for q at least +-0.13 g/kg about the mean, flux bands widened by |u*/0.28 - 1|. Heights: the L26 layer limits near
390, 885, 1600 and 2540 m; the finer run is read at the same heights and over the same two layers.
"""
import glob
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out/sea-air/bomex"
RD = 287.04


def les():
    import netCDF4

    r = {}
    for f in sorted(glob.glob(str(ROOT / "out/sea-air/ref/bomex/BOMEX_Siebesma2003_models/*.nc"))):
        d = netCDF4.Dataset(f)
        g = lambda n: np.ma.filled(d[n][:].astype(float), np.nan)  # noqa: E731
        assert np.allclose(g("time"), [2.5, 3.5, 4.5, 5.5])
        r[pathlib.Path(f).stem] = dict(z=g("zA"), zb=g("zB"), q=g("qv")[3], th=g("theta")[3], flux=g("wqt")[1:].mean(0))
    return r


def layer_mean(z, x, lo, hi):
    s = np.linspace(lo, hi, 401)
    return float(np.interp((s[1:] + s[:-1]) / 2, z, x).mean())


def load(name):
    a = np.genfromtxt(OUT / f"{name}.csv", delimiter=",", names=True)
    n = int(a["k"].max()) + 1
    return a.reshape(-1, n)


def verdict(q, f, qb, fb):
    """TOO DEEP, TOO SHALLOW, RIGHT or UNDECIDED from q, four fluxes and their bands."""
    if (f[2] > fb[2][1] or f[3] > fb[3][1]) and q < qb[0]:
        return "TOO DEEP"
    if f[1] < fb[1][0] and q > qb[1]:
        return "TOO SHALLOW"
    if qb[0] <= q <= qb[1] and all(b[0] <= x <= b[1] for x, b in zip(f, fb)):
        return "RIGHT"
    return "UNDECIDED"


def main():
    L, lines, res = les(), [], {}
    b = load("B1")
    z = np.sort(b[0]["z_low"])[2:6]  # 397, 890, 1605, 2538 m; 0 and 133 m lie below
    top2 = z[0]

    def say(s=""):
        lines.append(s)
        print(s)

    say("heights [m]: " + " ".join(f"{x:.0f}" for x in z) + f"; lowest two layers up to {top2:.0f} m")
    zz = z
    Q = {k: layer_mean(m["z"], m["q"], 0, top2) for k, m in L.items()}
    F = {k: np.interp(zz, m["zb"], m["flux"]) for k, m in L.items()}
    say("large-eddy models: q lowest two layers [g/kg]; flux [1e-5 m/s] at the four heights")
    for k in L:
        say(f"  {k:6s} {Q[k]:6.2f}  " + " ".join(f"{x:6.2f}" for x in F[k]))
    for run in ("B1", "B2", "B3", "B4"):
        a = load(run)
        t = a[4:7]  # hours 4, 5, 6 = means of hours 3-4, 4-5, 5-6
        us = float(t["ustar"][:, 0].mean())

        def flux(col, sfc=False):
            y = []
            for h in t:
                rho = h["p"] / (RD * h["theta"] * (h["p"] / 1e5) ** (287.04 / 1004.64) * (1 + 0.608 * h["q"]))
                o = np.argsort(h["z_low"])
                fl = np.interp(zz, h["z_low"][o][1:], h[col][o][1:])
                y.append(fl / (1.166 if sfc else np.interp(zz, np.sort(h["z_mid"]), rho[np.argsort(h["z_mid"])])))
            return np.mean(y, 0) * 1e5

        qs = []
        for h in a[5:7]:
            hi = np.concatenate([[np.inf], h["z_low"][:-1]])
            w = np.clip(np.minimum(hi, top2) - h["z_low"], 0, None) * h["p"] / h["theta"]
            qs.append(float((w * h["q"]).sum() / w.sum()) * 1e3)
        q, f, fbl, fs = float(np.mean(qs)), flux("flux"), flux("flux_bl"), flux("flux", True)
        dl = abs(us / 0.28 - 1)
        r = dict(ustar=us, q=q, flux=f.tolist(), flux_mixing=fbl.tolist(), flux_surface_density=fs.tolist(), evap=float(t["evap"][:, 0].mean()), shf=float(t["shf"][:, 0].mean()),
                 pblh=float(t["pblh"][:, 0].mean()), rain=float(t["rain"][:, 0].mean()) * 86400)
        for nm, ks in (("all 11", list(L)), ("without MPI", [k for k in L if k != "mpi"])):
            qq, ff = np.array([Q[k] for k in ks]), np.array([F[k] for k in ks])
            qb = (min(qq.min(), qq.mean() - 0.13), max(qq.max(), qq.mean() + 0.13))
            fb = [(lo - dl * abs(lo), hi + dl * abs(hi)) for lo, hi in zip(ff.min(0), ff.max(0))]
            r[nm] = dict(q_band=qb, flux_band=fb, verdict=verdict(q, f, qb, fb), verdict_surface_density=verdict(q, fs, qb, fb))
        A = r["all 11"]
        r["verdict"] = A["verdict"] if A["verdict"] == r["without MPI"]["verdict"] else "UNDECIDED (depends on MPI)"
        res[run] = r
        say(f"\n{run}: {r['verdict']}  (without MPI: {r['without MPI']['verdict']}; flux over the surface density: {A['verdict_surface_density']})")
        say(f"  u* {us:.3f} m/s (paper 0.28, bands widened by {dl:.2f}); into the air: vapour {2.5e6*r['evap']:.1f}, heat {r['shf']:.1f} W/m2; mixing depth {r['pblh']:.0f} m; rain {r['rain']:.3f} mm/day")
        say(f"  q {q:.2f}, band {A['q_band'][0]:.2f} to {A['q_band'][1]:.2f}")
        for i, x in enumerate(zz):
            say(f"  flux at {x:5.0f} m: {f[i]:6.2f} (mixing alone {fbl[i]:6.2f}; surface density {fs[i]:6.2f}), band {A['flux_band'][i][0]:.2f} to {A['flux_band'][i][1]:.2f}")
        say("  layers below 3.6 km at hour 6 (24): middle [m], q, large-eddy mean (range), theta, large-eddy mean")
        h, h24 = a[6], a[24]
        prof = []
        for k in range(len(h) - 1, 0, -1):
            lo, hi = h["z_low"][k], h["z_low"][k - 1]
            if hi < 2900 or lo < 2700:
                x = [layer_mean(m["z"], m["q"], lo, min(hi, 2900)) for m in L.values()]
                y = [layer_mean(m["z"], m["th"], lo, min(hi, 2900)) for m in L.values()]
                prof.append([h["z_mid"][k], 1e3 * h["q"][k], np.mean(x), min(x), max(x), h["theta"][k], np.mean(y), 1e3 * h24["q"][k], h24["theta"][k]])
        r["profile"] = np.array(prof).tolist()
        if run != "B3":
            for p in prof:
                say("  {:6.0f}  {:5.2f}  {:5.2f} ({:.2f}-{:.2f})  {:7.2f} {:7.2f}   (24 h: {:5.2f} {:7.2f})".format(*p))
    b1, b3, b4 = (res[k]["verdict"] for k in ("B1", "B3", "B4"))
    say(f"\nB1 {b1}; B3 {b3}{'' if b1 == b3 else ' -> the coarse levels, not the formula'}; B4 {b4}{'' if b1 == b4 else ' -> convection takes part'}")
    (OUT / "bomex.txt").write_text("\n".join(lines) + "\n")
    json.dump(res, open(OUT / "bomex.json", "w"), indent=1)


if __name__ == "__main__":
    main()
