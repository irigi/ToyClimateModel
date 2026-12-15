"""Offline sizing of the two red-star shortwave suspects of question 39 (owner decision on questions 39 and
40, ruling 4 and step 3). Nothing here changes the model; it evaluates the model's own scheme
(`toyclim radiation`) beside references.

    .rrtmg/bin/python -I tools/redstar_sw.py columns --out <dir>             # idealised columns, both stars
    .rrtmg/bin/python -I tools/redstar_sw.py model <run> --t-eff 3400 --s0 1600 --gravity 13.73 \
            --days 1500 1800 --out <dir>                                       # a run's own day side

The two suspects (docs/progress.md, question 39):
  (i)  `dry_abs` = [0, 0.406]: the near-IR absorption of the well-mixed gases, fitted to RRTMG with Earth's
       O2, CO2 and CH4, acts whatever the planet's composition, pure N2 included;
  (ii) `nir_weak_share` = 0.718: the split of the near-IR between the weak and the strong water pseudo-band,
       fitted under the Sun, is the same for every star (the visible / near-IR split already follows the
       star's Planck function at 0.75 um).

References.
- Line-by-line: Yang, Leconte, Wolf, Goldblatt, Feldl, Merlis, Wang, Koll, Ding, Forget & Abbot (2016),
  ApJ 826, 222, doi:10.3847/0004-637X/826/2/222 (read at iopscience.iop.org, the text and Figs. 7-8; no
  arXiv copy was found). Set-up (Section 2): 1 bar N2 + 376 ppmv CO2 + H2O, no O2, no other gases, clouds or
  aerosol; saturated moist adiabat under a 200 K isothermal stratosphere; surface pressure rises with the
  vapour (1019 hPa at 300 K); surface albedo 0.25; 340 W m-2 at the top, zenith angle 60 deg; the real solar
  spectrum (G) and a 3400 K blackbody (M). Fig. 7 values of the line-by-line codes SMART and LBLRTM, read
  from the figure by me (about +-3 W m-2): REF_LBL below.
- Correlated-k: RRTMG_SW (climlab 0.9.2) with the stellar spectrum imposed band by band: each of the 14
  bands is scaled by (blackbody fraction of the band at T_eff) / (Kurucz fraction of the band), through
  RRTMG's own `bndsolvar` (isolvar = -1); checked: a unit factor in one band returns exactly that band's
  Kurucz share. Within a band the g-point weights stay solar (a limitation, measured against REF_LBL).

Columns are on the model's L26 sigma levels. The heating aloft is the shortwave absorbed above 500 hPa
(columns) or above sigma 0.5 (runs) [W m-2].
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402

# RRTMG_SW bands 16-29 [cm-1] in climlab's order, and their Kurucz shares (measured, 1368.22 W m-2 total)
BANDS = [(2600, 3250), (3250, 4000), (4000, 4650), (4650, 5150), (5150, 6150), (6150, 7700), (7700, 8050),
         (8050, 12850), (12850, 16000), (16000, 22650), (22650, 29000), (29000, 38000), (38000, 50000),
         (820, 2600)]
KURUCZ = np.array([12.11, 20.36, 23.73, 22.43, 55.63, 102.93, 24.29, 345.74, 218.19, 347.20, 129.49,
                   50.15, 3.08, 12.89]) / 1368.22

# Yang et al. (2016) Fig. 7, line-by-line (SMART; LBLRTM within the reading error), W m-2, read by me
REF_LBL = {
    "G": {"ts": [250, 273, 300, 320, 340], "toa_up": [94, 88, 78, 70, 63], "sfc_down": [297, 275, 240, 203, 163]},
    "M": {"ts": [250, 273, 300, 320, 340], "toa_up": [68, 59, 46, 34, 24], "sfc_down": [282, 243, 186, 137, 95]},
}
C2 = 1.438777e-2  # m K


def planck_fraction(nu_lo, nu_hi, t):
    """Fraction of sigma T^4 between two wavenumbers [cm-1] (numerical, 2000 points)."""
    nu = np.linspace(nu_lo, nu_hi, 2001) * 100.0  # m-1
    x = C2 * nu / t
    b = nu ** 3 / np.expm1(x)
    tot = np.pi ** 4 / 15 * (t / C2) ** 4
    return np.trapezoid(b, nu) / tot


def band_factors(t_eff):
    """bndsolvar that turns RRTMG's Kurucz Sun into a blackbody at t_eff (None = the Sun itself)."""
    if t_eff is None:
        return np.ones(14)
    f = np.array([planck_fraction(a, b, t_eff) for a, b in BANDS])
    f /= f.sum()  # the flux outside 820-50000 cm-1 (1-2 % at 3000 K) is put into the bands in proportion
    return f / KURUCZ


GASES = {
    # composition -> climlab absorber_vmr; O3 always 0 (no ozone in these comparisons)
    "yang16": {"CO2": 376e-6, "O2": 0.0, "CH4": 0.0, "N2O": 0.0, "CFC11": 0.0, "CFC12": 0.0, "CFC22": 0.0, "CCL4": 0.0},
    "n2": {"CO2": 0.0, "O2": 0.0, "CH4": 0.0, "N2O": 0.0, "CFC11": 0.0, "CFC12": 0.0, "CFC22": 0.0, "CCL4": 0.0},
    "earth": {"CO2": 400e-6},  # climlab's defaults for the rest (O2 0.21, CH4 1650 ppb, N2O 306 ppb)
}


def rrtmg_sw(c):
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    ph = np.asarray(c["p_half"])
    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(np.asarray(c["t"]).copy(), domain=atm), "Ts": Field([c["ts"]], domain=sfc)}
    r = climlab.radiation.RRTMG(state=st, specific_humidity=np.asarray(c["q"]).copy(), albedo=c["albedo"][0],
                                insolation=c["s0"], coszen=c["mu0"], isolvar=-1,
                                bndsolvar=np.asarray(c["bndsolvar"], float))
    for k, v in GASES[c["gases"]].items():
        r.absorber_vmr[k] = v
    r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
    r.compute_diagnostics()
    d = r.diagnostics
    net = np.asarray(d["SW_flux_net_clr"]).ravel()
    return {"sw_up_top": float(np.asarray(d["SW_flux_up_clr"]).ravel()[0]),
            "sw_down_sfc": float(np.asarray(d["SW_flux_down_clr"]).ravel()[-1]),
            "sw_net": net.tolist()}


def toyclim(knobs, cols):
    with tempfile.TemporaryDirectory() as tmp:
        return cr.toyclim(knobs, [{k: v for k, v in c.items() if k not in ("bndsolvar", "gases")} for c in cols],
                          pathlib.Path(tmp))


def above(ph, net, p_cut):
    """Shortwave absorbed above p_cut [Pa]: net flux at the top minus at p_cut (linear in p)."""
    return float(net[0] - np.interp(p_cut, ph, net))


VARIANTS = {
    "default": {},
    "(i) dry_abs 0": {"dry_abs": [0.0, 0.0]},
}


def yang_column(ts):
    ps = 1e5 + 611.2 * np.exp(17.67 * (ts - 273.15) / (ts - 29.65))  # N2 + vapour (Bolton 1980 e_s)
    ph, t, q = cr.moist_adiabat(ts, ps, 1.0, cr.l26_half())
    return {"p_half": ph.tolist(), "t": t.tolist(), "q": q.tolist(), "ts": float(ts), "albedo": [0.25, 0.25],
            "s0": 340.0, "mu0": 0.5, "co2_ppm": 376.0}


def cmd_columns(a):
    out = {}
    shares = np.round(np.arange(0.40, 0.96, 0.02), 2)
    for star, t_eff, bb in (("G", 5772.0, None), ("M", 3400.0, 3400.0), ("M3000", 3000.0, 3000.0)):
        tss = REF_LBL["M"]["ts"]
        cols = []
        for ts in tss:
            c = yang_column(ts)
            cols.append({**c, "t_eff": t_eff, "bndsolvar": band_factors(bb).tolist(), "gases": "yang16"})
        cols_n2 = [{**c, "gases": "n2", "co2_ppm": 0.0} for c in cols]
        with Pool(a.procs) as pool:
            ref = pool.map(rrtmg_sw, cols)
            ref_n2 = pool.map(rrtmg_sw, cols_n2)
        res = {"ts": tss, "rrtmg": ref, "rrtmg_n2": ref_n2, "model": {}, "model_n2": {}, "scan": {}}
        for name, kn in VARIANTS.items():
            res["model"][name] = toyclim(kn, cols)
            res["model_n2"][name] = toyclim(kn, cols_n2)
        for s in shares:  # (ii): the share that would fit, per variant of (i)
            res["scan"][f"{s:.2f}"] = toyclim({"nir_weak_share": float(s)}, cols)
            res["scan"][f"{s:.2f} dry0"] = toyclim({"nir_weak_share": float(s), "dry_abs": [0.0, 0.0]}, cols)
        res["p_half"] = [c["p_half"] for c in cols]
        out[star] = res
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / "columns.json").write_text(json.dumps(out))
    report_columns(out, shares)


def report_columns(out, shares):
    for star, res in out.items():
        ref = REF_LBL.get(star)  # line-by-line values exist for the Sun (G) and 3400 K (M) only
        print(f"\n== {star}: Yang et al. (2016) columns (N2 + 376 ppm CO2 unless 'N2'), 340 W m-2, mu 0.5, albedo 0.25")
        hdr = "T_s  " + " ".join(f"{x:>18s}" for x in ["LBL up/down", "RRTMG up/dn/aloft", "default", "(i) dry_abs 0",
                                                          "N2: RRTMG", "N2: default", "N2: (i)"])
        print(hdr)
        for i, ts in enumerate(res["ts"]):
            ph = res["p_half"][i]

            def f(r):
                return f"{r['sw_up_top']:5.1f}/{r['sw_down_sfc']:5.1f}/{above(ph, r['sw_net'], 5e4):4.1f}"
            lbl = f"{ref['toa_up'][i]:5.0f}/{ref['sfc_down'][i]:5.0f}" if ref else "  -  "
            print(f"{ts:4d} {lbl:>18s} {f(res['rrtmg'][i]):>18s} {f(res['model']['default'][i]):>18s} "
                  f"{f(res['model']['(i) dry_abs 0'][i]):>18s} {f(res['rrtmg_n2'][i]):>18s} "
                  f"{f(res['model_n2']['default'][i]):>18s} {f(res['model_n2']['(i) dry_abs 0'][i]):>18s}")
        # (ii): share that best matches RRTMG (TOA up and surface down, T_s 250-300 K: the fitted range of the
        # scheme; above it the scheme is off for another reason, see docs/progress.md 2026-12-15)
        fit = [i for i, ts in enumerate(res["ts"]) if ts <= 300]
        for tag in ("", " dry0"):
            best = None
            for s in shares:
                r = res["scan"][f"{s:.2f}{tag}"]
                e = sum((r[i]["sw_up_top"] - res["rrtmg"][i]["sw_up_top"]) ** 2
                        + (r[i]["sw_down_sfc"] - res["rrtmg"][i]["sw_down_sfc"]) ** 2 for i in fit)
                if best is None or e < best[0]:
                    best = (e, s)
            print(f"  (ii) nir_weak_share fitting RRTMG at 250-300 K best{tag or ' (dry_abs default)'}: {best[1]:.2f} "
                  f"(rms {np.sqrt(best[0] / (2 * len(fit))):.1f} W m-2; default 0.718)")


def cmd_model(a):
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    lat = np.asarray(meta["grid"]["lat"])  # radians
    lon = np.asarray(meta["grid"]["lon"])  # radians
    w = np.asarray(meta["grid"]["weights"])
    half = cr.l26_half()
    dt = meta["output_interval_s"]
    cols, wts = [], []
    names = sorted((run / "fields").glob("ts_*.npy"), key=lambda p: int(p.stem.split("_")[1]))
    # snapshots every `output_interval_s`, the first one after one interval
    for day in a.days:
        k = int(round(day * 86400 / dt)) - 1
        tag = names[min(max(k, 0), len(names) - 1)].stem.split("_", 1)[1]
        f = lambda n: np.load(run / "fields" / f"{n}_{tag}.npy").astype(float)  # noqa: E731
        t, q, ts, ps = f("t"), f("q"), f("ts"), f("ps")
        sic = f("sic") if (run / "fields" / f"sic_{tag}.npy").exists() else np.zeros_like(ts)
        for j in range(len(lat)):
            for i in range(0, len(lon), a.lon_stride):
                mu = np.cos(lat[j]) * np.cos(lon[i] - np.pi)
                if mu <= 0.05 or sic[j, i] > 0.01:
                    continue
                ph = half * ps[j, i]
                cols.append({"p_half": ph.tolist(), "t": t[:, j, i].tolist(), "q": np.maximum(q[:, j, i], 0).tolist(),
                             "ts": float(ts[j, i]), "albedo": [0.06, 0.06], "s0": a.s0 * mu, "mu0": float(mu),
                             "co2_ppm": 0.0, "t_eff": a.t_eff, "bndsolvar": band_factors(a.t_eff).tolist(),
                             "gases": "n2"})
                wts.append(w[j])
    wts = np.asarray(wts)
    print(f"{run}: {len(cols)} sunlit ice-free columns, days {a.days}, T_eff {a.t_eff}")
    with Pool(a.procs) as pool:
        ref = pool.map(rrtmg_sw, cols)
    res = {"rrtmg": ref}
    variants = dict(VARIANTS)
    if a.share is not None:
        variants[f"(ii) share {a.share}"] = {"nir_weak_share": a.share}
        variants["(i)+(ii)"] = {"nir_weak_share": a.share, "dry_abs": [0.0, 0.0]}
    for name, kn in variants.items():
        res[name] = toyclim(kn, cols)
        if a.gravity:
            res[name + " g"] = toyclim(kn, [{**c, "gravity": a.gravity} for c in cols])
    s_in = np.array([c["s0"] for c in cols])

    def stats(r):
        up = np.array([x["sw_up_top"] for x in r])
        aloft = np.array([above(np.array(c["p_half"]), x["sw_net"], 0.5 * c["p_half"][-1]) for c, x in zip(cols, r)])
        atm = np.array([x["sw_net"][0] - x["sw_net"][-1] for x in r])
        return (np.sum(wts * up) / np.sum(wts * s_in), np.sum(wts * aloft) / np.sum(wts * s_in),
                np.sum(wts * atm) / np.sum(wts * s_in))
    print("clear-sky, weighted by incident flux over the sunlit columns: albedo, absorbed above sigma 0.5, "
          "absorbed in the atmosphere (fractions of the incident flux)")
    rows = {}
    for name, r in res.items():
        rows[name] = stats(r)
        print(f"  {name:24s} albedo {rows[name][0]:.4f}   aloft {rows[name][1]:.4f}   atmosphere {rows[name][2]:.4f}")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / f"model_{run.name}.json").write_text(json.dumps({"rows": rows, "n": len(cols)}))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("columns")
    c.add_argument("--out", required=True)
    c.add_argument("--procs", type=int, default=4)
    m = sub.add_parser("model")
    m.add_argument("run")
    m.add_argument("--t-eff", type=float, required=True)
    m.add_argument("--s0", type=float, required=True)
    m.add_argument("--gravity", type=float, default=None)
    m.add_argument("--days", type=float, nargs="+", required=True)
    m.add_argument("--lon-stride", type=int, default=2)
    m.add_argument("--share", type=float, default=None)
    m.add_argument("--procs", type=int, default=4)
    m.add_argument("--out", required=True)
    a = ap.parse_args()
    {"columns": cmd_columns, "model": cmd_model}[a.cmd](a)


if __name__ == "__main__":
    main()
