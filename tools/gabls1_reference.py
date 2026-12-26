"""Reference numbers of the GABLS1 stable boundary layer case (docs/plans/stable-column.md).

    python3 tools/gabls1_reference.py [DATA]

DATA is the folder pre_GABLS of the authors' archive dades_gabls.tar (address in the plan; not in git).
Reads published results only, never a run of our own model. Prints: the last hour of every published
column model and of the large-eddy mean (LES, 3.125 m); the large-eddy profile with its standard
deviation; our own layers in this case, and the large-eddy profile averaged over them.
"""
import os
import sys

import numpy as np

DATA = "/home/blue-whale/Projects/ToyClimateModel/out/papers/gabls1_data/dat_GABLS/pre_GABLS"
# L26, lowest half levels (crates/toyclim-core/src/primitive/vertical.rs)
HALF = [0.74438289, 0.83102123, 0.90330029, 0.95599746, 0.9851122, 1.0]
RD, CP, G, PS = 287.04, 1004.64, 9.81, 101320.0
T_HOUR9 = 265.0 - 0.25 * 8.5  # surface, mean of the ninth hour


def read(root, name):
    rows = []
    with open(os.path.join(root, name + ".dat"), errors="replace") as f:
        for line in f:
            try:
                v = [float(x) for x in line.split()]
            except ValueError:
                continue
            if len(v) >= 3:
                rows.append(v)
    widths = [len(r) for r in rows]
    n = max(set(widths), key=widths.count)
    a = np.array([r for r in rows if len(r) == n])
    a[a < -9e6] = np.nan
    return a


def theta0(z):
    return 265.0 + 0.01 * np.maximum(np.asarray(z, float) - 100.0, 0.0)


def models(root):
    print("model        z1 [m] n<400 angle1  jet z  jet U |  U50  U100 |  th50   th100  th200 | last hour: h  u*  -wth | -wth mean 0-8.5 h")
    for f in sorted(os.listdir(root)):
        if not f.startswith("A_") or "desviacio" in f:
            continue
        n = f[2:-4]
        a = read(root, "A_" + n)
        a = a[np.argsort(a[:, 0])]
        a = a[a[:, 0] > 0.2]
        z, u, v, t = a[:, :4].T
        s = np.hypot(u, v)
        i = np.nanargmax(np.where(z < 450, s, np.nan))
        e = read(root, "E_" + n)
        m = (e[:, 0] >= 28800) & (e[:, 0] <= 32400)
        q = e[m].mean(0)
        x = np.arange(0.0, 30600.0, 60.0)
        w = np.interp(x, e[:, 0], e[:, 2]).mean()
        at = lambda y, h: np.interp(h, z, y)
        print(f"{n:12s} {z[0]:5.2f} {int((z <= 400).sum()):5d} {np.degrees(np.arctan2(v[0], u[0])):6.1f} {z[i]:6.0f} {s[i]:6.2f} |"
              f" {at(s, 50):5.2f} {at(s, 100):5.2f} | {at(t, 50):.2f} {at(t, 100):.2f} {at(t, 200):.2f} |"
              f" {q[1]:6.1f} {q[3]:.3f} {-q[2]:.4f} | {-w:.4f}")


def les(root):
    a, s, c, d = (read(root, k) for k in ("A_LES", "A_desviacioLES", "C_LES", "C_desviacioLES"))
    print("\nLES mean and standard deviation\n    z      U   sd(u)  angle     theta       -uw             -wth")
    for h in (3, 10, 25, 50, 58, 100, 116, 150, 175, 200, 232):
        g = lambda m, i: np.interp(h, m[:, 0], m[:, i])
        print(f"{h:5d} {np.hypot(g(a, 1), g(a, 2)):6.2f} {g(s, 1):6.2f} {np.degrees(np.arctan2(g(a, 2), g(a, 1))):6.1f}"
              f"  {g(a, 3):.2f} {g(s, 3):.2f}  {-g(c, 1):.4f} {g(d, 1):.4f}  {-g(c, 3):.5f} {g(d, 3):.5f}")
    e, f = read(root, "E_LES"), read(root, "E_desviacioLES")
    m = e[:, 0] >= 28800
    print("last half hour in the file (8 to 8.5 h): h, wth, u*, L =", e[m].mean(0)[1:], "sd", f[m].mean(0)[1:])
    return a


def own_grid(a):
    dz = 0.05
    z = np.arange(0.0, 3000.0, dz)
    exner = 1 - np.r_[0.0, np.cumsum(G / CP / theta0(z[:-1] + dz / 2) * dz)]
    sigma = exner ** (CP / RD)
    height = lambda s: float(np.interp(-s, -sigma, z))
    half = [height(s) for s in HALF][::-1]
    print("\nour layers (L26) in the initial state: from, to, full level; LES mean over the layer: u, v, U, theta; theta at the start")
    for i, (s1, s2) in enumerate(zip(HALF[::-1][1:], HALF[::-1][:-1])):
        full = height(s2 * np.exp(-(1 - s1 / (s2 - s1) * np.log(s2 / s1))))
        lo, hi = half[i], half[i + 1]
        x = np.linspace(lo, hi, 4001)
        # above the file (275 m) the state is still the initial one
        col = lambda k, low, top: np.where(x > a[-1, 0], top, np.interp(x, np.r_[0.1, a[:, 0]], np.r_[low, a[:, k]])).mean()
        u, v, t = col(1, 0.0, 8.0), col(2, 0.0, 0.0), col(3, T_HOUR9, theta0(x))
        print(f"{lo:7.1f} {hi:7.1f} {full:7.1f} | {u:5.2f} {v:5.2f} {np.hypot(u, v):5.2f} {t:.2f} | {theta0(x).mean():.2f}")
    # what the stress rule (5 % of the surface value, / 0.95) gives if a profile (1 - z/H)^1.5 is known only at our interfaces
    for h in (145.0, 177.0, 209.0):
        top = 0.95 * h / (1 - 0.05 ** (2 / 3))
        r = max(1 - half[1] / top, 0.0) ** 1.5
        z5 = half[1] + (r - 0.05) / r * (half[2] - half[1])
        print(f"h {h:.0f} m: stress left at {half[1]:.0f} m {r:.2f}; the rule on our interfaces reads {z5 / 0.95:.0f} m")


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else DATA
    models(root)
    own_grid(les(root))
