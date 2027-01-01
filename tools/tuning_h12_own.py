#!/usr/bin/env python3
"""Second look at the 12 h smoothing with TODAY'S constants, T42 only (question 457 as changed on 2027-01-01; docs/plans/earth-tuning-12h-own.md).

    /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python tools/tuning_h12_own.py      # makes the set out/tuning/h12own; starts nothing, overwrites nothing
    TUNING_SET=h12own bash cases/bench/tuning/run.sh start                                  # only on the coordinator's word

The start state is the converted one of tools/tuning_h12.py, checked again here. The set for x787 (out/tuning/h12) is not touched.
"""
import json
import os
import sys

import tuning_h12 as h
import tuning_rounds as tr
import tuning_start as ts


def lanes():
    tr.finished(tr.START / "t42_12h", (14, 15, 16))
    if json.loads((tr.out("more") / "lanes.json").read_text())["start_more"]["knobs"] is not None:
        raise SystemExit("start_more did not run with today's constants")
    return {"h12own_t42": tr.lane(h.C42, h.NEW, 16, 4, True, 4, None)}


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit(__doc__)
    os.chdir(ts.ROOT)
    h.check(h.SRC, h.NEW, h.C42[2])
    tr.plan("h12own", lanes)
    with open(tr.out("h12own") / "run.sha256", "a") as f:
        for p in (f"cases/bench/tuning/{h.C42[0]}.toml", "tools/tuning_h12.py", "tools/tuning_h12_own.py"):
            f.write(f"{ts.sha(ts.ROOT / p)}  {p}\n")
