"""The hot corner with much CO2 on seen dry columns (docs/plans/lw-dry-repair.md, 10.24). Changes nothing.   .rrtmg/bin/python tools/lw_hot_co2.py"""
import pathlib, sys, warnings
import numpy as np
warnings.simplefilter("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lw_judge as j
from lw_diagnose import CONSTANTS, FIX, ends
from lw_fewband import BANDS, Form, constants

c, strengths = constants(CONSTANTS)
rows = []
for s in ("fit", "held"):
    z = dict(np.load(FIX / f"columns/{s}.npz"))
    ps = z["ph"][:, -1]
    k = np.nonzero((z["pw"] < 0.01) & (ps >= 0.3e5 * 0.9999) & (ps <= 3e5 * 1.0001))[0]
    y = {a: v[k] for a, v in z.items()}
    R = [np.load(FIX / f"ref/{s}/{i}.npz") for i in k]
    for ppm in (0, 400, 1600, 3200, 10000):
        if not all(f"c{ppm}_iso" in r.files for r in R):
            continue
        ref = np.array([r[f"c{ppm}_iso"][1, -1] for r in R])
        new = Form(y["ph"], y["t"], y["q"], y["ts"], y["g"], strengths).fluxes(c, ppm * 1e-6)[:, 1, -1] - ref
        old = j.Today().fluxes(y, ppm * 1e-6)[:, 1, -1] - ref
        u = y["ph"][:, -1] / y["g"] * ppm * 1e-6 * 44.0095 / 28.97
        rows += [(s, int(i), str(y["kind"][n]), ps[i] / 1e5, y["t"][n, -1], y["g"][n], ppm, u[n], new[n], old[n], ref[n]) for n, i in enumerate(k)]
u16 = {(r[0], r[1]): r[7] for r in rows if r[6] == 1600}
corner = sorted({(r[0], r[1]) for r in rows if r[4] > 300 and u16[r[0], r[1]] > 25})
print("1. SEEN DRY COLUMNS IN THE CORNER (air at the ground > 300 K, > 25 kg m-2 of CO2 at 1600 ppm): error down at the ground, round 5 | today [W m-2]; limit 12 for the largest")
for a in corner:
    x = [r for r in rows if r[:2] == a]
    print("  %-4s %3d %-7s %.2f bar %.0f K %.0f kg m-2: " % (*a, x[0][2], x[0][3], x[0][4], u16[a]) + "  ".join("%d ppm %+.1f | %+.1f" % (r[6], r[8], r[9]) for r in x))
print("\n   largest over ALL seen dry columns, 0/400/1600 ppm:")
for s in ("fit", "held"):
    for n, i in (("round 5", 8), ("today", 9)):
        r = max((r for r in rows if r[0] == s and r[6] <= 1600), key=lambda r: abs(r[i]))
        print("   %-4s %-7s %+.1f (column %d, %d ppm); columns beyond 12: %d of %d" % (s, n, r[i], r[1], r[6], len({q[1] for q in rows if q[0] == s and q[6] <= 1600 and abs(q[i]) > 12}), len({q[1] for q in rows if q[0] == s})))

z = {a: v[73:74] for a, v in np.load(FIX / "columns/fit.npz").items()}
r = np.load(FIX / "ref/fit/73.npz")
f = Form(z["ph"], z["t"], z["q"], z["ts"], z["g"], strengths)
full, co2 = ends(f, c, 1.6e-3)[0, 1], ends(f, c, 1.6e-3, n2=0.0)[0, 1]
F, C, N = r["c1600_bands"][1], r["only1600_bands"][1], r["c0_bands"][1]
print("\n2. COLUMN 73, 1600 ppm, down at the ground by interval [W m-2]\n   %-11s %9s %9s %9s | %12s %12s %9s | %s" % ("", "form", "lbl", "error", "CO2 alone:", "form", "lbl", "lbl N2-N2 alone"))
for b, (lo, hi) in enumerate(BANDS):
    print("   %4d-%-6d %9.2f %9.2f %+9.2f | %12s %12.2f %9.2f | %.2f" % (lo, hi, full[b], F[b], full[b] - F[b], "", co2[b], C[b], N[b]))
out = np.array([lo >= 850 or hi <= 500 for lo, hi in BANDS])
print("   all         %9.2f %9.2f %+9.2f | CO2 alone, outside 500-850: form %.2f, lbl %.2f" % (full.sum(), F.sum(), (full - F).sum(), co2[out].sum(), C[out].sum()))

print("\n3. ALL SEEN DRY COLUMNS, round 5, error down against CO2 amount and air temperature at the ground: largest |error| (number of columns x amounts; beyond 12)")
T, U = (0, 240, 270, 290, 300, 310, 330), (0.001, 5, 15, 25, 40, 60, 100, 1000)
print("   kg m-2      " + "".join("%16s" % ("%d-%d K" % x) for x in zip(T, T[1:])))
for a, b in zip(U, U[1:]):
    cells = []
    for lo, hi in zip(T, T[1:]):
        e = [r[8] for r in rows if a <= r[7] < b and lo <= r[4] < hi]
        cells.append("%16s" % ("-" if not e else "%+.1f (%d; %d)" % (max(e, key=abs), len(e), sum(abs(x) > 12 for x in e))))
    print("   %5g-%-7g" % (a if a > 0.01 else 0, b) + "".join(cells))
print("   all cases beyond 8 W m-2:")
for r in sorted((r for r in rows if abs(r[8]) > 8), key=lambda r: -r[8]):
    print("   %-4s %3d %-7s %.2f bar %.0f K %6d ppm %6.1f kg m-2  round 5 %+.1f  today %+.1f" % (r[0], r[1], r[2], r[3], r[4], r[6], r[7], r[8], r[9]))
