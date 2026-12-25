#!/usr/bin/env python3
"""The reading sheet of the Earth ladder (docs/plans/earth-ladder.md, sections 3 and 4), from saved output only.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/ladder_sheet.py ranges                   # years 2-6 of the gate -> docs/plans/earth-ladder-ranges.json
    $P tools/ladder_sheet.py air RUN K N              # 10 m state over the open sea from the hourly stream, part K of N
    $P tools/ladder_sheet.py measure RUN              # every row of the sheet -> out/ladder/sheet/<name>.json
    $P tools/ladder_sheet.py split TEST CONTROL K N   # step 1: evaporation of the new law on the control's air, term by term
    $P tools/ladder_sheet.py sheet TEST CONTROL [--step1 | --snow | --rain]   # CONTROL A+B: mean of two years in two folders
    $P tools/ladder_sheet.py snow_ranges              # section D: years 2-6 of the gate -> docs/plans/earth-ladder-ranges-snow.json
    $P tools/ladder_sheet.py predicted                # step 1: the prediction for the net heat into the sea, by band

A run is read over the window of its own climatology, which must be whole years. How the words of the plan are put into numbers
(written before the run):
- Range: largest minus smallest of the gate's single years 2-6. "every step": from the running totals in diagnostics.csv, the same
  quantity as in the runs. "snapshots": from that year's 73 snapshots, 5 days apart; the runs' own values are 6-hourly or hourly
  means, so this range also holds the error of the sampling and is rather too wide (a change is called too late, not too early).
  Everything else: "not known"; beside it, as information without a reading, how far two years 7 of the same model differ (the
  gate's viewer year minus the control; made after a rebuild, so another course of the weather).
- Open sea: no land, sea ice below 0.01 in that month (tools/surface_heat_split.py); land: at least half land (rain, temperature) or
  0.99 land with a reference value (heat split); the rest of the globe is ice and coast.
- Local summer: June-August north, December-February south of the equator. India: 10-25N, 70-90E (box of the P5 row).
- Up = warming the air; net heat into the sea is down. Observed values are the references already used in this project.
"""
import argparse
import contextlib
import io
import itertools
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import rain_evap_climate as rc  # noqa: E402
import rain_evap_records as rr  # noqa: E402
import scorecard as sc  # noqa: E402
import sea_air  # noqa: E402
import surface_heat_split as shs  # noqa: E402

ROOT, DATA = wb.ROOT, wb.DATA
GATE = DATA / "out/q56/t42_gate_x81"
OUT = ROOT / "out/ladder/sheet"
RANGES = ROOT / "docs/plans/earth-ladder-ranges.json"
STEP1 = ROOT / "out/ladder/sea/years"
VEG, FIX = ROOT.parent / "tcm-wt-veg/out/surface-heat", ROOT.parent / "tcm-wt-physfix3/out/sea-air"
sc.ROOT, shs.OUT, sea_air.OUT = DATA, str(VEG), FIX  # references, read only
LV, CP, G, RD, K = shs.LV, shs.CP, shs.G, shs.RD, shs.K
YEAR = 365.25
MM = 86400 / LV  # W m-2 -> mm/day
LAT, LON, W2 = wb.grid()
W = W2 / W2.sum()
LAND = np.load(DATA / "reference/derived/t42/land.npy").astype(float)
BANDS = [("60S-60N", -60, 60), ("60S-40S", -60, -40), ("40S-20S", -40, -20), ("20S-20N", -20, 20), ("20N-40N", 20, 40), ("40N-60N", 40, 60)]
TENS = [(a, a + 10) for a in range(-80, 80, 10)]
side = lambda x: f"{abs(x)}{'S' if x < 0 else 'N' if x else ''}"  # noqa: E731
CLASS = "driest <60°"


def gm(x, m=None):
    """Area mean of a map, or of [month, lat, lon] over the months and cells of m."""
    w = np.broadcast_to(W, x.shape) * (1.0 if m is None else m)
    ok = np.isfinite(x) & (w > 0)
    return float((x[ok] * w[ok]).sum() / w[ok].sum())


# ---- sources ------------------------------------------------------------------------------------------------------------
class Run:
    """A run read over its climatology window."""

    def __init__(self, path):
        self.path = pathlib.Path(path).resolve()
        self.meta, self.c, self.info, self.diag = sc.load(self.path)
        self.t0 = self.info["start_s"] / 86400
        self.t1 = self.diag["time_s"][-1] / 86400
        n = (self.t1 - self.t0) / YEAR
        if abs(n - round(n)) > 1e-3 or round(n) < 1:
            raise SystemExit(f"{path}: the window {self.t0}-{self.t1} days is not whole years")
        first = round(self.t0 / YEAR) + 1
        self.years = list(range(first, first + round(n)))
        self.name = f"{self.path.parent.name}_{self.path.name}"
        shs.RUNS[self.name] = (str(self.path), self.t0, self.t1)
        self.law = "smooth" if '"ocean_scalar_roughness": "smooth"' in json.dumps(self.meta["config"]) else "momentum"

    def get(self, n):
        return np.load(self.c / f"monthly_{n}.npy").astype(float)

    def steps(self):
        return snaps(self.path, self.t0, self.t1)


class Both:
    """Several years of one run in folders of equal length: the mean of their monthly maps, for the rows that are not linear in the maps."""

    def __init__(self, runs):
        self.runs, self.path, self.meta = runs, runs[0].path, runs[0].meta

    def get(self, n):
        return np.mean([r.get(n) for r in self.runs], 0)


class Year:
    """One model year of the gate, from its snapshots."""

    def __init__(self, y):
        self.path, self.years, self.t0, self.t1 = GATE, [y], (y - 1) * YEAR, y * YEAR
        self.meta, _, _, self.diag = sc.load(GATE)

    def get(self, n):
        a, c = [0.0] * 12, np.zeros(12)
        for s in self.steps():
            k = month(s)
            a[k] = a[k] + np.load(self.path / f"fields/{n}_{s:06d}.npy").astype(float)
            c[k] += 1
        return np.stack([x / k for x, k in zip(a, c)])

    def steps(self):
        return snaps(self.path, self.t0, self.t1)


def snaps(path, t0, t1):
    s = sorted(int(f.stem.split("_")[1]) for f in (path / "fields").glob("ts_[0-9]*.npy"))
    return [x for x in s if t0 < x / 96 <= t1]


def month(step):
    return min(int(((step - 1) / 96 / YEAR) % 1 * 12), 11)


# ---- rows ---------------------------------------------------------------------------------------------------------------
def running(diag, day, before=None):
    """{column: running total at `day`}, linear between the rows of the table. A run writes no row at its start; a day before the
    first row is therefore taken from the last row of the run it continues, `before`, which must be that very day. The totals must
    carry on: rain and evaporation between the two at 0.5 to 2 times their rate over the next row. Nothing is extrapolated."""
    t = diag["time_s"] / 86400
    if t[0] <= day <= t[-1]:
        return {k: float(np.interp(day, t, v)) for k, v in diag.items()}
    if day > t[-1] or before is None:
        raise SystemExit(f"day {day} is outside the table, {t[0]}-{t[-1]}")
    last = before["time_s"][-1] / 86400
    if abs(last - day) > 1e-6:
        raise SystemExit(f"the preceding run ends on day {last}, the window starts on day {day}")
    for k in ("cum_precip", "cum_evap"):
        first, then = (diag[k][0] - before[k][-1]) / (t[0] - day), (diag[k][1] - diag[k][0]) / (t[1] - t[0])
        if not 0.5 * then <= first <= 2 * then:
            raise SystemExit(f"{k} does not carry on from the preceding run: {first} a day, then {then}")
    return {k: float(v[-1]) for k, v in before.items()}


def totals(r):
    """Global means of every step over the window, from the running totals. Every run of the ladder continues the gate, step 1's year 9
    continues step 1."""
    before = None if r.path == GATE else sc.load(STEP1 if r.path == STEP1.with_name("year9") else GATE)[3]
    a, b = running(r.diag, r.t0, before), running(r.diag, r.t1)
    area = 4 * np.pi * r.meta["planet"]["radius"] ** 2
    f = lambda n: (b[n] - a[n]) / ((r.t1 - r.t0) * 86400) / area  # noqa: E731
    return {"rain globe": f("cum_precip") * 86400, "evaporation globe": f("cum_evap") * 86400, "net top": f("cum_toa_net"),
            "net surface": f("cum_sfc_net"), "runoff": f("cum_runoff") * 86400}


def overlap(cl):
    clear, prev = np.ones(cl.shape[1:]), np.zeros(cl.shape[1:])
    for x in cl:  # maximum-random, as crate::physics::radiation::solver::cloud_cover
        ok = prev < 1
        clear = np.where(ok, clear * (1 - np.maximum(x, prev)) / np.where(ok, 1 - prev, 1), 0)
        prev = x
    return 1 - clear


def from_snapshots(r, layers):
    """Liquid and ice of the clouds, and the cover of low, middle and high cloud where the hourly stream has none."""
    sig = np.array(r.meta["sigma"])
    load = lambda n, s: np.load(r.path / f"fields/{n}_{s:06d}.npy").astype(float)  # noqa: E731
    out = {}
    for s in r.steps():
        cl, t = load("cl", s), load("t", s)
        q, ice = cl * load("cldwp", s) * 1e3, np.clip((273.15 - t) / 20, 0, 1)  # the model's phase rule
        d = {"liquid": gm((q * (1 - ice)).sum(0)), "ice": gm((q * ice).sum(0))}
        if layers:
            d |= {n: gm(overlap(cl[(sig > a) & (sig <= b)])) for n, a, b in (("low", 0.68, 9), ("middle", 0.44, 0.68), ("high", 0, 0.44))}
        for k, v in d.items():
            out.setdefault(k, []).append(v)
    return {k: float(np.mean(v)) for k, v in out.items()}


def stream_mean(r, n):
    s, c = 0.0, 0
    for x in wb.hourly(r.path, n):
        s, c = s + x.astype(float).sum(0), c + len(x)
    return gm(s / c)


def sea_mask(r):
    land = np.load(next(iter(sorted((r.path / "fields").glob("land_*.npy"))))) == 0
    return land & (r.get("sic") < 0.01)


def lowest_and_850(r):
    """Monthly q [g/kg] and T of the lowest level and of 850 hPa."""
    q, t, ps = r.get("q"), r.get("t"), r.get("ps")
    sig, k = np.array(r.meta["sigma"]), list(sea_air.LEV).index(850)
    lev = lambda x: np.stack([sea_air.to_levels(x[m], ps[m], sig)[k] for m in range(12)])  # noqa: E731
    return 1e3 * q[:, -1], 1e3 * lev(q), lev(t)


def common(r):
    """Rows that can be made from a run's monthly maps and from the snapshots of one year alike."""
    d, m = {}, {}

    def get(n):
        if n not in m:
            m[n] = r.get(n)
        return m[n]

    def row(names, f):
        try:
            d.update(f(*(get(n) for n in names)))
        except FileNotFoundError:
            pass

    land, lat3 = LAND >= 0.5, LAT[:, None] * np.ones(128)
    row(["olr"], lambda a: {"olr": gm(a)})
    row(["asr", "asr_cs"], lambda a, b: {"sw cloud": gm(a) - gm(b), "asr": gm(a)})
    row(["olr", "olr_cs"], lambda a, b: {"lw cloud": gm(b) - gm(a)})
    row(["clt"], lambda a: {"cloud cover": gm(a)})
    row(["clwvi"], lambda a: {"cloud water": 1e3 * gm(a)})

    def temperature(t):
        jja, djf = t[list(sc.JJA)].mean(0), t[list(sc.DJF)].mean(0)
        return {"T land year": gm(t.mean(0), land), "T land summer": gm(np.where(lat3 > 0, jja, djf), land),
                "T land winter": gm(np.where(lat3 > 0, djf, jja), land)}
    row(["tas"], temperature)
    s_c = float(r.meta["config"]["surface"].get("snow_cover_scale", 15.0))
    mk = 4 * np.pi * r.meta["planet"]["radius"] ** 2 / 1e12
    row(["snw"], lambda s: {f"snow {n}": float((W * LAND * s[k] / (s[k] + s_c) * (lat3 > 0)).sum() * mk) for n, k in (("February", 1), ("August", 7))})
    row(["sic"], lambda s: {f"ice {n}": float((W * (1 - LAND) * s * (h * lat3 > 0)).sum() / 12 * mk) for n, h in (("north", 1), ("south", -1))})

    _, _, _, obs, _, reg = wb.observed()
    gp = np.load(DATA / "reference/derived/t42/pr.npy").astype(float)
    india = sc.in_box(LAT, LON, (10, 25, 70, 90))

    def rain(p):
        p = p * 86400
        y, o = p.mean(0), gp.mean(0)
        z, (mx, ce) = y.mean(1), rr.belt(y.mean(1), LAT, W[:, 0])
        return {"rain sea": gm(y, LAND < 0.5), "rain land": gm(y, land), "rain driest": YEAR * gm(y, reg[CLASS]),
                "rain India": gm(p[list(sc.JJA)].mean(0), india), "rain zonal corr": sc.wcorr(z, o.mean(1), W[:, 0]),
                "rain map corr": sc.wcorr(y, o, W), "belt maximum": mx, "belt centroid": ce}
    row(["precip"], rain)

    def jets(u):
        o = {}
        for n, ms, s in (("north", sc.DJF, (LAT > 15) & (LAT < 70)), ("south", sc.JJA, (LAT < -15) & (LAT > -70))):
            z = u[list(ms)].mean(0).mean(1)
            j = np.where(s)[0][z[s].argmax()]
            o |= {f"jet {n}": float(z[j]), f"jet {n} lat": float(LAT[j])}
        return o
    row(["u200"], jets)
    sea = sea_mask(r)
    row(["ts", "tas"], lambda a, b: {"sea minus 2 m": gm(a - b, sea)})
    try:
        ql, q8, t8 = lowest_and_850(r)
        d |= {"q lowest": gm(ql, sea), "q 850": gm(q8, sea), "T 850": gm(t8, sea)}
    except FileNotFoundError:
        pass
    return d


def heat(r):
    """The surface's heat by kind of surface, the air's budget, the heat into the sea, water by surface."""
    h, e, down = r.get("shf"), r.get("lhf"), r.get("surface_heat")
    cl = shs.classes(r.name)
    sea = cl["sea"]
    d = {"H sea": gm(h, sea), "LE sea": gm(e, sea), "H globe": gm(h), "LE globe": gm(e), "net sea": gm(down, sea),
         "net sea globe": float((W * down * sea).sum() / 12), "sea share": float((W * sea).sum() / 12)}
    nocs = sea & (shs.nocs()["cov"] > 0.5)
    for n, a, b in BANDS:
        m = nocs & ((LAT > a) & (LAT < b))[:, None]
        d |= {f"H {n}": gm(h, m), f"LE {n}": gm(e, m)}
    for a, b in TENS:
        m = sea & ((LAT > a) & (LAT <= b))[:, None]
        if (W * m).sum() / 12 > 1e-3:
            d[f"net {side(a)}-{side(b)}"] = gm(down, m)
    ref = shs.land_ref()
    m = (shs.static(r.name, "land") >= 0.99) & (ref["cov"].mean(0) > 0.5) & (LAT > -60)[:, None] & np.isfinite(ref["le"].mean(0))
    d |= {"H land": gm(h.mean(0), m), "LE land": gm(e.mean(0), m)}
    d["EF land"] = d["LE land"] / (d["LE land"] + d["H land"])
    up = r.get("rlus") - r.get("rlds")
    d["air longwave"] = gm(r.get("olr")) - gm(up)
    sun = r.get("sfc_net") + h + e + up  # sfc_net holds everything but the melting of falling snow
    d["air sunlight"] = gm(r.get("asr")) - gm(sun)
    d |= {"SW sea": gm(sun, sea), "LW sea": gm(-up, sea), "melt sea": gm(down - r.get("sfc_net"), sea)}
    p, v, c, ro = (r.get(n) * 86400 for n in ("precip", "evap", "precip_conv", "mrro"))
    d["convective share"] = gm(c) / gm(p)
    d["runoff share"] = gm(ro) / float((W * p.mean(0) * LAND).sum())
    for k, x in cl.items():
        d |= {f"P {k}": float((W * p * x).sum() / 12), f"E {k}": float((W * v * x).sum() / 12)}
    return d


def health(r):
    """Section A: {row: (met or None, text)}."""
    m = sc.world_metrics(r.path, r.meta, r.c, r.info, r.diag)
    h = r.meta["run_health"]
    done = r.path.parent / f"{r.path.name}.done"
    code = (done.read_text().split() or [None])[0] if done.exists() else None
    bad = [k for k, v in r.diag.items() if not np.isfinite(v).all()]
    bad += [f.name for f in sorted(r.c.glob("m[eo][an]*_*.npy")) if not np.isfinite(np.load(f)).all() and not f.name.endswith("tos.npy")]
    v = h["vertical_courant_max"]
    v = v["value"] if isinstance(v, dict) else v
    o = {"exit code 0": (None if code is None else code == "0", str(code)),
         "no abort (steps in a row above the limit)": (h["longest_above_limit"] < h["abort_steps"], f"{h['longest_above_limit']} of {h['abort_steps']}"),
         "no non-finite value": (not bad, ", ".join(bad[:5]) or "none"),
         "energy closure of the air <= 0.5 W m-2": (m["energy_closure_atm_W_m2"] <= 0.5, f"{m['energy_closure_atm_W_m2']:.3f}"),
         "water closure <= 1e-3 mm/day": (m["water_closure_system_mm_day"] <= 1e-3, f"{m['water_closure_system_mm_day']:.1e}"),
         "humidity fixer <= 1 % per day": (m["fixer_percent_per_day"] <= 1, f"{m['fixer_percent_per_day']:.3f}"),
         "storm index G <= 2.0": (m["storm_index_G"] <= 2, f"{m['storm_index_G']:.2f}"),
         "spectral Courant number < 1": (h["courant_max"]["value"] < 1, f"{h['courant_max']['value']:.3f}"),
         "vertical Courant number < 1": (v < 1, f"{v:.3f}")}
    return {k: (None if a is None else bool(a), b) for k, (a, b) in o.items()}, m


def gate_rows(r, m):
    """Rows of P4 and P5; the scorecard would write its class map into the run, so np.save is held."""
    save, np.save = np.save, lambda *a, **k: None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rows = sc.earth_energy(r.path, r.meta, r.c, r.info, r.diag, m) + sc.earth_amip(r.path, r.meta, r.c, r.info, r.diag, m)
    finally:
        np.save = save
    return {n: bool(ok) for n, ok in rows}


def storms(r):
    t = subprocess.run([sys.executable, str(ROOT / "tools/tropical_storms.py"), str(r.path)], capture_output=True, text=True, check=True).stdout
    wind = [float(x) for x in re.findall(r"wind\s+(\d+) m/s", t)]
    top = 0.0
    for u, v in zip(wb.hourly(r.path, "uas"), wb.hourly(r.path, "vas")):
        top = max(top, float(np.hypot(u, v).max()))
    return {"storms": int(t.split()[0]) / len(r.years), "storm wind": max(wind, default=float("nan")), "largest wind": top}


def measure(path):
    r = Run(path)
    a, m = health(r)
    d = totals(r) | common(r) | heat(r) | from_snapshots(r, False)
    d["albedo"] = 1 - d["asr"] / gm(r.get("rsdt"))
    d |= {n: stream_mean(r, k) for n, k in (("low", "cll"), ("middle", "clm"), ("high", "clh"))}
    st = rc.day_night(r.path)
    x, o = (np.array([v[k] for v in st.values()]) for k in ("model", "isd"))
    for n, f in (("mean", lambda z: z.mean(1)), ("maximum", lambda z: z[:, 0]), ("minimum", lambda z: z[:, 1]), ("range", lambda z: z[:, 0] - z[:, 1])):
        d |= {f"stations {n}": float(f(x).mean()), f"observed stations {n}": float(f(o).mean())}
    d["number of stations"] = len(st)
    ps7 = np.load(DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
    rh = wb.rainless(r.path, {CLASS: wb.observed()[5][CLASS]}, W2, wb.level_weights(ps7), True)
    d["rainless humidity"] = float(np.mean([rh[f"{y}|24 h|{CLASS}"]["rh"] for y in r.years]))
    air = air_load(r)
    if air is not None:
        sea = shs.classes(r.name)["sea"]
        d |= {"q 10 m": 1e3 * gm(air["q10"], sea), "T 10 m": gm(air["t10"], sea), "sea minus 10 m": gm(air["dt10"], sea), "wind 10 m": gm(air["u10"], sea)}
    d |= storms(r)
    res = {"run": str(r.path), "years": r.years, "law": r.law, "commit": r.meta["git_hash"], "A": a, "gate rows": gate_rows(r, m), "rows": d}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{r.name}.json").write_text(json.dumps(res, indent=1))
    print(OUT / f"{r.name}.json", len(d), "rows")


def ranges():
    """Single years 2-6 of the gate: {row: {years: [...], range, source}}."""
    exact = {y: totals(Year(y)) for y in range(2, 7)}
    snap = {}
    for y in range(2, 7):
        r = Year(y)
        t = r.diag["time_s"] / 86400
        sel = (t > r.t0) & (t <= r.t1)
        i = lambda n, s=sel, r=r: float(r.diag[n][s].mean())  # noqa: E731
        d = common(r) | from_snapshots(r, True)
        d["albedo"] = 1 - d["asr"] / i("rsdt")
        d["convective share"] = i("precip_conv") / (i("precip_conv") + i("precip_ls"))
        d["runoff share"] = exact[y]["runoff"] / float((W * r.get("precip").mean(0) * 86400 * LAND).sum())
        exact[y]["LE globe"] = exact[y]["evaporation globe"] / MM
        snap[y] = d
        print(y, len(d), flush=True)
    ps7 = np.load(DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
    rh = wb.rainless(GATE, {CLASS: wb.observed()[5][CLASS]}, W2, wb.level_weights(ps7))
    for y in snap:
        snap[y]["rainless humidity"] = rh[f"{y}|proxy|{CLASS}"]["rh"]
    pair = {}
    if all((OUT / f"{n}.json").exists() for n in ("q56_gate_view", "q141_year")):
        a, b = (json.loads((OUT / f"{n}.json").read_text())["rows"] for n in ("q56_gate_view", "q141_year"))
        pair = {k: a[k] - b[k] for k in a if k in b and not k.startswith(("observed", "number", "P ", "E "))}
    out = {}
    for src, t in (("every step", exact), ("snapshots", snap)):
        for k in t[2]:
            v = [float(t[y][k]) for y in sorted(t)]
            out[k] = {"years 2-6": v, "range": max(v) - min(v), "source": src}
    RANGES.write_text(json.dumps({"run": str(GATE), "rows": out, "two equal years": pair}, indent=1) + "\n")
    for k, v in out.items():
        print(f"{k:22s} {v['range']:.4g}  ({v['source']}; " + " ".join(f"{x:.4g}" for x in v["years 2-6"]) + ")")


# ---- the hourly stream over the open sea ----------------------------------------------------------------------------------
def nu(tl, tv, p):
    return 1.717e-5 * (tl / 273) ** 1.5 * 393 / (tl + 120) * RD * tv / p  # as tools/sea_heat_roughness_refs.py


def lengths(z0, us, film_nu, law):
    return (0.40 * film_nu / us, 0.62 * film_nu / us) if law == "smooth" else (z0, z0)


def bulk(ts, qs, thl, ql, ul, ps, law, n=30):
    """The model's law on the state of its lowest level (surface_flux.rs): sensible, latent, u*, 1/L, z, z0, z0h, z0q."""
    p = ps * shs.SIGMA_L
    tl = thl.copy()
    for _ in range(3):
        za = RD * tl * (1 + 0.608 * ql) / G * np.log(1 / shs.SIGMA_L)
        tl = thl - G * za / CP
    tv = tl * (1 + 0.608 * ql)
    w = np.sqrt(ul * ul + 1)
    sva, svs = CP * tv + G * za, CP * ts * (1 + 0.608 * qs)
    ri = G * za * (sva - svs) / (svs * w * w)
    us = 0.035 * np.maximum(ul, 0.5)
    for _ in range(n):
        z0 = np.maximum(1.5e-5, 0.018 * us * us / G)
        lm = np.log(za / z0)
        cn = (K / lm) ** 2
        cd = cn * shs.louis(ri, cn, za / z0, 7.4)
        us = 0.5 * us + 0.5 * np.sqrt(cd * w * ul)
    z0h, z0q = lengths(z0, np.maximum(np.sqrt(cd) * w, K / lm), nu(tl, tv, p), law)
    a = p / (RD * tv) * w * K * K / lm * shs.louis(ri, cn, za / z0, 5.3)
    rho = p / (RD * tv)
    h, e = a / np.log(za / z0h) * (ts - thl), a / np.log(za / z0q) * (qs - ql)
    il = -K * G * (h + 0.608 * tl * e) / rho / (tv * np.maximum(us, 1e-3) ** 3)
    return CP * h, LV * e, us, il, za, z0, z0h, z0q


def share(z, za, z0, il, psi):
    return np.maximum(shs.frac(z, za, z0, il, psi), 0.0)


def lowest(ts, qs, tas, huss, u10, ps, law, n=30):
    """The state of the lowest level that the model's own profile functions attach to its saved 2 m and 10 m values."""
    th2 = tas + G * 2 / CP
    thl, ql, ul = th2 - 0.1, huss.copy(), u10.copy()
    b = bulk(ts, qs, thl, ql, ul, ps, law, 8)
    il = np.zeros_like(ts)
    for _ in range(n):
        _, _, _, new, za, z0, z0h, z0q = b
        il = 0.5 * il + 0.5 * new
        thl = ts + (th2 - ts) / np.maximum(share(2.0, za, z0h, il, shs.psi_h), 0.05)
        ql = qs + (huss - qs) / np.maximum(share(2.0, za, z0q, il, shs.psi_h), 0.05)
        ul = u10 / np.maximum(share(10.0, za, z0, il, shs.psi_m), 0.05)
        b = bulk(ts, qs, thl, ql, ul, ps, law, 8)
    return thl, ql, ul, il, b


def hours(r, k, n):
    """Every fifth hour of the window over the open sea, part k of n: months, cells and the saved state."""
    sea, orog = shs.classes(r.name)["sea"], shs.static(r.name, "orog")
    sel = np.arange(0, shs.n_records(r.name), 5)[k::n]
    for part in np.array_split(sel, max(1, len(sel) // 40)):
        tas, days = shs.weather(r.name, "tas", part)
        ok = (days > r.t0) & (days <= r.t1)
        if not ok.any():
            continue
        part, tas, days = part[ok], tas[ok], days[ok]
        huss, u, v, psl = (shs.weather(r.name, x, part)[0] for x in ("huss", "uas", "vas", "psl"))
        mon = np.minimum(((days / YEAR) % 1 * 12).astype(int), 11)
        o = sea[mon]
        i, j, l = np.nonzero(o)
        ts, ta = shs.sst_at(r.name, days)[o], tas[o]
        ps = psl[o] * np.exp(-G * orog[j, l] / (RD * ta))
        yield (mon[i], j, l), ts, shs.SALT * shs.qsat(ts, ps), ta, huss[o], np.hypot(u, v)[o], ps


def collect(path, names, items):
    acc, cnt = np.zeros((len(names), 12, 64, 128)), np.zeros((12, 64, 128))
    for ix, v in items:
        good = np.all(np.isfinite(v), axis=0)
        f = np.ravel_multi_index(ix, cnt.shape)[good]
        cnt += np.bincount(f, minlength=cnt.size).reshape(cnt.shape)
        for i, x in enumerate(v):
            acc[i] += np.bincount(f, x[good], cnt.size).reshape(cnt.shape)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, acc=acc, cnt=cnt)


def merged(pattern, names):
    fs = sorted(OUT.glob(pattern + "_*of*.npz"))
    if not fs:
        return None
    if len(fs) != int(fs[0].stem.split("of")[-1]):
        raise SystemExit(f"{pattern}: parts missing, only {[f.name for f in fs]}")
    d = [np.load(f) for f in fs]
    with np.errstate(all="ignore"):
        return dict(zip(names, sum(x["acc"] for x in d) / sum(x["cnt"] for x in d)))


AIR = ["t10", "q10", "u10", "dt10", "h", "e"]


def air(path, k, n):
    r = Run(path)

    def items():
        for ix, ts, qs, ta, q, u, ps in hours(r, k, n):
            thl, ql, ul, il, (h, e, _, _, za, z0, z0h, z0q) = lowest(ts, qs, ta, q, u, ps, r.law)
            t10 = ts + (thl - ts) * share(10.0, za, z0h, il, shs.psi_h) - G * 10 / CP
            yield ix, (t10, qs + (ql - qs) * share(10.0, za, z0q, il, shs.psi_h), u, ts - t10, h, e)
    collect(OUT / f"air_{r.name}_{k}of{n}.npz", AIR, items())


def air_load(r):
    return merged(f"air_{r.name}", AIR)


COMBOS = list(itertools.product((0, 1), repeat=3))  # humidity, temperature, wind of the new air
SPLIT = ["h old", "e old"] + [f"{x} {''.join(map(str, c))}" for c in COMBOS for x in "he"]


def split(test, control, k, n):
    """The new law on the control's hourly air, whose lowest level is moved by the difference of the monthly means of the two runs
    (humidity, temperature; the wind by the ratio of the 10 m winds), one by one and together."""
    r, t = Run(control), Run(test)
    dq = t.get("q")[:, -1] - r.get("q")[:, -1]
    dth = t.get("t")[:, -1] - r.get("t")[:, -1]
    fu = t.get("sfcwind") / r.get("sfcwind")

    def items():
        for ix, ts, qs, ta, q, u, ps in hours(r, k, n):
            thl, ql, ul, _, b = lowest(ts, qs, ta, q, u, ps, r.law)
            v = [b[0], b[1]]
            for a, c, d in COMBOS:
                v += bulk(ts, qs, thl + c * dth[ix], ql + a * dq[ix], ul * (fu[ix] if d else 1.0), ps, t.law)[:2]
            yield ix, v
    collect(OUT / f"split_{t.name}_{r.name}_{k}of{n}.npz", SPLIT, items())


def shapley(v):
    """Share of each of the three changes, averaged over the six orders; v: {(a, b, c): value}."""
    out = np.zeros(3)
    for order in itertools.permutations(range(3)):
        at = [0, 0, 0]
        for i in order:
            before = v[tuple(at)]
            at[i] = 1
            out[i] += (v[tuple(at)] - before) / 6
    return out


# ---- the sheet ------------------------------------------------------------------------------------------------------------
ERA, NOCS, ST = "ERA5", "NOCS, same cells", "Stephens et al. 2012"


def observed():
    """{row: (value, source)}"""
    c = lambda n: float((np.load(DATA / f"reference/derived/t42/{n}.npy").astype(float).mean(0) * W).sum())  # noqa: E731
    up, down = c("rsut_ceres"), c("rsdt_ceres")
    o = {"olr": (c("rlut_ceres"), "CERES"), "albedo": (up / down, "CERES"), "net top": (down - up - c("rlut_ceres"), "CERES"),
         "sw cloud": (c("cre_sw_ceres"), "CERES"), "lw cloud": (c("cre_lw_ceres"), "CERES"), "cloud cover": (c("clt_ceres"), "CERES"),
         "H globe": (24.0, ST + ", +-7"), "LE globe": (88.0, ST + ", +-10"), "air longwave": (187.9, ST + ", +-12.5"), "air sunlight": (75.0, ST + ", +-10")}
    lat3, land = LAT[:, None] * np.ones(128), LAND >= 0.5
    R = lambda n: np.load(DATA / f"reference/derived/t42/{n}.npy").astype(float)  # noqa: E731
    p, _, reg = R("pr"), None, wb.observed()[5]
    y = p.mean(0)
    o |= {"rain globe": (gm(y), "GPCP"), "rain sea": (gm(y, LAND < 0.5), "GPCP"), "rain land": (gm(y, land), "GPCP"), "rain driest": (YEAR * gm(y, reg[CLASS]), "GPCP"),
          "rain India": (gm(p[list(sc.JJA)].mean(0), sc.in_box(LAT, LON, (10, 25, 70, 90))), "GPCP"), "rain zonal corr": (1.0, "GPCP"), "rain map corr": (1.0, "GPCP")}
    mx, ce = rr.belt(y.mean(1), LAT, W[:, 0])
    o |= {"belt maximum": (mx, "GPCP"), "belt centroid": (ce, "GPCP")}
    t = R("tas")
    jja, djf = t[list(sc.JJA)].mean(0), t[list(sc.DJF)].mean(0)
    o |= {"T land year": (gm(t.mean(0), land), "station maps, at their own height"), "T land summer": (gm(np.where(lat3 > 0, jja, djf), land), "as above"),
          "T land winter": (gm(np.where(lat3 > 0, djf, jja), land), "as above")}
    s = np.nan_to_num(R("snc")) * W * (lat3 > 0) * 4 * np.pi * 6.371e6 ** 2 / 1e12
    o |= {"snow February": (float(s[1].sum()), "reference map"), "snow August": (float(s[7].sum()), "reference map")}
    u = R("ua200")
    for n, ms, k in (("north", sc.DJF, (LAT > 15) & (LAT < 70)), ("south", sc.JJA, (LAT < -15) & (LAT > -70))):
        z = u[list(ms)].mean(0).mean(1)
        j = np.where(k)[0][z[k].argmax()]
        o |= {f"jet {n}": (float(z[j]), "NCEP"), f"jet {n} lat": (float(LAT[j]), "NCEP")}
    r = Run(ROOT / "out/q141/year")
    sea, nc = shs.classes(r.name)["sea"], shs.nocs()
    for n, a, b in BANDS:
        m = sea & (nc["cov"] > 0.5) & ((LAT > a) & (LAT < b))[:, None]
        o |= {f"H {n}": (gm(nc["shf"], m), NOCS), f"LE {n}": (gm(nc["lhf"], m), NOCS)}
    ref = shs.land_ref()
    m = (shs.static(r.name, "land") >= 0.99) & (ref["cov"].mean(0) > 0.5) & (LAT > -60)[:, None] & np.isfinite(ref["le"].mean(0))
    le, rn = gm(np.minimum(ref["le"].mean(0), ref["p"].mean(0)), m), gm(ref["rn"].mean(0), m)
    o |= {"LE land": (le, "X-BASE, at most the rain"), "H land": (rn - le, "CERES minus X-BASE"), "EF land": (le / rn, "X-BASE, CERES")}
    e = sea_air.references()["ERA5"]
    k = list(sea_air.LEV).index(850)
    o |= {"q 850": (gm(e["q"][:, k], sea), ERA), "T 850": (gm(e["t"][:, k], sea), ERA)}
    return o


# (key, words, unit, digits)
B = [("olr", "outgoing longwave", "W m-2", 1), ("albedo", "albedo", "", 4), ("net top", "net balance at the top, down", "W m-2", 2),
     ("sw cloud", "shortwave cloud effect", "W m-2", 1), ("lw cloud", "longwave cloud effect", "W m-2", 1), ("cloud cover", "cloud cover", "", 3),
     ("low", "low cloud", "", 3), ("middle", "middle cloud", "", 3), ("high", "high cloud", "", 3), ("cloud water", "cloud water and ice", "g m-2", 1),
     ("liquid", "liquid (snapshots)", "g m-2", 1), ("ice", "ice (snapshots)", "g m-2", 1), ("T land year", "2 m temperature over land, year", "K", 2),
     ("T land summer", "the same, local summer", "K", 2), ("T land winter", "the same, local winter", "K", 2)]
B += [(f"stations {n}", f"stations, daily {n}" if n != "mean" else "stations, mean of daily maximum and minimum", "degC" if n != "range" else "K", 2) for n in ("mean", "maximum", "minimum", "range")]
B += [("snow February", "snow cover, northern hemisphere, February", "Mkm2", 1), ("snow August", "the same, August", "Mkm2", 1), ("ice north", "sea ice, north, year (prescribed)", "Mkm2", 2),
      ("ice south", "sea ice, south, year (prescribed)", "Mkm2", 2)]
C = [("1. heat of the surface", [("H sea", "sensible, open sea", "W m-2", 1), ("LE sea", "latent, open sea", "W m-2", 1)]
      + [(f"{x} {n}", f"{w}, open sea {n}, cells with NOCS", "W m-2", 1) for n, _, _ in BANDS for x, w in (("H", "sensible"), ("LE", "latent"))]
      + [("H land", "sensible, land", "W m-2", 1), ("LE land", "latent, land", "W m-2", 1), ("EF land", "evaporative fraction of land", "", 3)]),
     ("2. heat budget of the air", [("air longwave", "net longwave loss", "W m-2", 1), ("air sunlight", "sunlight absorbed", "W m-2", 1), ("H globe", "sensible heat", "W m-2", 1), ("LE globe", "latent heat", "W m-2", 1)]),
     ("3. rain and water", [("rain globe", "rain, globe", "mm/day", 3), ("evaporation globe", "evaporation, globe", "mm/day", 3), ("rain sea", "rain, sea", "mm/day", 2), ("rain land", "rain, all land", "mm/day", 2),
                  ("rain driest", "rain, driest class below 60 deg", "mm/yr", 0), ("rain India", "rain, India, June to August", "mm/day", 1), ("convective share", "convective share", "", 3), ("runoff share", "runoff share of land rain", "", 3)]),
     ("4. humidity", [("rainless humidity", "column humidity on rainless days, driest class", "", 3), ("q 10 m", "humidity at 10 m, open sea", "g/kg", 2), ("q lowest", "humidity of the lowest level (60 m)", "g/kg", 2),
                      ("q 850", "humidity at 850 hPa", "g/kg", 2), ("T 850", "temperature at 850 hPa", "K", 2), ("sea minus 10 m", "sea surface minus air at 10 m", "K", 2), ("sea minus 2 m", "sea surface minus air at 2 m", "K", 2),
                      ("wind 10 m", "10 m wind", "m/s", 2)]),
     ("5. shape", [("rain zonal corr", "zonal correlation of rain", "", 3), ("rain map corr", "map correlation of rain", "", 3), ("belt maximum", "rain belt, maximum", "deg", 2), ("belt centroid", "rain belt, centroid 20S-20N", "deg", 2),
                   ("jet north", "jet, north, December to February", "m/s", 1), ("jet north lat", "its latitude", "deg", 1), ("jet south", "jet, south, June to August", "m/s", 1), ("jet south lat", "its latitude", "deg", 1)]),
     ("6. net heat into the sea, down", [("net sea", "open sea", "W m-2", 1), ("SW sea", "of it sunlight", "W m-2", 1), ("LW sea", "of it longwave", "W m-2", 1), ("melt sea", "of it melting of falling snow", "W m-2", 2),
                                      ("net sea globe", "open sea, as a mean over the globe", "W m-2", 2), ("net surface", "whole surface, globe, every step", "W m-2", 2)]
      + [(f"net {side(a)}-{side(b)}", f"open sea {side(a)}-{side(b)}", "W m-2", 1) for a, b in TENS]),
     ("7. storms (information only)", [("storms", "tropical storms in the year", "", 1), ("storm wind", "strongest wind of a storm", "m/s", 0), ("largest wind", "largest hourly 10 m wind", "m/s", 1)])]
PREDICTED = {"rain globe", "LE sea", "net sea", "net sea globe"}
PREDICTED_RAIN = {"rain globe", "evaporation globe", "LE globe", "convective share", "rain land", "rain driest", "rainless humidity", "olr", "asr", "net top"}  # section 5a


def verdict(key, change, rng, predicted=PREDICTED):
    if rng is None:
        return "range not known"
    if abs(change) <= rng:
        return "within the range"
    return "FINDING" if key in predicted or abs(change) > 2 * rng else "marginal"


PAIR = json.loads(RANGES.read_text()).get("two equal years", {}) if RANGES.exists() else {}


def table(rows, a, b, rng, obs, own, predicted=PREDICTED, pair=PAIR):
    print("| | step | before | change | range | reading | observed | |\n|---|---|---|---|---|---|---|---|")
    out = {}
    for k, words, unit, n in rows:
        if k not in a or k not in b:
            if k in a or k in b:
                print(f"| {words} | saved in one run only | | | | | | |")
            continue
        c, r = a[k] - b[k], rng.get(k)
        ob = obs.get(k) or ((own[f"observed {k}"], "ISD") if f"observed {k}" in own else None)
        far = "" if not ob or c == 0 else "toward" if abs(a[k] - ob[0]) < abs(b[k] - ob[0]) else "away"
        v = verdict(k, c, r and r["range"], predicted)
        if v in ("marginal", "FINDING") and pair is not PAIR and abs(c) <= abs(pair.get(k, 0)):  # section D: two equal years differ by as much
            v = "not to be told from the weather"
        out[k] = {"step": a[k], "before": b[k], "change": c, "range": r and r["range"], "reading": v, "observed": ob, "direction": far}
        print(f"| {words}{', ' + unit if unit else ''} | {a[k]:.{n}f} | {b[k]:.{n}f} | {c:+.{n}f} | {f'{r['range']:.{n}f} ({r['source']})' if r else f'- (two equal years: {abs(pair[k]):.{n}f})' if k in pair else '-'} | {v} | {f'{ob[0]:.{n}f} ({ob[1]})' if ob else '-'} | {far} |")
    return out


def reading(r):
    return "the opposite of the prediction" if r < 0 else "the air makes up most of it" if r < 0.25 else "the air makes up part of it" if r < 0.75 else "the air hardly resists: about as predicted" if r <= 1.25 else "more than predicted: the air strengthens it"


RAIN, EVAP, NET, NET_GLOBE = -0.28, -12.3, 11.8, 6.6  # section 4, fixed before the run


def section4(a, b, rng, t, r):
    print("\n## Section 4: the prediction")
    out = {}
    for k, words, pred, unit, n in (("rain globe", "rain of the globe", RAIN, "mm/day", 3), ("LE sea", "latent heat of the open sea", EVAP, "W m-2", 1), ("net sea", "net heat into the open sea", NET, "W m-2", 1),
                                 ("net sea globe", "the same as a mean over the globe", NET_GLOBE, "W m-2", 2)):
        c, g = a[k] - b[k], rng.get(k)
        x = c / pred
        v = "no change beyond the year-to-year range" if g and abs(c) <= g["range"] else reading(x)
        out[k] = {"change": c, "r": x, "reading": v}
        print(f"- {words}: change {c:+.{n}f} {unit} ({100 * c / b[k]:+.1f} %), predicted {pred:+}; r = {x:.2f}: {v}" + ("" if g else " (range not known)"))
    print("The prediction may be off by the order of 1 W m-2, 0.1 in r: offline, the law gives about 5 W m-2 less latent heat than the model saves (about 4 with the new law).")
    part = {"latent": -(a["LE sea"] - b["LE sea"]), "sensible": -(a["H sea"] - b["H sea"])} | {n: a[k] - b[k] for n, k in (("sunlight", "SW sea"), ("longwave", "LW sea"), ("melting of falling snow", "melt sea"))}
    out["net sea parts"] = part
    print("Net heat into the open sea, change by part, W m-2 down (the prediction holds the first two): " + ", ".join(f"{n} {v:+.2f}" for n, v in part.items()) + f"; sum {sum(part.values()):+.2f}")
    print("\nWater, mm/day as a part of the global mean, change: rain | evaporation")
    for k in ("sea", "ice", "coast", "land"):
        print(f"- {k}: {a[f'P {k}'] - b[f'P {k}']:+.3f} | {a[f'E {k}'] - b[f'E {k}']:+.3f}")
    print(f"- globe, every step: {a['rain globe'] - b['rain globe']:+.3f} | {a['evaporation globe'] - b['evaporation globe']:+.3f}")
    dl, dh, dw, ds = (a[k] - b[k] for k in ("LE globe", "H globe", "air longwave", "air sunlight"))
    # the air's budget closes: -(change of latent) = sensible + sunlight - longwave loss
    s = "no less condensation, nothing to pay" if dl >= 0 else f"sensible heat pays {-dh / dl:.0%}, less loss by radiation {-(ds - dw) / dl:.0%}"
    out["warmth"] = s
    print(f"\nWarmth of the air, W m-2: latent {dl:+.2f}, sensible {dh:+.2f}, longwave loss {dw:+.2f}, sunlight {ds:+.2f} -> {s}")
    m = merged(f"split_{t.name}_{r.name}", SPLIT)
    if m is None:
        print("\nWhat explains r: the split has not been computed")
        return out
    sea = shs.classes(r.name)["sea"] & np.isfinite(m["e old"])
    print("\nWhat explains r, open sea, W m-2 up: new law on the old air | humidity | temperature | wind | rest (weather, offline error) | real change")
    for x, words, k in (("e", "latent", "LE sea"), ("h", "sensible", "H sea")):
        v = {c: gm(m[f"{x} {''.join(map(str, c))}"], sea) for c in COMBOS}
        first, parts, real = v[0, 0, 0] - gm(m[f"{x} old"], sea), shapley(v), a[k] - b[k]
        out[f"split {words}"] = {"law": first, "humidity": parts[0], "temperature": parts[1], "wind": parts[2], "rest": real - first - parts.sum(), "real": real}
        print(f"- {words}: {first:+.1f} | " + " | ".join(f"{y:+.1f}" for y in parts) + f" | {real - first - parts.sum():+.1f} | {real:+.1f}")
    return out


# ---- section D: ice sheets and snow (docs/plans/snow-smooth-option.md, sections 4 and 4b) ---------------------------------------
SNOW_RANGES = ROOT / "docs/plans/earth-ladder-ranges-snow.json"
SNOW_MAPS = ROOT / "out/ladder/snow/predict/forest_t42.npz", ROOT / "out/ladder/snow/cwd/reference/derived/t42/forest_lc100.npy"
AREAS = {"Greenland": 1, "Antarctica": -1, "open land N of 50N": 1, "forest N of 50N": 1, "all land": 0}  # hemisphere of the dark half-year
# tools/snow_roughness.py --run out/ladder/sea/years, air held, skin answering, year mean, before the start. Sensible heat (up, W m-2):
# the option's logarithms, mean of the coefficients, burial by depth; latent heat (W m-2) and skin (K) with the logarithms
FORESEEN = {"Greenland": (15.0, 14.8, 12.2, -2.8, -3.01), "Antarctica": (16.5, 16.2, 11.1, -1.6, -4.52), "open land N of 50N": (5.1, 4.2, 1.0, -2.6, -0.49),
            "forest N of 50N": (2.1, 1.3, 0.4, -1.3, -0.13), "all land": (2.7, 2.4, 1.4, -0.7, -0.55)}
ICE = ("Greenland", "Antarctica")
READ_BY_R = ("Antarctica", "Greenland", "open land N of 50N")
# how far the year's sensible heat moves without this option, W m-2: the larger of the two equal years' difference and step 1 minus step 0
WEATHER = {"Greenland": 2.1, "Antarctica": 0.2, "open land N of 50N": 3.8}
# signs foreseen without a number: {row: (sign, words, whether the row stands in the table of B)}
SIGNS = {"T land winter": (-1, "2 m temperature over land in winter colder", True)} | {f"OLR {x} year": (-1, f"less outgoing longwave over {x}", False) for x in ICE} | {
    "snow end": (1, "snow stays longer", False)} | {f"wind {x} year": (1, f"stronger 10 m wind over {x}", False) for x in ICE}
# sensible heat by month, option, air held, skin answering
FORESEEN_MONTHS = {"Greenland": (22.65, 14.24, 21.75, 13.85, 8.12, 7.04, 5.92, 7.31, 13.37, 19.09, 17.19, 29.06),
                   "Antarctica": (7.60, 12.54, 17.92, 21.11, 19.68, 21.65, 23.64, 20.80, 17.76, 17.61, 10.56, 6.94),
                   "open land N of 50N": (13.50, 11.74, 6.32, 4.97, 3.88, 0.06, 0.00, 0.00, 0.59, 2.00, 7.11, 11.33)}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def snow_areas():
    """Masks as in tools/snow_roughness.py: whole land cells, ice from the Copernicus counts, trees from the map the run reads."""
    c, trees = np.load(SNOW_MAPS[0])["counts"], np.load(SNOW_MAPS[1]).astype(float)
    la, lo = np.broadcast_arrays(LAT[:, None], LON[None])
    ice = (c[..., 2] / np.maximum(c.sum(-1), 1e-9) >= 0.5) | (la < -60) | ((c.sum(-1) == 0) & (la > 79) & (lo > 290) & (lo < 350))
    dry, north = LAND > 0.99, la > 50
    coast = (LAND > 0.01) & (LAND <= 0.99)
    return ({"Greenland": dry & ice & (la > -60) & (lo > 280) & (lo < 350), "Antarctica": dry & (la < -60), "open land N of 50N": dry & north & ~ice & (trees < 0.2),
             "forest N of 50N": dry & north & ~ice & (trees >= 0.5), "all land": dry}, dry & north & ~ice, {"N of 50N": coast & north, "round Antarctica": coast & (la < -60)})


def snow_end(cover, days):
    """Day of the year on which the cover, after 1 March, first falls below half of its February mean (linear between snapshots)."""
    half = 0.5 * cover[(days > 31) & (days <= 59.25)].mean()
    for i in range(1, len(days)):
        if days[i] > 59.25 and cover[i] < half <= cover[i - 1]:
            return float(np.interp(half, [cover[i], cover[i - 1]], [days[i], days[i - 1]]))
    return float("nan")


def snow_rows(r):
    """Rows of section D that the run has saved. H, E up, longwave down; stress: size of the monthly mean vector."""
    areas, north, coast = snow_areas()
    d, m = {}, {}
    scale = float(r.meta["config"]["surface"].get("snow_cover_scale", 15.0))
    for n in ("shf", "lhf", "rlds", "rlus", "ts", "tas", "sfcwind", "tauu", "tauv", "snw", "tauu_sea", "tauv_sea", "olr"):
        try:
            m[n] = r.get(n)
        except FileNotFoundError:
            pass
    q = {"H": m.get("shf"), "LE": m.get("lhf"), "skin": m.get("ts"), "2 m": m.get("tas"), "wind": m.get("sfcwind"), "OLR": m.get("olr")}
    q["skin - 2 m"] = m["ts"] - m["tas"] if "tas" in m else None
    q["LW"] = m["rlds"] - m["rlus"] if "rlds" in m else None
    q["stress"] = 1e3 * np.hypot(m["tauu"], m["tauv"]) if "tauu" in m else None
    q["stress water"] = 1e3 * np.hypot(m["tauu_sea"], m["tauv_sea"]) if "tauu_sea" in m else None
    winter = {1: [9, 10, 11, 0, 1, 2], -1: [3, 4, 5, 6, 7, 8]}
    for area, hemi in AREAS.items():
        for k in ("H", "LE", "LW", "skin", "2 m", "skin - 2 m") + (("OLR", "wind", "stress") if area in ICE else ()):
            if q[k] is None:
                continue
            d[f"{k} {area} year"] = gm(q[k].mean(0), areas[area])
            if hemi:
                d[f"{k} {area} dark"] = gm(q[k][winter[hemi]].mean(0), areas[area])
            if k == "H":
                d |= {f"H {area} {n}": gm(q[k][i], areas[area]) for i, n in enumerate(MONTHS)}
    for area, mask in coast.items():
        d |= {f"{k} coast {area}": gm(q[k].mean(0), mask) for k in ("stress water", "stress", "H", "LE") if q[k] is not None}
    for i, n in enumerate(MONTHS):
        d |= {f"snow {n}": gm(m["snw"][i], north), f"cover {n}": gm(m["snw"][i] / (m["snw"][i] + scale), north)}
    load = lambda n, s: np.load(r.path / f"fields/{n}_{s:06d}.npy").astype(float)  # noqa: E731
    warm, on, cover, days = dict.fromkeys(AREAS, 0.0), dict.fromkeys(AREAS, 0.0), [], []
    for s in r.steps():
        snw, gap = load("snw", s), load("t", s)[-1] - load("ts", s)
        for a, x in areas.items():
            w = W * x * (snw > 1)
            warm[a], on[a] = warm[a] + (w * (gap > 5)).sum(), on[a] + w.sum()
        if s / 96 <= r.t0 + YEAR:  # the end of the snow of the window's first year
            cover.append(gm(snw / (snw + scale), north))
            days.append(s / 96 - r.t0)
    d |= {f"loose {a}": float(warm[a] / on[a]) for a in AREAS}
    d["snow end"] = snow_end(np.array(cover), np.array(days))
    return d


def snow_ranges():
    """Section D: years 2-6 of the gate where its snapshots hold the row; beside it the gate's viewer year minus the control."""
    y = {n: snow_rows(Year(n)) for n in range(2, 7)}
    out = {k: {"years 2-6": [y[n][k] for n in y], "range": max(y[n][k] for n in y) - min(y[n][k] for n in y), "source": "snapshots"} for k in y[2]}
    a, b = (snow_rows(Run(p)) for p in (DATA / "out/q56/gate_view", ROOT / "out/q141/year"))
    SNOW_RANGES.write_text(json.dumps({"run": str(GATE), "rows": out, "two equal years": {k: a[k] - b[k] for k in a if k in b}}, indent=1) + "\n")
    print(SNOW_RANGES, len(out), "ranges,", len(a), "rows")


def reading_snow(area, change):
    """The classes of section 4, unless the change is no larger than what the area does without the option."""
    if area not in READ_BY_R:
        return "not read by r"
    return "not to be told from the weather" if abs(change) <= WEATHER[area] else reading(change / FORESEEN[area][0])


def section_d(t, r, main):
    """main: the changes of the rows of B, {row: change}."""
    a, b = snow_rows(t), snow_rows(r)
    f = json.loads(SNOW_RANGES.read_text())
    rng, pair = f["rows"], f["two equal years"]
    known = {f"skin {x} year" for x in ICE}  # predicted with a number larger than the range: a finding beyond one range
    show = lambda rows: table(rows, a, b, rng, {}, a, known, pair)  # noqa: E731
    health = t.meta["run_health"].get("snow_roughness", "not on")
    print(f"\n## D. Ice sheets and snow\nThe run's own words on its snow: {health if isinstance(health, str) else json.dumps(health)}")
    out = {"run_health": health}
    part = lambda k, w, u, n, areas: [(f"{k} {x} {p}", f"{w}, {x}, {'dark half-year' if p == 'dark' else p}", u, n) for x in areas for p in ("year", "dark") if p == "year" or AREAS[x]]  # noqa: E731
    print("\n1. heat at the ground (up; longwave down)")
    out["1"] = show([y for k, w in (("H", "sensible"), ("LE", "latent"), ("LW", "net longwave")) for y in part(k, w, "W m-2", 1, AREAS)] + part("OLR", "outgoing longwave at the top", "W m-2", 1, ICE))
    print("\n2. skin and air")
    out["2"] = show([y for k, w in (("skin", "skin"), ("2 m", "2 m"), ("skin - 2 m", "skin minus 2 m")) for y in part(k, w, "K", 2, AREAS)]
                    + [(f"loose {x}", f"share of snow snapshots with the lowest level more than 5 K warmer than the skin, {x}", "", 3) for x in AREAS])
    print("\n3. wind and stress on the ice")
    out["3"] = show([y for k, w, u, n in (("wind", "10 m wind", "m/s", 2), ("stress", "stress", "mN m-2", 1)) for y in part(k, w, u, n, ("Greenland", "Antarctica"))])
    print("\n4. snow on land north of 50 N without Greenland")
    out["4"] = show([(f"{k} {m}", f"{w}, {m}", u, n) for k, w, u, n in (("snow", "snow", "kg m-2", 1), ("cover", "cover", "", 3)) for m in MONTHS] + [("snow end", "cover falls below half of February's, day of the year", "", 1)])
    print("\n6. coastal cells (land and water in the cell); no prediction")
    out["6"] = show([(f"{k} coast {x}", f"{w}, {x}", u, n) for x in ("N of 50N", "round Antarctica") for k, w, u, n in
                     (("stress", "stress, whole cell", "mN m-2", 1), ("H", "sensible, whole cell", "W m-2", 1), ("LE", "latent, whole cell", "W m-2", 1))])
    for x in ("N of 50N", "round Antarctica"):
        if f"stress water coast {x}" in a:
            before = b.get(f"stress water coast {x}")
            print(f"Stress on the water alone, {x}: {a[f'stress water coast {x}']:.1f} mN m-2; the year before " + ("did not save it: no change can be given" if before is None else f"{before:.1f}"))
    print("\nThe prediction. Sensible heat, W m-2; r = change / prediction (option) [mean of the coefficients; burial by depth]")
    for x, (h, hd, he, le, skin) in FORESEEN.items():
        c, e, s = (a[f"{k} {x} year"] - b[f"{k} {x} year"] for k in ("H", "LE", "skin"))
        v = reading_snow(x, c)
        out[f"r {x}"] = {"change": c, "predicted": h, "r": c / h, "reading": v}
        print(f"- {x}: {c:+.1f} against {h:+.1f}, r = {c / h:.2f}{f' +- {WEATHER[x] / h:.2f}' if x in WEATHER else ''} [{c / hd:.2f}; {c / he:.2f}]: {v}; latent {e:+.1f} against {le:+.1f}; skin {s:+.2f} K against {skin:+.2f} K")
    print("\nSensible heat by month, change (predicted)")
    for x, p in FORESEEN_MONTHS.items():
        print(f"- {x}: " + ", ".join(f"{m} {a[f'H {x} {m}'] - b[f'H {x} {m}']:+.1f} ({y:+.1f})" for m, y in zip(MONTHS, p)))
    print("\nSigns foreseen, no numbers")
    for k, (sign, words, top) in SIGNS.items():
        c = main[k] if top else a[k] - b[k]
        small = not top and k in pair and abs(c) <= abs(pair[k])
        out[f"sign {k}"] = c
        print(f"- {words}: {c:+.2f}, {'met' if c * sign > 0 else 'not met'}{'; two equal years differ by as much' if small else ''}")
    print("\n5. Summit and South Pole: tools/polar_station_reading.py")
    return out


def joined(parts):
    """The saved rows of a control that lies in several folders of equal length: means; a row of A or of P4 and P5 is met if it is in all."""
    if len(parts) == 1:
        return parts[0]
    if len({len(p["years"]) for p in parts}) > 1 or any(p["rows"].keys() != parts[0]["rows"].keys() for p in parts):
        raise SystemExit("the folders of the control differ in length or in their rows")
    ok = lambda v: False if False in v else None if None in v else True  # noqa: E731
    a = {k: [ok([p["A"][k][0] for p in parts]), " and ".join(p["A"][k][1] for p in parts)] for k in parts[0]["A"]}
    return {"commit": ", ".join(sorted({p["commit"] for p in parts})), "A": a, "gate rows": {k: all(p["gate rows"][k] for p in parts) for k in parts[0]["gate rows"]},
            "rows": {k: float(np.mean([p["rows"][k] for p in parts])) for k in parts[0]["rows"]}}


def sheet(test, control, step1, snow=False, rain=False):
    t, more = Run(test), [Run(x) for x in control.split("+")]
    r = more[0]
    if len(more) > 1 and (step1 or snow):
        raise SystemExit("section 4 and section D read one folder of the control only")
    ta, ra = json.loads((OUT / f"{t.name}.json").read_text()), joined([json.loads((OUT / f"{x.name}.json").read_text()) for x in more])
    rng, obs = json.loads(RANGES.read_text())["rows"], observed()
    a, b = ta["rows"], ra["rows"]
    if len(more) > 1:  # correlations, belt and jets of the mean of the years, as in the test's own two-year maps
        b |= common(Both(more))
    known = set() if snow else PREDICTED_RAIN if rain else PREDICTED  # step 4 predicts none of the rows of B and C that have a range with a number
    print(f"# {t.path}, years {t.years}, commit {ta['commit']}\nbeside {' + '.join(str(x.path) for x in more)}, years {sum((x.years for x in more), [])}, commit {ra['commit']}\n\n## A. Must hold\n| | step | before |\n|---|---|---|")
    word = {True: "met", False: "**MISSED**", None: "not known"}
    for k, (ok, v) in ta["A"].items():
        print(f"| {k} | {word[ok]} ({v}) | {word[ra['A'][k][0]]} ({ra['A'][k][1]}) |")
    oks = [ok for ok, _ in ta["A"].values()]
    print(f"\nA: {'MISSED: the ladder stops' if False in oks else 'not complete' if None in oks else 'all met'}\n\n## B. Differences to the step before, not to be read against limits\n({a['number of stations']} stations)")
    out = {"A": ta["A"], "B": table(B + ([("asr", "absorbed sunlight", "W m-2", 1)] if rain else []), a, b, rng, obs, a, known), "C": {}}
    print("\nRows of P4 and P5, not to be read against limits: step (before)")
    for k, ok in ta["gate rows"].items():
        print(f"- {'pass' if ok else 'fail'} ({'pass' if ra['gate rows'][k] else 'fail'}) {k}")
    print("\n## C. Meaningful in themselves")
    for h, rows in C:
        if h.startswith("7") and not step1:
            continue
        print(f"\n{h}")
        out["C"][h] = table(rows, a, b, rng, obs, a, known)
        if h.startswith("3"):
            print("Ratio to GPCP, step (before): " + "; ".join(f"{k} {a[k] / obs[k][0]:.2f} ({b[k] / obs[k][0]:.2f})" for k in ("rain globe", "rain sea", "rain land", "rain driest", "rain India")))
    if step1:
        out["4"] = section4(a, b, rng, t, r)
    if snow:
        out["D"] = section_d(t, r, {k: a[k] - b[k] for k in ("T land winter",)})
    (OUT / f"sheet_{t.name}_{'+'.join(x.name for x in more)}.json").write_text(json.dumps(out, indent=1))


def predicted():
    """The net heat into the open sea when only the law changes (out/sea-heat-roughness, tools/sea_heat_roughness_refs.py predict)."""
    d = [np.load(f) for f in sorted((ROOT / "out/sea-heat-roughness").glob("predict_*of*.npz"))]
    acc, cnt = sum(x["acc"] for x in d), sum(x["cnt"] for x in d)
    with np.errstate(all="ignore"):
        h, e = ((acc[i + 2] - acc[i]) / cnt for i in (0, 1))
    m = shs.classes("gate")["sea"] & (cnt > 0)
    print("change of latent, sensible (up) and net heat into the open sea (down), W m-2; its part of the global mean")
    for n, a, b in [("all", -90, 90)] + BANDS + [(f"{side(a)}-{side(b)}", a, b) for a, b in TENS]:
        k = m & ((LAT > a) & (LAT <= b))[:, None]
        s = float((W * k).sum() / 12)
        if s > 1e-3:
            x, y = gm(e, k), gm(h, k)
            print(f"{n:8s} share {s:.3f}: {x:+6.1f} {y:+5.1f} {-x - y:+6.1f} | {-(x + y) * s:+5.2f}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for n, names in (("ranges", ""), ("predicted", ""), ("snow_ranges", ""), ("air", "run k n"), ("measure", "run"), ("split", "test control k n"), ("sheet", "test control")):
        q = s.add_parser(n)
        for x in names.split():
            q.add_argument(x, type=int if x in ("k", "n") else str)
        if n == "sheet":
            q.add_argument("--step1", action="store_true")
            q.add_argument("--snow", action="store_true")
            q.add_argument("--rain", action="store_true")
    a = vars(p.parse_args())
    globals()[a.pop("cmd")](*a.values())


if __name__ == "__main__":
    main()
