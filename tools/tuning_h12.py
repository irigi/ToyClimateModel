#!/usr/bin/env python3
"""Second look at the 12 h smoothing with the constants of x787 (question 457; docs/plans/earth-tuning-12h-again.md).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/tuning_h12.py plan        # makes out/tuning/h12_start and the set out/tuning/h12; starts nothing, overwrites nothing
    TUNING_SET=h12 bash cases/bench/tuning/run.sh start          # only on the coordinator's word
    $P tools/tuning_h12.py beside NAME=LEFT_OUT:YEAR,YEAR,... [NAME=...]   # printed only: driest land by year, Courant numbers ("-" = none left out)
    $P tools/tuning_h12.py rainmap DIR_12H DIR_2P4H      # printed only: T21, error of the rain map year by year, years 14 to 18

T42: 12 h, 15 min, from the end of year 16 of the 12 h start run, which had a step of 10 min. The model reckons its time as steps x dt and refuses a
restart of another step, so the record gets 15 min and steps x 10/15, and the older of the two saved states of the leapfrog is put 15 min back
instead of 10, on the straight line through the two (as tools/restart_regrid.py does; here it lies beyond the saved one). Humidity that would fall below zero there is set to zero. Everything else is copied.
T21: 12 h, 20 min, from the state in which the 12 h start run began, the twin of the one of `win_t21`: nothing is changed in it.
"""
import json
import os
import pathlib
import shutil
import sys

import numpy as np

import tuning_rounds as tr
import tuning_start as ts

NEW = tr.out("h12_start") / "t42"
SRC = tr.START / "t42_12h/y16/restart"
C42, C21 = ("start_t42_12h_15min", 43200.0, 900.0), ("start_t21_12h", 43200.0, 1200.0)


def older(src, name, r):
    """The older level at r times its distance from the newer one."""
    new, old = (np.load(src / f"{n}.npy") for n in (name.replace("prev_", "curr_"), name))
    x = new + r * (old - new)
    return np.maximum(x, 0.0) if "gtracer" in name else x  # no negative humidity, as in tools/restart_regrid.py


def record(src, dt):
    j = json.loads((src / "restart.json").read_text())
    r = dt / j["config"]["dt"]
    steps = j["scalars"]["steps"] / r
    if (j["config"]["dt"], j["config"]["diffusion"]["tau"], j["config"]["diffusion"].get("conserve_energy"), steps) != (600.0, 43200.0, True, round(steps)):
        raise SystemExit(f"{src}: not the restart of the plan")
    j["scalars"]["steps"], j["config"]["dt"] = steps, dt
    return j, r


def longer_step(src, out, dt):
    j, r = record(src, dt)
    new = out.with_name(out.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(src, new)
    for n in j["arrays"]:
        if n.startswith("prev_"):
            np.save(new / f"{n}.npy", older(src, n, r).astype(np.load(src / f"{n}.npy", mmap_mode="r").dtype))
    (new / "restart.json").write_text(json.dumps(j, indent=2))
    new.rename(out)


def check(src, out, dt):
    j, r = record(src, dt)
    if json.loads((out / "restart.json").read_text()) != j or {p.name for p in out.iterdir()} != {p.name for p in src.iterdir()}:
        raise SystemExit("the record or the list of files differs")
    moved = cut = 0
    for n in j["arrays"]:
        if n.startswith("prev_"):
            a, b, c = (np.load(d / f"{k}.npy") for d, k in ((out, n), (src, n), (out, n.replace("prev_", "curr_"))))
            line, wet = c + r * (b - c), "gtracer" in n
            if not np.allclose(a, np.where(line < 0, 0.0, line) if wet else line, rtol=1e-9, atol=1e-12 * abs(c).max()) or (wet and a.min() < 0):
                raise SystemExit(f"{n} is not where it should be")
            cut += int((line < 0).sum()) if wet else 0
            moved += 1
        elif ts.sha(out / f"{n}.npy") != ts.sha(src / f"{n}.npy"):
            raise SystemExit(f"{n} differs")
    print(f"{out}: {len(j['arrays'])} arrays, {moved} of the older time level moved from 600 to {dt:.0f} s back ({cut} cells of humidity set from below zero to zero), the others equal to {src}; day {j['scalars']['steps'] * dt / 86400}")


def lanes():
    tr.finished(tr.START / "t42_12h", (14, 15, 16))
    tr.finished(tr.START / "t21_12h", (13,))
    knobs = json.loads((tr.out("r1") / "lanes.json").read_text())["r1_x787"]["knobs"]
    more = json.loads((tr.out("more") / "lanes.json").read_text())
    if any(more[k]["knobs"] != knobs for k in ("win_more", "win_t21")):
        raise SystemExit("the constants are not those of the winner's runs")
    return {"h12_t42": tr.lane(C42, NEW, 16, 4, True, 4, knobs), "h12_t21": tr.lane(C21, tr.START / "t21_12h/state", 12, 6, True, 1, knobs)}


def plan():
    if tr.out("h12").exists():
        raise SystemExit("out/tuning/h12 is there already; nothing is overwritten")
    if not NEW.exists():
        NEW.parent.mkdir(exist_ok=True)
        longer_step(SRC, NEW, C42[2])
    check(SRC, NEW, C42[2])
    tr.plan("h12", lanes)
    with open(tr.out("h12") / "run.sha256", "a") as f:  # not in the frozen list of the start runs; the run script checks it at every start
        for p in (f"cases/bench/tuning/{C42[0]}.toml", "tools/tuning_h12.py"):
            f.write(f"{ts.sha(ts.ROOT / p)}  {p}\n")


def beside(runs):
    import tuning_score as sc
    for word in runs:
        name, _, y = word.partition("=")
        left, _, read = y.partition(":")
        read = [pathlib.Path(p).resolve() for p in read.split(",")]
        if any(json.loads((p / "meta.json").read_text())["config"]["truncation"] != 42 for p in read):
            raise SystemExit(f"{name}: T42 runs only; at T21 tools/tuning_limits.py t21 gives these rows")
        d = [sc.driest(p) for p in read]
        print(f"{name}: year, rain mm/yr, humidity on rainless days, largest horizontal and vertical Courant number, steps above 0.8")
        for p, v in zip(([pathlib.Path(left).resolve()] if left != "-" else []) + read, ([None] if left != "-" else []) + d):
            h = json.loads((p / "run_health.json").read_text())
            print(f"  {p.name}: " + ("left out, left out" if v is None else f"{v['rain']:.1f}, {v['humidity']:.4f}") + f", {h['courant_max']['value']:.3f}, {h['vertical_courant_max']['value']:.3f}, {h['steps_above_warn']}")
        rain, q = (float(np.mean([v[k] for v in d])) for k in ("rain", "humidity"))
        print("  " + sc.both_rain(rain, len(d)))
        lim = sc.dry_humidity(len(d))
        print(f"  driest land, humidity {q:.4f}: 0.347 alone: {'kept' if q <= sc.DRY_RH else 'LOST'}; {lim:.4f} (in force): {'kept' if q <= lim else 'LOST'}")
    print("information only: the verdict is that of tools/tuning_limits.py and tools/tuning_score.py")


def rainmap(a, b):
    """1 - correlation of the rain map with GPCP for each of the years 14 to 18 alone, by the function of the frozen T21 rule."""
    import tuning_limits  # noqa: F401  first: it limits the threads
    import earth_smoothing_t21 as e2
    dirs = [pathlib.Path(d).resolve() for d in (a, b)]
    for d, tau in zip(dirs, (43200.0, 8640.0)):
        tr.finished(d, range(13, 19))
        for y in range(14, 19):
            c = json.loads((d / f"y{y}/meta.json").read_text())["config"]
            if (c["truncation"], c["diffusion"]["tau"]) != (21, tau):
                raise SystemExit(f"{d}/y{y}: T{c['truncation']} with {c['diffusion']['tau'] / 3600:g} h, not T21 with {tau / 3600:g} h")
    x, z = (np.array([e2.scores([e2.load(d / f"y{y}")])["rain map"] for y in range(14, 19)]) for d in dirs)
    print("rain map at T21, 1 - correlation, each year alone: year, 12 h, 2.4 h, 12 h less 2.4 h")
    for y, p, q in zip(range(14, 19), x, z):
        print(f"  {y}: {p:.3f}, {q:.3f}, {p - q:+.3f}")
    d = x - z
    s = d.std(ddof=1)
    print(f"  mean {x.mean():.3f}, {z.mean():.3f}, {d.mean():+.3f}; spread of the five differences {s:.3f}, chance error of their mean {s / len(d) ** 0.5:.3f}")
    print("information only: the verdict is read on the mean map of the five years (tools/tuning_limits.py t21), whose error is smaller than the mean of the years'")


if __name__ == "__main__":
    os.chdir(ts.ROOT)
    if sys.argv[1:] == ["plan"]:
        plan()
    elif sys.argv[1:2] == ["beside"] and sys.argv[2:]:
        beside(sys.argv[2:])
    elif sys.argv[1:2] == ["rainmap"] and len(sys.argv) == 4:
        rainmap(*sys.argv[2:])
    else:
        raise SystemExit(__doc__)
