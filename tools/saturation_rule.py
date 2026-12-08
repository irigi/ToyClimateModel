"""Step 2b of the owner decision of 2026-12-08: how much of the model's moisture excess a published
ice or mixed-phase saturation rule would remove at the model's own temperatures. Offline, fixed
state, diagnosis only.

    .venv/bin/python -I tools/saturation_rule.py out/<run> --out <json> [--years 2 3]

Every scheme of the model uses one saturation curve: Thatcher & Jablonowski (2016) eq. 1 over liquid
with a fixed L = 2.5e6 J/kg (crates/toyclim-core/src/physics/condensation.rs). Alternatives (IFS
Cy41r2 Part IV eqs. 7.4-7.6, 7.90; Tetens with Buck 1981 constants over water, Alduchov & Eskridge
1996 over ice; mixed phase α = ((T − 250.16)/23)² between 250.16 and 273.16 K):
- `water`: Tetens over water at all temperatures (isolates the fixed-L curve);
- `mixed`: the IFS mixed phase (the rule of ERA5's relative humidity);
- `ice`: ice below 273.16 K (the rule of NCEP R2 q in step 1b of 2026-12-07).

Two bounds for each rule, on every snapshot column (all model levels):
- `cap`: q is cut to the new q_sat where it exceeds it (only supersaturation relative to the new
  curve is removed; the lower bound);
- `rh`: q is scaled by q_sat,new / q_sat,model (the column keeps its relative humidity with respect
  to the curve its schemes relax to, e.g. the SBM reference profile rh_ref·q_sat; the upper bound).
Reported: the precipitable water (whole column) change, global and by band, against the model's
excess over ERA5 total column water vapour (tools/era5_wb2.py) in the same band.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402
from humidity_bias import ERA5, EPS_IFS, T0, es_tetens, qsat_ifs, qsat_model  # noqa: E402

G = 9.80665


def qsat_ice(t, p):
    """Ice Tetens below 273.16 K, water above (IFS eq. 7.5 constants), q_s by eq. 7.4."""
    es = np.minimum(np.where(t < T0, es_tetens(t, True), es_tetens(t, False)), 0.5 * p)
    return EPS_IFS * es / (p - (1.0 - EPS_IFS) * es)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--years", type=int, nargs=2)
    a = ap.parse_args()
    run = ra.Run(a.run)
    steps = run.steps
    if a.years:
        lo, hi = (a.years[0] - 1) * ra.YEAR - 1.0, a.years[1] * ra.YEAR + 1.0
        steps = [s for s in steps if lo <= s * run.dt <= hi]
    sig = 0.5 * (run.half[1:] + run.half[:-1])
    dsig = np.diff(run.half)
    rules = {"water": lambda t, p: qsat_ifs(t, p, "water"), "mixed": lambda t, p: qsat_ifs(t, p, "mixed"),
             "ice": qsat_ice}
    nlat = len(run.lat)
    pw0 = np.zeros(nlat)
    d = {f"{r}_{b}": np.zeros(nlat) for r in rules for b in ("cap", "rh")}
    rh_model_gt1 = 0.0
    for s in steps:
        t = run.f("t", s).astype(float)
        q = np.maximum(run.f("q", s).astype(float), 0.0)
        ps = run.f("ps", s).astype(float)
        p = sig[:, None, None] * ps[None]
        dp = dsig[:, None, None] * ps[None]
        qm = qsat_model(t, p)
        rh_model_gt1 += float((q > qm).mean())
        col = lambda x: (x * dp).sum(0).mean(-1) / G  # noqa: E731  zonal-mean column [kg m-2]
        pw0 += col(q)
        for r, f in rules.items():
            qn = f(t, p)
            d[f"{r}_cap"] += col(np.minimum(q, qn) - q)
            d[f"{r}_rh"] += col(q * qn / qm - q)
    n = len(steps)
    pw0 /= n
    for k in d:
        d[k] /= n
    e5 = np.load(ERA5)
    la5 = e5["lat"].astype(float)
    tcwv = e5["tcwv"].mean(0).mean(-1)  # zonal annual mean, S->N
    era = np.interp(run.lat, la5, tcwv)
    w = run.w
    res = {"run": str(a.run), "snapshots": n, "bands": {}}
    for bname, lo, hi in [("global", -91, 91)] + ra.BANDS:
        sel = (run.lat >= lo) & (run.lat < hi)
        m = lambda x: float((x * w)[sel].sum() / w[sel].sum())  # noqa: E731
        res["bands"][bname] = {"pw_model": m(pw0), "pw_era5": m(era), "excess": m(pw0 - era),
                               **{k: m(v) for k, v in d.items()}}
    res["fraction_points_supersaturated_model_curve"] = rh_model_gt1 / n
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))
    print(f"{a.run}: {n} snapshots; PW [kg m-2] and its change under each rule (cap / rh bound)")
    print("band | model | ERA5 | excess | " + " | ".join(d))
    for b, v in res["bands"].items():
        print(f"{b} | {v['pw_model']:.2f} | {v['pw_era5']:.2f} | {v['excess']:+.2f} | "
              + " | ".join(f"{v[k]:+.2f}" for k in d))


if __name__ == "__main__":
    main()
