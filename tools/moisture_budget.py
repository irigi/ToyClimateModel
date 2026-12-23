"""Moisture budget by process (owner decision of 2026-12-08, step 2c), from the output of
`[climatology] moisture_budget = true` (crates/toyclim-core/src/primitive/qbudget.rs).

    .venv/bin/python -I tools/moisture_budget.py out/<run> [--json <out.json>] [--fig <png>]

Per process: the mass-weighted zonal-mean tendency of q [g/kg/day] by σ level and latitude,
Σ Δq Δσ p_s / (2Δt Σ Δσ p_s); the column tendency [mm/day] by latitude band; and the global
column tendency. Checks: the physics terms against E − P of the climatology maps (same window),
and the sum of all terms (the storage change, ≈ 0 over a long window).

Groups: `boundary_layer` (surface evaporation and vertical mixing together; the evaporation is
the `evap` map), `convection` (simplified Betts–Miller and dry adjustment), `large_scale`
(condensation), `rain_evaporation` (rain_evaporation; precipitation_fall leaves q alone), `other_physics`, `advection`
(semi-Lagrangian transport), `negative_fill` (the clip of Q* < 0 and the global mass fixer that
restores its mass), `time_filter`. The grid-point humidity has no hyperdiffusion (module doc).
"""

import argparse
import json
import pathlib

import numpy as np

G = 9.80665
BANDS = [("90-60S", -91, -60), ("60-30S", -60, -30), ("30-10S", -30, -10), ("10S-10N", -10, 10),
         ("10-30N", 10, 30), ("30-60N", 30, 60), ("60-90N", 60, 91)]
GROUPS = {
    "boundary_layer": ["kprofile_boundary_layer"],
    "convection": ["simplified_betts_miller", "dry_adjustment"],
    "large_scale": ["large_scale_condensation"],
    "rain_evaporation": ["precipitation_fall", "rain_evaporation"],
    "advection": ["sl_advection"],
    "negative_fill": ["sl_clip", "sl_mass_fixer"],
    "time_filter": ["time_filter"],
}


def load(run):
    b = json.loads((pathlib.Path(run) / "climatology" / "moisture_budget.json").read_text())
    sums = np.array(b["sums"])  # (proc, lev, lat) [Pa], Σ over steps and longitudes
    mass = np.array(b["mass"])  # (lev, lat)
    names = b["names"]
    groups = {}
    for gname, members in GROUPS.items():
        groups[gname] = sum(sums[i] for i, n in enumerate(names) if n in members)
    known = {m for v in GROUPS.values() for m in v}
    other = [i for i, n in enumerate(names) if n not in known]
    groups["other_physics"] = sum((sums[i] for i in other), np.zeros_like(mass))
    return b, groups, mass, [names[i] for i in other]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--json")
    ap.add_argument("--fig")
    a = ap.parse_args()
    b, groups, mass, other = load(a.run)
    dt, n, nlon = b["dt"], b["steps"], b["nlon"]
    lat = np.array(b["lat_deg"])
    sig = np.array(b["sigma"])
    w = np.polynomial.legendre.leggauss(len(lat))[1]  # Gaussian weights (symmetric)
    w = w / w.sum()
    out = {"run": str(a.run), "steps": n, "days": n * dt / 86400.0, "sigma": sig.tolist(), "lat": lat.tolist(),
           "other_physics_members": other, "profile_g_per_kg_day": {}, "column_mm_day": {}, "global_mm_day": {}}
    # column [mm/day] per latitude: Σ_k sums / (2Δt N nlon g)
    col = {k: v.sum(axis=0) / (2 * dt * n * nlon * G) * 86400.0 for k, v in groups.items()}
    prof = {k: v / (2 * dt * mass) * 1e3 * 86400.0 for k, v in groups.items()}
    for k in groups:
        out["profile_g_per_kg_day"][k] = prof[k].tolist()
        out["column_mm_day"][k] = {bn: float((col[k] * w)[(lat >= lo) & (lat < hi)].sum()
                                             / w[(lat >= lo) & (lat < hi)].sum()) for bn, lo, hi in BANDS}
        out["global_mm_day"][k] = float((col[k] * w).sum())
    total = sum(col.values())
    out["global_mm_day"]["total"] = float((total * w).sum())
    phys = sum(col[k] for k in ("boundary_layer", "convection", "large_scale", "rain_evaporation", "other_physics"))
    out["global_mm_day"]["physics"] = float((phys * w).sum())
    clim = pathlib.Path(a.run) / "climatology"
    if (clim / "mean_evap.npy").exists() and (clim / "mean_precip.npy").exists():
        e, p = np.load(clim / "mean_evap.npy"), np.load(clim / "mean_precip.npy")
        ez, pz = e.reshape(len(lat), -1).mean(1), p.reshape(len(lat), -1).mean(1)
        out["global_mm_day"]["E_minus_P_maps"] = float(((ez - pz) * w).sum() * 86400.0)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    print(f"{a.run}: {n} steps ({out['days']:.1f} days); other physics: {other}")
    print("column tendency [mm/day] | global | " + " | ".join(bn for bn, _, _ in BANDS))
    for k in groups:
        print(f"{k} | {out['global_mm_day'][k]:+.3f} | " + " | ".join(f"{out['column_mm_day'][k][bn]:+.3f}" for bn, _, _ in BANDS))
    print(f"global: physics {out['global_mm_day']['physics']:+.4f}, total {out['global_mm_day']['total']:+.4f}"
          + (f", E − P maps {out['global_mm_day']['E_minus_P_maps']:+.4f}" if "E_minus_P_maps" in out["global_mm_day"] else ""))
    if a.fig:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        keys = ["advection", "boundary_layer", "convection", "large_scale", "rain_evaporation", "negative_fill",
                "time_filter", "other_physics"]
        fig, ax = plt.subplots(2, 4, figsize=(17, 7.5), sharex=True, sharey=True)
        lv = np.array([-3, -2, -1, -0.5, -0.2, -0.1, -0.05, 0.05, 0.1, 0.2, 0.5, 1, 2, 3])
        for x, k in zip(ax.flat, keys):
            cs = x.contourf(lat, sig * 1000.0, prof[k], levels=lv, cmap="BrBG", extend="both")
            x.set_title(f"{k} (global {out['global_mm_day'][k]:+.2f} mm/day)", fontsize=10)
            x.set_ylim(1000, 50)
        for x in ax[:, 0]:
            x.set_ylabel("σ × 1000")
        for x in ax[1]:
            x.set_xlabel("latitude [°]")
        fig.colorbar(cs, ax=ax, label="∂q/∂t, mass-weighted zonal mean [g/kg/day]", shrink=0.8)
        fig.suptitle(f"Moisture budget by process, {pathlib.Path(a.run).name}, {out['days']:.0f} days from day "
                     f"{b['start_day']:.0f}")
        fig.savefig(a.fig, dpi=100)


if __name__ == "__main__":
    main()
