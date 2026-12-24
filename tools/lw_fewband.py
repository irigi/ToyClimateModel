"""The few-band longwave form and the fit of its nine vapour constants (docs/plans/lw-dry-repair.md, sections 2, 10.1, 10.12, 10.13).

    .rrtmg/bin/python tools/lw_fewband.py selftest                               exact limits, recovery of known constants from made-up fluxes
    .rrtmg/bin/python tools/lw_fewband.py fit ROUND.json FIT.npz REF_DIR OUT.json   one round: weights, bounds and starts come from ROUND.json
    .rrtmg/bin/python tools/lw_fewband.py score OUT.json FIT.npz REF_DIR FULL_DIR   the measure that ranks the rounds; the CO2 gate rows in moist air (information)

Vapour after Williams (2026, JAMES, doi:10.1029/2025MS005405), eqs. 4, 6-8, Table 1; CO2, CH4, N2O strengths from tools/lw_strengths3.json
(variant r8, frozen); N2-N2 from HITRAN (N2-N2_2021.cia).
A strengths file with vapour entries (plan, 10.18; `lw_vapour_class.py`) gives those intervals one more class for the strongest vapour lines; the constants file names it. One temperature per layer, diffusivity 1.66. Arrays: columns first, top layer first."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calibrate_radiation as cal
from lbl_ref import KB, NA, SB, planck
from lw_strengths import kappa

D, CP, MA, MC, MW = 1.66, 1004.64, 28.965e-3, 44.0095e-3, 18.015e-3
BANDS = [(10, 200), (200, 350), (350, 500), (500, 580), (580, 630), (630, 700), (700, 760), (760, 850), (850, 980), (980, 1080), (1080, 1250), (1250, 1450), (1450, 1700), (1700, 3000)]
NAMES = ["k_rot", "k_vr", "l_rot", "l_vr1", "l_vr2", "k_cnt1", "k_cnt2", "sigma", "a_w"]
WILLIAMS = np.array([37.0, 5.0, 56.0, 37.0, 52.0, 0.004, 0.0002, 0.02, 0.0])
TR, PR = 260.0, 500e2
E_REF = float(cal.qsat(TR, 1.0) * cal.RV / cal.RD)  # saturation vapour pressure at 260 K
STRENGTHS = "lw_strengths3.json"
OZONE = (0.12098538288505356, 10.38394507653556, 0.2385839301554706, 6429.6, 1.0)  # lw_ozone_band and placement of question 26
HITRAN = HERE.parent / "out/lwfix/hitran"


def line_curve(nu, c):
    """ln of Williams' eq. 4 at 260 K, 500 hPa [m2 kg-1]."""
    rot, vr, lr, l1, l2 = c[:5]
    return np.where(nu < 200, np.log(rot), np.where(nu < 1000, np.log(rot) - (nu - 200) / lr, np.where(nu < 1450, np.log(vr) - (1450 - nu) / l1, np.where(nu < 1700, np.log(vr), np.log(vr) - (nu - 1700) / l2))))


_NU = [np.linspace(lo, min(hi, 2500), 1001) for lo, hi in BANDS]
_PW = [planck(nu, TR) for nu in _NU]


def line_strengths(c):
    return np.exp([np.trapezoid(w * line_curve(nu, c), nu) / np.trapezoid(w, nu) for nu, w in zip(_NU, _PW)])


_n2 = {}


def n2_table(hitran=HITRAN):
    """ln of the N2-N2 strength [cm5 molecule-2] by interval and temperature, -inf where there is none."""
    from lbl_dry import cia_on, read_cia
    if not _n2:
        rot, fun = read_cia(pathlib.Path(hitran) / "N2-N2_2021.cia")
        ts, K = np.arange(150.0, 321.0, 10.0), np.zeros((14, 18))
        n = D * 1e5 / 9.81 / MA * NA / 1e4
        for b, (lo, hi) in enumerate(BANDS):
            nu = np.arange(lo + 0.25, hi, 0.5)
            tc, kc = cia_on(rot if lo < 1500 else fun, nu)
            for j, t in enumerate(ts):
                k = np.array([np.interp(t, tc, kc[:, i]) for i in range(nu.size)]) if kc.any() else np.zeros(nu.size)
                u, w = n * PR / (KB * t) / 1e6, planck(nu, t)
                K[b, j] = -np.log(np.sum(w * np.exp(-k * u)) / w.sum()) / u if k.any() else 0.0
        _n2["t"], _n2["k"] = ts, np.maximum(K, 0)
    return _n2["t"], _n2["k"]


class Form:
    """Columns with everything that does not depend on the nine constants worked out once."""
    def __new__(cls, ph=None, t=None, q=None, ts=None, g=None, strengths=None, *a, **k):
        if cls is Form and "_full" in pathlib.Path(strengths or "").name:  # all vapour computed (plan, 10.23)
            assert __name__ == "lw_fewband", "use this tool through its import, not as a script, with a computed-vapour file"
            from lw_vapour_full import Full
            return object.__new__(Full)
        return object.__new__(cls)

    def __init__(self, ph, t, q, ts, g, strengths=None):
        self.ph, self.t, self.q, self.ts = (np.asarray(x, float) for x in (ph, t, q, ts))
        self.g = np.broadcast_to(np.asarray(g, float), self.ts.shape)
        self.p, self.air = 0.5 * (self.ph[:, 1:] + self.ph[:, :-1]), np.diff(self.ph, axis=1) / self.g[:, None]
        r = json.load(open(HERE / (strengths or STRENGTHS)))
        co2 = [x for x in r if x["gas"] == "co2" and x["variant"] == ("r8" if x["hi"] <= 850 else "A")]
        wet = {(x["lo"], x["hi"]): x for x in r if x["gas"] == "h2o"}
        self.terms = []  # (interval, share, CO2 strength in every layer or None, strength of the strongest vapour lines or None)
        for b, (lo, hi) in enumerate(BANDS):
            c, w = [x for x in co2 if (x["lo"], x["hi"]) == (lo, hi)], wet.pop((lo, hi), None)
            if w:
                assert not c and 0 < w["share"] < 1, "a vapour class only in an interval without CO2"
                self.terms += [(b, w["share"], None, kappa(w, self.p, self.t)), (b, 1 - w["share"], None, None)]
            else:
                self.terms += [(b, x["share"], kappa(x, self.p, self.t), None) for x in c] or [(b, 1.0, None, None)]
        n = sum(x[3] is not None for x in self.terms)
        assert not wet and len(self.terms) == 36 + n <= 44, (wet, len(self.terms))
        self.trace = {g: [(BANDS.index((x["lo"], x["hi"])), kappa(x, self.p, self.t)) for x in r if x["gas"] == g] for g in ("ch4", "n2o")}
        nus = [np.linspace(lo, hi, 400) for lo, hi in BANDS]
        self.B = np.stack([np.trapezoid(planck(nu, self.t[..., None]), nu, axis=-1) for nu in nus], 1)  # (n, 14, L)
        self.Bs = np.stack([np.trapezoid(planck(nu, self.ts[:, None]), nu, axis=-1) for nu in nus], 1)
        tn, kn = n2_table()
        tc = np.clip(self.t, tn[0], tn[-1])
        self.vm = self.q / 0.622 / (1 + self.q * (1 / 0.622 - 1))
        self.n2 = np.stack([np.interp(tc, tn, k) for k in kn], 1) * (self.p * (1 - self.vm) / (KB * self.t) / 1e6)[:, None]
        self.tc = np.clip(self.t, 150.0, 320.0)
        self.e = self.p * self.vm

    def tau(self, c, co2, h2o=1.0, n2=1.0, ch4=0.0, n2o=0.0, o3=False):
        """Flux optical depth of every term and layer (n, terms, L), and the terms' interval and share."""
        nd = self.air * (1 - self.q) / ((1 - co2) * MA + co2 * MC) * NA / 1e4
        mw = self.air * self.q * h2o
        line = line_strengths(c)[None, :, None] * (self.p / PR * np.exp(c[8] * (self.tc - TR)))[:, None]
        cnt = np.where(np.arange(14) < 13, c[5], c[6])[None, :, None] * (self.e * h2o / E_REF * np.exp(c[7] * (TR - self.tc)))[:, None]
        line, gray = line * mw[:, None], cnt * mw[:, None] + n2 * self.n2 * (nd * (1 - co2) ** 2)[:, None]
        for gas, amount in (("ch4", ch4), ("n2o", n2o)):
            for b, k in self.trace[gas]:
                gray[:, b] += k * nd * amount
        T, idx, share = [], [], []
        for b, s, k, w in self.terms:
            x = gray[:, b] + (line[:, b] if w is None else w * mw * NA / MW / 1e4) + (0 if k is None else k * nd * co2)
            if o3 and BANDS[b] == (980, 1080):
                f, core, wing, p0, width = OZONE
                w = np.exp(-0.5 * (np.log(self.p / p0) / width) ** 2) * np.diff(self.ph, axis=1) / self.p
                w /= w.sum(1, keepdims=True)
                T += [x * D + core * w * D, x * D + wing * w * D]
                idx, share = idx + [b, b], share + [f, 1 - f]
            else:
                T.append(x * D)
                idx, share = idx + [b], share + [s]
        return np.stack(T, 1), np.array(idx), np.array(share)

    def fluxes(self, c, co2, **k):
        """Up and down (n, 2, L + 1)."""
        tau, idx, share = self.tau(c, co2, **k)
        tr, B, bs = np.exp(-tau), self.B[:, idx] * share[None, :, None], self.Bs[:, idx] * share[None]
        n, _, L = tau.shape
        out, i = np.zeros((n, 2, L + 1)), np.zeros(bs.shape)
        for l in range(L):
            i = i * tr[..., l] + B[..., l] * (1 - tr[..., l])
            out[:, 1, l + 1] = i.sum(1)
        i = bs.copy()
        out[:, 0, L] = i.sum(1)
        for l in range(L - 1, -1, -1):
            i = i * tr[..., l] + B[..., l] * (1 - tr[..., l])
            out[:, 0, l] = i.sum(1)
        out[:, 0] += (SB * self.ts**4 - bs.sum(1))[:, None]
        return out


def cooling(f, ph, g):
    """K per day, positive = cooling."""
    return np.broadcast_to(g, (len(f),))[:, None] / CP * np.diff(f[:, 1] - f[:, 0], axis=1) / np.diff(ph, axis=1) * 86400


def forcing(a, b, lev):
    """Net down in b minus net down in a at one level per column."""
    x = (b[:, 1] - b[:, 0]) - (a[:, 1] - a[:, 0])
    return x[np.arange(len(x)), lev]


AMOUNTS = (0, 100, 400, 1600)


VAPOUR = (("up to 8", -1.0, 8.0), ("8 to 120", 8.0, 120.0), ("above 120", 120.0, np.inf))  # largest vapour above 50 hPa [mg/kg]; fixed before the judging (plan, 10.15)


def high_vapour(p, q):
    """Largest vapour of a column in its layers above 50 hPa [mg/kg]."""
    return np.where(p < 50e2, q, 0.0).max(1) * 1e6


def constants(path):
    """The nine constants of a round and the strengths file they belong to."""
    c = json.load(open(path))
    return np.array([c["constants"][n] for n in NAMES]), c.get("strengths", STRENGTHS)


class Problem:
    def __init__(self, form, ref, trop, pw, weights):
        """ref: CO2 amount -> (n, 2, 27) fluxes."""
        self.f, self.ref, self.trop, self.w = form, ref, trop, weights
        self.groups = {"between": (pw >= 0.01) & (pw < 3), "moist": pw >= 3}
        q = high_vapour(form.p, form.q)  # with `cooling_by_vapour` (10.18) the cooling above 50 hPa counts by vapour group instead
        self.high = {n: (pw >= 0.01) & (q > lo) & (q <= hi) for n, lo, hi in VAPOUR} if weights.get("cooling_by_vapour") else self.groups
        self.dp = np.diff(form.ph, axis=1)

    def quantities(self, c):
        """Weighted residuals by quantity: name -> (values (n, m), relative weight of each value or None)."""
        F = {x: self.f.fluxes(c, x * 1e-6) for x in AMOUNTS}
        E = {x: F[x] - self.ref[x] for x in AMOUNTS}
        w, n, p = self.w, len(self.f.ts), self.f.p
        top = np.zeros(n, int)
        trop = np.where(self.trop > 0, self.trop, 0)
        fo = lambda lev: np.stack([forcing(E[a], E[b], lev) / np.log2(b / a) for a, b in ((100, 400), (400, 1600))], 1)
        has = np.repeat((self.trop > 0)[:, None], 2, 1).astype(float)
        cool = np.stack([cooling(E[x], self.f.ph, self.f.g) for x in AMOUNTS], 1)  # (n, 4, L)
        high = np.repeat((p < 50e2)[:, None], len(AMOUNTS), 1).astype(float)
        low = np.repeat(((p >= 50e2) * self.dp / self.f.ph[:, -1:])[:, None], len(AMOUNTS), 1)
        flat = lambda x: x.reshape(n, -1)
        return {"olr": (np.stack([E[x][:, 0, 0] for x in AMOUNTS], 1) / w["olr"], None), "down": (np.stack([E[x][:, 1, -1] for x in AMOUNTS], 1) / w["down"], None),
                "forcing_top": (fo(top) / w["forcing"], None), "forcing_trop": (fo(trop) / w["forcing"], has),
                "cooling_high": (flat(cool) / w["cooling_high"], flat(high)), "cooling_low": (flat(cool) / w["cooling_low"], flat(low))}

    def residuals(self, c):
        out = []
        for name, (v, rel) in self.quantities(c).items():
            for g, m in (self.high if name == "cooling_high" else self.groups).items():
                if not m.any() or (rel is not None and not rel[m].any()):
                    continue
                r = np.ones_like(v[m]) if rel is None else rel[m]
                out.append((v[m] * np.sqrt(r / r.sum() * self.w.get("share", {}).get(f"{g}.{name}", 1.0))).ravel())
        return np.concatenate(out)


def solve(prob, lower, upper, starts):
    """Bounded least squares in coordinates 0..1 between the bounds (logarithmic for strengths and widths)."""
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    lg = np.arange(9) < 7
    a, b = np.where(lg, np.log(np.where(lg, lower, 1)), lower), np.where(lg, np.log(np.where(lg, upper, 1)), upper)
    back = lambda x: np.where(lg, np.exp(np.where(lg, a + x * (b - a), 0)), a + x * (b - a))
    res = []
    for s in starts:
        x0 = np.clip((np.where(lg, np.log(np.where(lg, s, 1)), s) - a) / (b - a), 1e-6, 1 - 1e-6)
        r = least_squares(lambda x: prob.residuals(back(x)), x0, bounds=(0, 1), xtol=1e-10, ftol=1e-10, gtol=1e-10, max_nfev=300)
        res.append((2 * r.cost, back(r.x), r.x, r.status, s))
    return sorted(res, key=lambda r: r[0]), back


def load(cols, ref, names):
    z = np.load(cols)
    z = {k: z[k] for k in z.files}
    R = {x: np.stack([np.load(pathlib.Path(ref) / f"{k}.npz")[f"c{x}_iso"] for k in range(len(z["ts"]))]) for x in names}
    return z, R


def pick(z, R, m):
    return {k: v[m] for k, v in z.items()}, {k: v[m] for k, v in R.items()}


def make(z, strengths=None):
    return Form(z["ph"], z["t"], z["q"], z["ts"], z["g"], strengths)


def fit(round_, cols, ref, out):
    cfg = json.load(open(round_))
    z, R = load(cols, pathlib.Path(ref) / "fit", AMOUNTS)
    z, R = pick(z, R, z["pw"] >= 0.01)
    prob = Problem(make(z, cfg.get("strengths")), R, z["trop"], z["pw"], cfg["weights"])
    lo, up = np.array(cfg["lower"]), np.array(cfg["upper"])
    rng = np.random.default_rng(cfg["seed"])
    u = rng.random((cfg["random_starts"], 9))
    lg = np.arange(9) < 7
    rand = np.where(lg, np.where(lg, lo, 1) * (np.where(lg, up, 1) / np.where(lg, lo, 1)) ** u, lo + u * (up - lo))
    res, _ = solve(prob, lo, up, [np.array(x) for x in cfg.get("starts", [cfg["start"]])] + list(rand))
    for cost, c, x, status, s in res:
        print("cost %.4f status %d | %s" % (cost, status, " ".join("%s %.4g" % v for v in zip(NAMES, c))))
    cost, c, x, *_ = res[0]
    edge = [n for n, v in zip(NAMES, x) if v < 1e-3 or v > 1 - 1e-3]
    print("start cost %.4f -> %.4f; at a bound: %s" % (float((prob.residuals(np.array(cfg["start"])) ** 2).sum()), cost, edge or "none"))
    for name, (v, rel) in prob.quantities(c).items():
        for g, m in (prob.high if name == "cooling_high" else prob.groups).items():
            r = np.ones_like(v[m]) if rel is None else rel[m]
            print("  %-8s %-13s weighted rms %.2f" % (g, name, np.sqrt((v[m] ** 2 * r).sum() / r.sum())))
    json.dump(dict(round=cfg, strengths=cfg.get("strengths", STRENGTHS), constants=dict(zip(NAMES, map(float, c))), cost=float(cost), at_bound=edge), open(out, "w"), indent=1)


GROUPS = [(0, 5), (5, 10), (10, 20), (20, 50)]


def rows_cooling(E, z, m, label):
    """rms above 50 hPa and the mean of each height group, columns with at least three layers there."""
    p = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / 100
    m = m & ((p < 50).sum(1) >= 3)
    h = cooling(E, z["ph"], z["g"])
    s = lambda a, b: h[m][(p[m] >= a) & (p[m] < b)]
    return [(f"{label} cooling > 50 hPa rms", np.sqrt(np.mean(s(0, 50) ** 2)), 0.5)] + [(f"{label} cooling {a}-{b} hPa mean", s(a, b).mean(), 0.5) for a, b in GROUPS if s(a, b).size]


def score_rows(c, z, R, full, strengths=None):
    """The rows of parts 1 to 4 that the `fit` columns can show, with the rule's limits (plan, 10.13)."""
    from lw_judge import Today, trace_effect
    form, n, rms = make(z, strengths), np.arange(len(z["ts"])), lambda x: float(np.sqrt(np.mean(np.square(x))))
    E = {x: form.fluxes(c, x * 1e-6) - R[x] for x in (0, 400, 1600)}
    bet, moist, rows = (z["pw"] >= 0.01) & (z["pw"] < 3), z["pw"] >= 3, []
    rows += [("between OLR rms", rms([E[x][bet, 0, 0] for x in E]), 4.0), ("between down rms", rms([E[x][bet, 1, -1] for x in E]), 6.0)]
    k = np.nonzero(moist)[0]
    r411 = np.stack([np.load(pathlib.Path(full) / f"{i}.npz")["c400_411_iso"] for i in z["index"][k]])
    zm = {a: v[k] for a, v in z.items()}
    today = Today().fluxes(zm, 400e-6) - r411 - trace_effect(zm, 400e-6)
    for name, a, b in (("OLR", 0, 0), ("down", 1, -1)):
        rows.append((f"moist {name} rms (today {rms(today[:, a, b]):.2f} + 0.2)", rms(E[400][k, a, b]), rms(today[:, a, b]) + 0.2))
    for g, m in (("moist", moist), ("between", bet)):
        for lev, l in (("top", np.zeros(len(n), int)), ("tropopause", np.where(z["trop"] > 0, z["trop"], 0))):
            x = forcing(E[400], E[1600], l)[m & ((z["trop"] > 0) | (lev == "top"))]
            rows += [(f"{g} forcing x4 {lev} mean", x.mean(), 1.0), (f"{g} forcing x4 {lev} rms", rms(x), 1.4)]
    for g, m in (("moist", moist), ("between", bet)):
        rows += rows_cooling(E[400], z, m, g)
    return rows, E


def score(res, cols, ref, full):
    c, strengths = constants(res)
    z, R = load(cols, pathlib.Path(ref) / "fit", (0, 400, 1600, 10000))
    z["index"] = np.arange(len(z["ts"]))
    rows, E = score_rows(c, z, R, full, strengths)
    for n, v, l in rows:
        print("  %-44s %+.2f  limit %.2f  ratio %.2f%s" % (n, v, l, abs(v) / l, "  MISS" if abs(v) > l else ""))
    r = np.array([abs(v) / l for _, v, l in rows])
    print("SCORE: rows above 1: %d of %d; root mean square of the ratios %.3f; largest %.2f" % ((r > 1).sum(), len(r), np.sqrt(np.mean(r**2)), r.max()))
    dry, rms = z["pw"] < 0.01, lambda x: float(np.sqrt(np.mean(np.square(x))))
    e = make(z, strengths).fluxes(c, 1e-2) - R[10000]
    print("reported: dry OLR %+.2f / %.2f, down %+.2f / %.2f (400 ppm, mean / rms); 1 %% CO2, all: OLR %.2f, down %.2f rms" % (E[400][dry, 0, 0].mean(), rms(E[400][dry, 0, 0]), E[400][dry, 1, -1].mean(), rms(E[400][dry, 1, -1]), rms(e[:, 0, 0]), rms(e[:, 1, -1])))
    print("information, the CO2 gate's rows (per doubling, 400 -> 1600; its limits 0.3 mean tropopause and top, 0.7 rms, 0.5 K/day):")
    for g, m in (("dry, with N2-N2", dry), ("between", (z["pw"] >= 0.01) & (z["pw"] < 3)), ("moist", z["pw"] >= 3)):
        t = m & (z["trop"] > 0)
        a, b = forcing(E[400], E[1600], np.where(z["trop"] > 0, z["trop"], 0))[t] / 2, forcing(E[400], E[1600], np.zeros(len(m), int))[m] / 2
        print("  %-16s tropopause %+.2f / %.2f, top %+.2f / %.2f; " % (g, a.mean(), rms(a), b.mean(), rms(b)) + ", ".join("%s %+.2f" % (n.replace(g + " cooling ", ""), v) for n, v, _ in rows_cooling(E[400], z, m, g)))


def exact_tests(c, strengths=None):
    """Limits that need no reference, with the constants c (plan, section 4, G); AssertionError if one fails."""
    from lw_strengths import scheme, terms
    half = cal.l26_half()
    ph = np.stack([half * ps for ps in (0.3e5, 1e5, 3e5, 1e5, 1e5)])
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    ts = np.array([240.0, 288.0, 300.0, 305.0, 230.0])
    t = np.maximum(ts[:, None] * (p / ph[:, -1:]) ** 0.2, 190.0)
    q = np.array([0.3, 0.7, 0.5, 0.9, 0.5])[:, None] * cal.qsat(t, p)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    f = Form(ph, t, q, ts, 9.81, strengths)
    F = f.fluxes(c, 4e-4)
    # CO2 alone: the same numbers as the solver that read the gate
    d = Form(ph, t, 0 * q, ts, 9.81, strengths)
    r = json.load(open(HERE / (strengths or STRENGTHS)))
    for j in range(5):
        up, dn = scheme(terms(r, "r8"), ph[j], t[j], ts[j], 9.81, 4e-4)
        x = d.fluxes(c, 4e-4, n2=0.0)[j]
        assert abs(x[0] - up).max() < 2e-3 and abs(x[1] - dn).max() < 2e-3, (abs(x[0] - up).max(), abs(x[1] - dn).max())
    # one temperature: sigma T^4 up at every level
    iso = Form(ph, np.full_like(t, 255.0), q, np.full(5, 255.0), 9.81, strengths).fluxes(c, 4e-4)
    assert abs(iso[:, 0] / (SB * 255.0**4) - 1).max() < 1e-12
    # no absorber: the ground's emission and nothing down
    x = f.fluxes(c, 0.0, h2o=0.0, n2=0.0)
    assert abs(x[:, 0] / (SB * ts[:, None] ** 4) - 1).max() < 1e-12 and (x[:, 1] == 0).all()
    # each absorber alone lowers OLR and raises the flux to the ground (air nowhere warmer above)
    for k in (dict(co2=0.0, n2=0.0), dict(co2=4e-4, h2o=0.0, n2=0.0), dict(co2=0.0, h2o=0.0), dict(co2=0.0, h2o=0.0, n2=0.0, ch4=2e-6), dict(co2=0.0, h2o=0.0, n2=0.0, n2o=3e-7), dict(co2=0.0, h2o=0.0, n2=0.0, o3=True)):
        y = f.fluxes(c, **k)
        assert (y[:, 0, 0] < x[:, 0, 0]).all() and (y[:, 1, -1] > 0).all(), k
    more = f.fluxes(c, 8e-4)
    assert (more[:, 0, 0] <= F[:, 0, 0]).all() and (more[:, 1, -1] >= F[:, 1, -1]).all()
    # much vapour: the flux to the ground is that of the lowest layer in every interval
    thick = Form(ph[1:2], t[1:2], q[1:2], ts[1:2], 9.81, strengths).fluxes(c, 4e-4, h2o=1000.0)
    assert abs(thick[0, 1, -1] / f.B[1, :, -1].sum() - 1) < 1e-3
    # gravity acts only through the mass: twice the gravity at the same pressures halves every optical depth
    a, b = f.tau(c, 4e-4)[0], Form(ph, t, q, ts, 19.62, strengths).tau(c, 4e-4)[0]
    assert abs(b / a - 0.5).max() < 1e-12
    # no NaN at the edges
    for tt in (100.0, 400.0):
        y = Form(ph, np.full_like(t, tt), q, np.full(5, tt), 9.81, strengths)
        assert np.isfinite(y.fluxes(c, 0.0)).all() and np.isfinite(y.fluxes(c, 0.1, ch4=1e-3, n2o=1e-4, o3=True)).all()
    # heating of the column = difference of the net fluxes
    net = F[:, 1] - F[:, 0]
    assert abs((cooling(F, ph, 9.81) * np.diff(ph, axis=1)).sum(1) / 86400 * CP / 9.81 - (net[:, -1] - net[:, 0])).max() < 1e-9


def by_hand():
    """One layer and the fit's residuals against values worked out here step by step, without the code's own helpers."""
    ph, t, q, ps = np.array([[0.0, 600e2, 800e2]]), np.array([[220.0, 280.0]]), np.array([[0.0, 0.01]]), 9.81
    c = np.array([40.0, 6.0, 50.0, 40.0, 60.0, 0.005, 0.0003, 0.03, 0.01])
    tau, idx, _ = Form(ph, t, q, [285.0], ps).tau(c, 0.0)
    m, e = 200e2 / 9.81, 700e2 * (0.01 / 0.622) / (1 + 0.01 * (1 / 0.622 - 1))
    e_ref = 610.78 * np.exp(-(2.5e6 / 461.5) * (1 / 260.0 - 1 / 273.16))
    cont = lambda k: k * e / e_ref * np.exp(0.03 * (260 - 280))
    line = 700.0 / 500.0 * np.exp(0.01 * 20)
    h, kb, cl = 6.62607015e-34, 1.380649e-23, 2.99792458e10
    def strength(lo, hi, f):  # Planck-weighted mean of ln k at 260 K, plain sum
        nu = np.arange(lo + 0.05, hi, 0.1)
        w = nu**3 / np.expm1(h * cl * nu / (kb * 260.0))
        return np.exp(np.sum(w * f(nu)) / np.sum(w))
    n_air = m * 0.99 / 28.965e-3 * 6.02214076e23 / 1e4
    dens = 700e2 * (1 - e / 700e2) / (kb * 280.0) / 1e6
    tn, kn = n2_table()
    want = {0: 40.0 * line * m * 0.01 + cont(0.005) * m * 0.01 + np.interp(280.0, tn, kn[0]) * dens * n_air,
            1: strength(200, 350, lambda v: np.log(40.0) - (v - 200) / 50) * line * m * 0.01 + cont(0.005) * m * 0.01 + np.interp(280.0, tn, kn[1]) * dens * n_air,
            11: strength(1250, 1450, lambda v: np.log(6.0) - (1450 - v) / 40) * line * m * 0.01 + cont(0.005) * m * 0.01,
            12: 6.0 * line * m * 0.01 + cont(0.005) * m * 0.01,
            13: strength(1700, 2500, lambda v: np.log(6.0) - (v - 1700) / 60) * line * m * 0.01 + cont(0.0003) * m * 0.01 + np.interp(280.0, tn, kn[13]) * dens * n_air}
    for b, v in want.items():
        got = tau[0, idx == b, 1]
        assert np.allclose(got, 1.66 * v, rtol=2e-4, atol=0), (BANDS[b], got, 1.66 * v)
    assert kn[0, 10] > 0 and 1e-45 < kn[0, 10] < 1e-42 and (kn[6:13] == 0).all() and (kn[13] > 0).all()  # cm5: rotational band and the 4.3 um band; HITRAN has nothing in 700-1700
    # residuals: one between and one moist column, flux errors set by hand
    ph = np.stack([cal.l26_half() * 1e5] * 2)
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    f = Form(ph, np.maximum(280 * (p / 1e5) ** 0.2, 200), np.full((2, 26), 1e-5), [280.0, 285.0], 9.81)
    base = {x: f.fluxes(c, x * 1e-6) for x in AMOUNTS}
    off = {0: 1.0, 100: 2.0, 400: 5.0, 1600: 3.0}  # OLR too high by this, everywhere up; the same number down is x 2 at the ground only
    R = {x: base[x] - np.stack([np.full(ph.shape, off[x]), np.where(ph == ph[:, -1:], 2 * off[x], 0.0)], 1) for x in AMOUNTS}
    pr = Problem(f, R, np.array([8, -1]), np.array([1.0, 10.0]), dict(olr=2.0, down=4.0, forcing=0.4, cooling_high=0.4, cooling_low=0.3))
    Q = pr.quantities(c)
    assert np.allclose(Q["olr"][0], [[0.5, 1.0, 2.5, 1.5]] * 2) and np.allclose(Q["down"][0], [[0.5, 1.0, 2.5, 1.5]] * 2)
    for n in ("forcing_top", "forcing_trop"):  # net down changes by -(5 - 2) and -(3 - 5) over two doublings each
        assert np.allclose(Q[n][0], [[-3 / 2 / 0.4, 2 / 2 / 0.4]] * 2), Q[n][0]
    assert (Q["forcing_trop"][1] == [[1, 1], [0, 0]]).all()
    low = Q["cooling_low"]
    dp = ph[0, -1] - ph[0, -2]
    assert np.allclose(low[0].reshape(2, 4, 26)[0, 2, -1], 10.0 / dp * 9.81 / 1004.64 * 86400 / 0.3) and np.allclose(low[1].reshape(2, 4, 26)[0, 2, -1], dp / 1e5)
    assert (low[1].reshape(2, 4, 26)[0, 0][p[0] < 50e2] == 0).all() and (Q["cooling_high"][1].reshape(2, 4, 26)[0, 0] == (p[0] < 50e2)).all()
    total = 0.0
    for g in (0, 1):  # every group and quantity counts the same: the sum of the 12 mean squares
        total += 2 * np.mean([0.25, 1, 6.25, 2.25]) + np.mean([14.0625, 6.25]) * (2 if g == 0 else 1)
        total += np.sum(low[1][g] * low[0][g] ** 2) / np.sum(low[1][g])
    got = np.sum(pr.residuals(c) ** 2)
    assert abs(got - total) < 1e-6 * total, (got, total)


def vapour_class():
    """The extra vapour class with made-up strengths: equal to the rest it changes nothing; its own optical depth and share; the cooling groups."""
    import tempfile
    d, base = pathlib.Path(tempfile.mkdtemp()), json.load(open(HERE / STRENGTHS))
    lp, tt = np.linspace(np.log(10.0), np.log(3e5), 19), np.linspace(150.0, 320.0, 11)
    def file(name, k):  # k(interval): ln strength on the grid [cm2 molecule-1]
        x = [dict(gas="h2o", lo=lo, hi=hi, variant="top", share=0.05, ln_p=lp.tolist(), t=tt.tolist(), table=k(b).tolist()) for b, (lo, hi) in enumerate(BANDS) if (lo, hi) in WET]
        (d / name).write_text(json.dumps(base + x))
        return str(d / name)
    ph = np.stack([cal.l26_half() * 1e5, cal.l26_half() * 0.3e5])
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t, q = np.maximum(285 * (p / ph[:, -1:]) ** 0.2, 200.0), np.full(p.shape, 2e-4)
    c = WILLIAMS
    same = file("same.json", lambda b: np.repeat((np.log(line_strengths(c)[b] / PR * MW / NA * 1e4) + lp)[:, None], 11, 1))
    old, new = Form(ph, t, q, [290.0, 280.0], 9.81), Form(ph, t, q, [290.0, 280.0], 9.81, same)
    assert len(new.terms) == 42 and abs(sum(x[1] for x in new.terms) - 14) < 1e-9
    for k in (dict(), dict(h2o=0.0), dict(n2=0.0), dict(o3=True)):
        assert abs(new.fluxes(c, 4e-4, **k) - old.fluxes(c, 4e-4, **k)).max() < 1e-9
    one = Form(ph, t, q, [290.0, 280.0], 9.81, file("one.json", lambda b: np.full((19, 11), np.log(1e-19))))
    a, idx, share = one.tau(c, 4e-4, n2=0.0)
    b, _, _ = old.tau(c, 4e-4, n2=0.0)
    m, e = np.diff(ph, axis=1) / 9.81 * q, p * (q / 0.622) / (1 + q * (1 / 0.622 - 1))
    k = np.nonzero(share == 0.05)[0]
    assert idx[k].tolist() == [0, 1, 2, 11, 12, 13] and (np.diff(idx) >= 0).all()
    for i in k:
        cont = (c[5] if idx[i] < 13 else c[6]) * e / E_REF * np.exp(c[7] * (TR - t))
        assert np.allclose(a[:, i], 1.66 * m * (1e-19 * 6.02214076e23 / 0.018015 / 1e4 + cont), rtol=1e-9, atol=0)
        assert np.allclose(a[:, i + 1], b[:, [x[0] for x in old.terms].index(idx[i])], rtol=1e-12, atol=0) and share[i + 1] == 0.95
    dry = Form(ph, t, 0 * q, [290.0, 280.0], 9.81, same).fluxes(c, 4e-4) - Form(ph, t, 0 * q, [290.0, 280.0], 9.81).fluxes(c, 4e-4)
    assert abs(dry).max() < 1e-9
    # cooling by vapour group: three groups, each counting like one, the others as before
    ph = np.repeat(ph[:1], 4, 0)
    f = Form(ph, np.repeat(t[:1], 4, 0), np.array([2e-6, 2e-5, 2e-4, 3e-4])[:, None] * np.ones((1, 26)), [290.0] * 4, 9.81)
    w = dict(olr=2.0, down=4.0, forcing=0.4, cooling_high=0.4, cooling_low=0.3, cooling_by_vapour=True)
    pr = Problem(f, {x: f.fluxes(c, x * 1e-6) for x in AMOUNTS}, np.full(4, 8), np.array([1.0, 5.0, 5.0, 5.0]), w)
    assert [m.tolist() for m in pr.high.values()] == [[True, False, False, False], [False, True, False, False], [False, False, True, True]]
    x = c * 1.1
    v, rel = pr.quantities(x)["cooling_high"]
    want = sum(np.sum(v[m] ** 2 * rel[m]) / rel[m].sum() for m in pr.high.values())
    pr.w = w | dict(share={f"{g}.{n}": 0.0 for g in pr.groups for n in ("olr", "down", "forcing_top", "forcing_trop", "cooling_low")})
    assert abs(np.sum(pr.residuals(x) ** 2) / want - 1) < 1e-9 and want > 0
    print("extra vapour class: equal strengths change nothing; optical depth, share and groups as by hand")


WET = ((10, 200), (200, 350), (350, 500), (1250, 1450), (1450, 1700), (1700, 3000))  # intervals without any CO2 strength (plan, 10.18)


def selftest():
    exact_tests(WILLIAMS)
    by_hand()
    vapour_class()
    print("exact limits hold, one layer and the residuals equal the values by hand; e_ref %.1f Pa, line strengths" % E_REF, np.array2string(line_strengths(WILLIAMS), precision=3))
    rng, half = np.random.default_rng(1), cal.l26_half()
    # recovery of known constants from made-up fluxes
    n = 40
    ps, ts = np.exp(rng.uniform(np.log(0.3e5), np.log(3e5), n)), rng.uniform(230, 310, n)
    ph = half * ps[:, None]
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    t = np.maximum(ts[:, None] * (p / ps[:, None]) ** 0.2, 180.0)
    q = np.minimum(rng.uniform(0.2, 1, n)[:, None] * cal.qsat(t, p), 0.05)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    f = Form(ph, t, q, ts, 9.81)
    pw = (q * np.diff(ph, axis=1)).sum(1) / 9.81
    lo, up = WILLIAMS * 0.5, WILLIAMS * 2
    lo[8], up[8] = -0.02, 0.04
    lg = np.arange(9) < 7
    true = np.where(lg, WILLIAMS * np.exp(rng.uniform(-0.5, 0.5, 9)), [0] * 7 + [0.027, 0.008])
    R = {x: f.fluxes(true, x * 1e-6) for x in AMOUNTS}
    prob = Problem(f, R, np.full(n, 8), pw, dict(olr=2.0, down=4.0, forcing=0.4, cooling_high=0.4, cooling_low=0.3))
    assert prob.groups["between"].any() and prob.groups["moist"].any()
    assert (prob.residuals(true) == 0).all()
    res, _ = solve(prob, lo, up, [WILLIAMS])
    err = np.where(lg, res[0][1] / true - 1, (res[0][1] - true) / 0.01)
    print("recovery: cost %.1e, largest error of a constant %.1e" % (res[0][0], abs(err).max()), dict(zip(NAMES, np.round(res[0][1], 5).tolist())))
    assert abs(err).max() < 1e-3


if __name__ == "__main__":
    {"selftest": selftest, "fit": fit, "score": score}[sys.argv[1]](*sys.argv[2:])
