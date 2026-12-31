#!/usr/bin/env python3
"""The runs of the Earth tuning after its start run: candidates of rounds 1 and 2, then the three more years of winner and start with the
winner's T21 Earth (docs/plans/earth-tuning.md, sections 5 and 6, branch tuning-plan). Smoothing 2.4 h on both grids (question 441).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_rounds.py plan r1 SCREEN.json [question-452]   # one lane for each pick of the screen
    $P tools/tuning_rounds.py plan r2 SCREEN.json    # the same for round 2 (at most two)
    $P tools/tuning_rounds.py plan more LANE SCORE.json          # winner (a lane of r1 or r2) and start: 3 more years, winner at T21
    $P tools/tuning_rounds.py misses LEFT_OUT YEAR1 YEAR2 SCORE.json   # printed only: how far a T42 run is from two limits
    TUNING_SET=r1 bash cases/bench/tuning/run.sh start            # then; also status, stop

Before a round `plan` has tools/tuning_limits.py judge the start run's three years; without "HOLDS" there is no round.
Its two limits corrected by the owner on 31 December: docs/plans/earth-tuning-amendment-c.md.
`plan` writes out/tuning/SET/{lanes.json, run.sha256}, copies the program and the restarts and makes every case once; it starts nothing and
never overwrites. The run script asks this tool for `lanes`, `case` and `after` with TUNING_SET in the environment; `after` also checks the
constants the model says it used. All restarts are only read. A case differs from the start run's in the five constants and the dates alone.
Threads: at most 9 for a set (12 on the machine, 3 are left to the other lines).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib

import tuning_start as ts

ROOT = ts.ROOT
START = ROOT.parent / "tcm-wt-screen/out/tuning/start"
SCREEN = "dc58f41581d8df28859f383b9731c2e6450cf01b5f0c783fb4f2d49e9d6e6526"  # the frozen program of the screen
SEED, THREADS = 20261230, 9
TURNED = ("rh_crit_upper", "water_ratio", "water_max", "lts_intercept", "r_liquid")
HOLDS = "2.4 h WITH A STEP OF 15 min AT T42: HOLDS"
Q452 = "question-452"  # the one named exception: third lane of round 1, x787 in place of x104; for this screen alone
Q452_TEXT = ("question 452, decided by the advisor on 31 December 2026, after the screen's numbers and before any run's, for round 1 only: "
             "the third lane is x787, the third lowest J, in place of x104, the set nearest today's constants")
Q452_PICKS, Q452_OUT, Q452_IN = ["x706", "x596", "x104"], "x104", "x787"
T42, T21 = ("start_t42_2p4h_15min", 8640.0, 900.0), ("start_t21_2p4h", 8640.0, 1200.0)


def out(name):
    return ROOT / "out/tuning" / name


def lane(kind, src, last, n, left_out, threads, knobs):
    return {"case": kind[0], "tau": kind[1], "dt": kind[2], "restart": str(src), "last": last, "years": [last + 1, last + n], "left_out": left_out,
            "threads": threads, "knobs": knobs}


def lanes(name):
    """The lanes of a set; tells tuning_start.py about them."""
    if not (out(name) / "lanes.json").is_file():
        raise SystemExit(f"no plan in {out(name)}")
    d = json.loads((out(name) / "lanes.json").read_text())
    ts.O = out(name)
    ts.LANES = {k: (v["case"], pathlib.Path(v["restart"]), v["last"], v["tau"], v["dt"], True) for k, v in d.items()}
    return d


def finished(folder, years):
    """Stops unless the run script marked every one of these years as whole."""
    for y in years:
        f = pathlib.Path(folder) / f"y{y}.done"
        if not f.is_file() or f.read_text().strip() != "0":
            raise SystemExit(f"{f}: year {y} is not finished, or not as planned")


def limits(folder, years, score):
    """The verdict of tools/tuning_limits.py, asked of the tool itself: a saved text does not say of which run it is."""
    y = [str(pathlib.Path(folder) / f"y{i}") for i in years]
    r = subprocess.run([sys.executable, "tools/tuning_limits.py", "t42", *y, "--score", str(pathlib.Path(score).resolve())], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout, r.stderr, sep="", end="")
    if r.returncode not in (0, 3):
        raise SystemExit(f"THE LIMITS COULD NOT BE READ (code {r.returncode}): no verdict of any kind; see the message above")
    text = r.stdout.rstrip().splitlines()
    return r.returncode == 0 and text[-1:] == [HOLDS]


def exception(s):
    """The picks with x787 for x104. Refused for any other picks, and unless x787 is allowed, next in J and 0.05 apart from the two others."""
    import tuning_screen as sc
    if [n for n, _ in s["picks"]] != Q452_PICKS:
        raise SystemExit(f"question 452 is about the picks {Q452_PICKS}, not {s['picks']}")
    by = {e["name"]: e for e in s["sets"]}
    kept, new = [by[n] for n in Q452_PICKS if n != Q452_OUT], by[Q452_IN]
    print(f"{Q452_IN} from " + ", ".join(f"{e['name']}: {sc.apart(new, e):.3f} of a range" for e in kept) + f" (at least {sc.GAP})")
    first = min((e for e in s["sets"][17:] if e["allowed"] and all(sc.apart(e, k) >= sc.GAP for k in kept)), key=lambda e: e["J"])
    if first["name"] != Q452_IN or first["J"] >= by["own"]["J"]:
        raise SystemExit(f"{Q452_IN} is not the next lowest allowed J at that distance: {first['name']}")
    return [[Q452_IN, Q452_TEXT] if n == Q452_OUT else [n, why] for n, why in s["picks"]]


def candidates(name, screen, word=None):
    """{lane: ...} of the screen's picks. Refused unless the start run holds its limits and the screen is the one of the plan."""
    s = json.loads(pathlib.Path(screen).read_text())
    first = json.loads((START / "start_2p4h.json").read_text())["run"]
    if s["exe_sha256"] != SCREEN or s["seed"] != SEED or len(s["sets"]) != 1041 or len(s["steps"]) != 37:
        raise SystemExit(f"{screen} is not the screen of the plan")
    if (s["run"], s["start"]) != (first, None) if name == "r1" else s["start"] != first:
        raise SystemExit(f"{screen} screened {s['run']} against {s['start']}, not the start run {first}")
    if word is not None:
        if (name, word) != ("r1", Q452):
            raise SystemExit(f"{word!r}: the only exception is {Q452}, for round 1")
        s["picks"] = exception(s)
    old = {}
    if name == "r2":
        old = {k: v["knobs"] for k, v in json.loads((out("r1") / "lanes.json").read_text()).items()}
        of = json.loads((pathlib.Path(s["run"]) / "meta.json").read_text()).get("joined_from")
        if of not in [[str(out("r1") / k / f"y{y}") for y in (16, 17)] for k in old]:
            raise SystemExit(f"{screen} screened {s['run']}, made of {of}: not the two read years of a candidate of round 1")
    finished(START / "t42_2p4h", (12, 13, 14))
    if not limits(START / "t42_2p4h", (12, 13, 14), START / "start_2p4h.json"):
        raise SystemExit("the start run does not hold its limits: no round")
    by = {e["name"]: e["knobs"] for e in s["sets"]}
    picks = []
    for n, _ in s["picks"][: {"r1": 3, "r2": 2}[name]]:  # cut first: no other set takes the place of one left out (question 445)
        same = [k for k, v in old.items() if v == {q: by[n][q] for q in TURNED}]
        if same:  # both rounds draw the same 1024 sets and start from the same restart: the run would only be repeated
            print(f"LEFT OUT: {n} was run already in round 1 as {same[0]}; its result there stands, no other set takes its place")
        else:
            picks.append(n)
    if not picks:
        raise SystemExit("no allowed set, or all of them were run already in round 1: stop and ask (plan, section 5)")
    held = {k: v for k, v in by["own"].items() if k not in TURNED}
    if any(by[n][k] != v for n in picks for k, v in held.items()):
        raise SystemExit("a pick changes a constant that is held")
    return {f"{name}_{n}": lane(T42, START / "t42_2p4h/y14/restart", 14, 3, True, min(4, THREADS // len(picks)), {k: by[n][k] for k in TURNED})
            | {"why": dict(s["picks"])[n]} for n in picks}


def against_start(winner, score):
    """The plan's other conditions for a winner (section 5): N1, H2, no named row lost, J better beyond chance, J without C not worse beyond it."""
    import tuning_score as sc
    a, b = (json.loads(pathlib.Path(p).read_text()) for p in (START / "start_2p4h.json", score))
    rows, lost = sc.compare(a, b)
    d = {n: (x, own, counts) for n, x, own, counts in rows}
    bad = [f"named row lost: {k}" for k in lost]
    if not b["n1"]:
        bad.append(f"N1: exact net {b['energy']['net_exact']:+.2f}")
    if abs(b["energy"]["d_sw"]) > abs(a["energy"]["d_sw"]):
        bad.append(f"H2: clouds' part of the sunlight error {b['energy']['d_sw']:+.2f}, start {a['energy']['d_sw']:+.2f}")
    x, own, counts = d["J"]
    if not (counts and x < 0):
        bad.append(f"J {x:+.2f} against the start, not better beyond chance ({own:.2f})")
    x, own, counts = d["J without C"]
    if counts and x > 0:
        bad.append(f"J without C {x:+.2f}, worse beyond chance ({own:.2f})")
    if bad:
        raise SystemExit(f"{winner} cannot be the winner: " + "; ".join(bad))
    print(f"{winner}: limits, N1, H2, J and J without C as the plan asks of a winner. Which of several such candidates wins (most P4/P5 rows, then lowest J) is read by hand")


def more(winner, score):
    """Years 4 to 6 of the start run and of the winner, and the winner's T21 Earth of 1 + 5 years. No winner: no such runs, back to the owner."""
    first = out(winner[:2])
    if winner[:3] not in ("r1_", "r2_") or not (first / winner).is_dir():
        raise SystemExit(f"{winner} is no candidate of a round; without a winner: back to the owner")
    w = json.loads((first / "lanes.json").read_text())[winner]
    finished(START / "t42_2p4h", (12, 13, 14))
    finished(first / winner, (15, 16, 17))
    finished(START / "t21_2p4h", range(13, 19))
    if not limits(first / winner, (15, 16, 17), score):
        raise SystemExit(f"{winner} does not hold the limits: it cannot be the winner")
    against_start(winner, score)
    return {"start_more": lane(T42, START / "t42_2p4h/y14/restart", 14, 3, False, 4, None),
            "win_more": lane(T42, first / winner / "y17/restart", 17, 3, False, 4, w["knobs"]),
            "win_t21": lane(T21, START / "t21_2p4h/state", 12, 6, True, 1, w["knobs"])}


def misses(paths, score):
    """Printed only, decides nothing: distance from the two corrected limits, beside the scatter between the run's years."""
    import tuning_score as sc
    s = json.loads(pathlib.Path(score).read_text())
    paths = [pathlib.Path(p).resolve() for p in paths]
    if s["pieces"] != [str(p) for p in paths[1:]]:
        raise SystemExit(f"the score is of {s['pieces']}")
    h = [json.loads((p / "run_health.json").read_text()) for p in paths]
    c, q = [x["courant_max"]["value"] for x in h], [sc.driest(p)["humidity"] for p in paths[1:]]
    say = lambda n, v, lim, by: print(f"{n}: {v:.4f}, limit {lim}: {'over' if v > lim else 'inside'} by {abs(v - lim):.4f}; by year {', '.join(f'{x:.4f}' for x in by)}, largest less smallest {max(by) - min(by):.4f}")  # noqa: E731
    say("largest horizontal Courant number in the years read", max(c[1:]), 0.8, c[1:])
    print(f"  in the left-out year {c[0]:.4f} (limit 1); steps above 0.8 by year: {[x['steps_above_warn'] for x in h]}; largest on day {[round(x['courant_max']['day'], 1) for x in h]}")
    say("humidity of the driest land on rainless days, the years read", s["driest"]["humidity"], round(sc.dry_humidity(len(q)), 4), q)
    print("information only: the verdict is that of tools/tuning_limits.py")


def case(d, name, year, file):
    """The case of one year: tuning_start.py sets the dates, here the constants; nothing else may differ."""
    v = d[name]
    ts.case(name, year, file, trial=not v["left_out"])
    f = pathlib.Path(file)
    before = tomllib.loads(f.read_text())
    if v["knobs"] is None:
        return
    t, n = re.subn(r"(?m)^\[clouds\]\n", "[clouds]\n" + "".join(f"{k} = {float(v['knobs'][k])!r}  # set {name}\n" for k in TURNED), f.read_text())
    for k in TURNED:  # the start run's own line goes
        t = re.sub(rf"(?m)^{k} = [^#\n]*\n", "", t)
    after = tomllib.loads(t)
    if n != 1 or after != before | {"clouds": before["clouds"] | {k: float(v["knobs"][k]) for k in TURNED}}:
        raise SystemExit(f"{name}: the case is not the start run's with other constants")
    f.write_text(t)


def after(d, piece, name, year):
    ts.after(piece, name, year)
    c = json.loads((pathlib.Path(piece) / "meta.json").read_text())["config"]["physics"]["clouds"]
    want = d[name]["knobs"] or {k: v for k, v in tomllib.loads((ROOT / f"cases/bench/tuning/{d[name]['case']}.toml").read_text())["clouds"].items() if k in TURNED}
    bad = [f"{k} {c.get(k)} in place of {v}" for k, v in want.items() if c.get(k) != v]
    if bad:
        raise SystemExit(f"{piece}: NOT the constants of the plan: {'; '.join(bad)}")


def plan(name, make):
    o = out(name)
    if o.exists():
        raise SystemExit(f"{o} is there already; nothing is overwritten")
    d = make()  # first, so that a refusal leaves nothing behind
    for v in d.values():
        if not (pathlib.Path(v["restart"]) / "restart.json").is_file():
            raise SystemExit(f"no restart in {v['restart']}")
    try:
        fill(name, o, d)
    except BaseException:  # also a full disk or Ctrl-C: no half-made set, which would block the next plan
        shutil.rmtree(o, ignore_errors=True)
        raise


def fill(name, o, d):
    (o / "bin").mkdir(parents=True)
    (o / "lanes.json").write_text(json.dumps(d, indent=1))
    shutil.copy2(START / "bin/toyclim_0e78bc8", o / "bin")
    lanes(name)
    sums = [q.split() for q in (ROOT / "cases/bench/tuning/run.sha256").read_text().splitlines()]
    prog = next(s for s, p in sums if p.endswith("/toyclim_0e78bc8"))
    files = {f"out/tuning/{name}/bin/toyclim_0e78bc8": prog} | {p: s for s, p in sums if not p.startswith("out/")}
    for k, v in d.items():
        (o / k).mkdir()
        ts.state(k)
        case(d, k, v["years"][0], o / k / "try.toml")
        files[f"out/tuning/{name}/{k}/state/restart.json"] = ts.sha(o / k / "state/restart.json")
        print(f"{k}: years {v['years'][0]} to {v['years'][1]}, {v['threads']} threads, " + (", ".join(f"{a} {b:.6g}" for a, b in v["knobs"].items()) if v["knobs"] else "today's constants") + (f"; {v['why']}" if "why" in v else ""))
    for p in (f"out/tuning/{name}/lanes.json", "tools/tuning_rounds.py"):
        files[p] = ts.sha(ROOT / p)
    bad = [p for p, s in files.items() if ts.sha(ROOT / p) != s]
    if bad:
        raise SystemExit(f"checksums differ: {bad}")
    (o / "run.sha256").write_text("".join(f"{s}  {p}\n" for p, s in files.items()))


if __name__ == "__main__":
    a, name = sys.argv[1:], os.environ.get("TUNING_SET", "")
    if a[:1] == ["plan"] and len(a) in (3, 4) and a[1] in ("r1", "r2"):
        plan(a[1], lambda: candidates(*a[1:]))
    elif a[:2] == ["plan", "more"] and len(a) == 4:
        plan("more", lambda: more(*a[2:]))
    elif len(a) == 5 and a[0] == "misses":
        misses(a[1:4], a[4])
    elif a == ["lanes"]:
        for k, v in lanes(name).items():
            print(k, *v["years"], v["threads"])
    elif len(a) == 4 and a[0] == "case":
        case(lanes(name), *a[1:])
    elif len(a) == 4 and a[0] == "after":
        after(lanes(name), *a[1:])
    else:
        raise SystemExit(__doc__)
