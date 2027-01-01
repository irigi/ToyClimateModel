#!/usr/bin/env python3
"""The planet round of January 2027 (docs/plans/planet-tests-january.md): start states, checks for the queue, and the reading. NO VERDICT.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/planet_round.py states           labelled copies of the old end states for item 7 (question 431 A); checks them if they exist
    $P tools/planet_round.py freeze           writes cases/bench/planets_jan/round.sha256: program, cases, spectra, start states, commit
    $P tools/planet_round.py first            before the start: four steps of every fresh case with the frozen program, the water of step 2 (question 436)
    $P tools/planet_round.py read [ITEM ...]  the rows of section 4; items 2 3 4 5 6 7 9 (default all)
    $P tools/planet_round.py test             self-test
  used by tools/planet_round.sh:  queue | ready | piece NAME N | ended NAME

A run is a folder OUT/NAME with one folder yNN per piece, each with its own means; OUT is out/planets_jan or $PLANET_OUT.
Items 3 and 5 stay CLOSED (question 431 C): nothing of them is printed, by any command here, before the coordinator's file DOOR has the
line "item 3: open" (or 5). The queue learns only whether a run of item 5 has ended, not how.
Errors: 95 % from the yearly (item 1: 500-day) pieces, Student t, widened for the likeness of neighbouring pieces (thai_hab1.widen).
"""
import hashlib
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gray_bench  # noqa: E402
import ms10_paper  # noqa: E402
import obliquity_item7  # noqa: E402
import own_settling  # noqa: E402
import planet_cases as pc  # noqa: E402
import planet_gate
import planet_items  # noqa: E402
from thai_hab1 import place, summary, t975, widen  # noqa: E402

ROOT = HERE.parent
OUT = pathlib.Path(os.environ.get("PLANET_OUT", ROOT / "out/planets_jan"))
DOOR = pathlib.Path(os.environ.get("PLANET_DOOR", "/home/blue-whale/Projects/tcm-mail/planet-round-open.txt"))
RECORD = ROOT / pc.HERE / "round.sha256"
BIN = OUT / "bin/toyclim"
PHYS = ROOT.parent / "tcm-wt-physfix/out/bench"
STATES = {"i7_o00": "lin15_def_o00_t21_c4", "i7_o23p5": "lin15_def_o23p5_t21_c7", "i7_o54": "lin15_def_o54_t21_c2", "i7_o54_other": "lin15_def_o54_t21_c2", "i7_o60": "lin15_def_o60_t21_c1", "i7_o90": "lin15_def_o90_t21_c1"}
DAY = 86400.0
# The order decided on 1 January 2027 (plan, section 9). Item 1 is not in the round: it comes back with 5 m and the mixing ratio as its judged pair.
QUEUE = [("i3_hab1", 4), ("i6_s1200_355", 4), ("i6_s1200", 4), ("i3_ben1", 2), ("i5_sun", 4), ("i5_adleo", 4), ("i7_o60", 4),
         ("i7_o54", 4), ("i7_o54_other", 4), ("i7_o23p5", 4), ("i7_o90", 4), ("i9_1bar", 2), ("i9_3bar", 2), ("i7_o00", 4),
         ("i2_rot1", 2), ("i2_rot2", 2), ("i2_rot4", 4), ("i2_g16", 2), ("i2_s1000", 2), ("i2_s600", 2)]
# Only after the coordinator's own word, the line "last group: go" in the file DOOR: the queue ends before them.
LAST = [("i6_s1600", 4), ("i6_s2000", 4), ("i4_3000k", 4), ("i4_2600k", 4), ("i4_3700k", 4)]
QUEUE += LAST
SHORTEST = min(c[1] for c in pc.CASES.values())  # days, before a trial shortens the pieces
TRIAL = os.environ.get("PLANET_TRIAL") == "1" and OUT != ROOT / "out/planets_jan"  # never in the real folder
if TRIAL and "PLANET_TRIAL_DAYS" in os.environ:  # short pieces, three of each
    pc.CASES = {k: (c[0], int(os.environ["PLANET_TRIAL_DAYS"]), c[2], 3, *c[4:]) for k, c in pc.CASES.items()}
READ = {"2": 10, "3": 10, "4": 10, "5": 10, "6": 10, "7": 10, "9": 10}  # pieces of a run that are read
# question 433. THE FIRST PIECE: this many days after the start, the same number for every case. No row may read a mean with any of them in it.
FIRST = 350
# In a fresh start the books take half of a first downpour too much. The gap is fixed at step 2 and lasts; it does not grow (plan, section 8,
# corrected 2 January 2027). Only these runs of the information round are excused for it: the water closure is asked from day 1 on. And only if
# `first` has shown the cause; a judged run, a restart and items 3 and 5 (which may come to count) never are.
EXEMPT = ("i2_", "i4_", "i6_", "i9_")
# Items 2 and 9: fixed factor on the error of a ten-year mean, from tools/planet_error_factor.py (made-up series, seed 433, likeness 0.4 -> 95 %).
FACTOR = 1.42
# Question 436: largest difference [mm] between the water missing after step 2 and the exact sum that the cause gives. One number, for all cases.
ALLOWED = 0.01
TRACE = 1e-4  # mm that may lie on the ground after step 2 in items 4 and 6 only (coordinator, 1 January 2027, after 2e-9 to 1.4e-7 had been seen)


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def seconds(s):
    return float(s[:-1]) * {"h": 3600.0, "s": 1.0}[s[-1]]


# ---------------------------------------------------------------- start states and record
def wanted_record(name, win):
    """restart.json of the labelled copy: the saved one with our step, smoothing and energy repair; the step count keeps the day."""
    old, _, first, _, steps, _, _, other = pc.CASES[name]
    src = PHYS / STATES[name] / "restart"
    j = json.loads((src / "restart.json").read_text())
    c, n = j["config"], j["scalars"]["steps"]
    if n * c["dt"] != first * DAY:
        raise SystemExit(f"{src} is of day {n * c['dt'] / DAY}, not {first}")
    dt = steps[21] * 60.0
    changed = {"dt": [c["dt"], dt], "tau": [c["diffusion"]["tau"], seconds(win["smoothing_other" if other else "smoothing"])],
               "conserve_energy": [bool(c["diffusion"].get("conserve_energy")), win["repairs"]["energy_smoothing"]], "steps": [n, first * DAY / dt]}
    c["dt"], c["diffusion"]["tau"], c["diffusion"]["conserve_energy"], j["scalars"]["steps"] = (v[1] for v in changed.values())
    return src, j, {"what": "labelled copy of an old end state: its record alone is changed, no array", "from": str(src), "program": json.loads((src.parent / "meta.json").read_text())["git_hash"],
                    "day": first, "changed [old, new]": {k: v for k, v in changed.items() if v[0] != v[1]}}


def states():
    win = pc.winner()
    if win["open"] and not TRIAL:
        raise SystemExit("the smoothing time is still open: the copies carry it in their record")
    for name in STATES:
        src, j, origin = wanted_record(name, win)
        d = OUT / name
        out = d / "state"
        if not out.exists():
            new = d / "state.new"
            shutil.rmtree(new, ignore_errors=True)
            d.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, new)
            (new / "restart.json").write_text(json.dumps(j, indent=2))
            (d / "origin.json").write_text(json.dumps(origin, indent=2) + "\n")
            new.rename(out)
        a, b = ({p.name: sha(p) for p in q.iterdir() if p.name != "restart.json"} for q in (src, out))
        if a != b or json.loads((out / "restart.json").read_text()) != j or json.loads((d / "origin.json").read_text()) != origin or {f"{n}.npy" for n in j["arrays"]} - set(b):
            raise SystemExit(f"{name}: the copy differs from the plan")
        print(f"{name}: {len(j['arrays'])} arrays equal to {src}; day {origin['day']}; changed: {origin['changed [old, new]']}")


def spectrum(name):
    for line in (ROOT / pc.HERE / f"{name}_t21.toml").read_text().splitlines():
        if line.startswith("spectrum = "):
            return [ROOT / line.split('"')[1]]
    return []


def answers_sum():
    """Checksum of what winner.toml.txt says; its comments and the line first_day, which no run waits for, may change."""
    win = pc.winner()
    win["answers"] = {k: v for k, v in win["answers"].items() if k != "first_day"}
    return hashlib.sha256(json.dumps(win, sort_keys=True).encode()).hexdigest()


def rests_on():
    """Every file the round rests on -> its checksum; a start state counts as one, all its files in order."""
    x = {"program": sha(BIN), "values and answers": answers_sum()}
    for name, _ in QUEUE:
        x[f"case {name}_t21"] = sha(ROOT / pc.HERE / f"{name}_t21.toml")
        for f in spectrum(name):
            x[f"spectrum {f.relative_to(ROOT)}"] = sha(f)
        if name in STATES:
            x[f"state {name}"] = hashlib.sha256("".join(p.name + sha(p) for p in sorted((OUT / name / "state").iterdir())).encode()).hexdigest()
    return x


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout.strip()


def freeze():
    if RECORD.exists():
        raise SystemExit(f"{RECORD} exists: the round is frozen")
    pc_check()
    if git("status", "--porcelain", "--", "cases", "tools", "crates"):
        raise SystemExit("cases, tools or crates are not committed")
    x = {"commit of cases and tools": git("rev-parse", "HEAD"), **rests_on()}
    if any(planet_gate.pending(pc.winner()["answers"][k]) for k in planet_gate.KEYS):
        x["note"] = ("Started before the owner's answer, on the advisor's decision of 1 January 2027; program and constants are today's defaults, nothing was "
                     "switched; if the constants change, the runs are made again. Nothing is read before answers.toml.txt is there (tools/planet_gate.py).")
    RECORD.write_text("".join(f"{v}  {k}\n" for k, v in x.items()))
    print(f"{RECORD} written: commit and push it BEFORE the first start")


def judged():
    """The runs the owner has declared judged (winner.toml.txt, [answers]); none while there is no answer."""
    text = pc.winner()["answers"]["judged"]
    return judged_names(planet_gate.answers()[1] if planet_gate.pending(text) else text)


def judged_names(text):
    names = text.split()
    names = [] if names in (["?"], ["none"]) else names
    if bad := [n for n in names if not n.startswith(("i3_", "i5_")) or n not in pc.CASES]:
        raise SystemExit(f"winner.toml.txt, judged: {', '.join(bad)} can't be judged in this round")
    return names


def pc_check():
    win = pc.winner()
    if missing := [k for k in ("constants", "judged", "first_day_46") if win["answers"][k].strip() in ("", "?")]:
        raise SystemExit(f"no answer yet in winner.toml.txt: {', '.join(missing)}")
    if win["answers"]["constants"].split(",")[0] not in ("yes", "pending"):
        raise SystemExit("winner.toml.txt: the owner has not said yes to these constants")
    if win["answers"]["first_day_46"].split(",")[0] not in ("yes", "no"):
        raise SystemExit("winner.toml.txt, first_day_46: yes or no")
    if not planet_gate.pending(win["answers"]["judged"]):
        judged()
    if win["open"]:
        raise SystemExit("open places: the winner's values are not in cases/bench/planets_jan/winner.toml.txt")
    have = {f.name: f.read_text() for f in (ROOT / pc.HERE).glob("*.toml")}
    if have != pc.files(win):
        raise SystemExit("the cases are not those of tools/planet_cases.py")


def ready():
    """May the queue start? Open places, cases, checksums, record in git."""
    pc_check()
    if not RECORD.exists() or git("status", "--porcelain", "--", str(RECORD)):
        raise SystemExit("round.sha256 is missing or not committed: planet_round.py freeze")
    want = dict(reversed(line.split("  ", 1)) for line in RECORD.read_text().splitlines())
    have = rests_on()
    bad = [k for k in have.keys() | (want.keys() - {"commit of cases and tools", "note"}) if have.get(k) != want.get(k)]
    if bad:
        raise SystemExit(f"a checksum differs: {', '.join(sorted(bad))}")
    skip = (OUT / "skip").read_text().split() if (OUT / "skip").exists() else []
    if bad := [n for n in fresh() if n.startswith(EXEMPT) and n not in skip and not shown(first_of(n), ice_allowed(n))]:
        raise SystemExit(f"the water of step 2 is not checked, or does not fit (planet_round.py first): {', '.join(bad)}. Its rows could not be read: ask, or name it in {OUT / 'skip'}")


# ---------------------------------------------------------------- the water of step 2 (questions 434 and 436)
def fresh():
    return [n for n, _ in QUEUE if pc.CASES[n][2] == 0]


def water_mm(d, area):
    """Water of air and ground with what left through runoff and ocean [mm]; all of it should stay."""
    if "latent_energy" not in d.dtype.names:  # Ben 1 is dry
        return 0 * d["time_s"]
    return (d["latent_energy"] / 2.5e6 + sum(d[k] for k in ("surface_water", "cum_runoff", "cum_ocean_uptake") if k in d.dtype.names)) / area


def step2(d, area):
    """What the books miss after step 2, the sum (rain 1 - rain 2) + (evaporation 2 - evaporation 1), the water lying on the ground, and half of step 1's rain [mm]."""
    x = water_mm(d, area)
    if "latent_energy" not in d.dtype.names:
        return {"missing": 0.0, "sum": 0.0, "ground": 0.0, "half_rain": 0.0}
    p, e = (np.diff(d[k][:3]) / area for k in ("cum_precip", "cum_evap"))
    return {"missing": float(x[2] - x[0]), "sum": float(p[0] - p[1] + e[1] - e[0]), "ground": float(np.max(d["surface_water"][:3])) / area, "half_rain": float(p[0] / 2)}


def ice_allowed(name):
    """Items 4 and 6 freeze a little at the poles in step 1, which the words of 436 don't cover: only if winner.toml.txt says so."""
    return name.startswith(("i4_", "i6_")) and pc.winner()["answers"]["first_day_46"].startswith("yes")


def fits(q):
    return abs(q["missing"] - q["sum"]) <= ALLOWED


def shown(q, ice_allowed=False):
    """Has `first` shown that only the books of step 2 are wrong, with no ice and nothing on the ground? Items 4 and 6 (`ice_allowed`): ice, and a trace on the ground, are let through."""
    return q is not None and fits(q) and 0 <= q["ground"] <= (TRACE if ice_allowed else 0) and (q["ice"] == 0 or ice_allowed)


def frozen_sums(name):
    """Checksums of program and case: those of the frozen round, or of the files as they are while nothing is frozen."""
    if RECORD.exists():
        x = dict(reversed(line.split("  ", 1)) for line in RECORD.read_text().splitlines())
        return x["program"], x[f"case {name}_t21"]
    return sha(BIN) if BIN.exists() else None, sha(ROOT / pc.HERE / f"{name}_t21.toml")


def first():
    """Every fresh case, four steps from its start, every step saved. Reads nothing of the round's own runs; 80 minutes tell nothing of their end."""
    program, worst = sha(BIN), 0.0
    print("The water of step 2 [mm]: missing from the books, the exact sum, their difference (at most %g), water on the ground after step 2, largest ice cover up to step 4" % ALLOWED)
    for name in fresh():
        d = OUT / "first" / name
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        dt = pc.CASES[name][4][21] * 60
        new = {"length": 4 * dt, "output_every": 4 * dt, "diagnostics_every": dt}
        lines, skip = [], False
        for line in (ROOT / pc.HERE / f"{name}_t21.toml").read_text().splitlines():
            if line.startswith("["):
                skip = line.startswith("[climatology")
            k = line.split(" = ")[0]
            if not skip:
                lines.append(f'{k} = "{new.pop(k):g}s"' if k in new else line)
        if new:
            raise SystemExit(f"{name}: the case has no {', '.join(new)}")
        (d / "case.toml").write_text("\n".join(lines) + "\n")
        with open(d / "log", "w") as log:
            rc = subprocess.run([str(BIN), "run", "--config", str(d / "case.toml"), "--out", str(d / "run")], cwd=ROOT, env={**os.environ, "RAYON_NUM_THREADS": "1"}, stdout=log, stderr=log)
        if not (d / "run/run_health.json").exists() or rc.returncode:
            print(f"    {name:18} did not finish four steps (code {rc.returncode}): see {d / 'log'}")
            continue
        area = 4 * math.pi * json.loads((d / "run/meta.json").read_text())["planet"]["radius"] ** 2
        x = np.genfromtxt(d / "run/diagnostics.csv", delimiter=",", names=True)
        if list(np.rint(x["time_s"][:3] / dt)) != [0, 1, 2]:
            raise SystemExit(f"{name}: steps 0, 1 and 2 are not saved")
        ice = [float(np.load(f).max()) for f in (d / "run/fields").glob("sic_*.npy")]  # on the saved steps 0 and 4
        sea = json.loads((d / "run/meta.json").read_text())["config"]["surface"]
        if not ice and sea["sea_ice"] and not sea.get("all_land"):
            raise SystemExit(f"{name}: the case has sea ice and saves none")
        q = {"ice": max(ice, default=0.0), "git_hash": json.loads((d / "run/meta.json").read_text())["git_hash"], "program": program, "case": sha(ROOT / pc.HERE / f"{name}_t21.toml"), **step2(x, area)}
        (d / "step2.json").write_text(json.dumps(q) + "\n")
        shutil.rmtree(d / "run")
        diff = q["missing"] - q["sum"]
        worst = max(worst, abs(diff))
        print(f"    {name:18} {q['missing']:+9.4f} {q['sum']:+9.4f} {diff:+9.5f} {q['ground']:8.1e} {q['ice']:5.2f}  {'fits' if fits(q) else 'DOES NOT FIT: no exemption'}; half of step 1's rain {q['half_rain']:.4f}")
    print(f"    worst difference {worst:.5f} mm")


def first_of(name):
    """The saved numbers of `first`, or None if they are missing or of another program or case."""
    f = OUT / "first" / name / "step2.json"
    if not f.exists():
        return None
    q = json.loads(f.read_text())
    return q if (q["program"], q["case"]) == frozen_sums(name) else None


# ---------------------------------------------------------------- for the queue
def queue():
    for name, threads in QUEUE:
        _, days, first, pieces, *_ = pc.CASES[name]
        print(name, threads, days, first, pieces, "last" if (name, threads) in LAST else "-")


def piece(name, n):
    """A finished piece: day, step, smoothing, repairs as in the case, and every file whole?"""
    _, days, first, _, steps, _, _, other = pc.CASES[name]
    d, win = OUT / name / f"y{int(n):02d}", pc.winner()
    try:
        c, h = json.loads((d / "meta.json").read_text())["config"], json.loads((d / "run_health.json").read_text())
        j = json.loads((d / "restart/restart.json").read_text())
        for f in [d / f"restart/{a}.npy" for a in j["arrays"]] + sorted((d / "climatology").glob("*.npy")):
            np.load(f, mmap_mode="r")
        np.genfromtxt(d / "diagnostics.csv", delimiter=",", names=True)["ts"]
    except (OSError, ValueError, EOFError, IndexError) as e:
        raise SystemExit(f"{d}: not whole: {e}") from None
    keys = {(s, k) for s, k, _ in pc.repairs(name, win)}
    is_ = {"day": h["model_day"], "step": c["dt"], "smoothing": c["diffusion"]["tau"], "energy repair": bool(c["diffusion"].get("conserve_energy")),
           "rain": bool((c["physics"].get("condensation") or {}).get("reevaporation")), "sea": c["physics"]["boundary_layer"].get("ocean_scalar_roughness") == "smooth"}
    want = {"day": float(first + int(n) * days), "step": steps[21] * 60.0, "smoothing": seconds(win["smoothing_other" if other else "smoothing"]), "energy repair": win["repairs"]["energy_smoothing"],
            "rain": ("condensation", "reevaporation") in keys, "sea": ("boundary_layer", "ocean_scalar_roughness") in keys}
    bad = [f"{k} {is_[k]} in place of {v}" for k, v in want.items() if is_[k] != v]
    if bad:
        raise SystemExit(f"{d}: NOT the run of the plan: {'; '.join(bad)}")


def ended(name):
    """Item 5's own end. Says only 10 (ended) or 0; which end it was stays behind the door."""
    return 10 if planet_items.freeze_state(planet_items.Run(OUT / name))[0] != "neither" else 0


# ---------------------------------------------------------------- reading
def is_open(item):
    if item not in ("3", "5"):
        return True
    return DOOR.exists() and f"item {item}: open" in [x.strip() for x in DOOR.read_text().splitlines()]


def winds_open():
    return DOOR.exists() and "item 4: winds open" in [x.strip() for x in DOOR.read_text().splitlines()]


class Joined:
    """The finished pieces of a run; `view` is one folder with the last n of them, as the single-run tools want it."""

    def __init__(self, folder, n, total):
        self.name, self.n = folder.name, n
        self.pieces = sorted(p for p in folder.glob("y[0-9][0-9]") if (p / "finished").exists())
        have = [int(p.name[1:]) for p in self.pieces]
        self.why = None
        if have != list(range(1, len(have) + 1)):
            self.why = "a piece is missing"
        elif len(have) < total:
            self.why = f"{len(have)} of {total} pieces are there"
        if (folder / "failed").exists():
            self.why = f"the model stopped itself or failed: {(folder / 'failed').read_text().strip()}"
        if self.why:
            return
        self.read = self.pieces[-n:]
        self.meta = json.loads((self.read[-1] / "meta.json").read_text())
        self.w = np.array(self.meta["grid"]["weights"], float)
        self.health = [json.loads((p / "run_health.json").read_text()) for p in self.pieces]
        o = folder / "origin.json"
        self.origin = json.loads(o.read_text()) if o.exists() else None
        self.view = self.build(folder / "_joined")
        self.day, self.missing = self.water()
        self.why = self.refusal(self.begin(self.read[0]))

    def water(self):
        """Days since the start of the run, and what the water books miss up to each saved row [mm]."""
        d = np.genfromtxt(self.view / "diagnostics.csv", delimiter=",", names=True)
        area = 4 * math.pi * self.meta["planet"]["radius"] ** 2
        x = water_mm(d, area)
        return d["time_s"] / DAY - (self.origin["day"] if self.origin else 0), x - x[0]

    def begin(self, p):
        """Day since the start of the run on which piece p begins."""
        i = self.pieces.index(p)
        return 0.0 if i == 0 else float(np.genfromtxt(self.pieces[i - 1] / "diagnostics.csv", delimiter=",", names=True)["time_s"][-1] / DAY) - (self.origin["day"] if self.origin else 0)

    def refusal(self, day):
        return f"REFUSED: a mean from day {day:.0f} on has days of the first piece in it (the first {FIRST} days, question 433)" if day < FIRST - 0.01 else None

    def missed(self, a, b):
        """Water missing from the books between two days [mm]."""
        i, j = (int(np.argmin(abs(self.day - x))) for x in (a, b))
        return float(self.missing[j] - self.missing[i])

    def exempt(self):
        """Fresh, at T21, an information run of items 2, 4, 6 or 9, no ice and nothing on the ground at the start, and `first` has shown the cause."""
        q = first_of(self.name) if self.name.startswith(EXEMPT) else None
        return bool(shown(q, ice_allowed(self.name)) and q["git_hash"] == self.meta["git_hash"] and self.origin is None and abs(self.day[0]) < 1e-6 and self.meta["truncation"] == 21)

    def closures(self):
        """Largest closure errors: energy of every piece; water of every piece, where the start is excused without the first day."""
        c = [h["closure"] for h in self.health]
        e, w = float(np.max([abs(x["energy_atm_W_m2"]) for x in c])), [abs(x.get("water_system_mm_day", 0.0)) for x in c]
        if self.exempt():
            end = self.begin(self.pieces[1]) if len(self.pieces) > 1 else float(self.day[-1])
            w[0] = abs(self.missed(1, end)) / (end - 1)
        return e, float(np.max(w))  # np.max: a NaN stays a NaN, and the run is not sound

    def mean(self, p, name):
        f = np.load(p / "climatology" / f"mean_{name}.npy").reshape(len(self.w), -1)
        return float((f.mean(1) * self.w).sum() / self.w.sum())

    def per(self, name):
        return np.array([self.mean(p, name) for p in self.read])

    def build(self, v):
        shutil.rmtree(v, ignore_errors=True)
        (v / "climatology").mkdir(parents=True)
        (v / "fields").mkdir()
        last = self.pieces[-1]
        for p in self.pieces:
            for f in (p / "fields").glob("*.npy"):
                (v / "fields" / f.name).symlink_to(f.resolve())
        rows = [(p / "diagnostics.csv").read_text().splitlines() for p in self.pieces]
        if len({r[0] for r in rows}) != 1:
            raise SystemExit(f"{self.name}: the pieces have other columns in diagnostics.csv")
        (v / "diagnostics.csv").write_text("\n".join([rows[0][0]] + [x for r in rows for x in r[1:]]) + "\n")
        (v / "meta.json").symlink_to((last / "meta.json").resolve())
        (v / "restart").symlink_to((last / "restart").resolve())
        h = dict(self.health[-1])
        h["courant_max"] = max((x["courant_max"] for x in self.health), key=lambda c: c["value"])
        h.pop("tested_range", None)  # that of one piece would mislead
        (v / "run_health.json").write_text(json.dumps(h))
        sums = [json.loads((p / "climatology/sums.json").read_text()) for p in self.read]
        if len({s["count"] for s in sums}) != 1:
            raise SystemExit(f"{self.name}: the pieces do not have the same number of samples")
        # equal pieces: the mean of the means is the mean; the eddy products are not of this kind and are left out
        for f in (self.read[0] / "climatology").glob("*.npy"):
            if f.name.startswith(("mean_", "monthly_", "zonal_")) and "eddy" not in f.name:
                a = [np.load(p / "climatology" / f.name).astype(float) for p in self.read]
                np.save(v / "climatology" / f.name, np.mean(a, axis=0))
        sums[0]["count"] *= len(sums)
        (v / "climatology/sums.json").write_text(json.dumps(sums[0]))
        return v

    def head(self):
        """Origin, soundness, settling; returns False if the rows may not be read."""
        c = self.meta["config"]
        e, w = self.closures()
        top = max(h["courant_max"]["value"] for h in self.health)
        print(f"\n--- {self.name}: {'JUDGED RUN (the owner, winner.toml.txt)' if self.name in judged() else 'INFORMATION, no verdict'}, T{self.meta['truncation']}; {len(self.pieces)} pieces, the last {self.n} are read; step {c['dt']:g} s, smoothing {c['diffusion']['tau'] / 3600:g} h")
        print(f"    start: {'the state of the case' if self.origin is None else 'LABELLED COPY of day %s of %s, changed in its record: %s' % (self.origin['day'], self.origin['from'], self.origin['changed [old, new]'])}")
        sound = e <= 0.5 and w <= 1e-3
        print(f"    {'sound' if sound else 'NOT SOUND: the rows are not read'}: largest closure error of a piece {e:.3f} W/m2 (0.5), {w:.1e} mm/day (1e-3); largest spectral Courant number {'not printed, it would give the strongest wind away' if self.name.startswith('i4_') and not winds_open() else f'{top:.2f}'}"
              + (" ABOVE 0.8: a judged run needs a shorter step" if top > 0.8 else ""))
        print(f"    MISSING WATER of the first piece (days 0 to {FIRST}): {self.missed(0, FIRST):+.3f} mm, of it on day 1 {self.missed(0, 1):+.3f}; "
              + ("the gap of a fresh start, fixed at step 2, is excused in this information round only (questions 433, 436): closure is asked from day 1 on" if self.exempt() else "not excused: the water closure is asked of every piece"))
        if q := first_of(self.name):
            print(f"    after step 2, four steps run before the start: missing {q['missing']:+.4f} mm, exact sum {q['sum']:+.4f}, difference {q['missing'] - q['sum']:+.5f} (at most {ALLOWED:g})")
            print(f"    half of the first step's rain, what the books take too much for good: {'%.4f mm' % q['half_rain'] if 'half_rain' in q else 'not saved by this `first`; plan, section 8, table'}")
        x = {n: self.per(n) for n in ("ts", "asr", "olr") if (self.read[-1] / f"climatology/mean_{n}.npy").exists()}
        if "asr" in x:  # without a map of the incoming light: the case's own, S/4 (the gray cases; no eccentric orbit among them)
            sun = self.per("rsdt") if (self.read[-1] / "climatology/mean_rsdt.npy").exists() else c["orbit"]["instellation"] / 4
            x["albedo"] = 1 - x.pop("asr") / sun
        if len(self.read) > 1:
            print("    global means: " + ", ".join("%s %.3f +/- %.3f" % (n, *(err_fixed if self.name.startswith(("i2_", "i9_")) else err_of_mean)(v)) for n, v in x.items()))
        else:
            print("    global means of the last piece: " + ", ".join(f"{n} {v[0]:.3f}" for n, v in x.items()))
        self.tag = ""
        if self.name.startswith(("i4", "i5", "i6")):  # settling: tools/planet_items.py
            return sound
        # sea ice: the state at the start of the ten years is the restart of the piece before them (item 1 has no ice)
        prev = self.pieces[-11] if self.n == 10 and len(self.pieces) > 10 else None
        try:
            self.settled, lines = own_settling.check(self.view, prev)
        except SystemExit as e:
            self.settled, lines = None, [str(e)]
        print("\n".join("    " + x.replace("_joined", self.name) for x in lines))
        self.tag = {True: "", False: "NOT SETTLED ", None: "SETTLING NOT JUDGED "}[self.settled]
        if self.tag:
            print(f"    {self.tag}: these words stand in front of its rows")
        return sound


def err_of_mean(x):
    m, h, _, _ = summary(x)
    return m, h


def err_fixed(x):
    """Items 2 and 9 (question 433): the error as before times one fixed factor; never narrower than before."""
    m, h = err_of_mean(x)
    return m, FACTOR * h


def err_of_one(x):
    """95 % half-width of ONE piece's value from the scatter of all of them (item 1: the last 500 days are read)."""
    x = np.asarray(x, float)
    return t975(len(x) - 1) * x.std(ddof=1) * widen(x - x.mean())


def row(label, m, h, lo, hi, old="", paper="", of=(), by_mean=False):
    """One row; `of`: the runs it rests on, for the words on settling; `by_mean`: inside or outside by the mean, the error only printed."""
    label = max((r.tag for r in of), key=len, default="") + label
    word = "printed only" if lo is None and hi is None else place(m, 0.0 if by_mean else h, -math.inf if lo is None else lo, math.inf if hi is None else hi)
    lim = "" if word == "printed only" else f"[{'' if lo is None else f'{lo:g}'} .. {'' if hi is None else f'{hi:g}'}]"
    print(f"    {label:66} {m:9.3f} +/- {h:6.3f} {lim:18} {word:12} | old {old} | paper {paper}")
    return word


def differ(a, b):
    return b[0] - a[0], math.hypot(a[1], b[1])


def item1(runs):
    for name, r in runs.items():
        ps = r.pieces[1:]  # days 500 to 4000 give the scatter; the last piece is what is read
        s = [ms10_paper.summary(str(p)) for p in ps]
        fast = "fast" in name

        def one(f):
            x = [f(q) for q in s]
            return x[-1], err_of_one(x)

        def mid(p):
            u, half = planet_items.zonal_u(p, r.meta)
            n = u.shape[1] // 2
            return float(planet_items.layer(u, half, 0.3, 0.7)[n - 1:n + 1].mean())

        print(f"    {name}{' (the twin with the other smoothing)' if name.endswith('_other') else ''}, {'980 Pa: the old case' if name.endswith('_980') else '98 Pa: the published paper'} (question 425)")
        row("lowest night T_s [K]", *one(lambda q: q["night_min_ts"][0]), 237, None, "213.6 at T21, 227.8 at T42" if fast else "238.5 at T42", ">= 240, 3 K allowed", (r,))
        if fast:
            x = [mid(p) for p in ps]
            row("wind over the equator, sigma 0.3 to 0.7 [m/s]", x[-1], err_of_one(x), 0, None, "largest 32.7 at T42", "westerly", (r,))
            row("latitude of the largest rain [deg]", *one(lambda q: abs(q["precip_max"][1])), None, None, "3 at T21, 15 at T42", "near 15", (r,))
        else:
            row("largest rain on the map [mm/day]", *one(lambda q: q["precip_max"][0]), 40, None, "71.4 at T42", ">= 40 by the substellar point", (r,))
            print(f"      it lies at latitude {s[-1]['precip_max'][1]:.1f}, longitude {s[-1]['precip_max'][2]:.1f} (substellar point: 0, 270)")
            row("scatter of T at 500 hPa [K]", *one(lambda q: q["t500_std"]), None, None, "0.42 at T42", "weak", (r,))


def gray(r):
    """Yearly values and the ten-year mean of the rows of items 2 and 9."""
    y = [gray_bench.summary(str(p)) for p in r.read]
    full = gray_bench.summary(str(r.view))
    v = {k: err_fixed([q[k] for q in y]) for k in ("eq_pole_rows", "hadley_edge", "global_ts", "eq_ts")}
    print("    " + ", ".join(f"{k} {m:.2f} +/- {h:.2f}" for k, (m, h) in v.items()) + f"; jets {len(full['jets'])} at " + " ".join(f"{abs(a):.0f}" for a, _ in full["jets"])
          + " (year by year " + " ".join(str(len(q["jets"])) for q in y) + ")")
    return v, len(full["jets"])


def steps(runs, names, key, sign, label, old, paper, v):
    for a, b, o, p in zip(names, names[1:], old, paper):
        if a in runs and b in runs:
            d, h = differ(v[a][0][key], v[b][0][key])
            row(f"{label}, {a[3:]} to {b[3:]}", d, h, 0 if sign > 0 else None, None if sign > 0 else 0, o, p, (runs[a], runs[b]))


def item2(runs):
    v = {}
    print("\nItem 2: met with an older set-up, not judged again (1 January 2027). Here as information.")
    print("Items 2 and 9: evaporation of falling rain is off; not stated in the paper.")
    for name, r in runs.items():
        print(f"    {name}{' (' + r.tag.strip() + ')' if r.tag else ''}")
        v[name] = gray(r)
    rot = ["i2_rot1", "i2_rot2", "i2_rot4"]
    steps(runs, rot, "eq_pole_rows", +1, "equator less pole [K]", ["+6.5", "+11.5"], ["+7", "+12"], v)
    steps(runs, rot, "hadley_edge", -1, "Hadley edge [deg]", ["-7.3", "-3.0"], ["-7", "-5"], v)
    if all(n in runs for n in rot):
        j = [v[n][1] for n in rot]
        print(f"    {max((runs[n].tag for n in rot), key=len)}jets {j}: {'inside' if j == sorted(j) and j[-1] > j[0] else 'outside'} (never fewer, more at the end) | old [1, 1, 2] | paper [1, 2, 3]")
    if "i2_rot1" in runs:
        row("equator less pole, Earth's rotation [K]", *v["i2_rot1"][0]["eq_pole_rows"], 37, 43, "41.6", "40", (runs["i2_rot1"],), by_mean=True)
        row("Hadley edge, Earth's rotation [deg]", *v["i2_rot1"][0]["hadley_edge"], 22, 28, "25.2", "25", (runs["i2_rot1"],), by_mean=True)
        print(f"    {runs['i2_rot1'].tag}jets at Earth's rotation: {v['i2_rot1'][1]} ({'inside' if v['i2_rot1'][1] == 1 else 'outside'}: 1)")
    steps(runs, ["i2_rot1", "i2_g16"], "eq_pole_rows", +1, "equator less pole, gravity 9.8 to 16 [K]", ["+5.7 at T21"], ["+7"], v)
    steps(runs, ["i2_s1000", "i2_rot1"], "eq_pole_rows", -1, "equator less pole, sunlight 1000 to 1360 [K]", ["-6.7 at T21"], ["falls"], v)
    if "i2_s600" in runs and "i2_s1000" in runs:
        row("equator less pole, sunlight 600 to 1000 [K]", *differ(v["i2_s600"][0]["eq_pole_rows"], v["i2_s1000"][0]["eq_pole_rows"]), None, None, "-4.8 at T21", "+1, below its reading error", (runs["i2_s600"], runs["i2_s1000"]))


def item9(runs):
    v = {n: gray(r) for n, r in runs.items() if not print(f"    {n}{' (' + r.tag.strip() + ')' if r.tag else ''}")}
    pair = ["i9_1bar", "i9_3bar"]
    steps(runs, pair, "global_ts", +1, "global T_s, 1 to 3 bar [K]", ["+6.0 at T21"], ["rises"], v)
    steps(runs, pair, "eq_pole_rows", -1, "equator less pole, 1 to 3 bar [K]", ["-0.1 at T21, -2.6 at T42"], ["-5 +/- 2"], v)


def item3(runs):
    if "i3_ben1" in runs:
        r = runs["i3_ben1"]
        print("    Ben 1, the protocol's BT-Settl star; the old run has a blackbody of 2600 K: the change moves a missed row (longwave 166.2, limit 166) towards met, by about 0.5 W/m2 as estimated beforehand")
        asr, rsdt = r.per("asr"), r.per("rsdt")
        row("T_s [K]", *err_of_mean(r.per("ts")), 209.5, 223.5, "228.3", "four models", (r,))
        row("albedo", *err_of_mean(1 - asr / rsdt), 0.255, 0.315, "0.2635", "four models", (r,))
        row("outgoing longwave [W/m2]", *err_of_mean(r.per("olr")), 158, 166, "166.2", "four models", (r,))
    if "i3_hab1" in runs:
        print("    Hab 1, the paper's BT-Settl star; old run: 248.6, 267.1, 230.1 K, 0.528, 0.231", flush=True)
        counts = "i3_hab1" in judged()
        if counts and max(h["courant_max"]["value"] for h in runs["i3_hab1"].health) > 0.8:
            counts = False
            print("    Hab 1: NO VERDICT: the Courant number passed 0.8, a judged run takes 15 min (rule 7)", flush=True)
        subprocess.run([sys.executable, str(HERE / "thai_hab1.py"), str(runs["i3_hab1"].view), *([] if counts else ["--info"])], check=True)


def marks(runs):
    """Words in front of every row of items 4 and 6: the longwave's fault without CO2 (question 394), the excused gap of a fresh start, fixed at step 2 (question 434)."""
    return {n: ("" if r.meta["config"]["system"]["composition"].get("CO2") else "LONGWAVE FAULT ") + ("DAY 1 EXCUSED " if r.exempt() else "") for n, r in runs.items()}


def item6(runs):
    print("    KNOWN FAULT (question 394): without CO2 our longwave can hardly cool the vapour high up; every row of the sweep is touched by it. The run with 355 ppm is not.")
    planet_items.N = READ["6"]
    planet_items.item6(OUT, runs, marks(runs))


def item4(runs):
    print("    KNOWN FAULT (question 394): as in item 6, and here the winds too; an old run at 3000 K broke off on day 138 because of it.")
    planet_items.N = READ["4"]
    planet_items.item4(OUT, runs if winds_open() else (), runs, marks(runs))


def item5(folders):
    for name in folders:
        r = planet_items.Run(OUT / name)
        word, ice, why = planet_items.freeze_state(r)
        if ice[0] >= planet_items.FROZEN:
            print(f"    {name}: REFUSED: the first year is ice-covered, so the frozen rule would read the first piece (question 433)")
            continue
        ts = r.per_year(lambda y: r.grid.mean(r.map(y, "ts")))
        alb = r.per_year(lambda y: 1 - r.grid.mean(r.map(y, "asr")) / r.grid.mean(r.map(y, "rsdt")))
        sfc = r.meta["config"]["surface"]
        ours = "OUR ice and snow" if not sfc.get("ice_albedo") else f"the paper's ice {sfc['ice_albedo']} and snow {sfc['snow_albedo']}"
        print(f"    {name}, 1122 W/m2, {ours}: {word} ({why})")
        if word == "neither" and len(r.years) < pc.CASES[name][3]:
            print(f"      NOT FINISHED: {len(r.years)} of at most {pc.CASES[name][3]} pieces; this is not the rule's \"undecided\"")
        if len(r.years) > 10:  # question 381 c: the first pass counts, the trends of all years stand beside it
            print("      ten-year trends from year 11 on [K/yr]: " + " ".join(f"{summary(ts[e - 10:e])[2] * 365.25 / r.block:+.3f}" for e in range(11, len(ts) + 1)))
        print("      year 1 holds the first piece and is not shown")
        for i in range(1, len(r.years)):
            print(f"      year {i + 1:2d}: ice {ice[i]:.3f}  T_s {ts[i]:.2f} K  albedo {alb[i]:.3f}")
    print("    expected sign: Sun frozen, AD Leo open. Rule of question 381: undecided, no next pair, ask.")


def ice_edge(sic, lat):
    """Latitude where the zonal ice cover passes one half, coming from the equator, both hemispheres averaged; 90 without such a place."""
    out = []
    for side in (1, -1):
        k = np.argsort(side * lat)
        k = k[side * lat[k] > 0]
        x, y = side * lat[k], sic[k]
        i = np.flatnonzero(y >= 0.5)
        out.append(90.0 if not len(i) else x[0] if i[0] == 0 else x[i[0] - 1] + (0.5 - y[i[0] - 1]) / (y[i[0]] - y[i[0] - 1]) * (x[i[0]] - x[i[0] - 1]))
    return float(np.mean(out))


def item7(runs):
    d, used = {}, {}
    for name, r in runs.items():
        if name.endswith("_other"):
            print(f"    {name}: the twin with the other smoothing")
        eps = float(name.split("_")[1][1:].replace("p", "."))

        def gap(p):
            lat, ts = np.array(r.meta["grid"]["lat"]), np.load(p / "climatology/mean_ts.npy").reshape(len(r.w), -1).mean(1)
            return (ts[lat.argmax()] + ts[lat.argmin()]) / 2 - ts[np.argsort(abs(lat))[:2]].mean()

        old, paper = {0: ("-61.5", "-90"), 23.5: ("-25.2", ""), 54: ("+16.2", ""), 60: ("+21.4", "+8"), 90: ("+32.1", "+21")}[eps]
        x = err_of_mean([gap(p) for p in r.read])
        lo, hi = (None, 0) if eps < 30 else (0, None) if eps == 90 else (None, None)
        whose = "the paper's tilt" if eps in (0, 60, 90) else "our tilt"
        row(f"pole less equator at {eps:g} deg, {whose} [K]", *x, lo, hi, old, paper, (r,))
        row(f"global T_s at {eps:g} deg [K]", *err_of_mean(r.per("ts")), None, None, {0: "286.4", 23.5: "293.1", 54: "293.3", 60: "292.8", 90: "291.2"}[eps], "", (r,))
        ice = r.per("sic")
        row(f"mean ice cover at {eps:g} deg", *err_of_mean(ice), None, None, "0.160" if eps == 0 else "0.000", "", (r,))
        if ice.max() > 0.01:
            lat = np.degrees(np.array(r.meta["grid"]["lat"]))
            row(f"ice edge at {eps:g} deg [deg latitude]", *err_of_mean([ice_edge(np.load(p / "climatology/mean_sic.npy").reshape(len(r.w), -1).mean(1), lat) for p in r.read]), None, None, "57.3" if eps == 0 else "", "", (r,))
        if eps == 90:
            lat, _, _, mon, _ = obliquity_item7.load(r.view)
            print(f"      yearly range on the outermost rows: {np.ptp(mon[:, lat.argmax()]):.1f} / {np.ptp(mon[:, lat.argmin()]):.1f} K | old 18.7 / 19.2 | paper about 15 (recorded)")
        if not name.endswith("_other"):
            d[eps], used[eps] = x, r
    for e in ([0, 23.5, 54, 90], [0, 23.5, 54, 60, 90]):
        if not set(e) <= set(d):
            continue
        print(f"    change of sign from the tilts {', '.join(f'{x:g}' for x in e)}{': information, 60 deg came in on 1 January 2027' if 60 in e else ''}")
        c = [obliquity_item7.crossing(e, [d[k][0] + s * d[k][1] for k in e]) for s in (0, 1, -1)]
        if all(len(x) == 1 for x in c):
            m, a, b = (x[0] for x in c)
            row("tilt where the sign changes [deg]", m, max(abs(a - m), abs(b - m)), 48, 60, "42.1", "54", [used[k] for k in e])
        else:
            print(f"    tilt where the sign changes: none or several ({c[0]})")
    print("    The paper ran 0, 60 and 90 deg; 23.5 and 54 are ours. 60 deg is information: its row is printed without a limit.")


def read(items):
    if not TRIAL:
        planet_gate.answers()
    if RECORD.exists() and answers_sum() not in RECORD.read_text():
        raise SystemExit("winner.toml.txt says something else than at the freeze (values, or which runs are judged): nothing is read")
    print("THE PLANET ROUND, T21: INFORMATION, NO VERDICT, except the runs marked JUDGED (docs/plans/planet-tests-january.md). Rows: inside, outside or undecided beyond the 95 % error;\n"
          "\"undecided\" is not met and stands with the not met in any count of the gate.")
    print(RECORD.read_text() if RECORD.exists() else "NO round.sha256: not the frozen round, a trial")
    skip = (OUT / "skip").read_text().split() if (OUT / "skip").exists() else []
    for item in items:
        if not is_open(item):
            print(f"\n=== item {item}: CLOSED until the coordinator's file {DOOR} has the line \"item {item}: open\" (question 431 C)")
            continue
        print(f"\n=== item {item}")
        if item in ("3", "5"):
            print(f"the coordinator's file says:\n{DOOR.read_text().rstrip()}")
        runs = {}
        for name in (n for n, _ in QUEUE if n.startswith(f"i{item}_")):
            if name in skip or not (OUT / name).exists():
                print(f"--- {name}: not run")
                continue
            total = pc.CASES[name][3]
            if item == "5":  # ends by its own rule
                total = max(1, len(list((OUT / name).glob("y[0-9][0-9]/finished"))))
            r = Joined(OUT / name, READ[item] if item != "5" else 1, total)
            if r.why:
                print(f"--- {name}: NOT READ: {r.why}")
            elif r.head():
                runs[name] = r
        if runs:
            {"2": item2, "3": item3, "4": item4, "5": item5, "6": item6, "7": item7, "9": item9}[item](runs)


def self_test():
    assert sorted(n for n, _ in QUEUE) == sorted(n for n in pc.CASES if not n.startswith("i1_")) and QUEUE[-len(LAST):] == LAST
    assert place(-1.0, 0.5, -math.inf, 0) == "inside" and place(-1.0, 1.5, -math.inf, 0) == "undecided" and place(1.0, 0.5, -math.inf, 0) == "outside"
    assert seconds("2.4h") == 8640.0 and seconds("1200s") == 1200.0
    assert err_of_one([1.0, 2.0, 1.0, 2.0]) > err_of_mean([1.0, 2.0, 1.0, 2.0])[1]
    assert abs(err_fixed([1.0, 2.0, 1.5, 3.0])[1] / err_of_mean([1.0, 2.0, 1.5, 3.0])[1] - FACTOR) < 1e-12 and FACTOR >= 1
    global first_of
    win, kept = pc.winner, pc.winner()
    for text, want in (("?", []), ("none", []), ("i3_hab1 i5_sun", ["i3_hab1", "i5_sun"])):
        pc.winner = lambda text=text: {**kept, "answers": {"judged": text}}
        assert judged() == want
    pc.winner = lambda: {**kept, "answers": {"judged": "i6_s1200"}}
    try:
        judged()
    except SystemExit:
        pass
    else:
        raise AssertionError("an information run was taken as judged")
    pc.winner = win
    real, good = first_of, {"git_hash": "a", "missing": 7.004, "sum": 7.0, "ground": 0.0, "ice": 0.0}
    first_of = lambda name: good  # noqa: E731
    j = Joined.__new__(Joined)
    j.name, j.origin, j.meta, j.day = "i9_3bar", None, {"git_hash": "a", "truncation": 21}, np.array([0.0, 1.0])
    assert j.exempt() and FIRST <= SHORTEST
    for k, v in (("name", "i5_sun"), ("name", "i3_hab1"), ("name", "i7_o00"), ("origin", {"day": 1}), ("day", np.array([18001.0])),
                 ("meta", {**j.meta, "truncation": 42}), ("meta", {**j.meta, "git_hash": "b"})):
        old = getattr(j, k)
        setattr(j, k, v)
        assert not j.exempt(), (k, v)
        setattr(j, k, old)
    for bad in (None, {**good, "sum": 6.99}, {**good, "ground": 0.1}, {**good, "ground": 1e-9}, {**good, "ice": 0.01}, {**good, "missing": math.nan}):
        first_of = lambda name, bad=bad: bad  # noqa: E731
        assert not j.exempt(), bad
    first_of = lambda name: {**good, "ice": 0.3}  # noqa: E731
    for name, said, want in (("i6_s1200", "yes, 2027-01-01", True), ("i6_s1200", "no", False), ("i6_s1200", "?", False), ("i9_3bar", "yes", False)):
        j.name, pc.winner = name, lambda said=said: {**kept, "answers": {"first_day_46": said}}
        assert j.exempt() is want, (name, said)
    for name, ground, want in (("i6_s1200", 1.4e-7, True), ("i4_2600k", TRACE, True), ("i6_s1200", 1.01e-4, False), ("i6_s1200", math.nan, False), ("i9_3bar", 1.4e-7, False), ("i5_sun", 1.4e-7, False)):
        first_of = lambda name, ground=ground: {**good, "ice": 0.3 if name[:2] == "i6" else 0.0, "ground": ground}  # noqa: E731
        j.name, pc.winner = name, lambda: {**kept, "answers": {"first_day_46": "yes, 2027-01-01"}}
        assert j.exempt() is want, (name, ground)
    pc.winner, first_of = win, real
    d = np.array([(0, 0, 0, 0, 0), (1, -13.0 * 2.5e6, 0, 13.0, 0), (2, -12.0 * 2.5e6, 0, 19.0, 0)], dtype=[(n, float) for n in ("time_s", "latent_energy", "surface_water", "cum_precip", "cum_evap")])
    assert step2(d, 1.0) == {"missing": -12.0, "sum": 7.0, "ground": 0.0, "half_rain": 6.5}
    j.day, j.missing = np.array([0.0, 1, 350, 730]), np.array([0.0, 7, 7, 7.38])
    assert abs(j.missed(0, FIRST) - 7) < 1e-12 and abs(j.missed(FIRST, 730) - 0.38) < 1e-9
    assert j.refusal(FIRST) is None and "REFUSED" in j.refusal(0.0)
    assert is_open("1") and differ((1, 3), (5, 4)) == (4, 5)
    lat = np.arange(-85.0, 90.0, 10.0)
    assert abs(ice_edge(np.clip((abs(lat) - 45) / 20, 0, 1), lat) - 55) < 1e-9 and ice_edge(0 * lat, lat) == 90.0 and ice_edge(0 * lat + 1, lat) == 5.0
    planet_items.self_test()
    planet_gate.self_test()


def main():
    a = sys.argv[1:]
    self_test()
    if a == ["test"]:
        print("self-test passed")
    elif a in (["states"], ["freeze"], ["first"], ["queue"], ["ready"]):
        globals()[a[0]]()
    elif len(a) == 3 and a[0] == "piece":
        piece(a[1], a[2])
    elif len(a) == 2 and a[0] == "ended":
        return ended(a[1])
    elif a and a[0] == "read" and set(a[1:]) <= set(READ):
        read(a[1:] or list(READ))
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
