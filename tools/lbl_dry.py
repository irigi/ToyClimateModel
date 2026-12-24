"""Line-by-line longwave of a dry N2 + CO2 column (reference for the cold dry air of THAI Ben 1).

    python tools/lbl_dry.py table HITRAN_DIR OUT_DIR [--split 1] [--dnu 0.001] [--cut 25] [--regions 0,1,2]

Written here from the standard expressions; nothing copied. Lines: HITRAN (hitran.org/lbl/api, all CO2 isotopologues;
air-broadened Voigt profile, self-broadening and pressure shift neglected at 400 ppm, partition function of
12C16O2 for every isotopologue, Q file q7.txt). N2-N2: HITRAN collision-induced absorption N2-N2_2021.cia
(rotation-translation band 70-400 K; fundamental near 2330 cm-1). No scattering; surface emissivity 1.
`table` writes ln k(nu, T) per layer of the model's L26 levels (each split in `split` parts) at p_s = 1 bar;
`Lbl` integrates columns on those levels: isothermal layers, 4-point Gauss quadrature over the zenith angle.
Outside the three CO2 regions only N2-N2 absorbs."""
import argparse, pathlib, re
import numpy as np

SB, H, C, KB, NA = 5.670374419e-8, 6.62607015e-34, 2.99792458e8, 1.380649e-23, 6.02214076e23
C2 = 100 * H * C / KB  # cm K
REGIONS = [(500.0, 850.0), (880.0, 1120.0), (2200.0, 2420.0)]
SMIN = [1e-26, 1e-27, 1e-24]
TNODES = np.array([150.0, 170, 190, 210, 235, 260, 290, 325])
G, MAIR = 9.12, 28.0134e-3
ISO_M = {"1": 43.98983, "2": 44.993185, "3": 45.994076, "4": 44.994045, "5": 46.997431, "6": 45.9974}
W = 0.5  # cm-1: half-width of the fine window


def levels(split=1):
    src = (pathlib.Path(__file__).resolve().parent.parent / "crates/toyclim-core/src/primitive/vertical.rs").read_text()
    h = np.array([float(x) for x in re.findall(r"[0-9.eE+-]+", re.search(r"L26_HALF: \[f64; 27\] = \[(.*?)\];", src, re.S).group(1))])
    if split > 1:
        h = np.unique(np.concatenate([np.linspace(a, b, split + 1) for a, b in zip(h[:-1], h[1:])]))
    return h


def planck(nu, t):
    """pi B in W m-2 per cm-1."""
    x = C2 * nu / t
    return np.pi * 2e8 * H * C * C * nu**3 / np.expm1(np.maximum(x, 1e-12))


def grid(r, dnu):
    a, b = REGIONS[r]
    return a + dnu * (np.arange(int(round((b - a) / dnu))) + 0.5)


def read_lines(d, lo, hi, smin):
    out = []
    for f in sorted(pathlib.Path(d).glob("co2_*.par")):
        for s in f.open():
            nu = float(s[3:15])
            if lo - 25 < nu < hi + 25 and float(s[15:25]) > smin:
                out.append((nu, float(s[15:25]), float(s[35:40]), float(s[45:55]), float(s[55:59]), ISO_M.get(s[2], 44.0)))
    return np.unique(np.array(out), axis=0)


def ksum(nu, dnu, ln, qr, t, p, cut):
    """cm2 per molecule on the fine grid. Smooth wing kernel on a coarse grid + Voigt correction within W."""
    from scipy.special import wofz
    n0, s0, ga, el, na, m = ln.T
    s = s0 * qr * np.exp(-C2 * el * (1 / t - 1 / 296.0)) * -np.expm1(-C2 * n0 / t) / -np.expm1(-C2 * n0 / 296.0)
    gl = ga * p / 101325.0 * (296.0 / t) ** na
    sg = n0 * np.sqrt(KB * t * NA / (m * 1e-3)) / C
    dc = 0.05
    co = np.arange(nu[0] - 1, nu[-1] + 1 + dc, dc)
    kc = np.zeros(co.size)
    nc = int(cut / dc)
    off = np.arange(-nc, nc + 1)
    ic = np.rint((n0 - co[0]) / dc).astype(int)
    nf = int(W / dnu)
    of = np.arange(-nf, nf + 1)
    i0 = np.rint((n0 - nu[0]) / dnu).astype(int)
    k = np.zeros(nu.size)
    for a in range(0, len(n0), 2000):
        b = slice(a, a + 2000)
        ii = ic[b, None] + off
        x = co[0] + ii * dc - n0[b, None]
        y = (s[b] * gl[b] / np.pi)[:, None] / (np.maximum(np.abs(x), W) ** 2 + gl[b, None] ** 2)
        ok = (ii >= 0) & (ii < co.size)
        kc += np.bincount(ii[ok], y[ok], co.size)
        ii = i0[b, None] + of
        x = nu[0] + ii * dnu - n0[b, None]
        z = (x + 1j * gl[b, None]) / (sg[b, None] * np.sqrt(2))
        y = s[b, None] * wofz(z).real / (sg[b, None] * np.sqrt(2 * np.pi)) - (s[b] * gl[b] / np.pi)[:, None] / (W * W + gl[b, None] ** 2)
        ok = (ii >= 0) & (ii < nu.size) & (np.abs(x) <= W)
        k += np.bincount(ii[ok], y[ok], nu.size)
    return np.maximum(k + np.interp(nu, co, kc), 1e-40)


def table(a):
    h = levels(a.split)
    p = 0.5e5 * (h[1:] + h[:-1])
    q = np.loadtxt(pathlib.Path(a.hitran) / "q7.txt")
    out = pathlib.Path(a.out)
    out.mkdir(exist_ok=True, parents=True)
    for r in map(int, a.regions.split(",")):
        nu = grid(r, a.dnu)
        ln = read_lines(a.hitran, *REGIONS[r], SMIN[r])
        print("region", REGIONS[r], "lines", len(ln), "points", nu.size, flush=True)
        for j, t in enumerate(TNODES):
            qr = np.interp(296.0, *q.T) / np.interp(t, *q.T)
            k = np.stack([np.log(ksum(nu, a.dnu, ln, qr, t, x, a.cut)).astype(np.float32) for x in p])
            np.save(out / f"r{r}_t{j}.npy", k)
            print(" T", t, flush=True)
    np.savez(out / "meta.npz", half=h, dnu=a.dnu, cut=a.cut)


def read_cia(f):
    sets, cur = [], None
    for s in open(f):
        if "N2-N2" in s:
            x = s.split()
            cur = [float(x[1]), float(x[2]), float(x[4]), []]
            sets.append(cur)
        elif len(s.split()) >= 2:
            cur[3].append(tuple(map(float, s.split()[:2])))
    rot = [(t, np.array(d)) for a, b, t, d in sets if a == 0.0]
    fun = [(t, np.array(d)) for a, b, t, d in sets if 1900 < a < 2100]
    return rot, fun


def cia_on(sets, nu):
    ts = np.array([t for t, _ in sets])
    return ts, np.stack([np.interp(nu, d[:, 0], np.maximum(d[:, 1], 0), left=0, right=0) for _, d in sets])


class Lbl:
    def __init__(self, tab, cia, co2=4e-4):
        m = np.load(pathlib.Path(tab) / "meta.npz")
        self.half, self.co2 = m["half"], co2
        rot, fun = read_cia(cia)
        self.seg = []
        for r in range(len(REGIONS)):
            fs = [pathlib.Path(tab) / f"r{r}_t{j}.npy" for j in range(len(TNODES))]
            if fs[0].exists():
                nu = grid(r, float(m["dnu"]))
                self.seg.append((nu, float(m["dnu"]), [np.load(f, mmap_mode="r") for f in fs]))
        e = [(0.0, 500.0, 0.5), (850.0, 880.0, 0.5), (1120.0, 2200.0, 1.0), (2420.0, 3500.0, 1.0)]
        for a, b, d in e:
            self.seg.append((np.arange(a + d / 2, b, d), d, None))
        self.cia = []
        for nu, _, _ in self.seg:
            self.cia.append(cia_on(rot if nu[0] < 1500 else fun, nu))
        x, w = np.polynomial.legendre.leggauss(4)
        self.mu, self.wt = 0.5 * (x + 1), 0.25 * w * (x + 1)  # sum wt = integral of mu = 1/2

    def fluxes(self, ph, t, ts, n2n2=True, lines=True):
        """Up and down fluxes at the half levels (top first), W m-2, integrated; ph must follow the table's levels."""
        L = len(t)
        up, dn = np.zeros(L + 1), np.zeros(L + 1)
        p = 0.5 * (ph[1:] + ph[:-1])
        ncol = np.diff(ph) / G / MAIR * NA / 1e4  # molecules cm-2
        ndens = p / (KB * t) / 1e6  # cm-3
        for (nu, d, kt), (tc, kc) in zip(self.seg, self.cia):
            for a in range(0, nu.size, 60000):
                s = slice(a, a + 60000)
                tau = np.zeros((L, nu[s].size), np.float32)
                for k in range(L):
                    if kt is not None and lines:
                        x = np.clip(t[k], TNODES[0], TNODES[-1])
                        j = min(np.searchsorted(TNODES, x, "right") - 1, len(TNODES) - 2)
                        f = (1 / x - 1 / TNODES[j]) / (1 / TNODES[j + 1] - 1 / TNODES[j])
                        tau[k] += np.exp((1 - f) * kt[j][k, s] + f * kt[j + 1][k, s]) * (ncol[k] * self.co2)
                    if n2n2:
                        x = np.clip(t[k], tc[0], tc[-1])
                        j = min(np.searchsorted(tc, x, "right") - 1, len(tc) - 2)
                        f = (x - tc[j]) / (tc[j + 1] - tc[j])
                        tau[k] += ((1 - f) * kc[j, s] + f * kc[j + 1, s]) * (ndens[k] * ncol[k] * 0.9996**2)
                b = np.stack([planck(nu[s], x) for x in t]).astype(np.float32)
                bs = planck(nu[s], ts).astype(np.float32)
                for mu, w in zip(self.mu, self.wt):
                    tr = np.exp(-tau / mu)
                    i = np.zeros_like(bs)
                    for k in range(L):
                        i = i * tr[k] + b[k] * (1 - tr[k])
                        dn[k + 1] += 2 * w * d * i.sum(dtype=float)
                    i = bs.copy()
                    up[L] += 2 * w * d * i.sum(dtype=float)
                    for k in range(L - 1, -1, -1):
                        i = i * tr[k] + b[k] * (1 - tr[k])
                        up[k] += 2 * w * d * i.sum(dtype=float)
        rest = SB * ts**4 - up[L]  # beyond 3500 cm-1 and quadrature error: transparent
        assert abs(rest) < 5e-3 * SB * ts**4, rest
        return up + rest, dn


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("hitran")
    ap.add_argument("out")
    ap.add_argument("--split", type=int, default=1)
    ap.add_argument("--dnu", type=float, default=0.001)
    ap.add_argument("--cut", type=float, default=25.0)
    ap.add_argument("--regions", default="0,1,2")
    table(ap.parse_args())
