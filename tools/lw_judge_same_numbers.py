"""Do the judging tool and the gate give the same numbers on the practice columns? (docs/plans/lw-dry-repair.md, 10.20; after lw_judge_rehearsal.py)

    .rrtmg/bin/python tools/lw_judge_same_numbers.py CONSTANTS.json

1. The rows printed by the rehearsal of `judge` (40 columns with all variants, once as `held` and once as `earth`) against the gate's rows on the 40 columns: to the printed digits.
2. `load` and `run` of the judging tool on all 104 columns (variants a column does not have: NaN) against the gate's rows on 104 columns, part 4 by vapour group included: to 1e-12.
Opens nothing of `held` or `earth`."""
import json, pathlib, re, sys, tempfile
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lw_judge as j
from lw_fewband import NAMES, constants
from lw_vapour_class import plain

root, path = pathlib.Path(__file__).resolve().parent.parent, sys.argv[1]
gate = json.load(open(pathlib.Path(path).with_suffix(".gate.json")))["rows"]
bad, n = [], [0, 0]
# 1. the rehearsal
part, shown = "", {}
for x in (root / "out/lwfix/rehearsal_full.txt").read_text().splitlines():
    if x.startswith("--- "):
        part = x[4:]
    elif m := re.match(r"  (.{74}) n +(\d+) +([-+][\d.]+|[-+]?nan)  limit", x):
        shown.setdefault((part, plain(m[1].strip())), m[3])
for block, p, name, value, *_ in gate:
    if block == "G3, 40 columns":
        k = plain(name)
        k = k.replace("fit columns:", "earth columns:") if k.startswith("fit columns:") else re.sub("^fit ", "earth ", k)
        got = shown.get((p, k))
        n[0] += 1
        if got is None or got != "%+.3f" % value:
            bad.append(f"rehearsal: {p} | {k}: {got}, gate {value:+.3f}")
# 2. all 104 columns through the judging tool's own load and run
c, strengths = constants(path)
d = pathlib.Path(tempfile.mkdtemp())
for k in range(104):
    np.savez(d / f"{k}.npz", **{a: v for s in ("fit", "fitfull") if (f := root / f"out/lwfix/ref/{s}/{k}.npz").exists() for a, v in np.load(f).items()})
z, R = j.load(root / "out/lwfix/columns/fit.npz", d, "fit")
R.setdefault("c10000_lev", np.full_like(R["c10000_iso"], np.nan))  # the practice columns have no second reading at 1 % CO2 (only a block outside the range)
rows = {(r["part"], plain(r["name"])): r["value"] for r in j.run(j.New(dict(zip(NAMES, c)), strengths), j.Today(), z, R).r}
for block, p, name, value, *_ in gate:
    if block == "G3 part 1" or block.startswith("G1 "):
        g = block[3:]
        q = p if block == "G3 part 1" else "4 cooling above 50 hPa [owner]" if g == "all" else f"G part 4, vapour above 50 hPa {g} mg/kg"
        got = rows.get((q, plain(name)))
        n[1] += 1
        if got is None or not abs(got - value) <= 1e-12:
            bad.append(f"104 columns: {q} | {plain(name)}: {got}, gate {value}")
assert n[0] > 30 and n[1] == 54, n
print("\n".join(bad) if bad else f"same numbers: {n[0]} rows of the rehearsal to the printed digits, {n[1]} rows on 104 columns to 1e-12")
sys.exit(bool(bad))
