#!/usr/bin/env python3
"""Why is the offline sunlight of tools/tuning_screen.py too bright? Expectations: docs/plans/earth-tuning-offset.md. The runs' own constants only.

    $P -I tools/tuning_offset.py columns EXE     # comparison 1: single snapshots with the sun of the moment
    $P -I tools/tuning_offset.py hours           # comparison 2: clouds by the hour, weighted with the sun
    $P -I tools/tuning_offset.py areas EXE       # comparison 4: offset by area beside the cloud water error; all longitudes
    $P -I tools/tuning_offset.py two_days EXE    # comparison 5: snapshots every 6 h, sun of the moment against the day's mean sun
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tuning_screen as t  # noqa: E402
import numpy as np  # noqa: E402

LADDER = pathlib.Path("/home/blue-whale/Projects/tcm-wt-maps/out/ladder")
RUNS = {"3a, year 8": (LADDER / "rain/cam3/years", 7), "step 1, year 8": (LADDER / "sea/years", 7), "step 1, year 9": (LADDER / "sea/year9", 8)}


zenith = t.zenith


def spec_of(run, exe):
    c = run.meta["config"]
    r = {k: v for k, v in c["physics"]["radiation"].items() if k != "scheme"}
    return {"exe": str(pathlib.Path(exe).resolve()), "knobs": "".join(f"{k} = {json.dumps(v)}\n" for k, v in r.items()),
            "spectrum": c["system"]["star"].get("spectrum"), "t_eff": 5772.0}


def field(run, n, step, lons):
    a = np.load(run.path / f"fields/{n}_{step:06d}.npy").astype(float).reshape(-1, run.nlat, run.nlon)[:, :, lons]
    return a.reshape(a.shape[0], -1)


def saved(run, a, step, lons):
    w = field(run, "cldwp", step, lons)
    return field(run, "cl", step, lons), w * (1 - a["fi"]), w * a["fi"]


def fluxes(a, alb, mu, s0, cloud, spec):
    """Absorbed sunlight at the top of every column, clear if cloud is None."""
    cols = []
    for i in range(a["n"]):
        c = {"p_half": a["p_half"][:, i].tolist(), "t": a["t"][:, i].tolist(), "q": a["q"][:, i].tolist(), "ts": float(a["ts"][i]),
             "albedo": [float(alb[0][i]), float(alb[1][i])], "s0": float(s0[i]), "mu0": float(mu[i]), "t_eff": 5772.0, "co2_ppm": 400.0,
             "mu_min": 0.05, "spectrum": spec["spectrum"]}
        if cloud:
            c["cloud"] = [x for part in cloud for x in part[:, i].tolist()]
        cols.append(c)
    return s0 - np.array([r[1] for r in t.radiate(cols, spec)])


def surface(a, snw):
    """Two-band albedo: land with its own snow amount (S / (S + 8.8)), sea ice as the screen has it."""
    warm = np.clip(a["ts"] - 272.15, 0, 1)
    f = snw / (snw + 8.8)
    ground = [0.15 * (1 - f) + (0.96 - 0.10 * warm) * f, 0.30 * (1 - f) + (0.68 - 0.15 * warm) * f]
    sea = [0.06 * (1 - a["sic"]) + 0.73 * a["sic"], 0.06 * (1 - a["sic"]) + 0.33 * a["sic"]]
    return [sea[b] * (1 - a["land"]) + ground[b] * a["land"] for b in range(2)]


def columns(exe):
    run = t.Run(RUNS["3a, year 8"][0])
    own, spec = t.own_set(run), spec_of(run, exe)
    print("radiation interval in the case:", run.meta["config"]["physics"]["radiation"].get("interval", "none (every step)"))
    steps = [int(f.stem.split("_")[-1]) for x, f in run.snaps("cl") if 7 * run.year <= x < 8 * run.year][::6]
    lons = np.arange(0, run.nlon, 4)
    got = []
    for s in steps:
        a = t.air(run, s, lons)
        asr, cs, path = (field(run, n, s, lons)[0] for n in ("asr", "asr_cs", "clwvi"))
        sky = saved(run, a, s, lons)
        got.append({"a": a, "asr": asr, "cs": cs, "alb": surface(a, field(run, "snw", s, lons)[0]), "sky": sky, "step": s, "path": path,
                    "own": (sky[0] * (sky[1] + sky[2])).sum(0)})
    J = lambda k: np.concatenate([g[k] for g in got])  # noqa: E731
    A = lambda k: np.concatenate([g["a"][k] for g in got])  # noqa: E731
    w = np.tile(np.repeat(np.asarray(run.w), len(lons)), len(got))
    print(f"{len(steps)} snapshots, {len(w)} columns. cl x cldwp summed against the saved clwvi: ratio {(J('own') * w).sum() / (J('path') * w).sum():.4f}, "
          f"largest difference {1e3 * abs(J('own') - J('path')).max():.2f} g/m2")
    sea = (A("land") == 0) & (A("sic") == 0)
    clear, rms = {}, {}
    for k in (-1, 0, 1, 2):
        z = [zenith(run, (g["step"] - k) * run.dt, lons) for g in got]
        off = np.concatenate([fluxes(g["a"], g["alb"], x[0].ravel(), x[1].ravel(), None, spec) for g, x in zip(got, z)])
        clear[k] = (np.concatenate([x[0].ravel() for x in z]), off, z)
        d = (off - J("cs"))[sea]
        rms[k] = np.sqrt(np.average(d * d, weights=w[sea]))
        print(f"clear sky, open sea, sun {k:+d} steps before: mean {np.average(d, weights=w[sea]):+.3f}, rms {rms[k]:.3f} W/m2")
    best = min(rms, key=rms.get)
    mu, off, z = clear[best]
    res = [np.concatenate([fluxes(g["a"], g["alb"], x[0].ravel(), x[1].ravel(), g["sky"] if own_clouds else t.clouds(g["a"], own, own["conv_coef"]), spec)
                           for g, x in zip(got, z)]) for own_clouds in (True, False)]
    print(f"\nsun {best:+d} steps before; offline - saved absorbed sunlight, means over the columns of the class (night too) [W/m2]; ( ) = saved effect of clouds")
    cover, p = np.concatenate([g["sky"][0] for g in got], 1), np.concatenate([g["a"]["p"] for g in got], 1)
    liq, ice = (np.concatenate([(g["sky"][0] * g["sky"][i]).sum(0) for g in got]) for i in (1, 2))
    low, high = (np.where(m, cover, 0).max(0) for m in (p > 68000, p < 44000))
    day, n, land = mu > 0, (cover > 0.05).sum(0), A("land") > 0.5
    classes = {"all": np.ones(len(w), bool), "open sea": sea, "land above 278 K": land & (A("ts") > 278), "land, colder": land & (A("ts") <= 278),
               "sea ice": A("sic") > 0.5, "sun low, mu < 0.3": day & (mu < 0.3), "mu 0.3 to 0.6": (mu >= 0.3) & (mu < 0.6), "mu above 0.6": mu >= 0.6,
               "sea, low cloud only": sea & day & (low > 0.1) & (high < 0.02), "sea, high cloud only": sea & day & (high > 0.1) & (low < 0.02),
               "sea, mostly liquid": sea & day & (liq > 5 * ice) & (liq > 0.02), "sea, mostly ice": sea & day & (ice > 2 * liq) & (ice > 0.01),
               "sea, 1-2 cloud layers": sea & day & (n > 0) & (n < 3), "sea, 8 or more": sea & day & (n >= 8)}
    for c, m in classes.items():
        q = lambda x: np.average(x[m], weights=w[m])  # noqa: E731
        e1, e2 = (r - J("asr") for r in res)
        print(f"  {c:22s} n {m.sum():6d}  clear {q(off - J('cs')):+7.2f}   all sky, saved clouds {q(e1):+7.2f} (rms {np.sqrt(q(e1 * e1)):6.2f})   diagnosed {q(e2):+7.2f}   ({q(J('asr') - J('cs')):+.1f})")


def hours():
    for name, (path, y) in RUNS.items():
        run = t.Run(path)
        w = np.asarray(run.w)[:, None] / run.nlon
        time = np.concatenate([np.load(f) for f in sorted((path / "weather/time").glob("*.npy"))])
        use = (time > y * run.year) & (time <= (y + 1) * run.year)
        info = {f["name"]: f for f in json.loads((path / "weather/weather.json").read_text())["fields"]}
        land = run.land > 0.5
        print(f"{name}: {use.sum()} hours")
        for n in ("clt_now", "clwvi", "cll", "clm", "clh"):
            i, a, b, c = 0, np.zeros((64, 128)), np.zeros((64, 128)), np.zeros((64, 128))
            for f in sorted((path / "weather" / n).glob("*.npy")):
                for x in np.load(f, mmap_mode="r"):
                    if use[i]:
                        s = zenith(run, time[i], np.arange(run.nlon))[1]
                        v = np.asarray(x, np.float32) / info[n]["scale"] + info[n]["offset"]
                        a, b, c = a + v, b + v * s, c + s
                    i += 1
            plain, lit, sunny = a / use.sum(), b / c, w * c

            def ratio(sel):
                return 100 * ((lit * sunny)[sel].sum() / (plain * sunny)[sel].sum() - 1)
            print(f"  {n:8s} mean of all hours {(plain * sunny).sum() / sunny.sum():.4f}; weighted with the sun of the hour {ratio(land | ~land):+.1f} % (sea {ratio(~land):+.1f} %, land {ratio(land):+.1f} %)")


def by_area(exe):
    """Comparison 4 and the longitudes: the screen's own way (day's mean sun) on all longitudes, 37 snapshots, against the maps."""
    run = t.Run(RUNS["3a, year 8"][0])
    own, spec = t.own_set(run), spec_of(run, exe)
    steps = [int(f.stem.split("_")[-1]) for x, f in run.snaps("cl") if 7 * run.year <= x < 8 * run.year][::2]
    lons = np.arange(run.nlon)
    tot = np.zeros((2, run.nlat * run.nlon))
    water = np.zeros((2, 2, run.nlat * run.nlon))
    for s in steps:
        a = t.air(run, s, lons)
        s0, mu = (np.repeat(x, run.nlon) for x in t.insolation(s * run.dt, run.lat))
        alb = surface(a, field(run, "snw", s, lons)[0])
        clear = fluxes(a, alb, mu, s0, None, spec)
        for i, sky in enumerate((t.clouds(a, own, own["conv_coef"]), saved(run, a, s, lons))):
            tot[i] += (fluxes(a, alb, mu, s0, sky, spec) - clear) / len(steps)
            water[i] += [(sky[0] * sky[1]).sum(0), (sky[0] * sky[2]).sum(0)]
    maps = sum((np.load(run.path / f"climatology/mean_{n}.npy").astype(float).ravel() * f for n, f in (("asr", 1), ("asr_cs", -1))))
    W = np.repeat(np.asarray(run.w), run.nlon)
    W = W / W.sum()
    every = np.tile(np.arange(run.nlon) % 8 == 0, run.nlat)
    for n, x in zip(("diagnosed", "saved"), tot):
        print(f"{n} clouds, all longitudes {(x - maps) @ W:+.2f}; every 8th, offsets 0 to 7: "
              + " ".join(f"{(x[np.roll(every, o)] @ W[np.roll(every, o)]) * 8 - maps @ W:+.2f}" for o in range(8)) + " W/m2")
    areas, w = t.sea_weights(run)
    print("area: water offline/saved - 1; offline - maps with diagnosed clouds, with saved clouds; (maps) [W/m2]")
    rows = []
    for a, x in zip(areas, w):
        j = 1 if a[1] == "band" else 0
        e = (x @ water[0][j]) / (x @ water[1][j]) - 1
        rows.append((e, (tot[0] - maps) @ x, (tot[1] - maps) @ x))
        print(f"  {a[0]:22s} {a[1]:6s} {100 * e:+5.1f} %   {rows[-1][1]:+6.2f}   {rows[-1][2]:+6.2f}   ({maps @ x:.1f})")
    r = np.array(rows)
    print(f"correlation of the 15 water errors with the offset: diagnosed {np.corrcoef(r[:, 0], r[:, 1])[0, 1]:+.2f}, saved {np.corrcoef(r[:, 0], r[:, 2])[0, 1]:+.2f}")


def two_days(exe):
    """Comparison 5: the same eight 6-hourly snapshots with the sun of the moment and with the day's mean sun; saved clouds."""
    run = t.Run("/home/blue-whale/Projects/ToyClimateModel/out/p5/G/bitwise/ref")
    spec, lons = spec_of(run, exe), np.arange(0, run.nlon, 2)
    steps = sorted(int(f.stem.split("_")[1]) for f in (run.path / "fields").glob("cl_[0-9]*.npy"))
    w = np.repeat(np.asarray(run.w), len(lons))
    w = w / w.sum()
    out = np.zeros(6)
    for s in steps:
        a = t.air(run, s, lons)
        alb, sky = surface(a, field(run, "snw", s, lons)[0]), saved(run, a, s, lons)
        x = zenith(run, (s - 1) * run.dt, lons)
        day = [np.repeat(v, len(lons)) for v in t.insolation(s * run.dt, run.lat)[::-1]]
        asr, cs = (field(run, n, s, lons)[0] for n in ("asr", "asr_cs"))
        true, mean = ([fluxes(a, alb, mu.ravel(), s0.ravel(), c, spec) @ w for c in (None, sky)] for mu, s0 in (x, day))
        out += np.array([asr @ w - cs @ w, true[1] - true[0], mean[1] - mean[0], cs @ w, true[0], mean[0]]) / len(steps)
    print(f"{len(steps)} snapshots; effect of clouds on sunlight: saved {out[0]:.2f}, sun of the moment {out[1]:.2f} ({out[1] - out[0]:+.2f}), day's mean sun {out[2]:.2f} ({out[2] - out[0]:+.2f}) W/m2")
    print(f"clear sky absorbed: saved {out[3]:.2f}, sun of the moment {out[4]:.2f}, day's mean sun {out[5]:.2f}")


if __name__ == "__main__":
    {"columns": lambda: columns(sys.argv[2]), "hours": hours, "areas": lambda: by_area(sys.argv[2]), "two_days": lambda: two_days(sys.argv[2])}[sys.argv[1]]()
