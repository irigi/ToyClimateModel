#!/usr/bin/env python3
"""THAI Hab 1: the model's radiation on its own columns against a line-by-line code (heat) and RRTMG (light), day half and night half.
Offline; information only. Method, checks, limits and what each outcome means were written first: docs/plans/hab1-columns.md
(from 1 Jan 2027, third part: the line-by-line code of the longwave repair, tools/lbl_cloudy.py).

  P=.rrtmg/bin/python; A="--bin PROGRAM --run out/hab1/info --lines TAB HITRAN CKD_4.1.1.nc --earth GLOBE.npz L0.npy L1.npy --out DIR"
  $P tools/hab1_columns.py $A time       # seconds for one column; prints no flux
  $P tools/hab1_columns.py $A checks     # A to C: our radiation, RRTMG's light
  $P tools/hab1_columns.py $A lines      # D, E: line by line; writes which rows may be read
  $P tools/hab1_columns.py $A fluxes     # refuses if no row may be read; saves, prints no flux; goes on where it stopped
  $P tools/hab1_columns.py $A score      # the reading, only the rows whose part of E held
  $P tools/hab1_columns.py $A figure

Line data and tables stay outside git; only fluxes are written. --lock FILE is held for one column at a time.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import red_star_columns as r  # noqa: E402
from ben1_lbl import TREF  # noqa: E402
from lbl_cloudy import EARTH_AIR, KEYS  # noqa: E402
from lbl_dry import SB  # noqa: E402
from thai_hab1 import day_weight  # noqa: E402

M_N2, G_RRTMG = 28.0134e-3, 9.80665
NO_GAS = {"O2": 0.0, "CH4": 0.0, "N2O": 0.0}
NLEV, NLON = r.NLEV, r.NLON
HALVES = ("globe", "day half", "night half")
MAIN, OLD, LEV = ("43", "iso"), ("411", "iso"), ("43", "lev")  # continuum, treatment of the layers
WAYS = (MAIN, OLD, LEV, ("411", "lev"))


@contextlib.contextmanager
def turn(path):
    """The reader lock, for one column."""
    if path is None:
        yield
        return
    with open(path) as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


# ---- columns ----------------------------------------------------------------------------------------------------------------
def places():
    """Two sets of 128 places: 4 longitudes a quarter turn apart in every row; the second set lies half-way between the first."""
    a = np.array(r.chosen())
    return a, a // NLON * NLON + (a % NLON + NLON // 8) % NLON


def sides(meta, w):
    """Weights of the globe, the day half and the night half, each with sum 1 over all columns; a cell on the terminator counts half."""
    lon = np.degrees(np.array(meta["grid"]["lon"], float))
    day = np.tile(day_weight(lon, meta["config"]["orbit"]["substellar_lon"]), r.NLAT)
    return [x / x.sum() for x in (w, w * day, w * (1 - day))]


def edges(c):
    """Lower and upper end of RRTMG's absorption table at the column's layers [K]."""
    ph = np.array(c["p_half"])
    p = 0.5 * (ph[1:] + ph[:-1]) / 100
    mid = np.interp(np.log(p), np.log(TREF[::-1, 0]), TREF[::-1, 1])
    return mid - 30, mid + 30


def parts(c):
    """Total cover and the paths of liquid and ice in the model's one cloudy part [kg/m2]."""
    frac, liq, ice = np.array(c["cloud"]).reshape(3, NLEV)
    frac = np.clip(frac, 0, 1)
    cc = r.total_cover(frac)
    thin = frac / cc if cc > 0 else 0 * frac
    return cc, liq * thin, ice * thin


# ---- the references ---------------------------------------------------------------------------------------------------------
def between(c, ground=None):
    """Temperature at the half levels, linear in p between the layers. Lowest: `ground`, or continued from the two lowest layers."""
    ph, t = np.array(c["p_half"]), np.array(c["t"])
    p = 0.5 * (ph[1:] + ph[:-1])
    w = (ph[1:-1] - p[:-1]) / (p[1:] - p[:-1])
    end = t[-1] + (t[-1] - t[-2]) * (ph[-1] - p[-1]) / (p[-1] - p[-2]) if ground is None else ground
    top = t[0] + (t[1] - t[0]) * (ph[0] - p[0]) / (p[1] - p[0]) if ground is None else t[0]
    return np.concatenate([[top], t[:-1] * (1 - w) + t[1:] * w, [end]])


def heat(lines, c, m_dry, tl):
    """Line by line: {way: 2 rows, clear and with the model's two parts, of (heat lost at the top, heat down at the ground)}."""
    cc, liq, ice = parts(c)
    f = lines.cloudy(np.array(c["p_half"]), np.array(c["t"]), np.array(c["q"]), c["ts"], c["gravity"], c["co2_ppm"] * 1e-6, m_dry,
                     r.K_LIQ * liq + r.K_ICE * ice, tl)
    f = {k: np.array([x[0, 0], x[1, -1]]) for k, x in f.items()}
    assert set(f) == set(KEYS)
    return {w: np.array([f[*w, "clear"], (1 - cc) * f[*w, "clear"] + cc * f[*w, "cloud"]]) for w in WAYS}


def own_mass(c):
    """RRTMG turns pressure into mass with Earth's gravity: the gases are scaled so that each layer holds the planet's own mass."""
    m = G_RRTMG / c["gravity"]
    return c | {"q": (np.array(c["q"]) * m).tolist(), "co2_ppm": c["co2_ppm"] * m}


def rrtmg(c, factor):
    """RRTMG on the model's two parts: rows (light up at the top, light taken by the ground, heat lost, heat down), clear and cloudy."""
    cc, liq, ice = parts(c)
    a, b, arriving = r.one_call(own_mass(c), factor, NO_GAS, ((liq + ice) > 0).astype(float), liq, ice, "ours", r.SEEDS[0])
    return a, (1 - cc) * a + cc * b, arriving


# ---- steps ------------------------------------------------------------------------------------------------------------------
def earth_columns(a, n=12):
    """Warm columns of the model Earth that the line-by-line code was already compared on (23 Dec 2026), the best inside RRTMG's table."""
    z = np.load(a.earth[0])
    used = np.concatenate([np.load(f)[:, 0] for f in a.earth[1:]]).astype(int)
    used = np.array(sorted(i for i in set(used.tolist()) if z["ts"][i] > 280 and z["inside"][i] > 0.99))
    if len(used) < 8:
        raise SystemExit(f"only {len(used)} warm Earth columns")
    pick = used[np.linspace(0, len(used) - 1, min(n, len(used))).round().astype(int)]
    out = []
    for i in pick:
        cloud = np.zeros(3 * NLEV)
        sig = 0.5 * (z["ph"][i][1:] + z["ph"][i][:-1]) / z["ph"][i][-1]
        low, high = np.argmin(abs(sig - 0.85)), np.argmin(abs(sig - 0.3))
        cloud[[low, high]] = 0.6, 0.4  # made up: one water and one ice cloud, for the check only
        cloud[NLEV + low], cloud[2 * NLEV + high] = 0.05, 0.02
        out.append({"p_half": z["ph"][i].tolist(), "t": z["t"][i].tolist(), "q": z["q"][i].tolist(), "ts": float(z["ts"][i]), "albedo": [0.06, 0.06],
                    "s0": 0.0, "mu0": 0.5, "co2_ppm": 400.0, "gravity": float(z["g"]), "cloud": cloud.tolist(), "spectrum": r.SUN_FILE})
    return out, z["inside"][pick], len(used)


def load(a):
    cols, w, last = r.year_end(a.run)
    return cols, w, last, json.loads((a.run / "meta.json").read_text())


def lines_of(a):
    from lbl_cloudy import Cloudy

    return Cloudy(*a.lines)


def timing(a):
    cols, *_ = load(a)
    m = lines_of(a)
    for k in (places()[0][0], places()[0][65]):
        t0 = time.time()
        with turn(a.lock):
            t1 = time.time()
            heat(m, cols[k], M_N2, between(cols[k]))
            t2 = time.time()
        print(f"one column line by line, clear and cloudy: {t2 - t1:.0f} s (waited {t1 - t0:.0f} s for the lock)", flush=True)


def tester(bad):
    def test(name, value, limit):
        good = abs(value) <= limit
        print(f"  {name:82} {value:8.3f}  limit {limit}  {'ok' if good else 'MISSED'}", flush=True)
        if not good:
            bad.append(name)

    return test


def checks(a):
    ok = a.out / "a_to_c_held.json"
    ok.unlink(missing_ok=True)
    bad = []
    test = tester(bad)
    cols, w, last, meta = load(a)
    globe, day, night = sides(meta, w)
    x, z = r.ours(a.bin, cols, False), r.ours(a.bin, cols, True)
    s0 = np.array([c["s0"] for c in cols]) @ w
    print("A. All 2048 columns with our own radiation less the run's last row")
    test("light arriving", s0 - last["rsdt"], 0.5)
    test("light taken up, clear", s0 - x[:, 0] @ w - last["asr_cs"], 1.5)
    test("light taken up", s0 - z[:, 0] @ w - last["asr"], 1.5)
    test("heat lost, clear", x[:, 2] @ w - last["olr_cs"], 1.5)
    test("heat lost", z[:, 2] @ w - last["olr"], 1.5)
    test("heat down at the ground", z[:, 3] @ w - last["rlds"], 1.5)

    fac = r.factors(cols[0]["spectrum"])
    a_set = places()[0]
    lit = [i for i in a_set if cols[i]["s0"] > 0]
    some = [own_mass(cols[i]) | {"s0": 340.0, "mu0": 0.5} for i in lit[::4]]
    none = np.zeros(NLEV)
    print(f"B. RRTMG's light, clear sky, {len(some)} lit columns at 340 W/m2 and cos 0.5")
    ones, star = ([r.one_call(c, f, NO_GAS, none, none, none, "ours", 150) for c in some] for f in (np.ones(14), fac))
    test("factors 1 less untouched, largest", max(abs(y[0][:2] - r.untouched(c | {"albedo": [c["albedo"][0]] * 2}, NO_GAS)).max() for y, c in zip(ones, some)), 0.01)
    test("light arriving less 340, this star, largest", max(abs(y[2] - 340.0) for y in star), 0.1)
    diff, wt = [], []
    for i in lit:
        lo, hi = edges(cols[i])
        c = cols[i] | {"t": np.clip(cols[i]["t"], lo, hi).tolist()}
        diff.append([rrtmg(c, fac)[1][k] - rrtmg(cols[i], fac)[1][k] for k in (0, 1)])
        wt.append(day[i])
    diff, wt = np.array(diff), np.array(wt) / np.sum([day[i] for i in a_set])
    print(f"C. Reach of RRTMG's light tables: air moved to the table's edge less air as it is, all-sky, {len(lit)} lit columns, mean of the day half")
    test("light sent back at the top", diff[:, 0] @ wt, 1.0)
    test("light taken by the ground", diff[:, 1] @ wt, 1.0)

    if bad:
        raise SystemExit(f"{len(bad)} missed: STOP")
    ok.write_text(json.dumps({"mark": mark(a, [])}))
    print("A to C held")


def vapour(c):
    return float(np.array(c["q"]) @ np.diff(c["p_half"]) / c["gravity"])


def lines(a):
    ok = a.out / "rows_held.json"
    ok.unlink(missing_ok=True)
    bad = []
    test = tester(bad)
    cols, w, _, meta = load(a)
    night = sides(meta, w)[2]
    m, none = lines_of(a), np.zeros(NLEV)
    warm, inside, _ = earth_columns(a)

    c = warm[len(warm) // 2]
    ph, t, q = (np.array(c[k]) for k in ("p_half", "t", "q"))
    with turn(a.lock):
        old = m.run(ph, t, q, c["ts"], c["gravity"], {"43": {"co2": 4e-4}, "411": {"co2": 4e-4, "ckd": "411"}})
        new = m.cloudy(ph, t, q, c["ts"], c["gravity"], 4e-4, EARTH_AIR, none, between(c))
    print("D. The new file, one Earth column and one cold night column")
    test("without cloud less the code it was taken from, all levels, largest", max(abs(new[*w_, "clear"] - old["_".join(w_)]).max() for w_ in WAYS), 0.01)
    dark = sorted((k for k, x in zip(cols, night) if x > 0), key=lambda k: k["t"][-1])
    c = dark[len(dark) // 2]
    whole = lambda paths: c | {"cloud": np.concatenate([(np.array(paths) > 0).astype(float), paths, none]).tolist()}  # noqa: E731
    with turn(a.lock):
        zero, thick = heat(m, whole(np.zeros(NLEV) + 1e-300), M_N2, between(c)), heat(m, whole(np.eye(NLEV)[-1] * 10.0), M_N2, between(c))
    test("a cloud without water less clear, largest", max(abs(x[1] - x[0]).max() for x in zero.values()), 1e-6)
    test("a black cloud in the lowest layer: heat down less that layer's full radiation", thick[MAIN][1, 1] - SB * c["t"][-1] ** 4, 0.5)
    if bad:
        raise SystemExit("D missed: STOP, no reading")

    print(f"E. Line by line less RRTMG, {len(warm)} Earth columns, share of their air inside RRTMG's table {inside.min():.4f} to {inside.max():.4f}; made-up clouds")
    d = {w_: [] for w_ in WAYS}
    iso, wet = [], []
    for k in warm:
        with turn(a.lock):
            x = heat(m, k, EARTH_AIR, between(k, k["ts"]))  # the edges climlab hands to RRTMG
        g = np.array(rrtmg(k, np.ones(14))[:2])[:, 2:]
        for w_ in WAYS:
            d[w_].append(x[w_] - g)
        wet.append(vapour(k))
    d = {k: np.array(v) for k, v in d.items()}  # column, sky, (lost, down)
    judged, held = d["411", "lev"], {}
    for j, (part, limit) in enumerate((("heat lost", 2.0), ("heat down", 5.0))):
        n = len(bad)
        for s, sky in enumerate(("clear", "clouds")):
            v = judged[:, s, j]
            test(f"{part}, {sky}: mean size (mean {v.mean():+.2f}, largest {abs(v).max():.2f})", abs(v).mean(), limit)
        held[part] = len(bad) == n
    print("   For information, mean / mean size: lost clear, lost clouds, down clear, down clouds")
    for w_, name in zip(WAYS, ("newer continuum, one temperature per layer", "older, one temperature per layer", "newer, temperature varying in the layer", "older, varying (judged)")):
        print(f"   {name:42}" + "".join(f"  {d[w_][:, s, j].mean():+6.2f} /{abs(d[w_][:, s, j]).mean():5.2f}" for j in (0, 1) for s in (0, 1)))
    print("   Older less newer continuum, clear, by vapour [kg/m2]: columns, heat lost, heat down")
    o, wet = d["411", "lev"][:, 0] - d["43", "lev"][:, 0], np.array(wet)
    for lo, hi in ((0, 10), (10, 20), (20, 40), (40, 1000)):
        k = (wet >= lo) & (wet < hi)
        if k.any():
            print(f"   {lo:3} to {hi:4}: {k.sum():3} {o[k, 0].mean():+7.2f} {o[k, 1].mean():+7.2f}")
    if not any(held.values()):
        raise SystemExit("both parts of E missed: the question closes as 'cannot be told with our tools'")
    ok.write_text(json.dumps({"night half": held["heat down"], "globe": held["heat lost"], "mark": mark(a, [])}))
    print("rows that may be read:", "night half" * held["heat down"], "globe" * held["heat lost"])


def mark(a, cols):
    """Fingerprint of everything the saved reference fluxes hang on: columns, code, tables."""
    h = hashlib.sha256(json.dumps(cols).encode())
    for f in ("hab1_columns.py", "red_star_columns.py", "lbl_cloudy.py", "lbl_columns.py", "lbl_ref.py", "lbl_dry.py", "hot_top_columns.py", "cloud_optics_cause.py"):
        h.update((ROOT / "tools" / f).read_bytes())
    for f in sorted(pathlib.Path(a.lines[0]).glob("*.npy")):
        h.update(f"{f.name} {f.stat().st_size} {f.stat().st_mtime_ns}".encode())
    d = pathlib.Path(a.lines[1])
    for f in (*sorted(d.glob("ckd/*/data/*.nc")), d / "N2-N2_2021.cia", d / "CO2-CO2_2024.cia", a.lines[2], a.bin, *sorted(f for f in (a.run / "restart").rglob("*") if f.is_file())):
        h.update(pathlib.Path(f).read_bytes())
    return h.hexdigest()


def allowed(a):
    """Which rows may be read; only with the code the checks were made with."""
    now = mark(a, [])
    for f in (a.out / "a_to_c_held.json", a.out / "rows_held.json"):
        if not f.exists():
            raise SystemExit("run the steps `checks` and `lines` first, or one of them was missed")
        d = json.loads(f.read_text())
        if d["mark"] != now:
            raise SystemExit("code, tables, program or run changed since the checks: run `checks` and `lines` again")
    return d


def fluxes(a):
    allowed(a)
    cols, *_ = load(a)
    idx = np.concatenate(places())
    pick = [cols[i] for i in idx]
    now = mark(a, pick)
    store = a.out / "fluxes.npz"
    z = dict(np.load(store)) if store.exists() else {"idx": idx, "ref": np.full((len(idx), len(WAYS), 2, 4), np.nan), "mark": now}
    if not np.array_equal(z["idx"], idx) or str(z["mark"]) != now:
        raise SystemExit("saved fluxes belong to other places, columns, code or tables: move the file away")
    z["ours"] = np.stack([r.ours(a.bin, pick, False), r.ours(a.bin, pick, True)], axis=1)
    fac, m = r.factors(cols[0]["spectrum"]), lines_of(a)
    t0 = time.time()
    for n, c in enumerate(pick):
        if np.isfinite(z["ref"][n]).all():
            continue
        with turn(a.lock):
            h = heat(m, c, M_N2, between(c))
            light = rrtmg(c, fac)[:2] if c["s0"] > 0 else np.zeros((2, 4))
        z["ref"][n] = [[[*light[k][:2], *h[w][k]] for k in (0, 1)] for w in WAYS]
        tmp = store.with_suffix(".tmp.npz")
        np.savez(tmp, **z)
        tmp.replace(store)
        if n % 16 == 15:
            print(f"{n + 1} of {len(pick)} columns, {time.time() - t0:.0f} s", flush=True)
    print("done")


def word(x, h, others, most, part, under):
    """The reading fixed beforehand. x: error, h: chance error of the places, others: the error against the reference's other ways."""
    names = [("opposite sign: not the cause", -np.inf, -under), ("not", -under, part), ("a part", part, most), ("most", most, np.inf)]
    near = [n for n, lo, hi in names if (x + h >= lo and x - h < hi) or any(lo <= y < hi for y in others)]
    return near[0] if len(near) == 1 else "between: " + " / ".join(near)


def score(a):
    may = allowed(a)
    cols, w, _, meta = load(a)
    z = np.load(a.out / "fluxes.npz")
    if str(z["mark"]) != mark(a, [cols[i] for i in z["idx"]]) or not np.isfinite(z["ref"]).all():
        raise SystemExit("columns are missing, or the saved fluxes belong to other code")
    whole, idx = sides(meta, w), z["idx"]
    sets = [slice(0, len(idx) // 2), slice(len(idx) // 2, len(idx))]
    places_ = [(0, "AT THE TOP, heat kept", may["globe"]), (1, "AT THE GROUND, light taken and heat coming down", may["night half"])]
    err = {}  # half -> way, set, place, term
    print("Ours less reference, W/m2; plus = the planet keeps more, or the ground receives more, than in the reference (ours too warm).")
    print(f"Mean of both sets of places; 'places' = difference between the two sets. {len(idx)} columns, one saved state. Reference: newer continuum, one temperature per layer.")
    for name, v in zip(HALVES, whole):
        share = [v[idx[s]] / v[idx[s]].sum() for s in sets]
        ours = np.array([r.kept(z["ours"][s, 0], z["ours"][s, 1], x) for s, x in zip(sets, share)])  # set, place, term
        ref = np.array([[r.kept(z["ref"][s, k, 0], z["ref"][s, k, 1], x) for s, x in zip(sets, share)] for k in range(len(WAYS))])
        e = err[name] = ours - ref
        n = int((v[idx] > 0).sum())
        for k, place, open_ in places_:
            if not open_:
                print(f"\n{name}, {place}: not read, its part of check E was missed")
                continue
            rows = [("ours", ours[:, k].mean(0)), ("reference", ref[0, :, k].mean(0)), ("ERROR", e[0, :, k].mean(0)), ("  places", abs(e[0, 0, k] - e[0, 1, k])),
                    ("reference: older less newer continuum", (ref[1] - ref[0])[:, k].mean(0)), ("reference: varying less one temperature", (ref[2] - ref[0])[:, k].mean(0))]
            r.table(f"{name}, {n} columns: {place}", rows)
            t = e[0, :, k].sum(1)
            print(f"{'  sum of the four, places':44}{'':60}{abs(t[0] - t[1]):+9.2f}")
    top, low = (lambda h, t: err[h][:, :, 0][:, :, t].sum(-1)), (lambda h, t: err[h][:, :, 1][:, :, t].sum(-1))  # way, set

    def line(text, x, lim=None):
        m, h, (old, lev) = x[0].mean(), abs(x[0, 0] - x[0, 1]), x[1:3].mean(1)
        print(f"  {text}: {m:+.2f}, places {h:.2f}; against the older continuum {old:+.2f}, against varying layers {lev:+.2f}" + ("" if lim is None else f" -> {word(m, h, (old, lev), *lim)}"))

    print("\nREADING (instant error with air, vapour, clouds and motion held: 'most' = large enough to explain it, not shown to be the cause)")
    if may["night half"]:
        line("night half, heat down at the ground, with clouds", low("night half", [2, 3]), (11.0, 5.0, 5.0))
        line("no limit: night half, heat down at the ground, without clouds", low("night half", [2]))
    if may["globe"]:
        line("globe, heat the planet keeps at the top, light and heat", top("globe", [0, 1, 2, 3]), (6.0, 2.0, 2.0))
        line("no limit: night half, heat lost at the top, with clouds (plus = ours loses more)", -top("night half", [2, 3]))
        line("no limit: night half, heat lost at the top, without clouds", -top("night half", [2]))
    (a.out / "errors.json").write_text(json.dumps({"may": [o for *_, o in places_]} | {k: [x[0, :, p].tolist() if o else None for p, _, o in places_] for k, x in err.items()}, indent=1))


def figure(a):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = json.loads((a.out / "errors.json").read_text())
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), constrained_layout=True, sharey=True)
    for k, (x, title) in enumerate(zip(ax, ("At the top: heat the planet keeps", "At the ground: light taken, heat coming down"))):
        if not d["may"][k]:
            x.set_title(title + "\n(not read)")
            continue
        for name, colour, mark, off in (("day half", "#c98500", "o", -0.2), ("globe", "#555555", "s", 0.0), ("night half", "#256abf", "D", 0.2)):
            e = np.array(d[name][k])
            e = np.concatenate([e, e.sum(1, keepdims=True)], axis=1)
            x.errorbar(e.mean(0), np.arange(5) + off, xerr=abs(e[0] - e[1]), fmt=mark, color=colour, ms=7, lw=1.2, label=name)
        x.axvline(0, color="#666666", lw=0.8)
        x.axhline(3.5, color="#dddddd", lw=1)
        x.set(title=title, xlabel="ours less reference [W/m²], plus = ours too warm")
        x.set_yticks(range(5), [*r.TERMS, "sum"])
        x.spines[["top", "right"]].set_visible(False)
        x.grid(axis="x", color="#e7e7e7", lw=0.6)
    ax[0].invert_yaxis()
    fig.legend(*ax[d["may"].index(True)].get_legend_handles_labels(), frameon=False, loc="outside lower center", ncols=3)
    fig.savefig(a.out / "hab1_columns.png", dpi=120)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bin", type=pathlib.Path, required=True)
    ap.add_argument("--run", type=pathlib.Path, required=True)
    ap.add_argument("--lines", nargs=3, required=True)
    ap.add_argument("--earth", nargs="+", required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--lock")
    ap.add_argument("step", choices=("time", "checks", "lines", "fluxes", "score", "figure"))
    a = ap.parse_args()
    a.bin = a.bin.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    {"time": timing, "checks": checks, "lines": lines, "fluxes": fluxes, "score": score, "figure": figure}[a.step](a)


if __name__ == "__main__":
    main()
