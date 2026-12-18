#!/usr/bin/env python3
"""P10 G2: the relief and rivers of a world beside Earth's (design docs/plans/p10-g2-relief.md, sections 6-7).

Each dataset is a folder with the files of G2 step c (`toyclim world remap`, folder <world>/relief) or of the
routing alone (`toyclim world drainage`): relief.npy (or the heightmap given with --z), area.npy [km2],
flowlen.npy [km], basin.npy, lakes.npy, ocean.npy, rslope.npy (slope to the receiver, m/m), mouth.npy.

Statistics (all area-weighted where a share; land = not ocean):
- hypsometry: area share per 100 m; land heights at 10/50/90 %;
- slope: |grad z| at the grid's own spacing (centred differences), land, 10/50/90 %;
- drainage density: channel pixels A >= A_c (default 10^4 km2), length sqrt(pixel area) each, per land area [1/km];
- rivers: every mouth (a land pixel draining into an outlet) with A >= A_c: its length (the longest flow path
  to it) and area; counts longer than 500/1000/2000 km; the longest five;
- Hack's law: L = c A^h fitted (least squares, log-log) over those basins;
- concavity theta (the statistic K is fitted on, docs/tuning.md): S = c A^-theta, least squares in log-log over
  land pixels with A >= 10 pixels and S > 0 (the slope to the receiver on the raw surface).

Usage: tools/g2_drainage_stats.py NAME=DIR[:Z.npy] ... [--out fig.png] [--json stats.json]
"""
import argparse
import json
import pathlib

import numpy as np

RADIUS_KM = 6371.0


def load(spec):
    name, rest = spec.split("=", 1)
    d, _, zp = rest.partition(":")
    d = pathlib.Path(d)
    z = np.load(zp if zp else d / "relief.npy").astype(np.float64)
    f = {k: np.load(d / f"{k}.npy").astype(np.float64)
         for k in ("area", "flowlen", "basin", "lakes", "ocean", "rslope", "mouth")}
    return name, z, f


# lakes: deeper than 1 m (LAKE_MIN_DEPTH in erosion.rs; Priority-Flood+ε lifts flats by an ulp)
def stats(z, f, a_c=1e4):
    nlat, nlon = z.shape
    lat = np.radians(90 - (np.arange(nlat) + 0.5) * 180 / nlat)
    pa = (np.sin(lat + np.pi / nlat / 2) - np.sin(lat - np.pi / nlat / 2)) * 2 * np.pi / nlon * RADIUS_KM**2
    pa = np.broadcast_to(pa[:, None], z.shape)
    land = f["ocean"] < 0.5
    out = {}
    out["land_share"] = float(pa[land].sum() / pa.sum())
    w = pa[land]
    zl = z[land]
    o = np.argsort(zl)
    cw = np.cumsum(w[o]) / w.sum()
    out["land_height_q10_50_90_m"] = [float(zl[o][np.searchsorted(cw, q)]) for q in (0.1, 0.5, 0.9)]
    zs = z[~land]
    ws = pa[~land]
    o = np.argsort(zs)
    cw = np.cumsum(ws[o]) / ws.sum()
    out["sea_depth_q10_50_90_m"] = [float(zs[o][np.searchsorted(cw, q)]) for q in (0.1, 0.5, 0.9)]
    # slope
    d = np.pi / nlat * RADIUS_KM * 1000
    gy = np.zeros_like(z)
    gy[1:-1] = (z[2:] - z[:-2]) / (2 * d)
    gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * d * np.cos(lat)[:, None])
    s = np.hypot(gx, gy)
    band = land & (np.abs(np.degrees(lat)) < 80)[:, None]
    sl, wl = s[band], pa[band]
    o = np.argsort(sl)
    cw = np.cumsum(wl[o]) / wl.sum()
    out["land_slope_q10_50_90"] = [float(sl[o][np.searchsorted(cw, q)]) for q in (0.1, 0.5, 0.9)]
    # drainage density
    ch = land & (f["area"] >= a_c)
    out["drainage_density_per_km"] = float(np.sqrt(pa[ch]).sum() / pa[land].sum())
    out["channel_area_km2"] = a_c
    # rivers: one per mouth, a land pixel whose receiver is an outlet (its area and longest path upstream)
    mouth = (f["mouth"] > 0.5) & (f["area"] >= a_c)
    L = f["flowlen"][mouth]
    A = f["area"][mouth]
    out["rivers"] = int(mouth.sum())
    out["rivers_longer_500_1000_2000_km"] = [int((L > x).sum()) for x in (500, 1000, 2000)]
    top = np.argsort(L)[::-1][:5]
    out["longest_km_and_area_km2"] = [[float(L[i]), float(A[i])] for i in top]
    ok = (L > 0) & (A > 0)
    if ok.sum() > 5:
        h, c = np.polyfit(np.log10(A[ok]), np.log10(L[ok]), 1)
        out["hack_h"] = float(h)
        out["hack_c_km"] = float(10**c)
    # concavity
    px = np.median(pa)
    sel = land & (f["area"] >= 10 * px) & (f["rslope"] > 0)
    if sel.sum() > 10:
        b, _ = np.polyfit(np.log10(f["area"][sel]), np.log10(f["rslope"][sel]), 1)
        out["concavity_theta"] = float(-b)
        out["concavity_pixels"] = int(sel.sum())
    out["lake_share_of_land"] = float(pa[land & (f["lakes"] > 1.0)].sum() / pa[land].sum())
    return out, dict(L=L, A=A, s=sl, ws=wl, z=z, pa=pa, land=land, area=f["area"], rs=f["rslope"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--json")
    ap.add_argument("--channel-km2", type=float, default=1e4)
    a = ap.parse_args()
    res, raw = {}, {}
    for spec in a.sets:
        name, z, f = load(spec)
        res[name], raw[name] = stats(z, f, a.channel_km2)
        r = res[name]
        print(f"{name:14s} land {r['land_share']:.3f} | land z 10/50/90 "
              f"{'/'.join(f'{v:.0f}' for v in r['land_height_q10_50_90_m'])} m | slope 50/90 "
              f"{r['land_slope_q10_50_90'][1]:.4f}/{r['land_slope_q10_50_90'][2]:.4f} | dd "
              f"{r['drainage_density_per_km']:.4f}/km | rivers {r['rivers']} "
              f">500/1000/2000 km {r['rivers_longer_500_1000_2000_km']} | longest "
              f"{r['longest_km_and_area_km2'][0][0]:.0f} km | Hack h {r.get('hack_h', float('nan')):.3f} | "
              f"theta {r.get('concavity_theta', float('nan')):.3f} | lakes {r['lake_share_of_land']:.4f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1) + "\n")
    if a.out:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 5, figsize=(24, 4.6))
        for n, r in raw.items():
            k = dict(color="k", lw=2) if n.lower().startswith("etopo") else dict(lw=1)
            bins = np.arange(-8000, 9001, 100)
            h, _ = np.histogram(r["z"], bins=bins, weights=r["pa"])
            ax[0].semilogy(bins[:-1] + 50, h / r["pa"].sum(), label=n, **k)
            sb = np.logspace(-5, -0.5, 60)
            h, _ = np.histogram(r["s"], bins=sb, weights=r["ws"])
            ax[1].loglog(np.sqrt(sb[1:] * sb[:-1]), h / r["ws"].sum(), label=n, **k)
            o = np.argsort(r["L"])[::-1]
            ax[2].loglog(np.arange(1, len(o) + 1), r["L"][o], label=n, **k)
            ax[3].loglog(r["A"], r["L"], ".", ms=2, alpha=0.5, label=f"{n} h={res[n].get('hack_h', np.nan):.2f}",
                         color=k.get("color"))
            sel = r["land"] & (r["area"] >= 10 * np.median(r["pa"])) & (r["rs"] > 0)
            ab = np.logspace(3.5, 7, 25)
            idx = np.digitize(r["area"][sel], ab)
            med = [np.median(r["rs"][sel][idx == i]) if (idx == i).sum() > 5 else np.nan for i in range(1, len(ab))]
            ax[4].loglog(np.sqrt(ab[1:] * ab[:-1]), med,
                         label=f"{n} θ={res[n].get('concavity_theta', np.nan):.2f}", **k)
        ax[0].set(title="hypsometry", xlabel="height [m]", ylabel="area share per 100 m", ylim=(1e-5, 0.1))
        ax[1].set(title="land slope distribution (area share per bin)", xlabel="|grad z| [m/m]")
        ax[2].set(title="river lengths, ranked (basins reaching the sea, A ≥ A_c)", xlabel="rank",
                  ylabel="length [km]")
        ax[3].set(title="Hack: length vs area of those basins", xlabel="A [km²]", ylabel="L [km]")
        ax[4].set(title="slope–area: median slope to receiver per area bin", xlabel="A [km²]", ylabel="S")
        for x in ax:
            x.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(a.out, dpi=100)


if __name__ == "__main__":
    main()
