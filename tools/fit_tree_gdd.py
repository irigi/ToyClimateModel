"""Fit of the four unpublished constants of the season-aware tree form (owner decision on questions 43-45 of
2026-12-16, ruling 5; PV, question 37). An Earth-only fit, logged in docs/tuning.md; the constants are an
assumption (docs/papers/vecode.md). Result of 2026-12-16: rms 0.158, "large" by the rule below, so the owner's stop
applied: nothing is in the code (question 47).

Form: the structure of Brovkin et al. (2002, Global Biogeochem. Cycles 16, 1139), Appendix A, eq. (A11), in the
growing degree-days above 0 C, G (K d), and the annual precipitation P (mm/yr):

    f(G, P) = f_max (1 - exp(-c (G - G_min))) P^a / (P^a + a_for (G - G_min)^2 exp(b (G - G_min))),  G > G_min
    f = 0                                                                                             G <= G_min

with the published f_max = 0.95 and G_min = 800 K d (Table 3). c, a, a_for, b are listed there as "const."
without values; Cramer et al. (2001) and Brovkin et al. (2006), both read in full on 2026-12-16 (owner's
copies), do not give them either. They are fitted here by least squares to the form of Brovkin, Ganopolski &
Svirezhev (1997, Ecol. Model. 101, 251), eq. (2), the model's present form, over Earth's present land:

  - climate: reference/derived/t42 (NCEP/NCAR 2 m temperature 1991-2020 and GPCP 1991-2020 monthly means on the
    T42 grid; tools/fetch_reference.py); land = cells with land fraction >= 0.5;
  - T = annual mean of the 12 months, G = 365.25 d x mean over the months of max(T_m - 273.15 K, 0), P = 365.25 x
    mean daily rate (as `surface/vegetation/climate.rs` computes them from 12 equal parts);
  - cost: area-weighted sum of (f_new - f_1997)^2 over the land cells; several starts, the best kept.

Rule stated before the first fit (owner's stop: "the tree fit leaves a large difference to the 1997 form on
Earth's land"): area-weighted rms difference over land <= 0.10 is close; > 0.15 is large (stop and report);
in between is reported as it is.

    .rrtmg/bin/python -I tools/fit_tree_gdd.py [--out docs/papers/tree_gdd_fit.json]
"""
import argparse
import json
import pathlib

import numpy as np
from scipy.optimize import least_squares

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / "reference" / "derived" / "t42"
F_MAX, G_MIN = 0.95, 800.0
# Brovkin et al. (1997) eq. (2), p. 257
B97 = {"t_min": -15.0, "alpha": 3.0, "a": 2.6e6, "beta": 0.45, "gamma": 0.155}


def f1997(t_c, p):
    x = t_c - B97["t_min"]
    pa = p ** B97["alpha"]
    f = F_MAX * (1 - np.exp(-B97["beta"] * x)) * pa / (pa + B97["a"] * np.exp(B97["gamma"] * x))
    return np.where((x > 0) & (p > 0), f, 0.0)


def fgdd(g, p, c, a, a_for, b):
    x = np.maximum(g - G_MIN, 0.0)
    pa = p ** a
    with np.errstate(over="ignore", invalid="ignore"):
        f = F_MAX * (1 - np.exp(-c * x)) * pa / (pa + a_for * x * x * np.exp(b * x))
    return np.where((x > 0) & (p > 0), np.nan_to_num(f), 0.0)


def climate():
    tas = np.load(REF / "tas.npy").astype(float)
    pr = np.load(REF / "pr.npy").astype(float)  # mm/day
    land = np.load(REF / "land.npy").astype(float)
    lat = np.linspace(90, -90, tas.shape[1] + 2)[1:-1]  # weights only; Gaussian latitudes are close enough
    try:
        import json as _j
        m = _j.loads((ROOT / "out" / "p5" / "H" / "gates" / "gate_a" / "meta.json").read_text())
        w_lat = np.asarray(m["grid"]["weights"])
    except OSError:
        w_lat = np.cos(np.radians(lat))
    t = tas.mean(axis=0) - 273.15
    g = 365.25 * np.maximum(tas - 273.15, 0).mean(axis=0)
    p = 365.25 * pr.mean(axis=0)
    sel = land >= 0.5
    w = np.broadcast_to(w_lat[:, None], land.shape)
    return t[sel], g[sel], p[sel], w[sel]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    t, g, p, w = climate()
    target = f1997(t, p)
    sw = np.sqrt(w / w.sum())

    def resid(x):
        c, ae, lafor, b = x
        return sw * (fgdd(g, p, c, ae, np.exp(lafor), b) - target)

    best = None
    for c0 in (1e-4, 1e-3, 1e-2):
        for a0 in (2.0, 3.0, 4.0):
            for b0 in (-1e-3, 0.0, 1e-3):
                for la0 in (0.0, 5.0, 10.0):
                    try:
                        r = least_squares(resid, [c0, a0, la0, b0], bounds=([1e-6, 0.5, -30, -0.02], [1.0, 8.0, 40, 0.02]))
                    except ValueError:
                        continue
                    if best is None or r.cost < best.cost:
                        best = r
    c, ae, lafor, b = best.x
    fit = fgdd(g, p, c, ae, np.exp(lafor), b)
    d = fit - target
    rms = float(np.sqrt(np.sum(w * d * d) / w.sum()))
    mad = float(np.sum(w * np.abs(d)) / w.sum())
    # forest share (f > 0.5) agreement, area-weighted
    agree = float(np.sum(w * ((fit > 0.5) == (target > 0.5))) / w.sum())
    res = {"c": c, "a": ae, "a_for": float(np.exp(lafor)), "b": b, "f_max": F_MAX, "g_min": G_MIN,
           "n_cells": int(len(t)), "rms": rms, "mean_abs": mad, "max_abs": float(np.max(np.abs(d))),
           "mean_1997": float(np.sum(w * target) / w.sum()), "mean_new": float(np.sum(w * fit) / w.sum()),
           "forest_class_agreement": agree,
           "verdict": "close" if rms <= 0.10 else ("large" if rms > 0.15 else "between")}
    # where they differ most: cold-mean, warm-summer cells and cold oceanic cells
    big = np.argsort(-np.abs(d))[:8]
    res["largest"] = [{"t_mean_c": float(t[i]), "gdd0": float(g[i]), "p_mm": float(p[i]), "f1997": float(target[i]),
                       "f_new": float(fit[i])} for i in big]
    print(json.dumps(res, indent=1))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
