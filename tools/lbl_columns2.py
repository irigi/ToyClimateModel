"""Line-by-line fluxes as tools/lbl_columns.py, with self-broadened vapour lines also where its tables have none (docs/plans/lw-dry-repair.md, 10.23, 5).

    .rrtmg/bin/python tools/lbl_columns2.py run TAB HITRAN COLUMNS_DIR OUT_DIR SET[,SET..] i/n   SET: held, earth, limit, warm (as earth), p3
    .rrtmg/bin/python tools/lbl_columns2.py shift TAB HITRAN i/n      the older columns: how far the mend moves 400 ppm (out/lwfix/shift)
    .rrtmg/bin/python tools/lbl_columns2.py cause TAB HITRAN          RRTMG in one of the 12 hot, wet P3 columns: vapour above 95.6 hPa taken out line by line
    .rrtmg/bin/python tools/lbl_columns2.py selftest TAB HITRAN

A layer's vapour lines are computed directly at its own vapour share x where x > 0.1, and where x > 0.002 and the tables hold no self-broadening
(up to 100 hPa, or below 230 K). Prints which column is done, never a flux (`run`)."""
import pathlib, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calibrate_radiation as cal
import lbl_columns as old
from lbl_ref import PN, PS0, SB, TN, XS, Gas

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAR, SOME = XS, 0.002
share = lambda q: q / 0.622 / (1 + q * (1 / 0.622 - 1))


def direct(t, p, x):
    j = min(np.searchsorted(TN, np.clip(t, TN[0], TN[-1]), "right") - 1, len(TN) - 2)
    return x > FAR or (x > SOME and (p <= PN[PS0] or TN[j] < 230))


class Columns(old.Columns):
    def __init__(self, tab, hitran, ckd411=None):
        super().__init__(tab, hitran, ckd411 or pathlib.Path(hitran).parent / "judge/ckd411/a.nc")
        self.gas, self.own = Gas(hitran, "h"), {}

    def base(self, g, s, t, p, sl, z):
        x = self.own.get((float(t), float(p))) if g == "h" else None
        if x is None:
            return super().base(g, s, t, p, sl, z)
        return None if z else self.gas.k(self.nu[s][sl], t, p, x).astype(np.float32)

    def run(self, ph, t, q, *a, **k):
        p = 0.5 * (ph[1:] + ph[:-1])
        self.own = {(float(b), float(c)): float(x) for b, c, x in zip(t, p, share(q)) if direct(b, c, x)}
        return super().run(ph, t, q, *a, **k)


def p3_profiles():
    """The 378 columns of P3 criterion 2 (0.3-1 bar) by profile: list of (first index, all indices)."""
    from lw_diagnose import p3_columns
    z = p3_columns()
    low, out = np.nonzero(z["low"])[0], []
    for k in low:
        same = next((x for x in out if np.array_equal(z["q"][k], z["q"][x[0]]) and np.array_equal(z["ph"][k], z["ph"][x[0]]) and z["ts"][k] == z["ts"][x[0]]), None)
        same[1].append(int(k)) if same else out.append((int(k), [int(k)]))
    return z, out


def run(tab, hitran, cols, out, sets, part):
    i, n = map(int, part.split("/"))
    R = Columns(tab, hitran)
    for which in sets.split(","):
        o = pathlib.Path(out) / which
        o.mkdir(parents=True, exist_ok=True)
        if which == "p3":
            z, prof = p3_profiles()
            for k, same in prof[i::n]:
                if not (o / f"{k}.npz").exists():
                    r = R.run(z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), {f"{m}": dict(co2=z["co2"][m]) for m in same}, both=False)
                    store(o / f"{k}.npz", {f"{m}": r[f"{m}_iso"] for m in same})
                    print(which, k, flush=True)
            continue
        z = np.load(pathlib.Path(cols) / f"{which}.npz")
        z = {k: z[k] for k in z.files}
        rule = "earth" if which == "warm" else which
        for k in range(i, len(z["ts"]), n):
            if (o / f"{k}.npz").exists():
                continue
            t0 = time.time()
            ph, t, q, ts, g, w = z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), float(z["pw"][k])
            r = R.run(ph, t, q, ts, g, old.variants(rule, w, ts))
            if rule in ("held", "earth") and w >= 3:
                p = 0.5 * (ph[1:] + ph[:-1])
                q1 = q * cal.qsat(t + 1, p) / cal.qsat(t, p)
                r |= R.run(ph, t + 1, q1, ts + 1, g, {"warm_43": dict(co2=4e-4), "warm_411": dict(co2=4e-4, ckd="411")})
                r["warm_q"] = q1
            store(o / f"{k}.npz", r)
            print(which, k, "%.0f s" % (time.time() - t0), flush=True)


def store(f, r):
    tmp = f.with_suffix(".part.npz")
    np.savez(tmp, **r)
    tmp.rename(f)


def shift(tab, hitran, part):
    i, n = map(int, part.split("/"))
    todo, O = [], ROOT / "out/lwfix/shift"
    O.mkdir(exist_ok=True)
    for s in ("fit", "held", "earth", "limit"):
        z = np.load(ROOT / f"out/lwfix/columns/{s}.npz")
        for k in range(len(z["ts"])):
            p = 0.5 * (z["ph"][k][1:] + z["ph"][k][:-1])
            if any(direct(*x) for x in zip(z["t"][k], p, share(z["q"][k]))):
                todo.append((s, k))
    print(len(todo), "older columns with a layer that the mend changes", flush=True)
    R = Columns(tab, hitran)
    for s, k in todo[i::n]:
        if (O / f"{s}_{k}.npz").exists():
            continue
        z = np.load(ROOT / f"out/lwfix/columns/{s}.npz")
        r = R.run(z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), dict(c400=dict(co2=4e-4)), both=False)
        store(O / f"{s}_{k}.npz", dict(new=r["c400_iso"], old=np.load(ROOT / f"out/lwfix/ref/{s}/{k}.npz")["c400_iso"], ps=z["ph"][k][-1], g=z["g"][k], ph=z["ph"][k]))


def cause(tab, hitran):
    z, prof = p3_profiles()
    R = Columns(tab, hitran)
    import lw_judge as j
    for k in (116, 122):
        a = (z["ph"][k], z["t"][k])
        cut, p = z["q"][k].copy(), 0.5 * (z["ph"][k][1:] + z["ph"][k][:-1])
        cut[p < 9560.0] = 0.0
        v = dict(c=dict(co2=z["co2"][k]))
        # bands: total and by interval, to see where RRTMG would lack it
        full, less = (R.run(*a, q, float(z["ts"][k]), float(z["g"][k]), v, both=False) for q in (z["q"][k], cut))
        y = {m: v[k:k + 1] for m, v in z.items() if m in ("ph", "t", "ts", "g")}
        rr, rl = (float(j.rrtmg(y | dict(q=q[None]), float(z["co2"][k]), trace=False)[0, 0, 0]) for q in (z["q"][k], cut))
        f, l = full["c_iso"][0, 0], less["c_iso"][0, 0]
        print("P3 column %d, OLR [W m-2]: line by line %.1f, without vapour above 95.6 hPa %.1f (%+.1f); RRTMG %.1f, the same column without that vapour %.1f (%+.1f); RRTMG - line by line %+.1f, without that vapour %+.1f" % (k, f, l, l - f, rr, rl, rl - rr, rr - f, rl - l))
        print("  line by line, what that vapour takes from OLR by interval:", " ".join("%d-%d %+.1f |" % (*b, x) for b, x in zip(zip(old.BANDS.astype(int), old.BANDS[1:].astype(int)), (less["c_bands"] - full["c_bands"])[0])))


def selftest(tab, hitran):
    assert direct(300, 9e4, 0.11) and direct(280, 5e3, 0.01) and direct(225, 5e4, 0.01) and not direct(280, 5e4, 0.05) and not direct(220, 5e3, 1e-4)
    N, O = Columns(tab, hitran), old.Columns(tab, hitran, pathlib.Path(hitran).parent / "judge/ckd411/a.nc")
    z = np.load(ROOT / "out/lwfix/columns/earth.npz")
    k = int(np.argmin(abs(z["pw"] - 8)))
    a = (z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), dict(c=dict(co2=4e-4)))
    x, y = N.run(*a), O.run(*a)
    d = max(float(abs(x[n] - y[n]).max()) for n in x)
    print("Earth column %d, %d layers computed directly: largest difference to the older code %.1e W m-2" % (k, len(N.own), d))
    assert d < (1e-9 if not N.own else 0.1)
    h = np.load(ROOT / "out/lwfix/columns/held.npz")
    r = N.run(h["ph"][220], h["t"][220], h["q"][220], float(h["ts"][220]), float(h["g"][220]), dict(c=dict(co2=4e-4)), both=False)["c_iso"]
    s = np.load(ROOT / "out/lwfix/ref/held/220.npz")["c400_iso"] - r
    print("held 220: stored - new, OLR %+.3f, down %+.3f; %d layers directly (all layers direct in 10.22: +1.000, +0.007)" % (s[0, 0], s[1, -1], len(N.own)))
    assert abs(s[0, 0] - 1.0) < 0.05 and abs(s[1, -1]) < 0.05
    print("reference with the mend: as expected")


if __name__ == "__main__":
    {"run": run, "shift": shift, "cause": cause, "selftest": selftest}[sys.argv[1]](*sys.argv[2:])
