#!/usr/bin/env python3
"""Cases and start states of the start runs of the Earth tuning (docs/plans/earth-tuning.md, sections 1 and 6; branch tuning-plan).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_start.py state LANE        # copies the saved restart into out/tuning/start/LANE/state, record as the plan says; checks it
    $P tools/tuning_start.py case LANE YEAR FILE [trial]   # the case of one model year; `trial`: the first year with the hourly stream
    $P tools/tuning_start.py after PIECE LANE YEAR         # after a year: is its record the one of the plan? (used by the run script)

A lane is one run in yearly pieces (LANES). The model refuses a restart whose record names another step or smoothing. The T42 states have the
right record already and are copied as they are; the T21 states come from the T21 pair, which ran without the energy repair: their record
gets `conserve_energy = true` and nothing else. The saved restarts are only read.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
O = pathlib.Path(os.environ.get("TUNING_START", ROOT / "out/tuning/start"))
VEG, PHYS = ROOT.parent / "tcm-wt-veg/out", ROOT.parent / "tcm-wt-physfix/out"
YEAR = 365.25
# case, saved restart, last model year of that restart, smoothing time [s], step [s], energy repair in the saved record
LANES = {
    "t42_12h": ("start_t42_12h_10min", VEG / "smooth-t42/12h/y13/restart", 13, 43200.0, 600.0, True),
    "t42_2p4h": ("start_t42_2p4h_15min", PHYS / "energy_smoothing/earth/energy_on/y11/restart", 11, 8640.0, 900.0, True),
    "t21_12h": ("start_t21_12h", VEG / "smooth-t21/12h/y12/restart", 12, 43200.0, 1200.0, False),
    "t21_2p4h": ("start_t21_2p4h", VEG / "smooth-t21/2p4h/y12/restart", 12, 8640.0, 1200.0, False),
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(lane):
    """The record the state must have; stops if the saved one is not what the plan says."""
    _, src, year, tau, dt, repaired = LANES[lane]
    j = json.loads((src / "restart.json").read_text())
    d = j["config"]["diffusion"]
    if j["config"]["dt"] != dt or d["tau"] != tau or bool(d.get("conserve_energy")) != repaired or j["scalars"]["steps"] * dt != year * YEAR * 86400:
        raise SystemExit(f"{lane}: the saved record is not that of the plan: step {j['config']['dt']}, {d}, {j['scalars']['steps']} steps")
    d["conserve_energy"] = True
    return j


def state(lane):
    src, out, j = LANES[lane][1], O / lane / "state", record(lane)
    if not out.exists():
        new = out.with_name("state.new")
        shutil.rmtree(new, ignore_errors=True)
        shutil.copytree(src, new)
        if not LANES[lane][5]:
            (new / "restart.json").write_text(json.dumps(j, indent=2))
        new.rename(out)
    a, b = ({p.name: sha(p) for p in q.iterdir() if p.name != "restart.json"} for q in (src, out))
    if a != b or json.loads((out / "restart.json").read_text()) != j or {f"{n}.npy" for n in j["arrays"]} - set(b):
        raise SystemExit(f"{lane}: the copy differs from the plan")
    print(f"{lane}: {len(j['arrays'])} arrays equal to {src}; day {LANES[lane][2] * YEAR}, step {j['config']['dt']:.0f} s, smoothing {j['config']['diffusion']['tau'] / 3600:g} h, energy repair on"
          + ("" if LANES[lane][5] else " (set here)"))


def case(lane, year, out, trial=False):
    name, _, last, *_ = LANES[lane]
    year = int(year)
    if year <= last:
        raise SystemExit(f"{lane} begins with year {last + 1}")
    t = (ROOT / f"cases/bench/tuning/{name}.toml").read_text()
    t, n = re.subn(r'start = "[0-9.]+day"', f'start = "{(year - 1) * YEAR:g}day"', t)
    if n != 2:
        raise SystemExit("the case has not two windows")
    if year == last + 1 and not trial:  # the year that is left out
        t, n = re.subn(r"(?m)^weather = .*\n", "", t)
        if n != 1:
            raise SystemExit("the case has no hourly stream")
    pathlib.Path(out).write_text(f"# made by tools/tuning_start.py from cases/bench/tuning/{name}.toml: model year {year}\n{t}")


def whole(piece):
    """Are the arrays of the restart and the maps there and readable to their last byte (a power cut can leave them empty)?"""
    j = json.loads((piece / "restart/restart.json").read_text())
    for f in [piece / f"restart/{n}.npy" for n in j.get("arrays", [])] + sorted((piece / "climatology").glob("*.npy")):
        try:
            np.load(f, mmap_mode="r")
        except (OSError, ValueError, EOFError) as e:
            return f"{f.name}: {e}"
    return "whole"


def after(piece, lane, year):
    """A finished year: step, smoothing, repairs and last day as planned, files whole? Also asked before a finished year is gone on from."""
    piece = pathlib.Path(piece)
    _, _, _, tau, dt, _ = LANES[lane]
    c, h = json.loads((piece / "meta.json").read_text())["config"], json.loads((piece / "run_health.json").read_text())
    is_ = {"step": c["dt"], "smoothing": c["diffusion"]["tau"], "energy repair": c["diffusion"].get("conserve_energy"), "rain": (c["physics"].get("condensation") or {}).get("reevaporation"),
           "sea": c["physics"]["boundary_layer"].get("ocean_scalar_roughness"), "last day": h["model_day"], "restart": whole(piece)}
    want = {"step": dt, "smoothing": tau, "energy repair": True, "rain": True, "sea": "smooth", "last day": float(year) * YEAR, "restart": "whole"}
    bad = [f"{k} {is_[k]} in place of {v}" for k, v in want.items() if is_[k] != v]
    if bad:
        raise SystemExit(f"{piece}: NOT the run of the plan: {'; '.join(bad)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "state" and a[1] in LANES:
        state(a[1])
    elif len(a) in (4, 5) and a[0] == "case" and a[1] in LANES:
        case(*a[1:4], trial=a[4:] == ["trial"])
    elif len(a) == 4 and a[0] == "after" and a[2] in LANES:
        after(*a[1:])
    else:
        raise SystemExit(__doc__)
