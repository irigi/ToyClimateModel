"""Test of tools/join_climatology.py (owner decision on questions 39 and 40, ruling 3): joining two
halves of one run reproduces that run's climatology.

RULE (written 2026-12-15, before the first run of this test). One T21 case (the P5 gate A at T21,
`cases/bench/p5_gate/t21_gate_a.toml`, with only its run length and its climatology start changed)
is run three times with the release binary:

- W, the whole run: days 0-60, climatology from day 0;
- H1, the first half: days 0-30, climatology from day 0;
- H2, the second half: continued from H1's restart to day 60, climatology from day 30.

H1 and H2 are joined with the tool into J. J passes if, against W:

1. the climatology sample count and the 12 monthly counts are equal;
2. every f64 sum (maps, monthly maps, zonal fields) agrees to 1e-12 of the largest |value| of that
   field (the two orders of summation differ; nothing else may);
3. every mean (maps, monthly maps cast to f32 as the model does; zonal means f64) agrees to 1e-6 of
   the largest |value| of that field (one f32 rounding of a sum that differs in its last bits),
   NaN in the same places (months without samples);
4. the station series and diagnostics.csv are byte for byte equal (restarts are bitwise, SPEC.md §6).

Set-up corrected after the first run (rule unchanged): the halves first met at day 31. A run writes a
diagnostics row at its last step, so H1 wrote one at day 31 that W, with rows every 5 days, never
writes, and rule 4 failed on that row alone (the climatology and stations passed). Segments must end
on the diagnostics interval, as the 5-year segments of the T42 run do; the split is now day 30.

Usage: .venv/bin/python -I tools/test_join_climatology.py [--threads N] [--keep DIR]
Writes its runs to a temporary directory (or DIR) and exits non-zero on a failure. About 4-8 minutes
at 4 threads.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import join_climatology  # noqa: E402

BASE = ROOT / "cases/bench/p5_gate/t21_gate_a.toml"
BIN = ROOT / "target/release/toyclim"
HALF, WHOLE = "30day", "60day"


def case_with_start(src, start, dst):
    """The base case with its climatology start replaced (only that line changes)."""
    text = src.read_text()
    new, n = re.subn(r'(?m)^(\[climatology\][^\[]*?^start = )"[^"]*"', rf'\g<1>"{start}"', text)
    if n != 1:
        raise SystemExit("could not set the climatology start of the base case")
    dst.write_text(new)


def run(case, out, length, threads, restart=None):
    cmd = [str(BIN), "run", "--config", str(case), "--out", str(out), "--length", length]
    if restart is not None:
        cmd += ["--restart", str(restart)]
    env = dict(os.environ, RAYON_NUM_THREADS=str(threads))
    with open(out.parent / f"{out.name}.log", "w") as log:
        subprocess.run(cmd, check=True, env=env, stdout=log, stderr=subprocess.STDOUT)


def compare(w, j):
    fails = []
    cw = json.loads((w / "climatology/sums.json").read_text())
    cj = json.loads((j / "climatology/sums.json").read_text())
    if cw["count"] != cj["count"] or cw["monthly_count"] != cj["monthly_count"]:
        fails.append(f"counts {cw['count']} {cw['monthly_count']} against {cj['count']} {cj['monthly_count']}")
    worst = {"sum": 0.0, "mean": 0.0}
    names = sorted(p.name for p in (w / "climatology").glob("*.npy"))
    for name in names:
        a = np.load(w / "climatology" / name).astype(np.float64)
        b = np.load(j / "climatology" / name).astype(np.float64)
        kind = "sum" if name.startswith("sums_") else "mean"
        tol = 1e-12 if kind == "sum" else 1e-6
        if a.shape != b.shape or not np.array_equal(np.isnan(a), np.isnan(b)):
            fails.append(f"{name}: shape or NaN pattern differs")
            continue
        ok = ~np.isnan(a)
        scale = np.max(np.abs(a[ok])) if ok.any() else 0.0
        err = np.max(np.abs(a[ok] - b[ok])) if ok.any() else 0.0
        rel = err / scale if scale > 0 else err
        worst[kind] = max(worst[kind], rel)
        if rel > tol:
            fails.append(f"{name}: {rel:.3e} of the largest value (limit {tol:g})")
    for p in sorted((w / "stations").iterdir()):
        if p.read_bytes() != (j / "stations" / p.name).read_bytes():
            fails.append(f"stations/{p.name} differs")
    if (w / "diagnostics.csv").read_bytes() != (j / "diagnostics.csv").read_bytes():
        fails.append("diagnostics.csv differs")
    return fails, worst, len(names), cw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--keep", type=pathlib.Path)
    a = ap.parse_args()
    if not BIN.exists():
        raise SystemExit(f"{BIN} missing: cargo build --release first")
    with tempfile.TemporaryDirectory() as tmp:
        d = a.keep or pathlib.Path(tmp)
        d.mkdir(parents=True, exist_ok=True)
        c0, c1 = d / "start0.toml", d / "start_half.toml"
        case_with_start(BASE, "0day", c0)
        case_with_start(BASE, HALF, c1)
        run(c0, d / "W", WHOLE, a.threads)
        run(c0, d / "H1", HALF, a.threads)
        run(c1, d / "H2", WHOLE, a.threads, restart=d / "H1/restart")
        runs = [d / "H1", d / "H2"]
        join_climatology.join_diagnostics(d / "J", runs)
        join_climatology.join_climatology(d / "J", runs)
        join_climatology.join_stations(d / "J", runs)
        fails, worst, n, cw = compare(d / "W", d / "J")
        print(f"compared {n} climatology files; samples {cw['count']}, monthly {cw['monthly_count']}")
        print(f"largest difference: sums {worst['sum']:.3e}, means {worst['mean']:.3e} of the field maximum")
        for f in fails:
            print("FAIL", f)
        print("PASS" if not fails else "FAIL")
        return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
