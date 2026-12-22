#!/usr/bin/env python3
"""Vertical and poleward fluxes of moist static energy m = cp T + phi + L q from a run with
`[climatology] energy_flux` (crates/toyclim-core/src/climatology/energy_flux.rs).

  tools/mse_flux.py RUN [--layer LO HI]...      layers in hPa (default: 400 600)

Vertical: the globally integrated upward flux -(1/g) int omega m dA [PW], mass-weighted over the layer:
total, time-mean flow, eddies (total - mean, deviations from the time mean) and the dry / latent split.
int omega dA is not exactly zero in the samples, so the arbitrary constant in m enters: the flux is given
raw and with the global mean of omega removed. Resolved winds only.
Poleward: 2 pi a cos(lat) sum_k dsigma_k [p_s v m]_k / g, with the net column mass flux removed, beside
the transport implied by ASR - OLR. Surface: the energy budget by latitude. L = 2.5e6 J/kg (water).
"""
import argparse
import json
from pathlib import Path

import numpy as np

L = 2.5e6
PW = 1e15


def half_levels(full):
    """Half levels from the model's full levels: ln full = ln h1 - alpha, alpha = 1 - h0/(h1-h0) ln(h1/h0)
    (primitive/vertical.rs), ln 2 at the top."""
    h = [0.0, 2.0 * full[0]]
    for f in full[1:]:
        a, lo, hi = h[-1], f, 2.0
        for _ in range(200):
            x = 0.5 * (lo + hi)
            y = np.log(x) - 1.0 + a / (x - a) * np.log(x / a)
            lo, hi = (x, hi) if y < np.log(f) else (lo, x)
        h.append(0.5 * (lo + hi))
    assert abs(h[-1] - 1.0) < 1e-6, h[-1]
    return np.array(h)


class Run:
    def __init__(self, run):
        self.dir = Path(run) / "climatology"
        self.meta = json.loads((Path(run) / "meta.json").read_text())
        e = json.loads((self.dir / "eflux.json").read_text())
        self.n = e["count"]
        self.pressures = np.array(e["pressures_pa"])
        self.sets = {s: [np.load(self.dir / f"sums_eflux_{s}_{k}.npy") / self.n for k in ("zonal", "map")]
                     for s in ("sigma", "p")}
        self.lat = np.array(self.meta["grid"]["lat"])
        w = np.array(self.meta["grid"]["weights"])
        self.w = w / w.sum()
        p = self.meta["planet"]
        self.cp, self.g, self.a = p["cp"], p["gravity"], p["radius"]
        self.area = 4 * np.pi * self.a ** 2
        self.dsig = np.diff(half_levels(self.meta["sigma"]))

    def flux(self, s, flow):
        """Zonal means [total/mean flow][dry/latent][surface][lat] of omega x (flow 0) or V x (flow 1)."""
        z, m = self.sets[s]
        f = m[flow]
        return np.array([[self.cp * z[3 * flow] + z[3 * flow + 1], L * z[3 * flow + 2]],
                         [(f * (self.cp * m[2] + m[3])).mean(-1), (f * L * m[4]).mean(-1)]])

    def vertical(self):
        """Global upward flux [total/mean][dry/latent][surface] in W, raw and corrected, and omega."""
        m = self.sets["p"][1]
        x = self.flux("p", 0)
        om = (m[0].mean(-1) * self.w).sum(-1)
        ref = np.array([((self.cp * m[2] + m[3]).mean(-1) * self.w).sum(-1),
                        (L * m[4].mean(-1) * self.w).sum(-1)])
        raw = -(x * self.w).sum(-1) / self.g * self.area
        return raw, raw + om * ref / self.g * self.area, om

    def layer(self, x, lo, hi):
        """Mass-weighted (trapezoid) mean of x[..., surface] over lo..hi [hPa]."""
        q = self.pressures / 100
        i = np.where((q >= lo - 0.01) & (q <= hi + 0.01))[0]
        if len(i) < 2 or abs(q[i[0]] - lo) > 0.01 or abs(q[i[-1]] - hi) > 0.01:
            raise SystemExit(f"layer {lo:g}-{hi:g} hPa is not covered by the saved surfaces")
        y, d = x[..., i], np.diff(q[i])
        return ((y[..., 1:] + y[..., :-1]) / 2 * d).sum(-1) / d.sum()

    def poleward(self):
        """Northward transport [total/mean][dry/latent][lat] in W, column mass flux removed."""
        m = self.sets["sigma"][1]
        x = self.flux("sigma", 1)
        ds = self.dsig[:, None]
        net = (ds * m[1].mean(-1)).sum(0)
        ref = np.array([(ds * (self.cp * m[2] + m[3]).mean(-1)).sum(0), (ds * L * m[4].mean(-1)).sum(0)])
        circ = 2 * np.pi * self.a * np.cos(self.lat) / self.g
        return ((x * ds).sum(-2) - net * ref) * circ

    def zonal_map(self, name):
        return np.load(self.dir / f"mean_{name}.npy").astype(float).mean(-1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--layer", nargs=2, type=float, action="append", metavar=("LO", "HI"))
    a = ap.parse_args()
    r = Run(a.run)
    raw, cor, om = r.vertical()
    print(f"{r.n} samples; global integral of the upward MSE flux [PW]")
    print("layer [hPa]       form        total  mean flow  eddies |  dry  latent (total)")
    for lo, hi in a.layer or [(400.0, 600.0)]:
        for name, x in (("raw", raw), ("omega_0", cor)):
            y = r.layer(x, lo, hi) / PW
            t, m = y.sum(1)
            print(f"{lo:6g}-{hi:<6g} {name:>9} {t:12.2f} {m:9.2f} {t - m:9.2f} | {y[0, 0]:7.2f} {y[0, 1]:7.2f}")
    print("global mean omega on the surfaces [Pa/s]:", " ".join(f"{x:.1e}" for x in om))
    po = r.poleward() / PW
    net = r.zonal_map("asr") - r.zonal_map("olr")
    net = net - (net * r.w).sum()
    # northward transport across the row edges, then to the rows' centres (rows run north to south)
    assert r.lat[0] > r.lat[-1], "rows north to south"
    edge = -np.concatenate([[0], np.cumsum(net * r.w)]) * r.area / PW
    imp = 0.5 * (edge[1:] + edge[:-1])
    names = [n for n in ("rsds", "rlds", "rlus", "shf", "lhf", "sfc_net", "ts") if (r.dir / f"mean_{n}.npy").exists()]
    print("\n   lat  northward MSE [PW]: total   mean  eddies  implied(ASR-OLR) | " + " ".join(f"{n:>8}" for n in names))
    t = po.sum(1)
    cols = [r.zonal_map(n) for n in names]
    for j, y in enumerate(np.degrees(r.lat)):
        print(f"{y:6.1f} {'':18}{t[0, j]:7.2f} {t[1, j]:6.2f} {t[0, j] - t[1, j]:7.2f} {imp[j]:12.2f}      | "
              + " ".join(f"{c[j]:8.2f}" for c in cols))


if __name__ == "__main__":
    main()
