"""Northward heat transport of the wind-driven ocean by part, beside an observed estimate, and the warming
against a slab run (owner decision on question 34, step 3).

    .venv/bin/python -I tools/ocean_heat_split.py COUPLED_RUN SLAB_RUN [--obs FILE] [--fig PNG] [--json OUT]

From the time means of the climatology (years of the run's climatology window), nothing rerun:

- TOTAL (exact): minus the heating of the mixed layer by the flow and by diffusion (`mean_ocean_ekman_heat`,
  which for `model = "wind_driven"` is all of the flow heating, vertical exchange included, and
  `mean_ocean_diff_heat`), integrated from the South Pole, its global mean removed first. The thermocline box's
  own storage is left out (global deep uptake is printed; 0.27 W m^-2 in the T21 years 90-100 run).
- PARTS (from the mean fields; seasonal and transient covariances are not in them, the gap to TOTAL says how
  much that is). With H the layer, Hs the mixed layer, Hd = H - Hs, v_m the mixed layer's and v_l the layer's
  mean northward velocity (cell centres, `mean_vo`, `mean_vo_layer`), T_s = `mean_tos`, T_d = `mean_ocean_td`,
  rho c = 4e6 J m^-3 K^-1 (the model's), dx the full width of a cell with sea (the model's cell velocity is a
  face transport over the full face length), [.] the zonal mean over the sea of a row (sea-width weighted):
    Ekman:     rho c sum Hs (v_m - v_l)(T_s - T_d) dx   (Hs (v_m - v_l) = (Hd/H) M / rho, the Ekman flow that the
               model moves from the thermocline box into the mixed layer)
    gyre:      rho c sum Hs v_l (T_s - [T_s]) dx       (the layer's flow against the zonal contrast of T_s)
    deep box:  rho c sum Hd v_l (T_d - [T_d]) dx       (the same in the thermocline box)
    net mass:  rho c sum v_l dx (Hs [T_s] + Hd [T_d])  (zero where the layer carries no net mass across the row)
    diffusion: mixed layer exact from `mean_ocean_diff_heat`; thermocline box from the mean T_d,
               -rho c Hd K dT_d/dy across each row edge over the sea width shared by the two rows.
  The four advective terms add up exactly to the advective transport of the mean fields.
- OBSERVED: Trenberth, Zhang, Fasullo and Cheng (2019), J. Climate 32, 4567-4583, the values of their Fig. 4a
  (global ocean, ensemble mean, 2000-2016 annual mean, 1 degree), CC BY 4.0 data set doi:10.5065/9v3y-fn61
  (Zenodo record 15501181). Their uncertainty is not in that file.
- WARMING against the slab run: zonal means of T_s, sea ice, absorbed solar (all-sky, clear-sky), OLR, and the
  budget south of 55 S (sea area, ice, T_s, TOA net, the ocean's release of heat to the atmosphere per sea area =
  its transport heating, which at equilibrium leaves through the surface; the ocean transport across 55 S).
"""
import argparse
import json
import pathlib

import numpy as np

RHO_C = 4.0e6


def load(run):
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    g = meta["grid"]
    lat = np.asarray(g["lat"])
    w = np.asarray(g["weights"])
    nlat, nlon = len(lat), len(np.asarray(g["lon"]))
    a = meta["planet"]["radius"]
    land = np.load(sorted(run.glob("fields/land_*.npy"))[0]).reshape(nlat, nlon).astype(float)

    def clim(name):
        p = run / "climatology" / f"mean_{name}.npy"
        return np.load(p).astype(float).reshape(nlat, nlon) if p.exists() else None

    area = 2 * np.pi * a * a * w / nlon  # per cell, per row
    mu_edge = 1.0 - np.cumsum(w)[:-1]
    return dict(meta=meta, lat=lat, latd=np.degrees(lat), w=w, nlat=nlat, nlon=nlon, a=a, land=land,
                sea=1.0 - land, area=area, edge=np.degrees(np.arcsin(np.clip(mu_edge, -1, 1))), clim=clim)


def implied(r, heat):
    """Northward transport [PW] across the row edges of a heating per cell area [W m^-2], global mean removed."""
    row = (heat * r["area"][:, None]).sum(axis=1)
    row = row - row.sum() * r["w"] / r["w"].sum()
    south = np.cumsum(row[::-1])[::-1]
    return -south[1:] / 1e15


def split(r):
    c = r["meta"]["config"]["surface"]
    wo = c["wind_ocean"]
    h, hs = wo["layer_depth"], c.get("mixed_layer_depth", 50.0)
    hd, k = h - hs, wo["diffusivity"]
    cl = r["clim"]
    flow, diff = cl("ocean_ekman_heat"), cl("ocean_diff_heat")
    vm, vl, ts, td = cl("vo"), cl("vo_layer"), cl("tos"), cl("ocean_td")
    sea = r["sea"]
    # the model's cell velocity is a face transport over the FULL face length (WindOcean::velocity), so
    # the width is the full cell width; temperatures are averaged over the sea width
    is_sea = sea > 0
    dx = r["a"] * np.cos(r["lat"])[:, None] * 2 * np.pi / r["nlon"] * is_sea

    def zmean(f):
        ww = dx * sea
        wsum = ww.sum(axis=1)
        return np.where(wsum > 0, (f * ww).sum(axis=1) / np.where(wsum > 0, wsum, 1), 0.0)[:, None]

    m = lambda f: np.where(is_sea, f, 0.0)  # noqa: E731
    vm, vl, ts, td = m(vm), m(vl), m(ts), m(td)
    pw = lambda f: RHO_C * (f * dx).sum(axis=1) / 1e15  # noqa: E731
    parts = {
        "Ekman": pw(hs * (vm - vl) * (ts - td)),
        "gyre": pw(hs * vl * (ts - zmean(ts))),
        "deep box": pw(hd * vl * (td - zmean(td))),
        "net mass": pw(vl * (hs * zmean(ts) + hd * zmean(td))),
    }
    # thermocline diffusion across the row edges
    dy = r["a"] * np.abs(np.diff(r["lat"]))
    shared = np.minimum(dx[:-1], dx[1:]) * (is_sea[:-1] & is_sea[1:])
    deep_diff = -RHO_C * hd * k * ((td[1:] - td[:-1]) / dy[:, None] * shared).sum(axis=1) / 1e15
    # rows run north to south: (td[1:] - td[:-1]) / dy is minus the northward gradient; northward flux is
    # -K dT/dy_north = K (td[1:] - td[:-1]) / dy, so the sign is flipped:
    deep_diff = -deep_diff
    return dict(parts=parts, total=implied(r, flow + diff), flow=implied(r, flow),
                mixed_diffusion=implied(r, diff), deep_diffusion=deep_diff, h=h, hs=hs)


def observed(path):
    rows = []
    for line in pathlib.Path(path).read_text().splitlines():
        s = line.split()
        if s and s[0].lstrip("-").replace(".", "").isdigit():
            rows.append([np.nan if x == "MMM" else float(x) for x in s])
    a = np.array(rows)
    return a[:, 0], a[:, -1]


def peaks(lat, f):
    out = {}
    for hs, sgn in (("N", 1), ("S", -1)):
        sel = np.where(lat * sgn > 0, sgn * f, -np.inf)
        k = int(np.nanargmax(sel))
        out[hs] = (float(f[k]), float(lat[k]))
    return out


def band(r, f, sel):
    wts = r["area"][:, None] * np.ones_like(f) * sel
    return float((f * wts).sum() / wts.sum())


def warming(cp, sl):
    out = {}
    for name in ("ts", "sic", "asr", "asr_cs", "olr", "olr_cs"):
        a, b = cp["clim"](name), sl["clim"](name)
        if a is None or b is None:
            continue
        out[name] = dict(coupled=a.mean(axis=1), slab=b.mean(axis=1))
    return out


def south55(r, flow_diff, total, edge_lat=-55.0):
    sel = (r["latd"] < edge_lat)[:, None] & (r["sea"] > 0)
    cl = r["clim"]
    d = {}
    for name in ("ts", "sic", "asr", "olr"):
        f = cl(name)
        if f is not None:
            d[name] = band(r, f, sel)
    if "asr" in d and "olr" in d:
        d["toa_net"] = d["asr"] - d["olr"]
    if flow_diff is not None:
        # heat the ocean gives the atmosphere, per sea area south of 55 S: minus its transport heating
        # (the heating fields are per cell area; divide by the sea fraction)
        # heating per cell area summed, over the sea area: what converges is given to the atmosphere
        cell = (r["latd"] < edge_lat)[:, None] * np.ones_like(flow_diff)
        d["ocean_release_W_m2"] = float((flow_diff * r["area"][:, None] * cell).sum()
                                        / (r["sea"] * r["area"][:, None] * cell).sum())
        k = int(np.argmin(np.abs(r["edge"] - edge_lat)))
        d["oht_across_PW"] = float(total[k])
        d["oht_edge_lat"] = float(r["edge"][k])
    d["sea_area_1e12_m2"] = float((r["area"][:, None] * r["sea"] * (r["latd"] < edge_lat)[:, None]).sum() / 1e12)
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("coupled")
    ap.add_argument("slab")
    ap.add_argument("--obs", default="reference/raw/trenberth2019_mht/"
                    "Fig_4a_2000_2016_monthly_ZonalSum_MeanAnnualCycle_globe_0-2000m_ensemble_mean.txt")
    ap.add_argument("--fig")
    ap.add_argument("--json")
    p = ap.parse_args()
    cp, sl = load(p.coupled), load(p.slab)
    s = split(cp)
    olat, oval = observed(p.obs)
    cl0 = cp["clim"]
    fd = cl0("ocean_ekman_heat") + cl0("ocean_diff_heat")
    res0 = float((fd * cp["area"][:, None]).sum() / (cp["area"].sum() * cp["nlon"]))
    print(f"global mean of the transport heating removed before integrating: {res0:+.3f} W m^-2")
    res = {"removed_global_mean_W_m2": res0, "observed_peaks": peaks(olat, oval), "total_peaks": peaks(cp["edge"], s["total"])}
    print(f"observed (Trenberth et al. 2019, Fig. 4a): N {res['observed_peaks']['N'][0]:+.2f} PW at "
          f"{res['observed_peaks']['N'][1]:+.1f}, S {res['observed_peaks']['S'][0]:+.2f} PW at "
          f"{res['observed_peaks']['S'][1]:+.1f}")
    print(f"model total (exact): N {res['total_peaks']['N'][0]:+.2f} at {res['total_peaks']['N'][1]:+.1f}, "
          f"S {res['total_peaks']['S'][0]:+.2f} at {res['total_peaks']['S'][1]:+.1f}")
    allp = dict(s["parts"])
    rows = {k: (cp["latd"], v) for k, v in allp.items()}
    rows["mixed diffusion (exact)"] = (cp["edge"], s["mixed_diffusion"])
    rows["deep diffusion"] = (cp["edge"], s["deep_diffusion"])
    res["part_peaks"] = {}
    for k, (la, v) in rows.items():
        pk = peaks(la, v)
        res["part_peaks"][k] = pk
        big = [hs for hs in ("N", "S") if abs(pk[hs][0]) > 2 * abs(res["observed_peaks"][hs][0])]
        print(f"  {k:24s} N {pk['N'][0]:+.2f} at {pk['N'][1]:+5.1f}   S {pk['S'][0]:+.2f} at {pk['S'][1]:+5.1f}"
              + (f"   ABOVE TWICE THE OBSERVED PEAK ({', '.join(big)})" if big else ""))
    # sum of parts at the edges against the exact total
    adv = sum(allp.values())
    adv_e = 0.5 * (adv[:-1] + adv[1:])
    gap = s["total"] - (adv_e + s["mixed_diffusion"] + s["deep_diffusion"])
    res["gap_max_PW"] = float(np.abs(gap).max())
    res["gap_at_lat"] = float(cp["edge"][int(np.abs(gap).argmax())])
    print(f"  sum of parts minus exact total: largest {res['gap_max_PW']:.2f} PW at {res['gap_at_lat']:+.1f}")
    cl = cp["clim"]
    flow_diff = cl("ocean_ekman_heat") + cl("ocean_diff_heat")
    res["south55_coupled"] = south55(cp, flow_diff, s["total"])
    res["south55_slab"] = south55(sl, None, None)
    print("south of 55 S:", json.dumps({"coupled": res["south55_coupled"], "slab": res["south55_slab"]}))
    wm = warming(cp, sl)
    gm = lambda r, f: float((f * r["w"]).sum() / r["w"].sum())  # noqa: E731
    res["global"] = {k: dict(coupled=gm(cp, v["coupled"]), slab=gm(sl, v["slab"])) for k, v in wm.items()}
    print("global means:", json.dumps(res["global"]))
    # where the extra absorbed solar comes from, by band
    bands = [(-90, -55), (-55, -30), (-30, 0), (0, 30), (30, 55), (55, 90)]
    res["bands"] = {}
    for lo, hi in bands:
        sel = (cp["latd"] >= lo) & (cp["latd"] < hi)
        wsum = cp["w"][sel].sum()
        d = {k: float(((v["coupled"] - v["slab"]) * cp["w"])[sel].sum() / wsum) for k, v in wm.items()}
        d["share_of_globe"] = float(wsum / cp["w"].sum())
        res["bands"][f"{lo}..{hi}"] = d
        print(f"  {lo:+4d}..{hi:+3d}: " + ", ".join(f"d{k} {v:+.2f}" for k, v in d.items()))
    if p.json:
        pathlib.Path(p.json).write_text(json.dumps(res, indent=1))
    if p.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
        ax[0].plot(olat, oval, "k", lw=2.5, label="observed (Trenberth et al. 2019)")
        ax[0].plot(cp["edge"], s["total"], color="C3", lw=2.2, label="model total (exact)")
        colours = ["C0", "C1", "C2", "C7", "C4", "C5"]
        for i, (k, (la, v)) in enumerate(rows.items()):
            ax[0].plot(la, v, lw=1.2, color=colours[i], ls="-" if i < 4 else "--", label=k)
        ax[0].axhline(0, color="0.6", lw=0.6)
        ax[0].set(xlabel="latitude [°]", ylabel="northward ocean heat transport [PW]", xlim=(-80, 80),
                  title="Ocean heat transport by part, T21 coupled, years 90–100")
        ax[0].legend(fontsize=7, loc="lower right")
        la = cp["latd"]
        ax[1].plot(la, wm["ts"]["coupled"] - wm["ts"]["slab"], "C3", label="ΔT_s [K]")
        if "sic" in wm:
            ax[1].plot(la, 10 * (wm["sic"]["coupled"] - wm["sic"]["slab"]), "C0", label="Δ sea-ice fraction × 10")
        ax[1].axhline(0, color="0.6", lw=0.6)
        ax[1].set(xlabel="latitude [°]", title="Coupled minus slab: T_s and sea ice", xlim=(-90, 90))
        ax[1].legend(fontsize=8)
        for k, c in (("asr", "C1"), ("asr_cs", "C2"), ("olr", "C4")):
            if k in wm:
                ax[2].plot(la, wm[k]["coupled"] - wm[k]["slab"], c, label=f"Δ{k} [W m⁻²]")
        if "asr" in wm and "asr_cs" in wm:
            cre = (wm["asr"]["coupled"] - wm["asr_cs"]["coupled"]) - (wm["asr"]["slab"] - wm["asr_cs"]["slab"])
            ax[2].plot(la, cre, "C5", ls="--", label="Δ cloud SW effect")
        ax[2].axhline(0, color="0.6", lw=0.6)
        ax[2].set(xlabel="latitude [°]", title="Coupled minus slab: top of atmosphere", xlim=(-90, 90))
        ax[2].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(p.fig, dpi=110)


if __name__ == "__main__":
    main()
