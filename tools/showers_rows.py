"""Rows 1 to 6 of the frozen column rule (docs/plans/showers-design.md, section 6) on the columns that
tools/showers_pilot.py wrote.

    python tools/showers_rows.py DIR PRINTED SETTING        # DIR/<column>_<setting>_<step>[_ps..][_s<start>].npz
    python tools/showers_rows.py --self-test

PRINTED is the text showers_pilot.py printed for these runs (the residuals of row 6 are only there).
A row holds in a column if all four starts give it; row 2 and row 5 at every step. Rows 7 to 10 are tests
of the code, not of these runs. A column without convective rain has no showers: rows 1 to 3 cannot be
read there ("-", not met), and row 5 misses it. Rain of 1 mm/day or less belongs to no shower; its share is printed.
"""

import pathlib
import re
import sys

import numpy as np

COLUMNS = [(c, 1e5) for c in ("day50-n", "day50-c", "dayland-c", "sea285w8-c", "sea295w8-c", "sea290w5-c", "sea290w5-n")]
COLUMNS += [("sea290w5-n", 3e4), ("day50-n", 3e4), ("day50-n", 3e5), ("day50-c", 3e5)]
STEPS, STARTS = (15.0, 7.5, 3.75), (0, 1, 2, 3)
CONV_COEF, CONV_MAX = 0.1858, 0.5243  # [clouds] defaults; the cover of a step's own rain


def blink(x):
    return abs(np.diff(x)).mean() / 2 / x.mean() if x.mean() > 0 else np.nan


def numbers(y, dt):
    """What the rows need from one run: y the series of every step [kg/m2/s, W/m2], dt [min]."""
    r = y["precip_conv"] * 86400
    ls = y["precip_ls"].mean() * 86400
    z = np.diff(np.r_[0, (r > 1).astype(int), 0])  # a shower: steps in a row above 1 mm/day
    a, b = np.flatnonzero(z == 1), np.flatnonzero(z == -1)
    total = np.r_[0, np.cumsum(r)]
    w, length = total[b] - total[a], (b - a) * dt
    cover = np.minimum(CONV_COEF * np.log1p(r), CONV_MAX)
    rain = r.mean() + ls
    return {
        "length": (w * length).sum() / w.sum() if len(w) else np.nan,
        "outside": 1 - w.sum() / r.sum() if r.sum() > 0 else np.nan,
        "short": w[length < 30].sum() / r.sum() if r.sum() > 0 else np.nan,
        "B": blink(r), "Bc": blink(cover) if "clt" in y and y["clt"].any() else None,
        "conv": r.mean(), "ls": ls, "rain": rain, "share": r.mean() / rain if rain > 0 else 0.0,
        "clt": y["clt"].mean() if "clt" in y else 0.0, "olr": y["olr"].mean(), "asr": y["asr"].mean(),
    }


def rows(n):
    """Rows 1 to 5 of one start; n[step] = numbers()."""
    c, f = n[15.0], n[3.75]
    long = c["length"] > 720 and f["length"] > 720

    def smoother(k):
        return c[k] is None or bool(f[k] <= 0.5 * c[k] or c[k] <= 0.02)

    return {
        1: bool(0.8 <= f["length"] / c["length"] <= 1.25 or long),
        2: all(bool(n[s]["short"] <= 0.25) for s in STEPS),
        3: smoother("B") and smoother("Bc"),
        4: bool(abs(f["rain"] / c["rain"] - 1) <= 0.05 and abs(f["share"] - c["share"]) <= 0.05
                and abs(f["clt"] - c["clt"]) <= 0.01 and abs(f["olr"] - c["olr"]) <= 1 and abs(f["asr"] - c["asr"]) <= 1),
        5: all(n[s]["share"] >= 0.5 for s in STEPS),
    }


def file_name(column, setting, step, ps, start):
    return f"{column}_{setting}_{step:g}" + ("" if ps == 1e5 else f"_ps{ps}") + (f"_s{start}" if start else "")


def residuals(text):
    """name -> (W/m2, kg/m2/s), the largest of all steps."""
    return {m[1]: (float(m[2]), float(m[3])) for m in
            re.finditer(r"^(\S+) .*residuals (\S+) W/m2 (\S+) kg/m2/s", text, re.M)}


def rng(v, f):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return "-" if not v else f.format(min(v)) if f.format(min(v)) == f.format(max(v)) else f"{f.format(min(v))}..{f.format(max(v))}"


def main():
    if "--self-test" in sys.argv:
        return self_test()
    d, setting = pathlib.Path(sys.argv[1]), sys.argv[3]
    if setting not in ("asis", "T", "TM", "TQ", "TL", "TML", "TQL"):
        sys.exit(f"{setting}: the convective cover is rebuilt from the rain of each step; with a rain memory read the model's own")
    res = residuals(pathlib.Path(sys.argv[2]).read_text())
    print("| column | step | length by rain [min] | short | outside showers | B rain | B cover | conv. + ls rain [mm/day] | share | cover | olr | asr |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    verdicts = []
    for c, ps in COLUMNS:
        n = {}
        for i in STARTS:
            for s in STEPS:
                with np.load(d / f"{file_name(c, setting, s, ps, i)}.npz") as y:
                    n[i, s] = numbers(dict(y), s)
        where = f"{c} {ps / 1e5:g} bar"
        for s in STEPS:
            g = lambda k, f: rng([n[i, s][k] for i in STARTS], f)  # noqa: E731
            print(f"| {where} | {s:g} | {g('length', '{:.0f}')} | {g('short', '{:.2f}')} | {g('outside', '{:.2f}')} | {g('B', '{:.3f}')} | {g('Bc', '{:.3f}')} | "
                  f"{g('conv', '{:.2f}')} + {g('ls', '{:.2f}')} | {g('share', '{:.2f}')} | {g('clt', '{:.3f}')} | "
                  f"{g('olr', '{:.1f}')} | {g('asr', '{:.1f}')} |")
        v = [rows({s: n[i, s] for s in STEPS}) for i in STARTS]
        met = {k: sum(x[k] for x in v) for k in v[0]}
        r = [res[file_name(c, setting, s, ps, i)] for s in STEPS for i in STARTS]
        # printed with one digit, so a value that could be above the limit counts as above it
        met[6] = 4 if all(a < 1e-6 and b < 1e-9 for a, b in r) else 0
        verdicts.append((where, met, max(a for a, _ in r), max(b for _, b in r)))
    print("\nstarts that meet the row, of 4 (row 6: forward steps only)\n\n| column | 1 length | 2 short | 3 blink | 4 means | 5 share | 6 residuals | all |")
    print("|---|---|---|---|---|---|---|---|")
    for where, met, a, b in verdicts:
        print(f"| {where} | " + " | ".join(f"{met[k]}" for k in range(1, 6)) + f" | {met[6]} ({a:.0e} W/m2, {b:.0e}) | "
              f"{'met (leapfrog open)' if all(x == 4 for x in met.values()) else 'MISSED'} |")
    return None


def self_test():
    def y(r, ls=0.0, clt=None):
        r = np.asarray(r, float) / 86400
        o = np.ones(len(r))
        x = {"precip_conv": r, "precip_ls": o * ls / 86400, "olr": 240 * o, "asr": 240 * o}
        return x | ({"clt": clt * o} if clt else {})

    n = numbers(y(np.tile([10, 0], 500), ls=5), 15)
    assert np.isclose(n["length"], 15) and n["short"] == 1 and np.isclose(n["B"], 1, atol=2e-3) and np.isclose(n["share"], 0.5)
    n = numbers(y(np.tile([10, 10, 0, 0], 500)), 15)  # exactly 30 min is not short
    assert np.isclose(n["length"], 30) and n["short"] == 0 and np.isclose(n["B"], 0.5, atol=1e-2) and n["Bc"] is None
    assert numbers(y(np.tile([10, 0], 500), clt=0.5), 15)["Bc"] > 0.99
    # showers of 5 h, the same at every step length: rows 1 to 5 hold
    f = lambda p: {s: numbers(y(p(np.arange(0, 20000, s) % 600), clt=0.4), s) for s in STEPS}  # noqa: E731
    assert all(rows(f(lambda t: 20 * np.sin(np.pi * t / 300).clip(0))).values())
    # one-step showers at every step length: rows 1, 2, 3 miss, 4 and 5 hold
    g = {s: numbers(y(np.tile([10, 0], 500), clt=0.4), s) for s in STEPS}
    assert rows(g) == {1: False, 2: False, 3: False, 4: True, 5: True}, rows(g)
    # steady rain: length above 12 h at both, no blinking
    assert all(rows({s: numbers(y(np.full(2000, 5.0), clt=0.4), s) for s in STEPS}).values())
    dry = rows({s: numbers(y(np.zeros(1000), ls=3), s) for s in STEPS})
    assert dry == {1: False, 2: False, 3: False, 4: True, 5: False}, dry
    x = f(lambda t: 20 * np.sin(np.pi * t / 300).clip(0))
    x[3.75]["asr"] += 1.1
    assert not rows(x)[4]
    assert residuals("a_asis_15  on 1 % | residuals 7e-10 W/m2 3e-18 kg/m2/s\n") == {"a_asis_15": (7e-10, 3e-18)}
    assert file_name("day50-n", "asis", 3.75, 3e4, 2) == "day50-n_asis_3.75_ps30000.0_s2"
    print("self-test passed")


if __name__ == "__main__":
    main()
