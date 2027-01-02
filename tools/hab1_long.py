#!/usr/bin/env python3
"""Hab 1 prolonged from 20 to 50 pieces (docs/plans/planet-tests-january-result.md): the checks for tools/hab1_long.sh, and the one reading.

  python3 tools/hab1_long.py prepare   frozen checksums, folder with the 20 finished pieces as links, checked copy of the last restart
  python3 tools/hab1_long.py piece N   is piece N whole, the plan's, finite, and do its books close? Prints no result
  python3 tools/hab1_long.py trial     the reader on the first 20 pieces: must give the rows of the reading of 2 January
  python3 tools/hab1_long.py read      pieces 41 to 50, once, only with the line "hab1 long: open" in the coordinator's file

Everything that reads or judges is tools/planet_round.py as it stands, with another folder and 50 pieces in place of 20.
"""
import hashlib
import json
import math
import shutil
import sys

import planet_gate
import planet_round as pr

NAME, OLD, ALL = "i3_hab1", 20, 50
SHORT = pr.ROOT / "out/planets_jan"  # the round itself: only read
LONG = pr.ROOT / "out/planets_jan_hab1_long"


def frozen():
    """Program, case, spectrum and answers are those of the frozen round."""
    want = dict(reversed(x.split("  ", 1)) for x in pr.RECORD.read_text().splitlines())
    have = {"program": pr.sha(SHORT / "bin/toyclim"), f"case {NAME}_t21": pr.sha(pr.ROOT / pr.pc.HERE / f"{NAME}_t21.toml"), "values and answers": pr.answers_sum()}
    have |= {f"spectrum {f.relative_to(pr.ROOT)}": pr.sha(f) for f in pr.spectrum(NAME)}
    if bad := [k for k, v in have.items() if want.get(k) != v]:
        raise SystemExit(f"a checksum differs from round.sha256: {', '.join(bad)}")


def sums(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir())}


def use(pieces):
    """planet_round.py with the long folder and this many pieces."""
    pr.OUT = LONG
    case = list(pr.pc.CASES[NAME])
    case[3] = pieces
    pr.pc.CASES[NAME] = tuple(case)


def prepare():
    frozen()
    run, last = LONG / NAME, SHORT / NAME / f"y{OLD:02d}"
    run.mkdir(parents=True, exist_ok=True)
    for a, b in [(LONG / "first", SHORT / "first")] + [(run / f"y{n:02d}", SHORT / NAME / f"y{n:02d}") for n in range(1, OLD + 1)]:
        if not (b / "finished").exists() and b.name != "first":
            raise SystemExit(f"{b} is not finished")
        if not a.is_symlink():
            a.symlink_to(b)
        if a.resolve() != b.resolve():
            raise SystemExit(f"{a} points elsewhere")
    if not (run / "start").exists():
        shutil.rmtree(run / "start.new", ignore_errors=True)
        shutil.copytree(last / "restart", run / "start.new")
        (run / "start.new").rename(run / "start")
    if sums(run / "start") != sums(last / "restart"):
        raise SystemExit("the copy of the restart differs")
    j = json.loads((run / "start/restart.json").read_text())
    day = j["scalars"]["steps"] * j["config"]["dt"] / 86400
    if day != OLD * 366:
        raise SystemExit(f"the restart stands on day {day}")
    print(f"ready: {len(sums(run / 'start'))} files of the restart copied and equal, day {day:g}")


def made_by(d):
    """Program version, grid and every setting a piece was run with, by its own record; only its length may differ."""
    j = json.loads((d / "meta.json").read_text())
    j.pop("run_health")
    j["config"].pop("length")
    return j


def piece(n):
    frozen()
    use(ALL)
    pr.piece(NAME, n)
    d = LONG / NAME / f"y{int(n):02d}"
    if made_by(d) != made_by(SHORT / NAME / f"y{OLD}"):
        raise SystemExit(f"{d}: run with another program or other settings than piece {OLD}")
    h = json.loads((d / "run_health.json").read_text())
    c, top = h["closure"], h["courant_max"]["value"]
    x = [c["energy_atm_W_m2"], c["water_system_mm_day"], top]
    if not all(math.isfinite(v) for v in x) or abs(x[0]) > 0.5 or abs(x[1]) > 1e-3:
        raise SystemExit(f"{d}: its books do not close or are not finite")
    print(f"{d.name}: whole, the plan's day, books close, Courant number {'ABOVE' if top > 0.8 else 'below'} 0.8")


def show(pieces):
    use(pieces)
    for n in range(OLD + 1, pieces + 1):
        if made_by(LONG / NAME / f"y{n}") != made_by(SHORT / NAME / f"y{OLD}"):
            raise SystemExit(f"NOT READ: piece {n} was run with another program or other settings")
    r = pr.Joined(LONG / NAME, pr.READ["3"], pieces)
    if r.why:
        raise SystemExit(f"NOT READ: {r.why}")
    if r.head():
        pr.item3({NAME: r})


def read():
    planet_gate.answers()
    frozen()
    if not pr.DOOR.exists() or "hab1 long: open" not in [x.strip() for x in pr.DOOR.read_text().splitlines()]:
        raise SystemExit(f'CLOSED until {pr.DOOR} has the line "hab1 long: open"')
    print("HAB 1 PROLONGED to 50 pieces, JUDGED by the rules of the round; read once (docs/plans/planet-tests-january-result.md)")
    show(ALL)


if __name__ == "__main__":
    a = sys.argv[1:]
    pr.self_test()
    if a == ["prepare"]:
        prepare()
    elif len(a) == 2 and a[0] == "piece":
        piece(a[1])
    elif a == ["trial"]:
        planet_gate.answers()
        if any((LONG / NAME / f"y{n:02d}").exists() for n in range(OLD + 1, ALL + 1)):
            raise SystemExit("the trial is for the time before the start")
        show(OLD)
    elif a == ["read"]:
        read()
    else:
        raise SystemExit(__doc__)
