#!/usr/bin/env python3
"""Tests of tools/veg_steps.py with a stand-in for the model (no model run, no data): python -I tools/test_veg_steps.py"""
import hashlib
import json
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import time
import tomllib

os.environ["VEG_STEPS_NAP"] = "0.05"
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import veg_steps as vs  # noqa: E402
from veg_fixed_climate import equilibrium  # noqa: E402

# The stand-in: 4 x 8 points; year k of the plants' climate has rain 300 + 100 (-1)^k; writes what the tool reads.
FAKE = r'''#!/usr/bin/env python3
import json, os, pathlib, sys, time, tomllib
import numpy as np
sys.path.insert(0, "@ROOT@/tools")
from veg_fixed_climate import equilibrium
a = sys.argv
get = lambda k: a[a.index(k) + 1] if k in a else None
c = tomllib.load(open(get("--config"), "rb")); out = pathlib.Path(get("--out")); v = c["vegetation"]
time.sleep(float(os.environ.get("FAKE_SLEEP", 0)))
if os.environ.get("FAKE_FAIL") == out.name:
    print("non-finite state at step 45 (t = 0.6 d)"); sys.exit(3)
day = float(c["length"][:-3]); year = round(day / 365.25); n = 32
r = pathlib.Path(get("--restart")) if get("--restart") else None
L = lambda f, d: np.load(r / f) if r and (r / f).exists() else d
tree, veg = L("grid_veg_tree.npy", np.ones((n // 2, 2))), L("grid_veg_vegetated.npy", np.ones((n // 2, 2)))
steps, ctl = L("veg_steps.npy", np.zeros((0, 2))), L("veg_ctl.npy", np.array([[float(v["init"] == "diagnosed"), 0]]))
first = int(L("first.npy", np.array(year - 1)))
last = L("veg_last.npy", np.zeros((2 * n, 2)))
if v["coupling"] != "fixed" and (year - first) % 2 == 0:
    k = (year - first) // 2
    p = np.linspace(20, 900, n) + 100 * (-1) ** k
    cl = {"t": np.full(n, 290.0), "gdd": np.full(n, 6000.0), "p": p, "free": np.ones(n)}
    f, w = equilibrium(cl, v["tree_form"])
    tree, veg = f.reshape(-1, 2), w.reshape(-1, 2)
    last = np.stack([cl["t"], cl["gdd"], p / 365.25 / 86400, cl["free"]], 1).reshape(-1, 2)
    if ctl[0, 0]: ctl = np.zeros((1, 2))
    else: steps = np.zeros((np.ceil((steps.size // 7 + 1) * 7 / 2).astype(int), 2))
q = out / "restart"; q.mkdir(parents=True); (out / "fields").mkdir(); (out / "climatology").mkdir()
A = dict(grid_veg_tree=tree, grid_veg_vegetated=veg, veg_steps=steps, veg_ctl=ctl, veg_last=last, first=np.array(first), other=np.arange(5.0))
for m, x in A.items(): np.save(q / m, x)
json.dump({"arrays": [m for m in A if m != "first"], "scalars": {"steps": day * 144}, "config": {"dt": 600.0}}, open(q / "restart.json", "w"))
np.save(out / "fields/land_1.npy", np.array([[1.0] * 7 + [0.0]] * 4)); np.save(out / "climatology/mean_tas.npy", np.zeros(3))
json.dump({"model_day": day}, open(out / "run_health.json", "w"))
'''


def setup(d, rule):
    b = d / "model"
    b.write_text(FAKE.replace("@ROOT@", str(ROOT)).replace("#!/usr/bin/env python3", f"#!{sys.executable}"))
    b.chmod(0o755)
    s = d / "state"
    s.mkdir()
    (s / "restart.json").write_text(json.dumps({"scalars": {"steps": 16 * 365.25 * 144}, "config": {"dt": 600.0}}))
    c = ROOT / "cases/bench/tuning"
    plan = {"comment": "test", "base_t42": str(c / "start_t42_12h_10min.toml"), "base_t21": str(c / "start_t21_12h.toml"), "state_t42": str(s),
            "binary": str(b), "binary_sha256": hashlib.sha256(b.read_bytes()).hexdigest(), "out": str(d / "out"), "tree_form_earth": "brovkin1997",
            "threads": 1, "score_years": 3, "worlds": {"testworld": "worlds/testworld.npy"}, "rule": rule}
    (d / "plan.json").write_text(json.dumps(plan))
    return d / "plan.json"


def run(plan, job, **env):
    r = subprocess.run([sys.executable, ROOT / "tools/veg_steps.py", "run", plan, job], capture_output=True, text=True, env={**os.environ, **env})
    assert "Traceback" not in r.stderr, r.stderr
    return r.returncode, r.stdout


def test_cases(d):
    plan = vs.read_plan(setup(d, {"name": "last", "jumps": 2}))
    base = {k: tomllib.loads(plan[k].read_text()) for k in ("base_t42", "base_t21")}
    for job in vs.jobs(plan):
        c, b = tomllib.loads(vs.make_case(plan, job, 5844.0, 6209.25)), dict(base["base_t21" if "_" in job else "base_t42"])
        changed = {k for k in set(c) | set(b) if c.get(k) != b.get(k)}
        want = {"weather", "length", "climatology", "output_fields", "vegetation"} | ({"surface"} if "_" in job else set())
        assert changed == want, (job, changed)
        assert c["climatology"]["start"] == "5844day" and c["length"] == "6209.25day"
        if "_" in job:
            assert c["surface"]["ocean"]["model"] == "slab" and c["surface"]["land"] == b["surface"]["land"]
            assert c["vegetation"]["tree_form"] == "gdd_a11" and c["vegetation"]["init"] == job.split("_")[1]
    # the plan of the repository is open, and says so
    try:
        vs.read_plan(ROOT / "cases/bench/pv/steps8to10.plan.json")
    except vs.Stop as e:
        assert e.code == 7 and "still open" in str(e) and "rule" in str(e)
    else:
        raise AssertionError("the open plan was accepted")


def test_last(d):
    plan = setup(d, {"name": "last", "jumps": 2})
    assert run(plan, "score")[0] == 7  # not before the map
    rc, out = run(plan, "map")
    assert rc == 0, out
    o = d / "out/map"
    r = json.loads((o / "result.json").read_text())
    # state at year 16; bare to year 18, jumps at the end of years 20 and 22
    assert r["end"] == "done" and r["year"] == 22 and r["jumps"] == 2 and r["restart"] == str(o / "y022/restart"), r
    assert not list(o.glob("*/restart_mean")) and len(list(o.glob("y*.done"))) == 6
    assert (np.load(o / "cover.npy")[0].ravel()[:7] == np.load(o / "y022/restart/grid_veg_tree.npy").ravel()[:7]).all()
    rc, out = run(plan, "score")
    assert rc == 0 and len(list((d / "out/score").glob("y*.done"))) == 3, out
    a, b = (np.load(p / "restart/grid_veg_vegetated.npy") for p in (o / "y022", d / "out/score/y025"))
    assert (a == b).all()  # held
    p = json.loads(plan.read_text())
    p["threads"] = 2
    plan.write_text(json.dumps(p))
    assert run(plan, "map")[0] == 7  # another plan than at the first start


def test_mean(d):
    plan = setup(d, {"name": "mean", "skip": 1, "min_years": 8, "last_change": 0.2, "halves": 1e-9, "max_jumps": 9})
    rc, out = run(plan, "testworld_forest")
    assert rc == 0, out
    o = d / "out/testworld_forest"
    r = json.loads((o / "result.json").read_text())
    # jumps 2 to 5 give 8 years; the climates swing with period 2, so the halves are equal; cold start at year 0
    assert r["end"] == "done" and r["jumps"] == 5 and r["year"] == 10 and r["years_in_mean"] == 8 and r["halves"]["mean"] == 0, r
    n, land = 32, np.array([[1.0] * 7 + [0.0]] * 4)
    f, v = equilibrium({"t": np.full(n, 290.0), "gdd": np.full(n, 6000.0), "p": np.linspace(20, 900, n), "free": np.ones(n)}, "gdd_a11")
    got = [np.load(o / f"y010/restart_mean/grid_veg_{x}.npy").ravel() for x in ("tree", "vegetated")]
    for g, w in zip(got, (f, v)):
        assert abs(g - np.where(land.ravel() > 0, w, 0)).max() < 1e-12
    # nothing else in the restart changes, and the next year starts from the changed copy
    for x in ("other", "veg_last", "veg_steps", "veg_ctl"):
        assert (o / f"y010/restart/{x}.npy").read_bytes() == (o / f"y010/restart_mean/{x}.npy").read_bytes()
    assert (np.load(o / "y009/restart/grid_veg_tree.npy") == np.load(o / "y008/restart_mean/grid_veg_tree.npy")).all()
    # a rule that can't be met ends as not settled
    p = json.loads(plan.read_text())
    p["rule"]["last_change"], p["rule"]["max_jumps"], p["out"] = 0.0, 4, str(d / "out2")
    plan.write_text(json.dumps(p))
    rc, out = run(plan, "testworld_desert")
    assert rc == 0 and json.loads((d / "out2/testworld_desert/result.json").read_text())["end"] == "not settled", out


def test_stops(d):
    plan = setup(d, {"name": "last", "jumps": 1})
    # a stop in the middle, then the same command goes on; the lost attempt stays and counts
    q = subprocess.Popen([sys.executable, ROOT / "tools/veg_steps.py", "run", plan, "forest"], stdout=subprocess.PIPE, text=True,
                         env={**os.environ, "FAKE_SLEEP": "2"})
    o = d / "out/forest"
    while not (o / "y017.done").exists():
        time.sleep(0.05)
    assert run(plan, "forest")[0] == 8  # at work already
    time.sleep(0.8)
    q.send_signal(signal.SIGTERM)
    out = q.communicate()[0]
    assert q.returncode == 13 and "y018" in out and not (o / "y018.done").exists(), out
    (o / "y018").mkdir(exist_ok=True)
    rc, out = run(plan, "forest")
    assert rc == 0 and "y017: start" not in out and len(list(o.glob("y018.*.seconds"))) == 2 and list(o.glob("y018.unfinished_*")), out
    # the model's own stop is a result and is not tried again
    rc, out = run(plan, "desert", FAKE_FAIL="y018")
    assert rc == 1 and "STOPPED ITSELF" in out, out
    rc, out = run(plan, "desert")
    assert rc == 1 and "not tried again" in out, out
    # the 24 h
    o = d / "out/testworld_forest"
    o.mkdir(parents=True)
    (o / "y000.1.seconds").write_text("86400")
    assert run(plan, "testworld_forest")[0] == 14
    (o / "owner_said_go_on").touch()
    assert run(plan, "testworld_forest")[0] == 0


if __name__ == "__main__":
    for t in (test_cases, test_last, test_mean, test_stops):
        with tempfile.TemporaryDirectory() as d:
            t(pathlib.Path(d))
        print(t.__name__, "OK")
