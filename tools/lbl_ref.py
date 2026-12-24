"""Line-by-line clear-sky longwave, the reference of the longwave repair (docs/plans/lw-dry-repair.md, sections 5 and 9).

    .rrtmg/bin/python tools/lbl_ref.py table HITRAN_DIR OUT_DIR [i/n [AER_DIR [c|h|hc]]]

N2 + CO2 + H2O, 0-3000 cm-1. Written from the standard expressions; nothing copied. Differences from tools/lbl_moist.py:
- lines: self-broadening of H2O and CO2 (HITRAN gamma_self, the temperature exponent of air for both) and the pressure shift;
- 0.5 hPa - 13 bar (30 pressures, ratio 1.42) and 130-350 K (10 temperatures); interpolation linear in ln p and 1/T;
- grid 0.0005 cm-1 in 500-850 cm-1, 0.0025 elsewhere; 2200-3000 cm-1 added, with the N2-N2 fundamental;
- CO2-CO2 collision-induced absorption (HITRAN 2024, 1-750 and 1150-1850 cm-1).
H2O: lines cut at 25 cm-1 without pedestal + MT_CKD 4.3. CO2: with AER_DIR as LBLRTM v12.17 has it (coupled lines, pedestal, continuum; plan, 10.5), else HITRAN
lines just cut at 25 cm-1 (the state of section 9.2). N2-N2: HITRAN 2021. CO2 is left out in 0-430 and 2500-3000 cm-1. Self-broadening is linear between vmr 0 and 0.1 (exact in the wings), tabulated from 100 hPa down.
Layers: `source="iso"`, one temperature per layer (as the model's solver); `source="lev"`, temperature varying inside a layer
between its edges (as RRTMG: Planck function between layer and edge value with weight 1 - 2 (1/tau - T/(1 - T))).
No scattering, no other gas; beyond 3000 cm-1 transparent."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from lbl_dry import C2, C, KB, NA, SB, ISO_M, cia_on, planck, read_cia
MH2O = {"1": 18.010565, "2": 20.014811, "3": 19.01478, "4": 19.01674}
SEG = [(0.0, 430.0, 0.0025, "h"), (430.0, 500.0, 0.0025, "hc"), (500.0, 850.0, 0.0005, "hc"), (850.0, 1150.0, 0.0025, "hc"),
       (1150.0, 1800.0, 0.0025, "hc"), (1800.0, 2500.0, 0.0025, "hc"), (2500.0, 3000.0, 0.0025, "h")]
PN = 50.0 * 1.42 ** np.arange(30)
TN = np.array([130.0, 150, 170, 190, 210, 235, 260, 290, 325, 350])
PS0 = int(np.searchsorted(PN, 1e4) - 1)  # first pressure of the self-broadened tables
XS = 0.1
EDGES = np.array([10, 350, 500, 630, 700, 820, 980, 1080, 1180, 1390, 1480, 1800, 2080, 2250, 2380, 2600, 3250.0])  # RRTMG's bands
W, DC = 0.5, 0.05


def grid(s, fine=1.0):
    a, b, d, _ = SEG[s]
    d = d * fine
    return a + d * (np.arange(int(round((b - a) / d))) + 0.5)


def read_lines(d, gas):
    out, iso = [], ISO_M if gas == "c" else MH2O
    for f in sorted(pathlib.Path(d).glob(("co2" if gas == "c" else "h2o") + "_*.par")) + (sorted(pathlib.Path(d).glob("sw_co2_2150.par")) if gas == "c" else []):
        for s in f.open():
            nu, i = float(s[3:15]), float(s[15:25])
            if nu < 3030 and i > 1e-27 and s[2] in iso:
                out.append((nu, i, float(s[35:40]), float(s[40:45]), float(s[45:55]), float(s[55:59]), float(s[59:67]), iso[s[2]]))
    return np.unique(np.array(out), axis=0)


TCPL = np.array([200.0, 250.0, 296.0, 340.0])  # temperatures of the coupling coefficients (AER line file)
AER_ISO = dict(zip("1234567890", (ISO_M.get(k, 44.0) for k in "1234567890")))


def read_aer(f, lo=400.0, hi=3030.0, smin=1e-27, iso=AER_ISO):
    """Lines of an AER line file v3.9 (100 characters; a second record with 4 pairs (Y, G) where the last field is -1): as `read_lines`,
    then Y [1/atm] at the four temperatures. G is 0 throughout for CO2."""
    out, want = [], None
    for s in open(f, encoding="latin-1"):
        if s[0] in ">%":
            continue
        if want:
            if want is not True:
                want[8:] = [float(s[a:a + 13]) for a in (2, 26, 50, 74)]
            want = None
            continue
        c = s[98:100].strip() == "-1"
        nu, i = float(s[3:15]), float(s[15:25].replace("D", "E"))
        if lo < nu < hi and i > smin and s[2] in iso:
            out.append([nu, i, float(s[35:40]), float(s[40:45]), float(s[45:55]), float(s[55:59]), float(s[59:67]), iso[s[2]], 0.0, 0.0, 0.0, 0.0])
            want = out[-1] if c else None
        else:
            want = True if c else None
    return np.array(out)


def co2_continuum(f, nu, t):
    """CO2 continuum of MT_CKD (2.5 onwards, in contnm.f90 of LBLRTM v12.17), cm2 per molecule at 1013 hPa and temperature t; read from the file."""
    import re
    s = open(f, encoding="latin-1").read()
    b = s[s.index("BLOCK DATA BFCO2"):s.index("end block data BFCO2")]
    num = lambda x: [float(v) for v in re.findall(r"\d\.\d+(?:[eE][-+]\d+)?", x)]
    F = np.array([v for m in re.finditer(r"DATA F\d{4}/(.*?)/", b, re.S) for v in num(m.group(1))])
    w = -4.0 + 2.0 * np.arange(len(F))
    fac = np.array(num(re.search(r"DATA XFACCO2/(.*?)/", s, re.S).group(1)))
    td = np.array(num(re.search(r"tdep_bandhead\(i\),i=1196,1220\)/(.*?)/", s, re.S).group(1)))
    assert len(F) == 5003 and len(fac) == 500 and len(td) == 25
    F[1002:1502] *= fac  # 2000-2998 cm-1
    F[1195:1220] *= (t / 246.0) ** td
    return np.interp(nu, w, F) * 1e-20 * (296.0 / t) * nu * np.tanh(C2 * nu / (2 * t))


class Gas:
    """aer: directory with 02_CO2 and contnm.f90. CO2 then has first-order line coupling, the pedestal of LBLRTM taken off
    ((2 - d2/625) times the value at 25 cm-1) and the MT_CKD continuum put on; couple=False leaves the coupling out."""

    def __init__(self, hitran, gas, aer=None, couple=True):
        self.aer = pathlib.Path(aer) if aer and gas == "c" else None
        self.gas, self.ln = gas, read_lines(hitran, gas) if not self.aer else read_aer(self.aer / "02_CO2")
        if self.aer and not couple:
            self.ln[:, 8:] = 0
        self.q = np.loadtxt(pathlib.Path(hitran) / ("q7.txt" if gas == "c" else "q1.txt")).T

    def k(self, nu, t, p, x=0.0, cut=25.0):
        """cm2 per molecule on the uniform grid nu; H2O without the pedestal."""
        from scipy.special import wofz
        ln = self.ln[(self.ln[:, 0] > nu[0] - cut) & (self.ln[:, 0] < nu[-1] + cut)]
        n0, s0, ga, gs, el, na, de, m = ln.T[:8]
        qr = np.interp(296.0, *self.q) / np.interp(t, *self.q)
        s = s0 * qr * np.exp(-C2 * el * (1 / t - 1 / 296.0)) * -np.expm1(-C2 * n0 / t) / -np.expm1(-C2 * n0 / 296.0)
        gl = (ga * (1 - x) + gs * x) * p / 101325.0 * (296.0 / t) ** na
        n0 = n0 + de * p / 101325.0
        sg = n0 * np.sqrt(KB * t * NA / (m * 1e-3)) / C
        dnu = nu[1] - nu[0]
        co = np.arange(nu[0] - 1, nu[-1] + 1 + DC, DC)
        kc, k = np.zeros(co.size), np.zeros(nu.size)
        off, nf = np.arange(-int(cut / DC), int(cut / DC) + 1), int(W / dnu)
        of = np.arange(-nf, nf + 1)
        ic, i0 = np.rint((n0 - co[0]) / DC).astype(int), np.rint((n0 - nu[0]) / dnu).astype(int)
        ped = s * gl / np.pi / (cut**2 + gl**2) if self.gas == "h" or self.aer else np.zeros(len(n0))
        yl = np.zeros(len(n0))
        if self.aer:
            j = min(max(np.searchsorted(TCPL, t) - 1, 0), 2)
            yl = (ln[:, 8 + j] + (ln[:, 9 + j] - ln[:, 8 + j]) * (t - TCPL[j]) / (TCPL[j + 1] - TCPL[j])) * p / 101325.0
        step = max(50, int(2e6 / max(of.size, off.size)))
        for a in range(0, len(n0), step):
            b = slice(a, a + step)
            ii = ic[b, None] + off
            z = co[0] + ii * DC - n0[b, None]
            y = (s[b] * gl[b] / np.pi)[:, None] / (np.maximum(np.abs(z), W) ** 2 + gl[b, None] ** 2) - ped[b, None] * (1 if not self.aer else np.maximum(2 - z * z / cut**2, 0))
            if self.aer:
                y *= 1 + z * (yl[b] / gl[b])[:, None]
            ok = (ii >= 0) & (ii < co.size)
            kc += np.bincount(ii[ok], y[ok], co.size)
            b = np.arange(a, min(a + step, len(n0)))
            b = b[(n0[b] > nu[0] - W) & (n0[b] < nu[-1] + W)]
            if not len(b):
                continue
            ii = i0[b, None] + of
            z = nu[0] + ii * dnu - n0[b, None]
            v = wofz((z + 1j * gl[b, None]) / (sg[b, None] * np.sqrt(2)))
            y = s[b, None] * (v.real + yl[b, None] * v.imag) / (sg[b, None] * np.sqrt(2 * np.pi)) - (s[b] * gl[b] / np.pi)[:, None] / (W * W + gl[b, None] ** 2) * (1 + z * (yl[b] / gl[b])[:, None])
            ok = (ii >= 0) & (ii < nu.size) & (np.abs(z) <= W)
            k += np.bincount(ii[ok], y[ok], nu.size)
        k += np.interp(nu, co, kc)
        if self.aer:
            c = co2_continuum(self.aer / "contnm.f90", nu, t) * (p / 101300.0)
            k += c
            self.low = float((k < 0.01 * c).mean())  # share of points where first-order coupling gives (nearly) negative absorption
            return np.maximum(k, 0.01 * c)
        return np.maximum(k, 1e-40)


    def wing(self, nu, t, p, cut=25.0, far=500.0):
        """What the lines add between `cut` and `far` from their centres (Lorentz, on a 1 cm-1 grid)."""
        n0, s0, ga, gs, el, na, de, m = self.ln.T[:8]
        s = s0 * np.interp(296.0, *self.q) / np.interp(t, *self.q) * np.exp(-C2 * el * (1 / t - 1 / 296.0)) * -np.expm1(-C2 * n0 / t) / -np.expm1(-C2 * n0 / 296.0)
        a = s * ga * p / 101325.0 * (296.0 / t) ** na / np.pi
        x = np.arange(np.floor(nu[0]), np.ceil(nu[-1]) + 1)
        h = np.arange(0.5, 3100)
        b = np.bincount(n0.astype(int), a, h.size)  # strengths summed in 1 cm-1 bins: exact enough 25 cm-1 away
        d = np.abs(x[:, None] - h)
        return np.interp(nu, x, ((d > cut) & (d <= far)) / d**2 @ b)


def table(hitran, out, i=0, n=1, aer=None, gases="hc"):
    out = pathlib.Path(out)
    out.mkdir(exist_ok=True, parents=True)
    G = {g: Gas(hitran, g, aer) for g in gases}
    jobs = [(s, g, j, x) for s, a in enumerate(SEG) for g in a[3] if g in gases for j in range(len(TN)) for x in (0, 1) if not (x and g == "h" and TN[j] < 230)]
    for s, g, j, x in sorted(jobs, key=lambda a: (a[0] != 2, a))[i::n]:
        nu, P = grid(s), PN[PS0:] if x else PN
        m = np.empty((len(P), nu.size), np.float32)
        for a, p in enumerate(P):
            m[a] = np.log(G[g].k(nu, TN[j], p, XS * x))
        np.save(out / f"{g}{s}_{j}_{x}.npy", m)
        print(s, g, j, x, getattr(G[g], "low", ""), flush=True)


def read_cc(f):
    """CO2-CO2: (temperature, wavenumber, k) of the two bands below 3000 cm-1 that have a temperature series."""
    sets, cur = [], None
    for s in open(f):
        if "CO2-CO2" in s:
            x = s.split()
            cur = [float(x[1]), float(x[4]), []]
            sets.append(cur)
        elif len(s.split()) >= 2:
            cur[2].append(tuple(map(float, s.split()[:2])))
    out = []
    for lo, hi in ((0, 10), (1149, 1151)):
        u = {t: np.array(d) for a, t, d in sets if lo <= a <= hi}
        out.append([(t, u[t]) for t in sorted(u)])
    return out


def interp_t(ts, k, t):
    t = np.clip(t, ts[0], ts[-1])
    j = min(np.searchsorted(ts, t, "right") - 1, len(ts) - 2)
    f = (t - ts[j]) / (ts[j + 1] - ts[j])
    return (1 - f) * k[j] + f * k[j + 1]


class Ref:
    """cut_co2: where the CO2 lines end, 25 cm-1 or more. fine: factor on the grid step, only with direct=True (absorption computed at each layer's own state). ckd: another version of the MT_CKD file."""

    def __init__(self, tab, hitran, direct=False, fine=1.0, cut_co2=25.0, ckd=None, aer=None, couple=True):
        import netCDF4
        h = pathlib.Path(hitran)
        self.direct, self.cut = direct, cut_co2
        self.nu = [grid(s, fine if direct else 1.0) for s in range(len(SEG))]
        self.tab = pathlib.Path(tab) if tab else None
        self.K = {} if direct else {f.stem: np.load(f, mmap_mode="r") for f in self.tab.glob("*.npy")}
        self.G = {g: Gas(hitran, g, aer, couple) for g in "hc"} if direct else None
        self.W = Gas(hitran, "c") if cut_co2 > 25 and not direct else None
        d = netCDF4.Dataset(ckd or next(h.glob("ckd/*/data/*.nc")))
        self.w, self.ckd = np.asarray(d["wavenumbers"][:], float), [np.asarray(d[x][:], float) for x in ("self_absco_ref", "for_absco_ref", "self_texp")]
        rot, fun = read_cia(h / "N2-N2_2021.cia")
        self.cia = [(rot, 0, 800, 2)] + [(fun, 1900, 2800, 2)] + [(b, lo, hi, 0) for b, lo, hi in zip(read_cc(h / "CO2-CO2_2024.cia"), (0, 1100), (800, 1900))]
        x, g = np.polynomial.legendre.leggauss(4)
        self.mu, self.wt = 0.5 * (x + 1), 0.25 * g * (x + 1)
        self.memo = {}

    def lines(self, s, g, t, p, x, sl):
        if self.direct:
            x = round(x, 2) if g == "c" else x  # so that 400 and 800 ppm share their CO2 lines
            key = (s, g, round(t, 6), round(p, 4), round(x, 9))
            if key not in self.memo:
                self.memo[key] = self.G[g].k(self.nu[s], t, p, x, self.cut if g == "c" else 25.0).astype(np.float32)
            return self.memo[key][sl]
        u = np.clip(t, TN[0], TN[-1])
        j = min(np.searchsorted(TN, u, "right") - 1, len(TN) - 2)
        f = (1 / u - 1 / TN[j]) / (1 / TN[j + 1] - 1 / TN[j])
        def at(z, i0, j):
            y = np.clip(np.log(p / PN[0]) / np.log(1.42), i0, len(PN) - 1.0001) - i0
            i, r = int(y), y - int(y)
            m = self.K[f"{g}{s}_{j}_{z}"]  # ln k
            return (1 - r) * m[i, sl] + r * m[i + 1, sl]
        def both(z, i0):
            return np.exp((1 - f) * at(z, i0, j) + f * at(z, i0, j + 1))
        k = both(0, 0)
        if g == "c" and self.cut > 25:
            k = k + self.W.wing(self.nu[s][sl], t, p, 25.0, self.cut)
        if x > 1e-5 and p > PN[PS0] and not (g == "h" and TN[j] < 230):
            k += (both(1, PS0) - k) * (x / XS)
        return k

    def fluxes(self, ph, t, q, ts, co2=4e-4, g=9.80616, source="iso", tl=None, n2n2=True, h2o=True, emis=1.0):
        """Dict: up, dn at the half levels (top first), olr and dns by RRTMG band. co2: volume mixing ratio in dry air.
        emis: emissivity of the ground, one value; it reflects the rest equally in all directions."""
        L = len(t)
        p, air = 0.5 * (ph[1:] + ph[:-1]), np.diff(ph) / g
        q = q if h2o else 0 * q
        vm = q / 0.622 / (1 + q * (1 / 0.622 - 1))
        nw = air * q / 18.015e-3 * NA / 1e4
        nd = air * (1 - q) / ((1 - co2) * 28.965e-3 + co2 * 44.0095e-3) * NA / 1e4
        dens = p * (1 - vm) / (KB * t) / 1e6
        up, dn = np.zeros(L + 1), np.zeros(L + 1)
        bo, bd = np.zeros(18), np.zeros(18)
        inside = 0.0
        for s, nua in enumerate(self.nu):
            d = nua[1] - nua[0]
            for a in range(0, nua.size, 40000):
                sl = slice(a, a + 40000)
                nu = nua[sl]
                cs, cf, nt = (np.interp(nu, self.w, y) for y in self.ckd)
                cias = [(n, *cia_on(sets, nu)) for sets, lo, hi, n in self.cia if nu[0] < hi and nu[-1] > lo and (n2n2 or n == 0) and (co2 > 0 or n)]
                tau = np.zeros((L, nu.size), np.float32)
                for k in range(L):
                    if co2 > 0 and "c" in SEG[s][3]:
                        tau[k] += self.lines(s, "c", t[k], p[k], co2 * (1 - vm[k]), sl) * (nd[k] * co2)
                    if q[k] > 0:
                        rad = nu * np.tanh(C2 * nu / (2 * t[k])) * (p[k] / 101300.0) * (296.0 / t[k])
                        con = (cs * (296.0 / t[k]) ** nt * vm[k] + cf * (1 - vm[k])) * rad
                        tau[k] += (self.lines(s, "h", t[k], p[k], vm[k], sl) + con) * nw[k]
                    for n, tc, kc in cias:
                        x = 1 - co2 if n else co2
                        tau[k] += interp_t(tc, kc, t[k]) * (dens[k] * nd[k] * x * x)
                B = np.stack([planck(nu, x) for x in t]).astype(np.float32)
                BL = np.stack([planck(nu, x) for x in tl]).astype(np.float32) if source == "lev" else None
                bs = planck(nu, ts).astype(np.float32)
                ib = np.searchsorted(EDGES, nu)
                inside += d * bs.sum(dtype=float)
                ang, ref = [], np.zeros_like(bs)
                for mu, w in zip(self.mu, self.wt):
                    y = tau / mu
                    tr = np.exp(-y)
                    fn = None
                    if source == "lev":
                        fn = np.where(y < 1e-2, y / 6, 1 - 2 * (1 / np.maximum(y, 1e-9) - tr / np.maximum(1 - tr, 1e-9)))
                    i = np.zeros_like(bs)
                    for k in range(L):
                        e = B[k] if BL is None else B[k] + (BL[k + 1] - B[k]) * fn[k]
                        i = i * tr[k] + e * (1 - tr[k])
                        dn[k + 1] += 2 * w * d * i.sum(dtype=float)
                    bd += 2 * w * d * np.bincount(ib, i, 18)
                    ref += 2 * w * i
                    ang.append((w, tr, fn))
                for w, tr, fn in ang:
                    i = (emis * bs + (1 - emis) * ref).astype(np.float32)
                    up[L] += 2 * w * d * i.sum(dtype=float)
                    for k in range(L - 1, -1, -1):
                        e = B[k] if BL is None else B[k] + (BL[k] - B[k]) * fn[k]
                        i = i * tr[k] + e * (1 - tr[k])
                        up[k] += 2 * w * d * i.sum(dtype=float)
                    bo += 2 * w * d * np.bincount(ib, i, 18)
        if self.direct and len(self.memo) > 1000:
            self.memo.clear()
        return dict(up=up + emis * (SB * ts**4 - inside), dn=dn, olr=bo[1:17], dns=bd[1:17])


if __name__ == "__main__":
    i, n = map(int, sys.argv[4].split("/")) if len(sys.argv) > 4 else (0, 1)
    table(sys.argv[2], sys.argv[3], i, n, *sys.argv[5:7])
