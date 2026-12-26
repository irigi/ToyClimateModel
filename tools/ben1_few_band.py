#!/usr/bin/env python3
"""THAI Ben 1 with the 54-term longwave (docs/plans/investigation-dry-planet.md): offline comparison and the reading of the run.

    .venv/bin/python tools/ben1_few_band.py offline OURS.npz PLANET.npy ...   today's form, R2's constants and the 54 terms against line by line
    .venv/bin/python tools/ben1_few_band.py read RUN THAI_DIR CONTROL R2      the frozen reading of one run, beside control, R2 and the published models
    .venv/bin/python tools/ben1_few_band.py cold RUN                          layers below 150 K in the run's snapshots of t
    .venv/bin/python tools/ben1_few_band.py last RUN DAY                      only: mean and trend of T_s, share of cold air, over the 366 days to DAY

OURS.npz from ben1_columns.py, PLANET.npy from `ben1_lbl.py planet` (sampled cells with the reference's fluxes). $TOYCLIM_BIN must know `lw_form`.
All means are area-weighted; day and night half as in ben1_budget.py."""
import json, os, pathlib, sys, tempfile, subprocess, tomllib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ben1_budget import MODELS, load_ours, load_thai, rows, weights
from ben1_columns import BIN, heating

RD, G = 296.73527580164847, 9.12  # meta.json of the judged run
LIMIT = 150.0
RANGE = (209.5, 223.5)
SETTLED = (1.0, 1.0)  # K over the last 366 days, W m-2
HALVES = ("globe", "day", "night")


def knobs_r2():
    r = tomllib.loads((HERE.parent / "cases/bench/thai/ben1_lwdry_sens_t21.toml").read_text())["radiation"]
    return "\n".join(f"{k} = {json.dumps(v)}" for k, v in r.items() if k != "scheme")


FORMS = {"today": "", "R2": knobs_r2(), "54 terms": 'lw_form = "few_band"'}


def longwave(ph, t, ts, knobs):
    """up, down [n, L+1] at the half levels."""
    cols = [dict(p_half=a.tolist(), t=b.tolist(), q=[0.0] * len(b), ts=float(c), albedo=[0.3, 0.3], s0=0.0, mu0=0.5, t_eff=2600.0, co2_ppm=400.0, gravity=G, gas_constant=RD) for a, b, c in zip(ph, t, ts)]
    with tempfile.TemporaryDirectory() as d:
        k, c = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        k.write_text(knobs)
        c.write_text(json.dumps(cols))
        r = json.loads(subprocess.run([BIN, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, check=True).stdout)
    return np.array([x["lw_up"] for x in r]), np.array([x["lw_down"] for x in r])


def offline(ours, planet):
    z = np.load(ours)
    x = np.concatenate([np.load(f) for f in planet])
    c, ts = x[:, 0].astype(int), x[:, 1]
    assert len(np.unique(c)) == len(c) == 256, f"{len(c)} cells, {len(np.unique(c))} different: give every part of the reference once"
    assert np.abs(z["all_ts"][c] - ts).max() < 1e-6, "OURS.npz and PLANET.npy are of different states"
    w, day, ph, t = z["all_w"][c], z["all_day"][c], z["all_ph"][c], z["all_t"][c]
    W = np.stack([w, w * day, w * (1 - day)])
    W /= W.sum(1, keepdims=True)
    f = x[:, 4:].reshape(len(x), 7, 27)
    ref = f[:, 3], f[:, 4]
    A = z["all_w"] / z["all_w"].sum()
    cold = z["all_t"] < LIMIT
    print(f"cells {len(x)}; T_s globe/day/night {np.round(W @ ts, 2)}; coldest layer of all {len(cold)} cells {z['all_t'].min():.1f} K; cells with a layer below 150 K: {cold.any(1).sum()} "
          f"({100 * (cold.any(1) * A).sum():.2f} % of the area, {100 * ((cold * np.diff(z['all_ph'])).sum(1) / z['all_ph'][:, -1] * A).sum():.4f} % of the air); layers from the top: {np.where(cold.any(0))[0].tolist()}")
    F = {n: longwave(ph, t, ts, k) for n, k in FORMS.items()}
    r = lambda v: "  ".join("%7.2f" % y for y in W @ v)
    print("\nW m-2, form - reference          globe     day   night | rms over the cells")
    for n, (u, d) in F.items():
        for q, e in (("OLR", u[:, 0] - ref[0][:, 0]), ("down at the ground", d[:, -1] - ref[1][:, -1]), ("loss of the air", (u[:, 0] - u[:, -1] + d[:, -1]) - (ref[0][:, 0] - ref[0][:, -1] + ref[1][:, -1]))):
            print(f"  {n:9s} {q:19s} {r(e)} | {np.sqrt(W[0] @ e**2):.2f}")
    print(f"  reference OLR {r(ref[0][:, 0])}; down {r(ref[1][:, -1])}")
    H = {n: heating(ph, u - d) for n, (u, d) in F.items()} | {"ref": heating(ph, ref[0] - ref[1])}
    p = 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100
    for s, half in ((1, "day"), (2, "night")):
        print(f"\nheating by layer, K/day, {half} half\n     hPa" + "".join("%10s" % n for n in H))
        for k in range(p.shape[1]):
            print("  %6.1f" % (W[s] @ p[:, k]) + "".join("%10.3f" % (W[s] @ h[:, k]) for h in H.values()))
        for lo, hi in ((0, 50), (50, 300), (300, 1100)):
            m = (p >= lo) & (p < hi)
            dp = np.diff(ph) * m
            print(f"  rms of form - reference over cells and layers {lo}-{hi} hPa, by mass: " + "  ".join("%s %.3f" % (n, np.sqrt((W[s][:, None] * dp * (h - H["ref"]) ** 2).sum() / (W[s][:, None] * dp).sum())) for n, h in H.items() if n != "ref"))
    held = longwave(ph, np.maximum(t, LIMIT), ts, FORMS["54 terms"])
    if (t < LIMIT).any():
        print(f"\nsampled cells with layers below 150 K: {(t < LIMIT).any(1).sum()}; air held at 150 K changes the 54 terms' OLR by {r(held[0][:, 0] - F['54 terms'][0][:, 0])}, down by {r(held[1][:, -1] - F['54 terms'][1][:, -1])}")


def settled(run):
    """Global snapshots of the last 366 days (every 61 days): (trend over 366 days, mean OLR - ASR, mean T_s)."""
    d = np.genfromtxt(pathlib.Path(run) / "diagnostics.csv", delimiter=",", names=True)
    day = d["time_s"] / 86400
    m = day >= day[-1] - 366.5
    assert abs(day[-1] - 1098) < 0.01 and m.sum() == 7, "the frozen reading needs the full run with its 61-day rows"
    return 366 * np.polyfit(day[m], d["ts"][m], 1)[0], (d["olr"] - d["asr"])[m].mean(), d["ts"][m].mean()


def verdict(ts, s):
    ok = abs(s[0]) <= SETTLED[0] and abs(s[1]) <= SETTLED[1]
    name = lambda x: "colder than the range" if x < RANGE[0] else "warmer than the range" if x > RANGE[1] else "inside the range"
    if not ok:
        return "NOT SETTLED: no row of the table applies", ok
    return (name(ts) if name(ts) == name(s[2]) else "UNDECIDED: the mean of days 366-1098 and that of the last 366 days fall on different sides"), ok


def read(run, thai, control, r2):
    if pathlib.Path(run).resolve() not in (pathlib.Path(control).resolve(), pathlib.Path(r2).resolve()):  # those two saved no t and use other forms
        print("OUTSIDE THE FORM'S STATED RANGE" if cold(run) > 1.0 else "inside the form's stated range by the frozen rule (at most 1 % of the air below 150 K)", end="\n\n")
    R = {"this run": rows(*load_ours(run)), "control": rows(*load_ours(control)), "R2": rows(*load_ours(r2))}
    for n, p in (("control", control), ("R2", r2), ("this run", run)):
        s = settled(p)
        v, ok = verdict(R[n]["globe"]["ts"], s)
        print(f"{n:9s} T_s globe {R[n]['globe']['ts']:.2f} K (days 366-1098); last 366 days: mean {s[2]:.2f} K, trend {s[0]:+.2f} K, OLR - ASR {s[1]:+.2f} W m-2: {'settled' if ok else 'not settled'}; {v}")
    for m in MODELS:
        R[m] = rows(*load_thai(thai, m))
    keys = dict(ts="T_s", min="coldest", max="warmest", lwd="lw down", olr="OLR", asr="ASR")
    for h in HALVES:
        print(f"\n{h:9s}" + "".join("%9s" % v for v in keys.values()))
        for n, r in R.items():
            print(f"{n:9s}" + "".join("%9.2f" % r[h][k] for k in keys))
    print("\nday - night, T_s: " + ", ".join(f"{n} {r['day']['ts'] - r['night']['ts']:.1f}" for n, r in R.items()))


def cold(run):
    """Prints the counts; returns the largest share of the air [%] below 150 K in a snapshot after day 366."""
    run = pathlib.Path(run)
    worst = 0.0
    meta = json.loads((run / "meta.json").read_text())
    lat = np.degrees(np.array(meta["grid"]["lat"]))
    n = len(meta["grid"]["lon"])
    w, day = weights(lat, np.arange(n) * 360.0 / n, 180.0)
    dp = np.diff(np.array(meta["config"]["sigma_half"]))
    print("day  coldest layer [K] (layer from the top)  cells below 150 K  of them on the night half  share of area %  of the air %")
    files = sorted((run / "fields").glob("t_[0-9]*.npy"))
    days = [int(f.stem.split("_")[1]) / 72 for f in files]
    assert days == [61.0 * k for k in range(19)], f"snapshots of t at days {days}: the frozen reading needs day 0 and the 18 after it"
    for f in files:
        t = np.load(f).astype(float)
        m = t < LIMIT
        d = int(f.stem.split("_")[1]) / 72  # steps of 1200 s
        air = 100 * (m * dp[:, None, None] * w).sum()
        if d > 366:
            worst = max(worst, air)
        print("%5.0f %8.1f (%d) %8d %8.0f %8.2f %9.4f  layers %s" % (d, t.min(), np.unravel_index(t.argmin(), t.shape)[0], m.sum(), (m * (1 - day)).sum(), 100 * (m.any(0) * w).sum(), air, np.where(m.any((1, 2)))[0].tolist()))
    print(f"largest share of the air below 150 K in a snapshot after day 366: {worst:.4f} %")
    return worst


def last(run, end):
    """The continuation's three numbers (plan, section D): the 7 rows and snapshots from DAY - 366 to DAY, both ends included."""
    run, end = pathlib.Path(run), float(end)
    want = end - 366 + 61 * np.arange(7)
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    day = d["time_s"] / 86400
    m = (day > end - 366.5) & (day < end + 0.5)
    assert m.sum() == 7 and np.abs(day[m] - want).max() < 0.01 and abs(day[-1] - end) < 0.01, "rows of diagnostics.csv"
    ts = d["ts"][m]
    c, v = np.polyfit(day[m], ts, 1, cov=True)
    half = np.array(json.loads((run / "meta.json").read_text())["config"]["sigma_half"])
    meta = json.loads((run / "meta.json").read_text())["grid"]
    w, _ = weights(np.degrees(np.array(meta["lat"])), np.arange(len(meta["lon"])) * 360.0 / len(meta["lon"]), 180.0)
    share = [100 * ((np.load(run / "fields" / f"t_{round(x * 72):06d}.npy") < LIMIT) * np.diff(half)[:, None, None] * w).sum() for x in want]
    print(f"days {end - 366:.0f} to {end:.0f}: mean T_s {ts.mean():.2f} K; trend {366 * c[0]:+.2f} K per 366 days, its own error {366 * v[0, 0] ** 0.5:.2f} K (1 s.e.); largest share of the air below 150 K {max(share):.2f} %")


def selftest():
    assert verdict(215.0, (0.2, 0.1, 214.0)) == ("inside the range", True)
    assert verdict(215.0, (1.2, 0.1, 214.0))[1] is False and verdict(215.0, (0.2, -1.1, 214.0))[1] is False
    assert verdict(209.6, (-0.9, 0.1, 209.0))[0].startswith("UNDECIDED") and verdict(230.0, (0, 0, 229.0))[0].startswith("warmer") and verdict(200.0, (0, 0, 200.0))[0].startswith("colder")
    # one temperature everywhere: OLR = sigma T^4 for every form
    ph, t = np.linspace(100.0, 1e5, 11)[None], np.full((1, 10), 220.0)
    for n, k in FORMS.items():
        u, d = longwave(ph, t, [220.0], k)
        assert abs(u[0, 0] - 5.670374419e-8 * 220.0**4) < 0.01, (n, u[0, 0])
    print("selftest: as expected")


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    {"offline": lambda: offline(a[0], a[1:]), "read": lambda: read(*a), "cold": lambda: cold(*a), "last": lambda: last(*a), "selftest": selftest}[cmd]()
