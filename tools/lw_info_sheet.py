#!/usr/bin/env python3
"""The reading of the Earth year with the 54-term longwave (docs/plans/lw-info-year.md): information only, no row passes or fails.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/lw_info_sheet.py ranges            # years 2-6 of the gate, and two equal years -> docs/plans/lw-info-ranges.json
    $P tools/lw_info_sheet.py base RUN          # every row's value in step 1's year; names rows that cannot be made
    $P tools/lw_info_sheet.py sheet TEST RUN    # the year beside step 1's year, with the prediction, and the trend of the high air
    $P tools/lw_info_sheet.py jet_check RUN     # the jet from temperatures against the saved wind, for a run with `u` in its snapshots
    $P tools/lw_info_sheet.py selftest

A run is read over its climatology window (year 8). Four global rows exist from every step (diagnostics.csv, as in the ladder's sheet): rain,
evaporation, net at the top, net heat into the ground; the value from the maps stands beside each. All others: monthly maps of 6-hourly samples. The gate's single years 2-6 are read from their 73 snapshots, so
their range also holds the error of the sampling. Land: at least 0.99 land; sea: at most 0.01, sea ice included unless "open" is said; tropics 20S-20N.
Up = out of the surface or out of the top; heat into the ground or the sea is down."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ladder_sheet as ls  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402
import sea_air  # noqa: E402

ROOT = ls.ROOT
RANGES, PREDICTION = ROOT / "docs/plans/lw-info-ranges.json", ROOT / "docs/plans/lw-info-prediction.json"
LAND, SEA, TROP = ls.LAND >= 0.99, ls.LAND <= 0.01, (np.abs(ls.LAT) < 20)[:, None] * np.ones((64, 128), bool)
BANDS = [(-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90)]
WHERE = {"globe": None, "land": LAND, "sea": SEA, "tropics": TROP, "tropical land": TROP & LAND, "tropical sea": TROP & SEA}
HIGH = (20, 50, 100, 200)
EVERY = {"rain, globe": "rain globe", "evaporation, globe": "evaporation globe", "net at the top, down, globe": "net top", "net heat into the ground, globe": "net surface"}
MAPS = " (from the maps)"
source = lambda k: "every step" if k in EVERY else "hourly" if "cloud, %" in k else "maps"  # noqa: E731
band = lambda a, b: f"{ls.side(a) or '0'}-{ls.side(b) or '0'}"  # noqa: E731


def at_pressure(t, ps, sig, p):
    """[level, lat, lon] at p [hPa], linear in ln p."""
    lp, x = np.log(sig[:, None, None] * ps[None]), np.log(p * 100.0)
    k = np.clip((lp < x).sum(0), 1, len(sig) - 1)
    up, lo = (np.take_along_axis(lp, i[None], 0)[0] for i in (k - 1, k))
    a, b = (np.take_along_axis(t, i[None], 0)[0] for i in (k - 1, k))
    return a + (b - a) * (x - up) / (lo - up)


def high_air(t, ps, sig):
    """Temperatures of the high air of one state or month."""
    d = {}
    for p in HIGH:
        x = at_pressure(t, ps, sig, p)
        d |= {f"T {p} hPa, globe": ls.gm(x), f"T {p} hPa, tropics": ls.gm(x, TROP)}
    top = sig < 0.35
    d["coldest layer 40-300 hPa, tropics"] = ls.gm(np.where((sig[top, None, None] * ps[None] > 40e2) & (sig[top, None, None] * ps[None] < 300e2), t[top], np.inf).min(0), TROP)
    return d


JET_P = np.exp(np.linspace(np.log(20000.0), np.log(1000.0), 31))  # from 200 up to 10 hPa


def balanced_wind(t, ps, u200, sig):
    """Zonal-mean wind [level, lat] on JET_P from the zonal-mean temperature [sigma, lat] and the wind at 200 hPa: du/dlnp = R/(f a) dT/dlat.
    Step 1 saved no wind above 200 hPa by season; geostrophic, so it is too strong in strong jets (jet_check). Poleward of 25 degrees only."""
    phi = np.radians(ls.LAT)
    T = np.array([np.interp(np.log(JET_P), np.log(sig * ps[j]), t[:, j]) for j in range(64)]).T
    with np.errstate(divide="ignore"):
        g = ls.RD / (2 * 7.292e-5 * np.sin(phi) * 6.371e6) * np.gradient(T, phi, axis=1)
    d = np.diff(np.log(JET_P))[:, None]
    return u200 + np.concatenate([np.zeros((1, 64)), np.cumsum(0.5 * (g[1:] + g[:-1]) * d, axis=0)])


def night_jet(u, where):
    """Strongest west wind between 50 and 10 hPa, 50 to 85 degrees (nearer to 40 degrees and 100 hPa it is the upper edge of the subtropical jet):
    speed, latitude, pressure [hPa]; and the wind at 60 degrees and 10 hPa."""
    ok = (JET_P <= 50e2 + 1)[:, None] & ((ls.LAT * where > 50) & (ls.LAT * where < 85))[None]
    k, j = np.unravel_index(np.where(ok, u, -np.inf).argmax(), u.shape)
    return {"": float(u[k, j]), ", latitude": float(ls.LAT[j]), ", pressure hPa": float(JET_P[k] / 100), ", at 60 degrees and 10 hPa": float(np.interp(60, ls.LAT[ls.LAT * where > 0][::-where] * where, u[-1][ls.LAT * where > 0][::-where]))}


def jets(r, u=None):
    """The polar night jet of both winters; u [month, JET_P, lat] in place of the wind from temperatures."""
    d, sig = {}, np.array(r.meta["sigma"])
    if u is None:
        t, ps, u2 = (r.get(n).mean(-1) for n in ("t", "ps", "u200"))
    for n, where, months in (("north", 1, ls.sc.DJF), ("south", -1, ls.sc.JJA)):
        m = list(months)
        w = balanced_wind(t[m].mean(0), ps[m].mean(0), u2[m].mean(0), sig) if u is None else u[m].mean(0)
        d |= {f"polar night jet {n}{k}": v for k, v in night_jet(w, where).items()}
    return d


def jet_check(path):
    r = ls.Run(path)
    s = [x for x in r.steps() if (r.path / f"fields/u_{x:06d}.npy").exists()]
    u, c, sig = np.zeros((12, len(JET_P), 64)), np.zeros(12), np.array(r.meta["sigma"])
    for x in s:
        v, ps = (np.load(r.path / f"fields/{n}_{x:06d}.npy").astype(float).mean(-1) for n in ("u", "ps"))
        u[ls.month(x)] += np.array([np.interp(np.log(JET_P), np.log(sig * ps[j]), v[:, j]) for j in range(64)]).T
        c[ls.month(x)] += 1
    a, b = jets(r), jets(r, u / c[:, None, None])
    if (c[list(ls.sc.DJF) + list(ls.sc.JJA)] == 0).any():
        raise SystemExit(f"{path}: no saved `u` in a winter month")
    print(len(s), "snapshots; jet from temperatures | from the saved wind")
    for k in a:
        print(f"  {k:36s} {a[k]:7.1f} | {b[k]:7.1f}")


def watch(r):
    """The dynamics that could give out, from run_health.json over the whole run and from the daily table over the window."""
    h, t = r.meta["run_health"], r.diag["time_s"] / 86400
    c, v = h["courant_max"], h["vertical_courant_max"]
    place = lambda x: f"{x['value']:.3f} (sigma {x['sigma']:.3f}, {x['lat']:.0f} N, day {x['day']:.0f})"  # noqa: E731
    return {"steps above the Courant limit": f"{h['steps_above_limit']} of {h['steps']}", "vertical steps above the limit": str(h["vertical_steps_above_limit"]),
            "longest row of steps above it": f"{h['longest_above_limit']} (abort at {h['abort_steps']})", "largest Courant number": place(c), "largest vertical Courant number": place(v),
            "strongest wind at the place of the largest Courant number, m/s": f"{c['wind']:.1f}", "strongest wind of the top level, m/s": f"{h['top_wind_max']['value']:.1f} ({h['top_wind_max']['lat']:.0f} N, day {h['top_wind_max']['day']:.0f})",
            "strongest wind anywhere in the year read, once a day, m/s": f"{r.diag['max_u'][(t > r.t0) & (t <= r.t1)].max():.1f}"}


def rows(r):
    """{row: value}, and the rows that the run has no field for."""
    d, missing, m = {}, [], {}

    def get(n):
        if n not in m:
            m[n] = r.get(n)
        return m[n]

    def put(names, f, *labels):
        try:
            a = f(*(get(n) for n in names))
        except FileNotFoundError:
            missing.extend(labels)
            return
        d.update({k: float(a[k]) for k in labels})
        assert set(a) == set(labels), set(a) ^ set(labels)

    def by(label, names, f, where, k=1.0):
        put(names, lambda *a: {f"{label}, {w}": k * ls.gm(f(*a), WHERE[w]) for w in where}, *(f"{label}, {w}" for w in where))

    one = lambda x: x  # noqa: E731
    by("rain", ["precip"], one, ("globe", "land", "sea", "tropics"), 86400)
    by("evaporation", ["evap"], one, ("globe", "land", "sea", "tropics"), 86400)
    by("sensible heat", ["shf"], one, ("globe", "land", "sea", "tropics"))
    by("outgoing longwave", ["olr"], one, ("globe", "land", "sea", "tropics"))
    by("sunlight kept at the top", ["asr"], one, ("globe", "tropics"))
    by("net at the top, down", ["asr", "olr"], lambda a, b: a - b, ("globe", "tropics"))
    by("longwave cloud effect", ["olr_cs", "olr"], lambda a, b: a - b, ("globe", "tropics"))
    by("sunlight cloud effect", ["asr", "asr_cs"], lambda a, b: a - b, ("globe", "tropics"))
    by("clear-sky outgoing longwave", ["olr_cs"], one, ("globe", "tropics"))
    b = [f"clear-sky outgoing longwave, {band(*x)}" for x in BANDS]
    put(["olr_cs"], lambda x: {n: ls.gm(x, ((ls.LAT > lo) & (ls.LAT <= hi))[:, None]) for n, (lo, hi) in zip(b, BANDS)}, *b)
    by("longwave down at the ground", ["rlds"], one, tuple(WHERE))
    by("net longwave loss of the ground", ["rlus", "rlds"], lambda a, b: a - b, tuple(WHERE))
    by("net heat into the ground", ["surface_heat"], one, tuple(WHERE))
    by("longwave loss of the air", ["olr", "rlus", "rlds"], lambda a, b, c: a - b + c, ("globe", "tropics"))
    by("2 m temperature", ["tas"], one, ("globe", "land", "tropical land"))

    def open_sea(h):
        sea = ls.sea_mask(r)
        return {"heat into the open sea": ls.gm(h, sea), "heat into the open sea, 20S-20N": ls.gm(h, sea & TROP)}
    put(["surface_heat"], open_sea, "heat into the open sea", "heat into the open sea, 20S-20N")
    sig = np.array(r.meta["sigma"])

    def air(t, ps):
        months = [high_air(t[i], ps[i], sig) for i in range(12)]
        sea = ls.sea_mask(r)
        k = list(sea_air.LEV).index(850)
        x = np.stack([sea_air.to_levels(t[i], ps[i], sig)[k] for i in range(12)])
        return {n: np.mean([q[n] for q in months]) for n in months[0]} | {"T 850 hPa, open sea": ls.gm(x, sea), "T 850 hPa, tropical open sea": ls.gm(x, sea & TROP), "T 850 hPa, land": ls.gm(x, LAND)}
    put(["t", "ps"], air, *(f"T {p} hPa, {w}" for p in HIGH for w in ("globe", "tropics")), "coldest layer 40-300 hPa, tropics", "T 850 hPa, open sea", "T 850 hPa, tropical open sea", "T 850 hPa, land")
    try:
        d |= jets(r)
    except FileNotFoundError:
        missing.append("polar night jet")
    if isinstance(r, ls.Year):
        d |= {f"{n} cloud, %": 100 * v for n, v in ls.from_snapshots(r, True).items() if n in ("low", "middle", "high")}
    else:
        for n, k in (("low", "cll"), ("middle", "clm"), ("high", "clh")):
            try:
                d[f"{n} cloud, %"] = 100 * ls.stream_mean(r, k)
            except (FileNotFoundError, StopIteration):
                missing.append(f"{n} cloud, %")
    exact = ls.totals(r)
    for k, n in EVERY.items():
        if k in d:
            d[k + MAPS] = d[k]
        elif k in missing:
            missing[missing.index(k)] = k + MAPS
        d[k] = exact[n]
    return {k: d[k] for k in sorted(d, key=lambda k: list(dict.fromkeys(list(EVERY) + [e + MAPS for e in EVERY] + list(d))).index(k))}, missing


def ranges():
    years = {}
    for y in range(2, 7):
        years[y], missing = rows(ls.Year(y))
        print(y, len(years[y]), "rows; not saved by the gate:", len(missing), flush=True)
    out = {k: dict(years=[years[y][k] for y in years], range=max(years[y][k] for y in years) - min(years[y][k] for y in years)) for k in years[2]}
    a, b = (rows(ls.Run(p))[0] for p in (ls.DATA / "out/q56/gate_view", ROOT.parent / "tcm-wt-maps/out/q141/year"))
    pair = {k: a[k] - b[k] for k in b if k in a}
    RANGES.write_text(json.dumps({"rows": out, "two equal years": pair}, indent=1) + "\n")
    print(len(out), "ranges,", len(pair), "pairs ->", RANGES)


def noise(k, z):
    r, p = z["rows"].get(k), z["two equal years"].get(k)
    r = None if r is None else r["range"]
    step = 2.8 if k.endswith(", latitude") else 5.0 if k.endswith(", pressure hPa") else 0.0  # a place moves by whole cells: never finer than one
    return (None if r is None else max(r, step)), (None if p is None else abs(p))


def edge(d, run):
    """Says for each hemisphere when the strongest wind lies on the edge of its box: then it is no jet of its own."""
    for n in ("north", "south"):
        k = f"polar night jet {n}"
        if k in d:
            i, inside = d[k + ", latitude"], np.abs(ls.LAT)[(np.abs(ls.LAT) > 50) & (np.abs(ls.LAT) < 85)]
            on = abs(abs(i) - inside.min()) < 0.1 or abs(abs(i) - inside.max()) < 0.1 or d[k + ", pressure hPa"] > 49 or d[k + ", pressure hPa"] < 10.1
            print(f"- {k}, {run}: {'on the edge of its box: no polar night jet of its own there, the speed is that of its neighbour' if on else 'inside its box'}")


def beyond(change, r, e):
    """Is the change larger than the range of years and than the difference of two equal years? Says so when only one of them is known."""
    known = [x for x in (r, e) if x is not None]
    if not known:
        return "not known"
    word = "yes" if abs(change) > max(known) else "no"
    return word if len(known) == 2 else f"{word}, one measure only ({'range' if e is None else 'one pair'})"


show = lambda x, n=2: "-" if x is None else f"{x:.{n}f}"  # noqa: E731


def base(path):
    d, missing = rows(ls.Run(path))
    z = json.loads(RANGES.read_text())
    p = json.loads(PREDICTION.read_text())["rows"] if PREDICTION.exists() else {}
    print("| row | source | step 1 | range of years 2-6 | two equal years | predicted change | from |\n|---|---|---|---|---|---|---|")
    for k, v in d.items():
        a, b = noise(k, z)
        q = p.get(k, ["-", "no prediction"])
        print(f"| {k} | {source(k)} | {v:.2f} | {show(a)} | {show(b)} | {q[0]} | {q[1]} |")
    print()
    edge(d, "step 1")
    print("\n| dynamics to watch | step 1, days %.1f-%.0f |\n|---|---|" % (ls.Run(path).meta["run_health"]["first_day"], ls.Run(path).t1))
    for k, v in watch(ls.Run(path)).items():
        print(f"| {k} | {v} |")
    print("\nrows without a base value:", ", ".join(missing) or "none")
    assert set(p) <= set(d), set(p) - set(d)


def trend(test, control):
    """High air, test minus control, snapshot by snapshot at the same dates from the common start: means of 73 days."""
    a, b = (pathlib.Path(x) / "fields" for x in (test, control))
    both = sorted({int(f.stem.split("_")[1]) for f in a.glob("t_[0-9]*.npy")} & {int(f.stem.split("_")[1]) for f in b.glob("t_[0-9]*.npy")})
    sig = np.array(json.loads((pathlib.Path(test) / "meta.json").read_text())["sigma"])
    load = lambda d, s: high_air(*(np.load(d / f"{n}_{s:06d}.npy").astype(float) for n in ("t", "ps")), sig)  # noqa: E731
    t, D = np.array([s / 96 for s in both]), []
    for s in both:
        x, y = load(a, s), load(b, s)
        D.append({k: x[k] - y[k] for k in x})
    t0 = np.floor(t[0] / ls.YEAR + 1e-6) * ls.YEAR
    bins = np.minimum(((t - t0 - 1e-6) / 73.05).astype(int), 9)
    return {k: [float(np.mean([d[k] for d, i in zip(D, bins) if i == j])) for j in range(bins.max() + 1)] for k in D[0]}


def sheet(test, control):
    (a, ma), (b, mb) = rows(ls.Run(test)), rows(ls.Run(control))
    z, p = json.loads(RANGES.read_text()), json.loads(PREDICTION.read_text())["rows"]
    print(f"# {test} beside {control}\n\n**Information only: the form is NOT PASSED, no row passes or fails.**\n")
    print("| row | source | this year | step 1 | change | range of years 2-6 | two equal years | beyond both | predicted | sign as predicted |\n|---|---|---|---|---|---|---|---|---|---|")
    for k in b:
        if k not in a:
            continue
        c, (r, e) = a[k] - b[k], noise(k, z)
        q = p.get(k)
        sign = "-" if not q or q[0][0] not in "+-" else "yes" if (c > 0) == (q[0][0] == "+") else "NO"
        print(f"| {k} | {source(k)} | {a[k]:.2f} | {b[k]:.2f} | {c:+.2f} | {show(r)} | {show(e)} | {beyond(c, r, e)} | {q[0] if q else '-'} | {sign} |")
    print()
    edge(a, "this year"), edge(b, "step 1")
    x, y = watch(ls.Run(test)), watch(ls.Run(control))
    print("\n| dynamics to watch | this run | step 1 |\n|---|---|---|")
    for k in x:
        print(f"| {k} | {x[k]} | {y[k]} |")
    print("\nrows that could not be made:", ", ".join(sorted(set(ma) | set(mb))) or "none")
    print("\n## Has the high air settled? This run minus step 1 at the same dates, means of 73 days from the common start [K]\n")
    for k, v in trend(test, control).items():
        r = noise(k, z)[0]
        h = np.mean(v[-2:]) - np.mean(v[-5:-3])  # last 146 days against the first 146 of the year read
        print(f"- {k}: " + " ".join(f"{x:+.2f}" for x in v) + f"; within the year read {h:+.2f}, range of years {show(r)}: {'settled' if r is not None and abs(h) <= r else 'still moving'}")


def selftest():
    sig = np.array([0.02, 0.05, 0.1, 0.2, 0.5, 0.9])
    t = (200 + 10 * np.log(sig / 0.02))[:, None, None] * np.ones((6, 64, 128))
    ps = np.full((64, 128), 1e5)
    d = high_air(t, ps, sig)
    assert abs(d["T 50 hPa, globe"] - (200 + 10 * np.log(2.5))) < 1e-9 and abs(d["T 200 hPa, tropics"] - (200 + 10 * np.log(10))) < 1e-9
    assert abs(at_pressure(t, ps, sig, 70)[3, 4] - (200 + 10 * np.log(3.5))) < 1e-9
    assert abs(d["coldest layer 40-300 hPa, tropics"] - (200 + 10 * np.log(2.5))) < 1e-9
    assert [band(*x) for x in BANDS] == ["90S-60S", "60S-30S", "30S-0", "0-30N", "30N-60N", "60N-90N"]
    assert noise("x, latitude", {"rows": {"x, latitude": {"range": 0.0}}, "two equal years": {}}) == (2.8, None)
    assert [beyond(*x) for x in ((-3, 1, 2), (1.5, 1, 2), (3, None, 1), (0.5, 1, None), (3, None, None))] == ["yes", "no", "yes, one measure only (one pair)", "no, one measure only (range)", "not known"]
    # wind from temperatures: T falling by 1 K per degree of latitude toward the north pole, the same at all levels
    a = 1 / np.radians(1)
    u = balanced_wind((250 - a * np.radians(ls.LAT))[None] * np.ones((6, 1)), np.full(64, 1e5), np.zeros(64), sig)
    j, k = int(np.abs(ls.LAT - 60).argmin()), 20
    want = ls.RD / (2 * 7.292e-5 * np.sin(np.radians(ls.LAT[j])) * 6.371e6) * a * np.log(JET_P[0] / JET_P[k])
    assert abs(u[k, j] / want - 1) < 1e-3 and u[k, j] > 0
    n = night_jet(np.where((np.abs(ls.LAT - ls.LAT[j]) < 0.1)[None] & (np.arange(31) == k)[:, None], 50.0, 0.0), 1)
    assert n.pop(", at 60 degrees and 10 hPa") == 0 and n == {"": 50.0, ", latitude": float(ls.LAT[j]), ", pressure hPa": float(JET_P[k] / 100)}
    v = night_jet(np.abs(ls.LAT)[None] * np.ones((31, 1)), -1)[", at 60 degrees and 10 hPa"]
    assert abs(v - 60) < 1e-9 and abs(night_jet(np.abs(ls.LAT)[None] * np.ones((31, 1)), 1)[", at 60 degrees and 10 hPa"] - 60) < 1e-9
    print("selftest: as expected")


if __name__ == "__main__":
    dict(ranges=ranges, base=base, sheet=sheet, jet_check=jet_check, selftest=selftest)[sys.argv[1]](*sys.argv[2:])
