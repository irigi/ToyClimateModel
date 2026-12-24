"""Rehearsal of the whole `judge` of lw_judge.py on practice columns, in a temporary folder: does it start, finish, write its file once and refuse a second run?

    .rrtmg/bin/python tools/lw_judge_rehearsal.py [CONSTANTS.json]

`earth` = the 40 `fit` columns with all variants; `held` = the same ones, their 1, 3 and 10 % CO2 variants copied from 3200 ppm (the 10 % numbers mean nothing).
The real `held` and `earth` are not opened. Its verdict is not a verdict on the repair."""
import json, pathlib, shutil, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lw_fewband import constants
from lw_judge import needed, sha

root = pathlib.Path(__file__).resolve().parent.parent
d, src = pathlib.Path(tempfile.mkdtemp()), root / "out/lwfix/ref/fitfull"
z = np.load(root / "out/lwfix/columns/fit.npz")
ks = sorted(int(f.stem) for f in src.glob("*.npz"))
for s in ("held", "earth"):
    np.savez(d / f"{s}.npz", **{a: z[a][ks] for a in z.files})
    (d / "ref" / s).mkdir(parents=True)
    for i, k in enumerate(ks):
        with np.load(src / f"{k}.npz") as f:
            x = {a: f[a] for a in f.files}
        if s == "held":
            x |= {f"c{c}_{a}": x[f"c3200_{a}"] for c in (10000, 30000, 100000) for a in ("iso", "lev")}
        np.savez(d / "ref" / s / f"{i}.npz", **x)
shutil.copy(root / "out/lwfix/columns/limit.npz", d)
shutil.copytree(root / "out/lwfix/ref/limit", d / "ref/limit")
fr = dict(constants=sys.argv[1] if len(sys.argv) > 1 else "tools/lw_fewband_round3.json", columns=str(d), ref=str(d / "ref"), verdict=str(d / "verdict.txt"), first=["REHEARSAL, no verdict"], files={})
fr["files"] = {f: sha(root / f) for f in [*needed(fr), "tools/" + constants(root / fr["constants"])[1]]}
(d / "freeze.json").write_text(json.dumps(fr))
run = lambda: subprocess.run([sys.executable, str(root / "tools/lw_judge.py"), "judge", str(d / "freeze.json")], capture_output=True, text=True)
a = run()
assert a.returncode == 0 and (d / "verdict.txt").read_text() == a.stdout, a.stderr[-3000:]
(root / "out/lwfix/rehearsal_full.txt").write_text(a.stdout)  # every row, for tools/lw_judge_same_numbers.py
b = run()
assert b.returncode != 0 and "done once" in b.stderr and b.stdout == ""
# a crash after the start must leave its cause and refuse a silent restart: `run` is made to fail
fr["verdict"] = str(d / "broken.txt")
(d / "freeze2.json").write_text(json.dumps(fr))
code = f"import sys; sys.path.insert(0, {str(root / 'tools')!r}); import lw_judge as j; j.run = lambda *a: 1 / 0; j.loaded_unlisted = lambda: []; j.judge({str(d / 'freeze2.json')!r})"
b = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
assert b.returncode != 0 and b.stdout == "" and (d / "broken.txt").read_text().startswith("BROKE OFF") and "ZeroDivisionError" in (d / "broken.txt").read_text(), b.stderr[-2000:]
print("REHEARSAL ON PRACTICE COLUMNS, NOT THE JUDGING\n" + a.stdout[:6000] + "\n...\nrehearsal: finished, file written once, second run refused, a crash leaves its cause")
