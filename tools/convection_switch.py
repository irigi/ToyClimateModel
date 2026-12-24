#!/usr/bin/env python3
"""Columns of docs/plans/convection-switch-test.md (question 289): write the cases, read them, give the plan's words.

    tools/convection_switch.py write {unchanged|changed} DIR      # DIR/*.toml, *.way and DIR/bomex.sh
    SWITCH_DIR=DIR RAYON_NUM_THREADS=3 nice -n 19 cargo test --release -p toyclim-core --lib -- \\
        --ignored columns_of_the_convection_switch
    cargo build --release -p toyclim-core --example bomex; sh DIR/bomex.sh
    tools/convection_switch.py read {unchanged|changed} DIR REF   # REF: folder that holds out/sea-air (large-eddy files, B1.csv)

`changed` is read only if DIR/unchanged.ok exists, which reading `unchanged` writes when every row of the plan's section 5 holds.
"""
import pathlib
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bomex_read as B  # noqa: E402

EXITS = ["no buoyancy", "no rain", "mixed", "no warming", "trigger", "deep"]
KEYS = {"as is": "", "T": "bl_trigger_rh = 0.0", "M": 'shallow = "shallower"', "TM": 'bl_trigger_rh = 0.0\nshallow = "shallower"'}
STEPS, STARTS, DAYS = (15, 7.5), 4, 300
SHOWERS = ("S5", "S2")
CURED, NOT, UND = "cured", "does not cure", "undecided"
RHO_SFC = 1.166


# ---------------------------------------------------------------- the cases
def once(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def sea(col):
    x = (ROOT / "cases/bench/p3_rce/rce_400.toml").read_text()
    x = once(once(x, "planetary_albedo = 0.3\n", ""), 'length = "2922day"', f'length = "{DAYS}day"')
    x = once(x, "mixed_layer_depth = 2.0", "mixed_layer_depth = 2.0\nfixed = true")
    return x + ('\n[clouds]\nscheme = "diagnostic"\n' if col == "S2" else "")


def name(col, change, dt, start=None):
    return f"{col}_{change.replace(' ', '')}_{dt:g}" + ("" if start is None else f"_{start}")


def changes(what, col):
    if what == "unchanged":
        return ["as is"]
    return ["T", "M", "TM"] + (["R"] if col == "S2" else [])


def write(what, d):
    d.mkdir(parents=True, exist_ok=True)
    for col in SHOWERS:
        for change in changes(what, col):
            for dt in STEPS:
                for i in range(STARTS):
                    x = once(once(sea(col), 'dt = "30min"', f'dt = "{dt}min"'), "t_air = 290.0", f"t_air = {290 + 0.01 * i:.2f}")
                    tomllib.loads(x)
                    f = d / f"{name(col, change, dt, i)}.toml"
                    way = f"{10800 if change == 'R' else 0}\n{KEYS.get(change, '')}"
                    for g, t in ((f, x), (f.with_suffix(".way"), way)):
                        assert not g.exists() or g.read_text() == t, f"{g} exists and differs"
                        g.write_text(t)
    lines = ["set -e"]
    for change in changes(what, "BOMEX"):
        for dt in STEPS:
            f = d / name("BOMEX", change, dt)
            lines.append(f"{ROOT}/target/release/examples/bomex {f}.csv --dt {60 * dt:g} --keys '{KEYS[change].replace(chr(10), ';')}' --exits {f}.exits")
    (d / "bomex.sh").write_text("\n".join(lines) + "\n")
    print(len(list(d.glob("*.toml"))), "sea cases in the folder;", len(lines) - 1, "BOMEX runs in bomex.sh")


# ---------------------------------------------------------------- the showers
def events(on):
    """First step and length of every run of True."""
    x = np.diff(np.concatenate([[0], on.astype(int), [0]]))
    a, b = np.flatnonzero(x == 1), np.flatnonzero(x == -1)
    return a, b - a


def shower_numbers(on, rain, dt):
    a, n = events(on)
    total = rain[on].sum()
    short = sum(rain[i:i + k].sum() for i, k in zip(a, n) if k <= 2)
    return dict(on=on.mean(), events=len(a), short=short / total if total > 0 else 0.0,
                hours=len(on) * dt / 60 / len(a) if len(a) else np.inf, length=n.mean() if len(a) else 0.0)


def shower_word(x, y):
    """Plan, section 3; x at 15 min, y at 7.5 min."""
    if min(x["on"], y["on"]) >= 0.9:
        return CURED, "rains at every step or nearly"
    if min(x["on"], y["on"]) == 0:
        return NOT, "convection gone"
    if min(x["events"], y["events"]) < 20:
        return UND, "fewer than 20 events"
    r = y["hours"] / x["hours"]
    if min(x["short"], y["short"]) >= 0.5 and r <= 0.6:
        return NOT, f"r {r:.2f}"
    if max(x["short"], y["short"]) <= 0.25 and r >= 0.9:
        return CURED, f"r {r:.2f}"
    return UND, f"r {r:.2f}"


def one_word(words):
    return words[0] if len(set(words)) == 1 else UND


def named_exit(shares):
    """The exit with at least 90 % of the steps without deep convection, at both steps; else 'several'."""
    got = set()
    for s in shares:
        rest = s[:5].sum()
        got.add(EXITS[int(s[:5].argmax())] if rest > 0 and s[:5].max() >= 0.9 * rest else ("none" if rest == 0 else "several"))
    return got.pop() if len(got) == 1 else "several"


def exit_line(s):
    return ", ".join(f"{n} {x:.3f}" for n, x in zip(EXITS, s) if x > 0)


class Sea:
    def __init__(self, d, col, change, dt, start):
        f = d / f"{name(col, change, dt, start)}.names"
        head, res = f.read_text().splitlines()[:2]
        n = head.split()
        x = np.fromfile(f.with_suffix(".f32"), "<f4").astype(float).reshape(-1, len(n))
        assert len(x) == round(200 * 1440 / dt), f"{f}: {len(x)} steps"
        self.x = dict(zip(n, x.T))
        self.energy, self.water, self.secs = map(float, res.split())
        exits = self.x["exit"].astype(int)
        self.shares = np.bincount(exits, minlength=6) / len(exits)
        self.showers = shower_numbers(exits == 5, self.x["precip_conv"], dt)
        self.mean = {k: v.mean() * (86400 if k.startswith("precip") else 1) for k, v in self.x.items() if k not in ("exit", "cloud_rain")}
        if "clt" in self.x:
            self.mean["steps with convective cloud"] = float((self.x["cloud_rain"] > 0).mean())


def read_sea(d, col, change):
    runs = {dt: [Sea(d, col, change, dt, i) for i in range(STARTS)] for dt in STEPS}
    both = [shower_word(x.showers, y.showers) for x, y in zip(runs[15], runs[7.5])]
    word = one_word([w for w, _ in both])
    where = named_exit([np.mean([r.shares for r in runs[dt]], 0) for dt in STEPS])
    print(f"\n{col}, {change}: {word.upper()}  ({'; '.join(sorted({t for _, t in both}))}; words of the starts: {', '.join(w for w, _ in both)}); exit in the pauses: {where}")
    for dt in STEPS:
        r = runs[dt]
        s = {k: np.mean([x.showers[k] for x in r]) for k in r[0].showers}
        print(f"   {dt:g} min: on {s['on']:.3f}, {s['events']:.0f} events, length {s['length']:.2f} steps, spacing {s['hours']:.2f} h "
              f"= {s['hours'] * 60 / dt:.1f} steps, share in short events {s['short']:.2f}; largest residual "
              f"{max(x.energy for x in r):.0e} W/m2, {max(x.water for x in r):.0e} kg/m2/s; {max(x.secs for x in r):.0f} s")
        print("      exits: " + exit_line(np.mean([x.shares for x in r], 0)))
        print("      " + ", ".join(f"{k} {np.mean([x.mean[k] for x in r]):.3f}" for k in r[0].mean))
    return dict(word=word, exit=where, runs=runs)


def shows_showers(r):
    """'Does not cure' because it showers, not because convection is gone."""
    return r["word"] == NOT and all(x.showers["on"] > 0 for runs in r["runs"].values() for x in runs)


# ---------------------------------------------------------------- BOMEX
def bomex_word(flux, rain, lo, hi):
    """Plan, section 3: fluxes at 1605 and 2538 m [1e-5 m/s], rain [mm/day], the band at 1605 m."""
    f2, f3 = flux
    if f2 < lo or rain >= 0.27:
        return NOT
    if f2 <= hi and f3 < lo:
        return CURED
    return UND


def bomex_numbers(f, dt, L):
    a = np.genfromtxt(f"{f}.csv", delimiter=",", names=True)
    a = a.reshape(-1, int(a["k"].max()) + 1)
    z = np.sort(a[0]["z_low"])[2:6]
    t = a[4:7]
    kappa = 287.04 / 1004.64
    flux = []
    for h in t:
        o = np.argsort(h["z_low"])
        rho = h["p"] / (B.RD * h["theta"] * (h["p"] / 1e5) ** kappa * (1 + 0.608 * h["q"]))
        m = np.argsort(h["z_mid"])
        flux.append(np.interp(z, h["z_low"][o][1:], h["flux"][o][1:]) / np.interp(z, h["z_mid"][m], rho[m]))
    flux = 1e5 * np.mean(flux, 0)
    q = []
    for h in a[5:7]:
        w = (h["p"] / h["theta"])[-2:] * (h["z_low"][-3:-1] - h["z_low"][-2:])  # the two lowest layers, wherever they end
        q.append(1e3 * (w * h["q"][-2:]).sum() / w.sum())
    k = int(np.abs(a[6]["z_mid"] - 1243).argmin())
    us = float(t["ustar"][:, 0].mean())
    rain = float(t["rain"][:, 0].mean()) * 86400
    F = {n: np.interp(z, m["zb"], m["flux"]) for n, m in L.items()}
    words, bands = [], []
    for names in (list(L), [n for n in L if n != "mpi"]):
        x = np.array([F[n][2] for n in names])
        dl = abs(us / 0.28 - 1)
        lo, hi = x.min() * (1 - dl), x.max() * (1 + dl)
        words.append(bomex_word(flux[2:], rain, lo, hi))
        bands.append((lo, hi))
    lines = pathlib.Path(f"{f}.exits").read_text().splitlines()[1:]
    e = [EXITS.index(x.split(",")[1]) for x in lines]
    n = round(60 / dt)
    assert len(e) == 24 * n, f"{f}: {len(e)} steps"
    # the judged hours 3-6, and all of the first six
    shares = np.bincount(e[3 * n:6 * n], minlength=6) / (3 * n)
    return dict(z=z, flux=flux, q=float(np.mean(q)), q1243=1e3 * float(a[6]["q"][k]), z1243=float(a[6]["z_mid"][k]), rain=rain, ustar=us,
                word=one_word(words), band=bands[0], shares=shares, first=EXITS[e[0]])


def read_bomex(d, change, L):
    r = {dt: bomex_numbers(d / name("BOMEX", change, dt), dt, L) for dt in STEPS}
    word = one_word([r[dt]["word"] for dt in STEPS])
    where = named_exit([r[dt]["shares"] for dt in STEPS])
    print(f"\nBOMEX, {change}: {word.upper()}; exit without deep convection: {where}")
    for dt, x in r.items():
        print(f"   {dt:g} min: {x['word']}; flux at " + ", ".join(f"{z:.0f} m {v:.2f}" for z, v in zip(x["z"], x["flux"]))
              + f" (band at 1605 m {x['band'][0]:.2f} to {x['band'][1]:.2f}); rain {x['rain']:.3f} mm/day; u* {x['ustar']:.3f}")
        print(f"      q lowest two layers {x['q']:.2f}, at {x['z1243']:.0f} m {x['q1243']:.2f} g/kg; first step: {x['first']}; hours 3-6: {exit_line(x['shares'])}")
    return dict(word=word, exit=where, runs=r)


# ---------------------------------------------------------------- the plan's sections 4 and 5
def origin(w):
    """w[column][change] = word. Returns the outcome of section 4 (the exits are held against it by hand)."""
    def cures(change, cols):
        return all(w[c][change] == CURED for c in cols)

    def fails(change, cols):
        return all(w[c][change] == NOT for c in cols)

    for a in ("T", "M"):
        if cures(a, ("BOMEX", *SHOWERS)):
            return f"SHOWN: {a} alone cures all three"
    for a, b in (("T", "M"), ("M", "T")):
        if cures(a, SHOWERS) and fails(a, ("BOMEX",)) and cures(b, ("BOMEX",)) and fails(b, SHOWERS):
            return f"REFUTED: {a} cures the showers only, {b} BOMEX only"
    faults = (("the showers", SHOWERS), ("BOMEX", ("BOMEX",)))
    none = [n for n, cols in faults if all(fails(c, cols) for c in ("T", "M", "TM"))]
    pair = [n for n, cols in faults if cures("TM", cols) and not any(cures(a, (c,)) for a in ("T", "M") for c in cols)]
    also = f"; only both together cure {' and '.join(pair)}" if pair else ""
    if none:
        return f"REFUTED IN PART: no switch cures {' or '.join(none)}{also}"
    return "UNDECIDED" + also


def check_rules():
    """The words on made-up series, and the outcomes on made-up words."""
    def series(spacing, length, steps):
        on = np.arange(steps) % spacing < length
        return on, on * 1.0

    def num(spacing, length, dt):
        return shower_numbers(*series(spacing, length, round(200 * 1440 / dt)), dt)

    assert shower_word(num(12, 1, 15), num(12, 1, 7.5))[0] == NOT  # one step, spacing counted in steps
    assert shower_word(num(24, 8, 15), num(48, 16, 7.5))[0] == CURED  # two hours long, spacing in hours
    assert shower_word(num(1, 1, 15), num(1, 1, 7.5))[0] == CURED  # rain without pause
    assert shower_word(num(12, 1, 15), num(24, 1, 7.5))[0] == UND  # one step, but spacing in hours
    assert shower_word(num(12, 1, 15), num(10, 0, 7.5)) == (NOT, "convection gone")
    assert shower_word(num(9000, 1, 15), num(9000, 1, 7.5))[0] == UND  # three events
    assert events(np.array([1, 1, 0, 1], bool))[1].tolist() == [2, 1]
    assert named_exit([np.array([0, 0.05, 0, 0, 0.85, 0.1])] * 2) == "trigger"
    assert named_exit([np.array([0, 0.4, 0, 0, 0.5, 0.1])] * 2) == "several"

    def table(**x):
        return {c: dict(zip(("T", "M", "TM"), v)) for c, v in x.items()}

    c, n, u = CURED, NOT, UND
    assert origin(table(BOMEX=(c, n, c), S5=(c, n, c), S2=(c, n, c))).startswith("SHOWN")
    assert origin(table(BOMEX=(n, c, c), S5=(c, n, c), S2=(c, n, c))).startswith("REFUTED:")
    assert origin(table(BOMEX=(n, n, n), S5=(c, n, c), S2=(c, n, c))).startswith("REFUTED IN PART")
    assert origin(table(BOMEX=(n, n, n), S5=(n, n, n), S2=(n, n, n))).endswith("the showers or BOMEX")
    assert origin(table(BOMEX=(n, u, u), S5=(c, n, c), S2=(c, n, c))) == "UNDECIDED"
    assert origin(table(BOMEX=(u, n, c), S5=(c, n, c), S2=(c, n, c))) == "UNDECIDED; only both together cure BOMEX"
    assert origin(table(BOMEX=(n, c, c), S5=(c, n, c), S2=(u, n, c))) == "UNDECIDED"


def models_through_the_rule(L, z):
    """Each large-eddy model against the band of all, as a run whose friction velocity is the paper's."""
    F = {n: np.interp(z, m["zb"], m["flux"]) for n, m in L.items()}
    lo, hi = min(f[2] for f in F.values()), max(f[2] for f in F.values())
    return {n: bomex_word(f[2:], 0.0, lo, hi) for n, f in F.items()}


def read(what, d, ref):
    check_rules()
    B.ROOT = ref
    L = B.les()
    ok = d / "unchanged.ok"
    if what == "changed" and not ok.exists():
        sys.exit("the unchanged model has not passed section 5 of the plan yet")
    res = {c: {} for c in ("BOMEX", *SHOWERS)}
    for change in ["as is"] + (changes("changed", "S2") if what == "changed" else []):
        if change != "R":
            res["BOMEX"][change] = read_bomex(d, change, L)
        for col in SHOWERS:
            if change != "R" or col == "S2":
                res[col][change] = read_sea(d, col, change)
    if what == "unchanged":
        x = res["BOMEX"]["as is"]["runs"][15]
        old = [float(f"{v:.2f}") for v in (x["q"], *x["flux"])]
        models = models_through_the_rule(L, x["z"])
        rows = {
            "S5 shows the showers, every start, both steps": shows_showers(res["S5"]["as is"]),
            "S2 shows the showers, every start, both steps": shows_showers(res["S2"]["as is"]),
            "BOMEX has no flux at 1605 m, both steps": res["BOMEX"]["as is"]["word"] == NOT,
            "BOMEX at 15 min is B1 to the byte": (d / f"{name('BOMEX', 'as is', 15)}.csv").read_bytes() == (ref / "out/sea-air/bomex/B1.csv").read_bytes(),
            f"the numbers of B1 come out again {old}": old == [16.72, 4.75, 4.52, 0.0, 0.0],
            f"every large-eddy model is 'cured' {models}": set(models.values()) == {CURED},
        }
        print()
        for k, v in rows.items():
            print(("holds   " if v else "FAILS   ") + k)
        if all(rows.values()):
            ok.write_text("section 5 of docs/plans/convection-switch-test.md holds\n")
        else:
            ok.unlink(missing_ok=True)
        return
    print("\nCommon origin, by section 4: " + origin({c: {k: v["word"] for k, v in x.items()} for c, x in res.items()}))
    print("Exits as is, to be held against it: " + ", ".join(f"{c} {x['as is']['exit']}" for c, x in res.items()))
    print("\nClouds from 3 h of rain, S2, against as is (limits 1 W/m2, cover 0.01):")
    for dt in STEPS:
        a, b = ([r.mean for r in res["S2"][k]["runs"][dt]] for k in ("as is", "R"))
        diff = {k: np.mean([y[k] - x[k] for x, y in zip(a, b)]) for k in a[0]}
        print(f"   {dt:g} min: " + ", ".join(f"{k} {v:+.3f}" for k, v in diff.items()) + f", net {diff['asr'] - diff['olr']:+.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "write":
        write(sys.argv[2], pathlib.Path(sys.argv[3]).resolve())
    else:
        read(sys.argv[2], pathlib.Path(sys.argv[3]).resolve(), pathlib.Path(sys.argv[4]).resolve())
