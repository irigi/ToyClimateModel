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
        cur = run(cols, t_model, {})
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


if __name__ == "__main__":
    main()
