"""Calibrate the semi-gray radiation knobs against RRTMG clear-sky fluxes (SPEC.md §9.4.1, P3).

    .rrtmg/bin/python -I tools/calibrate_radiation.py [--quick]

Needs the separate RRTMG environment (`.rrtmg/`, climlab + climlab-rrtmg from conda-forge, see
docs/progress.md "Dependencies") and a release build of `toyclim` (the fit evaluates the Rust
scheme itself through `toyclim radiation`).

Profile set:
- moist pseudo-adiabats (the model's water saturation curve, TJ16 eq. 1) from T_s to a 200 K
  isothermal stratosphere, relative humidity 0.5 / 0.75 / 1.0 below the tropopause and the
  tropopause specific humidity above it (as Koll & Cronin 2018);
- L26 σ levels at p_s = 0.3, 0.5 and 1 bar (fitted) and 2, 3 bar (reported only: RRTMG's
  absorption tables end at 1050 hPa, so it extrapolates there);
- longwave: T_s 250–310 K in 10 K steps, CO2 100, 280, 400, 800, 2000, 10000 ppm, other RRTMG
  gases at climlab's defaults, no ozone;
- shortwave (the Sun only: RRTMG has a fixed solar spectrum): cos zenith 0.25–1, T_s 260 / 288
  / 300 K, ocean (0.06) and bright (0.3) surfaces, 400 ppm; first without ozone (the default
  knobs), then with climlab's ozone profile for the Earth ozone column.

Writes docs/radiation/calibration.md, docs/radiation/calibration.json and
docs/radiation/calibration.png.
"""

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("TOYCLIM_BIN", ROOT / "target" / "release" / "toyclim"))  # a copy for long fits
OUT = ROOT / "docs" / "radiation"

# the model's constants (Planet::earth, Condensable::water)
RD, CP, G = 287.04, 1004.64, 9.80616
LV, RV, E0, T0 = 2.5e6, 461.5, 610.78, 273.16
T_STRAT = 200.0


def l26_half():
    src = (ROOT / "crates/toyclim-core/src/primitive/vertical.rs").read_text()
    body = re.search(r"L26_HALF: \[f64; 27\] = \[(.*?)\];", src, re.S).group(1)
    return np.array([float(x) for x in re.findall(r"[0-9.eE+-]+", body)])


def qsat(t, p):
    return RD / RV * E0 / p * np.exp(-(LV / RV) * (1.0 / t - 1.0 / T0))


def moist_adiabat(ts, ps, rh, half, t_strat=T_STRAT):
    """Layer T and q (top first) on σ half levels `half` × ps, isothermal at `t_strat` above."""
    ph = half * ps
    p = 0.5 * (ph[1:] + ph[:-1])
    n = len(p)
    t, q = np.zeros(n), np.zeros(n)
    tc, lp = ts, np.log(ps)
    for k in range(n - 1, -1, -1):
        target = np.log(p[k])
        h = (target - lp) / 200
        for _ in range(200):
            pp = np.exp(lp)
            qs = qsat(tc, pp)
            tc += h * RD * tc / CP * (1 + LV * qs / (RD * tc)) / (1 + LV * LV * qs / (CP * RV * tc * tc))
            lp += h
        tc = max(tc, t_strat)
        t[k] = tc
        q[k] = rh * qsat(tc, p[k])
    trop = t > t_strat
    qmin = q[trop].min() if trop.any() else q.min()
    q[~trop] = np.minimum(q[~trop], qmin)
    return ph, t, q


def rrtmg(ph, t, q, ts, co2, albedo=0.06, s0=0.0, mu0=0.5, ozone=False):
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(t.copy(), domain=atm), "Ts": Field([ts], domain=sfc)}
    r = climlab.radiation.RRTMG(state=st, specific_humidity=q.copy(), albedo=albedo,
                                insolation=max(s0, 1e-9), coszen=mu0)
    r.absorber_vmr["CO2"] = co2 * 1e-6
    if not ozone:
        r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
    r.compute_diagnostics()
    d = r.diagnostics
    sw_net = np.asarray(d["SW_flux_net_clr"]).ravel()  # downward net, top first
    return {
        "olr": float(np.asarray(d["OLRclr"]).ravel()[0]),
        "lw_down_sfc": float(np.asarray(d["LW_flux_down_clr"]).ravel()[-1]),
        "sw_up_top": float(np.asarray(d["SW_flux_up_clr"]).ravel()[0]),
        "sw_down_top": float(np.asarray(d["SW_flux_down_clr"]).ravel()[0]),
        "sw_atm": float(sw_net[0] - sw_net[-1]),
    }


def column(ph, t, q, ts, co2, albedo=0.06, s0=0.0, mu0=0.5):
    return {"p_half": ph.tolist(), "t": t.tolist(), "q": q.tolist(), "ts": ts,
            "albedo": [albedo, albedo], "s0": s0, "mu0": mu0, "t_eff": 5772.0, "co2_ppm": co2}


def toyclim(knobs, cols, tmp):
    kf, cf = tmp / "knobs.toml", tmp / "cols.json"
    lines = []
    for k, v in knobs.items():
        val = json.dumps([float(x) for x in v]) if np.ndim(v) else repr(float(v))
        lines.append(f"{k} = {val}")
    kf.write_text("\n".join(lines) + "\n")
    if not cf.exists() or cf.stat().st_size == 0 or getattr(toyclim, "_cols", None) is not cols:
        cf.write_text(json.dumps(cols))
        toyclim._cols = cols
    r = subprocess.run([str(BIN), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                       capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
    return json.loads(r.stdout)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--quick", action="store_true", help="smaller profile set (testing)")
    a.add_argument("--forcing-scale", type=float, default=1.0,
                   help="residual scale of the CO2 forcing pairs [W m-2] (P3 fit: 1.0; smaller = heavier)")
    a.add_argument("--slope-scale", type=float, default=2.0,
                   help="residual scale of the T_s pairs (clear-sky response) [W m-2] (P3 fit: 2.0)")
    a.add_argument("--ts-max", type=float, default=310.0, help="warmest surface of the profile set [K] (P3: 310)")
    a.add_argument("--out", default=str(OUT), help="output directory (default docs/radiation)")
    a.add_argument("--co2-band", action="store_true",
                   help="CO2 as the band of Jeevanjee et al. (2021) (lw_co2_band = [l, c_ref, kappa0, c_win] fitted); "
                        "the ln(CO2/360) terms d, d_w, d_strong, lw_n_co2 and lw_co2_curvature are fixed at 0")
    a.add_argument("--state-cols", nargs="*", default=[],
                   help="npz files of tools/state_columns.py: model-state columns whose RRTMG forcing (by latitude "
                        "band) and OLR (global mean) are added to the longwave fit")
    a.add_argument("--start", help="calibration.json whose longwave knobs start the --co2-band fit "
                   "(default: docs/radiation, the band at the paper's values)")
    a.add_argument("--state-scale", type=float, default=0.2,
                   help="residual scale of the state forcing by band [W m-2]; the state OLR uses 5x this")
    a.add_argument("--strat-temps", type=float, nargs="*", default=[],
                   help="extra isothermal stratosphere temperatures [K] for the fitted longwave set (P4 question 11); "
                        "P3 criterion 2 is still reported on the 200 K set")
    a.add_argument("--two-stage", action="store_true",
                   help="with --co2-band: stage 1 fits the water-vapour and dry terms to the 400 ppm columns (OLR, "
                        "LW down, T_s pairs) and the 400 ppm state OLR with the band held; stage 2 fits only the band "
                        "to the CO2 pairs and the state forcing")
    a.add_argument("--mean-1bar-scale", type=float, default=0.0,
                   help="add the mean OLR residual over the 1 bar, 400 ppm, T_s 270-300 K columns (all RH) as one "
                        "residual of this scale [W m-2] (owner decision of 2026-12-07, step 2; 0 = off, the P3 fit)")
    a.add_argument("--lw-only", action="store_true",
                   help="fit only the longwave; the shortwave knobs and the Earth ozone are taken from --start "
                        "(default docs/radiation/calibration.json) and only their residuals are reported")
    a.add_argument("--window-n", action="store_true",
                   help="form option (owner decision of 2026-12-08, step 3b): fit a separate pressure exponent "
                        "lw_n_window of the window band's line term")
    a.add_argument("--lwdn-max", type=float, nargs=2, metavar=("PS_BAR", "RMS"),
                   help="hard bound (owner decision on question 25, step 3c): the surface LW down rms over the "
                        "fitted columns at surface pressure PS_BAR [bar] must not exceed RMS [W m-2]; added as a "
                        "one-sided penalty residual (excess / 0.002 W m-2) and checked after the fit")
    a.add_argument("--start-lw", action="store_true",
                   help="start the longwave fit from the knobs of --start (default: Geen et al. 2016 values)")
    args = a.parse_args()
    from scipy.optimize import least_squares

    if not BIN.exists():
        sys.exit(f"{BIN} missing: cargo build --release")
    half = l26_half()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_cal_"))

    out_dir = pathlib.Path(args.out)
    tss = [250, 270, 290, 310] if args.quick else list(range(250, int(args.ts_max) + 1, 10))
    co2s = [100, 400, 2000] if args.quick else [100, 280, 400, 800, 2000, 10000]
    rhs = [0.5, 0.75, 1.0]
    fit_ps, extra_ps = [0.3e5, 0.5e5, 1e5], [2e5, 3e5]

    # ---- longwave reference
    lw = []
    for t_strat in [T_STRAT] + [x for x in args.strat_temps if x != T_STRAT]:
        for ps in fit_ps + (extra_ps if t_strat == T_STRAT else []):
            for ts in tss:
                if ts <= t_strat + 20:
                    continue
                for rh in rhs:
                    ph, t, q = moist_adiabat(ts, ps, rh, half, t_strat)
                    for co2 in co2s:
                        ref = rrtmg(ph, t, q, ts, co2)
                        lw.append({"ps": ps, "ts": ts, "rh": rh, "co2": co2, "ref": ref, "t_strat": t_strat,
                                   "col": column(ph, t, q, ts, co2)})
    print(f"longwave: {len(lw)} RRTMG columns", flush=True)
    fit_lw = [c for c in lw if c["ps"] in fit_ps]
    cols_lw = [c["col"] for c in fit_lw]
    ref_olr = np.array([c["ref"]["olr"] for c in fit_lw])
    ref_dn = np.array([c["ref"]["lw_down_sfc"] for c in fit_lw])

    def lw_knobs(x):
        k = {"lw_rest": x[0:4], "lw_window": x[4:8], "lw_n": x[8], "lw_n_co2": x[9],
             "lw_rest_strong": x[10:14], "lw_strong_share": x[14], "lw_co2_curvature": x[15]}
        if args.co2_band:
            k["lw_co2_band"] = x[16:20]
        if args.window_n:
            k["lw_n_window"] = x[-1]
        return k

    # model-state columns (P4 question 11): RRTMG OLR at two CO2 amounts
    states = []
    for f in args.state_cols:
        z = np.load(f)
        lo_c, hi_c = (float(c) for c in z["co2"])
        cs = [column(z["ph"][n], z["t"][n], z["q"][n], float(z["ts"][n]), c) for c in (lo_c, hi_c)
              for n in range(len(z["ts"]))]
        bands = [(np.abs(z["lat"]) >= b0) & (np.abs(z["lat"]) < b1) for b0, b1 in [(0, 30), (30, 60), (60, 90)]]
        states.append({"name": pathlib.Path(f).stem, "cols": cs, "n": len(z["ts"]), "w": z["w"], "bands": bands,
                       "F_ref": z["olr_lo"] - z["olr_hi"], "olr_ref": z["olr_lo"]})
    cols_all = cols_lw + [c for st in states for c in st["cols"]]

    def state_diag(olr_all):
        out, i = [], len(cols_lw)
        for st in states:
            n = st["n"]
            o_lo, o_hi = olr_all[i:i + n], olr_all[i + n:i + 2 * n]
            i += 2 * n
            F = o_lo - o_hi
            fb = [((F - st["F_ref"]) * st["w"])[b].sum() / st["w"][b].sum() for b in st["bands"]]
            out.append({"name": st["name"], "F": float((F * st["w"]).sum()), "F_ref": float((st["F_ref"] * st["w"]).sum()),
                        "F_band_err": fb, "olr": float((o_lo * st["w"]).sum()),
                        "olr_ref": float((st["olr_ref"] * st["w"]).sum())})
        return out

    # sensitivities: OLR differences between neighbouring CO2 values (forcing) and between
    # neighbouring surface temperatures (the clear-sky feedback), against RRTMG
    idx = {(c["t_strat"], c["ps"], c["ts"], c["rh"], c["co2"]): i for i, c in enumerate(fit_lw)}
    pairs_co2, pairs_ts = [], []
    for (tst, ps, ts, rh, co2), i in idx.items():
        k = co2s.index(co2)
        if k + 1 < len(co2s):
            pairs_co2.append((i, idx[(tst, ps, ts, rh, co2s[k + 1])]))
        k = tss.index(ts)
        if k + 1 < len(tss) and (tst, ps, tss[k + 1], rh, co2) in idx:
            pairs_ts.append((i, idx[(tst, ps, tss[k + 1], rh, co2)]))
    pc, pt = np.array(pairs_co2), np.array(pairs_ts)
    at400 = np.array([c["co2"] == 400 for c in fit_lw])
    pt400 = pt[at400[pt[:, 0]]]
    bound_sel = np.array([args.lwdn_max is not None and abs(c["ps"] - args.lwdn_max[0] * 1e5) < 1.0
                          and c["t_strat"] == T_STRAT for c in fit_lw])
    if args.lwdn_max:
        if args.two_stage:
            sys.exit("--lwdn-max enters only the joint fit; it cannot be used with --two-stage")
        if not bound_sel.any():
            sys.exit(f"--lwdn-max: no fitted columns at {args.lwdn_max[0]} bar")
    mean1 = np.array([c["ps"] == 1e5 and c["co2"] == 400 and 270 <= c["ts"] <= 300 and c["t_strat"] == T_STRAT
                      for c in fit_lw])

    stage = {"n": 0}  # 0: joint fit; 1: water vapour and dry terms; 2: CO2 band only

    def lw_res(x):
        r = toyclim(lw_knobs(x), cols_all, tmp)
        olr_all = np.array([c["olr"] for c in r])
        sd = state_diag(olr_all)
        if stage["n"] == 1:
            olr = olr_all[:len(cols_lw)]
            dn = np.array([c["lw_down_sfc"] for c in r[:len(cols_lw)]])
            s_m = olr[pt400[:, 1]] - olr[pt400[:, 0]]
            s_r = ref_olr[pt400[:, 1]] - ref_olr[pt400[:, 0]]
            # state OLR at the lower CO2 amount, and its change from the first state set
            # (cold -> warm: the clear-sky response)
            st1 = [(d["olr"] - d["olr_ref"]) / (5 * args.state_scale) for d in sd]
            st1 += [((d["olr"] - sd[0]["olr"]) - (d["olr_ref"] - sd[0]["olr_ref"])) / args.state_scale for d in sd[1:]]
            return np.concatenate([(olr[at400] - ref_olr[at400]) / 8.0, (dn[at400] - ref_dn[at400]) / 8.0,
                                   (s_m - s_r) / args.slope_scale, st1])
        if stage["n"] == 2:
            olr = olr_all[:len(cols_lw)]
            f_m = olr[pc[:, 0]] - olr[pc[:, 1]]
            f_r = ref_olr[pc[:, 0]] - ref_olr[pc[:, 1]]
            st2 = [e / args.state_scale for d in sd for e in d["F_band_err"]]
            return np.concatenate([(f_m - f_r) / args.forcing_scale, st2])
        st_res = [e / args.state_scale for d in sd for e in d["F_band_err"]] + \
                 [(d["olr"] - d["olr_ref"]) / (5 * args.state_scale) for d in sd]
        # OLR differences between consecutive state sets (cold -> warm: the clear-sky
        # response; stratosphere swaps: its effect on the OLR), scale --state-scale
        st_res += [((b["olr"] - a_["olr"]) - (b["olr_ref"] - a_["olr_ref"])) / args.state_scale
                   for a_, b in zip(sd[:-1], sd[1:])]
        r = r[:len(cols_lw)]
        olr = np.array([c["olr"] for c in r])
        dn = np.array([c["lw_down_sfc"] for c in r])
        f_m = olr[pc[:, 0]] - olr[pc[:, 1]]
        f_r = ref_olr[pc[:, 0]] - ref_olr[pc[:, 1]]
        s_m = olr[pt[:, 1]] - olr[pt[:, 0]]
        s_r = ref_olr[pt[:, 1]] - ref_olr[pt[:, 0]]
        extra = ([float((olr - ref_olr)[mean1].mean()) / args.mean_1bar_scale] if args.mean_1bar_scale > 0 else [])
        if args.lwdn_max:
            rms = float(np.sqrt(((dn - ref_dn)[bound_sel] ** 2).mean()))
            extra.append(max(0.0, rms - args.lwdn_max[1]) / 0.002)
        return np.concatenate([(olr - ref_olr) / 8.0, (dn - ref_dn) / 8.0,
                               (f_m - f_r) / args.forcing_scale, (s_m - s_r) / args.slope_scale, st_res, extra])

    x0 = np.array([0.1, 23.8, 254.0, 0.2023, 0.2150, 147.11, 1.0814e4, 0.0954, 0.0, 0.0,
                   2.0, 200.0, 254.0, 1.0, 0.4, 0.0])
    lo = np.array([0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, -0.5])
    hi = np.array([5, 500, 1e6, 2, 5, 5e3, 1e6, 2, 2, 3, 50, 5e3, 1e6, 10, 0.95, 0.5])
    if args.co2_band:
        # start from the fitted P3 knobs, the band at the paper's values (Table 1) and c_ref 1 ppm
        p3 = json.loads(pathlib.Path(args.start or OUT / "calibration.json").read_text())["knobs"]
        band = list(p3.get("lw_co2_band", [10.2, 1.0, 50.0]))
        band += [band[1]] * (4 - len(band))
        x0 = np.array(list(p3["lw_rest"]) + list(p3["lw_window"]) + [p3["lw_n"], 0.0] + list(p3["lw_rest_strong"])
                      + [p3["lw_strong_share"], 0.0] + band)
        x0[[3, 7, 13]] = 0.0
        lo = np.append(lo, [3.0, 0.01, 1.0, 0.01])
        hi = np.append(hi, [30.0, 300.0, 1000.0, 400.0])
        free = np.ones(len(x0), bool)
        free[[3, 7, 9, 13, 15]] = False
    else:
        free = np.ones(len(x0), bool)
        if args.start_lw:
            p3 = json.loads(pathlib.Path(args.start or OUT / "calibration.json").read_text())["knobs"]
            x0 = np.array(list(p3["lw_rest"]) + list(p3["lw_window"]) + [p3["lw_n"], p3["lw_n_co2"]]
                          + list(p3["lw_rest_strong"]) + [p3["lw_strong_share"], p3["lw_co2_curvature"]])
    if args.window_n:
        if args.co2_band:
            sys.exit("--window-n is a form option of the fit without --co2-band")
        # the window band's own pressure exponent, started at the shared lw_n (or at --start's own value)
        n0 = x0[8]
        if args.start_lw:
            n0 = json.loads(pathlib.Path(args.start or OUT / "calibration.json").read_text())["knobs"].get(
                "lw_n_window", n0)
        x0, lo, hi = np.append(x0, n0), np.append(lo, 0.0), np.append(hi, 2.0)
        free = np.append(free, True)
    x0 = np.clip(x0, lo, hi)

    def _expand(y):
        x = x0.copy()
        x[free] = y
        return x

    if args.two_stage:
        if not args.co2_band:
            sys.exit("--two-stage needs --co2-band")
        band_idx = np.arange(16, 20)
        for n in (1, 2):
            stage["n"] = n
            fr = free.copy()
            if n == 1:
                fr[band_idx] = False
            else:
                fr[:16] = False
            free_n = fr

            def _exp(y, fr=free_n):
                x = x0.copy()
                x[fr] = y
                return x

            s = least_squares(lambda y: lw_res(_exp(y)), x0[free_n], bounds=(lo[free_n], hi[free_n]),
                              x_scale=np.maximum(np.abs(x0[free_n]), 0.05), max_nfev=400)
            x0 = _exp(s.x)
            print(f"stage {n}: cost {s.cost:.3f}, x = {np.round(x0, 5)}", flush=True)
        stage["n"] = 0
        xl = x0.copy()
    else:
        s = least_squares(lambda y: lw_res(_expand(y)), x0[free], bounds=(lo[free], hi[free]),
                          x_scale=np.maximum(np.abs(x0[free]), 0.05), max_nfev=400)
        xl = _expand(s.x)
    sdiag = state_diag(np.array([c["olr"] for c in toyclim(lw_knobs(xl), cols_all, tmp)]))
    for d in sdiag:
        print(f"state {d['name']}: F {d['F']:.3f} (RRTMG {d['F_ref']:.3f}), band errors "
              f"{np.round(d['F_band_err'], 3)}, OLR {d['olr']:.2f} (RRTMG {d['olr_ref']:.2f})", flush=True)
    print("longwave fit:", np.round(xl, 5), "cost", s.cost, flush=True)
    if args.lwdn_max:
        rr = toyclim(lw_knobs(xl), cols_lw, tmp)
        dn_f = np.array([c["lw_down_sfc"] for c in rr])
        rms_b = float(np.sqrt(((dn_f - ref_dn)[bound_sel] ** 2).mean()))
        print(f"bound: LW down rms at {args.lwdn_max[0]} bar {rms_b:.3f} (limit {args.lwdn_max[1]}): "
              f"{'met' if rms_b <= args.lwdn_max[1] + 1e-9 else 'NOT MET'}", flush=True)

    # ---- shortwave reference (Sun)
    def sw_set(ozone):
        out = []
        for ps in fit_ps:
            for ts in [260, 288, 300]:
                for rh in rhs:
                    ph, t, q = moist_adiabat(ts, ps, rh, half)
                    for mu0 in [0.25, 0.5, 0.75, 1.0]:
                        for alb in [0.06, 0.3]:
                            s0 = 1361.0 * mu0
                            ref = rrtmg(ph, t, q, ts, 400, albedo=alb, s0=s0, mu0=mu0, ozone=ozone)
                            out.append({"ps": ps, "ts": ts, "rh": rh, "mu0": mu0, "alb": alb, "ref": ref,
                                        "col": column(ph, t, q, ts, 400, albedo=alb, s0=s0, mu0=mu0)})
        return out

    sw0 = sw_set(False)
    print(f"shortwave: {len(sw0)} RRTMG columns; TOA down / s0 = "
          f"{sw0[0]['ref']['sw_down_top'] / sw0[0]['col']['s0']:.4f}", flush=True)
    cols_sw = [c["col"] for c in sw0]
    ref_atm = np.array([c["ref"]["sw_atm"] for c in sw0])
    ref_up = np.array([c["ref"]["sw_up_top"] for c in sw0])

    def sw_knobs(x):
        return {"rayleigh": x[0:3], "k_wv": x[3:5], "nir_weak_share": x[5], "wv_n": x[6],
                "dry_abs": x[7:9]}

    def sw_res(x, cols=cols_sw, ra=ref_atm, ru=ref_up, extra=None):
        k = sw_knobs(x)
        if extra:
            k.update(extra)
        r = toyclim(k, cols, tmp)
        atm = np.array([c["sw_atm"] for c in r])
        up = np.array([c["sw_up_top"] for c in r])
        # absorption: relative (10 % target); reflected: 5 W m-2 scale
        return np.concatenate([(atm - ra) / (0.10 * ra), (up - ru) / 5.0])

    if args.lw_only:
        st = json.loads(pathlib.Path(args.start or OUT / "calibration.json").read_text())
        k0 = st["knobs"]
        ys = np.array(list(k0["rayleigh"]) + list(k0["k_wv"]) + [k0["nir_weak_share"], k0["wv_n"]]
                      + list(k0["dry_abs"]))
        print("shortwave knobs kept from", args.start or OUT / "calibration.json", flush=True)
    else:
        y0 = np.array([0.12, 0.01, 0.0, 0.002, 0.1, 0.6, 0.0, 0.01, 0.05])
        s = least_squares(sw_res, y0, bounds=([0.03, 0, 0, 0, 0, 0.05, 0, 0, 0],
                                              [0.4, 0.02, 0.02, 1, 50, 0.95, 2, 2, 5]),
                          x_scale=[0.05, 0.01, 0.01, 0.002, 0.1, 0.1, 0.2, 0.01, 0.05], max_nfev=400)
        ys = s.x
        print("shortwave fit:", np.round(ys, 5), flush=True)

    # Earth ozone column (the other knobs fixed)
    sw3 = sw_set(True)
    cols3 = [c["col"] for c in sw3]
    ra3 = np.array([c["ref"]["sw_atm"] for c in sw3])
    ru3 = np.array([c["ref"]["sw_up_top"] for c in sw3])

    def oz_res(z):
        return sw_res(ys, cols3, ra3, ru3, {"ozone_tau": z[0], "ozone_p": z[1]})

    if args.lw_only:
        oz = np.array([st["earth_ozone"]["ozone_tau"], st["earth_ozone"]["ozone_p"]])
    else:
        s = least_squares(oz_res, [0.03, 1000.0], bounds=([0, 100], [1, 20000]), x_scale=[0.01, 500])
        oz = s.x
    print("ozone fit:", np.round(oz, 5), flush=True)

    # ---- residuals
    knobs = {**lw_knobs(xl), **sw_knobs(ys)}
    r_lw = toyclim(knobs, [c["col"] for c in lw], tmp)
    r_sw = toyclim(knobs, cols_sw, tmp)
    r_sw3 = toyclim({**knobs, "ozone_tau": oz[0], "ozone_p": oz[1]}, cols3, tmp)
    rows = []
    for c, r in zip(lw, r_lw):
        rows.append({"ps": c["ps"], "ts": c["ts"], "rh": c["rh"], "co2": c["co2"], "t_strat": c["t_strat"],
                     "olr": r["olr"], "olr_ref": c["ref"]["olr"],
                     "lw_down_sfc": r["lw_down_sfc"], "lw_down_sfc_ref": c["ref"]["lw_down_sfc"]})
    swrows = []
    for tag, set_, res in [("no_ozone", sw0, r_sw), ("ozone", sw3, r_sw3)]:
        for c, r in zip(set_, res):
            swrows.append({"set": tag, "ps": c["ps"], "ts": c["ts"], "rh": c["rh"], "mu0": c["mu0"],
                           "albedo": c["alb"], "sw_atm": r["sw_atm"], "sw_atm_ref": c["ref"]["sw_atm"],
                           "sw_up_top": r["sw_up_top"], "sw_up_top_ref": c["ref"]["sw_up_top"]})

    def stats(sel):
        d1 = np.array([x["olr"] - x["olr_ref"] for x in sel])
        d2 = np.array([x["lw_down_sfc"] - x["lw_down_sfc_ref"] for x in sel])
        return np.abs(d1).max(), np.sqrt((d1 ** 2).mean()), np.abs(d2).max(), np.sqrt((d2 ** 2).mean())

    report = {"knobs": {k: (list(map(float, v)) if np.ndim(v) else float(v)) for k, v in knobs.items()},
              "earth_ozone": {"ozone_tau": float(oz[0]), "ozone_p": float(oz[1])},
              "lw_rows": rows, "sw_rows": swrows, "states": sdiag}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "calibration.json").write_text(json.dumps(report, indent=1))

    # forcing and slope diagnostics at 1 bar, RH 0.75
    def pick(ps, rh, co2, ts):
        return next(x for x in rows if x["ps"] == ps and x["rh"] == rh and x["co2"] == co2 and x["ts"] == ts
                    and x["t_strat"] == T_STRAT)

    lines = ["# Semi-gray radiation calibration (P3)", "",
             "Generated by `tools/calibrate_radiation.py` (RRTMG via climlab "
             f"{__import__('climlab').__version__}). Clear sky; moist adiabats to a 200 K "
             "stratosphere, L26 levels. Residual = toyclim − RRTMG.", "",
             "## Fitted knobs", "", "```toml"]
    for k, v in report["knobs"].items():
        lines.append(f"{k} = {json.dumps(v) if isinstance(v, list) else v}")
    lines += [f"# Earth: ozone_tau = {oz[0]:.5f}, ozone_p = {oz[1]:.1f}", "```", "",
              "## Longwave residuals [W m⁻²]", "",
              "| p_s | columns | OLR max | OLR rms | LW↓sfc max | LW↓sfc rms |", "|---|---|---|---|---|---|"]
    for ps in fit_ps + extra_ps:
        sel = [x for x in rows if x["ps"] == ps and x["t_strat"] == T_STRAT]
        m1, r1, m2, r2 = stats(sel)
        tag = " (fitted)" if ps in fit_ps else " (extrapolated reference)"
        lines.append(f"| {ps / 1e5:.1f} bar{tag} | {len(sel)} | {m1:.2f} | {r1:.2f} | {m2:.2f} | {r2:.2f} |")
    for tst in sorted({x["t_strat"] for x in rows} - {T_STRAT}):
        sel = [x for x in rows if x["t_strat"] == tst]
        m1, r1, m2, r2 = stats(sel)
        lines.append(f"| 0.3–1 bar, {tst:g} K stratosphere (fitted) | {len(sel)} | {m1:.2f} | {r1:.2f} | {m2:.2f} | {r2:.2f} |")
    lines += ["", "## Shortwave residuals (Sun, 400 ppm)", "",
              "| set | atmospheric absorption: max relative error | rms relative | reflected at top: max abs [W m⁻²] |",
              "|---|---|---|---|"]
    for tag in ["no_ozone", "ozone"]:
        sel = [x for x in swrows if x["set"] == tag]
        rel = np.array([(x["sw_atm"] - x["sw_atm_ref"]) / x["sw_atm_ref"] for x in sel])
        up = np.array([x["sw_up_top"] - x["sw_up_top_ref"] for x in sel])
        lines.append(f"| {tag} | {np.abs(rel).max():.3f} | {np.sqrt((rel ** 2).mean()):.3f} | {np.abs(up).max():.2f} |")
    if 400 in co2s and 800 in co2s:
        lines += ["", "## Checks at 1 bar, RH 0.75", "",
                  "| quantity | toyclim | RRTMG |", "|---|---|---|"]
        o288, o288r = pick(1e5, 0.75, 400, 290)["olr"], pick(1e5, 0.75, 400, 290)["olr_ref"]
        lines.append(f"| OLR at T_s 290 K, 400 ppm | {o288:.1f} | {o288r:.1f} |")
        f2 = pick(1e5, 0.75, 400, 290)["olr"] - pick(1e5, 0.75, 800, 290)["olr"]
        f2r = pick(1e5, 0.75, 400, 290)["olr_ref"] - pick(1e5, 0.75, 800, 290)["olr_ref"]
        lines.append(f"| ΔOLR 400 → 800 ppm at 290 K | {f2:.2f} | {f2r:.2f} |")
        sl = (pick(1e5, 0.75, 400, 300)["olr"] - pick(1e5, 0.75, 400, 270)["olr"]) / 30
        slr = (pick(1e5, 0.75, 400, 300)["olr_ref"] - pick(1e5, 0.75, 400, 270)["olr_ref"]) / 30
        lines.append(f"| dOLR/dT_s 270–300 K [W m⁻² K⁻¹] | {sl:.2f} | {slr:.2f} |")
        sel = [x for x in rows if x["ps"] == 1e5 and x["co2"] == 400 and 270 <= x["ts"] <= 300
               and x["t_strat"] == T_STRAT]
        m1 = np.mean([x["olr"] - x["olr_ref"] for x in sel])
        lines.append(f"| mean OLR residual, 1 bar, 400 ppm, T_s 270–300 K, RH 0.5–1 ({len(sel)} columns) | "
                     f"{m1:+.2f} | 0 |")
    (out_dir / "calibration.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    # figure
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), constrained_layout=True)
    for co2, col in zip([100, 400, 2000, 10000], ["C0", "C1", "C2", "C3"]):
        sel = [x for x in rows if x["ps"] == 1e5 and x["rh"] == 0.75 and x["co2"] == co2 and x["t_strat"] == T_STRAT]
        if not sel:
            continue
        ts = [x["ts"] for x in sel]
        ax[0].plot(ts, [x["olr_ref"] for x in sel], col + "--")
        ax[0].plot(ts, [x["olr"] for x in sel], col + "-", label=f"{co2} ppm")
        ax[1].plot(ts, [x["lw_down_sfc_ref"] for x in sel], col + "--")
        ax[1].plot(ts, [x["lw_down_sfc"] for x in sel], col + "-", label=f"{co2} ppm")
    ax[0].set_title("clear-sky OLR, 1 bar, RH 0.75 (solid toyclim, dashed RRTMG)")
    ax[1].set_title("surface downward longwave")
    for a_ in ax[:2]:
        a_.set_xlabel("T_s [K]")
        a_.set_ylabel("W m⁻²")
        a_.legend()
    for tag, mk in [("no_ozone", "o"), ("ozone", "x")]:
        sel = [x for x in swrows if x["set"] == tag]
        ax[2].scatter([x["sw_atm_ref"] for x in sel], [x["sw_atm"] for x in sel], marker=mk, s=12, label=tag)
    m = max(x["sw_atm_ref"] for x in swrows)
    ax[2].plot([0, m], [0, m], "k-", lw=0.5)
    ax[2].plot([0, m], [0, 1.1 * m], "k:", lw=0.5)
    ax[2].plot([0, m], [0, 0.9 * m], "k:", lw=0.5)
    ax[2].set_xlabel("RRTMG atmospheric SW absorption [W m⁻²]")
    ax[2].set_ylabel("toyclim")
    ax[2].set_title("shortwave absorption (dotted ±10 %)")
    ax[2].legend()
    fig.savefig(out_dir / "calibration.png", dpi=90)


if __name__ == "__main__":
    main()
