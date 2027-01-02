#!/usr/bin/env python3
"""Ben 1, piece 12 (docs/plans/planet-tests-january-result.md, "Ben 1, one more year"): hab1_long.py as it stands, with another run, folder and length.

  python3 tools/ben1_year12.py prepare | piece N | trial | read     as in hab1_long.py; `read` takes years 3 to 12 and needs the line "ben1 year 12: open"
"""
import json
import math
import sys

import hab1_long as h
import planet_gate
import planet_round as pr

h.NAME, h.OLD, h.ALL, h.LONG = "i3_ben1", 11, 12, pr.ROOT / "out/planets_jan_ben1_y12"
LINE = "ben1 year 12: open"


def piece(n):
    """hab1_long.piece for a planet without water: its record has no water books, and must have none."""
    h.frozen()
    h.use(h.ALL)
    pr.piece(h.NAME, n)
    d = h.LONG / h.NAME / f"y{int(n):02d}"
    if h.made_by(d) != h.made_by(h.SHORT / h.NAME / f"y{h.OLD}"):
        raise SystemExit(f"{d}: run with another program or other settings than piece {h.OLD}")
    j = json.loads((d / "run_health.json").read_text())
    c, top = j["closure"], j["courant_max"]["value"]
    if any("water" in k for k in c) or not math.isfinite(top) or not abs(c["energy_atm_W_m2"]) <= 0.5:
        raise SystemExit(f"{d}: its books do not close or are not finite")
    print(f"{d.name}: whole, the plan's day, books close, Courant number {'ABOVE' if top > 0.8 else 'below'} 0.8")


def read():
    planet_gate.answers()
    h.frozen()
    if not pr.DOOR.exists() or LINE not in [x.strip() for x in pr.DOOR.read_text().splitlines()]:
        raise SystemExit(f'CLOSED until {pr.DOOR} has the line "{LINE}"')
    print("BEN 1, years 3 to 12, JUDGED by the rules of the round; read once (docs/plans/planet-tests-january-result.md)")
    h.show(h.ALL)


if __name__ == "__main__":
    a = sys.argv[1:]
    pr.self_test()
    if a == ["prepare"]:
        h.prepare()
    elif len(a) == 2 and a[0] == "piece":
        piece(a[1])
    elif a == ["trial"]:
        if (h.LONG / h.NAME / "y12").exists():
            raise SystemExit("the trial is for the time before the start")
        planet_gate.answers()
        h.show(h.OLD)
    elif a == ["read"]:
        read()
    else:
        raise SystemExit(__doc__)
