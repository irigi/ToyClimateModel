#!/usr/bin/env python3
"""Checks of the information run of question 425 (docs/plans/investigation-item1.md, 6.1).
Exit code 3: a setting or stop rule is broken; any other code but 0: the check itself failed, nothing is said about the run.

  item1_p98_check.py case NEW.toml OLD.toml       the case files differ in tau_q and in output keys only
  item1_p98_check.py steady DIR1 ... DIR5         the five blocks' two halves within 0.3 K in the planet's T_s; exit code 4 if not
  item1_p98_check.py run DIR CONTROL [short]      settings as the program read them, key by key against the control;
                                                  the constant in DIR's own restart; stop rules (not with `short`)
"""
import json
import sys
import tomllib
from pathlib import Path

import numpy as np

KEY, OLD, NEW = "tau_q", 0.01001, 0.1001
FREE = ("description", "length", "climatology.")  # act on the output only


class Broken(Exception):
    """A setting or a stop rule is not as section 6.1 asks."""


def flat(x, at=""):
    if isinstance(x, dict):
        return {k: v for n, y in x.items() for k, v in flat(y, f"{at}.{n}" if at else n).items()} or {at: {}}
    return {at: x}


def compare(new, old):
    """The keys that differ, {key: (control, new)}; refuses anything but tau_q old -> new and output keys."""
    a, b = flat(new), flat(old)
    d = {k: (b.get(k, "absent"), a.get(k, "absent")) for k in sorted(set(a) | set(b)) if a.get(k, "absent") != b.get(k, "absent")}
    acts = {k: v for k, v in d.items() if not k.startswith(FREE)}
    if len(acts) != 1 or not next(iter(acts)).endswith("radiation." + KEY) or next(iter(acts.values())) != (OLD, NEW):
        raise Broken(f"not the one change (control, new): {acts}")
    return acts, sorted(set(d) - set(acts)), len(set(a) | set(b))


def report(new, old, what):
    acts, free, n = compare(new, old)
    print(f"{what}: {n} keys compared, acting difference {acts}, output only: {', '.join(free) or 'none'}")


def stop_rules(d):
    """Courant number, budget residual, energy closure, and the planet's daily mean T_s."""
    h = json.loads((d / "run_health.json").read_text())
    c = d / "climatology"
    t = np.load(c / "heat_terms.npy", mmap_mode="r").sum(axis=0, dtype=float)
    ts = np.atleast_1d(np.genfromtxt(d / "diagnostics.csv", delimiter=",", names=True)["ts"])
    x = (h["courant_max"]["value"], np.abs(np.load(c / "heat_storage.npy") - t).max() * 86400,
         abs(h["closure"]["energy_atm_W_m2"]), ts.max())
    print("Courant {:.3f} (0.8), residual {:.1e} K/day (0.01), energy closure {:.3f} W/m2 (0.3), planet's T_s at most {:.1f} K (300)".format(*x))
    return x[0] <= 0.8 and x[1] <= 0.01 and x[2] <= 0.3 and x[3] <= 300


def steady(dirs):
    """True if T_s of the two halves of five blocks (500 daily rows, days from the folder names) differs by 0.3 K at most."""
    end = int(dirs[-1].name[1:])
    x = np.concatenate([np.atleast_1d(np.genfromtxt(d / "diagnostics.csv", delimiter=",", names=True)[["time_s", "ts"]]) for d in dirs])
    day = x["time_s"] / 86400
    if len(day) != 500 or np.abs(day - np.arange(end - 499, end + 1)).max() > 0.01:
        raise ValueError(f"daily rows of days {end - 500}-{end}: {len(day)}, from {day[0]:.2f} to {day[-1]:.2f}")
    d = x["ts"][250:].mean() - x["ts"][:250].mean()
    print(f"days {end - 500}-{end}: T_s of the two halves differs by {d:+.2f} K (limit 0.3)")
    return bool(abs(d) <= 0.3)


def main(a):
    if a[:1] == ["case"] and len(a) == 3:
        report(*(tomllib.loads(Path(p).read_text()) for p in a[1:]), "case files")
    elif a[:1] == ["run"] and len(a) in (3, 4):
        d, ctl = Path(a[1]), Path(a[2])
        load = lambda p: json.loads(p.read_text())["config"]
        report(load(d / "meta.json"), load(ctl / "meta.json"), "settings as read")
        report(load(d / "restart/restart.json"), load(ctl / "restart/restart.json"), "restart written")
        if len(a) == 3 and not stop_rules(d):
            raise Broken("a stop rule is broken")
    elif a[:1] == ["steady"] and len(a) == 6:
        if not steady([Path(p) for p in a[1:]]):
            raise SystemExit(4)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Broken as e:
        print(e)
        sys.exit(3)
