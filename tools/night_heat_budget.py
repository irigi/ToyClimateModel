#!/usr/bin/env python3
"""Night-side heating budget by level of tidally locked runs with `[climatology] heat_budget = true`
(crates/toyclim-core/src/primitive/heat_budget.rs).

  tools/night_heat_budget.py RUN [RUN ...] [--old OLD ...] [--substellar LON] [--fig F.png] [--csv F.csv]

Regions: the night side (cos zenith <= 0, terminator columns included), the antisolar meridian (columns
within 6 degrees) at |lat| 0-20, 30-50 and 60-90, and the night-side column with the lowest mean T_s.
Terms in K/day on sigma levels: hor = -v.grad T; ver = -sigma-dot dT/dsigma + kappa T omega/p (also
apart: vadv, adia); bl = boundary layer (surface sensible heat and frictional heat in it); lw, sw; conv
(dry adjustment + moist convection); cond (large-scale condensation + falling precipitation); num = spectral
truncation + semi-implicit + hyperdiffusion + energy fixer + time filter + sponge; stor = storage;
resid = stor - sum of all terms. Then in W/m2, with the time-mean p_s of each column, the sums over the column
and below sigma 0.9, with the check lw = -(olr - rlus + rlds); the surface budget; and, with --old, the night-side T_s of the
earlier run with the same mask.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

DAY = 86400.0
L_F = 3.34e5  # J/kg, the model's latent heat of fusion
RHO_C = 1000.0 * 4000.0  # J m-3 K-1 of the slab (surface/ocean_slab.rs)
GROUPS = {
    "hor": ["advection_h"],
    "vadv": ["advection_v"],
    "adia": ["adiabatic"],
    "bl": ["kprofile_boundary_layer"],
    "lw": ["gray_radiation"],
    "sw": ["shortwave"],
    "conv": ["dry_adjustment", "simplified_betts_miller"],
    "cond": ["large_scale_condensation", "precipitation_fall", "rain_evaporation"],
    "num": ["truncation", "semi_implicit", "hyperdiffusion", "energy_fixer", "time_filter", "sponge"],
}
COLS = ["hor", "ver", "vadv", "adia", "bl", "lw", "sw", "conv", "cond", "num", "stor", "resid"]


class Run:
    def __init__(self, path, substellar):
        c = Path(path) / "climatology"
        self.name = Path(path).name
        self.meta = json.loads((c / "heat_budget.json").read_text())
        cfg = json.loads((Path(path) / "meta.json").read_text())
        self.slab_c = RHO_C * cfg["config"]["surface"]["mixed_layer_depth"]
        self.g, self.cp = cfg["planet"]["gravity"], cfg["planet"]["cp"]
        load = lambda n: np.load(c / f"heat_{n}.npy").astype(float)
        names, terms = self.meta["terms"], load("terms") * DAY
        unknown = set(names) - {x for v in GROUPS.values() for x in v}
        if unknown:
            raise SystemExit(f"{path}: terms without a group: {sorted(unknown)}")
        zero = np.zeros(terms.shape[1:])
        self.single = {n: terms[names.index(n)] if n in names else zero for v in GROUPS.values() for n in v}
        self.b = {k: sum((self.single[n] for n in v), zero) for k, v in GROUPS.items()}
        self.b["ver"] = self.b["vadv"] + self.b["adia"]
        self.b["stor"] = load("storage") * DAY
        self.b["resid"] = self.b["stor"] - terms.sum(axis=0)
        self.t = load("t")
        self.diag = dict(zip(self.meta["diag"], load("diag")))
        self.ts, self.dts = load("ts"), load("ts_last") - load("ts_first")
        self.sig, half = np.array(self.meta["sigma"]), np.array(self.meta["sigma_half"])
        self.dsig = np.diff(half)
        self.ps = load("ps")
        self.wm2 = self.dsig[:, None, None] * self.ps * self.cp / self.g / DAY  # W m-2 per K/day
        self.lat, self.lon = np.array(self.meta["lat_deg"]), np.array(self.meta["lon_deg"])
        self.regions(cfg["config"]["orbit"]["substellar_lon"] if substellar is None else substellar)

    def regions(self, substellar):
        w = np.polynomial.legendre.leggauss(self.lat.size)[1]
        w = w[::-1, None] * np.ones(self.lon.size)
        d = (self.lon - substellar + 180) % 360 - 180
        cosz = np.cos(np.radians(self.lat))[:, None] * np.cos(np.radians(d))
        night = cosz <= 1e-9
        anti = (np.abs(np.abs(d) - 180) <= 6.0)[None, :] * np.ones((self.lat.size, 1), bool)
        a = np.abs(self.lat)[:, None]
        self.weights = {"night side": w * night}
        for lo, hi in ((0, 20), (30, 50), (60, 90)):
            self.weights[f"antisolar {lo}-{hi}"] = w * (anti & (a >= lo) & (a <= hi))
        j, i = np.unravel_index(np.argmin(np.where(night, self.ts, np.inf)), self.ts.shape)
        one = np.zeros_like(w)
        one[j, i] = 1.0
        self.coldest = (self.lat[j], self.lon[i])
        self.weights["coldest column"] = one

    def mean(self, x, region):
        w = self.weights[region]
        return (x * w).sum(axis=(-2, -1)) / w.sum()


def surface(r, reg):
    m = lambda n: float(r.mean(r.diag[n], reg))
    out = {k: m(k) for k in ("rsds", "rlds", "rlus", "shf", "lhf", "sfc_net", "olr", "asr")}
    out["sw_abs"] = out["sfc_net"] - out["rlds"] + out["rlus"] + out["shf"] + out["lhf"]
    # snow that falls on the slab is melted by it (surface/sea_ice.rs): L_f prsn, not in sfc_net
    out["snow_melt"] = L_F * m("prsn")
    out["slab"] = float(r.mean(r.dts, reg)) * r.slab_c / r.meta["seconds"] * 2
    out["sfc_resid"] = out["sfc_net"] - out["snow_melt"] - out["slab"]
    out["dts"] = float(r.mean(r.dts, reg))
    out["atm_stor"] = float(r.mean((r.b["stor"] * r.wm2).sum(0), reg))
    return out


def report(r, rows):
    print(f"\n## {r.name}: {r.meta['steps']} steps, {r.meta['seconds'] / 2 / DAY:.0f} days; coldest column "
          f"{r.coldest[0]:.1f} lat {r.coldest[1]:.1f} lon")
    for reg in r.weights:
        v = {c: r.mean(r.b[c], reg) for c in COLS}
        t = r.mean(r.t, reg)
        shf = r.mean(r.diag["shf"] * r.g / (r.cp * r.ps * r.dsig[-1]), reg) * DAY
        print(f"\n{reg} [K/day]; of bl at the lowest level {shf:+.2f} is the surface sensible heat")
        print("| σ | T [K] | " + " | ".join(COLS) + " |\n" + "|---" * (len(COLS) + 2) + "|")
        for k, s in enumerate(r.sig):
            cells = [f"{v[c][k]:+.2f}" for c in COLS[:-2]] + [f"{v['stor'][k]:+.4f}", f"{v['resid'][k]:+.0e}"]
            print(f"| {s:.3f} | {t[k]:.1f} | " + " | ".join(cells) + " |")
            rows.append([r.name, reg, f"{s:.6f}", f"{t[k]:.3f}"] + [f"{v[c][k]:.5g}" for c in COLS]
                        + [f"{r.mean(r.single[n], reg)[k]:.5g}" for n in GROUPS["num"]])
    low = r.sig > 0.9
    for name, sel in (("column", r.sig > 0), ("below sigma 0.9", low)):
        print(f"\nsums [W m-2], {name}\n| region | " + " | ".join(COLS[:-1]) + " | lw from the fluxes |\n"
              + "|---" * (len(COLS) + 1) + "|")
        for reg in r.weights:
            v = [float(r.mean((r.b[c] * r.wm2)[sel].sum(0), reg)) for c in COLS[:-1]]
            f = -float(r.mean(r.diag["olr"] - r.diag["rlus"] + r.diag["rlds"], reg))
            print(f"| {reg} | " + " | ".join(f"{x:+.2f}" for x in v) + (f" | {f:+.2f} |" if name == "column" else " | |"))
    print("\nsurface [W m-2] (+ into the surface: sw_abs, rlds; + out of it: rlus, shf, lhf)")
    keys = ["sw_abs", "rlds", "rlus", "shf", "lhf", "sfc_net", "snow_melt", "slab", "sfc_resid",
            "olr", "asr", "atm_stor", "dts"]
    print("| region | T_s [K] | T low [K] | " + " | ".join(keys) + " |\n" + "|---" * (len(keys) + 3) + "|")
    for reg in r.weights:
        s = surface(r, reg)
        print(f"| {reg} | {r.mean(r.ts, reg):.2f} | {r.mean(r.t, reg)[-1]:.2f} | "
              + " | ".join(f"{s[k]:.3f}" for k in keys) + " |")
    big = np.abs(r.b["resid"]).max()
    print(f"\nlargest |residual| at any level and column {big:.1e} K/day; largest |storage| {np.abs(r.b['stor']).max():.3f}")


def compare(r, old):
    ts = np.load(Path(old) / "climatology/mean_ts.npy").astype(float)
    w = r.weights["night side"]
    m = lambda x: (x * w).sum() / w.sum()
    lo = lambda x: np.where(w > 0, x, np.inf).min()
    print(f"\n{r.name} against {Path(old).name}: night mean T_s {m(r.ts):.2f} / {m(ts):.2f} K, "
          f"minimum {lo(r.ts):.2f} / {lo(ts):.2f} K; |difference| {abs(m(r.ts) - m(ts)):.2f}, {abs(lo(r.ts) - lo(ts)):.2f}")


SERIES = [("hor", "horizontal advection", "#2a78d6", "-"), ("ver", "vertical motion", "#1baf7a", "--"),
          ("bl", "boundary layer", "#eda100", "-"), ("lw", "longwave", "#4a3aa7", "-"),
          ("latent", "convection + condensation", "#e34948", ":"), ("num", "numerics", "#898781", ":")]


def figure(runs, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    regs = list(runs[0].weights)
    fig, ax = plt.subplots(len(regs), len(runs), figsize=(4.6 * len(runs), 2.9 * len(regs)), sharey=True,
                           sharex="row", squeeze=False)
    for i, reg in enumerate(regs):
        for j, r in enumerate(runs):
            a = ax[i, j]
            top = max(0, np.searchsorted(r.sig, 0.3) - 1)  # shown from sigma 0.3 down
            for key, name, col, ls in SERIES:
                x = r.b["conv"] + r.b["cond"] if key == "latent" else r.b[key]
                a.plot(r.mean(x, reg)[top:], r.sig[top:], ls, color=col, lw=2, label=name)
            a.axvline(0, color="#c3c2b7", lw=1, zorder=0)
            a.set_ylim(1.0, 0.3)
            a.grid(color="#e1e0d9", lw=0.6)
            for s in ("top", "right"):
                a.spines[s].set_visible(False)
            where = f" ({r.coldest[0]:.0f}° lat, {r.coldest[1]:.0f}° lon)" if reg == "coldest column" else ""
            a.set_title(f"{r.name}: {reg}{where}", fontsize=9, loc="left")
            if j == 0:
                a.set_ylabel("σ")
            if i == len(regs) - 1:
                a.set_xlabel("K per day")
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(path, dpi=130)
    print("figure:", path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", nargs="+")
    p.add_argument("--old", nargs="*", default=[])
    p.add_argument("--substellar", type=float, help="default: the run's own")
    p.add_argument("--fig")
    p.add_argument("--csv")
    a = p.parse_args()
    runs, rows = [Run(x, a.substellar) for x in a.run], []
    for r in runs:
        report(r, rows)
    for r, o in zip(runs, a.old):
        compare(r, o)
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run", "region", "sigma", "T_K"] + [f"{c}_K_day" for c in COLS] + GROUPS["num"])
            w.writerows(rows)
    if a.fig:
        figure(runs, a.fig)


if __name__ == "__main__":
    main()
