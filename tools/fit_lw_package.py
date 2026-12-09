"""Fit the longwave package of question 26 (owner decision of 2026-12-09) against RRTMG.

    .rrtmg/bin/python -I tools/fit_lw_package.py ref  --out out/q26/ref
    .rrtmg/bin/python -I tools/fit_lw_package.py fit  --ref out/q26/ref --start <calibration.json> --out out/q26/fit
    .rrtmg/bin/python -I tools/fit_lw_package.py ozone --fit out/q26/fit --earth-run out/humid/t21/budget
                                                 --earth-heating out/q25/hr/t21_control_v2 --out out/q26/fit

The package (crates/toyclim-core/src/physics/radiation/semigray.rs, module doc):
(i) the stratospheric CO2 term `lw_co2_strat = [l, kappa0]` (three gray sub-bands of the exponential
band of Jeevanjee et al. 2021); (ii) the two-part ozone band `lw_ozone_band = [f, tau_core, tau_wing]`
(980-1080 cm-1); (iii) the base with the window exponent `lw_n_window`.

**Targets: RRTMG only** (ruling 3). No CERES number, model climate or slab temperature enters.

`ref`: the P3 longwave column set of tools/calibrate_radiation.py (moist pseudo-adiabats to a 200 K
isothermal stratosphere; T_s 250-310 K every 10 K; RH 0.5 / 0.75 / 1; CO2 100, 280, 400, 800, 2000,
10000 ppm; p_s 0.3, 0.5, 1 bar fitted and 2, 3 bar reported; no ozone). For each column RRTMG's clear-sky
OLR, surface LW down and LW heating rate profile (TdotLW_clr) are cached in `ref.npz`.

`fit`: base (the 16 knobs of the P3 fit and `lw_n_window`) and the CO2 term (l, kappa0) together, on the
fitted P3 columns (0.3, 0.5, 1 bar, all CO2 amounts). **Weights, stated before fitting:**
- OLR and surface LW down per column: residual / 8 W m-2 (the P3 fit's scale);
- the CO2 change at fixed temperature: OLR differences between neighbouring CO2 amounts (100->280 ...
  2000->10000, which include 400->800), residual / 1 W m-2 (the P3 fit's forcing scale);
- the T_s response: OLR differences between neighbouring T_s at 400 ppm, residual / 2 W m-2 (P3);
- heating rates: every layer of every column, residual * sqrt(dp / DP) / sigma, sigma = 0.5 K/day for
  the column's stratosphere (the layers at its isothermal cap temperature) and 1.0 K/day below, dp
  the layer's pressure thickness and DP the group's total: a column-group mass-weighted rms error of
  sigma counts as much as one 8 W m-2 flux error.
  Revision 1 (after the first fit, out/q26/fit_v1): the layers of a group were weighted equally;
  the thin bottom layers of the 0.3 bar columns (heating errors near 4 K/day from flux errors of a
  few W m-2) pushed every flux rms onto its bound.
  Revision 2 (after out/q26/fit_v2): the groups were split at 100 hPa; in the 0.3 bar columns
  25-100 hPa is troposphere cooling 6-11 K/day, whose errors under sigma 0.5 dominated and drove
  kappa0 to 5.8, i.e. switched the stratospheric term off.
- hard bounds: the OLR rms and the LW down rms at each fitted p_s at most 7.9 W m-2 (P3 criterion 2,
  8 W m-2, with a margin), one-sided penalties (excess / s): the fit runs twice, s = 0.5 W m-2 from
  the start and s = 0.002 W m-2 from that result (the stiff penalty alone stalls the first steps).
- revision 3 (after out/q26/fit_v3, whose P3 offline test 4 slope was 1.649 < 1.7): one more hard
  bound, dOLR/dT_s >= 1.75 W m-2 K-1 (P3 offline test 4: 1.7-2.5, with a margin) on the 1 bar, RH 0.75,
  400 ppm columns from 270 to 300 K, the same one-sided penalty (deficit x 30 K / s).
Starting point: the knobs of --start (the bounded window fit of question 25, 3c), l 10.2 cm-1 and
kappa0 50 m2 kg-1 (Jeevanjee et al. 2021, Table 1), p_D 1000 Pa. Bounds: the P3 tool's for the base;
l 5-10.4, kappa0 5-1000, p_D 0-3000 Pa.

`ozone`: the ozone band on Earth columns (the clear-sky columns of tools/heating_rates.py: a T21 run,
8 snapshots x every 8th longitude, RRTMG with climlab's ozone at 400 ppm), with the fitted base and CO2
term held. Targets as in question 25, 3b (tools/fit_lw_ozone_profile.py): the ozone OLR effect per
column, OLR(O3) - OLR(no O3), residual / 1 W m-2 (area-weighted rms); the ozone LW heating
Q(O3) - Q(no O3) as band means over the seven latitude bands at the layers above 200 hPa, residual /
0.1 K/day. Parameters f, tau_core, tau_wing; the placement (lw_ozone_p, lw_ozone_width) is the shortwave
ozone's unless --placement, which fits it too. Nelder-Mead in transformed variables from three starts.

Question 27 (owner decision of 2026-12-09, follows PR #19): the trade-off map of form B (`--no-co2`).
Weights as above, unchanged, except two options stated before the fits (docs/progress.md, entry of the
question 27 decision):
- `--w-strat W`: the stratospheric heating weight 1 / sigma in (K/day)^-1; W = 0 drops the stratospheric
  layers from the fit; the default 2 (sigma 0.5) is the value of 2026-12-09;
- `--olr-mean-bound B`: one more hard bound, |mean(OLR - OLR_RRTMG)| over the 1 bar, 400 ppm columns at
  270, 280, 290, 300 K and RH 0.5, 0.75, 1 (12 columns) at most B (1.9 W m-2: the owner's +-2 with the
  margin of the 7.9 bound), the same one-sided penalty (excess / s).
Question 28 (owner decision of 2026-12-09, follows PR #20): `--co2-288-max X`, one more hard bound, the
2xCO2 change of the OLR at fixed temperature on the 1 bar, 288 K, RH 0.75 moist-adiabat column without
ozone (the column of `report` and of P3 offline test 5), OLR(400 ppm) - OLR(800 ppm) <= X (4.45 W m-2:
RRTMG 4.05 plus 10 %), the same one-sided penalty (excess / s). The fit records the optimizer status.
`report` adds the Earth-column heating rms over the levels at 300-120 hPa and 300-10 hPa (the selection
metric: the root mean square over those levels of each level's rms against RRTMG, as the 100-10 hPa
number).
"""

import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calibrate_radiation as cal  # noqa: E402

G_M, CP_M = cal.G, cal.CP
FIT_PS, EXTRA_PS = [0.3e5, 0.5e5, 1e5], [2e5, 3e5]
TSS = list(range(250, 311, 10))
RHS = [0.5, 0.75, 1.0]
CO2S = [100, 280, 400, 800, 2000, 10000]
SIG_STRAT, SIG_TROP, P_STRAT = 0.5, 1.0, 1e4  # P_STRAT: report only
BOUND = 7.9
SLOPE_MIN = 1.75

BASE_KEYS = ["lw_rest", "lw_window", "lw_n", "lw_n_co2", "lw_rest_strong", "lw_strong_share",
             "lw_co2_curvature", "lw_n_window"]
LO = np.array([0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, -0.5, 0.0, 5.0, 5.0, 0.0])
HI = np.array([5, 500, 1e6, 2, 5, 5e3, 1e6, 2, 2, 3, 50, 5e3, 1e6, 10, 0.95, 0.5, 2.0, 10.4, 1000.0, 3000.0])


def rrtmg_lw(ph, t, q, ts, co2, ozone=False):
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(t.copy(), domain=atm), "Ts": Field([ts], domain=sfc)}
    r = climlab.radiation.RRTMG(state=st, specific_humidity=q.copy(), albedo=0.06, insolation=1e-9, coszen=0.5)
    r.absorber_vmr["CO2"] = co2 * 1e-6
    if not ozone:
        r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
    r.compute_diagnostics()
    d = r.diagnostics
    return (float(np.asarray(d["OLRclr"]).ravel()[0]), float(np.asarray(d["LW_flux_down_clr"]).ravel()[-1]),
            np.asarray(d["TdotLW_clr"], float).ravel())


def build_ref(out):
    half = cal.l26_half()
    rows, cols = [], []
    for ps in FIT_PS + EXTRA_PS:
        for ts in TSS:
            for rh in RHS:
                ph, t, q = cal.moist_adiabat(ts, ps, rh, half)
                for co2 in CO2S:
                    olr, dn, hr = rrtmg_lw(ph, t, q, ts, co2)
                    rows.append((ps, ts, rh, co2, olr, dn))
                    cols.append((ph, t, q, hr))
    out.mkdir(parents=True, exist_ok=True)
    a = np.array(rows)
    np.savez_compressed(out / "ref.npz", ps=a[:, 0], ts=a[:, 1], rh=a[:, 2], co2=a[:, 3], olr=a[:, 4],
                        dn=a[:, 5], ph=np.array([c[0] for c in cols]), t=np.array([c[1] for c in cols]),
                        q=np.array([c[2] for c in cols]), hr=np.array([c[3] for c in cols]))
    print(f"{len(rows)} RRTMG columns -> {out / 'ref.npz'}", flush=True)


class Ref:
    def __init__(self, d):
        z = np.load(pathlib.Path(d) / "ref.npz")
        for k in z.files:
            setattr(self, k, z[k])
        self.cols = [cal.column(self.ph[i], self.t[i], self.q[i], float(self.ts[i]), float(self.co2[i]))
                     for i in range(len(self.ts))]
        self.fit = np.isin(self.ps, FIT_PS)
        self.p = 0.5 * (self.ph[:, 1:] + self.ph[:, :-1])
        # the column's stratosphere: the layers at its isothermal cap (weight revision 2)
        self.strat = self.t <= self.t.min(axis=1, keepdims=True) + 0.01
        idx = {(self.ps[i], self.ts[i], self.rh[i], self.co2[i]): i for i in range(len(self.ts))}
        self.pc, self.pt = [], []
        for (ps, ts, rh, co2), i in idx.items():
            if ps not in FIT_PS:
                continue
            k = CO2S.index(int(co2))
            if k + 1 < len(CO2S):
                self.pc.append((i, idx[(ps, ts, rh, CO2S[k + 1])]))
            if co2 == 400 and ts + 10 in TSS:
                self.pt.append((i, idx[(ps, ts + 10, rh, co2)]))
        self.pc, self.pt = np.array(self.pc), np.array(self.pt)
        # the P3 offline test 4 slope (1 bar, RH 0.75, 400 ppm), 270 -> 300 K here
        self.slope_pair = (idx[(1e5, 270.0, 0.75, 400.0)], idx[(1e5, 300.0, 0.75, 400.0)])
        # question 27: the 1 bar, 400 ppm, 270-300 K columns of the mean OLR bound
        self.olr_mean_set = [idx[(1e5, float(t), r, 400.0)] for t in (270, 280, 290, 300) for r in RHS]


def heating(cols, res):
    """Scheme LW heating [K/day] from the evaluator's flux profiles (top first)."""
    out = []
    for c, r in zip(cols, res):
        ph = np.asarray(c["p_half"])
        fn = np.asarray(r["lw_down"]) - np.asarray(r["lw_up"])
        out.append(G_M / CP_M * (fn[:-1] - fn[1:]) / np.diff(ph) * 86400.0)
    return np.array(out)


def knobs_of(x, co2_on=True):
    k = {"lw_rest": x[0:4], "lw_window": x[4:8], "lw_n": x[8], "lw_n_co2": x[9], "lw_rest_strong": x[10:14],
         "lw_strong_share": x[14], "lw_co2_curvature": x[15], "lw_n_window": x[16]}
    if co2_on:
        k["lw_co2_strat"] = x[17:20]
    return k


def x_of(k, l=10.2, kappa0=50.0, p_d=1000.0):
    return np.array(list(k["lw_rest"]) + list(k["lw_window"]) + [k["lw_n"], k["lw_n_co2"]]
                    + list(k["lw_rest_strong"]) + [k["lw_strong_share"], k["lw_co2_curvature"],
                                                   k.get("lw_n_window", k["lw_n"])]
                    + list(k.get("lw_co2_strat", [l, kappa0, p_d])))


_COLS = {}


def evaluate(ref, knobs, sel, tmp):
    key = sel.tobytes()
    if key not in _COLS:  # the same list object, so the evaluator's column file is written once
        _COLS.clear()
        _COLS[key] = [ref.cols[i] for i in np.where(sel)[0]]
    cols = _COLS[key]
    r = cal.toyclim(knobs, cols, tmp)
    olr = np.array([c["olr"] for c in r])
    dn = np.array([c["lw_down_sfc"] for c in r])
    return olr, dn, heating(cols, r)


def stats(ref, olr, dn, hr, sel):
    """P3 criterion 2 numbers and heating rms by p_s on the selected columns."""
    out = {}
    for ps in sorted(set(ref.ps[sel])):
        m = ref.ps[sel] == ps
        d_o, d_d = olr[m] - ref.olr[sel][m], dn[m] - ref.dn[sel][m]
        e = hr[m] - ref.hr[sel][m]
        st = ref.strat[sel][m]
        out[f"{ps / 1e5:g} bar"] = {
            "olr_rms": float(np.sqrt((d_o ** 2).mean())), "olr_max": float(np.abs(d_o).max()),
            "dn_rms": float(np.sqrt((d_d ** 2).mean())), "dn_max": float(np.abs(d_d).max()),
            "heat_rms_strat": float(np.sqrt((e[st] ** 2).mean())),
            "heat_rms_trop": float(np.sqrt((e[~st] ** 2).mean()))}
    return out


W_STRAT = 1.0 / SIG_STRAT
OLR_MEAN_BOUND = None
CO2_288_MAX = None
_C288 = {}


def co2_288(knobs):
    """OLR(400) - OLR(800) on the 1 bar, 288 K, RH 0.75 column (question 28 bound; P3 test 5's column)."""
    if "cols" not in _C288:
        ph, t, q = cal.moist_adiabat(288.0, 1e5, 0.75, cal.l26_half())
        _C288["cols"] = [cal.column(ph, t, q, 288.0, c) for c in (400, 800)]
        _C288["tmp"] = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_c288_"))
    r = cal.toyclim(knobs, _C288["cols"], _C288["tmp"])
    return r[0]["olr"] - r[1]["olr"]


def residuals(ref, olr, dn, hr, bscale=0.002, d2=None):
    f = ref.fit
    i_fit = np.where(f)[0]
    pos = {g: n for n, g in enumerate(i_fit)}
    ro, rd = ref.olr[f], ref.dn[f]
    parts = [(olr - ro) / 8.0, (dn - rd) / 8.0]
    pc = np.array([[pos[a], pos[b]] for a, b in ref.pc])
    pt = np.array([[pos[a], pos[b]] for a, b in ref.pt])
    parts.append(((olr[pc[:, 0]] - olr[pc[:, 1]]) - (ro[pc[:, 0]] - ro[pc[:, 1]])) / 1.0)
    parts.append(((olr[pt[:, 1]] - olr[pt[:, 0]]) - (ro[pt[:, 1]] - ro[pt[:, 0]])) / 2.0)
    e = hr - ref.hr[f]
    st = ref.strat[f]
    dp = np.diff(ref.ph[f], axis=1)
    dp_st = (dp * st).sum(1, keepdims=True)
    dp_tr = (dp * ~st).sum(1, keepdims=True)
    w = np.where(st, np.sqrt(dp / dp_st) * W_STRAT, np.sqrt(dp / dp_tr) / SIG_TROP)
    parts.append((e * w).ravel())
    for ps in FIT_PS:
        m = ref.ps[f] == ps
        for d in (olr[m] - ro[m], dn[m] - rd[m]):
            parts.append([max(0.0, float(np.sqrt((d ** 2).mean())) - BOUND) / bscale])
    a, b = pos[ref.slope_pair[0]], pos[ref.slope_pair[1]]
    slope = (olr[b] - olr[a]) / 30.0
    parts.append([max(0.0, SLOPE_MIN - slope) * 30.0 / bscale])
    if OLR_MEAN_BOUND is not None:
        m = np.array([pos[i] for i in ref.olr_mean_set])
        bias = float((olr[m] - ro[m]).mean())
        parts.append([max(0.0, abs(bias) - OLR_MEAN_BOUND) / bscale])
    if CO2_288_MAX is not None:
        parts.append([max(0.0, d2 - CO2_288_MAX) / bscale])
    return np.concatenate([np.atleast_1d(np.asarray(p, float)) for p in parts])


def fit(a):
    from scipy.optimize import least_squares

    ref = Ref(a.ref)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_pkg_"))
    start = json.loads(pathlib.Path(a.start).read_text())["knobs"]
    x0 = np.clip(x_of(start), LO, HI)
    free = np.ones(len(x0), bool)
    free[[3, 7, 13]] = start["lw_rest"][3] != 0.0, start["lw_window"][3] != 0.0, start["lw_rest_strong"][3] != 0.0
    if a.no_co2 or a.fix_co2:
        free[17:] = False
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    n_eval = {"n": 0}

    bs = {"s": 0.5}

    def res(y):
        x = x0.copy()
        x[free] = y
        kn = knobs_of(x, not a.no_co2)
        olr, dn, hr = evaluate(ref, kn, ref.fit, tmp)
        n_eval["n"] += 1
        r = residuals(ref, olr, dn, hr, bs["s"], co2_288(kn) if CO2_288_MAX is not None else None)
        if n_eval["n"] % 50 == 0:
            print(f"eval {n_eval['n']}: cost {0.5 * float(r @ r):.3f}", flush=True)
        return r

    global W_STRAT, OLR_MEAN_BOUND, CO2_288_MAX
    W_STRAT, OLR_MEAN_BOUND, CO2_288_MAX = a.w_strat, a.olr_mean_bound, a.co2_288_max
    print(f"weights: w_strat {W_STRAT} (K/day)^-1, olr mean bound {OLR_MEAN_BOUND}, 2xCO2 288 K max {CO2_288_MAX}",
          flush=True)
    for tag, x in [("start", x0)]:
        olr, dn, hr = evaluate(ref, knobs_of(x, not a.no_co2), np.ones(len(ref.ts), bool), tmp)
        print(tag, json.dumps(stats(ref, olr, dn, hr, np.ones(len(ref.ts), bool)), indent=0), flush=True)
    y = x0[free]
    for bs["s"] in (0.5, 0.002):
        s = least_squares(res, y, bounds=(LO[free], HI[free]), x_scale=np.maximum(np.abs(x0[free]), 0.05),
                          max_nfev=a.max_nfev)
        y = s.x
        print(f"phase s={bs['s']}: cost {s.cost:.3f}, nfev {s.nfev}, status {s.status} ({s.message})", flush=True)
    xf = x0.copy()
    xf[free] = y
    kn = {k: (v.tolist() if np.ndim(v) else float(v)) for k, v in knobs_of(xf, not a.no_co2).items()}
    olr, dn, hr = evaluate(ref, knobs_of(xf, not a.no_co2), np.ones(len(ref.ts), bool), tmp)
    st = stats(ref, olr, dn, hr, np.ones(len(ref.ts), bool))
    print("fit", json.dumps(st, indent=0), "\nknobs", json.dumps(kn), "cost", s.cost, flush=True)
    (out / "package_fit.json").write_text(json.dumps({"knobs": kn, "start": a.start, "cost": s.cost,
                                                      "nfev": s.nfev, "status": int(s.status), "message": s.message,
                                                      "co2_288": co2_288(knobs_of(xf, not a.no_co2)),
                                                      "stats": st, "no_co2": a.no_co2,
                                                      "fix_co2": a.fix_co2,
                                                      "weights": {"flux": 8.0, "forcing": 1.0, "slope": 2.0,
                                                                  "w_strat": W_STRAT, "heat_trop": SIG_TROP,
                                                                  "bound": BOUND, "slope_min": SLOPE_MIN,
                                                                  "olr_mean_bound": OLR_MEAN_BOUND,
                                                                  "co2_288_max": CO2_288_MAX}}, indent=1))


def ozone(a):
    from scipy.optimize import minimize

    import heating_rates as hr
    import radiation_attrib as ra

    pf = json.loads((pathlib.Path(a.fit) / "package_fit.json").read_text())
    base = dict(pf["knobs"])
    run = ra.Run(a.earth_run)
    pl = run.meta["planet"]
    g, cp = float(pl["gravity"]), float(pl["cp"])
    cols, lat, w = hr.build_columns(run, 8, 8)
    z = np.load(pathlib.Path(a.earth_heating) / "heating_columns.npz")
    assert len(cols) == len(z["lat"]) and np.allclose(lat, z["lat"])
    d_olr_r = z["R_olr"][:, 0] - z["R_olr"][:, 1]
    d_q_r = z["R_lw"] - z["R_lw_noO3"]
    bands = [(lat >= lo) & (lat < hi) for _, lo, hi in ra.BANDS]

    def bmean(x):
        return np.array([(x[s] * w[s, None]).sum(0) / w[s].sum() for s in bands])

    pb = bmean(z["p"]) / 100.0
    sel = pb < 200.0
    qr_b = bmean(d_q_r)
    sw = ra.sw_knobs(run.meta)
    o0 = []
    lw0, _ = hr.scheme(cols, {**sw, **base}, g, cp, o0)
    o0 = np.array(o0)
    cache = {}

    def model(x):
        key = tuple(np.round(x, 9))
        if key not in cache:
            f = 1.0 / (1.0 + np.exp(-x[0]))
            kn = {**sw, **base, "lw_ozone_band": [float(f), float(np.exp(x[1])), float(np.exp(x[2]))]}
            if a.placement:
                kn["lw_ozone_p"], kn["lw_ozone_width"] = float(np.exp(x[3])), float(np.exp(x[4]))
            o = []
            lw, _ = hr.scheme(cols, kn, g, cp, o)
            cache[key] = (np.array(o) - o0, lw - lw0)
        return cache[key]

    def parts(x):
        do, dq = model(x)
        return (float((((do - d_olr_r) ** 2) * w).sum() / w.sum()),
                float((((bmean(dq) - qr_b)[sel]) ** 2).mean()) / 0.1 ** 2)

    best = None
    for f0, tc, tw in [(0.5, 5.0, 0.03), (0.3, 2.0, 0.02), (0.7, 20.0, 0.05)]:
        x0 = [np.log(f0 / (1 - f0)), np.log(tc), np.log(tw)]
        if a.placement:
            x0 += [np.log(float(sw.get("ozone_p", 1000.0))), 0.0]
        r = minimize(lambda x: sum(parts(x)), x0, method="Nelder-Mead",
                     options={"xatol": 1e-3, "fatol": 1e-5, "maxiter": 300 * len(x0)})
        print(f"start {f0, tc, tw}: cost {r.fun:.4f}", flush=True)
        if best is None or r.fun < best.fun:
            best = r
    x = best.x
    f, tc, tw = 1.0 / (1.0 + np.exp(-x[0])), float(np.exp(x[1])), float(np.exp(x[2]))
    do, dq = model(x)
    res_b = bmean(dq) - qr_b
    gp = (z["p"] * w[:, None]).sum(0) / w.sum() / 100.0
    aw = np.array([w[s].sum() for s in bands])

    def gm(v):
        return (v * aw[:, None]).sum(0) / aw.sum()

    o = {"lw_ozone_band": [float(f), tc, tw], "cost_olr": parts(x)[0], "cost_heating": parts(x)[1],
         "dolr_scheme": float((do * w).sum() / w.sum()), "dolr_rrtmg": float((d_olr_r * w).sum() / w.sum()),
         "dolr_column_rms": float(np.sqrt((((do - d_olr_r) ** 2) * w).sum() / w.sum())),
         "dolr_band": [float((do[s] * w[s]).sum() / w[s].sum()) for s in bands],
         "dolr_band_rrtmg": [float((d_olr_r[s] * w[s]).sum() / w[s].sum()) for s in bands],
         "heating_rms_above_200hPa": float(np.sqrt((res_b[sel] ** 2).mean())),
         "p_hPa": gp.round(2).tolist(), "o3_heating_global_rrtmg": gm(qr_b).round(4).tolist(),
         "o3_heating_global_scheme": gm(bmean(dq)).round(4).tolist()}
    if a.placement:
        o["lw_ozone_p"], o["lw_ozone_width"] = float(np.exp(x[3])), float(np.exp(x[4]))
    pf["ozone"] = o
    (pathlib.Path(a.fit) / "package_fit.json").write_text(json.dumps(pf, indent=1))
    print(json.dumps({k: v for k, v in o.items() if not isinstance(v, list) or len(v) < 8}, indent=0), flush=True)


def report(a):
    """Step 1b numbers beside the P3 values: Earth-column heating rms by level against RRTMG (present
    scheme and package), the 2xCO2 change with and without ozone, dOLR/dT_s; knob file for the tests."""
    import heating_rates as hr
    import radiation_attrib as ra

    pf = json.loads((pathlib.Path(a.fit) / "package_fit.json").read_text())
    pkg = dict(pf["knobs"])
    if "ozone" in pf:
        pkg["lw_ozone_band"] = pf["ozone"]["lw_ozone_band"]
        for k in ("lw_ozone_p", "lw_ozone_width"):
            if k in pf["ozone"]:
                pkg[k] = pf["ozone"][k]
    run = ra.Run(a.earth_run)
    pl = run.meta["planet"]
    g, cp = float(pl["gravity"]), float(pl["cp"])
    cols, lat, w = hr.build_columns(run, 8, 8)
    z = np.load(pathlib.Path(a.earth_heating) / "heating_columns.npz")
    sw = ra.sw_knobs(run.meta)
    out = {"knobs": pkg}
    gp = (z["p"] * w[:, None]).sum(0) / w.sum() / 100.0
    lev = {}
    for tag, kn in [("present", {**sw}), ("package", {**sw, **pkg})]:
        o = []
        lw, _ = hr.scheme(cols, kn, g, cp, o)
        e = lw - z["R_lw"]
        rms = np.sqrt(((e ** 2) * w[:, None]).sum(0) / w.sum())
        bias = (e * w[:, None]).sum(0) / w.sum()
        st = (gp >= 10.0) & (gp <= 100.0)
        lev[tag] = {"rms": rms.round(3).tolist(), "bias": bias.round(3).tolist(),
                    "rms_100_10hPa": float(np.sqrt((rms[st] ** 2).mean())),
                    "rms_300_120hPa": float(np.sqrt((rms[(gp >= 120.0) & (gp <= 300.0)] ** 2).mean())),
                    "rms_300_10hPa": float(np.sqrt((rms[(gp >= 10.0) & (gp <= 300.0)] ** 2).mean())),
                    "olr_bias": float(((np.array(o) - z["R_olr"][:, 0]) * w).sum() / w.sum())}
    out["earth_heating"] = {"p_hPa": gp.round(2).tolist(), **lev}
    # 2xCO2 at fixed temperature, 1 bar, 288 K, RH 0.75, with and without ozone
    half = cal.l26_half()
    ph, t, q = cal.moist_adiabat(288.0, 1e5, 0.75, half)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_pkgr_"))
    co2 = {}
    earth_o3 = {"ozone_tau": 0.02425, "ozone_p": 6429.6}
    for oz in (False, True):
        r = [rrtmg_lw(ph, t, q, 288.0, c, ozone=oz)[0] for c in (400, 800)]
        cols2 = [cal.column(ph, t, q, 288.0, c) for c in (400, 800)]
        kn_p = {**pkg, **(earth_o3 if oz else {})}
        if not oz:
            kn_p.pop("lw_ozone_band", None)
        s_p = [x["olr"] for x in cal.toyclim(kn_p, cols2, tmp)]
        s_0 = [x["olr"] for x in cal.toyclim({}, cols2, tmp)]
        co2["with_ozone" if oz else "no_ozone"] = {"rrtmg": r[0] - r[1], "package": s_p[0] - s_p[1],
                                                   "p3_defaults": s_0[0] - s_0[1], "olr_rrtmg": r[0],
                                                   "olr_package": s_p[0]}
    out["co2_doubling_288K"] = co2
    ref = Ref(a.ref)
    olr, dn, hrr = evaluate(ref, {k: v for k, v in pkg.items() if k != "lw_ozone_band"},
                            np.ones(len(ref.ts), bool), tmp)
    m = (ref.ps == 1e5) & (ref.rh == 0.75) & (ref.co2 == 400)
    tsv, o_s, o_r = ref.ts[m], olr[m], ref.olr[m]
    i270, i300 = list(tsv).index(270), list(tsv).index(300)
    olr0, dn0, hr0 = evaluate(ref, {}, np.ones(len(ref.ts), bool), tmp)
    o_0 = olr0[m]
    mm = np.array(ref.olr_mean_set)
    out["olr_mean_1bar_270_300"] = {"package": float((olr[mm] - ref.olr[mm]).mean()),
                                    "p3_defaults": float((olr0[mm] - ref.olr[mm]).mean())}
    out["dolr_dts_270_300"] = {"package": float((o_s[i300] - o_s[i270]) / 30), "rrtmg": float((o_r[i300] - o_r[i270]) / 30),
                               "p3_defaults": float((o_0[i300] - o_0[i270]) / 30)}
    out["p3_stats"] = stats(ref, olr, dn, hrr, np.ones(len(ref.ts), bool))
    out["p3_defaults_stats"] = stats(ref, olr0, dn0, hr0, np.ones(len(ref.ts), bool))
    pf["report"] = out
    (pathlib.Path(a.fit) / "package_fit.json").write_text(json.dumps(pf, indent=1))
    lines = [f"{k} = {json.dumps(v)}" for k, v in pkg.items()]
    (pathlib.Path(a.fit) / "package_knobs.toml").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "earth_heating"}, indent=1))
    print("Earth heating rms 100-10 hPa: present", lev["present"]["rms_100_10hPa"], "package",
          lev["package"]["rms_100_10hPa"])
    for k in range(len(gp)):
        print(f"| {gp[k]:.1f} | {lev['present']['rms'][k]:.2f} | {lev['package']['rms'][k]:.2f} | "
              f"{lev['present']['bias'][k]:+.2f} | {lev['package']['bias'][k]:+.2f} |")


def figure(a):
    """Earth-column longwave heating rms / bias by level (present, package fits) and the 1 bar 290 K
    column profiles against RRTMG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fits = [pathlib.Path(f) for f in a.fits]
    labels = a.labels or [f.name for f in fits]
    ref = Ref(a.ref)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_pkgf_"))
    fig, ax = plt.subplots(1, 3, figsize=(13, 5.5), sharey=False)
    e0 = json.loads((fits[0] / "package_fit.json").read_text())["report"]["earth_heating"]
    p = np.array(e0["p_hPa"])
    ax[0].plot(e0["present"]["rms"], p, "k-", label="present (P3 defaults)")
    ax[1].plot(e0["present"]["bias"], p, "k-")
    for f, lab, c in zip(fits, labels, ["C0", "C3", "C2"]):
        e = json.loads((f / "package_fit.json").read_text())["report"]["earth_heating"]
        ax[0].plot(e["package"]["rms"], p, color=c, label=lab)
        ax[1].plot(e["package"]["bias"], p, color=c)
    i = [j for j in range(len(ref.ts)) if ref.ps[j] == 1e5 and ref.ts[j] == 290 and ref.rh[j] == 0.75
         and ref.co2[j] == 400][0]
    sel = np.zeros(len(ref.ts), bool)
    sel[i] = True
    ax[2].plot(ref.hr[i], ref.p[i] / 100, "k--", label="RRTMG")
    _COLS.clear()
    _, _, h0 = evaluate(ref, {}, sel, tmp)
    ax[2].plot(h0[0], ref.p[i] / 100, "k-", label="P3 defaults")
    for f, lab, c in zip(fits, labels, ["C0", "C3", "C2"]):
        kn = json.loads((f / "package_fit.json").read_text())["knobs"]
        _COLS.clear()
        _, _, h = evaluate(ref, kn, sel, tmp)
        ax[2].plot(h[0], ref.p[i] / 100, color=c, label=lab)
    for k, t in enumerate(["Earth columns: rms vs RRTMG [K/day]", "Earth columns: bias vs RRTMG [K/day]",
                           "1 bar, 290 K, RH 0.75, 400 ppm, no ozone [K/day]"]):
        ax[k].set_yscale("log")
        ax[k].set_ylim(1000, 2)
        ax[k].set_title(t, fontsize=9)
        ax[k].grid(alpha=0.3)
        ax[k].axhspan(100, 10, color="0.9", zorder=0)
    ax[1].axvline(0, color="0.5", lw=0.8)
    ax[0].set_ylabel("pressure [hPa]")
    ax[0].legend(fontsize=8)
    ax[2].legend(fontsize=8)
    fig.suptitle("Q26 longwave package: clear-sky longwave heating against RRTMG (100-10 hPa shaded)")
    fig.tight_layout()
    fig.savefig(a.png, dpi=110)
    print("wrote", a.png)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("ref")
    r.add_argument("--out", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--ref", required=True)
    f.add_argument("--start", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--max-nfev", type=int, default=300)
    f.add_argument("--no-co2", action="store_true", help="base only (the CO2 term off): the reference refit")
    f.add_argument("--fix-co2", action="store_true",
                   help="the CO2 term on but held at its start values (l 10.2, kappa0 50, p_D 1000), the base free")
    f.add_argument("--w-strat", type=float, default=1.0 / SIG_STRAT,
                   help="stratospheric heating weight 1/sigma [(K/day)^-1] (question 27); default 2 (2026-12-09)")
    f.add_argument("--co2-288-max", type=float, default=None,
                   help="hard bound on the 2xCO2 OLR change at 288 K, 1 bar, RH 0.75, no ozone [W m-2] (question 28)")
    f.add_argument("--olr-mean-bound", type=float, default=None,
                   help="hard bound on |mean 1 bar 270-300 K 400 ppm OLR residual| [W m-2] (question 27)")
    o = sub.add_parser("ozone")
    o.add_argument("--fit", required=True)
    o.add_argument("--earth-run", required=True)
    o.add_argument("--earth-heating", required=True)
    o.add_argument("--placement", action="store_true")
    rp = sub.add_parser("report")
    rp.add_argument("--fit", required=True)
    rp.add_argument("--ref", required=True)
    rp.add_argument("--earth-run", required=True)
    rp.add_argument("--earth-heating", required=True)
    fg = sub.add_parser("figure")
    fg.add_argument("--ref", required=True)
    fg.add_argument("--fits", nargs="+", required=True)
    fg.add_argument("--labels", nargs="+")
    fg.add_argument("--png", required=True)
    a = ap.parse_args()
    if a.cmd == "figure":
        figure(a)
        return
    if a.cmd == "report":
        report(a)
        return
    if a.cmd == "ref":
        build_ref(pathlib.Path(a.out))
    elif a.cmd == "fit":
        fit(a)
    else:
        ozone(a)


if __name__ == "__main__":
    main()
