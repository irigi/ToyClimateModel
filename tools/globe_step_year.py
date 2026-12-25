#!/usr/bin/env python3
"""The globe at 7.5 against 15 min (docs/plans/time-step-convergence.md, sections 10 and 11; questions 285, 287).

    tools/globe_step_year.py cases                       write cases/bench/timestep/*.toml from the gate's case
    tools/globe_step_year.py same RUN_A RUN_B            are the two runs the same, bit for bit? (controls)
    tools/globe_step_year.py read GATE YEAR TWIN         the reading: YEAR at 7.5 min, TWIN at 15 min

Everything is read, nothing is written but the cases. Rules and limits are those of the plan.
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "cases/bench/timestep"
START = 2191.5  # day of the gate's restart
DROP, YEAR = 30.0, 365.25
FIRST, LAST = START + DROP, START + DROP + YEAR
PAIR = (2200.0, 2250.0)  # days of the comparison of the two steps from every step (whole 5-day blocks)
BASE_NET = 2.84  # mean of the gate's years 2-6 (section 10)
ROOM = (-1.98 - BASE_NET, 4.02 - BASE_NET)  # N1 of docs/tuning.md, seen from the gate
SMALL = 1.0
T4 = 2.776  # 95 %, t with 4 degrees of freedom
MEANS = ["olr", "asr", "olr_cs", "asr_cs", "clt", "clwvi", "cc_conv", "cwp_conv", "precip_conv", "precip_ls", "olr_nc", "asr_nc",
         "olr_call", "olr_noconv", "asr_noconv", "clt_noconv", "olr_cmean", "asr_cmean", "clt_cmean", "conv_active", "conv_exit_cape", "conv_exit_pq", "conv_exit_pt", "conv_exit_rh"]


def once(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def cases():
    base = (ROOT / "cases/bench/q56/t42_earth_default.toml").read_text()
    base = base[base.index("schema = 2"):]
    CASES.mkdir(parents=True, exist_ok=True)
    stats = 'step_stats = { every = "5day", means = [%s] }\n' % ", ".join(f'"{m}"' for m in MEANS)
    for name, dt, length, start, what in (
            ("year_7", "7.5min", LAST, FIRST, "the year at 7.5 min"),
            ("twin_15", "15min", START + 60, PAIR[0], "the twin of 60 days at 15 min")):
        t = once(base, 'dt = "15min"', f'dt = "{dt}"')
        t = once(t, 'length = "2191.5day"', f'length = "{length:g}day"')
        t = once(t, 'output_every = "5day"', 'output_every = "5day"\ndiagnostics_every = "6h"')
        i = t.index('description = "')
        t = t[:i] + f'description = "Question 285: {what}, continued from the gate of question 56"' + t[t.index("\n", i):]
        t = once(t, "cre_split = true\n", 'cre_split = true\n# diagnostic only (questions 285, 287): two more radiation calls, fed back nowhere\nconv_probe = "2h"\n')
        t = once(t, 'budget_sigma = 0.87\n', 'budget_sigma = 0.87\nexit_probe = true\n')
        t = once(t, 'start = "365.25day"', f'start = "{start:g}day"')
        t = t.rstrip("\n") + "\n" + stats
        head = (f"# Question 285, section 10 of docs/plans/time-step-convergence.md: {what}.\n"
                "# cases/bench/q56/t42_earth_default.toml but for the step, the length and diagnostics; made by tools/globe_step_year.py.\n")
        (CASES / f"{name}.toml").write_text(head + t)
        print(CASES / f"{name}.toml")


def same(a, b):
    """Every array of the last output step both runs have, the restarts if both are of one step, and the shared rows of the table.
    What is missing on one side is named, and it is said if no array of the state itself (t, q, ps or a restart) was among them."""
    a, b = pathlib.Path(a), pathlib.Path(b)
    bad, n = [], 0
    names = [{f.name for f in (r / "fields").glob("*_[0-9]*.npy")} for r in (a, b)]
    steps = [{x.rsplit("_", 1)[1] for x in s} for s in names]
    both = steps[0] & steps[1]
    here = [{x for x in s if x.rsplit("_", 1)[1] in both} for s in names]
    pairs = [f"fields/{x}" for x in sorted(here[0] & here[1])]
    kinds = [sorted({x.rsplit("_", 1)[0] for x in p - q}) for p, q in (here, here[::-1])]
    print(f"{len(both)} shared output steps; fields only in the first run: {kinds[0] or 'none'}; only in the second: {kinds[1] or 'none'}")
    at = [json.loads((r / "restart/restart.json").read_text())["scalars"]["steps"] if (r / "restart/restart.json").exists() else None for r in (a, b)]
    state = {"t", "q", "ps"} <= {x.rsplit("_", 1)[0] for x in here[0] & here[1]}
    if at[0] is not None and at[0] == at[1]:
        x, y = ({f.name for f in (r / "restart").glob("*.npy")} for r in (a, b))
        bad += [f"restart/{f}: only in one run" for f in sorted(x ^ y)]
        pairs += [f"restart/{f}" for f in sorted(x & y)]
        state = state or bool(x & y)
    else:
        print(f"restarts of different steps {at}: not compared")
    for f in pairs:
        x, y = np.load(a / f), np.load(b / f)
        if f.endswith("physics_memory.npy") and x.size != y.size:
            print("physics_memory: another size (blocks of the probe), not compared")
            continue
        n += 1
        if x.tobytes() != y.tobytes():
            bad.append(f)
    ta, tb = table(a), table(b)
    rows = np.intersect1d(ta["step"], tb["step"])
    rows = rows[rows > 0]
    cols = [c for c in ta if c in tb]
    print(f"columns in one table only: {sorted(set(ta) ^ set(tb)) or 'none'}")
    for c in cols:
        x, y = (t[c][np.isin(t["step"], rows)] for t in (ta, tb))
        if not np.array_equal(x, y, equal_nan=True):
            bad.append(f"diagnostics: {c}")
    ok = bool(not bad and n and len(rows))
    print(f"{n} arrays and {len(rows)} rows of {len(cols)} columns compared: {('SAME' if state else 'SAME, output only: no array of the state itself was compared') if ok else 'DIFFERENT' if bad else 'NOTHING COMPARED'}")
    print("\n".join(bad[:20]))
    sys.exit(not ok)


def table(run, kind=float):
    rows = [x.split(",") for x in (pathlib.Path(run) / "diagnostics.csv").read_text().splitlines()]
    return {n: np.array([r[i] for r in rows[1:]], kind) for i, n in enumerate(rows[0])}


# ---- areas ----------------------------------------------------------------------------------------------------------------
def grid():
    mu, w = np.polynomial.legendre.leggauss(64)
    lat = np.degrees(np.arcsin(mu[::-1]))
    return lat, np.repeat(w[::-1][:, None] / w.sum() / 128, 128, 1)


LAT, W = grid()


def regions(gate):
    land = np.load(sorted((gate / "fields").glob("land_*.npy"))[0]).reshape(64, 128)
    lat = np.repeat(LAT[:, None], 128, 1)
    r = {"globe": np.ones((64, 128), bool), "sea 20S-20N": (abs(lat) < 20) & (land == 0), "land 20S-20N": (abs(lat) < 20) & (land > 0.5)}
    for a, b in ((-90, -60), (-60, -20), (-20, 20), (20, 60), (60, 90)):
        r[f"{a}..{b}"] = (lat > a) & (lat < b)
    return r


def mean(x, m):
    return float((x * W * m).sum() / (W * m).sum())


# ---- 1. the balance ---------------------------------------------------------------------------------------------------------
def rate(t, a, b, name="cum_toa_net"):
    """Mean of a running total between two days, global mean per square metre."""
    d = t["time_s"] / 86400
    assert d[0] <= a + 1e-9 and d[-1] >= b - 1e-6, (d[0], a, b, d[-1])
    v = np.interp([a, b], d, t[name])
    return (v[1] - v[0]) / ((b - a) * 86400) / AREA


AREA = 4 * np.pi * 6.37122e6**2


def spread_of_years(x):
    """Error (95 %) of one new year against the mean of the gate's five."""
    return T4 * np.std(x, ddof=1) * np.sqrt(1 + 1 / len(x))


def verdict_net(d, e):
    if d - e >= ROOM[1] or d + e <= ROOM[0]:
        return "MATTERS: leaves the tuning's window"
    if abs(d) + e <= SMALL:
        return "does not matter"
    return "between: noticeable or not decided; not outside the window for certain"


def verdict(d, e):
    return "changes" if abs(d) - e >= SMALL else "does not matter" if abs(d) + e <= SMALL else "undecided"


def balance(gate, year):
    g, y = table(gate), table(year)
    years = np.array([rate(g, (k - 1) * YEAR, k * YEAR) for k in range(2, 7)])
    new = rate(y, FIRST, LAST)
    d, e = new - years.mean(), spread_of_years(years)
    print("## 1. Net at the top, every step [W m-2]")
    print("gate at 15 min, years 2-6: " + ", ".join(f"{x:.2f}" for x in years) + f"; mean {years.mean():.2f}")
    print(f"year at 7.5 min: {new:.2f}; difference {d:+.2f} ± {e:.2f}; room of the window {ROOM[0]:+.2f} to {ROOM[1]:+.2f}")
    print(f"VERDICT: {verdict_net(d, e)}")
    f = [rate(g, (k - 1) * YEAR, k * YEAR, "cum_fixer") * 86400 for k in range(2, 7)]
    print(f"humidity moved by the fixers [mm/day]: gate {min(f):.4f} to {max(f):.4f}, year {rate(y, FIRST, LAST, 'cum_fixer') * 86400:.4f}")


# ---- 2. fields ----------------------------------------------------------------------------------------------------------------
def snaps(run, name, per_day, a, b):
    """5-day snapshots of a field within (a, b] days."""
    out = []
    for f in sorted((run / "fields").glob(f"{name}_[0-9]*.npy")):
        day = int(f.stem.rsplit("_", 1)[1]) / per_day
        if a < day <= b and abs(day / 5 - round(day / 5)) < 1e-9:
            out.append(np.load(f).astype(float))
    assert len(out) >= 72, (run, name, len(out))
    return np.mean(out, 0)


def error_of(n, single, clim, r, m):
    """Error of field n over region m from the gate's single years. All snapshots are at 00 UTC and the model's solar day is not exactly
    86400 s, so the sunlit half drifts over the years: away from the globe the sunlight is taken as a share of the clear-sky sunlight
    of the same moment. For clear-sky sunlight itself nothing is known there."""
    if n not in single:
        return float("nan")
    each = [mean(x, m) for x in single[n]]
    if r == "globe" or n in ("olr", "olr_cs", "lw cloud effect", "clt", "clwvi", "precip"):
        return spread_of_years(each)
    if n in ("asr", "sw cloud effect"):
        clear = [mean(x, m) for x in single["asr_cs"]]
        return spread_of_years([a / b for a, b in zip(each, clear)]) * mean(clim["asr_cs"][0], m)
    return float("nan")


def fields(gate, year, reg):
    print("\n## 2. Fields: mean of the 6-hourly maps, year (7.5 min) minus gate (15 min, years 2-6); error from the gate's single years.\nThese come from 73 snapshots each, all at one hour, so the error is an upper estimate: a verdict that is given holds, 'undecided' may be too careful")
    print("verdict only for radiation (1 W m-2); the limits of section 3 are written beside the rest")
    clim = {}
    for n in ("olr", "asr", "olr_cs", "asr_cs", "clt", "clwvi", "precip", "pw", "precip_conv", "precip_ls", "ts"):
        clim[n] = [np.load(r / f"climatology/mean_{n}.npy").astype(float).reshape(64, 128) for r in (gate, year)]
    single = {}
    for n in ("olr", "asr", "olr_cs", "asr_cs", "clt", "clwvi", "precip"):
        single[n] = [snaps(gate, n, 96, (k - 1) * YEAR, k * YEAR).reshape(64, 128) for k in range(2, 7)]
    derived = {"lw cloud effect": ("olr_cs", "olr"), "sw cloud effect": ("asr", "asr_cs"), "net": ("asr", "olr")}
    for n, (a, b) in derived.items():
        clim[n] = [x - y for x, y in zip(clim[a], clim[b])]
        single[n] = [x - y for x, y in zip(single[a], single[b])]
    limit = {"clt": 0.01, "clwvi": None, "precip": None, "pw": None}
    scale = {"clwvi": 1e3, "precip": 86400, "precip_conv": 86400, "precip_ls": 86400}
    for r, m in reg.items():
        print(f"\n{r}")
        for n in ("net", "olr", "asr", "olr_cs", "asr_cs", "lw cloud effect", "sw cloud effect", "clt", "clwvi", "pw", "precip", "precip_conv", "precip_ls", "ts"):
            g, y = (scale.get(n, 1) * mean(x, m) for x in clim[n])
            e = scale.get(n, 1) * error_of(n, single, clim, r, m)
            radiation = n in ("olr", "asr", "olr_cs", "asr_cs") or n.endswith("effect")
            lim = limit.get(n, 0) if limit.get(n, 0) is not None else abs(g) * {"clwvi": 0.05, "precip": 0.05, "pw": 0.02}[n]
            word = "error not known" if radiation and np.isnan(e) else verdict(y - g, e) if radiation else "(verdict: part 1)" if n == "net" and r == "globe" else f"limit {lim:.3g}" if lim else ""
            print(f"   {n:16s} {g:9.3f} -> {y:9.3f}   {y - g:+8.3f} ± {e:.3f}   {word}")
    sig = np.array(json.loads((gate / "meta.json").read_text())["sigma"])
    print("\nby level, globe and sea 20S-20N (5-day snapshots): change ± error of cloud cover, T [K], RH")
    g = {n: [snaps(gate, n, 96, (k - 1) * YEAR, k * YEAR).reshape(-1, 64, 128) for k in range(2, 7)] for n in ("cl", "t", "rh")}
    y = {n: snaps(year, n, 192, FIRST, LAST).reshape(-1, 64, 128) for n in g}
    for r in ("globe", "sea 20S-20N"):
        print(r)
        for k, s in enumerate(sig):
            if s < 0.05:
                continue
            line = f"   σ {s:.3f}"
            for n in g:
                x = [mean(v[k], reg[r]) for v in g[n]]
                line += f"   {n} {mean(y[n][k], reg[r]) - np.mean(x):+.4f} ± {spread_of_years(x):.4f}"
            print(line)


# ---- 3. every step: showers and the convective cloud ------------------------------------------------------------------------------
class Blocks:
    def __init__(self, run, per_day, a, b):
        self.per_day, rows = per_day, []
        for f in sorted((run / "step_stats").glob("block_*.json")):
            j = json.loads(f.read_text())
            end = j["last_step"] / per_day
            if end - j["steps"] / per_day >= a - 1e-9 and end <= b + 1e-9:
                assert j["steps"] == 5 * per_day, (f, j["steps"])
                rows.append(np.load(f.with_suffix(".npy")).astype(float))
                self.names = j["names"]
        assert len(rows) == round((b - a) / 5), (run, len(rows), a, b)
        self.x = np.array(rows)

    def get(self, name, m):
        """[block] area mean."""
        x = self.x[:, self.names.index(name)]
        return (x * W * m).sum((1, 2)) / (W * m).sum()


def err(x):
    """Twice the standard error over the 5-day blocks."""
    return 2 * np.std(x, ddof=1) / np.sqrt(len(x))


def showers(runs, reg):
    print("\n## 3a. Showers, from every step (a shower: consecutive steps with convective rain)")
    for r in ("globe", "sea 20S-20N", "land 20S-20N"):
        print(r)
        for name, b in runs.items():
            on, cloud, begun = (b.get(n, reg[r]).mean() for n in ("conv_on", "conv_cloud_on", "showers_begun"))
            ended = np.array([b.get(n, reg[r]).mean() for n in b.names if n.startswith("ended_")])
            rain = 86400 * b.get("precip_conv", reg[r]).mean()
            per_day = begun * b.per_day
            print(f"   {name:22s} steps with convection {on:.4f}, with convective cloud {cloud:.4f}; showers per day {per_day:.2f}, "
                  f"mean length {on / begun:.2f} steps = {on / begun * 24 / b.per_day:.2f} h, water each {rain / per_day:.3f} mm; "
                  "length 1, 2, 3-4, 5-8, 9+: " + ", ".join(f"{100 * x:.0f}" for x in ended / ended.sum()) + " %")


EXITS = {"cape": "no buoyancy", "pq": "no rain (P_q <= 0)", "pt": "no warming (P_T <= 0)", "rh": "humidity trigger"}


def exits(runs, reg):
    print("\n## 3d. Which test stops the convection: share of all steps | of the stops (own leapfrog chain had convection two steps before) [%]")
    for r in reg:
        for name, b in runs.items():
            ran = 100 * b.get("conv_active", reg[r]).mean()
            every = [100 * b.get(f"conv_exit_{k}", reg[r]).mean() for k in EXITS]
            assert abs(ran + sum(every) - 100) < 1e-3, (r, name, ran, every)
            end = np.array([b.get(f"stopped_by_{k}", reg[r]).mean() for k in EXITS])
            print(f"   {r:13s} {name:22s} ran {ran:.1f}; " + ", ".join(f"{t} {x:.1f} | {100 * y:.1f}" for t, x, y in zip(EXITS.values(), every, end / end.sum())))


PARTS = {
    "3b. The present convective cloud: its part of the balance (call minus call without it)": ("noconv", 1),
    "3c. Convective cloud from the 2 h mean rain instead of the present one (instantaneous sketch)": ("cmean", -1),
}


def parts(b, m, kind, sign):
    lw = sign * (b.get(f"olr_{kind}", m) - b.get("olr_call", m))  # held back = warming
    sw = sign * (b.get("asr", m) - b.get(f"asr_{kind}", m))
    return {"longwave": lw, "sunlight": sw, "net": lw + sw, "cover": sign * (b.get("clt", m) - b.get(f"clt_{kind}", m))}


def cloud(runs, reg):
    for title, (kind, sign) in PARTS.items():
        print(f"\n## {title}; warming positive [W m-2], ± 2 standard errors over 5-day blocks")
        for r in reg:
            got = {}
            for name, b in runs.items():
                got[name] = parts(b, reg[r], kind, sign)
                print(f"   {r:13s} {name:22s} " + "  ".join(f"{k} {v.mean():+.3f} ± {err(v):.3f}" for k, v in got[name].items()))
            a, b = (got[n] for n in list(runs)[:2])
            print(f"   {r:13s} {'7.5 minus 15 min':22s} " + "  ".join(f"{k} {(b[k] - a[k]).mean():+.3f} ± {err(b[k] - a[k]):.3f}" for k in a))


def read(gate, year, twin):
    gate, year, twin = (pathlib.Path(x) for x in (gate, year, twin))
    reg = regions(gate)
    balance(gate, year)
    fields(gate, year, reg)
    whole = (np.ceil(FIRST / 5) * 5, np.floor(LAST / 5) * 5)
    runs = {"15 min, 50 days": Blocks(twin, 96, *PAIR), "7.5 min, same days": Blocks(year, 192, *PAIR),
            "7.5 min, the year": Blocks(year, 192, *whole)}
    showers(runs, reg)
    cloud(runs, reg)
    exits(runs, reg)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["cases"]:
        cases()
    elif a[:1] == ["same"] and len(a) == 3:
        same(*a[1:])
    elif a[:1] == ["read"] and len(a) == 4:
        read(*a[1:])
    else:
        sys.exit(__doc__)
