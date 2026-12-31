"""Line-by-line clear-sky longwave with water vapour, CO2 and N2-N2 (extends tools/lbl_dry.py to the model Earth).

    python tools/lbl_moist.py table HITRAN_DIR OUT_DIR [--gas co2|h2o]

One uniform grid 0-2200 cm-1 at 0.0025 cm-1; ln k on 25 pressures (ratio 1.3, 2-1080 hPa) and 8 temperatures, interpolated
linearly in ln p and 1/T. H2O: HITRAN lines (4 isotopologues, Voigt, air broadening; self-broadening of the lines
neglected), cut at 25 cm-1 with the pedestal removed, plus the MT_CKD 4.3 continuum (self and foreign; Mlawer et al. 2012,
Phil. Trans. R. Soc. A 370, 2520; formula as in the guide of the release: C (296/T)^n vmr p/1013 (296/T) nu tanh(c2 nu/2T)).
CO2: lines cut at 25 cm-1. N2-N2: HITRAN 2021, applied to the whole air (O2 for N2). No ozone, CH4, N2O, scattering.
Beyond 2200 cm-1 the air is transparent (at most 1.5 W m-2 of emission at 300 K)."""
import argparse, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import lbl_dry as l
from lbl_dry import C2, KB, NA, SB, cia_on, planck, read_cia

DNU, NUMAX = 0.0025, 2200.0
PN = 200.0 * 1.3 ** np.arange(25)
TN = l.TNODES
G = 9.80616
NU = DNU * (np.arange(int(NUMAX / DNU)) + 0.5)
MH2O = {"1": 18.010565, "2": 20.014811, "3": 19.01478, "4": 19.01674}


def lines(d, gas):
    out = []
    for f in sorted(pathlib.Path(d).glob(gas + "_*.par")):
        for s in f.open():
            nu, i = float(s[3:15]), float(s[15:25])
            if nu < NUMAX + 25 and i > (1e-26 if gas == "co2" else 1e-27):
                m = (l.ISO_M if gas == "co2" else MH2O).get(s[2], 44.0)
                out.append((nu, i, float(s[35:40]), float(s[45:55]), float(s[55:59]), m))
    return np.unique(np.array(out), axis=0)


def pedestal(ln, qr, t, p):
    """The constant Lorentz value at 25 cm-1 summed over the lines within 25 cm-1."""
    n0, s0, ga, el, na, m = ln.T
    s = s0 * qr * np.exp(-C2 * el * (1 / t - 1 / 296.0)) * -np.expm1(-C2 * n0 / t) / -np.expm1(-C2 * n0 / 296.0)
    gl = ga * p / 101325.0 * (296.0 / t) ** na
    c = np.concatenate([[0], np.cumsum(s * gl / np.pi / (625 + gl**2))])
    return c[np.searchsorted(n0, NU + 25)] - c[np.searchsorted(n0, NU - 25)]


def table(a):
    out = pathlib.Path(a.out)
    out.mkdir(exist_ok=True, parents=True)
    ln = lines(a.hitran, a.gas)
    q = np.loadtxt(pathlib.Path(a.hitran) / ("q7.txt" if a.gas == "co2" else "q1.txt"))
    print(a.gas, len(ln), "lines", flush=True)
    for j, t in enumerate(TN):
        qr = np.interp(296.0, *q.T) / np.interp(t, *q.T)
        m = np.lib.format.open_memmap(out / f"{a.gas}_t{j}.npy", "w+", np.float32, (len(PN), NU.size))
        for i, p in enumerate(PN):
            k = l.ksum(NU, DNU, ln, qr, t, p, 25.0)
            if a.gas == "h2o":
                k = k - pedestal(ln, qr, t, p)
            m[i] = np.log(np.maximum(k, 1e-40))
        m.flush()
        print(" T", t, flush=True)


class Moist:
    def __init__(self, tab, hitran):
        import netCDF4
        tab, h = pathlib.Path(tab), pathlib.Path(hitran)
        self.k = {g: [np.load(tab / f"{g}_t{j}.npy", mmap_mode="r") for j in range(len(TN))] for g in ("co2", "h2o")}
        d = netCDF4.Dataset(next(h.glob("ckd/*/data/*.nc")))
        w = np.asarray(d["wavenumbers"][:], float)
        self.cs, self.cf, self.nt = (np.interp(NU, w, np.asarray(d[x][:], float)).astype(np.float32) for x in ("self_absco_ref", "for_absco_ref", "self_texp"))
        self.tc, self.cia = cia_on(read_cia(h / "N2-N2_2021.cia")[0], np.arange(0, 700, 0.5))
        x, g = np.polynomial.legendre.leggauss(4)
        self.mu, self.wt = 0.5 * (x + 1), 0.25 * g * (x + 1)

    def fluxes(self, ph, t, q, ts, co2=4e-4, g=G, m_dry=28.965e-3, cloud=None):
        """Up and down at the half levels [W/m2]. m_dry: molar mass of the dry air [kg/mol]. cloud: gray vertical optical depth per
        layer; then a second pair of fluxes, the same column with that cloud over its whole area, is returned too."""
        L = len(t)
        eps = 0.622 if m_dry == 28.965e-3 else 18.015e-3 / m_dry
        p = 0.5 * (ph[1:] + ph[:-1])
        air = np.diff(ph) / g  # kg m-2
        vm = q / eps / (1 + q * (1 / eps - 1))
        nw = air * q / 18.015e-3 * NA / 1e4
        nd = air * (1 - q) / m_dry * NA / 1e4
        dens = p * (1 - vm) / (KB * t) / 1e6
        parts = [(np.zeros(L + 1), np.zeros(L + 1), None if x is None else np.float32(x)[:, None]) for x in ([None] if cloud is None else [None, cloud])]
        for a in range(0, NU.size, 40000):
            s = slice(a, a + 40000)
            nu = NU[s]
            tau = np.empty((L, nu.size), np.float32)
            for k in range(L):
                x = np.clip(t[k], TN[0], TN[-1])
                j = min(np.searchsorted(TN, x, "right") - 1, len(TN) - 2)
                f = (1 / x - 1 / TN[j]) / (1 / TN[j + 1] - 1 / TN[j])
                y = np.clip(np.log(p[k] / PN[0]) / np.log(1.3), 0, len(PN) - 1.0001)
                i = int(y)
                r = y - i
                lk = [(1 - f) * ((1 - r) * T[j][i, s] + r * T[j][i + 1, s]) + f * ((1 - r) * T[j + 1][i, s] + r * T[j + 1][i + 1, s]) for T in (self.k["co2"], self.k["h2o"])]
                rad = nu * np.tanh(C2 * nu / (2 * t[k])) * (p[k] / 101300.0) * (296.0 / t[k])
                con = (self.cs[s] * (296.0 / t[k]) ** self.nt[s] * vm[k] + self.cf[s] * (1 - vm[k])) * rad
                tau[k] = np.exp(lk[0]) * (nd[k] * co2) + (np.exp(lk[1]) + con) * nw[k]
                if nu[0] < 699:
                    c = np.clip(t[k], self.tc[0], self.tc[-1])
                    j = min(np.searchsorted(self.tc, c, "right") - 1, len(self.tc) - 2)
                    f = (c - self.tc[j]) / (self.tc[j + 1] - self.tc[j])
                    tau[k] += np.interp(nu, np.arange(0, 700, 0.5), (1 - f) * self.cia[j] + f * self.cia[j + 1], right=0) * dens[k] * nd[k]
            b = np.stack([planck(nu, x) for x in t]).astype(np.float32)
            bs = planck(nu, ts).astype(np.float32)
            for up, dn, gray in parts:
                for mu, w in zip(self.mu, self.wt):
                    tr = np.exp(-(tau if gray is None else tau + gray) / mu)
                    i = np.zeros_like(bs)
                    for k in range(L):
                        i = i * tr[k] + b[k] * (1 - tr[k])
                        dn[k + 1] += 2 * w * DNU * i.sum(dtype=float)
                    i = bs.copy()
                    up[L] += 2 * w * DNU * i.sum(dtype=float)
                    for k in range(L - 1, -1, -1):
                        i = i * tr[k] + b[k] * (1 - tr[k])
                        up[k] += 2 * w * DNU * i.sum(dtype=float)
        out = []
        for up, dn, gray in parts:
            rest = SB * ts**4 - up[L]  # beyond NUMAX: the gases are transparent there, a cloud is not
            if gray is None:
                out.append((up + rest, dn))
                continue
            nu = np.arange(0.5, NUMAX)
            more = [SB * x**4 - planck(nu, x).sum() for x in t]
            for mu, w in zip(self.mu, self.wt):
                tr = np.exp(-gray[:, 0].astype(float) / mu)
                i = 0.0
                for k in range(L):
                    i = i * tr[k] + more[k] * (1 - tr[k])
                    dn[k + 1] += 2 * w * i
                i = rest
                up[L] += 2 * w * i
                for k in range(L - 1, -1, -1):
                    i = i * tr[k] + more[k] * (1 - tr[k])
                    up[k] += 2 * w * i
            out.append((up, dn))
        return out[0] if cloud is None else out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("hitran")
    ap.add_argument("out")
    ap.add_argument("--gas", default="co2")
    table(ap.parse_args())
