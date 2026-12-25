"""Where does the few-band form send too much heat to the ground? Diagnosis on columns already judged (docs/plans/lw-dry-repair.md, 10.21). Fits nothing, changes nothing.

    .rrtmg/bin/python tools/lw_diagnose.py selftest TAB HITRAN          made-up cases; the stored line-by-line fluxes of three columns again
    .rrtmg/bin/python tools/lw_diagnose.py lines TAB HITRAN i/n         line-by-line runs with parts of the vapour absorption left out (resumable; out/lwfix/diag)
    .rrtmg/bin/python tools/lw_diagnose.py share TAB HITRAN             the older reference columns with a vapour share above 0.1
    .rrtmg/bin/python tools/lw_diagnose.py report                       the tables and the answer by the rule

Continuum: MT_CKD 4.3 (Mlawer et al. 2012, doi:10.1098/rsta.2011.0295; 2024, doi:10.1029/2024JD041366), read from its file."""
import json, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calibrate_radiation as cal
import lw_judge as j
from lbl_columns import BANDS as EDGE, Columns
from lbl_dry import C2, KB, NA, SB, cia_on, planck
from lbl_ref import SEG, XS, Gas, interp_t
from lw_fewband import BANDS, D, MW, NAMES, Form, constants

ROOT = HERE.parent
FIX, OUT = ROOT / "out/lwfix", ROOT / "out/lwfix/diag"
CONSTANTS = HERE / "lw_fewband_round5.json"
CKD = "out/lwfix/hitran/ckd/MT_CKD_H2O-4.3/data/absco-ref_wv-mt-ckd.nc"
BINS = ((3, 5), (5, 10), (10, 20), (20, 40), (40, 1e9))
PARTS = dict(full={}, noself=dict(self=0), nofor=dict(foreign=0), nocont=dict(self=0, foreign=0), nolines=dict(lines=0))
rms, mean = j.rms, j.mean
label = lambda b: "%d-%s" % (b[0], b[1] if b[1] < 1e9 else "")


# ---- line by line -------------------------------------------------------------------------------------------------------------------
class Parts(Columns):
    """The reference with switches for the parts of the vapour absorption. One temperature per layer. Fluxes at the top and at the ground by interval.
    Layers with a vapour share above `far` (0.1): lines computed at their own share. The tables' straight line in the share is made for 0 to 0.1;
    beyond it the absorption at line centres comes out too low, from about 0.15 on negative."""
    far, wet = XS, None  # (`direct` is taken by the parent class)

    def split(self, ph, t, q, ts, g, variants):
        """variants: name -> dict(co2, self=1, foreign=1, lines=1, h2o=1, n2=1, ckd="43"); returns name -> (2, 14): OLR and down at the ground."""
        L, p, air = len(t), 0.5 * (ph[1:] + ph[:-1]), np.diff(ph) / g
        vm = q / 0.622 / (1 + q * (1 / 0.622 - 1))
        nw, dens = air * q / 18.015e-3 * NA / 1e4, p * (1 - vm) / (KB * t) / 1e6
        nd = lambda c: air * (1 - q) / ((1 - c) * 28.965e-3 + c * 44.0095e-3) * NA / 1e4
        H = {n: np.zeros((2, 14)) for n in variants}
        cks = sorted({v.get("ckd", "43") for v in variants.values()})
        for s, nua in enumerate(self.nu):
            d = nua[1] - nua[0]
            for a in range(0, nua.size, 20000):
                sl = slice(a, a + 20000)
                nu = nua[sl]
                e = np.searchsorted(nu, EDGE)
                if e[0] == nu.size or e[-1] == 0:
                    continue
                z = lambda: np.zeros((L, nu.size), np.float32)
                kc0, kc1, li, nn, cc = z(), z(), z(), z(), z()
                se, fo = {c: z() for c in cks}, {c: z() for c in cks}
                con = {c: [np.interp(nu, self.con[c][0], y) for y in self.con[c][1]] for c in cks}
                cia = [(n, *cia_on(sets, nu)) for sets, lo, hi, n in self.cia if nu[0] < hi and nu[-1] > lo]
                for k in range(L):
                    if "c" in SEG[s][3]:
                        kc0[k] = self.base("c", s, t[k], p[k], sl, 0)
                        x = self.base("c", s, t[k], p[k], sl, 1)
                        if x is not None:
                            kc1[k] = (x - kc0[k]) / XS
                    if q[k] > 0:
                        own = vm[k] > self.far
                        h = self.wet.k(nu, t[k], p[k], vm[k]).astype(np.float32) if own else self.base("h", s, t[k], p[k], sl, 0)
                        x = self.base("h", s, t[k], p[k], sl, 1) if vm[k] > 1e-5 and not own else None
                        if x is not None:
                            h += (x - h) * np.float32(vm[k] / XS)
                        li[k] = h * nw[k]
                        rad = nu * np.tanh(C2 * nu / (2 * t[k])) * (p[k] / 101300.0) * (296.0 / t[k]) * nw[k]
                        for c in cks:
                            cs, cf, nt = con[c]
                            se[c][k], fo[c][k] = cs * (296.0 / t[k]) ** nt * vm[k] * rad, cf * (1 - vm[k]) * rad
                    for n, tc, kc in cia:
                        (nn if n else cc)[k] += interp_t(tc, kc, t[k]) * dens[k]
                B, bs = np.stack([planck(nu, x) for x in t]).astype(np.float32), planck(nu, ts).astype(np.float32)
                for name, v in variants.items():
                    c, m, wet, ck = v["co2"], nd(v["co2"])[:, None], v.get("h2o", 1), v.get("ckd", "43")
                    tau = (kc0 + kc1 * (c * (1 - vm))[:, None].astype(np.float32)) * (m * c).astype(np.float32) + cc * (m * c * c).astype(np.float32)
                    if v.get("n2", 1):
                        tau += nn * (m * (1 - c) ** 2).astype(np.float32)
                    for x, on in ((li, v.get("lines", 1)), (se[ck], v.get("self", 1)), (fo[ck], v.get("foreign", 1))):
                        if wet and on:
                            tau += x
                    for mu, wt in zip(self.mu, self.wt):
                        tr = np.exp(-tau / np.float32(mu))
                        S, dn, up = B * (1 - tr), np.zeros(nu.size, np.float32), bs
                        for k in range(L):
                            dn = dn * tr[k] + S[k]
                        for k in range(L - 1, -1, -1):
                            up = up * tr[k] + S[k]
                        for i, x in enumerate((up, dn)):
                            y = np.concatenate([[0.0], np.cumsum(x, dtype=float)])
                            H[name][i] += 2 * wt * d * (y[e[1:]] - y[e[:-1]])
        return H


def p3_columns():
    """The 630 columns of P3 criterion 2 as (z, rows); `hot` marks the 12 with more than 0.1 kg/kg of vapour at 0.3-1 bar."""
    rows, half = json.load(open(ROOT / "docs/radiation/calibration.json"))["lw_rows"], cal.l26_half()
    c = [cal.moist_adiabat(r["ts"], r["ps"], r["rh"], half) for r in rows]
    a = lambda k: np.array([r[k] for r in rows], float)
    z = dict(ph=np.stack([x[0] for x in c]), t=np.stack([x[1] for x in c]), q=np.stack([x[2] for x in c]), ts=a("ts"), g=np.full(len(rows), cal.G), co2=a("co2") * 1e-6, olr=a("olr_ref"), down=a("lw_down_sfc_ref"),
             old_olr=a("olr"), old_down=a("lw_down_sfc"))
    z["low"] = a("ps") <= 1e5
    z["hot"] = z["low"] & (z["q"].max(1) > 0.1)
    return z


def reference(tab, hitran):
    R = Parts(tab, hitran, pathlib.Path(hitran).parent / "judge/ckd411/a.nc")
    R.wet = Gas(hitran, "h")
    return R


def jobs():
    e = np.load(FIX / "columns/earth.npz")
    out = [("earth", k) for k in np.nonzero(e["pw"] >= 3)[0]]
    z = p3_columns()
    hot = np.nonzero(z["hot"])[0]
    out += [("p3", k) for k in hot if not any(np.array_equal(z["q"][k], z["q"][i]) for i in hot[hot < k])]  # one job per profile, all CO2 amounts
    return e, z, out


def lines(tab, hitran, part):
    i, n = map(int, part.split("/"))
    e, z, todo = jobs()
    R = reference(tab, hitran)
    OUT.mkdir(exist_ok=True)
    for kind, k in todo[i::n]:
        f = OUT / f"{kind}_{k}.npz"
        if f.exists():
            continue
        t0 = time.time()
        if kind == "earth":
            v, c = {n: dict(co2=4e-4, **x) for n, x in PARTS.items() if n != "full"}, e
        else:
            same = [m for m in np.nonzero(z["hot"])[0] if np.array_equal(z["q"][m], z["q"][k])]
            v, c = {}, z
            for m in same:
                a = z["co2"][m]
                v |= {f"{m}_{n}": dict(co2=a, **x) for n, x in PARTS.items()} | {f"{m}_noco2": dict(co2=0.0), f"{m}_non2": dict(co2=a, n2=0), f"{m}_411": dict(co2=a, ckd="411")}
        R.far = 0.0 if kind == "p3" else XS  # the hot, wet columns: every layer direct (`share` shows why)
        r = R.split(c["ph"][k], c["t"][k], c["q"][k], float(c["ts"][k]), float(c["g"][k]), v)
        tmp = OUT / f"{kind}_{k}.part.npz"
        np.savez(tmp, **r)
        tmp.rename(f)
        print(kind, k, "%.0f s" % (time.time() - t0), flush=True)


# ---- the form -----------------------------------------------------------------------------------------------------------------------
def ckd_table(how, path=None):
    """ln of the self and the foreign coefficient by interval and temperature, without the pressure factor [cm2 molecule-1]: `mean` or `transmission`."""
    import netCDF4
    d = netCDF4.Dataset(path or ROOT / CKD)
    w, cs, cf, nt = (np.asarray(d[x][:], float) for x in ("wavenumbers", "self_absco_ref", "for_absco_ref", "self_texp"))
    T, K = np.arange(150.0, 321.0, 2.0), np.zeros((2, 14, 86))
    for b, (lo, hi) in enumerate(BANDS):
        nu = np.arange(lo + 0.5, hi)
        s, f, n = (np.interp(nu, w, y) for y in (cs, cf, nt))
        for i, t in enumerate(T):
            rad, B = nu * np.tanh(C2 * nu / (2 * t)) * (296.0 / t), planck(nu, t)
            for x, y in enumerate((s * (296.0 / t) ** n * rad, f * rad)):
                K[x, b, i] = averaged(y, B, how)
    return T, np.log(K)


def averaged(k, w, how):
    m = np.sum(w * k) / np.sum(w)
    return m if how == "mean" else -m * np.log(np.sum(w * np.exp(-k / m)) / np.sum(w))


class Swapped(Form):
    """The form with MT_CKD in place of the fitted continuum. `off`: parts left out ("lines", "strong", "cont", "foreign")."""
    def __init__(self, *a, table=None, off=()):
        super().__init__(*a)
        self.table, self.off = table, off
        if table:
            T, K = table
            f = lambda y: np.exp(np.stack([np.interp(self.tc, T, x) for x in y], 1)) * (self.p / 101300.0)[:, None]
            self.own, self.air_part = f(K[0]) * self.vm[:, None], f(K[1]) * (1 - self.vm)[:, None]
        if "lines" in off or "strong" in off:
            self.terms = [(b, s, k, None if w is None else 0 * w) for b, s, k, w in self.terms]

    def tau(self, c, co2, h2o=1.0, **k):
        c = np.array(c, float)
        if self.table or "cont" in self.off:
            c[5:7] = 0.0
        if "lines" in self.off:
            c[0:2] = 1e-300
        tau, idx, share = super().tau(c, co2, h2o=h2o, **k)
        if self.table:
            x = (0 if "cont" in self.off else self.own) + (0 if "foreign" in self.off else self.air_part)
            if not np.isscalar(x):
                tau = tau + (x * h2o * (self.air * self.q * NA / MW / 1e4)[:, None])[:, idx] * D
        return tau, idx, share


def ends(form, c, co2, **k):
    """OLR and down at the ground by interval (n, 2, 14); co2 one value or one per column."""
    if np.ndim(co2):
        out = np.zeros((len(form.ts), 2, 14))
        for x in np.unique(co2):
            out[co2 == x] = ends(form, c, x, **k)[co2 == x]
        return out
    tau, idx, share = form.tau(c, co2, **k)
    tr, B = np.exp(-tau), form.B[:, idx] * share[None, :, None]
    dn, up = np.zeros(tau.shape[:2]), form.Bs[:, idx] * share[None]
    for l in range(tau.shape[2]):
        dn = dn * tr[..., l] + B[..., l] * (1 - tr[..., l])
    for l in range(tau.shape[2] - 1, -1, -1):
        up = up * tr[..., l] + B[..., l] * (1 - tr[..., l])
    return np.stack([np.stack([x[:, idx == b].sum(1) for b in range(14)], 1) for x in (up, dn)], 1)


class New:
    """For the judging tool's `run`: the form, with or without the substitution."""
    def __init__(self, c, strengths, table=None):
        self.c, self.a = c, (strengths,)
        self.table = table

    def fluxes(self, z, co2, **k):
        return Swapped(z["ph"], z["t"], z["q"], z["ts"], z["g"], *self.a, table=self.table).fluxes(self.c, co2, **k)


def form_effects(z, c, strengths, co2, table=None):
    """Effect of each term in the form: everything - without it, (n, 2, 14)."""
    f = lambda off=(), **k: ends(Swapped(z["ph"], z["t"], z["q"], z["ts"], z["g"], strengths, table=table, off=off), c, co2 if "co2" not in k else k.pop("co2"), **k)
    full = f()
    return full, dict(lines=full - f(("lines",)), strong=full - f(("strong",)), self=full - f(("cont",)), foreign=full - f(("foreign",)), co2=full - f(co2=0.0), n2=full - f(n2=0.0))


# ---- the tables --------------------------------------------------------------------------------------------------------------------
TERMS = ("lines", "self", "foreign", "co2", "n2")


def split_error(full, eff, rfull, reff):
    """Error by interval; by term (n, 2, 14 each) with the overlap as remainder: the six add up to the error."""
    E = full - rfull
    T = {t: eff[t] - reff[t] for t in TERMS}
    T["overlap"] = E - sum(T.values())
    return E, T


def joint(full, eff_none, rfull, rnone):
    """Error of self and foreign continuum left out together, (n, 14)."""
    return (full - eff_none) - (rfull - rnone)


def taken(before, after):
    return 1 - abs(after) / abs(before)


def rule(ways):
    """ways: name -> four shares taken away (rms, 3-5, 5-10, above 40)."""
    ok = {w: sum(x >= 0.5 for x in s) >= 3 and s[3] >= 0.5 for w, s in ways.items()}
    return "POINTS AT THE CONTINUUM" if all(ok.values()) else "ELSEWHERE", ok


def table_lines(title, cols, rows, fmt="%+7.2f"):
    print("\n" + title + "\n" + " " * 26 + "".join("%9s" % c for c in cols))
    for n, v in rows:
        print("  %-24s" % n + "".join("%9s" % (fmt % x) for x in v))


def show_split(title, E, T, groups):
    names = [n for n, _ in groups]
    m = lambda x: [float(x[a].mean()) for _, a in groups]
    table_lines(title + ", by interval [W m-2]", names, [("%d-%d" % BANDS[b], m(E[:, b])) for b in range(14)] + [("sum of the positive", [sum(max(E[a, b].mean(), 0) for b in range(14)) for _, a in groups]),
                ("sum of the negative", [sum(min(E[a, b].mean(), 0) for b in range(14)) for _, a in groups]), ("ALL", m(E.sum(1)))])
    table_lines(title + ", by term (effect in the form - effect line by line)", names, [(t, m(x.sum(1))) for t, x in T.items()] + [("self + foreign", m((T["self"] + T["foreign"]).sum(1))), ("ALL", m(E.sum(1)))])
    for n, a in groups:
        table_lines(f"{title}, {n}: interval by term", [*T, "ALL"], [("%d-%d" % BANDS[b], [x[a, b].mean() for x in T.values()] + [E[a, b].mean()]) for b in range(14)])


def practice():
    """The 104 practice columns as the judging tool wants them (as tools/lw_judge_same_numbers.py does)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        for k in range(104):
            np.savez(d / f"{k}.npz", **{a: v for s in ("fit", "fitfull") if (f := FIX / f"ref/{s}/{k}.npz").exists() for a, v in np.load(f).items()})
        z, R = j.load(FIX / "columns/fit.npz", d, "fit")
        R = {n: np.array(v) for n, v in R.items()}
    R.setdefault("c10000_lev", np.full_like(R["c10000_iso"], np.nan))
    return z, R


def compare_rows(title, forms, z, R, limit=None):
    """Every row of the judging tool, for each form side by side; prints the missed or changed ones, all of part 2 and part 4."""
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        rows = [j.run(f, j.Today(), z, R, limit).r for f in forms.values()]
    print("\n" + title + "\n  %-104s %8s" % ("", "limit") + "".join("%18s" % n for n in forms))
    out, n, shown = {}, 0, 0
    for rs in zip(*rows):
        assert len({(r["part"], r["name"].split(" (reference")[0]) for r in rs}) == 1
        key = (rs[0]["part"], rs[0]["name"].split(" (")[0])
        out[key] = [r["value"] for r in rs]
        if rs[0]["part"].startswith("T "):
            continue
        n += 1
        worse = any(abs(r["value"]) > abs(rs[0]["value"]) + 0.02 * r["limit"] for r in rs[1:]) if "ratio" not in rs[0]["name"] else any(abs(r["value"] - 1) > abs(rs[0]["value"] - 1) + 0.01 for r in rs[1:])
        if worse or rs[0]["part"].startswith(("2 ", "4 ", "D ")) or len({r["state"] for r in rs}) > 1 or any(r["state"] == "MISS" for r in rs) or any(abs(r["value"] - rs[0]["value"]) > 0.2 * r["limit"] for r in rs):
            print("  %-104s %8.2f" % ((rs[0]["part"][:44] + " | " + rs[0]["name"])[:104], rs[0]["limit"]) + "".join("%+10.3f %-7s" % (r["value"], {"cannot be judged": "(n.j.)", "missing": "none"}.get(r["state"], r["state"])) for r in rs) + ("  worse" if worse else ""))
            shown += 1
    print(f"  ({n - shown} rows more: met before and after, no worse by more than 2 % of the limit)")
    return out


def report():
    c, strengths = constants(CONSTANTS)
    tabs = {"b1": ckd_table("mean"), "b2": ckd_table("transmission")}
    print("MT_CKD 4.3 by interval at 260 K, 500 hPa [cm2 molecule-1] per unit of vapour share (self) and of dry air (foreign); the fitted continuum in the same unit")
    i260, e = int(np.argmin(abs(tabs["b1"][0] - 260))), 500e2 / 101300
    from lw_fewband import E_REF
    table_lines("", ["self b1", "self b2", "for. b1", "for. b2", "fitted"], [("%d-%d" % BANDS[b], [np.exp(tabs[w][1][x, b, i260]) * e for x in (0, 1) for w in ("b1", "b2")] + [c[5 if b < 13 else 6] * 500e2 / E_REF * MW / NA * 1e4]) for b in range(14)], "%.1e")
    # a: the earth columns
    z, R = j.load(FIX / "columns/earth.npz", FIX / "ref/earth", "earth")
    wet = z["pw"] >= 3
    y = {k: v[wet] for k, v in z.items()}
    B = lambda n: np.stack([np.load(FIX / f"ref/earth/{k}.npz")[n] for k in y["index"]])
    P = [np.load(OUT / f"earth_{k}.npz") for k in y["index"]]
    Q = lambda n: np.stack([p[n] for p in P])
    rfull = B("c400_bands")
    reff = dict(lines=rfull - Q("nolines"), self=rfull - Q("noself"), foreign=rfull - Q("nofor"), co2=rfull - B("c0_bands"), n2=rfull - B("nn2_400_bands"))
    full, eff = form_effects(y, c, strengths, 4e-4)
    groups = [(label(b), (y["pw"] >= b[0]) & (y["pw"] < b[1])) for b in BINS] + [("all", np.ones(len(y["ts"]), bool))]
    E, T = split_error(full[:, 1], {k: v[:, 1] for k, v in eff.items()}, rfull[:, 1], {k: v[:, 1] for k, v in reff.items()})
    total = E.sum(1)
    want = j.run(New(c, strengths), j.Today(), z, R).r
    verdict = {r["name"].split(" (")[0]: r["value"] for r in want if r["part"].startswith("2 ")}
    assert abs(rms(total) - verdict["earth down rms"]) < 0.01 and abs(total[groups[4][1]].mean() - verdict["earth down mean, vapour 40-"]) < 0.01, "the split does not add up to the rows of the verdict"
    print("\nA. EARTH COLUMNS, flux to the ground at 400 ppm, form of round 5 - line by line (%d columns)" % len(total))
    show_split("earth, down", E, T, groups)
    table_lines("earth, down: effects themselves, form | line by line", [n for n, _ in groups], [x for t in (*TERMS, "strong") for x in [(t + ", form", [eff[t][a, 1].sum(1).mean() for _, a in groups])] + ([(t + ", lbl", [reff[t][a, 1].sum(1).mean() for _, a in groups])] if t in reff else [])])
    J = joint(full[:, 1], ends(Swapped(y["ph"], y["t"], y["q"], y["ts"], y["g"], strengths, off=("cont", "foreign")), c, 4e-4)[:, 1], rfull[:, 1], Q("nocont")[:, 1])
    table_lines("self and foreign left out TOGETHER: error of the joint effect (the rule uses the sum of the two single ones)", [n for n, _ in groups], [("%d-%d" % BANDS[b], [J[a, b].mean() for _, a in groups]) for b in range(14)] + [("ALL, together", [J[a].sum(1).mean() for _, a in groups]), ("ALL, sum of the two", [(T["self"] + T["foreign"])[a].sum(1).mean() for _, a in groups])])
    ms = np.mean(total**2)
    table_lines("rms row: share of the mean square", ["share"], [("%d-%d" % BANDS[b], [np.mean(total * E[:, b]) / ms]) for b in range(14)] + [(t, [np.mean(total * x.sum(1)) / ms]) for t, x in T.items()])
    # d: the sources
    dE = (B("c400_411_bands") - rfull)[:, 1]
    table_lines("D. MT_CKD 4.1.1 - 4.3, line by line, down, by interval", [n for n, _ in groups], [("%d-%d" % BANDS[b], [dE[a, b].mean() for _, a in groups]) for b in range(14)] + [("ALL", [dE[a].sum(1).mean() for _, a in groups]), ("rms", [rms(dE[a].sum(1)) for _, a in groups])])
    # b: the substitution
    print("\nNOTE for B: simplifications of the stored reference in very wet, hot air (`share`):")
    print("  " + (FIX / "diag_share.txt").read_text().strip().replace("\n", "\n  "))
    forms = {"round 5": New(c, strengths)} | {n: New(c, strengths, t) for n, t in tabs.items()}
    held = j.load(FIX / "columns/held.npz", FIX / "ref/held", "held")
    rows = compare_rows("B. SUBSTITUTION, rows of the judging on `held` + `earth` (seen columns, NO judging)", forms, *j.join([held, (z, R)]), (FIX / "columns/limit.npz", FIX / "ref"))
    compare_rows("B. SUBSTITUTION, the 104 practice columns", forms, *practice())
    for n, t in tabs.items():
        f2, e2 = form_effects(y, c, strengths, 4e-4, t)
        E2, T2 = split_error(f2[:, 1], {k: v[:, 1] for k, v in e2.items()}, rfull[:, 1], {k: v[:, 1] for k, v in reff.items()})
        table_lines(f"earth, down, after {n}, by interval", [g for g, _ in groups], [("%d-%d" % BANDS[b], [E2[a, b].mean() for _, a in groups]) for b in range(14)] + [("ALL", [E2[a].sum(1).mean() for _, a in groups])])
        table_lines(f"earth, down, after {n}, by term", [g for g, _ in groups], [(k, [x[a].sum(1).mean() for _, a in groups]) for k, x in T2.items()])
    # the rule
    four = ["earth down rms", "earth down mean, vapour 3-5", "earth down mean, vapour 5-10", "earth down mean, vapour 40-"]
    part = next(k[0] for k in rows if k[0].startswith("2 "))
    v = np.array([rows[part, n] for n in four])
    less = total - (T["self"] + T["foreign"]).sum(1)
    a = [rms(less)] + [less[groups[i][1]].mean() for i in (0, 1, 4)]
    ways = {"a, split": [taken(x, y) for x, y in zip(v[:, 0], a)], "b1, mean coefficient": [taken(*x) for x in v[:, [0, 1]]], "b2, mean transmission": [taken(*x) for x in v[:, [0, 2]]]}
    lj = total - J.sum(1)
    aj = [rms(lj)] + [lj[groups[i][1]].mean() for i in (0, 1, 4)]
    table_lines("beside the rule: way a with the continua left out together", ["rms", "3-5", "5-10", "40-"], [("taken away", [taken(x, y) for x, y in zip(v[:, 0], aj)]), ("the rows", aj)], "%+.2f")
    print("  the answer would then be: " + rule(ways | {"a, split": [taken(x, y) for x, y in zip(v[:, 0], aj)]})[0])
    table_lines("THE RULE: share of the four missed rows taken away (1 - |after| / |before|)", ["rms", "3-5", "5-10", "40-"], list(ways.items()), "%+.2f")
    table_lines("the rows themselves", ["rms", "3-5", "5-10", "40-"], [("round 5", v[:, 0]), ("a, split", a), ("b1", v[:, 1]), ("b2", v[:, 2])])
    answer, ok = rule(ways)
    print("\nANSWER BY THE RULE (10.21): " + answer + " | " + ", ".join(f"{w}: {'yes' if x else 'no'}" for w, x in ok.items()))
    # c: P3
    z = p3_columns()
    hot = np.nonzero(z["hot"])[0]
    assert len(hot) == 12 and z["low"].sum() == 378
    x, S = {k: v[hot] for k, v in z.items()}, {}
    for f in OUT.glob("p3_*.npz"):
        S |= dict(np.load(f))
    assert all(np.isfinite(v).all() and v.min() > -1e-6 for v in S.values()), "a broken reference column"
    Q = lambda n: np.stack([S[f"{m}_{n}"] for m in hot])
    rfull = Q("full")
    reff = dict(lines=rfull - Q("nolines"), self=rfull - Q("noself"), foreign=rfull - Q("nofor"), co2=rfull - Q("noco2"), n2=rfull - Q("non2"))
    full, eff = form_effects(x, c, strengths, x["co2"])
    groups = [("rh %.2f" % r, abs(np.array([y["rh"] for y in json.load(open(ROOT / "docs/radiation/calibration.json"))["lw_rows"]])[hot] - r) < 1e-9) for r in (0.75, 1.0)] + [("all 12", np.ones(12, bool))]
    outside = SB * x["ts"] ** 4 - Swapped(x["ph"], x["t"], x["q"], x["ts"], x["g"], strengths).Bs.sum(1)  # emission outside 10-3000 cm-1, straight to space
    print("\nC. THE 12 HOT, WET P3 COLUMNS")
    cols = ["OLR", "down"]
    for i, n in enumerate(cols):
        E, T = split_error(full[:, i], {k: v[:, i] for k, v in eff.items()}, rfull[:, i], {k: v[:, i] for k, v in reff.items()})
        show_split("P3 hot, " + n, E, T, groups)
        J = joint(full[:, i], ends(Swapped(x["ph"], x["t"], x["q"], x["ts"], x["g"], strengths, off=("cont", "foreign")), c, x["co2"])[:, i], rfull[:, i], Q("nocont")[:, i])
        table_lines(f"P3 hot, {n}: self and foreign left out together", [g for g, _ in groups], [("ALL, together", [J[a].sum(1).mean() for _, a in groups]), ("ALL, sum of the two", [(T["self"] + T["foreign"])[a].sum(1).mean() for _, a in groups])])
        d4 = (Q("411") - rfull)[:, i].sum(1)
        lbl = rfull[:, i].sum(1) + (outside if i == 0 else 0)
        new = {k: ends(Swapped(x["ph"], x["t"], x["q"], x["ts"], x["g"], strengths, table=t), c, x["co2"])[:, i].sum(1) + (outside if i == 0 else 0) for k, t in ((("round 5", None),) + tuple(tabs.items()))}
        rr = x["olr" if i == 0 else "down"]
        table_lines(f"P3 hot, {n}: mean and rms of the difference", ["mean", "rms"], [(f"{k} - lbl", [mean(v - lbl), rms(v - lbl)]) for k, v in new.items()] + [("a, split - lbl", [mean(new["round 5"] - lbl - (T["self"] + T["foreign"]).sum(1)), rms(new["round 5"] - lbl - (T["self"] + T["foreign"]).sum(1))])]
                    + [(f"{k} - RRTMG", [mean(v - rr), rms(v - rr)]) for k, v in new.items()] + [("RRTMG - lbl", [mean(rr - lbl), rms(rr - lbl)]), ("lbl 4.1.1 - 4.3", [mean(d4), rms(d4)]), ("today - RRTMG", [mean(x["old_olr" if i == 0 else "old_down"] - rr), rms(x["old_olr" if i == 0 else "old_down"] - rr)])])
        print("  taken away (rms against line by line): a %+.2f, b1 %+.2f, b2 %+.2f" % tuple(taken(rms(new["round 5"] - lbl), y) for y in (rms(new["round 5"] - lbl - (T["self"] + T["foreign"]).sum(1)), rms(new["b1"] - lbl), rms(new["b2"] - lbl))))
    print("\nP3 criterion 2 [W m-2 rms against RRTMG, limit 8 at 0.3-1 bar], without CH4 and N2O | with 1.9 and 0.33 ppm")
    c3, s3 = constants(HERE / "lw_fewband_round3.json")
    for name, cc, st, t in (("round 3 (8.88 / 4.98 and 8.33 / 5.24 in Rust)", c3, s3, None), ("round 5", c, strengths, None), ("round 5, b1", c, strengths, tabs["b1"]), ("round 5, b2", c, strengths, tabs["b2"])):
        F = Swapped(z["ph"], z["t"], z["q"], z["ts"], z["g"], st, table=t)
        o = SB * z["ts"] ** 4 - F.Bs.sum(1)
        for tr in ({}, dict(ch4=1.9e-6, n2o=0.33e-6)):
            r = ends(F, cc, z["co2"], **tr).sum(2)
            eo, ed = r[:, 0] + o - z["olr"], r[:, 1] - z["down"]
            print("  %-48s %-10s" % (name, "with" if tr else "without") + " | ".join("%s: OLR %.2f, down %.2f" % (n, rms(eo[m]), rms(ed[m])) for n, m in (("378 columns", z["low"]), ("without the 12", z["low"] & ~z["hot"]), ("2 and 3 bar", ~z["low"]))))


def selftest(tab, hitran):
    # averages, by hand: two equal halves with k = 0 and 2, mean 1; transmission (1 + e^-2) / 2
    k, w = np.array([0.0, 2.0]), np.ones(2)
    assert averaged(k, w, "mean") == 1 and abs(averaged(k, w, "transmission") + np.log((1 + np.exp(-2)) / 2)) < 1e-12
    assert abs(averaged(np.full(5, 3e-22), np.arange(1.0, 6), "transmission") / 3e-22 - 1) < 1e-12
    # the split adds up; the rule on made-up shares
    rng = np.random.default_rng(1)
    a, b = ({t: rng.normal(size=(3, 14)) for t in TERMS} for _ in range(2))
    f, r = rng.normal(size=(3, 14)), rng.normal(size=(3, 14))
    E, T = split_error(f, a, r, b)
    assert np.allclose(sum(T.values()), f - r) and np.allclose(T["self"], a["self"] - b["self"])
    y = [0.6, 0.6, 0.1, 0.6]
    assert rule(dict(a=y, b=y))[0].startswith("POINTS") and rule(dict(a=y, b=[0.6, 0.6, 0.6, 0.4]))[0] == "ELSEWHERE" and rule(dict(a=y, b=[0.6, 0.1, 0.1, 0.9]))[0] == "ELSEWHERE"
    assert abs(taken(4.0, -1.0) - 0.75) < 1e-12 and taken(4.0, 5.0) < 0
    # the form: ends = fluxes; switches; MT_CKD put in by hand
    z = p3_columns()
    m = np.array([0, 100, 377, *np.nonzero(z["hot"])[0][:2]])
    z = {k: v[m] for k, v in z.items()}
    c, s = constants(CONSTANTS)
    form = lambda **k: Swapped(z["ph"], z["t"], z["q"], z["ts"], z["g"], s, **k)
    F, G = Form(z["ph"], z["t"], z["q"], z["ts"], z["g"], s).fluxes(c, 4e-4), form()
    e = ends(G, c, 4e-4).sum(2)
    assert np.allclose(e[:, 1], F[:, 1, -1], atol=1e-9) and np.allclose(e[:, 0] + SB * z["ts"] ** 4 - G.Bs.sum(1), F[:, 0, 0], atol=1e-9)
    assert np.allclose(form(off=("lines", "cont")).tau(c, 4e-4)[0], G.tau(c, 4e-4, h2o=0.0)[0], rtol=1e-9)
    t1 = ckd_table("mean")
    A, idx, _ = form(table=t1).tau(c, 4e-4)
    N, _, _ = form(off=("cont",)).tau(c, 4e-4)
    from lbl_ref import Ref  # one layer, one interval: the coefficient from the file by the reference's own expression
    n, l, b = 4, 25, 8
    ref = Ref(tab, hitran)
    nu, T_, p = np.arange(850.5, 980), z["t"][n, l], 0.5 * (z["ph"][n, l] + z["ph"][n, l + 1])
    cs, cf, nt = (np.interp(nu, ref.w, y) for y in ref.ckd)
    vm = z["q"][n, l] / 0.622 / (1 + z["q"][n, l] * (1 / 0.622 - 1))
    con = (cs * (296 / T_) ** nt * vm + cf * (1 - vm)) * nu * np.tanh(C2 * nu / (2 * T_)) * (p / 101300.0) * (296.0 / T_)
    want = np.sum(con * planck(nu, T_)) / planck(nu, T_).sum() * (z["ph"][n, l + 1] - z["ph"][n, l]) / z["g"][n] * z["q"][n, l] / 18.015e-3 * NA / 1e4 * D
    got = (A - N)[n, np.nonzero(idx == b)[0][0], l]
    assert abs(got / want - 1) < 1e-3, (got, want)
    # the line-by-line code with switches gives the stored fluxes: full, without vapour, 4.1.1, without N2-N2
    R, earth = reference(tab, hitran), np.load(FIX / "columns/earth.npz")
    ks = [int(np.argmin(abs(earth["pw"] - x))) for x in (4, 15, 60)]
    for k in ks:
        r = R.split(earth["ph"][k], earth["t"][k], earth["q"][k], float(earth["ts"][k]), float(earth["g"][k]), dict(c400=dict(co2=4e-4), nh2o400=dict(co2=4e-4, h2o=0), c400_411=dict(co2=4e-4, ckd="411"), nn2_400=dict(co2=4e-4, n2=0), c0=dict(co2=0.0), dry=dict(co2=4e-4, self=0, foreign=0, lines=0)))
        d = {n: float(abs(r[n] - np.load(FIX / f"ref/earth/{k}.npz")[n + "_bands"]).max()) for n in r if n != "dry"}
        print("earth", k, "largest difference to the stored fluxes by interval [W m-2]:", {n: "%.1e" % x for n, x in d.items()})
        assert max(d.values()) < 0.01 and abs(r["dry"] - r["nh2o400"]).max() < 1e-9
    R.far = 0.01  # the direct lines against the tables where both hold (shares 0.01 to 0.03)
    k = ks[2]
    r = R.split(earth["ph"][k], earth["t"][k], earth["q"][k], float(earth["ts"][k]), float(earth["g"][k]), dict(c400=dict(co2=4e-4)))["c400"]
    d = float(abs(r - np.load(FIX / f"ref/earth/{k}.npz")["c400_bands"]).max())
    print("earth %d, lines of the wet layers computed directly instead of from the tables: largest difference by interval %.3f W m-2" % (k, d))
    assert d < 0.1
    print("diagnosis tool: made-up cases and stored fluxes as expected")


def share_check(tab, hitran):
    """Simplifications of the stored reference in very wet air: stored - direct lines, 400 ppm [W m-2]; direct where the vapour share is above 0.1,
    and direct in every layer (the tables have no self-broadening above 100 hPa and below 230 K)."""
    R = reference(tab, hitran)
    for kind, k in (("held", 220), ("fit", 33), ("limit", 8), ("limit", 9), ("earth", 150), ("earth", 155)):
        z, out = np.load(FIX / f"columns/{kind}.npz"), []
        for R.far in (XS, 0.0):
            r = R.split(z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), dict(c400=dict(co2=4e-4)))["c400"]
            d = np.load(FIX / f"ref/{kind}/{k}.npz")["c400_bands"] - r
            out.append("OLR %+.3f, down %+.3f" % tuple(d.sum(1)))
        print("%s %d (largest share %.3f): above 0.1 direct: %s | all direct: %s" % (kind, k, (z["q"][k] / 0.622 / (1 + z["q"][k] * (1 / 0.622 - 1))).max(), *out), flush=True)


if __name__ == "__main__":
    {"share": share_check, "selftest": selftest, "lines": lines, "report": report}[sys.argv[1]](*sys.argv[2:])
