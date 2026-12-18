"""Fit of the star-following shortwave form `sw_form = "star_bands"` (owner decision on questions 43-45 of
2026-12-16, ruling 2; physics/radiation/star_bands.rs). A radiation fit: RRTMG_SW only, never a climate target.

Reference: RRTMG_SW (climlab 0.9.2) per band, with the whole flux in one band at a time (as tools/sw_hot_proposal.py,
whose cache out/q39b/hot/per_band.npy this reads, or recomputes with --recompute). Columns: Earth air (400 ppm CO2,
climlab's O2/CH4/N2O, no ozone), moist adiabats on L26 under 200 K, RH 0.75 and 1, cos zenith 0.25 / 0.5 / 0.87,
surface albedo 0.06 / 0.25; **T_s 250-330 K** (the owner's range; RRTMG leaves its tables at 340 K).

Terms (the candidates; star_bands.rs, `Term`):
  visible (albedo band 0, for RRTMG bands >= 12850 cm-1): Rayleigh {0.03, 0.1, 0.3, 1.0} x k_wv {0, 3e-5, 1e-4,
    3e-4, 1e-3} m2 kg-1, no dry term;
  near-IR (albedo band 1, every other band): Rayleigh {0, 0.02} x dry {0, 0.406} x k_wv in the 12 values of
    sw_hot_proposal.py.
The pressure scaling (p/p_ref)^n of the vapour and dry terms is the scheme's (wv_n 0.372311).

The Sun's reference weights are the Kurucz spectrum's band shares (as sw_hot_proposal.py); the model's Sun is a
5772 K blackbody, as in every model run.

Fit: for each RRTMG band b, non-negative least squares over its candidate set, sum of weights 1 (a heavy row),
on (reflected at the top, down at the surface, absorbed above 500 hPa) per unit flux in that band, every column
weighted alike. The model response of a term is the model run with that term alone (`sw_terms`, weights 1).
Then backward elimination down to the smallest set whose rms per star and quantity stays within the full set's
+ TOL (1 W m-2); terms that no band uses are dropped. A star's weights then follow from its Planck shares of the bands
(star_bands.rs).

Outputs: crates/toyclim-core/src/physics/radiation/star_bands_table.rs (the constants), the test fixture
crates/toyclim-core/src/physics/radiation/testdata/star_bands_rrtmg.json (columns of cos zenith 0.5, both RH and
albedos, 250-330 K, with RRTMG's fluxes per star), and <out>/fit.json with the rms per star against the current
two-term form.

    .rrtmg/bin/python -I tools/fit_sw_star_bands.py --out <dir>   (one process; RRTMG comes from the cache)

Second round (owner decision on questions 43, 46 and 47, ruling 3: one more round on the reference columns only, to
reduce the Sun's reflected-flux error; docs/tuning.md): `--reflect-weight w` weights the reflected flux w times in
each band's NNLS (1 = the first fit), `--vis-rayleigh` replaces the visible Rayleigh candidates, and the table and
fixture are written only with `--write` (the defaults reproduce the first fit).
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from scipy.optimize import nnls

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402
import redstar_sw as rs  # noqa: E402
import sw_hot_proposal as hp  # noqa: E402

VIS_BANDS = [i for i, b in enumerate(rs.BANDS) if b[0] >= 12850]
NIR_BANDS = [i for i in range(14) if i not in VIS_BANDS]
VIS_RAYLEIGH = (0.03, 0.1, 0.3, 1.0)
VIS_KS = (0.0, 3e-5, 1e-4, 3e-4, 1e-3)
NIR_TERMS = [(1, r, k, d) for r in (0.0, 0.02) for d in (0.0, 0.406) for k in hp.KS]
STARS = {"Sun": (None, 5772.0), "3400 K": (3400.0, 3400.0), "3000 K": (3000.0, 3000.0)}
T_MAX = 330
TOL = 1.0  # W m-2, the elimination's allowance over the full candidate set (see main)
TABLE = ROOT / "crates/toyclim-core/src/physics/radiation/star_bands_table.rs"
FIXTURE = ROOT / "crates/toyclim-core/src/physics/radiation/testdata/star_bands_rrtmg.json"


def model_shares(t_eff):
    """Blackbody share of each RRTMG band at t_eff, summing to 1 (as StarBands::band_shares)."""
    from scipy.integrate import quad
    c2 = 1.4387769  # cm K
    f = np.array([quad(lambda nu: nu ** 3 / np.expm1(c2 * nu / t_eff), lo, hi, limit=200)[0] for lo, hi in rs.BANDS])
    return f / f.sum()


def run(cols, t_eff, knobs):
    """`toyclim radiation` on the columns (knobs may hold strings and nested arrays: JSON values are TOML)."""
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")
    cs = [{**{k: v for k, v in c.items() if k in keep}, "t_eff": t_eff} for c in cols]
    with tempfile.TemporaryDirectory() as tmp:
        kf, cf = pathlib.Path(tmp) / "knobs.toml", pathlib.Path(tmp) / "cols.json"
        kf.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in knobs.items()))
        cf.write_text(json.dumps(cs))
        p = subprocess.run([str(cr.BIN), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                           capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
        r = json.loads(p.stdout)
    return np.array([hp.triple(x, c) for x, c in zip(r, cols)])


def table_knobs(terms, weights):
    return {"sw_form": "star_bands", "sw_terms": [list(map(float, t)) for t in terms],
            "sw_term_weights": [list(map(float, w)) for w in weights]}


def single(term, cols):
    return run(cols, 5772.0, table_knobs([term], [[1.0]] * 14))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(ROOT / "out/q39b/hot/per_band.npy"))
    ap.add_argument("--reflect-weight", type=float, default=1.0)
    ap.add_argument("--vis-rayleigh", type=float, nargs="+", default=list(VIS_RAYLEIGH))
    ap.add_argument("--write", action="store_true", help="write the table and the test fixture")
    a = ap.parse_args()
    qw = np.array([a.reflect_weight, 1.0, 1.0])  # weights of (reflected, surface, aloft) in each band's fit
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cols = hp.columns()
    per_band = np.load(a.cache)  # [band, column, 3], the order of hp.columns()
    assert per_band.shape == (14, len(cols), 3)
    sel = np.array([c["ts"] <= T_MAX for c in cols])
    cols = [c for c, s in zip(cols, sel) if s]
    per_band = per_band[:, sel, :]
    print(f"{len(cols)} columns, T_s 250-{T_MAX} K")
    vis_terms = [(0, r, k, 0.0) for r in a.vis_rayleigh for k in VIS_KS]
    cand = vis_terms + NIR_TERMS
    resp = np.array([single(t, cols) for t in cand])  # [term, column, 3]
    ts = np.array([c["ts"] for c in cols])
    s0 = np.array([c["s0"] for c in cols])[:, None]
    refs = {n: np.einsum("b,bcx->cx", hp.star_shares(t_ref), per_band) for n, (t_ref, _) in STARS.items()}

    def fit(active):
        w = np.zeros((14, len(cand)))
        for b in range(14):
            idx = [i for i in active if (cand[i][0] == 0) == (b in VIS_BANDS)]
            x = hp.fit_weights(resp[idx] * qw, per_band[b] * qw)
            w[b, idx] = x / x.sum()
        return w

    def star_rms(w):
        """rms (model - RRTMG) per star and quantity [W m-2], emulated: the fluxes are linear in the weights."""
        out = []
        for n, (_, t_model) in STARS.items():
            mix = np.einsum("b,bi->i", model_shares(t_model), w)
            out.append(np.sqrt(np.mean(((np.einsum("i,icx->cx", mix, resp) - refs[n]) * s0) ** 2, axis=0)))
        return np.array(out)

    # Backward elimination (rule fixed before the first run): drop the term whose removal raises the worst
    # (star, quantity) rms least, as long as every rms stays within the full set's value + TOL W m-2.
    active = list(range(len(cand)))
    w_full = fit(active)
    active = [i for i in active if np.any(w_full[:, i] > 1e-6)]
    limit = star_rms(w_full) + TOL
    print(f"full set: {len(active)} terms; rms per star (rows) and quantity:\n{np.round(limit - TOL, 2)}")
    while True:
        best = None
        for i in active:
            trial = [j for j in active if j != i]
            for b in range(14):  # every band needs a term of its kind
                if not any((cand[j][0] == 0) == (b in VIS_BANDS) for j in trial):
                    break
            else:
                w = fit(trial)
                r = star_rms(w)
                if np.all(r <= limit) and (best is None or r.max() < best[0]):
                    best = (r.max(), i, w)
        if best is None:
            break
        active.remove(best[1])
        active = [i for i in active if np.any(best[2][:, i] > 1e-6)]
    w_full = fit(active)
    print(f"after elimination: {len(active)} terms; rms:\n{np.round(star_rms(w_full), 2)}")
    used = [i for i in range(len(cand)) if np.any(w_full[:, i] > 1e-6)]
    terms = [cand[i] for i in used]
    weights = w_full[:, used]
    weights[weights <= 1e-6] = 0.0
    weights /= weights.sum(axis=1, keepdims=True)
    print(f"{len(terms)} terms used ({sum(t[0] == 0 for t in terms)} visible)")
    knobs = table_knobs(terms, weights)
    res = {"terms": terms, "weights": weights.tolist(), "stars": {}}
    fixture_idx = [i for i, c in enumerate(cols) if c["mu0"] == 0.5]
    fixture = {"columns": [{k: cols[i][k] for k in ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")}
                           | {"t_eff": 5772.0} for i in fixture_idx], "stars": []}
    for name, (t_ref, t_model) in STARS.items():
        ref = np.einsum("b,bcx->cx", hp.star_shares(t_ref), per_band)
        new = run(cols, t_model, knobs)
        cur = run(cols, t_model, {"sw_form": "two_term"})  # named: star_bands is the default since 2026-12-18
        row = {}
        for form, f in (("two_term", cur), ("star_bands", new)):
            d = (f - ref) * s0
            row[form] = {rng: [float(np.sqrt(np.mean(d[(ts >= lo) & (ts <= hi), q] ** 2))) for q in range(3)]
                         for rng, (lo, hi) in {"250-330": (250, 330), "250-300": (250, 300),
                                               "310-330": (310, 330)}.items()}
            row[form]["max_abs_sfc"] = float(np.max(np.abs(d[:, 1])))
        res["stars"][name] = row
        print(f"== {name}: rms (model - RRTMG) [W m-2], reflected / surface down / absorbed above 500 hPa")
        for form in ("two_term", "star_bands"):
            r = row[form]
            print(f"  {form:10s} 250-330 K {np.round(r['250-330'], 2)}  250-300 K {np.round(r['250-300'], 2)}  "
                  f"310-330 K {np.round(r['310-330'], 2)}  max |surface| {r['max_abs_sfc']:.1f}")
        fixture["stars"].append([name, t_model, (ref * s0)[fixture_idx].tolist()])
    (out / "fit.json").write_text(json.dumps(res, indent=1))
    if not a.write:
        print("not written (no --write)")
        return
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(fixture))
    lines = ["//! Fitted table of `sw_form = \"star_bands\"` (`star_bands.rs`), written by",
             "//! `tools/fit_sw_star_bands.py` (2026-12-16): RRTMG_SW per band, T_s 250-330 K; a radiation fit",
             "//! (docs/tuning.md). Do not edit by hand.", "",
             "/// [albedo band, Rayleigh tau at p0, k_wv [m2 kg-1], dry tau at p0] per term.",
             f"pub const TERMS: [[f64; 4]; {len(terms)}] = ["]
    lines += [f"    [{float(t[0])!r}, {float(t[1])!r}, {float(t[2])!r}, {float(t[3])!r}]," for t in terms]
    lines += ["];", "", "/// Weights per RRTMG band (`star_bands::RRTMG_BANDS` order) over the terms; rows sum to 1.",
              f"pub const WEIGHTS: [[f64; {len(terms)}]; 14] = ["]
    lines += ["    [" + ", ".join(repr(float(x)) for x in w) + "]," for w in weights.tolist()]
    lines += ["];", ""]
    TABLE.write_text("\n".join(lines))
    subprocess.run(["rustfmt", "--edition", "2021", str(TABLE)], check=True)  # as cargo fmt leaves it
    print(f"wrote {TABLE.relative_to(ROOT)} and {FIXTURE.relative_to(ROOT)}")


# ----------------------------------------------------------------------------------------------------------------
# Question 56 (owner, 2026-12-17): ONE refit against RRTMG_SW with wider candidates (up to 14 terms) on the 108
# moist adiabats plus real clear columns of out/q53/t42_default, the two groups with equal total weight; other real
# columns of the same run held out as a check. Pass rule: docs/tuning.md, "star_bands refit (question 56)".
#
#   .rrtmg/bin/python -I tools/fit_sw_star_bands.py q56 columns --out out/q56   (sample + RRTMG per band, cached)
#   .rrtmg/bin/python -I tools/fit_sw_star_bands.py q56 fit --out out/q56 [--write]
# ----------------------------------------------------------------------------------------------------------------
Q56_RUN = ROOT / "out/q53/t42_default"
SUN_FILE = ROOT / "cases/data/spectra/sun_tsis1_hsrs.txt"
STEPS_PER_YEAR = 35064  # T42, dt 15 min
Q56_N = 150  # columns per real group (fit: year 2, held out: year 3)
Q56_SEED = 20261217
Q56_STARS = {"Sun (TSIS-1)": "tsis", "3400 K": 3400.0, "3000 K": 3000.0, "2600 K": 2600.0}
Q56_VIS = [(0, r, k, d) for r in (0.01, 0.03, 0.06, 0.1, 0.2, 0.3, 0.6, 1.0, 2.0, 4.0)
           for k in (0.0, 3e-5, 1e-4, 3e-4, 1e-3) for d in (0.0, 0.01, 0.05, 0.4)]
Q56_NIR = [(1, r, k, d) for r in (0.0, 0.02) for k in list(hp.KS) + [10.0, 30.0]
           for d in (0.0, 0.02, 0.05, 0.1, 0.2, 0.406, 1.0, 3.0, 10.0, 40.0)]
Q56_MAX_TERMS = 14
SUN_RMS, SUN_MEAN = 2.5, 1.5  # W m-2, the Sun's rows (pass rule)
QN = ("reflected", "surface", "aloft")


def tsis_shares(path=SUN_FILE):
    """Share of each RRTMG band in the tabulated spectrum, summing to 1 over the 14 bands; irradiance constant per
    µm within a bin, partial bins in proportion (as spectrum.rs `fraction_between`)."""
    a = np.loadtxt(path, comments="#")
    lo, hi, e = a[:, 0], a[:, 1], a[:, 2]
    out = []
    for nu_lo, nu_hi in rs.BANDS:
        l0, l1 = 1e4 / nu_hi, 1e4 / nu_lo  # µm
        ov = np.clip(np.minimum(hi, l1) - np.maximum(lo, l0), 0.0, None)
        out.append(float((e * ov).sum()))
    out = np.array(out)
    return out / out.sum()


def q56_shares(star):
    return tsis_shares() if star == "tsis" else hp.star_shares(star)


def q56_model_shares(star):
    return tsis_shares() if star == "tsis" else model_shares(star)


def real_columns(year, n, seed, exclude=()):
    """n clear sunlit columns of out/q53/t42_default in model year `year` (2 or 3): a random snapshot, latitude
    row and longitude each, the snapshot's solar declination with a random hour angle, cos zenith >= 0.1. One
    surface albedo for both bands (RRTMG takes one): ocean 0.06, sea ice 0.5, land 0.2 rising to 0.6 with snow
    cover S/(S + 8.8 kg m-2), mixed by the cell's fractions. 400 ppm CO2, no ozone (as the adiabats)."""
    meta = json.loads((Q56_RUN / "meta.json").read_text())
    lat = np.array(meta["grid"]["lat"])
    half = np.array(meta["config"]["sigma_half"])
    steps = sorted(int(p.stem.split("_")[1]) for p in (Q56_RUN / "fields").glob("t_*.npy"))
    steps = [s for s in steps if (year - 1) * STEPS_PER_YEAR <= s < year * STEPS_PER_YEAR]
    rng = np.random.default_rng(seed)
    cols = []
    while len(cols) < n:
        s = int(rng.choice(steps))
        j = int(rng.integers(0, len(lat)))
        i = int(rng.integers(0, len(meta["grid"]["lon"])))
        h = rng.uniform(-np.pi, np.pi)
        day = s * 900.0 / 86400.0
        dec = np.arcsin(np.sin(np.radians(23.44)) * np.sin(np.radians(280.0 + 360.0 * day / 365.25)))
        mu = np.sin(lat[j]) * np.sin(dec) + np.cos(lat[j]) * np.cos(dec) * np.cos(h)
        if mu < 0.1 or (s, j, i) in exclude:
            continue
        g = {k: np.load(Q56_RUN / "fields" / f"{k}_{s:06d}.npy") for k in ("t", "q", "ps", "ts", "sic", "land", "snw")}
        land = float(np.clip(g["land"][j, i], 0, 1))
        si = float(np.clip(g["sic"][j, i], 0, 1))
        snw = float(max(g["snw"][j, i], 0.0))
        fs = snw / (snw + 8.8)
        alb = (1 - land) * (0.06 * (1 - si) + 0.5 * si) + land * (0.2 * (1 - fs) + 0.6 * fs)
        ps = float(g["ps"][j, i])
        cols.append({"p_half": (half * ps).tolist(), "t": g["t"][:, j, i].astype(float).tolist(),
                     "q": np.maximum(g["q"][:, j, i].astype(float), 0.0).tolist(), "ts": float(g["ts"][j, i]),
                     "albedo": [alb, alb], "s0": 1361.0 * mu, "mu0": float(mu), "co2_ppm": 400.0,
                     "where": [year, s, j, i]})
    return cols


def q56_run(cols, star, knobs):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")
    cs = []
    for c in cols:
        d = {k: c[k] for k in keep}
        if star == "tsis":
            d |= {"t_eff": 5772.0, "spectrum": str(SUN_FILE)}
        else:
            d["t_eff"] = float(star)
        cs.append(d)
    with tempfile.TemporaryDirectory() as tmp:
        kf, cf = pathlib.Path(tmp) / "knobs.toml", pathlib.Path(tmp) / "cols.json"
        kf.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in knobs.items()))
        cf.write_text(json.dumps(cs))
        p = subprocess.run([str(cr.BIN), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                           capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
    return np.array([hp.triple(x, c) for x, c in zip(json.loads(p.stdout), cols)])


def q56_columns(a):
    from multiprocessing import Pool
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    groups = {"fit": real_columns(2, Q56_N, Q56_SEED), "held": real_columns(3, Q56_N, Q56_SEED + 1)}
    res = {}
    with Pool(a.procs) as pool:
        for name, cols in groups.items():
            pb = pool.map(hp.rrtmg_band, [(c, b) for b in range(14) for c in cols], chunksize=8)
            res[name] = np.array(pb).reshape(14, len(cols), 3)
            ts = np.array([c["ts"] for c in cols])
            print(f"{name}: {len(cols)} columns, T_s {ts.min():.1f}-{ts.max():.1f} K (mean {ts.mean():.1f}), "
                  f"p_s {min(c['p_half'][-1] for c in cols) / 100:.0f}-{max(c['p_half'][-1] for c in cols) / 100:.0f} hPa")
    (out / "real_columns.json").write_text(json.dumps(groups))
    np.savez(out / "real_per_band.npz", **res)


def present_table():
    import re
    s = TABLE.read_text()
    s = s[s.index("TERMS"):]
    nums = [float(x) for x in re.findall(r"-?\d+\.\d+(?:e-?\d+)?|-?\d+e-?\d+", s)]
    n = int(re.search(r"TERMS: \[\[f64; 4\]; (\d+)\]", TABLE.read_text()).group(1))
    terms = [tuple(nums[4 * i:4 * i + 4]) for i in range(n)]
    w = np.array(nums[4 * n:4 * n + 14 * n]).reshape(14, n)
    return terms, w


def q56_rows(mix_resp, refs, groups, ts_a):
    """The pass rule's quantities for one table. mix_resp(star, group) -> model [col, 3] per unit flux."""
    rows = {}
    for star in Q56_STARS:
        for g in groups:
            d = (mix_resp(star, g) - refs[star][g]) * groups[g]["s0"]
            if star == "Sun (TSIS-1)":
                rows[(star, g, "rms")] = np.sqrt((d ** 2).mean(0))
                rows[(star, g, "mean")] = d.mean(0)
            elif g == "adiabats":
                for lo, hi in ((250, 300), (310, 330)):
                    m = (ts_a >= lo) & (ts_a <= hi)
                    rows[(star, f"{lo}-{hi} K", "rms")] = np.sqrt((d[m] ** 2).mean(0))
    return rows


def q56_ratio(rows, limits, sun_groups):
    """Largest value / limit over the rule's rows (Sun rows of the given groups, every red-star row)."""
    r = []
    for (star, g, kind), v in rows.items():
        if star == "Sun (TSIS-1)":
            if g in sun_groups:
                r.append(np.abs(v) / (SUN_RMS if kind == "rms" else SUN_MEAN))
        else:
            r.append(v / limits[(star, g, kind)])
    return float(np.max(np.concatenate(r)))


def q56_fit(a):
    out = pathlib.Path(a.out)
    adi = [c for c in hp.columns() if c["ts"] <= T_MAX]
    pb_a = np.load(a.cache)[:, np.array([c["ts"] <= T_MAX for c in hp.columns()]), :]
    real = json.loads((out / "real_columns.json").read_text())
    z = np.load(out / "real_per_band.npz")
    cols = {"adiabats": adi, "fit": real["fit"], "held": real["held"]}
    pb = {"adiabats": pb_a, "fit": z["fit"], "held": z["held"]}
    groups = {g: {"s0": np.array([c["s0"] for c in cs])[:, None]} for g, cs in cols.items()}
    ts_a = np.array([c["ts"] for c in adi])
    refs = {st: {g: np.einsum("b,bcx->cx", q56_shares(sv), pb[g]) for g in cols} for st, sv in Q56_STARS.items()}
    shares = {st: q56_model_shares(sv) for st, sv in Q56_STARS.items()}

    # present table: its rows (the red-star limits of the rule) and an emulator check against the model itself
    p_terms, p_w = present_table()
    p_resp = {g: np.array([single(t, cs) for t in p_terms]) for g, cs in cols.items()}
    p_mix = lambda st, g: np.einsum("i,icx->cx", shares[st] @ p_w, p_resp[g])  # noqa: E731
    p_rows = q56_rows(p_mix, refs, groups, ts_a)
    limits = {k: v for k, v in p_rows.items() if k[0] != "Sun (TSIS-1)"}
    for st, sv in Q56_STARS.items():
        direct = q56_run(cols["adiabats"], sv, {"sw_form": "star_bands"})
        print(f"emulator check, present table, {st}: max |direct - emulated| "
              f"{np.abs((direct - p_mix(st, 'adiabats')) * groups['adiabats']['s0']).max():.2e} W m-2")

    cand = Q56_VIS + Q56_NIR
    resp = {g: np.array([single(t, cs) for t in cand]) for g, cs in cols.items()}
    print(f"{len(cand)} candidates ({len(Q56_VIS)} visible, {len(Q56_NIR)} near-IR); columns: "
          + ", ".join(f"{g} {len(cs)}" for g, cs in cols.items()))
    # fit on the adiabats and the fit group with equal total weight (squared residuals: 108 vs N real columns)
    fr = np.concatenate([resp["adiabats"], resp["fit"]], axis=1)
    fp = np.concatenate([pb["adiabats"], pb["fit"]], axis=1)
    cw = np.concatenate([np.ones(len(adi)), np.full(len(cols["fit"]), np.sqrt(len(adi) / len(cols["fit"])))])[:, None]

    def fit(active):
        w = np.zeros((14, len(cand)))
        for b in range(14):
            idx = [i for i in active if (cand[i][0] == 0) == (b in VIS_BANDS)]
            x = hp.fit_weights(fr[idx] * cw, fp[b] * cw)
            w[b, idx] = x / x.sum()
        return w

    def rows_of(w):
        mix = lambda st, g: np.einsum("i,icx->cx", shares[st] @ w, resp[g])  # noqa: E731
        return q56_rows(mix, refs, groups, ts_a)

    def served(active):
        return all(any((cand[j][0] == 0) == (b in VIS_BANDS) for j in active) for b in range(14))

    # backward elimination (rule fixed before the fit): drop the term whose removal gives the smallest largest
    # ratio value / limit over the rule's rows, with the Sun's rows on the adiabats and the FIT real columns (the
    # held-out columns are never used to choose); terms no band uses are dropped as they appear.
    w = fit(range(len(cand)))
    active = [i for i in range(len(cand)) if np.any(w[:, i] > 1e-6)]
    path = []
    while True:
        r = rows_of(w)
        path.append({"n": len(active), "terms": [cand[i] for i in active], "w": w[:, active].tolist(),
                     "ratio_fit": q56_ratio(r, limits, ("adiabats", "fit")),
                     "ratio_rule": q56_ratio(r, limits, ("adiabats", "held")), "rows": r})
        print(f"{len(active):3d} terms: largest ratio (fit columns) {path[-1]['ratio_fit']:.3f}, "
              f"(rule: adiabats + held out) {path[-1]['ratio_rule']:.3f}", flush=True)
        best = None
        for i in active:
            trial = [j for j in active if j != i]
            if len(trial) < 2 or not served(trial):
                continue
            wt = fit(trial)
            v = q56_ratio(rows_of(wt), limits, ("adiabats", "fit"))
            if best is None or v < best[0]:
                best = (v, i, wt)
        if best is None:
            break
        w = best[2]
        active = [j for j in active if j != best[1] and np.any(w[:, j] > 1e-6)]
    passing = [p for p in path if p["n"] <= Q56_MAX_TERMS and p["ratio_rule"] <= 1.0]
    choice = min(passing, key=lambda p: p["n"]) if passing else None

    def fmt(rows):
        lines = []
        for (st, g, kind), v in rows.items():
            lim = (SUN_RMS if kind == "rms" else SUN_MEAN) if st == "Sun (TSIS-1)" else limits[(st, g, kind)]
            lim = np.broadcast_to(lim, (3,))
            ok = np.abs(v) <= lim
            lines.append(f"  {st:13s} {g:10s} {kind:4s} " + "  ".join(
                f"{q} {x:+7.2f} (<= {lm:5.2f}{'' if o else ' FAIL'})" for q, x, lm, o in zip(QN, v, lim, ok)))
        return "\n".join(lines)

    print("present table (10 terms):\n" + fmt(p_rows))
    report = {"present": {"|".join(k): v.tolist() for k, v in p_rows.items()},
              "path": [{**{k: v for k, v in p.items() if k != "rows"},
                        "rows": {"|".join(k): v.tolist() for k, v in p["rows"].items()}} for p in path]}
    if choice is None:
        print(f"NO table of <= {Q56_MAX_TERMS} terms passes the rule; smallest largest ratio "
              f"{min(p['ratio_rule'] for p in path if p['n'] <= Q56_MAX_TERMS):.3f}")
        report["choice"] = None
    else:
        print(f"chosen: {choice['n']} terms (the smallest that passes)\n" + fmt(choice["rows"]))
        report["choice"] = choice["n"]
    (out / "q56_fit.json").write_text(json.dumps(report, indent=1, default=float))
    if choice is None or not a.write:
        print("not written" + ("" if choice is not None else " (rule not met)"))
        return
    terms, weights = choice["terms"], np.array(choice["w"])
    weights[weights <= 1e-6] = 0.0
    weights /= weights.sum(axis=1, keepdims=True)
    knobs = table_knobs(terms, weights)
    for st, sv in Q56_STARS.items():  # emulator check of the chosen table against the model itself
        for g in cols:
            direct = q56_run(cols[g], sv, knobs)
            emu = np.einsum("i,icx->cx", shares[st] @ weights, np.array([single(t, cols[g]) for t in terms]))
            print(f"emulator check, new table, {st}, {g}: max |direct - emulated| "
                  f"{np.abs((direct - emu) * groups[g]['s0']).max():.2e} W m-2")
    fx = {"columns": {g: [{k: c[k] for k in ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")}
                          for c in cols[g]] for g in ("adiabats", "held")},
          "refs": {st: {g: (refs[st][g] * groups[g]["s0"]).tolist() for g in ("adiabats", "held")}
                   for st in Q56_STARS},
          "red_limits": {"|".join(k): v.tolist() for k, v in limits.items()},
          "sun_rms": SUN_RMS, "sun_mean": SUN_MEAN}
    FIXTURE.write_text(json.dumps(fx, separators=(",", ":"), default=lambda x: round(float(x), 7)))
    lines = ["//! Fitted table of `sw_form = \"star_bands\"` (`star_bands.rs`), written by",
             "//! `tools/fit_sw_star_bands.py q56` (2026-12-17, question 56): RRTMG_SW per band on the 108 moist",
             "//! adiabats (T_s 250-330 K) and 150 real clear columns of an Earth run; a radiation fit",
             "//! (docs/tuning.md). Do not edit by hand.", "",
             "/// [albedo band, Rayleigh tau at p0, k_wv [m2 kg-1], dry tau at p0] per term.",
             f"pub const TERMS: [[f64; 4]; {len(terms)}] = ["]
    lines += [f"    [{float(t[0])!r}, {float(t[1])!r}, {float(t[2])!r}, {float(t[3])!r}]," for t in terms]
    lines += ["];", "", "/// Weights per RRTMG band (`star_bands::RRTMG_BANDS` order) over the terms; rows sum to 1.",
              f"pub const WEIGHTS: [[f64; {len(terms)}]; 14] = ["]
    lines += ["    [" + ", ".join(repr(float(x)) for x in w) + "]," for w in weights.tolist()]
    lines += ["];", ""]
    TABLE.write_text("\n".join(lines))
    subprocess.run(["rustfmt", "--edition", "2021", str(TABLE)], check=True)
    print(f"wrote {TABLE.relative_to(ROOT)} and {FIXTURE.relative_to(ROOT)}")


# ----------------------------------------------------------------------------------------------------------------
# Question 56, second decision (owner, 2026-12-17): ONE corrected fit; docs/tuning.md, "Question 56, second decision".
#   .rrtmg/bin/python -I tools/fit_sw_star_bands.py q56 columns2 --out out/q56   (300 new held-out columns + RRTMG)
#   .rrtmg/bin/python -I tools/fit_sw_star_bands.py q56 fit2 --out out/q56 [--write]
# ----------------------------------------------------------------------------------------------------------------
Q56B_SEEDS = {"held_y2": (2, 5602), "held_y3": (3, 5603)}
SMOOTH_P = 8


def q56_columns2(a):
    from multiprocessing import Pool
    out = pathlib.Path(a.out)
    real = json.loads((out / "real_columns.json").read_text())
    taken = {tuple(c["where"][1:]) for c in real["fit"]}
    groups, res = {}, {}
    with Pool(a.procs) as pool:
        for name, (year, seed) in Q56B_SEEDS.items():
            cols = real_columns(year, Q56_N, seed, exclude=taken)
            taken |= {tuple(c["where"][1:]) for c in cols}  # the two new groups are disjoint as well
            pb = pool.map(hp.rrtmg_band, [(c, b) for b in range(14) for c in cols], chunksize=8)
            groups[name], res[name] = cols, np.array(pb).reshape(14, len(cols), 3)
            ts = np.array([c["ts"] for c in cols])
            print(f"{name}: {len(cols)} columns, T_s {ts.min():.1f}-{ts.max():.1f} K (mean {ts.mean():.1f})")
    (out / "held2_columns.json").write_text(json.dumps(groups))
    np.savez(out / "held2_per_band.npz", **res)


def q56_fit2(a):
    out = pathlib.Path(a.out)
    adi = [c for c in hp.columns() if c["ts"] <= T_MAX]
    pb_a = np.load(a.cache)[:, np.array([c["ts"] <= T_MAX for c in hp.columns()]), :]
    real = json.loads((out / "real_columns.json").read_text())
    z = np.load(out / "real_per_band.npz")
    h2 = json.loads((out / "held2_columns.json").read_text())
    z2 = np.load(out / "held2_per_band.npz")
    cols = {"adiabats": adi, "fit": real["fit"], "held_y2": h2["held_y2"], "held_y3": h2["held_y3"]}
    pb = {"adiabats": pb_a, "fit": z["fit"], "held_y2": z2["held_y2"], "held_y3": z2["held_y3"]}
    groups = {g: {"s0": np.array([c["s0"] for c in cs])[:, None]} for g, cs in cols.items()}
    ts_a = np.array([c["ts"] for c in adi])
    refs = {st: {g: np.einsum("b,bcx->cx", q56_shares(sv), pb[g]) for g in cols} for st, sv in Q56_STARS.items()}
    shares = {st: q56_model_shares(sv) for st, sv in Q56_STARS.items()}
    p_terms, p_w = present_table()
    p_resp = {g: np.array([single(t, cs) for t in p_terms]) for g, cs in cols.items()}
    p_rows = q56_rows(lambda st, g: np.einsum("i,icx->cx", shares[st] @ p_w, p_resp[g]), refs, groups, ts_a)
    limits = {k: v for k, v in p_rows.items() if k[0] != "Sun (TSIS-1)"}
    cand = Q56_VIS + Q56_NIR
    resp = {g: np.array([single(t, cs) for t in cand]) for g, cs in cols.items()}
    kind = np.array([t[0] for t in cand])
    vis_band = np.array([b in VIS_BANDS for b in range(14)])
    print(f"{len(cand)} candidates; columns: " + ", ".join(f"{g} {len(cs)}" for g, cs in cols.items()), flush=True)
    # ruling 3a: group weight times the column's incident flux [W m-2 / 1000]
    fr = np.concatenate([resp["adiabats"], resp["fit"]], axis=1)
    fp = np.concatenate([pb["adiabats"], pb["fit"]], axis=1)
    s0f = np.concatenate([groups["adiabats"]["s0"], groups["fit"]["s0"]]) / 1000.0
    cw = np.concatenate([np.ones(len(adi)), np.full(len(cols["fit"]), np.sqrt(len(adi) / len(cols["fit"])))])[:, None] * s0f

    def fit(active):
        act = np.array(active)
        w = np.zeros((14, len(cand)))
        for b in range(14):
            idx = act[(kind[act] == 0) == vis_band[b]]
            if len(idx) == 0:
                return None
            x = hp.fit_weights(fr[idx] * cw, fp[b] * cw)
            w[b, idx] = x / x.sum()
        return w

    def rows_of(w, gs):
        mix = lambda st, g: np.einsum("i,icx->cx", shares[st] @ w, resp[g])  # noqa: E731
        return q56_rows(mix, refs, {g: groups[g] for g in gs}, ts_a)

    def ratios(w, sun_groups):
        r = []
        for (st, g, kind_), v in rows_of(w, ("adiabats",) + tuple(x for x in sun_groups if x != "adiabats")).items():
            if st == "Sun (TSIS-1)":
                if g in sun_groups:
                    r.append(np.abs(v) / (SUN_RMS if kind_ == "rms" else SUN_MEAN))
            else:
                r.append(v / limits[(st, g, kind_)])
        return np.concatenate(r)

    def smooth(w):  # ruling 3b: (sum r^8)^(1/8) over every rule ratio on the fit columns
        return float((ratios(w, ("adiabats", "fit")) ** SMOOTH_P).sum() ** (1 / SMOOTH_P))

    def used(active, w):
        return [i for i in active if np.any(w[:, i] > 1e-6)]

    w = fit(range(len(cand)))
    active = used(range(len(cand)), w)
    path = {}
    while len(active) > 2:
        path[len(active)] = list(active)
        best = None
        for i in active:
            trial = [j for j in active if j != i]
            wt = fit(trial)
            if wt is None:
                continue
            m = smooth(wt)
            if best is None or m < best[0]:
                best = (m, trial, wt)
        if best is None:
            break
        active = used(best[1], best[2])
        print(f"elimination: {len(active):3d} terms, M {best[0]:.3f}", flush=True)
    # ruling 3c: single-term replacement to convergence, for every size <= 14 on the path
    rule_groups = ("adiabats", "held_y2", "held_y3")
    results = []
    for n in sorted((k for k in path if k <= Q56_MAX_TERMS), reverse=True):
        act = list(path[n])
        m = smooth(fit(act))
        m0, passes = m, 0
        while True:
            passes += 1
            improved = False
            for pos in range(len(act)):
                best = None
                for j in range(len(cand)):
                    if j in act:
                        continue
                    trial = act[:pos] + [j] + act[pos + 1:]
                    wt = fit(trial)
                    if wt is None:
                        continue
                    v = smooth(wt)
                    if v < m - 1e-9 and (best is None or v < best[0]):
                        best = (v, j)
                if best is not None:
                    act[pos], m, improved = best[1], best[0], True
            if not improved:
                break
        wt = fit(act)
        act_used = used(act, wt)
        rr = ratios(wt, rule_groups)
        rows = rows_of(wt, ("adiabats", "fit", "held_y2", "held_y3"))
        results.append({"n_path": n, "n": len(act_used), "terms": [cand[i] for i in act_used],
                        "w": wt[:, act_used].tolist(), "M_before": m0, "M": m, "passes": passes,
                        "rule_max": float(rr.max()), "pass": bool(rr.max() <= 1.0),
                        "rows": {"|".join(k): v.tolist() for k, v in rows.items()}})
        print(f"n {n:2d}: M {m0:.3f} -> {m:.3f} after {passes} passes; {len(act_used)} terms used; largest rule ratio "
              f"(adiabats, held_y2, held_y3, red) {rr.max():.3f} {'PASS' if rr.max() <= 1 else 'fail'}", flush=True)
    passing = [r for r in results if r["pass"]]
    choice = min(passing, key=lambda r: (r["n"], r["rule_max"])) if passing else None

    def fmt(rows):
        lines = []
        for k, v in rows.items():
            st, g, kd = k.split("|")
            lim = (SUN_RMS if kd == "rms" else SUN_MEAN) if st == "Sun (TSIS-1)" else limits[(st, g, kd)]
            lim = np.broadcast_to(lim, (3,))
            note = "" if (st != "Sun (TSIS-1)" or g != "fit") else "  (fit columns, not a rule row)"
            lines.append(f"  {st:13s} {g:10s} {kd:4s} " + "  ".join(
                f"{q} {x:+7.2f} (<= {lm:5.2f}{'' if abs(x) <= lm else ' FAIL'})" for q, x, lm in zip(QN, v, lim)) + note)
        return "\n".join(lines)

    print("present table (10 terms):\n" + fmt({"|".join(k): v for k, v in p_rows.items()}))
    report = {"present": {"|".join(k): v.tolist() for k, v in p_rows.items()}, "results": results,
              "choice": None if choice is None else choice["n"]}
    (out / "q56_fit2.json").write_text(json.dumps(report, indent=1, default=float))
    if choice is None:
        print(f"NO table of <= {Q56_MAX_TERMS} terms passes the rule; not written")
        return
    print(f"chosen: {choice['n']} terms (the fewest that pass)\n" + fmt(choice["rows"]))
    if not a.write:
        print("not written (no --write)")
        return
    terms, weights = choice["terms"], np.array(choice["w"])
    weights[weights <= 1e-6] = 0.0
    weights /= weights.sum(axis=1, keepdims=True)
    knobs = table_knobs(terms, weights)
    for st, sv in Q56_STARS.items():  # the written table through the model itself, against the emulator
        for g in ("adiabats", "held_y2", "held_y3"):
            direct = q56_run(cols[g], sv, knobs)
            emu = np.einsum("i,icx->cx", shares[st] @ weights, np.array([single(t, cols[g]) for t in terms]))
            print(f"emulator check, new table, {st}, {g}: max |direct - emulated| "
                  f"{np.abs((direct - emu) * groups[g]['s0']).max():.2e} W m-2")
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")
    r7 = lambda x: float(f"{x:.7g}")  # noqa: E731
    fx = {"groups": {g: [{k: (list(map(r7, c[k])) if isinstance(c[k], list) else c[k]) for k in keep}
                         for c in cols[g]] for g in ("adiabats", "held_y2", "held_y3")},
          "stars": [{"name": st, "t_eff": 5772.0 if sv == "tsis" else float(sv), "tsis": sv == "tsis",
                     "refs": {g: [list(map(r7, x)) for x in (refs[st][g] * groups[g]["s0"]).tolist()]
                              for g in ("adiabats", "held_y2", "held_y3")}} for st, sv in Q56_STARS.items()],
          "red_limits": [{"star": k[0], "range": k[1], "rms": list(map(r7, v))} for k, v in limits.items()],
          "sun_rms": SUN_RMS, "sun_mean": SUN_MEAN}
    FIXTURE.write_text(json.dumps(fx, separators=(",", ":")))
    lines = ["//! Fitted table of `sw_form = \"star_bands\"` (`star_bands.rs`), written by",
             "//! `tools/fit_sw_star_bands.py q56 fit2` (2026-12-17, question 56, second decision): RRTMG_SW per band",
             "//! on the 108 moist adiabats (T_s 250-330 K) and 150 real clear columns of an Earth run, residuals in",
             "//! W m-2; a radiation fit (docs/tuning.md). Do not edit by hand.", "",
             "/// [albedo band, Rayleigh tau at p0, k_wv [m2 kg-1], dry tau at p0] per term.",
             f"pub const TERMS: [[f64; 4]; {len(terms)}] = ["]
    lines += [f"    [{float(t[0])!r}, {float(t[1])!r}, {float(t[2])!r}, {float(t[3])!r}]," for t in terms]
    lines += ["];", "", "/// Weights per RRTMG band (`star_bands::RRTMG_BANDS` order) over the terms; rows sum to 1.",
              f"pub const WEIGHTS: [[f64; {len(terms)}]; 14] = ["]
    lines += ["    [" + ", ".join(repr(float(x)) for x in w) + "]," for w in weights.tolist()]
    lines += ["];", ""]
    TABLE.write_text("\n".join(lines))
    subprocess.run(["rustfmt", "--edition", "2021", str(TABLE)], check=True)
    print(f"wrote {TABLE.relative_to(ROOT)} and {FIXTURE.relative_to(ROOT)}")


def q56_main(argv):
    ap = argparse.ArgumentParser(prog="fit_sw_star_bands.py q56")
    ap.add_argument("what", choices=["columns", "fit", "columns2", "fit2"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(ROOT / "out/q39b/hot/per_band.npy"))
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    {"columns": q56_columns, "fit": q56_fit, "columns2": q56_columns2, "fit2": q56_fit2}[a.what](a)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "q56":
        q56_main(sys.argv[2:])
    else:
        main()
