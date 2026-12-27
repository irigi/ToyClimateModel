#!/usr/bin/env python3
"""Heating of the polar air by layer and process, with the heating by the winds split into the zonal-mean
flow, standing waves and passing eddies (docs/plans/investigation-polar-air.md, P7 items 1 and 9).

  tools/polar_air_budget.py RUN [--days A B] [--minus RUN0 [--minus-days A B]] [--rows] [--csv F.csv] [--closure-only]

RUN is a folder of blocks (b*/climatology), consecutive segments of one run with `[climatology] heat_budget = true`
and `energy_flux`, or one run folder. Values are means over all blocks; "se" is the standard error of the block means.
Rings are full latitude circles, both hemispheres together (N and S apart in the csv).

Heating by the winds, W = horizontal advection + sigma-advection + adiabatic, is the model's own sum over every step.
  mmc    heating by the zonal- and time-mean flow, from [V] = [p_s v], [T] and [omega]; sigma-dot from continuity
  eddy   W - mmc
Apart from that, from the 6-hourly products, a direct estimate of the eddy part (flux convergence and kappa omega T / p;
sigma-dot p_s taken as omega, zero at the ground):
  sta_h, sta_v   standing waves (time mean minus zonal mean); tra_h, tra_v   passing eddies (deviation from the time mean)
  gap    eddy - (sta + tra): the test of the split
Units: K/day by level; W/m2 by layer, c_p p_s dsigma / g times the rate.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from night_heat_budget import GROUPS

DAY = 86400.0
LV = 2.5e6
LAYERS = [("above 0.2", 0.0, 0.2), ("0.2-0.4", 0.2, 0.4), ("0.4-0.65", 0.4, 0.65), ("0.65-0.9", 0.65, 0.9),
          ("below 0.9", 0.9, 1.0), ("column", 0.0, 1.0)]
RINGS = [("80-90", 80, 90), ("60-90", 60, 90), ("30-60", 30, 60), ("0-20", 0, 20)]
HEAT = ["bl", "lw", "sw", "conv", "cond", "num"]
NUM = GROUPS["num"]
SPLIT = ["mmc", "eddy", "sta_h", "sta_v", "tra_h", "tra_v", "gap"]
COLS = ["winds", "hor", "vadv", "adia"] + SPLIT + HEAT + NUM + ["stor", "resid"]


class Mean:
    """Time mean of one or several blocks: zonal means [lev][lat]; terms in K/day."""

    def __init__(self, dirs):
        sec = heat = 0.0
        n, prod, maps = 0, 0.0, 0.0
        self.resid_max, self.period = 0.0, []
        for d in dirs:
            c = Path(d) / "climatology"
            m = json.loads((c / "heat_budget.json").read_text())
            load = lambda x: np.load(c / f"heat_{x}.npy").astype(float)
            t = np.concatenate([load("terms"), load("storage")[None]])
            self.resid_max = max(self.resid_max, np.abs(t[-1] - t[:-1].sum(0)).max() * DAY)
            self.period.append((m["start_day"], m["end_day"]))
            x = np.concatenate([(t * DAY).reshape(-1, *t.shape[2:]), load("t"), load("ps")[None], load("ts")[None]])
            heat, sec = heat + x * m["seconds"], sec + m["seconds"]
            e = json.loads((c / "eflux.json").read_text())
            n += e["count"]
            prod = prod + np.load(c / "sums_eflux_sigma_zonal.npy")
            maps = maps + np.load(c / "sums_eflux_sigma_map.npy")
        meta = json.loads((Path(dirs[0]) / "meta.json").read_text())
        p = meta["planet"]
        self.a, self.g, self.cp, self.kappa = p["radius"], p["gravity"], p["cp"], p["gas_constant"] / p["cp"]
        self.sig, half = np.array(m["sigma"]), np.array(m["sigma_half"])
        self.half, self.dsig = half, np.diff(half)
        self.lat = np.array(m["lat_deg"])
        L, J = self.sig.size, self.lat.size
        self.w = np.array(meta["grid"]["weights"])
        self.w = 2 * self.w / self.w.sum()
        assert (np.diff(self.lat) < 0).all(), "rows north to south"
        self.mu_e = 1 - np.concatenate([[0], np.cumsum(self.w)])  # sin(lat) of the row edges
        self.mu_e[-1] = -1
        heat = heat / sec
        nt = len(m["terms"])
        self.maps3 = heat[: (nt + 1) * L].reshape(nt + 1, L, J, -1)
        self.t3 = heat[(nt + 1) * L:][:L]
        self.ps3, self.ts3 = heat[-2], heat[-1]
        self.names = m["terms"]
        unknown = set(self.names) - {x for v in GROUPS.values() for x in v}
        assert not unknown, unknown
        self.ps = self.ps3.mean(-1)
        z = self.maps3.mean(-1)
        zero = np.zeros((L, J))
        one = {n: z[self.names.index(n)] if n in self.names else zero for v in GROUPS.values() for n in v}
        r = {k: sum((one[n] for n in v), zero) for k, v in GROUPS.items()}
        r.update({k: one[k] for k in NUM})
        r["stor"] = z[-1]
        r["resid"] = z[-1] - z[:-1].sum(0)
        r["winds"] = r["hor"] + r["vadv"] + r["adia"]
        self.r = r
        self.t = self.t3.mean(-1)
        self.split(prod / n, maps / n)

    def div(self, e):
        """Divergence per row of a poleward flux given as f cos(lat) at the row edges."""
        return (e[:, :-1] - e[:, 1:]) / (self.a * self.w)

    def edge(self, x):
        """x [lev][lat] at the edges between the rows, linear in sin(lat); the end rows' values at the poles."""
        mu, e = np.sin(np.radians(self.lat)), self.mu_e[1:-1]
        a = (mu[:-1] - e) / (mu[:-1] - mu[1:])
        return np.concatenate([x[:, :1], x[:, :-1] * (1 - a) + x[:, 1:] * a, x[:, -1:]], axis=1)

    def flux_edge(self, f):
        """f cos(lat) at the edges. A poleward flux goes to zero with cos(lat) at the pole, so f/cos(lat) is
        interpolated and multiplied by cos^2 of the edge (zero at the poles)."""
        return self.edge(f / np.cos(np.radians(self.lat))) * (1 - self.mu_e ** 2)

    def split(self, prod, maps):
        w, v, t, phi, q = maps
        W, V, T = w.mean(-1), v.mean(-1), t.mean(-1)
        ps, sig, ds, half = self.ps, self.sig[:, None], self.dsig[:, None], self.half
        # zonal-mean flow, advective form: -div(V T) + T div V
        ve, te = self.flux_edge(V), self.edge(T)
        dv = self.div(ve)
        hor = -(self.div(ve * te) - T * dv) / ps
        # p_s sigma-dot at the half levels from continuity
        cum = np.concatenate([np.zeros((1, ps.size)), np.cumsum(dv * ds, axis=0)])
        sd = -cum + half[:, None] * cum[-1]
        dt = np.concatenate([np.zeros((1, ps.size)), np.diff(T, axis=0), np.zeros((1, ps.size))])
        vadv = -(sd[1:] * dt[1:] + sd[:-1] * dt[:-1]) / (2 * ds * ps)
        self.r["mmc"] = (hor + vadv + self.kappa * T * W / (sig * ps)) * DAY
        self.r["eddy"] = self.r["winds"] - self.r["mmc"]
        full = {"v": prod[3], "w": prod[0]}
        mean = {"v": (v * t).mean(-1), "w": (w * t).mean(-1)}
        zon = {"v": V * T, "w": W * T}
        for name, a, b in (("sta", mean, zon), ("tra", full, mean)):
            fw = a["w"] - b["w"]
            h = np.zeros((half.size, ps.size))
            x = (half[1:-1, None] - sig[:-1]) / (sig[1:] - sig[:-1])
            h[1:-1] = fw[:-1] * (1 - x) + fw[1:] * x
            self.r[name + "_h"] = -self.div(self.flux_edge(a["v"] - b["v"])) / ps * DAY
            self.r[name + "_v"] = (-np.diff(h, axis=0) / ds + self.kappa * fw / sig) / ps * DAY
        self.r["gap"] = self.r["eddy"] - sum(self.r[k] for k in ("sta_h", "sta_v", "tra_h", "tra_v"))
        # upward fluxes on the full levels [W/m2]: sensible heat of the eddies, latent heat of the eddies,
        # moist static energy of the zonal-mean flow relative to the ring is left out (not a flux of its own)
        up = -self.cp / self.g
        self.up = {"eddy cpT": up * (prod[0] - W * T), "standing part": up * (mean["w"] - W * T),
                   "eddy Lq": -LV / self.g * (prod[2] - W * q.mean(-1))}
        self.omega = W

    def ring(self, x, lo, hi, hemi=0):
        """Area mean over lo <= |lat| <= hi of x[...][lat] (hemi +1 north, -1 south, 0 both)."""
        a = np.abs(self.lat)
        w = self.w * ((a >= lo) & (a <= hi) & (self.lat * hemi >= 0))
        return (x * w).sum(-1) / w.sum()

    def layer(self, key, ring, layer, hemi=0):
        sel = (self.sig >= layer[1]) & (self.sig < layer[2])
        x = (self.r[key] * self.dsig[:, None] * self.ps * self.cp / self.g / DAY)[sel].sum(0)
        return self.ring(x, *ring[1:], hemi)


def blocks(path, days=None):
    """Block folders of a run, those within `days` = (first, last) if given; they must fill it exactly."""
    b = sorted(d for d in Path(path).glob("b*") if (d / "climatology/heat_budget.json").exists())
    if not b and days is None:
        return [Path(path)]
    span = lambda d: json.loads((d / "climatology/heat_budget.json").read_text())
    if days is not None:
        b = [d for d in b if span(d)["start_day"] > days[0] - 0.01 and span(d)["end_day"] < days[1] + 0.01]
        if not b or abs(span(b[0])["start_day"] - days[0]) > 0.01 or abs(span(b[-1])["end_day"] - days[1]) > 0.01:
            raise SystemExit(f"{path}: no blocks that fill days {days[0]:g}-{days[1]:g}")
    t = [json.loads((d / "climatology/heat_budget.json").read_text()) for d in b]
    long = [round(m["end_day"] - m["start_day"], 3) for m in t]
    gap = [abs(x["end_day"] - y["start_day"]) > 0.01 for x, y in zip(t, t[1:])]
    if len(set(long)) > 1 or any(gap):
        raise SystemExit(f"{path}: blocks are not equal and consecutive (unfinished?): "
                         + ", ".join(f"{m['start_day']:g}-{m['end_day']:g}" for m in t))
    return b


class Run:
    def __init__(self, path, days=None):
        self.name, d = Path(path).name, blocks(path, days)
        self.all, self.parts = Mean(d), [Mean([x]) for x in d] if len(d) > 1 else []
        self.label = f"{self.name} (days {self.all.period[0][0]:g}-{self.all.period[-1][1]:g})"

    def stat(self, f):
        """Value from the whole period and standard error from the blocks."""
        v = np.array([f(p) for p in self.parts])
        return f(self.all), v.std(0, ddof=1) / len(v) ** 0.5 if len(v) > 1 else np.nan * f(self.all)


def closure(r):
    m = r.all
    print(f"## {r.name}: {len(r.parts) or 1} blocks, days {m.period[0][0]:g}-{m.period[-1][1]:g}; largest |residual| "
          f"at any level, column and block {m.resid_max:.1e} K/day")
    for ring in RINGS:
        gap, big = np.abs(m.ring(m.r["gap"], *ring[1:])), np.abs(m.ring(m.r["eddy"], *ring[1:]))
        print(f"  {ring[0]}: |gap| largest {gap.max():.2f} K/day at sigma {m.sig[gap.argmax()]:.3f}; median {np.median(gap):.3f}; "
              f"largest |eddy| {big.max():.2f}")


def table(r, r0, rows, out):
    what = r.name if r0 is None else f"{r.name} minus {r0.name}"
    head = r.label if r0 is None else f"{r.label} minus {r0.label}"

    def stat(f):
        v, e = r.stat(f)
        if r0 is None:
            return v, e
        v0, e0 = r0.stat(f)
        return v - v0, np.hypot(e, e0)

    for ring in RINGS:
        print(f"\n### {head}, {ring[0]} deg [W/m2; se in brackets]")
        ts = [stat(lambda m: m.ring(m.ts3.mean(-1), *ring[1:], h)) for h in (0, 1, -1)]
        print("T_s {:.2f} ({:.2f}) K, north {:.2f} ({:.2f}), south {:.2f} ({:.2f})".format(*sum(ts, ())))
        print("| layer | T | " + " | ".join(COLS[:-1]) + " | warming | \n" + "|---" * (len(COLS) + 2) + "|")
        for lay in LAYERS:
            sel = (r.all.sig >= lay[1]) & (r.all.sig < lay[2])
            tm = lambda h: stat(lambda m: (m.ring(m.t, *ring[1:], h)[sel] * m.dsig[sel]).sum() / m.dsig[sel].sum())
            v = {k: stat(lambda m: m.layer(k, ring, lay)) for k in COLS}
            warm = sum(max(v[k][0], 0) for k in ["mmc", "eddy"] + HEAT)
            print(f"| {lay[0]} | {tm(0)[0]:.1f} ({tm(0)[1]:.1f}) | " + " | ".join(f"{v[k][0]:+.1f} ({v[k][1]:.1f})" for k in COLS[:-1])
                  + f" | {warm:.1f} |")
            for h, name in ((0, "both"), (1, "north"), (-1, "south")):
                y = [ts[(0, 1, -1).index(h)], tm(h)] + [stat(lambda m: m.layer(k, ring, lay, h)) for k in COLS]
                rows.append([what, ring[0], lay[0], name] + [f"{x:.3f}" for x, _ in y] + [f"{e:.3f}" for _, e in y])
        if out:
            print("| sigma | T | " + " | ".join(COLS[:-1]) + " |  [K/day]\n" + "|---" * (len(COLS) + 1) + "|")
            v = {k: stat(lambda m: m.ring(m.r[k], *ring[1:]))[0] for k in COLS}
            tt = stat(lambda m: m.ring(m.t, *ring[1:]))[0]
            for i, s in enumerate(r.all.sig):
                print(f"| {s:.3f} | {tt[i]:.1f} | " + " | ".join(f"{v[k][i]:+.2f}" for k in COLS[:-1]) + " |")
        print("upward flux by the eddies [W/m2] at sigma " + ", ".join(f"{e:g}" for e in (0.2, 0.4, 0.65, 0.9)))
        for k in r.all.up:
            x = [stat(lambda m: np.interp(e, m.sig, m.ring(m.up[k], *ring[1:]))) for e in (0.2, 0.4, 0.65, 0.9)]
            print(f"  {k}: " + ", ".join(f"{a:+.1f} ({b:.1f})" for a, b in x))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run")
    p.add_argument("--days", nargs=2, type=float, metavar=("A", "B"), help="only the blocks that fill these days")
    p.add_argument("--minus")
    p.add_argument("--minus-days", nargs=2, type=float, metavar=("A", "B"))
    p.add_argument("--rows", action="store_true", help="also every level, in K/day")
    p.add_argument("--csv")
    p.add_argument("--closure-only", action="store_true", help="only the tests of the budget, no term")
    a = p.parse_args()
    if bool(a.minus) and bool(a.days) != bool(a.minus_days) or a.minus_days and not a.minus:
        p.error("with --minus give the days of both runs or of neither; --minus-days needs --minus")
    r = Run(a.run, a.days)
    r0 = Run(a.minus, a.minus_days) if a.minus else None
    for x in (r, r0) if r0 else (r,):
        closure(x)
    if a.closure_only:
        return
    rows = []
    table(r, r0, rows, a.rows)
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run", "ring", "layer", "hemisphere", "ts_K", "T_K"] + [f"{c}_W_m2" for c in COLS]
                       + [f"se_{c}" for c in ["ts", "T"] + COLS])
            w.writerows(rows)


if __name__ == "__main__":
    main()
