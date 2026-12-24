"""Starlight absorbed by the air of THAI Ben 1: our formula, line-by-line CO2 with a 2600 K blackbody and with BT-Settl.

    .rrtmg/bin/python tools/ben1_starlight.py OURS.npz HITRAN_DIR SPECTRUM.txt [SPECTRUM.txt ...]

Day-half mean column of our final state, 400 ppm CO2, albedo 0.3, 900 W m-2. Global mean = S/2 int mu A(mu) dmu. Lines 600-10000 cm-1
(HITRAN, Voigt, cut at 25 cm-1), one pass down and the reflected part up at diffusivity 1.66; no scattering, no collision-induced
absorption. Plan and limits: docs/progress.md, entry "2026-12-23 (2)"."""
import json, pathlib, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import lbl_dry as l
from lbl_moist import lines
from ben1_columns import BIN, G

z = np.load(sys.argv[1])
w, day = z["all_w"], z["all_day"].astype(bool)
ww = w[day] / w[day].sum()
ph, t, ts = (ww[:, None] * z["all_ph"][day]).sum(0), (ww[:, None] * z["all_t"][day]).sum(0), (ww * z["all_ts"][day]).sum()
S, ALB = 900.0, 0.3
x, g = np.polynomial.legendre.leggauss(8)
mu, wm = 0.5 * (x + 1), 0.5 * g


def ours(ph, t):
    cols = [dict(p_half=ph.tolist(), t=t.tolist(), q=[0.0] * len(t), ts=float(ts), albedo=[ALB, ALB], s0=S * m, mu0=m, t_eff=2600.0, co2_ppm=400.0, gravity=G) for m in mu]
    with tempfile.TemporaryDirectory() as d:
        k, c = pathlib.Path(d) / "k", pathlib.Path(d) / "c"
        k.write_text("")
        c.write_text(json.dumps(cols))
        r = json.loads(subprocess.run([BIN, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, check=True).stdout)
    return 0.5 * sum(a * q["sw_atm"] for a, q in zip(wm, r))


DNU = 0.005
nu = 600 + DNU * (np.arange(int(9400 / DNU)) + 0.5)
q = np.loadtxt(pathlib.Path(sys.argv[2]) / "q7.txt")
import lbl_moist
lbl_moist.NUMAX = 1e4
a = lines(sys.argv[2], "co2")
rows = []
for f in sorted(pathlib.Path(sys.argv[2]).glob("sw_co2_*.par")):
    for s in f.open():
        if float(s[15:25]) > 1e-26:
            rows.append((float(s[3:15]), float(s[15:25]), float(s[35:40]), float(s[45:55]), float(s[55:59]), l.ISO_M.get(s[2], 44.0)))
ln = np.unique(np.concatenate([a, np.array(rows)]), axis=0)
print(len(ln), "lines", flush=True)
tau = np.zeros(nu.size)
p = 0.5 * (ph[1:] + ph[:-1])
for k in range(len(t)):
    qr = np.interp(296.0, *q.T) / np.interp(t[k], *q.T)
    tau += l.ksum(nu, DNU, ln, qr, t[k], p[k], 25.0) * 4e-4 * (ph[k + 1] - ph[k]) / G / 28.0134e-3 * l.NA / 1e4


def absorbed(f):
    """f: fraction of the star's energy per cm-1 on nu."""
    out = 0.0
    for m, c in zip(mu, wm):
        T = np.exp(-tau / m)
        A = 1 - T + ALB * T * (1 - np.exp(-1.66 * tau))
        out += 0.5 * S * c * m * (f * A).sum() * DNU
    return out


c2 = 1.4387769
bb = 15 / np.pi**4 * (c2 / 2600.0) ** 4 * nu**3 / np.expm1(c2 * nu / 2600.0)
o = ours(ph, t)
L = {"blackbody": absorbed(bb)}
print("share of the energy inside 600-10000 cm-1: blackbody %.3f" % (bb.sum() * DNU))
for f in sys.argv[3:]:
    d = np.loadtxt(f)
    d = d[d[:, 0] > 100]
    tot = np.trapezoid(d[:, 1], d[:, 0])
    F = np.interp(1e8 / nu, d[:, 0], d[:, 1] / tot) * 1e8 / nu**2
    L[pathlib.Path(f).name] = absorbed(F)
    print(f, "energy inside %.3f, sigma T^4 of the file %.0f K" % (F.sum() * DNU, (tot * 1e-3 / 5.670374e-8) ** 0.25))
print("global mean absorbed by the air [W m-2]: ours %.1f" % o, {k: round(v, 2) for k, v in L.items()})
