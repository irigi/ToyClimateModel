"""Line-by-line longwave of one column, clear and with a gray cloud over its whole area, for air of any molar mass; both vapour continua.
Absorption, tables and angles are those of tools/lbl_columns.py (unchanged); new here: `m_dry`, the cloud, and the part beyond the grid
(3000 cm-1), where the gases are transparent and the cloud is not. Used by tools/hab1_columns.py; plan: docs/plans/hab1-columns.md."""
import numpy as np
from lbl_columns import Columns
from lbl_dry import cia_on
from lbl_ref import C2, KB, NA, SB, SEG, XS, interp_t, planck

EARTH_AIR = 28.965e-3
KEYS = [(c, s, k) for c in ("43", "411") for s in ("iso", "lev") for k in ("clear", "cloud")]


class Cloudy(Columns):
    def walk(self, F, name, tau, B, BL, bs, d):
        """Adds the fluxes of one block of wavenumbers (width d each) to F[name, iso|lev] = (up, down) at the half levels."""
        L = len(B)
        for mu, wt in zip(self.mu, self.wt):
            y = tau / tau.dtype.type(mu)
            tr = np.exp(-y)
            em, W = 1 - tr, 2 * wt * d
            fn = np.where(y < 1e-2, y / 6, 1 - 2 * (1 / np.maximum(y, 1e-9) - tr / np.maximum(em, 1e-9)))
            for src, Sd, Su in (("iso", B * em, None), ("lev", (B + (BL[1:] - B) * fn) * em, (B + (BL[:-1] - B) * fn) * em)):
                Su = Sd if Su is None else Su
                up, dn = F[name, src]
                i = np.zeros_like(bs)
                for k in range(L):
                    i = i * tr[k] + Sd[k]
                    dn[k + 1] += W * i.sum(dtype=float)
                i = bs
                up[L] += W * i.sum(dtype=float)
                for k in range(L - 1, -1, -1):
                    i = i * tr[k] + Su[k]
                    up[k] += W * i.sum(dtype=float)

    def cloudy(self, ph, t, q, ts, g, co2, m_dry, gray, tl):
        """gray: vertical optical depth of the cloud per layer. tl: temperature at the half levels, used by `lev` only.
        Returns {(continuum, iso|lev, clear|cloud): (2, levels) up and down [W/m2]}."""
        L, eps = len(t), 0.622 if m_dry == EARTH_AIR else 18.015e-3 / m_dry
        p, air = 0.5 * (ph[1:] + ph[:-1]), np.diff(ph) / g
        vm = q / eps / (1 + q * (1 / eps - 1))
        nw, dens = air * q / 18.015e-3 * NA / 1e4, p * (1 - vm) / (KB * t) / 1e6
        nd = air * (1 - q) / ((1 - co2) * m_dry + co2 * 44.0095e-3) * NA / 1e4
        gray = np.asarray(gray, float)[:, None]
        F = {(c + k, s): np.zeros((2, L + 1)) for c, s, k in KEYS}
        every = np.concatenate([t, tl, [ts]])
        inside = np.zeros(len(every))
        for s, nua in enumerate(self.nu):
            d = nua[1] - nua[0]
            for a in range(0, nua.size, 20000):
                sl = slice(a, a + 20000)
                nu = nua[sl]
                cia = [(n, *cia_on(sets, nu)) for sets, lo, hi, n in self.cia if nu[0] < hi and nu[-1] > lo]
                con = {c: [np.interp(nu, self.con[c][0], y) for y in self.con[c][1]] for c in ("43", "411")}
                gas = np.zeros((L, nu.size), np.float32)
                wet = {c: np.zeros((L, nu.size), np.float32) for c in con}
                for k in range(L):
                    if "c" in SEG[s][3]:
                        x0, x1 = (self.base("c", s, t[k], p[k], sl, z) for z in (0, 1))
                        if x1 is not None:
                            x0 = x0 + (x1 - x0) * np.float32(co2 * (1 - vm[k]) / XS)
                        gas[k] += x0 * np.float32(nd[k] * co2)
                    if q[k] > 0:
                        x0, x1 = self.base("h", s, t[k], p[k], sl, 0), self.base("h", s, t[k], p[k], sl, 1) if vm[k] > 1e-5 else None
                        if x1 is not None:
                            x0 = x0 + (x1 - x0) * np.float32(vm[k] / XS)
                        rad = nu * np.tanh(C2 * nu / (2 * t[k])) * (p[k] / 101300.0) * (296.0 / t[k])
                        for c, (cs, cf, nt) in con.items():
                            wet[c][k] = (x0 + (cs * (296.0 / t[k]) ** nt * vm[k] + cf * (1 - vm[k])) * rad) * nw[k]
                    for n, tc, kc in cia:
                        x = 1 - co2 if n else co2
                        gas[k] += interp_t(tc, kc, t[k]) * (dens[k] * nd[k] * x * x)
                b = np.stack([planck(nu, x) for x in every])
                inside += d * b.sum(axis=1)
                b = b.astype(np.float32)
                for c in con:
                    for k, more in (("clear", 0), ("cloud", gray.astype(np.float32))):
                        self.walk(F, c + k, gas + wet[c] + more, b[:L], b[L:-1], b[-1], d)
        rest = (SB * every**4 - inside)[:, None]
        for c in ("43", "411"):
            for k, more in (("clear", 0 * gray), ("cloud", gray)):
                self.walk(F, c + k, more, rest[:L], rest[L:-1], rest[-1], 1.0)
        return {(c, s, k): F[c + k, s] for c, s, k in KEYS}
