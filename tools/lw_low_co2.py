#!/usr/bin/env python3
"""Longwave of the semi-gray scheme below 348 ppm CO2, scored in columns against RRTMG (docs/plans/longwave-low-co2.md).

    .rrtmg/bin/python -I tools/lw_low_co2.py reference --states DIR --earth RUN --out DIR     # RRTMG once, saved
    .rrtmg/bin/python -I tools/lw_low_co2.py score --bin BINARY --out DIR [--knobs FILE --before OLD_BINARY]   # a form against it

Clear sky, no other gas than vapour and CO2 (in the scheme and in RRTMG). RRTMG through climlab is only run; nothing is fitted.
Groups: dry (adiabats at 1 % relative humidity), adiabat (75 %), earth (columns of a saved Earth run), hab1 (cold), i4 and i6 (hot
air aloft, from the runs with the fault), cool (the i6 columns with the air above sigma 0.2 at RRTMG's own balance).
Limits: per group and row the largest value of today's form at 348, 400, 560 and 800 ppm in the same columns.
"""
import argparse, json, pathlib, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hot_top_columns as h  # noqa: E402
from calibrate_radiation import l26_half, moist_adiabat  # noqa: E402

LOW, HIGH = (0, 10, 50, 100, 180, 280, 348), (348, 400, 560, 800)
AMOUNTS = sorted(set(LOW + HIGH))
CP = 1039.68
FROZEN = pathlib.Path(__file__).resolve().parent.parent / "docs/plans/longwave-low-co2-limits.json"
FROZEN_COUNT = {0: 36, 10: 28, 50: 22, 100: 19, 180: 19, 280: 16}  # today's form, rows above the limit
BANDS = (("<0.05", 0.0, 0.05), ("0.05-0.2", 0.05, 0.2), ("0.2-0.5", 0.2, 0.5), (">0.5", 0.5, 1.0))
# RRTMG's balance of the i6 column at zero CO2 (docs/plans/hot-top-without-co2.md, tools/hot_top_columns.py --equilibrium), top 13 layers
COOL = [235, 194, 182, 177, 180, 185, 190, 195, 201, 206, 211, 217, 223]


def groups(states, earth):
    half, out = l26_half(), {}
    ad = lambda rh, ts, ps: dict(zip(("p_half", "t", "q"), (np.asarray(x).tolist() for x in moist_adiabat(ts, ps, rh, half)))) | {"ts": float(ts), "gravity": 9.80616}
    out["dry"] = [ad(0.01, t, p) for p in (3e4, 1e5) for t in (230, 260, 290)]
    out["adiabat"] = [ad(0.75, t, p) for p in (3e4, 1e5) for t in (230, 250, 270, 288, 300, 310)]
    run = pathlib.Path(earth)
    last = sorted((run / "fields").glob("t_*.npy"))[-1].stem.split("_")[1]
    v = {k: np.load(run / "fields" / f"{k}_{last}.npy").astype(float) for k in ("t", "q", "ps", "ts")}
    nlat, nlon = v["ts"].shape
    out["earth"] = []
    for n, j in enumerate(np.linspace(1, nlat - 2, 24).astype(int)):  # 24 latitudes, longitudes walked through by the golden angle
        i = int(n * 0.618034 * nlon) % nlon
        out["earth"].append({"p_half": (half * v["ps"][j, i]).tolist(), "t": v["t"][:, j, i].tolist(), "q": v["q"][:, j, i].clip(0).tolist(),
                             "ts": float(v["ts"][j, i]), "gravity": 9.80616})
    for g, n, sub in (("hab1", "hab1", "out/hab1/info/restart"), ("i4", "i4_3000k", "out/info46_crash/b/restart"), ("i6", "i6_s1200", "out/info46/i6_s1200/y05/restart")):
        h.STATES[n] = (pathlib.Path(states) / sub, *h.STATES[n][1:])
        out[g] = [{k: c[k] for k in ("p_half", "t", "q", "ts", "gravity")} for c in h.columns(n)[0][::8]]
    out["cool"] = [c | {"t": COOL + c["t"][13:]} for c in out["i6"]]
    return out


def rrtmg(c, co2):
    """Net downward longwave at the half levels, OLR, down at the ground."""
    c = c | {"s0": 0.0, "mu0": 0.5}
    net, olr = h.rrtmg(c, h.KURUCZ, co2)[1:]
    return np.asarray(net), olr, float(net[-1] + 5.670374419e-8 * c["ts"] ** 4)


def heating(net, c):
    return -np.diff(net) * c["gravity"] / CP / np.diff(c["p_half"]) * 86400


def score(form, ref, cols):
    """rms and largest error of every row for one group and amount."""
    r = {}
    for name, e in (("OLR", [f[1] - x[1] for f, x in zip(form, ref)]), ("down", [f[2] - x[2] for f, x in zip(form, ref)])):
        r[name] = (float(np.sqrt(np.mean(np.square(e)))), float(np.max(np.abs(e))))
    dh = np.array([heating(np.array(f[0]) - np.array(x[0]), c) for f, x, c in zip(form, ref, cols)])
    s = np.array([0.5 * (np.array(c["p_half"][1:]) + np.array(c["p_half"][:-1])) / c["p_half"][-1] for c in cols])
    for n, a, b in BANDS:
        e = dh[(s >= a) & (s < b)]
        r["heat " + n] = (float(np.sqrt(np.mean(e**2))), float(np.max(np.abs(e))))
    return r


def run(binary, cols, co2, knobs):
    c = [x | {"albedo": [0.06, 0.06], "s0": 0.0, "mu0": 0.5, "t_eff": 5772.0, "co2_ppm": float(co2)} for x in cols]
    _, net, olr = h.model(binary, c, knobs)
    return [(n, o, float(n[-1] + 5.670374419e-8 * x["ts"] ** 4)) for n, o, x in zip(net, olr, cols)]


def verdict(res, today, lim, got, got_today, same):
    """The frozen rule of docs/plans/longwave-low-co2.md, section 5, points 1 (columns), 3 and 4: today's form beside the new one."""
    fails, known, below = [], [], [c for c in LOW if c < 348]
    over = lambda x, n, c, r, i: x[n][c][r][i] > lim[n][r][i] + 1e-9
    print("\nPASS RULE (section 5)")
    if not same:
        fails.append("348 ppm and above: not bit for bit today's form")
    for c in below:
        count = [sum(any(over(x, n, c, r, i) for i in (0, 1)) for n in lim for r in lim[n]) for x in (today, res)]
        if count[0] != FROZEN_COUNT[c]:
            sys.exit(f"{c} ppm: today's form has {count[0]} rows above the limit, not the frozen {FROZEN_COUNT[c]}")
        ok = count[1] <= count[0] if c == 280 else count[1] < count[0]
        print(f"{c:>4} ppm: rows above the limit today {count[0]}, now {count[1]} of {sum(map(len, lim.values()))}: {'ok' if ok else 'NOT MET'}")
        if not ok:
            fails.append(f"{c} ppm: number of rows")
        for n in lim:
            for r in lim[n]:
                room, bad = 0.05 if r in ("OLR", "down") else 0.01, [i for i in (0, 1) if over(res, n, c, r, i)]
                if not bad:
                    continue
                way2 = c > 0 and all(over(today, n, c, r, i) and res[n][c][r][i] <= today[n][c][r][i] + room for i in bad)
                f2 = lambda v: f"{v[0]:.2f}/{v[1]:.2f}"
                (known if way2 else fails).append(f"{c} ppm, {n}, {r}: now {f2(res[n][c][r])}, today {f2(today[n][c][r])}, limit {f2(lim[n][r])}")
    for n in ("dry", "adiabat", "earth"):
        o, t = (np.diff([[x[1] for x in g[n][c]] for c in LOW], axis=0) for g in (got, got_today))
        for k, i in zip(*np.where(o > 1e-6)):
            line = f"OLR rises, {n} column {i}, {LOW[k]} to {LOW[k + 1]} ppm: {o[k, i]:.3f} W/m2, today {t[k, i]:.3f}"
            (known if t[k, i] > 1e-6 and o[k, i] <= t[k, i] + 0.05 else fails).append(line)
    for name, x in (("FAILED", fails), ("KNOWN FAULTS, no worse than today's form (not 'passed')", known)):
        print(f"\n{name}: {len(x)}")
        print("\n".join("  " + y for y in x))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["reference", "score"])
    for x in ("states", "earth", "bin", "knobs", "before"):
        ap.add_argument("--" + x)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f = out / "reference.json"
    if a.cmd == "reference":
        g = groups(a.states, a.earth)
        ref = {n: {str(c): [[np.asarray(v).tolist() for v in rrtmg(x, c)] for x in cols] for c in AMOUNTS} for n, cols in g.items()}
        f.write_text(json.dumps({"columns": g, "rrtmg": ref}))
        print({n: len(c) for n, c in g.items()})
        return
    d = json.loads(f.read_text())
    knobs = pathlib.Path(a.knobs).read_text() if a.knobs else ""
    if a.knobs and not knobs.strip():
        sys.exit("--knobs is empty: that is today's form")
    if a.knobs and not a.before:
        sys.exit("--knobs needs --before, the program before the change, for today's form")
    limf = out / "limits.json"

    def evaluate(knobs, binary):
        got = {n: {c: run(binary, cols, c, knobs) for c in AMOUNTS} for n, cols in d["columns"].items()}
        return got, {n: {c: score(got[n][c], d["rrtmg"][n][str(c)], cols) for c in AMOUNTS} for n, cols in d["columns"].items()}
    got, res = evaluate(knobs, a.bin)
    if not a.knobs:  # today's form sets the limits, once
        lim = {n: {r: [max(res[n][c][r][i] for c in HIGH) for i in (0, 1)] for r in res[n][400]} for n in res}
        if limf.exists() and json.loads(limf.read_text()) != lim:
            sys.exit("limits.json exists and differs")
        limf.write_text(json.dumps(lim, indent=1))
    lim = json.loads(FROZEN.read_text())
    if json.loads(limf.read_text()) != lim:
        sys.exit(f"{limf} is not the frozen {FROZEN}")
    miss = 0
    for n in res:
        print(f"\n{n} ({len(d['columns'][n])} columns): rms / largest; * = above the limit")
        print("row             limit          " + " ".join(f"{c:>12}" for c in LOW))
        for r in lim[n]:
            cells = []
            for c in LOW:
                v = res[n][c][r]
                bad = any(v[i] > lim[n][r][i] + 1e-9 for i in (0, 1))
                miss += bad
                cells.append(f"{v[0]:5.2f}/{v[1]:5.2f}{'*' if bad else ' '}")
            print(f"{r:<14} {lim[n][r][0]:5.2f}/{lim[n][r][1]:5.2f}   " + " ".join(cells))
    print(f"\ncells above the limit: {miss}")
    # OLR falling with rising CO2, form and reference
    for n, cols in d["columns"].items():
        o = np.array([[x[1] for x in got[n][c]] for c in AMOUNTS])
        q = np.array([[x[1] for x in d["rrtmg"][n][str(c)]] for c in AMOUNTS])
        print(f"{n}: columns where OLR rises with CO2 in any step: form {int((np.diff(o, axis=0) > 1e-6).any(0).sum())}, "
              f"RRTMG {int((np.diff(q, axis=0) > 0.02).any(0).sum())} of {len(cols)}; largest rise {np.diff(o, axis=0).max():.2f} / {np.diff(q, axis=0).max():.2f}; mean OLR 0 / 348 ppm: "
              f"form {o[0].mean():.1f} / {o[AMOUNTS.index(348)].mean():.1f}, RRTMG {q[0].mean():.1f} / {q[AMOUNTS.index(348)].mean():.1f}")
    # the two named layers, first over the columns' mean
    for n in ("i4", "i6"):
        k = 5
        for c in (0, 348, 400):
            m = lambda src: np.mean([heating(np.array(x[0]), y)[k] for x, y in zip(src, d["columns"][n])])
            print(f"{n} sigma 0.053, {c} ppm: cooling form {m(got[n][c]):.2f}, RRTMG {m(d['rrtmg'][n][str(c)]):.2f} K/day")


    if a.knobs:
        got_today, today = evaluate("", a.before)
        same = all(np.array_equal(x[0], y[0]) and x[1] == y[1] for n in got for c in HIGH for x, y in zip(got[n][c], got_today[n][c]))
        print(f"\n348, 400, 560 and 800 ppm, every column the same to the last digit as the program before the change: {same}")
        verdict(res, today, lim, got, got_today, same)


if __name__ == "__main__":
    main()
