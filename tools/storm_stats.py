#!/usr/bin/env python3
"""The invented storms of a run against Earth's observed tropical cyclones (IBTrACS): a RECORD
(owner, 2026-12-18). Nothing in the model or in the storm rules is tuned to it.

    .venv/bin/python -I tools/storm_stats.py list <run> --out DIR
    .venv/bin/python -I tools/storm_stats.py compare DIR [--ibtracs FILE] [--years 1991 2020]
        [--figures DIR] [--coast FILE]
    .venv/bin/python -I tools/storm_stats.py errors DIR... [--names ...] [--note TEXT]
        [--out FILE] [--figure FILE]

`list` runs `target/release/toyclim storms <run>` (the tracks exactly as the viewer draws
them, `toyclim-core` `atlas::detail::storms::listing`) and writes, in DIR:
- `points.csv`: every point of every track of the model's vortices (track id, step, month,
  latitude, longitude; whether a storm is drawn there, whether the genesis tests pass (24 h
  means) and have passed; the track's largest surface wind [m/s]; where drawn, the storm's
  radius of largest wind and outer radius [km] and central pressure [hPa]; the model's own
  central pressure and wind; potential intensity, ventilation index, |eta850|, open sea, deep
  shear);
- `storms.csv`: one line per storm: start, end, genesis place and basin, lifetime, strongest
  wind and where, lowest pressure, outer radius at the strongest wind, and the track.

`compare` also prints why the model's vortices did or did not become storms (how long the
tracks last, the genesis tests per basin, the outer radius against its bounds, and the sea
temperature and deep shear of the genesis regions against the reference data), and reads IBTrACS (`reference/raw/ibtracs/`, fetched by `tools/fetch_reference.py
--only ibtracs`), and writes tables (`DIR/compare.md`) and figures beside the run's numbers.

`errors` is question 133's diagnostic: the drawn pressure minus Knaff & Zehr's (2007) eq. 7
at every drawn point beside the storm's size, wind and latitude, with rank correlations at
points and at storms.

Definitions, the same for the model and the observations:
- a storm is a track whose largest surface wind reaches 34 kt (17.5 m/s); its genesis is the
  first point at or above that, its lifetime the time from there to its last point at or above
  it; "hurricane strength" is 64 kt (32.9 m/s);
- observed winds are USA_WIND (1-minute means, US agencies: NHC and JTWC cover every basin since
  1980), WMO_WIND (the basin's agency, 10-minute for most; no conversion) only where USA_WIND is
  missing; the model's drawn wind is a potential-intensity wind with no averaging period;
- observed points at 00, 06, 12, 18 UTC only (agencies add 3-hourly and landfall points);
  only main tracks (TRACK_TYPE "main");
- the basin of a storm is that of its genesis point, by one geographic rule (`basin`) for
  both, after IBTrACS's basin boundaries (Technical Details, Appendix C: SI 10-135°E,
  SP 135°E-70°W, SA 70°W-10°E; NI 30-100°E, WP 100-180°E; EP and NA divided by the Pacific
  coast of the Americas). An Earth-only bookkeeping of where storms are, for this record; no
  storm rule uses a place;
- the observed climatology counts storms by the calendar year of genesis.

Sources: Knapp, K. R., Kruk, M. C., Levinson, D. H., Diamond, H. J. & Neumann, C. J. (2010),
BAMS 91, 363-376, doi:10.1175/2009BAMS2755.1; Gahtan, J. et al. (2024), IBTrACS v04r01,
NOAA NCEI, doi:10.25921/82ty-9e16. Observed outer size: Chavas, D. R. & Emanuel, K. A. (2010),
GRL 37, doi:10.1029/2010GL044558: median r0 423 km (QuikSCAT, 1999-2009).
"""
import argparse
import csv
import datetime
import json
import pathlib
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = ROOT / "target/release/toyclim"
IBTRACS = ROOT / "reference/raw/ibtracs/IBTrACS.since1980.v04r01.nc"
COAST = ROOT / "reference/derived/earth_heightmap.npy"

KT = 0.514444
TS = 34 * KT  # 17.49 m/s
HU = 64 * KT  # 32.92 m/s
NMI_KM = 1.852
R0_OBSERVED_KM = 423.0  # Chavas & Emanuel (2010), median r0: from r12 with their outer-model
# constants, so not comparable with the viewer's outer radius (owner, 2026-12-18)
R12_OBSERVED_KM = 197.0  # Chavas & Emanuel (2010), median r12, measured (QuikSCAT)
BASINS = ["NA", "EP", "WP", "NI", "SI", "SP", "SA"]
BASIN_NAMES = {"NA": "North Atlantic", "EP": "East North Pacific", "WP": "West North Pacific",
               "NI": "North Indian", "SI": "South Indian", "SP": "South Pacific",
               "SA": "South Atlantic"}
MODEL, OBSERVED = "#257de0", "#f47230"  # categorical slots 1, 2 (dataviz default palette)

# The Pacific coast of the Americas north of the equator, (latitude, longitude) [°]: east of
# it (to 30°E) is the North Atlantic, west of it (to 180°) the East Pacific (IBTrACS, App. C).
PACIFIC_COAST = [(0.0, -80.0), (7.0, -78.0), (9.0, -84.0), (13.0, -88.0), (16.0, -95.0),
                 (20.0, -105.5), (23.0, -110.0), (30.0, -115.5), (32.0, -117.0),
                 (40.0, -124.0), (50.0, -127.0), (60.0, -146.0), (90.0, -170.0)]


def basin(lat, lon):
    """The basin of a point (IBTrACS's boundaries, see the module notes)."""
    lon = (lon + 180.0) % 360.0 - 180.0
    if lat >= 0.0:
        if 30.0 <= lon < 100.0:
            return "NI"
        if 100.0 <= lon:
            return "WP"
        la, lo = zip(*PACIFIC_COAST)
        return "EP" if lon < np.interp(lat, la, lo) else "NA"
    if 10.0 <= lon < 135.0:
        return "SI"
    if lon >= 135.0 or lon < -70.0:
        return "SP"
    return "SA"


def summarise(points, hours_per_sample=None):
    """Storms from track points: {id: [(t [h], lat, lon, wind [m/s], p [hPa], r0 [km]), ...]}
    in time order. Returns one dict per storm that reaches TS (see the module notes)."""
    out = []
    for sid, pts in points.items():
        pts = sorted(pts, key=lambda p: p[0])
        strong = [p for p in pts if np.isfinite(p[3]) and p[3] >= TS]
        if not strong:
            continue
        g, last = strong[0], strong[-1]
        k = int(np.nanargmax([p[3] for p in pts]))
        peak = pts[k]
        ps = [p[4] for p in pts if np.isfinite(p[4])]
        track = [p for p in pts if g[0] <= p[0] <= last[0]]
        out.append({
            "id": sid, "start_h": g[0], "end_h": last[0], "lifetime_h": last[0] - g[0],
            "genesis_lat": g[1], "genesis_lon": g[2], "basin": basin(g[1], g[2]),
            "vmax": peak[3], "peak_lat": peak[1], "peak_lon": peak[2], "peak_h": peak[0],
            "pmin": min(ps) if ps else np.nan, "r0_peak_km": peak[5],
            "track": [(p[1], p[2]) for p in track],
        })
    return out


# ---------------------------------------------------------------- the model's storms

TEXT = {"end"}


def read_points(path):
    """The model's points.csv: meta (from the '#' lines) and rows (dicts of floats)."""
    meta, rows = {}, []
    with open(path) as f:
        lines = []
        for line in f:
            if line.startswith("#"):
                k, _, v = line[1:].strip().partition("=")
                meta[k.strip()] = v.strip()
            else:
                lines.append(line)
    for r in csv.DictReader(lines):
        # every column is a number but `end` (why a storm's track ends, on its last point)
        rows.append({k: (v if k in TEXT else float(v)) for k, v in r.items()})
    return meta, rows


def model_storms(path):
    """The model's storms: the drawn points of each track (a storm's wind is its drawn wind)."""
    meta, rows = read_points(path)
    dt = float(meta["dt_s"])
    pts = {}
    for r in rows:
        if not r["drawn"]:
            continue
        t = r["step"] * dt / 3600.0
        pts.setdefault(int(r["id"]), []).append(
            (t, r["lat"], r["lon"], r["vm"], r["psl_hpa"], r["r0_km"]))
    storms = summarise(pts)
    month = {(int(r["id"]), r["step"] * dt / 3600.0): int(r["month"]) for r in rows
             if r["drawn"]}
    for s in storms:
        s["month"] = month[(s["id"], s["start_h"])]
    years = float(meta["span_s"]) / float(meta["year_s"])
    return meta, rows, storms, years


def cmd_list(a):
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pts = out / "points.csv"
    r = subprocess.run([str(BIN), "storms", a.run, "--out", str(pts)])
    if r.returncode != 0:
        sys.exit(f"toyclim storms failed ({r.returncode})")
    meta, rows, storms, years = model_storms(pts)
    write_storms(out / "storms.csv", storms)
    n = len(storms)
    print(f"{a.run}: {n} storms over {years:.2f} years ({n / years:.1f} a year); "
          f"{sum(s['vmax'] >= HU for s in storms)} reach 64 kt; strongest "
          f"{max((s['vmax'] for s in storms), default=0):.1f} m/s -> {out}/storms.csv")


def write_storms(path, storms):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "start_h", "end_h", "lifetime_h", "month", "genesis_lat",
                    "genesis_lon", "basin", "vmax_ms", "peak_lat", "peak_lon", "pmin_hpa",
                    "r0_at_peak_km", "track"])
        for s in storms:
            w.writerow([s["id"], f"{s['start_h']:.1f}", f"{s['end_h']:.1f}",
                        f"{s['lifetime_h']:.1f}", s.get("month", ""),
                        f"{s['genesis_lat']:.2f}", f"{s['genesis_lon']:.2f}", s["basin"],
                        f"{s['vmax']:.1f}", f"{s['peak_lat']:.2f}", f"{s['peak_lon']:.2f}",
                        f"{s['pmin']:.1f}", f"{s['r0_peak_km']:.0f}",
                        ";".join(f"{la:.2f}:{lo:.2f}" for la, lo in s["track"])])


# ---------------------------------------------------------------- observations

def _chars(v):
    """netCDF char array (..., n) -> array of str."""
    a = np.asarray(v[:])
    if a.dtype.kind == "S":
        return np.char.decode(np.char.strip(a.view(f"S{a.shape[-1]}")[..., 0]), "ascii",
                              "ignore") if a.ndim > 1 else np.char.decode(a, "ascii")
    return a


def read_ibtracs(path, years):
    """Observed storms of IBTrACS (netCDF) with genesis in the calendar years `years`
    (inclusive pair). Each storm also has 'year' and 'month' (0-11) of genesis, and 'wmo_only'
    (no USA_WIND anywhere on it)."""
    import netCDF4
    ds = netCDF4.Dataset(path)
    ds.set_auto_mask(True)

    def num(name):
        return np.ma.filled(ds[name][:].astype(float), np.nan)

    lat, lon = num("lat"), num("lon")
    usa, wmo = num("usa_wind"), num("wmo_wind")
    usa_p, wmo_p = num("usa_pres"), num("wmo_pres")
    roci = num("usa_roci")
    time = num("time")  # days since 1858-11-17 00:00
    ttype = _chars(ds["track_type"])
    ds.close()
    epoch = datetime.datetime(1858, 11, 17)
    out = []
    for i in range(lat.shape[0]):
        if str(ttype[i]).strip() != "main":
            continue
        ok = np.isfinite(time[i]) & np.isfinite(lat[i])
        hours = np.round(time[i] * 24.0, 3)
        ok &= np.isclose(np.mod(hours, 6.0), 0.0) | np.isclose(np.mod(hours, 6.0), 6.0)
        if not ok.any():
            continue
        wind = np.where(np.isfinite(usa[i]), usa[i], wmo[i]) * KT
        pres = np.where(np.isfinite(usa_p[i]), usa_p[i], wmo_p[i])
        pts = [(hours[j], lat[i, j], lon[i, j], wind[j], pres[j], roci[i, j] * NMI_KM)
               for j in np.flatnonzero(ok)]
        s = summarise({i: pts})
        if not s:
            continue
        s = s[0]
        d = epoch + datetime.timedelta(hours=float(s["start_h"]))
        if not years[0] <= d.year <= years[1]:
            continue
        s["year"], s["month"] = d.year, d.month - 1
        s["wmo_only"] = not np.isfinite(usa[i][ok]).any()
        out.append(s)
    return out


# ---------------------------------------------------------------- comparison

def per_year(obs, key, values, years):
    """{value: per-year counts (array over years)} of observed storms."""
    ys = np.arange(years[0], years[1] + 1)
    return {v: np.array([sum(1 for s in obs if s["year"] == y and key(s) == v) for y in ys])
            for v in values}


def stats_row(label, model_n, counts):
    return (f"| {label} | {model_n:.0f} | {counts.mean():.1f} | {counts.std(ddof=1):.1f} | "
            f"{counts.min()}-{counts.max()} |")


def compare_tables(model, years_model, obs, years):
    lines = []
    hemi = lambda s: "N" if s["genesis_lat"] >= 0 else "S"  # noqa: E731
    lines += ["| | model, one year | observed mean | year-to-year SD | range |",
              "|---|---|---|---|---|"]
    allc = per_year(obs, lambda s: 0, [0], years)[0]
    hu = per_year(obs, lambda s: s["vmax"] >= HU, [True], years)[True]
    lines.append(stats_row("storms (>= 34 kt)", len(model) / years_model, allc))
    lines.append(stats_row("reaching 64 kt", sum(s["vmax"] >= HU for s in model) / years_model,
                           hu))
    for h, name in [("N", "northern hemisphere"), ("S", "southern hemisphere")]:
        c = per_year(obs, hemi, [h], years)[h]
        lines.append(stats_row(name, sum(hemi(s) == h for s in model) / years_model, c))
    bc = per_year(obs, lambda s: s["basin"], BASINS, years)
    for b in BASINS:
        lines.append(stats_row(f"{BASIN_NAMES[b]} ({b})",
                               sum(s["basin"] == b for s in model) / years_model, bc[b]))
    se = lambda s: s["basin"] == "SP" and -120.0 <= s["genesis_lon"] < -70.0  # noqa: E731
    lines.append(stats_row("of SP: south-east Pacific (120-70°W)",
                           sum(se(s) for s in model) / years_model,
                           per_year(obs, se, [True], years)[True]))
    return lines


def quantiles(xs):
    xs = np.asarray([x for x in xs if np.isfinite(x)])
    if len(xs) == 0:
        return "-"
    q = np.percentile(xs, [10, 50, 90])
    return f"{q[0]:.0f} / {q[1]:.0f} / {q[2]:.0f} (n {len(xs)})"


def distribution_tables(model, obs):
    near = lambda ss, d: sum(abs(s["genesis_lat"]) < d for s in ss)  # noqa: E731
    rows = [("|genesis latitude| [°]", [abs(s["genesis_lat"]) for s in model],
             [abs(s["genesis_lat"]) for s in obs]),
            ("|latitude of strongest wind| [°]", [abs(s["peak_lat"]) for s in model],
             [abs(s["peak_lat"]) for s in obs]),
            ("lifetime at >= 34 kt [h]", [s["lifetime_h"] for s in model],
             [s["lifetime_h"] for s in obs]),
            ("strongest wind [m/s]", [s["vmax"] for s in model], [s["vmax"] for s in obs]),
            ("lowest pressure [hPa]", [s["pmin"] for s in model], [s["pmin"] for s in obs]),
            ("outer radius at the strongest wind [km] (observed: ROCI)",
             [s["r0_peak_km"] for s in model], [s["r0_peak_km"] for s in obs])]
    lines = ["| 10th / 50th / 90th percentile | model | observed |", "|---|---|---|"]
    lines += [f"| {n} | {quantiles(m)} | {quantiles(o)} |" for n, m, o in rows]
    lines.append(f"| genesis within 5° of the equator | {near(model, 5)} of {len(model)} | "
                 f"{near(obs, 5)} of {len(obs)} |")
    lines.append(f"| radius of 12 m/s, measured median (Chavas & Emanuel 2010; the drawn "
                 f"storms' median is below) | | {R12_OBSERVED_KM:.0f} km |")
    return lines


def basin_agreement(path, years):
    """How often `basin` gives IBTrACS's own basin at the genesis point (a check of the rule)."""
    import netCDF4
    ds = netCDF4.Dataset(path)
    lat = np.ma.filled(ds["lat"][:, 0].astype(float), np.nan)
    lon = np.ma.filled(ds["lon"][:, 0].astype(float), np.nan)
    b = _chars(ds["basin"])
    b = b[:, 0] if b.ndim > 1 else b
    ds.close()
    good = [(basin(la, lo), str(x)) for la, lo, x in zip(lat, lon, b)
            if np.isfinite(la) and str(x) in BASINS]
    same = sum(m == o for m, o in good)
    return same, len(good)


def cmd_compare(a):
    d = pathlib.Path(a.dir)
    meta, rows, model, years_model = model_storms(d / "points.csv")
    years = tuple(a.years)
    obs = read_ibtracs(a.ibtracs, years)
    same, n = basin_agreement(a.ibtracs, years)
    lines = [f"Model: {meta.get('run', '?')}, {years_model:.2f} years, {len(model)} storms. "
             f"Observed: IBTrACS v04r01, genesis {years[0]}-{years[1]}, {len(obs)} storms "
             f"({sum(s['wmo_only'] for s in obs)} with WMO winds only).",
             f"The basin rule gives IBTrACS's own basin at the first point of {same} of {n} "
             "observed tracks.", "", "Storms per year:", ""]
    lines += compare_tables(model, years_model, obs, years)
    lines += ["", "Distributions:", ""] + distribution_tables(model, obs)
    lines += ["", "Genesis month (counts per year; observed mean):", "",
              "| month | " + " | ".join(f"{m + 1}" for m in range(12)) + " |",
              "|---|" + "---|" * 12]
    ny = years[1] - years[0] + 1
    for h, name in [(1, "N"), (-1, "S")]:
        m = [sum(1 for s in model if s["month"] == k and np.sign(s["genesis_lat"]) == h)
             / years_model for k in range(12)]
        o = [sum(1 for s in obs if s["month"] == k and np.sign(s["genesis_lat"]) == h) / ny
             for k in range(12)]
        lines.append(f"| {name} model | " + " | ".join(f"{x:.0f}" for x in m) + " |")
        lines.append(f"| {name} observed | " + " | ".join(f"{x:.1f}" for x in o) + " |")
    lines += why_lines(meta, rows, model, a)
    lines += pressure_checks(meta, rows)
    (d / "compare.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if a.figures:
        figures(pathlib.Path(a.figures), model, years_model, obs, years, a.coast)


# ---------------------------------------------------------------- why (model side)

def _xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])


def persistence(meta, rows):
    """How long the storm tracks last, and how many are followed at once by a new track
    nearby (one storm cut into pieces): within `RESTART_H` hours, `RESTART_KM`, same sense."""
    dt = float(meta["dt_s"])
    tr = {}
    for r in rows:
        tr.setdefault(int(r["id"]), []).append(r)
    for t in tr.values():
        t.sort(key=lambda r: r["step"])
    storms = [i for i, t in tr.items() if any(r["drawn"] and r["vm"] >= TS for r in t)]
    starts = [(t[0]["step"], _xyz(t[0]["lat"], t[0]["lon"]), i, np.sign(t[0]["eta"]))
              for i, t in tr.items()]
    cut, at_sea, before, after = 0, 0, [], []
    for i in storms:
        t, e = tr[i], tr[i][-1]
        x = _xyz(e["lat"], e["lon"])
        if any(j != i and 0 < (st - e["step"]) * dt <= RESTART_H * 3600 and sg == np.sign(e["eta"])
               and np.arccos(np.clip(x @ y, -1, 1)) * 6371.0 <= RESTART_KM
               for st, y, j, sg in starts):
            cut += 1
        at_sea += e["sea"] >= 0.5
        b = next(k for k, r in enumerate(t) if r["born"])
        before.append((t[b]["step"] - t[0]["step"]) * dt / 3600)
        after.append((e["step"] - t[b]["step"]) * dt / 3600)
    return {"storm_tracks": len(storms), "tracks": len(tr), "cut": cut, "end_at_sea": at_sea,
            "start_to_genesis_h": np.median(before) if before else np.nan,
            "genesis_to_end_h": np.median(after) if after else np.nan}


RESTART_H, RESTART_KM = 12.0, 700.0


def genesis_tests(rows, storm_ids):
    """Per basin: tracks of the model's vortices over open sea at 5-30° latitude, how many
    became storms, and the fraction of their points passing each test of this hour (PI >= 33
    m/s, VI <= 0.145, |eta850| >= 1.2e-5 1/s; Komacek et al. 2020, Table 1) and the 24 h test."""
    out = {}
    for b in BASINS:
        ids, pts = set(), []
        for r in rows:
            if 5 <= abs(r["lat"]) <= 30 and r["sea"] >= 0.5 and basin(r["lat"], r["lon"]) == b:
                ids.add(int(r["id"]))
                pts.append(r)
        if not pts:
            out[b] = None
            continue
        pi = np.array([r["pi"] for r in pts])
        vi = np.array([r["vi"] for r in pts])
        eta = np.abs([r["eta"] for r in pts])
        out[b] = {"tracks": len(ids), "storms": len(ids & storm_ids), "points": len(pts),
                  "pi": np.mean(pi >= 33.0), "vi": np.mean(vi <= 0.145),
                  "eta": np.mean(eta >= 1.2e-5),
                  "all": np.mean((pi >= 33.0) & (vi <= 0.145) & (eta >= 1.2e-5)),
                  "day": np.mean([r["favourable"] for r in pts])}
    return out


# The viewer's SIZE_FACTOR (`toyclim-core` `atlas::detail::storms`): keep the two equal.
SIZE_FACTOR = 0.62


def size_bounds(rows, radius=6.371e6, omega=7.292e-5, u_beta=10.0, factor=SIZE_FACTOR):
    """The drawn outer radius against its bound, `factor` (the viewer's SIZE_FACTOR) times the
    smaller of Chavas & Reed's (2019, eqs. 1, 2, 12) PI/|f| and (pi/2) sqrt(U_beta/beta), at the
    drawn points. Earth's radius and rotation by default."""
    d = [r for r in rows if r["drawn"]]
    if not d:
        return None
    lat = np.radians([r["lat"] for r in d])
    f = 2 * omega * np.abs(np.sin(lat))
    beta = 2 * omega * np.cos(lat) / radius
    pf = np.array([max(r["pi"], 33.0) for r in d]) / f
    rh = np.pi / 2 * np.sqrt(u_beta / beta)
    r0 = np.array([r["r0_km"] for r in d]) * 1e3
    bound = factor * np.minimum(pf, rh)
    return {"points": len(d), "at_bound": np.mean(np.abs(r0 / bound - 1) < 0.01),
            "rhines_smaller": np.mean(rh < pf), "rhines_km": np.median(rh) / 1e3,
            "pi_f_km": np.median(pf) / 1e3, "r0_km": np.median(r0) / 1e3}


# Knaff & Zehr (2007, Wea. Forecasting 22, 71, doi:10.1175/WAF965.1), from the paper:
# eq. 7, MSLP = 23.286 - 0.483 Vsrm - (Vsrm/24.254)^2 - 12.587 S - 0.483 phi + Penv [hPa, kt,
# deg], RMSE 5.8 hPa; Vsrm = Vmax - 1.5 c^0.63 (c the translation speed [kt]); Table 1: the
# Small and Large composites' mean S 0.18 and 0.83; eq. 6, Rmax = 66.785 - 0.09102 Vmax +
# 1.0619 (phi - 25) [km].
KZ_RMSE = 5.8
KZ_S = (0.18, 0.83)
KT = 0.514444
# Earth's lowest sea-level pressure in a tropical cyclone: 870 hPa, Typhoon Tip, 12 October 1979
# (WMO Archive of Weather and Climate Extremes; not opened here, a widely quoted value)
EARTH_RECORD_HPA = 870.0


def kz_mslp(vmax_ms, c_ms, lat, penv, size):
    v = vmax_ms / KT - 1.5 * (c_ms / KT) ** 0.63
    return 23.286 - 0.483 * v - (v / 24.254) ** 2 - 12.587 * size - 0.483 * abs(lat) + penv


def kz_rmax_km(vmax_ms, lat):
    return 66.785 - 0.09102 * vmax_ms / KT + 1.0619 * (abs(lat) - 25.0)


def gcd_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    d = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(d))


def motion_and_penv(d, k, dt):
    """Of drawn point k of a storm's drawn points `d` (in time order): the translation speed
    [m/s] between its neighbours, and the environmental pressure [hPa] (1010 where unknown)."""
    a, b = d[max(k - 1, 0)], d[min(k + 1, len(d) - 1)]
    s = (b["step"] - a["step"]) * dt
    c = gcd_km(a["lat"], a["lon"], b["lat"], b["lon"]) * 1e3 / s if s > 0 else 0.0
    penv = d[k].get("penv_hpa", np.nan)
    return c, penv if np.isfinite(penv) else 1010.0


def pressure_checks(meta, rows):
    """Each storm's lowest drawn pressure against Knaff & Zehr's eq. 7 band, the radius of
    largest wind beside their eq. 6, the pressures below Earth's record, and the length of
    the whole tracks beside the drawn lifetimes."""
    dt = float(meta["dt_s"])
    by = {}
    for r in rows:
        by.setdefault(int(r["id"]), []).append(r)
    inside, n, res, lows = 0, 0, [], []
    whole, drawn_life = [], []
    for sid, pts in by.items():
        pts.sort(key=lambda r: r["step"])
        d = [r for r in pts if r["drawn"] and np.isfinite(r["psl_hpa"])]
        strong = [r for r in d if r["vm"] >= TS]
        if not strong:
            continue
        whole.append((pts[-1]["step"] - pts[0]["step"]) * dt / 3600)
        drawn_life.append((strong[-1]["step"] - strong[0]["step"]) * dt / 3600)
        k = min(range(len(d)), key=lambda i: d[i]["psl_hpa"])
        r = d[k]
        c, penv = motion_and_penv(d, k, dt)
        hi = kz_mslp(r["vm"], c, r["lat"], penv, KZ_S[0]) + 2 * KZ_RMSE
        lo = kz_mslp(r["vm"], c, r["lat"], penv, KZ_S[1]) - 2 * KZ_RMSE
        mid = kz_mslp(r["vm"], c, r["lat"], penv, 0.49)
        n += 1
        inside += lo <= r["psl_hpa"] <= hi
        res.append(r["psl_hpa"] - mid)
        lows.append((r["psl_hpa"], r["vm"], r["lat"], mid))
    out = [""]
    if n:
        lows.sort()
        q = np.percentile(res, [10, 50, 90])
        out += [f"- Wind and pressure (Knaff & Zehr 2007, eq. 7; each storm at its lowest drawn "
                f"pressure): {inside} of {n} inside the band for S {KZ_S[0]}-{KZ_S[1]} +- "
                f"2 RMSE ({2 * KZ_RMSE:.1f} hPa); drawn minus eq. 7 at S 0.49, 10/50/90th "
                f"percentile {q[0]:+.0f} / {q[1]:+.0f} / {q[2]:+.0f} hPa. Lowest: "
                + "; ".join(f"{p:.0f} hPa at {v:.0f} m/s, {la:.0f} deg (eq. 7: {m:.0f})"
                            for p, v, la, m in lows[:3]) + "."]
        below = sum(1 for p, *_ in lows if p < EARTH_RECORD_HPA)
        out += [f"- Below Earth's record ({EARTH_RECORD_HPA:.0f} hPa): {below} of {n} storms."]
        out += [f"- Lifetime: the drawn part at >= 34 kt, 10/50/90th percentile "
                f"{' / '.join(f'{x:.0f}' for x in np.percentile(drawn_life, [10, 50, 90]))} h; "
                f"the whole track {' / '.join(f'{x:.0f}' for x in np.percentile(whole, [10, 50, 90]))} h."]
    d = [r for r in rows if r["drawn"] and np.isfinite(r["rm_km"])]
    if d:
        bins = [(17.5, 33), (33, 50), (50, 90)]
        parts = []
        for lo_, hi_ in bins:
            b = [r for r in d if lo_ <= r["vm"] < hi_]
            if b:
                parts.append(f"{lo_:.0f}-{hi_:.0f} m/s: {np.median([r['rm_km'] for r in b]):.0f} km "
                             f"(eq. 6: {np.median([kz_rmax_km(r['vm'], r['lat']) for r in b]):.0f} km, "
                             f"{len(b)} points)")
        out += ["- Radius of largest wind, drawn points, median by drawn wind (Knaff & Zehr "
                "eq. 6 at the same wind and latitude): " + "; ".join(parts) + "."]
        r12 = [r["r12_km"] for r in d if np.isfinite(r.get("r12_km", np.nan))]
        if r12:
            out += [f"- Radius of 12 m/s, median of the drawn points: {np.median(r12):.0f} km "
                    f"(Chavas & Emanuel 2010: 197 km). Points poleward of 45 deg: "
                    f"{sum(1 for r in d if abs(r['lat']) > 45)} of {len(d)}."]
    return out


# Question 133's diagnostic (coordinator, 2026-12-22): the pressure error beside the storm's size.
ERROR_KEYS = [("r12", "drawn radius of 12 m/s [km]"),
              ("rm_ratio", "radius of largest wind / Knaff & Zehr eq. 6"),
              ("vm", "drawn largest wind [m/s]"),
              ("lat", "|latitude| [deg]")]


def error_points(meta, rows):
    """Every drawn point with a drawn pressure: its error (drawn minus Knaff & Zehr eq. 7 at S
    0.49, the reference of `pressure_checks`) and the quantities of ERROR_KEYS, with the
    track id, whether the track is a storm (>= 34 kt), its weight and its pressure."""
    dt = float(meta["dt_s"])
    by = {}
    for r in rows:
        if r["drawn"] and np.isfinite(r["psl_hpa"]):
            by.setdefault(int(r["id"]), []).append(r)
    out = []
    for sid, d in by.items():
        d.sort(key=lambda r: r["step"])
        storm = any(r["vm"] >= TS for r in d)
        for k, r in enumerate(d):
            c, penv = motion_and_penv(d, k, dt)
            out.append({"id": sid, "storm": storm, "psl": r["psl_hpa"], "vm": r["vm"],
                        "lat": abs(r["lat"]), "r12": r["r12_km"],
                        "rm_ratio": r["rm_km"] / kz_rmax_km(r["vm"], r["lat"]),
                        "full": r["tropical"] >= 1.0,
                        "err": r["psl_hpa"] - kz_mslp(r["vm"], c, r["lat"], penv, 0.49)})
    return out


def storm_level(pts):
    """One value per storm: (at its lowest drawn pressure, as the record's check; the median
    over its drawn points)."""
    by = {}
    for p in pts:
        if p["storm"]:
            by.setdefault(p["id"], []).append(p)
    lowest = [min(v, key=lambda p: p["psl"]) for v in by.values()]
    keys = ["err"] + [k for k, _ in ERROR_KEYS]
    med = []
    for v in by.values():
        m = {}
        for k in keys:
            x = [p[k] for p in v if np.isfinite(p[k])]
            m[k] = np.median(x) if x else np.nan
        med.append(m)
    return lowest, med


def ranks(x):
    """Ranks from 1, ties given their mean rank."""
    _, inv, n = np.unique(x, return_inverse=True, return_counts=True)
    return (np.cumsum(n) - (n - 1) / 2.0)[inv]


def spearman(x, y, z=None):
    """Spearman's rank correlation of x and y; with z, the partial one at fixed z. Pairs with a
    missing value are left out. Returns (rho, n)."""
    a = [np.asarray(v, float) for v in ([x, y] if z is None else [x, y, z])]
    ok = np.all(np.isfinite(a), axis=0)
    n = int(ok.sum())
    if n < 4:
        return np.nan, n
    c = np.corrcoef([ranks(v[ok]) for v in a])
    if z is None:
        return c[0, 1], n
    return (c[0, 1] - c[0, 2] * c[1, 2]) / np.sqrt((1 - c[0, 2] ** 2) * (1 - c[1, 2] ** 2)), n


def track_interval(pts, key, fixed=None, n=1000, seed=133):
    """The 2.5-97.5 % range of the point-level rank correlation when whole tracks are drawn
    again with replacement: points of one storm are not independent."""
    by = {}
    for p in pts:
        by.setdefault(p["id"], []).append([p["err"], p[key], p[fixed] if fixed else 0.0])
    t = [np.array(v) for v in by.values()]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a = np.concatenate([t[i] for i in rng.integers(0, len(t), len(t))])
        out.append(spearman(a[:, 0], a[:, 1], a[:, 2] if fixed else None)[0])
    return np.nanpercentile(out, [2.5, 97.5])


def error_table(name, pts):
    """The rank correlations of the pressure error with ERROR_KEYS, at points and storms."""
    lowest, med = storm_level(pts)
    full = [p for p in pts if p["full"]]
    col = lambda s, k: [p[k] for p in s]  # noqa: E731
    lines = [f"{name}: {len(pts)} drawn points on {len({p['id'] for p in pts})} tracks, "
             f"{len(lowest)} storms; {len(full)} points at full weight.", "",
             "| error against | points | 95 % (tracks drawn again) | points at full weight | "
             "storms, at the lowest pressure | storms, medians | points, wind held fixed | "
             "storms at the lowest pressure, wind held fixed |", "|---|---|---|---|---|---|---|---|"]
    show = lambda r: f"{r[0]:+.2f} (n {r[1]})"  # noqa: E731
    for k, label in ERROR_KEYS:
        lo, hi = track_interval(pts, k)
        cells = [show(spearman(col(pts, "err"), col(pts, k))), f"{lo:+.2f} to {hi:+.2f}"]
        cells += [show(spearman(col(s, "err"), col(s, k))) for s in (full, lowest, med)]
        if k == "vm":
            cells += ["", ""]
        else:
            plo, phi = track_interval(pts, k, "vm")
            cells += [show(spearman(col(pts, "err"), col(pts, k), col(pts, "vm")))
                      + f", {plo:+.2f} to {phi:+.2f}",
                      show(spearman(col(lowest, "err"), col(lowest, k), col(lowest, "vm")))]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "| drawn wind | points | error, median [hPa] | r12, median [km] | "
              "rm / eq. 6, median | r12 against wind inside the class |", "|---|---|---|---|---|---|"]
    for lo, hi in [(0, 17.5), (17.5, 33), (33, 50), (50, 90)]:
        b = [p for p in pts if lo <= p["vm"] < hi]
        if b:
            lines.append(f"| {lo:g}-{hi:g} m/s | {len(b)} | {np.median(col(b, 'err')):+.0f} | "
                         f"{np.nanmedian(col(b, 'r12')):.0f} | {np.median(col(b, 'rm_ratio')):.2f} | "
                         f"{show(spearman(col(b, 'vm'), col(b, 'r12')))} |")
    r = spearman(col(pts, "vm"), col(pts, "rm_ratio"))
    q = spearman(col(pts, "vm"), col(pts, "r12"))
    lines += ["", f"Drawn wind against rm / eq. 6 {show(r)}, against r12 {show(q)}."]
    return lines


def cmd_errors(a):
    names = a.names or [pathlib.Path(d).name for d in a.dirs]
    sets = []
    lines = []
    for d, name in zip(a.dirs, names, strict=True):
        sets.append((name, error_points(*read_points(pathlib.Path(d) / "points.csv"))))
        lines += error_table(*sets[-1]) + [""]
    if a.note:
        lines.append(a.note)
    print("\n".join(lines))
    if a.out:
        pathlib.Path(a.out).write_text("\n".join(lines) + "\n")
    if a.figure:
        error_figure(a.figure, sets, a.note)


def error_figure(path, sets, note):
    """The pressure error against each of ERROR_KEYS (columns), a row per run: grey dots the
    drawn points, blue the storms at their lowest drawn pressure."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                         "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333"})
    fig, axs = plt.subplots(len(sets), len(ERROR_KEYS), figsize=(13, 3.3 * len(sets) + 0.5),
                            sharex="col", sharey=True, squeeze=False)
    for row, (name, pts) in zip(axs, sets):
        lowest, _ = storm_level(pts)
        for ax, (k, label) in zip(row, ERROR_KEYS):
            col = lambda s, k: [p[k] for p in s]  # noqa: E731
            ax.scatter(col(pts, k), col(pts, "err"), s=3, color="#b5b5b5", linewidths=0,
                       label=f"drawn points ({len(pts)})", rasterized=True)
            ax.scatter(col(lowest, k), col(lowest, "err"), s=20, color=MODEL,
                       edgecolors="white", linewidths=0.5,
                       label=f"storms at their lowest pressure ({len(lowest)})")
            ax.axhline(0.0, color="#333333", lw=0.8)
            if k == "rm_ratio":
                ax.axvline(1.0, color="#333333", lw=0.8, ls=":")
            r = spearman(col(pts, "err"), col(pts, k))[0]
            q = spearman(col(lowest, "err"), col(lowest, k))[0]
            ax.set_title(f"rank correlation: points {r:+.2f}, storms {q:+.2f}", loc="left",
                         fontsize=8)
            if ax in axs[-1]:
                ax.set_xlabel(label)
        row[0].set_ylabel(f"{name}\ndrawn - eq. 7 [hPa]")
        row[0].legend(frameon=False, fontsize=7, loc="lower right")
    fig.suptitle("Drawn central pressure minus Knaff & Zehr (2007) eq. 7 (S 0.49)", x=0.01,
                 ha="left")
    if note:
        fig.text(0.01, 0.005, note, fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.02 if note else 0, 1, 1))
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)


# genesis regions and their peak months (0-based), for the environment table: Earth
# bookkeeping of this record only
REGIONS = {"NA": (10, 20, 280, 340, [7, 8, 9]), "EP": (10, 20, 240, 270, [6, 7, 8]),
           "WP": (5, 20, 120, 170, [6, 7, 8, 9]), "NI": (5, 20, 60, 95, [4, 5, 9, 10]),
           "SI": (-20, -5, 50, 110, [0, 1, 2]), "SP": (-20, -5, 150, 190, [0, 1, 2]),
           "SA": (-20, -5, 320, 350, [0, 1, 2])}


def _box(a, lat, lon, r):
    la0, la1, lo0, lo1, ms = r
    L, O = np.meshgrid(lat, np.asarray(lon) % 360, indexing="ij")
    w = np.cos(np.radians(L)) * ((L >= la0) & (L <= la1) & (O >= lo0) & (O <= lo1))
    v = a[ms]
    ok = np.isfinite(v)
    return np.sum(np.where(ok, v, 0) * w, axis=(1, 2)).sum() / np.sum(np.where(ok, w, 0))


def environment(run, tos_ref, ncep_raw):
    """Sea temperature [°C] and monthly-mean deep shear |V250 - V850| [m/s] of each genesis
    region in its peak months: the model's monthly climatology against OISST (`tos_ref`, on the
    model grid; None: the reference of the run's truncation) and NCEP/NCAR monthly means
    1991-2020 (`ncep_raw`: the raw folders ncep_uwnd, ncep_vwnd). None if an input is missing
    or on another grid."""
    import netCDF4
    c = pathlib.Path(run) / "climatology"
    try:
        m = {k: np.load(c / f"monthly_{k}.npy") for k in ["tos", "u250", "v250", "u850", "v850"]}
        if tos_ref is None:
            # the reference on the run's own grid (fetch_reference.py derives T21 and T42)
            trunc = json.loads((pathlib.Path(run) / "meta.json").read_text())["truncation"]
            tos_ref = ROOT / f"reference/derived/t{trunc}/tos.npy"
        otos = np.load(tos_ref)
        if otos.shape != m["tos"].shape:
            return None
        winds = {}
        for var in ["uwnd", "vwnd"]:
            d = netCDF4.Dataset(pathlib.Path(ncep_raw) / f"ncep_{var}" /
                                f"{var}.mon.ltm.1991-2020.nc")
            lev = list(d["level"][:])
            a = np.ma.filled(d[var][:].astype(float), np.nan)
            winds[var] = (a[:, lev.index(250)], a[:, lev.index(850)])
            nla, nlo = np.asarray(d["lat"][:]), np.asarray(d["lon"][:])
            d.close()
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return None
    nlat, nlon = m["tos"].shape[-2:]
    glat = np.degrees(np.arcsin(-np.polynomial.legendre.leggauss(nlat)[0]))
    glat = np.sort(glat)[::-1]  # north to south, the model's rows
    glon = np.arange(nlon) * 360.0 / nlon
    mshear = np.hypot(m["u250"] - m["u850"], m["v250"] - m["v850"])
    oshear = np.hypot(winds["uwnd"][0] - winds["uwnd"][1], winds["vwnd"][0] - winds["vwnd"][1])
    sea = lambda t: np.where(np.isfinite(t) & (t > 200.0), t, np.nan)  # noqa: E731
    return {b: (_box(sea(m["tos"]), glat, glon, r) - 273.15,
                _box(sea(otos), glat, glon, r) - 273.15,
                _box(mshear, glat, glon, r), _box(oshear, nla, nlo, r))
            for b, r in REGIONS.items()}


def why_lines(meta, rows, model, a):
    p = persistence(meta, rows)
    lines = ["", "Why (model side):", "",
             f"- {p['tracks']} tracks of the model's vortices; {p['storm_tracks']} became "
             f"storms. Track start to genesis: median {p['start_to_genesis_h']:.0f} h; genesis "
             f"to the track's end: median {p['genesis_to_end_h']:.0f} h. "
             f"{p['end_at_sea']} of {p['storm_tracks']} end over open sea; {p['cut']} are "
             f"followed within {RESTART_H:.0f} h by a new track starting within "
             f"{RESTART_KM:.0f} km (same sense of rotation).", "",
             "Genesis tests at the points of the vortex tracks over open sea, 5-30° latitude:",
             "", "| basin | tracks | storms | points | PI >= 33 | VI <= 0.145 | "
             "eta >= 1.2e-5 | all three, this hour | the 24 h test |",
             "|---|---|---|---|---|---|---|---|---|"]
    storm_ids = {int(r["id"]) for r in rows if r["drawn"] and r["vm"] >= TS}
    for b, g in genesis_tests(rows, storm_ids).items():
        if g is None:
            lines.append(f"| {b} | 0 | | | | | | | |")
            continue
        lines.append(f"| {b} | {g['tracks']} | {g['storms']} | {g['points']} | "
                     f"{g['pi']:.0%} | {g['vi']:.0%} | {g['eta']:.0%} | {g['all']:.0%} | "
                     f"{g['day']:.0%} |")
    z = size_bounds(rows)
    if z:
        lines += ["", f"- Outer radius: at {z['at_bound']:.0%} of {z['points']} drawn points it "
                  f"is the bound {SIZE_FACTOR} min(PI/|f|, (pi/2) sqrt(U_beta/beta)) of Chavas & Reed (2019); "
                  f"the Rhines term is the smaller at {z['rhines_smaller']:.0%} (medians: "
                  f"Rhines {z['rhines_km']:.0f} km, PI/|f| {z['pi_f_km']:.0f} km, drawn r0 "
                  f"{z['r0_km']:.0f} km)."]
    env = environment(meta.get("run", ""), a.tos_ref, a.ncep_raw)
    if env:
        lines += ["", "Genesis regions in their peak months (model against reference):", "",
                  "| region | SST model [°C] | SST observed | shear 250-850 model [m/s] | "
                  "shear observed |", "|---|---|---|---|---|"]
        lines += [f"| {b} | {v[0]:.1f} | {v[1]:.1f} | {v[2]:.1f} | {v[3]:.1f} |"
                  for b, v in env.items()]
    return lines


# ---------------------------------------------------------------- figures

def coastline(ax, path):
    p = pathlib.Path(path)
    if not p.exists():
        return
    h = np.load(p)
    step = max(1, h.shape[1] // 1440)
    h = h[::step, ::step]
    ny, nx = h.shape
    lat = 90.0 - (np.arange(ny) + 0.5) * 180.0 / ny
    lon = (np.arange(nx) + 0.5) * 360.0 / nx
    lon = (lon + 180.0) % 360.0 - 180.0
    o = np.argsort(lon)
    ax.contour(lon[o], lat, (h[:, o] > 0).astype(float), levels=[0.5], colors="#9c9c9c",
               linewidths=0.5)


def figures(out, model, years_model, obs, years, coast):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    ny = years[1] - years[0] + 1
    style = {"axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
             "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333",
             "xtick.color": "#555555", "ytick.color": "#555555"}
    plt.rcParams.update(style)

    # 1. genesis and tracks
    fig, axs = plt.subplots(2, 1, figsize=(11, 9.5))
    sample = [s for s in obs if s["year"] == years[1]]
    for ax, ss, title, col in [
            (axs[0], model, f"Model: invented storms, {years_model:.2f} years "
             f"({len(model)} storms)", MODEL),
            (axs[1], obs, f"IBTrACS: genesis {years[0]}-{years[1]} (dots, {len(obs)} storms); "
             f"tracks of {years[1]} ({len(sample)} storms)", OBSERVED)]:
        coastline(ax, coast)
        tr = ss if ss is model else sample
        for s in tr:
            la, lo = np.array(s["track"]).T
            lo = np.degrees(np.unwrap(np.radians(lo)))
            ax.plot(lo, la, color=col, lw=0.8, alpha=0.8)
            ax.plot(lo - 360, la, color=col, lw=0.8, alpha=0.8)
            ax.plot(lo + 360, la, color=col, lw=0.8, alpha=0.8)
        ax.scatter([s["genesis_lon"] for s in ss], [s["genesis_lat"] for s in ss], s=8 if
                   ss is model else 2, color=col, edgecolors="white", linewidths=0.3,
                   alpha=1.0 if ss is model else 0.35, zorder=3)
        for lo0, la0, lo1, la1 in [(-180, 0, 180, 0)]:
            ax.plot([lo0, lo1], [la0, la1], color="#cccccc", lw=0.5)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-60, 60)
        ax.set_xticks(range(-180, 181, 60))
        ax.set_yticks(range(-60, 61, 20))
        ax.set_aspect("equal")
        ax.set_title(title, loc="left")
    fig.tight_layout()
    fig.savefig(out / "storms_tracks.png", dpi=110)
    plt.close(fig)

    # 2. per basin
    bc = per_year(obs, lambda s: s["basin"], BASINS, years)
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(len(BASINS))
    mv = [sum(s["basin"] == b for s in model) / years_model for b in BASINS]
    ov = [bc[b].mean() for b in BASINS]
    ax.bar(x - 0.2, mv, 0.38, color=MODEL, label="model, one year")
    ax.bar(x + 0.2, ov, 0.38, color=OBSERVED, label=f"observed mean {years[0]}-{years[1]}")
    ax.errorbar(x + 0.2, ov, yerr=[[b.mean() - b.min() for b in bc.values()],
                                   [b.max() - b.mean() for b in bc.values()]],
                fmt="none", ecolor="#555555", lw=1, capsize=3)
    for xi, v in zip(x, mv):
        ax.text(xi - 0.2, v + 0.3, f"{v:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, [f"{b}\n{BASIN_NAMES[b]}" for b in BASINS], fontsize=8)
    ax.set_ylabel("storms per year (>= 34 kt)")
    ax.set_title("Storms per basin (whiskers: observed year-to-year range)", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "storms_basins.png", dpi=110)
    plt.close(fig)

    # 3. season, per hemisphere and per basin
    fig, axs = plt.subplots(3, 3, figsize=(11, 8), sharex=True)
    panels = [("N", "Northern hemisphere"), ("S", "Southern hemisphere")] + \
        [(b, BASIN_NAMES[b]) for b in BASINS]
    for ax, (key, name) in zip(axs.flat, panels):
        sel = (lambda s, k=key: (s["genesis_lat"] >= 0) == (k == "N")) if key in "NS" and \
            len(key) == 1 else (lambda s, k=key: s["basin"] == k)
        m = [sum(1 for s in model if s["month"] == k and sel(s)) / years_model
             for k in range(12)]
        o = [sum(1 for s in obs if s["month"] == k and sel(s)) / ny for k in range(12)]
        ax.plot(range(1, 13), m, color=MODEL, lw=2, marker="o", ms=4, label="model")
        ax.plot(range(1, 13), o, color=OBSERVED, lw=2, marker="o", ms=4, label="observed")
        ax.set_title(name, loc="left", fontsize=9)
        ax.set_xticks(range(1, 13))
        ax.set_ylim(bottom=0)
    axs.flat[0].legend(frameon=False)
    fig.supylabel("storms per year forming in the month")
    fig.supxlabel("month of genesis")
    fig.tight_layout()
    fig.savefig(out / "storms_season.png", dpi=110)
    plt.close(fig)

    # 4. latitudes, lifetime, strongest wind, size
    fig, axs = plt.subplots(2, 3, figsize=(12, 7))
    hists = [("|genesis latitude| [°]", "genesis_lat", np.arange(0, 46, 2.5), abs),
             ("|latitude of strongest wind| [°]", "peak_lat", np.arange(0, 46, 2.5), abs),
             ("lifetime at >= 34 kt [days]", "lifetime_h", np.arange(0, 21, 1),
              lambda x: x / 24.0),
             ("strongest wind [m/s]", "vmax", np.arange(15, 95, 5), lambda x: x),
             # from 780 hPa: the lowest drawn pressures stay on the panel
             ("lowest central pressure [hPa]", "pmin", np.arange(780, 1015, 5), lambda x: x),
             ("outer radius at strongest wind [km]", "r0_peak_km", np.arange(0, 1600, 100),
              lambda x: x)]
    for ax, (name, key, bins, f) in zip(axs.flat, hists):
        mv = [f(s[key]) for s in model if np.isfinite(s[key])]
        ov = [f(s[key]) for s in obs if np.isfinite(s[key])]
        ax.hist(ov, bins=bins, density=True, color=OBSERVED, alpha=0.55,
                label=f"observed (n {len(ov)})", edgecolor="white", linewidth=0.5)
        ax.hist(mv, bins=bins, density=True, histtype="step", color=MODEL, lw=2,
                label=f"model (n {len(mv)})")
        if key == "r0_peak_km":
            ax.set_title("observed: ROCI (US agencies); not the same radius as the model's r0",
                         loc="left", fontsize=8)
        if key == "vmax":
            ax.axvline(HU, color="#333333", lw=1, ls=":")
        ax.set_xlabel(name)
        ax.set_yticks([])
        ax.legend(frameon=False, fontsize=7)
    fig.supylabel("fraction of storms (density)")
    fig.tight_layout()
    fig.savefig(out / "storms_distributions.png", dpi=110)
    plt.close(fig)


def asym850(run, rows, ids, rd=287.04, g=9.80665):
    """A diagnostic, not a rule (owner, 2026-12-18): Hart's (2003, eq. 2) B with the 850 hPa
    temperature of the hourly weather standing for the 900-600 hPa layer, B = h (Rd/g)
    ln(900/600) (mean T850 right - left of the motion over the last 6 h), semicircles of
    500 km sampled evenly (bilinear), with Hart's 24 h mean (trailing). Per track: the drawn
    points' 10/50/90th percentiles of B and of its 24 h mean, and the share of the mean at or
    above 10 m."""
    w = json.load(open(f"{run}/weather/weather.json"))
    f = [x for x in w["fields"] if x["name"] == "t850"][0]
    files = sorted(pathlib.Path(run, "weather", "t850").glob("*.npy"))
    starts = [int(x.stem) for x in files]
    arrs = [np.load(x, mmap_mode="r") for x in files]
    per = int(w["every_s"]) // 900
    nlat, nlon = arrs[0].shape[1:]
    lat_up = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(nlat)[0]))   # ascending

    def field(step):
        for s0, arr in zip(starts[::-1], arrs[::-1]):
            if step >= s0:
                return arr[(step - s0) // per].astype(float)[::-1] / f["scale"] + f["offset"]

    def xyz(la, lo):
        la, lo = np.radians(la), np.radians(lo)
        return np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])

    def interp(t, la, lo):
        r = min(max(np.searchsorted(lat_up, la) - 1, 0), nlat - 2)
        wy = min(max((la - lat_up[r]) / (lat_up[r + 1] - lat_up[r]), 0), 1)
        x = (lo % 360) / (360 / nlon)
        c0, wx = int(x) % nlon, x - int(x)
        c1 = (c0 + 1) % nlon
        return ((1 - wy) * ((1 - wx) * t[r, c0] + wx * t[r, c1])
                + wy * ((1 - wx) * t[r + 1, c0] + wx * t[r + 1, c1]))

    k = rd / g * np.log(1.5)
    out = {}
    for tid in ids:
        t = sorted((r for r in rows if int(r["id"]) == tid), key=lambda r: r["step"])
        bs = []
        for n in range(1, len(t)):
            if not t[n]["drawn"]:
                continue
            a, b = t[max(0, n - 6)], t[n]
            c = xyz(b["lat"], b["lon"])
            m = c - xyz(a["lat"], a["lon"])
            if np.linalg.norm(m) == 0:
                continue
            e1 = np.cross(m, c)
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(c, e1)
            temp = field(int(b["step"]))
            acc = {1: [0.0, 0.0], -1: [0.0, 0.0]}
            for rr in (np.arange(12) + 0.5) / 12 * 500e3:
                for az in (np.arange(24) + 0.5) / 24 * 2 * np.pi:
                    ang = rr / 6.371e6
                    x = np.cos(ang) * c + np.sin(ang) * (np.cos(az) * e1 + np.sin(az) * e2)
                    v = interp(temp, np.degrees(np.arcsin(x[2])), np.degrees(np.arctan2(x[1], x[0])))
                    side = 1 if np.cos(az) > 0 else -1
                    acc[side][0] += v * rr
                    acc[side][1] += rr
            h = 1 if b["lat"] >= 0 else -1
            bs.append(h * k * (acc[1][0] / acc[1][1] - acc[-1][0] / acc[-1][1]))
        if bs:
            bs = np.array(bs)
            sm = np.array([bs[max(0, q - 23):q + 1].mean() for q in range(len(bs))])
            out[tid] = (np.percentile(bs, [10, 50, 90]), np.percentile(sm, [10, 50, 90]),
                        float(np.mean(sm >= 10)), len(bs))
    return out


def cmd_asym850(a):
    meta, rows = read_points(a.points)
    for tid, (b, sm, share, n) in asym850(a.run, rows, a.ids).items():
        print(f"track {tid}: {n} drawn points; B850 [m] {b[0]:.1f} / {b[1]:.1f} / {b[2]:.1f}; "
              f"24 h mean {sm[0]:.1f} / {sm[1]:.1f} / {sm[2]:.1f}; mean >= 10 m: {share:.0%}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("run")
    p.add_argument("--out", required=True)
    p.set_defaults(f=cmd_list)
    p = sub.add_parser("compare")
    p.add_argument("dir")
    p.add_argument("--ibtracs", default=str(IBTRACS))
    p.add_argument("--years", type=int, nargs=2, default=[1991, 2020])
    p.add_argument("--figures")
    p.add_argument("--coast", default=str(COAST))
    p.add_argument("--tos-ref", help="observed sea temperature on the run's grid (default: "
                   "reference/derived/t<truncation>/tos.npy of the run's truncation)")
    p.add_argument("--ncep-raw", default=str(ROOT / "reference/raw"),
                   help="folder with ncep_uwnd/ and ncep_vwnd/ (NCEP monthly means)")
    p.set_defaults(f=cmd_compare)
    p = sub.add_parser("errors", help="question 133: the pressure error beside the storm's size")
    p.add_argument("dirs", nargs="+", help="folders with a points.csv")
    p.add_argument("--names", nargs="+")
    p.add_argument("--note", default="", help="a line under the tables and the figure")
    p.add_argument("--out", help="write the tables here too")
    p.add_argument("--figure")
    p.set_defaults(f=cmd_errors)
    p = sub.add_parser("asym850", help="the 850 hPa stand-in for Hart's B: a diagnostic only")
    p.add_argument("run")
    p.add_argument("points")
    p.add_argument("ids", type=int, nargs="+")
    p.set_defaults(f=cmd_asym850)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
