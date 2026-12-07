"""Trade-wind strength of a run against NCEP/NCAR (owner decision of 2026-12-06, step 1c; no runs).

    python tools/trade_stress.py out/<run> [out/<run> ...] [--sigma 0.8] [--json out.json] [--fig out.png]

The Earth runs do not save the surface stress or u (only v in 3-D). The stress is estimated
from the zonal momentum balance of the boundary layer: with no acceleration, the Coriolis force
on the layer's meridional mass flux balances the surface stress (the stress at the layer top
and the eddy momentum flux convergence inside it neglected),

    τ_x ≈ f V,   V = ∫_{σ ≥ σ_b} v dp/g   [kg m⁻¹ s⁻¹]

(the lower branch of the Hadley cell carries the Ekman transport of the stress; in the trades
v < 0 north of the equator, f > 0, so τ_x < 0). The same estimate on the NCEP/NCAR reanalysis
1991–2020 monthly long-term means (`reference/raw/ncep_vwnd`, 1000/925/850/700 hPa; surface
pressure = sea-level pressure from `ncep_slp`, so ocean points only; v below 1000 hPa = v at
1000 hPa, linear in p), annual mean. If `reference/raw/ncep_uflx` is present (NCEP surface
momentum flux, Gaussian grid), its ocean zonal mean is printed beside it as the reanalysis's
own stress, to check the estimate.

Model: snapshots of years 2 on (time ≥ 365.25 days), v and ps, ocean cells (land fraction of
the snapshot < 0.5); zonal means over ocean cells. Printed per hemisphere for 5–30°: the mean
and the extreme of V and of the estimated τ_x, and the ratio model / NCEP.
"""

import argparse
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
G, OMEGA, YEAR = 9.80616, 7.292e-5, 365.25 * 86400.0


def model_profile(run, sigma_b):
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    half = np.asarray(meta["config"]["sigma_half"], float)
    dt = float(meta["config"]["dt"])
    lat = np.degrees(np.asarray(meta["grid"]["lat"], float))
    sig = 0.5 * (half[1:] + half[:-1])
    ds = np.diff(half) * (sig >= sigma_b)
    steps = sorted(int(p.stem.split("_")[1]) for p in (run / "fields").glob("v_*.npy"))
    steps = [s for s in steps if s * dt >= YEAR - 1.0]
    acc, cnt = 0.0, 0.0
    for s in steps:
        v = np.load(run / "fields" / f"v_{s:06d}.npy").astype(float)
        ps = np.load(run / "fields" / f"ps_{s:06d}.npy").astype(float)
        ocean = np.load(run / "fields" / f"land_{s:06d}.npy") < 0.5
        vb = np.tensordot(ds, v, axes=(0, 0)) * ps / G  # kg m-1 s-1
        acc = acc + np.where(ocean, vb, 0.0)
        cnt = cnt + ocean
    vz = (acc.sum(axis=1) / np.maximum(cnt.sum(axis=1), 1))
    return lat, vz, len(steps)


def nc(name, var):
    import netCDF4
    f = sorted((ROOT / "reference/raw" / name).glob("*.nc"))[0]
    with netCDF4.Dataset(f) as d:
        v = d.variables[var]
        v.set_auto_maskandscale(True)
        x = np.ma.filled(v[:].astype(float), np.nan)
        lev = np.asarray(d.variables["level"][:], float) if "level" in d.variables else None
        return x, np.asarray(d.variables["lat"][:], float), np.asarray(d.variables["lon"][:], float), lev


def ncep_profile(sigma_b):
    v, lat, lon, lev = nc("ncep_vwnd", "vwnd")
    slp, la2, _, _ = nc("ncep_slp", "slp")
    slp = slp * (100.0 if np.nanmean(slp) < 2000 else 1.0)  # hPa -> Pa
    m, _, _, _ = nc("oisst_lsmask", "mask")
    # OISST 0.25° mask (1 ocean) -> nearest on the 2.5° grid
    import netCDF4
    with netCDF4.Dataset(sorted((ROOT / "reference/raw/oisst_lsmask").glob("*.nc"))[0]) as d:
        mla, mlo = np.asarray(d.variables["lat"][:], float), np.asarray(d.variables["lon"][:], float)
    mk = m[0] if m.ndim == 3 else m
    ocean = mk[np.abs(mla[:, None] - lat[None, :]).argmin(0)][:, np.abs(mlo[:, None] - lon[None, :]).argmin(0)] > 0.5
    keep = lev >= 700
    pl = lev[keep] * 100.0  # Pa, 1000 first
    vv = v[:, keep]  # (12, k, lat, lon)
    out = np.zeros((12, len(lat), len(lon)))
    pgrid = np.linspace(0, 1, 41)
    for mo in range(12):
        ps = slp[mo]
        for jj in range(len(lat)):
            for ii in range(len(lon)):
                p = ps[jj, ii] * (1 - (1 - sigma_b) * pgrid)  # surface to sigma_b * ps
                prof = np.interp(p, pl[::-1], vv[mo, ::-1, jj, ii])  # constant below 1000 hPa
                # p decreases along the path, so the trapezoid is −∫_top^ps v dp
                out[mo, jj, ii] = -np.trapezoid(prof, p) / G
    vz = np.nanmean(np.where(ocean, out.mean(axis=0), np.nan), axis=1)
    return lat, vz, ocean


def ncep_uflx(ocean_ncep_grid=None):
    d = ROOT / "reference/raw/ncep_uflx"
    if not d.exists() or not list(d.glob("*.nc")):
        return None
    u, lat, lon, _ = nc("ncep_uflx", "uflx")
    land_f = sorted((ROOT / "reference/raw/ncep_land").glob("*.nc")) if (ROOT / "reference/raw/ncep_land").exists() else []
    um = u.mean(axis=0)
    if land_f:
        import netCDF4
        with netCDF4.Dataset(land_f[0]) as dd:
            lm = np.asarray(dd.variables["land"][:]).squeeze() > 0.5
        um = np.where(lm, np.nan, um)
    # NCEP uflx is the momentum flux into the surface, positive upward-eastward convention:
    # the stress on the surface is -uflx
    return lat, -np.nanmean(um, axis=1)


def summarise(lat, vz):
    f = 2 * OMEGA * np.sin(np.radians(lat))
    tau = f * vz
    out = {}
    for hs, s in [("N", (lat >= 5) & (lat <= 30)), ("S", (lat <= -5) & (lat >= -30))]:
        k = np.argmin(tau[s])
        out[hs] = {"V_mean": float(vz[s].mean()), "tau_mean": float(tau[s].mean()),
                   "tau_min": float(tau[s][k]), "tau_min_lat": float(lat[s][k])}
    return out, tau


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--sigma", type=float, default=0.8)
    ap.add_argument("--json")
    ap.add_argument("--fig")
    a = ap.parse_args()
    la_n, vz_n, _ = ncep_profile(a.sigma)
    sn, tau_n = summarise(la_n, vz_n)
    res = {"sigma_b": a.sigma, "ncep": sn, "runs": {}}
    print(f"boundary layer σ ≥ {a.sigma}; τ_x ≈ f V over ocean, 5–30°, annual mean [N m⁻²]")
    print(f"NCEP/NCAR 1991–2020: N mean {sn['N']['tau_mean']:+.3f}, min {sn['N']['tau_min']:+.3f} at {sn['N']['tau_min_lat']:.1f}; "
          f"S mean {sn['S']['tau_mean']:+.3f}, min {sn['S']['tau_min']:+.3f} at {sn['S']['tau_min_lat']:.1f}")
    uf = ncep_uflx()
    if uf:
        la_u, tu = uf
        res["ncep_uflx"] = {hs: float(tu[s].mean()) for hs, s in
                            [("N", (la_u >= 5) & (la_u <= 30)), ("S", (la_u <= -5) & (la_u >= -30))]}
        print(f"NCEP surface stress (uflx, ocean zonal mean, 5–30° mean): N {res['ncep_uflx']['N']:+.3f}, S {res['ncep_uflx']['S']:+.3f}")
    curves = [("NCEP (f V)", la_n, tau_n)]
    for r in a.runs:
        la, vz, n = model_profile(r, a.sigma)
        s, tau = summarise(la, vz)
        ratio = {hs: s[hs]["tau_mean"] / sn[hs]["tau_mean"] for hs in "NS"}
        res["runs"][r] = {"snapshots": n, **s, "ratio_to_ncep": ratio}
        print(f"{r} ({n} snapshots): N mean {s['N']['tau_mean']:+.3f} (×{ratio['N']:.2f} of NCEP), min "
              f"{s['N']['tau_min']:+.3f} at {s['N']['tau_min_lat']:.1f}; S mean {s['S']['tau_mean']:+.3f} "
              f"(×{ratio['S']:.2f}), min {s['S']['tau_min']:+.3f} at {s['S']['tau_min_lat']:.1f}")
        curves.append((pathlib.Path(r).name + f" T{json.loads((pathlib.Path(r) / 'meta.json').read_text())['truncation']}", la, tau))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4))
        for name, la, tau in curves:
            ax.plot(la, tau, label=name)
        if uf:
            ax.plot(uf[0], uf[1], "k:", label="NCEP uflx (surface stress)")
        ax.axhline(0, color="0.6", lw=0.6)
        ax.set(xlim=(-45, 45), ylim=(-0.2, 0.3), xlabel="latitude [°]", ylabel="zonal stress over ocean [N m⁻²]",
               title=f"τ_x ≈ f ∫v dp/g, σ ≥ {a.sigma}, annual mean")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(a.fig, dpi=130)


if __name__ == "__main__":
    main()
