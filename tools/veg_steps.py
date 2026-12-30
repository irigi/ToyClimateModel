#!/usr/bin/env python3
"""PV steps 8 to 10 (and the map again) on the tuned model: cases, runner, stopping rule. NOT to be started before the owner's word;
steps 8 to 10 are paused. Text with expected results: docs/plans/vegetation-steps-8-to-10.md.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python     # the plan: cases/bench/pv/steps8to10.plan.json, every null filled in
    $P tools/veg_steps.py check PLAN          # is the plan complete, do all cases read as TOML with the keys asked for?
    $P tools/veg_steps.py case PLAN JOB YEAR FILE
    $P tools/veg_steps.py run PLAN JOB        # in the background: nohup ... &   The same command goes on after a stop or a kill
    $P tools/veg_steps.py status PLAN
    kill PID (out/JOB/pid)                    # stops the job; the year at work is lost, finished years stay

JOB: map (step 7 again), score (step 8, after map), forest and desert (step 9), and WORLD_forest, WORLD_desert (step 10) for every world of
the plan. A job runs in pieces of one year, each in its own folder yNNN; the vegetation's two-year climate goes through the restarts.

The winner's settings are not here: the cases are made from the plan's base cases (T42, T21), and only what follows is changed:
[vegetation] (the model's own end of the iteration is put out of reach there), the output it needs, the windows of the output, for the worlds the map of heights and a 50 m slab with sea ice.

Stopping rule (plan, "rule"; the choice is the owner's):
  {"name": "last", "jumps": N}   every jump goes to the plants of the last two years, as the model does it; ends after N jumps.
  {"name": "mean", "skip": S, "min_years": Y, "last_change": C, "halves": H, "max_jumps": M}   after S jumps every further one goes to the
      plants of the MEAN climate of all years since then. The model has no key for it: this tool sets the cover in a copy of the restart
      (the same rule on the climates the restarts hold; nothing else is touched). Ends when that mean holds Y years, its last two moved the
      land mean by less than C, and the first and the second half of those years differ by at most H; "not settled" after M jumps.
Return codes: 0 done, 1 the model stopped itself or an output is not as asked, 7 usage or plan, 8 at work already, 10 disk, 13 stopped by a
signal, 14 the 24 h of computing are reached (ask the owner, then touch out/JOB/owner_said_go_on).
"""
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import time
import tomllib

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from veg_fixed_climate import change_of, equilibrium, mean_climate, restart_climate, restart_map  # noqa: E402

DAY, SPAN = 86400.0, 2  # orbits per climate of the plants (the model's default)
MAPS, FIELDS = ["treefrac", "vegfrac", "mrsofc", "mrro"], ["treefrac", "vegfrac", "mrsofc", "land"]
EARTH = ("map", "score", "forest", "desert")
RULES = {"last": {"jumps"}, "mean": {"skip", "min_years", "last_change", "halves", "max_jumps"}}
PATHS = ("base_t42", "base_t21", "state_t42", "binary", "out")
KEYS = {"base_t42", "base_t21", "state_t42", "binary", "binary_sha256", "out", "tree_form_earth", "threads", "score_years", "worlds", "rule"}


class Stop(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


# ---- plan ------------------------------------------------------------------------------------------------------------
def needs(p, job):
    """The entries of the plan a job (None: all jobs) uses."""
    if job is None:
        return KEYS | {f"worlds.{k}" for k in p["worlds"]}
    common = {"binary", "binary_sha256", "out", "threads", "rule"}
    if job in EARTH:
        return common | {"base_t42", "state_t42", "tree_form_earth"} | ({"score_years"} if job == "score" else set())
    return common | {"base_t21", f"worlds.{job.rsplit('_', 1)[0]}"}


def read_plan(path, job=None):
    p = json.loads(pathlib.Path(path).read_text())
    p.pop("comment", None)
    if set(p) != KEYS:
        raise Stop(7, f"plan: missing {sorted(KEYS - set(p))}, unknown {sorted(set(p) - KEYS)}")
    r = p["rule"] or {}
    if job is not None and job not in jobs(p):
        raise Stop(7, f"JOB: one of {' '.join(jobs(p))}")
    need = needs(p, job)
    empty = sorted([k for k in p if p[k] is None and k in need] + [f"worlds.{k}" for k, v in p["worlds"].items() if v is None and f"worlds.{k}" in need]
                   + [f"rule.{k}" for k, v in r.items() if v is None])
    if empty:
        raise Stop(7, f"plan: still open: {', '.join(empty)}")
    if set(r) - {"name"} != RULES.get(r.get("name")):
        raise Stop(7, f"plan: rule {r}, expected one of {RULES}")
    if r["name"] == "mean" and (r["skip"] < 0 or r["min_years"] < 2 * SPAN or SPAN * (r["max_jumps"] - r["skip"]) < r["min_years"]):
        raise Stop(7, f"plan: rule {r} can never end as done: max_jumps - skip climates of {SPAN} years must reach min_years, at least {2 * SPAN}")
    if r["name"] == "last" and r["jumps"] < 1:
        raise Stop(7, "plan: rule last needs at least one jump")
    for k in PATHS:
        p[k] = p[k] and ROOT / p[k]
    p["worlds"] = {k: v and ROOT / v for k, v in p["worlds"].items()}
    return p


def jobs(p):
    return list(EARTH) + [f"{w}_{s}" for w in p["worlds"] for s in ("forest", "desert")]


def base_of(p, job):
    return p["base_t42"] if job in EARTH else p["base_t21"]


def orbit_days(p, job):
    y = tomllib.loads(base_of(p, job).read_text())["orbit"]["year"]
    m = re.fullmatch(r"([0-9.]+) ?day", str(y))
    if not m:
        raise Stop(7, f"{base_of(p, job)}: [orbit] year = {y!r}, expected days")
    return float(m[1])


# ---- cases -----------------------------------------------------------------------------------------------------------
def one(pattern, new, text, what):
    text, n = re.subn(pattern, lambda _: new, text)
    if n != 1:
        raise Stop(7, f"base case: {what} found {n} times, expected once")
    return text


def make_case(p, job, first_day, last_day):
    """The base case with the changes of the module's doc."""
    t = base_of(p, job).read_text()
    if "[vegetation]" in t:
        raise Stop(7, "the base case has a [vegetation] block")
    t = re.sub(r"(?m)^weather = .*\n", "", t)
    t = one(r'(?m)^length = "[^"]*".*$', f'length = "{last_day:.10g}day"', t, "length")
    t = one(r'(?ms)(?<=^\[climatology\]\n)start = "[^"]*"', f'start = "{first_day:.10g}day"', t, "[climatology] start")
    for key, more in (("output_fields", FIELDS), ("maps", MAPS)):
        old = re.search(rf"(?m)^{key} = (\[[^\]]*\])", t)
        if not old:
            raise Stop(7, f"base case: no {key}")
        have = json.loads(old[1])
        t = t.replace(old[0], f"{key} = {json.dumps(have + [m for m in more if m not in have])}", 1)
    start = "desert" if job.endswith("desert") else "forest"
    # the end is the plan's rule alone: the model's own (20 jumps, largest change 0.01) must never come first
    limit = p["rule"].get("jumps") or p["rule"]["max_jumps"]
    v = {"mode": "prognostic", "coupling": "asynchronous", "tree_form": p["tree_form_earth"], "tolerance": 1e-12, "max_iterations": limit + 1}
    if job == "map":
        v |= {"init": "diagnosed", "init_at_restart": True}
    elif job == "score":  # the restart of `map` brings the cover, `init` is not used
        v |= {"init": "desert", "coupling": "fixed"}
    elif job in ("forest", "desert"):
        v |= {"init": start, "init_at_restart": True}
    else:
        world = p["worlds"][job[: -len(start) - 1]]
        t = one(r'(?m)^geography = "[^"]*"', f'geography = "{world}"', t, "geography")
        t = one(r"(?ms)^\[surface\.ocean\]\n.*?(?=^\[)", '[surface.ocean]\nmodel = "slab"\nmixed_layer_depth = 50.0\nsalinity = 0.98\n'
                'initial = "tj16"\n\n[surface.sea_ice]\nenabled = true\n\n', t, "[surface.ocean]")
        v |= {"init": start, "tree_form": "gdd_a11"}
    t += "\n[vegetation]\n" + "".join(f"{k} = {json.dumps(x)}\n" for k, x in v.items())
    c = tomllib.loads(t)
    if c["vegetation"] != v or c["climatology"]["maps"][-1] not in MAPS or not c["climatology"].get("monthly"):
        raise Stop(7, "the case made from the base is not as asked (monthly climatology is needed too)")
    return f"# made by tools/veg_steps.py, job {job}, from {base_of(p, job)}\n{t}"


# ---- the stopping rule -----------------------------------------------------------------------------------------------
def jumps_in(restart):
    """Number of jumps the restart records (the diagnosed start is not one), and whether that start still waits."""
    ctl = np.load(restart / "veg_ctl.npy").ravel()
    if ctl[1] != 0:
        raise Stop(1, f"{restart}: the model has ended the iteration by itself")
    return int(np.load(restart / "veg_steps.npy").size // 7), ctl[0] != 0


def grid_of(piece):
    land = np.load(sorted((piece / "fields").glob("land_*.npy"))[-1]).astype(float)
    _, w = np.polynomial.legendre.leggauss(land.shape[0])
    return land, w[::-1][:, None] * land


def decide(p, pieces, form):
    """After a jump: (cover to set or None, state for the log, end: None, "done" or "not settled", cover of the result). `pieces`: the
    folders of the years that ended with jump 1, 2, ..."""
    r, n = p["rule"], len(pieces)
    land, w = grid_of(pieces[-1])
    own = restart_map(pieces[-1], land.shape)
    log = {"jump": n, "rule": r["name"]}
    if n > 1:
        log["change"] = change_of(own, tuple(np.load(pieces[-2] / "cover.npy")), land, w)
    if r["name"] == "last":
        return None, log, "done" if n >= r["jumps"] else None, own
    cs = [restart_climate(q, land.shape) for q in pieces[r["skip"]:]]
    if not cs:  # read_plan has checked that skip < max_jumps
        return None, log, None, own
    maps = lambda c: equilibrium(mean_climate(c), form)
    new, k = maps(cs), len(cs)
    log["years_in_mean"] = SPAN * k
    if k > 1:
        log["change"] = change_of(new, maps(cs[:-1]), land, w)
        log["halves"] = change_of(maps(cs[: k // 2]), maps(cs[-(k // 2):]), land, w)
    end = None
    if k > 1 and SPAN * k >= r["min_years"] and log["change"]["mean"] < r["last_change"] and log["halves"]["mean"] <= r["halves"]:
        end = "done"
    elif n >= r["max_jumps"]:
        end = "not settled"
    return new, log, end, new


def set_cover(src, dst, cover, land):
    """A copy of a restart with another cover of the land; every other array stays byte for byte."""
    tmp = dst.with_name(dst.name + ".new")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(src, tmp)
    for name, x in zip(("tree", "vegetated"), cover):
        f = tmp / f"grid_veg_{name}.npy"
        a = np.load(f)
        flat = a.reshape(-1).copy()
        flat[: land.size] = np.where(land > 0, x, 0.0).ravel()
        np.save(f, flat.reshape(a.shape).astype(a.dtype))
    shutil.rmtree(dst, ignore_errors=True)
    tmp.rename(dst)


# ---- runner ----------------------------------------------------------------------------------------------------------
def note(path, x):
    t = path.with_name(path.name + ".new")
    t.write_text(json.dumps(x, indent=1))
    t.rename(path)


class Runner:
    def __init__(self, p, job):
        self.p, self.job, self.d = p, job, p["out"] / job
        self.nap = float(os.environ.get("VEG_STEPS_NAP", 5))  # shorter only in the test
        self.limit = 24 * 3600.0
        self.child = self.stopped = None

    def say(self, s):
        line = f"{time.strftime('%F %T')} {self.job} {s}"
        print(line, flush=True)
        with open(self.d / "done.txt", "a") as f:
            f.write(line + "\n")

    def seconds(self):
        return sum(json.loads(f.read_text()) for f in self.d.glob("y*.seconds"))

    def check_free(self, least):
        free = shutil.disk_usage(self.d).free / 2**30
        if free < least:
            raise Stop(10, f"{free:.0f} GB free, {least} needed")

    def check_time(self, now=0.0):
        if self.seconds() + now >= self.limit and not (self.d / "owner_said_go_on").exists():
            raise Stop(14, "24 h of computing are reached: ask the owner")

    def signal(self, *_):
        self.stopped = True
        if self.child:
            self.child.terminate()

    def start_state(self):
        """Restart and the model's year at the start; worlds start cold."""
        if self.job == "score":
            res = self.p["out"] / "map" / "result.json"
            if not res.exists():
                raise Stop(7, "score needs the finished job map")
            r = json.loads(res.read_text())
            if r["end"] != "done" and not (res.parent / "owner_said_score_it").exists():
                raise Stop(7, f"the map ended as {r['end']!r}: ask the owner, then touch {res.parent / 'owner_said_score_it'}")
            self.say(f"cover of the map of year {r['year']}, {r['end']}")
            return pathlib.Path(r["restart"]), r["year"]
        if self.job not in ("map", "forest", "desert"):
            return None, 0
        s = self.p["state_t42"]
        j = json.loads((s / "restart.json").read_text())
        y = j["scalars"]["steps"] * j["config"]["dt"] / DAY / orbit_days(self.p, self.job)
        if abs(y - round(y)) > 1e-6:
            raise Stop(7, f"{s} is not at the end of a year ({y:.4f})")
        return s, round(y)

    def piece(self, year, before):
        """One model year in its own folder; finished years are kept."""
        q, orbit = self.d / f"y{year:03d}", orbit_days(self.p, self.job)
        done = q.with_suffix(".done")
        if done.exists():
            if json.loads(done.read_text()):
                raise Stop(1, f"{q.name}: the model stopped itself before; not tried again")
            try:  # a power cut can leave files empty behind the mark
                self.whole(q, year * orbit)
                return q
            except (Stop, OSError, ValueError) as e:
                self.say(f"{q.name} is marked as done but is not whole ({e}); made again")
                done.unlink()
        self.check_time()
        self.check_free(12)
        if q.exists():
            q.rename(q.with_name(f"{q.name}.unfinished_{time.time_ns()}"))
        sec = self.d / f"{q.name}.{time.time_ns()}.seconds"  # every attempt counts
        case = q.with_suffix(".toml")
        case.write_text(make_case(self.p, self.job, (year - 1) * orbit, year * orbit))
        cmd = ["nice", "-n", "10", str(self.p["binary"]), "run", "--config", str(case), "--out", str(q)]
        cmd += ["--restart", str(before)] if before else []
        self.say(f"{q.name}: start")
        if self.stopped:
            raise Stop(13, "stopped by a signal")
        with open(q.with_suffix(".log"), "w") as log:
            self.child = subprocess.Popen(cmd, stdout=log, stderr=log, pass_fds=(self.lock.fileno(),), env={**os.environ, "RAYON_NUM_THREADS": str(self.p["threads"])})
        n, cut = 0.0, None
        while self.child.poll() is None:
            time.sleep(self.nap)
            n += self.nap  # awake time only
            try:
                self.check_free(10)
                note(sec, n) if n % 60 < self.nap else None
                self.check_time(0.0 if sec.exists() else n)
            except Stop as e:
                cut = e
            if cut or self.stopped:
                self.child.terminate()
        rc, self.child = self.child.returncode, None
        note(sec, n)
        if rc == 0:
            self.whole(q, year * orbit)
            subprocess.run(["sync", "-f", str(q)], check=True)
            note(done, 0)
            self.say(f"{q.name}: done, {n:.0f} s")
            return q
        if self.stopped or cut:
            raise cut or Stop(13, f"{q.name}: stopped by a signal; the same command makes it again")
        if re.search(r"step \d+ \(t = ", q.with_suffix(".log").read_text(errors="replace")):
            note(done, rc)
            raise Stop(1, f"{q.name}: THE MODEL STOPPED ITSELF, code {rc}: a result")
        raise Stop(1, f"{q.name}: failed with code {rc}, not by the model's own stop; see its log")

    def whole(self, q, day):
        h = json.loads((q / "run_health.json").read_text())
        j = json.loads((q / "restart/restart.json").read_text())
        if abs(h["model_day"] - day) > 1e-6 * day:
            raise Stop(1, f"{q.name}: ends on day {h['model_day']}, asked {day}")
        for f in [q / f"restart/{n}.npy" for n in j["arrays"]] + sorted((q / "climatology").glob("*.npy")):
            try:
                np.load(f, mmap_mode="r")
            except (OSError, ValueError, EOFError) as e:
                raise Stop(1, f"{f}: {e}") from None

    def freeze(self):
        """What the job rests on, by content; the same as at its first start and as in every other job of this folder."""
        need, h = needs(self.p, self.job), lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
        x = {k: self.p[k] for k in ("binary_sha256", "rule", "tree_form_earth", "score_years") if k in need}
        x |= {k: h(self.p[k]) for k in ("base_t42", "base_t21") if k in need}
        x |= {f"worlds.{k}": h(f) for k, f in self.p["worlds"].items() if f"worlds.{k}" in need}
        if "state_t42" in need:
            x["state_t42"] = hashlib.sha256("".join(h(f) for f in sorted(self.p["state_t42"].iterdir())).encode()).hexdigest()
        for f in sorted(self.p["out"].glob("*/plan.json")):
            old = json.loads(f.read_text())
            bad = [k for k in x if k in old and old[k] != x[k]]
            if bad:
                raise Stop(7, f"not the plan of {f}: {', '.join(bad)}; take another \"out\"")
        note(self.d / "plan.json", x)

    def go(self):
        sha = hashlib.sha256(self.p["binary"].read_bytes()).hexdigest()
        if sha != self.p["binary_sha256"]:
            raise Stop(7, f"binary has checksum {sha}")
        self.freeze()
        before, year = self.start_state()
        if self.job == "score":
            for _ in range(self.p["score_years"]):
                year += 1
                before = self.piece(year, before) / "restart"
            return self.say("all years done; nothing is read yet")
        form = "gdd_a11" if self.job not in EARTH else self.p["tree_form_earth"]
        pieces, seen = [], 0
        while True:
            year += 1
            q = self.piece(year, before)
            before = q / "restart"
            n, waiting = jumps_in(before)
            if waiting or n == seen:
                continue
            if n != seen + 1:
                raise Stop(1, f"{q.name}: {n} jumps, expected {seen + 1}")
            seen = n
            pieces.append(q)
            cover, log, end, result = decide(self.p, pieces, form)
            np.save(q / "cover.npy", np.array(result))
            if cover is not None:
                set_cover(before, q / "restart_mean", cover, grid_of(q)[0])
                before = q / "restart_mean"
            note(q / "jump.json", log)
            self.say(f"jump {n}: " + json.dumps(log))
            if end:
                np.save(self.d / "cover.npy", np.array(result))
                note(self.d / "result.json", {"end": end, "year": year, "restart": str(before), "jumps": n, **log})
                return self.say(f"{end.upper()} after {n} jumps; score with tools/veg_compare.py --cover {self.d / 'cover.npy'}; nothing is read yet")

    def run(self):
        self.d.mkdir(parents=True, exist_ok=True)
        lock = self.lock = open(self.d / "lock", "w")  # the model holds it too: no second one beside it if this program is killed
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print(f"{self.job} is at work already")
            return 8
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, self.signal)
        (self.d / "pid").write_text(str(os.getpid()))
        try:
            self.go()
            return 0
        except Stop as e:
            self.say(str(e))
            return e.code
        finally:
            (self.d / "pid").unlink(missing_ok=True)


def main(a):
    if len(a) < 2 or a[0] not in ("check", "case", "run", "status"):
        print(__doc__)
        return 7
    try:
        p = read_plan(a[1], a[2] if a[0] in ("case", "run") and len(a) > 2 else None)
        if a[0] == "check":
            for j in jobs(p):
                make_case(p, j, 0.0, 365.25)
            print("plan complete, cases made for:", " ".join(jobs(p)))
        elif a[0] == "status":
            for j in jobs(p):
                f = p["out"] / j / "done.txt"
                if f.exists():
                    print(f"{Runner(p, j).seconds() / 3600:.1f} h  {f.read_text().splitlines()[-1]}")
        elif len(a) != {"case": 5, "run": 3}[a[0]]:
            raise Stop(7, "see the usage at the top of this file")
        elif a[0] == "case":
            y, o = int(a[3]), orbit_days(p, a[2])
            pathlib.Path(a[4]).write_text(make_case(p, a[2], (y - 1) * o, y * o))
        else:
            return Runner(p, a[2]).run()
    except Stop as e:
        print(e)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
