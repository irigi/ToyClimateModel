#!/usr/bin/env python3
"""The two labelled start states of the long T42 Earth test (docs/plans/earth-smoothing-t21.md, section 7): one state, two settings records.

    python tools/earth_smoothing_long_start.py make SOURCE OUT      SOURCE: the gate's restart (day 2191.5, step 15 min); OUT/2p4h, OUT/12h
    python tools/earth_smoothing_long_start.py check SOURCE OUT

The model refuses a restart whose settings record names another step or smoothing (`check_restart_numerics`), and it reckons its time as
steps x dt. So: steps x 15/10; the older of the two saved states of the leapfrog is put 10 min back instead of 15, on the straight line
between the two, as in tools/restart_regrid.py; the record gets dt, conserve_energy and the smoothing time. Everything else is copied.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

DT, TAU = 600.0, {"2p4h": 8640.0, "12h": 43200.0}


def older(a, name, r):
    """The older level at r times its distance from the newer one."""
    new, old = (np.load(a / f"{n}.npy") for n in (name.replace("prev_", "curr_"), name))
    return new + r * (old - new)


def record(src, tau):
    j = json.loads((src / "restart.json").read_text())
    r = DT / j["config"]["dt"]
    steps = j["scalars"]["steps"] / r
    if steps != round(steps) or "conserve_energy" in j["config"]["diffusion"]:
        raise SystemExit("not the restart of the plan")
    j["scalars"]["steps"], j["config"]["dt"] = steps, DT
    j["config"]["diffusion"] |= {"conserve_energy": True, "tau": tau}
    return j, r


def make(src, out):
    for arm, tau in TAU.items():
        d = out / arm
        d.mkdir(parents=True)  # refuses an existing one
        j, r = record(src, tau)
        for n in j["arrays"]:
            if n.startswith("prev_"):
                np.save(d / f"{n}.npy", older(src, n, r))
            else:
                shutil.copy(src / f"{n}.npy", d)
        (d / "restart.json").write_text(json.dumps(j, indent=2))
        (d / "TEST_ONLY.txt").write_text(f"Start of the long T42 Earth test ({arm}), docs/plans/earth-smoothing-t21.md, section 7. No other run may start from it.\n"
                                         "Made from the gate's restart (out/q56/t42_gate_x81, day 2191.5) by tools/earth_smoothing_long_start.py: step 15 -> 10 min, steps x 1.5,\n"
                                         f"older time level moved to 10 min back; conserve_energy = true, smoothing time {tau:.0f} s in the record.\n")


def check(src, out):
    h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    for arm, tau in TAU.items():
        d = out / arm
        j, r = record(src, tau)
        if json.loads((d / "restart.json").read_text()) != j or {p.stem for p in d.glob("*.npy")} != set(j["arrays"]):
            raise SystemExit(f"{arm}: the record or the list of arrays differs")
        for n in j["arrays"]:
            ok = np.array_equal(np.load(d / f"{n}.npy"), older(src, n, r)) if n.startswith("prev_") else h(d / f"{n}.npy") == h(src / f"{n}.npy")
            if not ok:
                raise SystemExit(f"{arm}: {n} differs")
        print(f"{arm}: {len(j['arrays'])} arrays as planned, day {j['scalars']['steps'] * DT / 86400}")
    if any(h(p) != h(out / "12h" / p.name) for p in (out / "2p4h").glob("*.npy")):
        raise SystemExit("the two start states differ")
    print("the arrays of both starts are the same bytes")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("make", "check"):
        raise SystemExit(__doc__)
    s, o = map(Path, sys.argv[2:])
    if sys.argv[1] == "make":
        make(s, o)
    check(s, o)
