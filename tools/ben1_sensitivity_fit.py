"""Longwave values for the sensitivity run R2 of THAI Ben 1 (progress entry 2026-12-23, plan): NOT a default.

    .rrtmg/bin/python tools/ben1_sensitivity_fit.py TAB CIA OURS.npz

The dry constants of our longwave (lw_rest a, lw_rest_strong a and d = 0, lw_strong_share, lw_window d_w, lw_n) are set so that the
scheme matches the line-by-line fluxes (N2-N2 included) of generic dry 400 ppm columns at 1 bar: isothermal 180-300 K and dry
adiabats of 210-305 K with a 160-215 K top. Ben 1's own columns are not used, only printed as a check. The vapour terms stay."""
import sys, pathlib
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ben1_columns import CP, ours_lw
from lbl_dry import Lbl

L = Lbl(sys.argv[1], sys.argv[2])
z = np.load(sys.argv[3])
p = 0.5 * (L.half[1:] + L.half[:-1])
cols = [(np.full(26, float(T)), float(T)) for T in range(180, 301, 30)]
cols += [(np.maximum(T * p ** (296.7 / CP), top), float(T)) for T in (210, 240, 270, 305) for top in (160.0, 215.0) if top < T]
ref = np.array([[u[0], d[-1]] for u, d in (L.fluxes(L.half * 1e5, t, ts) for t, ts in cols)])
PH = [L.half * 1e5] * len(cols)


def knobs(x):
    a, s, sh, dw, n = np.exp(x[0]), np.exp(x[1]), 1 / (1 + np.exp(-x[2])), np.exp(x[3]), x[4]
    return f"lw_rest = [{a:.6g}, 24.6202, 518.083, 0.0]\nlw_rest_strong = [{s:.6g}, 30.9345, 19261.6, 0.0]\nlw_strong_share = {sh:.6g}\nlw_window = [0.0, 346.427, 2046.88, {dw:.6g}]\nlw_n = {n:.6g}\n" + (
        f"lw_co2_strat = [{x[5]:.6g}, {np.exp(x[6]):.6g}, 1000.0]\n" if len(x) > 5 else "")


def res(x):
    o, d, _ = ours_lw(PH, [c[0] for c in cols], [c[1] for c in cols], knobs(x))
    return np.concatenate([o - ref[:, 0], d - ref[:, 1]])


now = np.concatenate([a - b for a, b in zip(ours_lw(PH, [c[0] for c in cols], [c[1] for c in cols])[:2], ref.T)])
if "--co2-strat" in sys.argv:  # the existing key for the CO2 band (Jeevanjee et al. 2021 form; p_D fixed at 10 hPa), l and kappa0 free
    s = least_squares(res, [-1.5, 0.0, -1.0, -3.0, 0.9, 9.5, 3.9], diff_step=1e-3, x_scale=[1, 1, 1, 1, 0.5, 3, 1], bounds=([-8, -6, -6, -9, 0.0, 4, 0], [3, 6, 4, 2, 2.0, 10.4, 9]))
else:
    s = least_squares(res, [-1.5, 2.0, -1.0, -3.0, 0.45], diff_step=1e-3, bounds=([-8, -3, -6, -9, 0.0], [2, 6, 3, 2, 2.0]))
print(knobs(s.x))
k = len(cols)
for name, r in (("defaults", now), ("R2", s.fun)):
    print("%-9s OLR rms %.2f max %.2f | down rms %.2f max %.2f" % (name, np.sqrt((r[:k] ** 2).mean()), np.abs(r[:k]).max(), np.sqrt((r[k:] ** 2).mean()), np.abs(r[k:]).max()))
print("\ncheck on Ben 1's own columns (not fitted)   OLR: default R2 ref | down: default R2 ref")
o0, d0, _ = ours_lw(z["ph"], z["t"], z["ts"])
o1, d1, _ = ours_lw(z["ph"], z["t"], z["ts"], knobs(s.x))
for i, n in enumerate(z["names"]):
    u, d = L.fluxes(z["ph"][i], z["t"][i], float(z["ts"][i]))
    print("%-28s %6.1f %6.1f %6.1f | %6.1f %6.1f %6.1f" % (n, o0[i], o1[i], u[0], d0[i], d1[i], d[-1]))
