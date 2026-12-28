#!/usr/bin/env python3
"""The globe without convection's humidity trigger, against the same days with it (docs/plans/convection-trigger.md, section 8; question 294).

    tools/trigger_globe.py control GATE ON15 ON7 READING       the cases, and last night's numbers of the old pair again
    tools/trigger_globe.py read GATE ON15 ON7 OFF15 OFF7       the reading

Nothing is written. Information only: no limits, no verdicts. READING is the saved output of tools/globe_step_year.py read.
"""
import contextlib
import io
import json
import pathlib
import sys
import tomllib

import numpy as np

import globe_step_year as old
from hadley_ref import cells as by_sign
from scorecard import streamfunction

REGIONS = ("globe", "sea 20S-20N", "land 20S-20N")
STEPS = {"15 min": 96, "7.5 min": 192}
DAYS = np.arange(old.PAIR[0] + 5, old.PAIR[1] + 1, 5)  # snapshots of the same 50 days
CASES = {"trigger_off_15": ("twin_15", {"convection.bl_trigger_rh"}), "trigger_off_7": ("year_7", {"convection.bl_trigger_rh", "length"})}


# ---- numbers from every step ------------------------------------------------------------------------------------------------
def rows(b, m):
    """name -> function of a choice of blocks; every value is a mean over those blocks."""
    g = {n: b.get(n, m) for n in b.names}
    out = {}

    def add(name, series):
        out[name] = lambda i, s=series: s[i].mean()

    add("net at the top [W/m2]", g["asr"] - g["olr"])
    add("sunlight absorbed", g["asr"])
    add("  clear sky", g["asr_cs"])
    add("  cloud from humidity", g["asr_noconv"] - g["asr_cs"])
    add("  convective cloud", g["asr"] - g["asr_noconv"])
    add("longwave out", g["olr"])
    add("  clear sky ", g["olr_cs"])
    add("  cloud from humidity ", g["olr_noconv"] - g["olr_cs"])
    add("  convective cloud ", g["olr_call"] - g["olr_noconv"])
    add("  surface after the call", g["olr"] - g["olr_call"])
    add("convective rain [mm/day]", 86400 * g["precip_conv"])
    add("all rain [mm/day]", 86400 * (g["precip_conv"] + g["precip_ls"]))
    add("steps with convection [%]", 100 * g["conv_on"])
    out["shower length [min]"] = lambda i: g["conv_on"][i].mean() / g["showers_begun"][i].mean() * 1440 / b.per_day
    # steps over beginnings is too long where it rains across the edges of the window; the shares below show whether that matters
    ended = [n for n in b.names if n.startswith("ended_")]
    for n, t in zip(ended, ("1 step", "2 steps", "3-4 steps", "5-8 steps", "9 steps or more")):
        out[f"  showers ended after {t} [%]"] = lambda i, n=n: 100 * g[n][i].mean() / sum(g[k][i].mean() for k in ended)
    whole = b.x[:, b.names.index("conv_on")] > 1 - 1e-6
    add("  area raining in every step of a block [%]", 100 * (whole * old.W * m).sum((1, 2)) / (old.W * m).sum())
    add("convective cover [%]", 100 * g["cc_conv"])
    add("total cover [%]", 100 * g["clt"])
    add("  added by convective cloud", 100 * (g["clt"] - g["clt_noconv"]))
    add("  the same from the 2 h mean rain", 100 * (g["clt_cmean"] - g["clt_noconv"]))
    add("cloud water [g/m2]", 1e3 * g["clwvi"])
    for k, t in old.EXITS.items():
        add(f"exit, all steps: {t} [%]", 100 * g[f"conv_exit_{k}"])
    for k, t in old.EXITS.items():
        out[f"exit, stops: {t} [%]"] = lambda i, k=k: 100 * g[f"stopped_by_{k}"][i].mean() / sum(g[f"stopped_by_{n}"][i].mean() for n in old.EXITS)
    return out


def value(f, n):
    """A number and twice its standard error, leaving out one 5-day block at a time (for a plain mean: the usual error)."""
    every = np.arange(n)
    x = np.array([f(np.delete(every, k)) for k in every])
    return f(every), 2 * np.sqrt((n - 1) / n * ((x - x.mean()) ** 2).sum())


def table(runs, reg):
    """runs: (trigger, step) -> Blocks."""
    n = len(next(iter(runs.values())).x)
    first, last = np.arange(n // 2), np.arange(n // 2, n)
    for r in REGIONS:
        got = {k: rows(b, reg[r]) for k, b in runs.items()}
        print(f"\n### {r}: with the trigger -> without it, difference ± 2 standard errors over the 5-day blocks | first half, second half of the 50 days")
        for name in next(iter(got.values())):
            line = f"   {name:46s}"
            for s in STEPS:
                on, off = got["on", s][name], got["off", s][name]
                d, e = value(lambda i: off(i) - on(i), n)
                line += f"  {s}: {on(np.arange(n)):8.3f} -> {off(np.arange(n)):8.3f}  {d:+8.3f} ± {e:6.3f} | {off(first) - on(first):+7.2f} {off(last) - on(last):+7.2f} "
            print(line)
        print(f"### {r}: 7.5 minus 15 min, with the trigger, without it, and without minus with")
        for name in next(iter(got.values())):
            f = {t: (lambda i, t=t: got[t, "7.5 min"][name](i) - got[t, "15 min"][name](i)) for t in ("on", "off")}
            f["change"] = lambda i: f["off"](i) - f["on"](i)
            print(f"   {name:46s}  " + "   ".join("{:+8.3f} ± {:6.3f}".format(*value(f[k], n)) for k in f))


# ---- the circulation, from the 5-day maps ---------------------------------------------------------------------------------------
def cells(run, per_day, days):
    """Strength of the N and the S cell at sigma 0.7 [1e10 kg/s], from the mean of the snapshots. By sign (tools/hadley_ref.py), because in
    January and February the winter cell reaches across the equator and a maximum per hemisphere would count it twice."""
    meta = json.loads((run / "meta.json").read_text())
    lat = np.asarray(meta["grid"]["lat"])
    sigma = np.asarray(meta["sigma"])
    half = np.concatenate([[0.0], 0.5 * (sigma[1:] + sigma[:-1]), [1.0]])
    v, ps = (np.mean([np.load(run / f"fields/{n}_{round(d * per_day):06d}.npy").astype(float) for d in days], 0) for n in ("v", "ps"))
    psi = streamfunction(v.mean(-1), half, lat, ps.mean(-1), meta["planet"]["radius"], meta["planet"]["gravity"])
    c = by_sign(psi[np.argmin(np.abs(half - 0.7))], np.degrees(lat))
    return np.array([c["pos_1e10_kg_s"], c["neg_1e10_kg_s"], c["pos_lat"], c["neg_lat"]])


def same_season(back):
    """The snapshots nearest to the same days of the year, `back` years earlier."""
    return 5 * np.round((DAYS - back * old.YEAR) / 5)


def circulation(gate, runs):
    print(f"\n### Hadley cells N / S [1e10 kg/s], {len(DAYS)} maps of days {DAYS[0]:g}-{DAYS[-1]:g}")
    years = np.array([cells(gate, 96, same_season(k)) for k in range(1, 6)])
    print("   gate (trigger on, 15 min), same season of years 2-6: " + "; ".join(f"{a:.2f} / {b:.2f}" for a, b, *_ in years[::-1]))
    e = old.T4 * years.std(0, ddof=1) * np.sqrt(2)
    print(f"   scatter of a difference between two such 50-day means (95 %, from those five years): {e[0]:.2f} / {e[1]:.2f}")
    for k, (run, per_day) in runs.items():
        a, b, x, y = cells(run, per_day, DAYS)
        print(f"   trigger {k[0]:3s} {k[1]:8s} {a:.2f} / {b:.2f}, at {x:.0f} / {y:.0f} degrees")
    t = old.table(gate)
    net = [old.rate(t, old.PAIR[0] - k * old.YEAR, old.PAIR[1] - k * old.YEAR) for k in range(5, 0, -1)]
    print("\n### Same 50 days in the gate's years 2-6, globe [W/m2]; scatter of a difference between two such means (95 %)")
    day = t["time_s"] / 86400
    for name, x in (("net, every step", net), *((f"{n}, ten moments (upper estimate)", [np.interp(same_season(k), day, t[n]).mean() for k in range(5, 0, -1)]) for n in ("asr", "olr"))):
        print(f"   {name:36s} " + ", ".join(f"{v:.2f}" for v in x) + f"; scatter {old.T4 * np.std(x, ddof=1) * np.sqrt(2):.2f}")


# ---- controls --------------------------------------------------------------------------------------------------------------------
def flat(t, head=""):
    out = {}
    for k, v in t.items():
        out |= flat(v, f"{head}{k}.") if isinstance(v, dict) else {head + k: v}
    return out


def check_cases():
    for name, (partner, want) in CASES.items():
        a, b = (flat(tomllib.loads((old.CASES / f"{n}.toml").read_text())) for n in (partner, name))
        differ = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        print(f"{name} against {partner}: " + "; ".join(f"{k}: {a.get(k, 'not given')} -> {b.get(k, 'not given')}" for k in sorted(differ)))
        assert differ == want, differ ^ want


def check_runs(runs):
    """The settings each run wrote down: the trigger and the step of its place, one binary, and run against partner nothing else but the length."""
    meta = {k: json.loads((run / "meta.json").read_text()) for k, run in runs.items()}
    ran = {k: flat(m["config"]) for k, m in meta.items()}
    trigger = "physics.convection.bl_trigger_rh"
    for (t, step), c in ran.items():
        assert c.get(trigger) == (0.0 if t == "off" else None), (t, step, c.get(trigger))  # not given = the default, 0.85
        assert c["dt"] == 86400 / STEPS[step], (t, step, c["dt"])
        if t == "off":
            p = ran["on", step]
            differ = {k for k in p.keys() | c.keys() if p.get(k) != c.get(k)}
            print(f"run without the trigger against its partner, {step}, as the binary wrote it down: " + "; ".join(f"{k}: {p.get(k)} -> {c.get(k)}" for k in sorted(differ)))
            assert {trigger} <= differ <= {trigger, "length"}, differ
    binaries = {m["git_hash"] for m in meta.values()}
    assert len(binaries) == 1, binaries
    print(f"binary of all {len(runs)} runs: {binaries.pop()}")


def control(gate, on15, on7, reading):
    check_cases()
    check_runs({("on", "15 min"): on15, ("on", "7.5 min"): on7})
    reg = old.regions(gate)
    pair = {"15 min, 50 days": old.Blocks(on15, 96, *old.PAIR), "7.5 min, same days": old.Blocks(on7, 192, *old.PAIR)}
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        old.showers(pair, reg), old.cloud(pair, reg), old.exits(pair, reg)
    saved = set(reading.read_text().splitlines())
    lines = [x for x in text.getvalue().splitlines() if x.startswith("   ")]
    missing = [x for x in lines if x not in saved]
    print(f"last night's reading: {len(lines) - len(missing)} of {len(lines)} lines again, letter for letter")
    worst = 0.0
    for r in REGIONS:
        for b in pair.values():
            mine, everything = rows(b, reg[r]), np.arange(len(b.x))
            theirs = old.parts(b, reg[r], "noconv", 1)
            for name, x in (("  convective cloud", theirs["sunlight"]), ("  convective cloud ", -theirs["longwave"]), ("  added by convective cloud", 100 * theirs["cover"])):
                worst = max(worst, abs(mine[name](everything) - x.mean()))
                worst = max(worst, abs(value(mine[name], len(x))[1] - old.err(x)))
            total = sum(mine[k](everything) for k in ("  clear sky", "  cloud from humidity", "  convective cloud"))
            worst = max(worst, abs(total - mine["sunlight absorbed"](everything)))
            total = sum(mine[k](everything) for k in ("  clear sky ", "  cloud from humidity ", "  convective cloud ", "  surface after the call"))
            worst = max(worst, abs(total - mine["longwave out"](everything)))
    print(f"new rows against the old tool's, values and errors, and parts against sums: largest difference {worst:.1e}")
    a, b = (rows(x, reg["globe"]) for x in pair.values())
    for name in ("longwave out", "sunlight absorbed", "convective rain [mm/day]"):
        print("7.5 minus 15 min, globe, {}: {:+.2f} ± {:.2f}".format(name, *value(lambda i: b[name](i) - a[name](i), len(DAYS))))
    print("section 12 of docs/plans/time-step-convergence.md has: +1.6 ± 1.0, +1.2 ± 0.8, -0.11 ± 0.04")
    sys.exit(int(bool(missing) or not lines or worst > 1e-9))


def read(gate, on15, on7, off15, off7):
    check_cases()
    runs = {("on", "15 min"): on15, ("on", "7.5 min"): on7, ("off", "15 min"): off15, ("off", "7.5 min"): off7}
    check_runs(runs)
    table({k: old.Blocks(r, STEPS[k[1]], *old.PAIR) for k, r in runs.items()}, old.regions(gate))
    circulation(gate, {k: (r, STEPS[k[1]]) for k, r in runs.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    todo = {"control": (control, 4), "read": (read, 5)}
    if a and a[0] in todo and len(a) == todo[a[0]][1] + 1:
        todo[a[0]][0](*(pathlib.Path(x) for x in a[1:]))
    else:
        sys.exit(__doc__)
