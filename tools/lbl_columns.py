"""Line-by-line fluxes of the reference columns of the longwave repair (docs/plans/lw-dry-repair.md, sections 3, 4 and 10.5). Resumable.

    .rrtmg/bin/python tools/lbl_columns.py TAB HITRAN COLUMNS_DIR OUT_DIR SET[,SET..] i/n     SET: fit, held, earth, limit

One file per column, OUT_DIR/SET/k.npz: arrays `<variant>_<iso|lev>` of shape (2, levels), up and down [W m-2], top first, and
`<variant>_bands` (2, 14), OLR and down at the ground by interval of the few-band form (iso). A finished file is not computed again.
iso: one temperature per layer (as the model's solver). lev: temperature varying inside the layer ("true reference"); the layer edges
are interpolated linearly in p, the lowest extrapolated from the two lowest layers.
Variants: c<ppm> (MT_CKD 4.3), c400_411 (MT_CKD 4.1.1), nh2o<ppm> / nn2_400 (that absorber's optical depth zero, the air unchanged),
only<ppm> (CO2 lines and continuum alone), warm_43 / warm_411 (the column 1 K warmer at the same relative humidity)."""
import pathlib, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import calibrate_radiation as cal
from lbl_ref import C2, KB, NA, PN, PS0, SB, SEG, TN, XS, Ref, interp_t, planck
from lbl_dry import cia_on

BANDS = np.array([10, 200, 350, 500, 580, 630, 700, 760, 850, 980, 1080, 1250, 1450, 1700, 3000.0])


class Columns(Ref):
    def __init__(self, tab, hitran, ckd411):
        super().__init__(tab, hitran)
        o = Ref(tab, hitran, ckd=ckd411)
        self.con = {"43": (self.w, self.ckd), "411": (o.w, o.ckd)}

    def base(self, g, s, t, p, sl, z):
        """Interpolated absorption per molecule from the table z (0 air-broadened, 1 self-broadened at vmr 0.1), or None where there is none."""
        u = np.clip(t, TN[0], TN[-1])
        j = min(np.searchsorted(TN, u, "right") - 1, len(TN) - 2)
        i0 = PS0 if z else 0
        if z and (p <= PN[PS0] or (g == "h" and TN[j] < 230)):
            return None
        f = (1 / u - 1 / TN[j]) / (1 / TN[j + 1] - 1 / TN[j])
        y = np.clip(np.log(p / PN[0]) / np.log(1.42), i0, len(PN) - 1.0001) - i0
        i, r = int(y), y - int(y)
        a, b = self.K[f"{g}{s}_{j}_{z}"], self.K[f"{g}{s}_{j + 1}_{z}"]
        k = np.float32((1 - f) * (1 - r)) * a[i, sl]
        k += np.float32((1 - f) * r) * a[i + 1, sl]
        k += np.float32(f * (1 - r)) * b[i, sl]
        k += np.float32(f * r) * b[i + 1, sl]
        return np.exp(k, out=k)

    def run(self, ph, t, q, ts, g, variants, both=True, tl=None):
        """variants: name -> dict(co2, h2o=1, n2=1, ckd="43"). Returns name_iso, name_lev, name_bands."""
        L = len(t)
        p, air = 0.5 * (ph[1:] + ph[:-1]), np.diff(ph) / g
        w = (ph[1:-1] - p[:-1]) / (p[1:] - p[:-1])
        tl = tl if tl is not None else np.concatenate([[t[0] + (t[1] - t[0]) * (ph[0] - p[0]) / (p[1] - p[0])], t[:-1] * (1 - w) + t[1:] * w, [t[-1] + (t[-1] - t[-2]) * (ph[-1] - p[-1]) / (p[-1] - p[-2])]])
        vm = q / 0.622 / (1 + q * (1 / 0.622 - 1))
        nw, dens = air * q / 18.015e-3 * NA / 1e4, p * (1 - vm) / (KB * t) / 1e6
        nd = lambda c: air * (1 - q) / ((1 - c) * 28.965e-3 + c * 44.0095e-3) * NA / 1e4
        ks = ("iso", "lev") if both else ("iso",)
        F = {(n, s): np.zeros((2, L + 1)) for n in variants for s in ks}
        H = {n: np.zeros((2, 14)) for n in variants}
        inside, wet, any_c = 0.0, q.max() > 0, any(v["co2"] > 0 for v in variants.values())
        cks = {v.get("ckd", "43") for v in variants.values() if v.get("h2o", 1)} if wet else ()
        for s, nua in enumerate(self.nu):
            d = nua[1] - nua[0]
            has_c = "c" in SEG[s][3] and any_c
            for a in range(0, nua.size, 20000):
                sl = slice(a, a + 20000)
                nu = nua[sl]
                N = nu.size
                cia = [(n, *cia_on(sets, nu)) for sets, lo, hi, n in self.cia if nu[0] < hi and nu[-1] > lo]
                kc0, kc1, th = np.zeros((L, N), np.float32), np.zeros((L, N), np.float32), {c: np.zeros((L, N), np.float32) for c in cks}
                nn, cc = np.zeros((L, N), np.float32), np.zeros((L, N), np.float32)
                con = {c: [np.interp(nu, self.con[c][0], y) for y in self.con[c][1]] for c in cks}
                for k in range(L):
                    if has_c:
                        kc0[k] = self.base("c", s, t[k], p[k], sl, 0)
                        x = self.base("c", s, t[k], p[k], sl, 1)
                        if x is not None:
                            kc1[k] = (x - kc0[k]) / XS
                    if q[k] > 0 and cks:
                        h = self.base("h", s, t[k], p[k], sl, 0)
                        x = self.base("h", s, t[k], p[k], sl, 1) if vm[k] > 1e-5 else None
                        if x is not None:
                            h += (x - h) * np.float32(vm[k] / XS)
                        rad = nu * np.tanh(C2 * nu / (2 * t[k])) * (p[k] / 101300.0) * (296.0 / t[k])
                        for c in cks:
                            cs, cf, nt = con[c]
                            th[c][k] = (h + (cs * (296.0 / t[k]) ** nt * vm[k] + cf * (1 - vm[k])) * rad) * nw[k]
                    for n, tc, kc in cia:
                        (nn if n else cc)[k] += interp_t(tc, kc, t[k]) * dens[k]
                B = np.stack([planck(nu, x) for x in t]).astype(np.float32)
                BL = np.stack([planck(nu, x) for x in tl]).astype(np.float32) if both else None
                bs = planck(nu, ts).astype(np.float32)
                inside += d * bs.sum(dtype=float)
                e = np.searchsorted(nu, BANDS)
                def bins(x):
                    c = np.concatenate([[0.0], np.cumsum(x, dtype=float)])
                    return c[e[1:]] - c[e[:-1]]
                for name, v in variants.items():
                    c = v["co2"]
                    m = nd(c)[:, None]
                    tau = np.zeros((L, N), np.float32)
                    if c > 0:
                        if has_c:
                            tau += (kc0 + kc1 * (c * (1 - vm))[:, None].astype(np.float32)) * (m * c).astype(np.float32)
                        tau += cc * (m * c * c).astype(np.float32)
                    if v.get("n2", 1):
                        tau += nn * (m * (1 - c) ** 2).astype(np.float32)
                    if wet and v.get("h2o", 1):
                        tau += th[v.get("ckd", "43")]
                    for mu, wt in zip(self.mu, self.wt):
                        y = tau / np.float32(mu)
                        tr = np.exp(-y)
                        em = 1 - tr
                        W = 2 * wt * d
                        for src in ks:
                            if src == "lev":
                                fn = np.where(y < 1e-2, y / 6, 1 - 2 * (1 / np.maximum(y, 1e-9) - tr / np.maximum(em, 1e-9)))
                                Sd, Su = (B + (BL[1:] - B) * fn) * em, (B + (BL[:-1] - B) * fn) * em
                            else:
                                Sd = Su = B * em
                            f = F[name, src]
                            i = np.zeros(N, np.float32)
                            for k in range(L):
                                i = i * tr[k] + Sd[k]
                                f[1, k + 1] += W * i.sum(dtype=float)
                            if src == "iso":
                                H[name][1] += W * bins(i)
                            i = bs
                            f[0, L] += W * i.sum(dtype=float)
                            for k in range(L - 1, -1, -1):
                                i = i * tr[k] + Su[k]
                                f[0, k] += W * i.sum(dtype=float)
                            if src == "iso":
                                H[name][0] += W * bins(i)
        out = {}
        for (n, s), f in F.items():
            f[0] += SB * ts**4 - inside
            out[f"{n}_{s}"] = f
        out.update({f"{n}_bands": h for n, h in H.items()})
        return out


def variants(which, w, ts):
    c = lambda x: dict(co2=x * 1e-6)
    if which == "fit":
        v = {f"c{x}": c(x) for x in (0, 100, 400, 1600, 10000)}
        if w < 0.01:
            v |= {f"only{x}": dict(co2=x * 1e-6, n2=0, h2o=0) for x in (400, 1600)}
        return v
    if which == "limit":
        return {"c400": c(400)}
    v = {f"c{x}": c(x) for x in (0, 200, 400, 800, 1600, 3200)}
    if which == "held":
        v |= {f"c{x}": c(x) for x in (10000, 30000, 100000)}
    v["nn2_400"] = dict(co2=4e-4, n2=0)
    if w > 0:
        group = (ts < 250 and w < 2) or (ts > 295 and w > 30)  # addition E
        v |= {f"nh2o{x}": dict(co2=x * 1e-6, h2o=0) for x in ((200, 400, 800, 1600, 3200) if group else (400,))}
        v["c400_411"] = dict(co2=4e-4, ckd="411")
    return v


def main(tab, hitran, cols, out, sets, part):
    i, n = map(int, part.split("/"))
    R = Columns(tab, hitran, pathlib.Path(hitran).parent / "judge/ckd411/a.nc")
    for which in sets.split(","):
        z = np.load(pathlib.Path(cols) / f"{which}.npz")
        z = {k: z[k] for k in z.files}
        o = pathlib.Path(out) / which
        o.mkdir(parents=True, exist_ok=True)
        for k in range(i, len(z["ts"]), n):
            f = o / f"{k}.npz"
            if f.exists():
                continue
            t0 = time.time()
            ph, t, q, ts, g, w = z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), float(z["pw"][k])
            r = R.run(ph, t, q, ts, g, variants(which, w, ts), both=which != "fit")
            if which in ("held", "earth") and w >= 3:
                p = 0.5 * (ph[1:] + ph[:-1])
                q1 = q * cal.qsat(t + 1, p) / cal.qsat(t, p)
                r |= R.run(ph, t + 1, q1, ts + 1, g, {"warm_43": dict(co2=4e-4), "warm_411": dict(co2=4e-4, ckd="411")})
                r["warm_q"] = q1
            tmp = o / f"{k}.part.npz"
            np.savez(tmp, **r)
            tmp.rename(f)
            print(which, k, "%.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
