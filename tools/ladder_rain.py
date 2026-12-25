#!/usr/bin/env python3
"""The rain rule of the Earth ladder, steps 3a and 3b on step 1 (docs/plans/earth-ladder.md, section 5): the construction of
"Question 142 (ii)" with its limits taken from years 8 and 9 of step 1. Measuring is tools/rain_evap_pair.py's, unchanged.

    python tools/ladder_rain.py offline          # expected loss of falling rain, both forms, on the air of step 1's year 8
    python tools/ladder_rain.py limits           # E, its chance error and every limit -> docs/plans/earth-ladder-rain-limits.json
    python tools/ladder_rain.py score RUN        # the rule on years 8 and 9 of RUN, with the rows beside it

The two years of the control lie in two folders of equal length; every number is their mean. Self-test: tools/test_ladder_rain.py.
"""
import argparse
import json
import pathlib

import rain_evap_pair as pair  # first: it limits the threads
import water_budget as wb
import numpy as np

import rain_evap_general as general

CONTROL = {8: wb.ROOT / "out/ladder/sea/years", 9: wb.ROOT / "out/ladder/sea/year9"}
LIMITS = wb.ROOT / "docs/plans/earth-ladder-rain-limits.json"
CLASS = pair.CLASS
# The scatter of single years of this class [mm/yr], seven years of the frozen Earth, and the width of the humidity: from "Question 142
# (ii)", kept because step 1 has too few years to measure them anew (section 5)
SCATTER, RH_RISE = 31.0, 0.024
# What the time step alone does between 20S and 20N, 15 -> 7.5 min (docs/plans/time-step-convergence.md, section 12) [W m-2]
STEP_CHANGE = {"olr": 3.0, "olr_cs": 1.5, "asr": 2.7}
TROPICS = {"olr": ("outgoing longwave", 1, "W m-2"), "olr_cs": ("clear-sky longwave", 1, "W m-2"), "asr": ("absorbed sunlight", 1, "W m-2"),
           "precip": ("rain", 86400, "mm/day"), "precip_conv": ("convective rain", 86400, "mm/day"), "evap": ("evaporation", 86400, "mm/day")}


# ---- the rule ---------------------------------------------------------------------------------------------------------
def construct(rain, gpcp, rh, years):
    """Limits from the control's rain and humidity on rainless days (means over its `years`), as in "Question 142 (ii)": E = excess over
    GPCP, chance error of the difference of a two-year mean and the control's mean, limits in whole mm/yr as there."""
    e, chance = rain - gpcp, SCATTER * (1 / 2 + 1 / years) ** 0.5
    return {"rain": rain, "GPCP": gpcp, "E": e, "chance error": chance, "judgeable": bool(e >= 2 * chance),
            "main cause at most": round(rain - e / 2), "not the main cause above": round(rain - e / 5), "humidity": rh, "humidity rise at most": RH_RISE}


def verdict(lim, rain, rh):
    if not lim["judgeable"]:
        return "not judgeable on this control"
    if rain <= lim["main cause at most"]:
        return "Main cause" if rh - lim["humidity"] <= lim["humidity rise at most"] else "Moved, not removed"
    return "Not the main cause" if rain > lim["not the main cause above"] else "Contributes"


def within_step(name, change):
    """A change between 20S and 20N smaller than that of the time step."""
    return name in STEP_CHANGE and abs(change) < STEP_CHANGE[name]


# ---- measuring --------------------------------------------------------------------------------------------------------
def mean(a, b):
    """Mean of two results of pair.measure, entry by entry; yes/no rows: met in both years; lists by year are joined."""
    if isinstance(a, dict):
        if a.keys() != b.keys():
            raise SystemExit(f"the two years hold different rows: {sorted(a.keys() ^ b.keys())}")
        return {k: mean(a[k], b[k]) for k in a}
    if isinstance(a, bool):
        return a and b
    if isinstance(a, list):
        return a + b
    if isinstance(a, str):
        return f"{a} + {b}"
    return 0.5 * (a + b)


def tropics(runs):
    """Means between 20S and 20N, all surfaces: {row: [value of each run]}."""
    lat, lon, w, *_ = wb.observed()
    m = np.broadcast_to((np.abs(lat) < 20)[:, None], w.shape)
    return {n: [pair.cm(np.load(pathlib.Path(r) / f"climatology/mean_{n}.npy").astype(float) * c, m, w) for r in runs] for n, (_, c, _) in TROPICS.items()}


def control():
    k = mean(*(pair.measure(r, [y]) for y, r in CONTROL.items()))
    k["tropics"] = tropics(CONTROL.values())
    return k


def limits():
    k = control()
    x = k["regions"][CLASS]
    lim = construct(x["rain"], x["gpcp"], x["rh"], len(CONTROL))
    lim |= {"rain by year": [pair.cm(np.load(r / "climatology/mean_precip.npy").astype(float) * wb.YEAR, wb.observed()[5][CLASS], wb.observed()[2]) for r in CONTROL.values()],
            "humidity by year": x["rh_years"]["24 h"]}
    LIMITS.write_text(json.dumps({"runs": {str(y): str(r.relative_to(wb.ROOT)) for y, r in CONTROL.items()}, "limits": lim, "control": strip(k)}, indent=1, default=float) + "\n")
    for n, v in lim.items():
        print(f"{n}: {v}")
    print("JUDGEABLE" if lim["judgeable"] else "NOT JUDGEABLE ON THIS CONTROL: E is smaller than twice its chance error; no run")
    for n, d in k["regions"].items():
        print(f"  {n}: rain {d['rain']:.0f}, GPCP {d['gpcp']:.0f}, |ln| {abs(np.log(d['rain'] / d['gpcp'])):.2f}, large-scale formed {d['large-scale formed']:.0f}, convective {d['convective']:.0f}, evaporation {d['evaporation']:.0f}, humidity {d['rh']:.3f}")
    print(f"  global rain {k['global_rain']:.3f} mm/day")
    show_tropics(k["tropics"], None)


def strip(k):
    """Without local paths."""
    return {n: v for n, v in k.items() if n != "run"}


def show_tropics(old, new):
    for n, (words, _, unit) in TROPICS.items():
        a = np.mean(old[n])
        if new is None:
            print(f"  20S-20N {words}: {a:.2f} {unit} (years {old[n][0]:.2f}, {old[n][1]:.2f})")
            continue
        c = new[n][0] - a
        note = " -> within what the step alone does" if within_step(n, c) else ""
        print(f"  20S-20N {words}: {new[n][0]:.2f} ({a:.2f}), change {c:+.2f} {unit}; the control's two years differ by {abs(old[n][0] - old[n][1]):.2f}" + (f"; the time step does {STEP_CHANGE[n]:+.1f}" if n in STEP_CHANGE else "") + note)


def score(run):
    f = json.loads(LIMITS.read_text())
    lim, k, r = f["limits"], f["control"], pair.measure(run, [8, 9])
    r["tropics"] = tropics([run])
    x = r["regions"][CLASS]
    r["verdict"] = verdict(lim, x["rain"], x["rh"])
    share = (lim["rain"] - x["rain"]) / lim["E"]
    print(f"{run}, years 8 and 9; in brackets: step 1, years 8 and 9\n\nRULE, {CLASS}")
    print(f"  rain {x['rain']:.1f} mm/yr ({lim['rain']:.1f}; limits {lim['main cause at most']} and {lim['not the main cause above']}; every step {x['every step']:.1f})")
    print(f"  share of the excess that goes: {share:.2f} +- {lim['chance error'] / lim['E']:.2f}")
    print(f"  humidity on rainless days {x['rh']:.3f}, rise {x['rh'] - lim['humidity']:+.3f} from {lim['humidity']:.3f} (limit {lim['humidity rise at most']}); by year {np.round(x['rh_years']['24 h'], 3)}")
    print(f"  VERDICT: {r['verdict']}\n\nBESIDE IT, no weight in the verdict\n  global rain {r['global_rain']:.3f} mm/day ({k['global_rain']:.3f}; limit {pair.GLOBAL_MAX}: {'met' if r['global_rain'] <= pair.GLOBAL_MAX else 'NOT met'})")
    for n, v in r["energy"].items():
        print(f"  {n}: {v:.3f} ({k['energy'][n]:.3f})")
    for n, ok in r["energy rows"].items():
        print(f"  {'pass' if ok else 'fail'} ({'pass' if k['energy rows'][n] else 'fail'}) {n}")
    print(f"  water closure {r['water_closure_mm_day']:.1e} mm/day, energy closure {r['energy_closure_W_m2']:.3f} W/m2")
    show_tropics(k["tropics"], r["tropics"])
    print("\nREGIONS [mm/yr]: rain | GPCP | abs. ln(rain/GPCP) | formed large-scale, evaporated on the way, convective, evaporation at the ground | rainless humidity | tas, T of the boundary layer, of the layer above [K]")
    for n, d in r["regions"].items():
        for a, e in ((n, d), ("   step 1", k["regions"][n])):
            loss = e["evaporated"] / e["large-scale formed"]
            print(f"  {a}: {e['rain']:.0f} | {e['gpcp']:.0f} | {abs(np.log(e['rain'] / e['gpcp'])):.2f} | {e['large-scale formed']:.0f}, {e['evaporated']:.0f} ({loss:.0%}), {e['convective']:.0f}, {e['evaporation']:.0f} | {e['rh']:.3f} | {e['tas']:.2f}, {e['T boundary layer']:.2f}, {e['T lower']:.2f}")
    path = pathlib.Path(run).resolve()
    wb.dump({"test": r, "limits": lim}, f"ladder_rain_{path.parent.name}_{path.name}.json")


def offline():
    """The expected loss of both forms, by the pair's code on step 1's year 8; nothing is written over the finished pair's files."""
    wb.dump, old, pair.CONTROL = (lambda *a: None), pair.fall, CONTROL[8]
    for n, f in (("first form (cam3)", old), ("second form (ifs_cy41r2)", general.fall)):
        print(f"\n{n}")
        pair.fall = f
        pair.offline()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("offline")
    s.add_parser("limits")
    s.add_parser("score").add_argument("run")
    o = a.parse_args()
    if o.cmd == "score":
        score(o.run)
    else:
        globals()[o.cmd]()


if __name__ == "__main__":
    main()
