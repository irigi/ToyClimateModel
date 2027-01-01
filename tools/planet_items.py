#!/usr/bin/env python3
"""P7 items 4, 5 and 6 as INFORMATION (question 376): the numbers of the rules in docs/plans/planet-item-rules.md, beside
the rules' limits. Prints no verdict word: these are not the judged runs.

  python tools/planet_items.py item4|item6|item5 OUT      OUT = folder of tools/info46_queue.sh (out/info46)
  python tools/planet_items.py stop RUN                   item 5: exit 10 if "frozen" or "open" is reached, else 0
  python tools/planet_items.py old RUN                    the wind of an older run (climatology/zonal_u.npy), the old way
  python tools/planet_items.py test

Item 4 prints the three rows of the owner's rule (28 Dec 2026) first, then the older marks, which are drawn, not judged. No
wind of its runs, nor of our Hab 1 run, is read before the coordinator says so: item4 prints only temperature and balance, and
old refuses such a run, unless it is released by name:
--wind-released i4_3000k (several names with commas; hab1 for the Hab 1 run). The switch is used only on the coordinator's word.

Every piece RUN/yNN is one "year". Items 4 and 6: means over the last five years; errors are 95 % from the spread of the
years (Student t, widened for correlation, as tools/thai_hab1.py). "Drift" is the straight line through the same five years.
A number is marked "DRIFT COULD CHANGE IT" if five-year mean and mean + 10 years of drift lie on different sides of a limit.
"""
import argparse
import json
import math
import pathlib
import sys

import numpy as np
import planet_gate

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from own_settling import state  # noqa: E402
from thai_hab1 import LF, RHO_ICE, Grid, summary  # noqa: E402

G_EARTH_YEAR, DAY = 365.25, 86400.0
FROZEN, OPEN = 0.99, 0.90
N = 5  # years read in items 4 and 6
LEVELS = [10, 30, 50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000]


class Run:
    """The finished pieces of one run."""

    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.years = sorted(p for p in self.path.glob("y[0-9][0-9]") if (p / "finished").exists())
        if not self.years:
            raise SystemExit(f"{path}: no finished year")
        if [int(p.name[1:]) for p in self.years] != list(range(1, len(self.years) + 1)):
            raise SystemExit(f"{path}: a year is missing")
        self.meta = json.loads((self.years[-1] / "meta.json").read_text())
        self.grid = Grid(self.meta)
        self.lat = np.degrees(np.array(self.meta["grid"]["lat"], float))
        self.w = np.array(self.meta["grid"]["weights"], float)
        self.radius = float(self.meta["planet"]["radius"])
        self.gravity = float(self.meta["planet"]["gravity"])
        d = [np.atleast_1d(np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)) for p in self.years]
        self.ends = [x["time_s"][-1] / DAY for x in d]
        self.diag = np.concatenate(d)
        self.block = self.ends[-1] / len(self.ends)

    def map(self, year, name):
        f = np.load(year / "climatology" / f"mean_{name}.npy").reshape(len(self.lat), -1)
        if not np.isfinite(f).all():
            raise SystemExit(f"{year}: mean_{name} is not finite")
        return f

    def zonal_u(self, year):
        return zonal_u(year, self.meta)

    def per_year(self, f, n=None):
        return np.array([f(y) for y in (self.years if n is None else self.years[-n:])])

    def balance(self, n):
        """Top less closure residual, heat of growing ice, of snow on it, thrown away above the caps [W/m2], last n years."""
        if len(self.years) <= n:
            raise SystemExit(f"{self.path.name}: the balance over {n} years needs {n + 1} finished years")
        a, b = self.years[-n - 1], self.years[-1]
        t = self.diag["time_s"] / DAY
        i0 = int(np.argmin(abs(t - self.ends[-n - 1])))
        sec = (t[-1] - t[i0]) * DAY
        area = 4 * math.pi * self.radius**2

        def rate(c):
            return (self.diag[c][-1] - self.diag[c][i0]) / sec / area

        cap = rate("cum_ice_cap")
        gap = rate("energy") + rate("latent_energy") + rate("surface_energy") - rate("cum_qflux") - cap
        grow = RHO_ICE * LF * (state(b, "ice_h", self.w) - state(a, "ice_h", self.w)) / sec
        snow = LF * (state(b, "ice_snow", self.w) - state(a, "ice_snow", self.w)) / sec
        return gap, grow, snow, cap, rate("cum_toa_net") - gap


def zonal_u(folder, meta):
    """Time and zonal mean of the eastward wind (level, latitude) and the model's sigma half levels."""
    half = np.array(meta["config"]["sigma_half"], float) if "sigma_half" in meta["config"] else None
    if half is None:
        full = np.array(meta["sigma"], float)
        half = np.concatenate([[0.0], 0.5 * (full[1:] + full[:-1]), [1.0]])
    u = np.load(folder / "climatology" / "zonal_u.npy").reshape(len(half) - 1, -1)
    return u, half


def layer(u, half, top, bottom):
    """Mass mean of a layer given in sigma, whole model levels whose middle lies inside (the way of the old 70 m/s)."""
    mid = 0.5 * (half[1:] + half[:-1])
    k = (mid >= top) & (mid <= bottom)
    d = np.diff(half)[k]
    return (u[k] * d[:, None]).sum(axis=0) / d.sum()


def belt(x, lat, w, lo, hi):
    k = (abs(lat) >= lo) & (abs(lat) <= hi)
    return float((x[k] * w[k]).sum() / w[k].sum())


def old_marks(folder, meta, lat, w):
    """Mark 2 and the two winds of mark 3 and the equator's wind, as in the scouting reading of 28 Dec."""
    u, half = zonal_u(folder, meta)
    high, middle, eq = layer(u, half, 0.2, 0.3), layer(u, half, 0.3, 0.4), layer(u, half, 0.1, 0.25)
    return (belt(high, lat, w, 0, 60), belt(middle, lat, w, 45, 75) - belt(middle, lat, w, 0, 20), belt(eq, lat, w, 0, 10),
            float(u.max()))


def on_levels(u, half, top, bottom):
    """The same layer from the pressure maps: mean over pressure of the straight line between the levels."""
    p = np.array(LEVELS, float)
    q = np.unique(np.concatenate([[top, bottom], p[(p > top) & (p < bottom)]]))
    x = np.stack([np.array([np.interp(v, p, u[:, j]) for v in q]) for j in range(u.shape[1])], axis=1)
    return (0.5 * (x[1:] + x[:-1]) * np.diff(q)[:, None]).sum(axis=0) / (q[-1] - q[0])


def walker(u, lat, radius, gravity):
    """East-west mass flow above each pressure level [kg/s], (level, longitude): integral of u over latitude and over the
    mass above, zonal mean removed. u: (level, latitude, longitude) at LEVELS, constant above the first."""
    edges = np.concatenate([[90.0], 0.5 * (lat[1:] + lat[:-1]), [-90.0]]) if lat[0] > lat[-1] else \
        np.concatenate([[-90.0], 0.5 * (lat[1:] + lat[:-1]), [90.0]])
    dy = np.radians(abs(np.diff(edges))) * radius
    flow = (u * dy[None, :, None]).sum(axis=1)
    p = np.array(LEVELS, float) * 100.0
    psi = np.zeros_like(flow)
    psi[0] = flow[0] * p[0]
    for k in range(1, len(p)):
        psi[k] = psi[k - 1] + 0.5 * (flow[k] + flow[k - 1]) * (p[k] - p[k - 1])
    psi /= gravity
    return psi - psi.mean(axis=1, keepdims=True)


def cells(psi, lon, sub):
    """Longitude of the rising air (where the flow aloft turns from westward to eastward, nearest-strongest crossing within
    90 degrees of the star) and the lengths [degrees] of the cells east and west of it. A reversal weaker than 10 % of the
    cell's strength does not end a cell. None if there is no such crossing."""
    n = len(lon)
    step = 360.0 / n
    best = None
    for i in range(n):
        a, b = psi[i], psi[(i + 1) % n]
        if not (a < 0 <= b):
            continue
        x = lon[i] + step * a / (a - b)
        if abs((x - sub + 180) % 360 - 180) > 90:
            continue
        east, se = extent(psi, i + 1, +1, step)
        west, sw = extent(-psi, i, -1, step)
        if best is None or se + sw > best[3]:
            best = (x % 360, east, west, se + sw)
    return best


def extent(x, start, way, step):
    """Length of the cell that begins at index start with x >= 0, and its strength. A reversal is bridged if it is weaker
    than 10 % of the strongest flow on either side of it, so a weak one close to the rising air doesn't end the cell."""
    n = len(x)
    y = np.array([x[(start + way * j) % n] for j in range(n)])
    edges = [0] + [j for j in range(1, n) if (y[j] >= 0) != (y[j - 1] >= 0)] + [n]
    parts = [y[a:b] for a, b in zip(edges[:-1], edges[1:])]  # + - + - ..., the first is +
    end, strongest = edges[1], parts[0].max()
    for i in range(1, len(parts) - 1, 2):
        if -parts[i].min() >= 0.1 * max(strongest, parts[i + 1].max()):
            break
        strongest = max(strongest, parts[i + 1].max())
        end = edges[i + 2]
    return end * step, strongest


TAG = ""  # "NOT SETTLED " in front of every row of a run that is not, set by head


def line(label, x, limit=None, unit="", paper=""):
    """One number with error, drift and its limit; returns mean, error and drift. x: one value a year."""
    m, h, s, hs = summary(x)
    flag = ""
    if limit is not None:
        def over(v):
            return "above" if v > limit else "below"

        flag = f"  limit {limit:g}: {over(m)}, {'clear of' if abs(m - limit) > h else 'WITHIN'} its error"
        if over(m) != over(m + 10 * s):
            flag += "; DRIFT COULD CHANGE IT"
    print(f"  {TAG + label:58} {m:9.3f} +/- {h:.3f} {unit}, drift {s:+.4f} +/- {hs:.4f} a year{flag}{'; paper ' + paper if paper else ''}")
    return m, h, s


def head(r, n, mark=""):
    """Prints the state of the run; returns the words for its rows, also left in TAG."""
    global TAG
    g, TAG = r.grid, mark
    print(f"\n{r.path.name}: {len(r.years)} years of {r.block:.0f} days, last {n} read. INFORMATION, today's model, not the gate. "
          + ("Too short for the settling rule." if n < 10 else ""))
    line("global T_s [K]", r.per_year(lambda y: g.mean(r.map(y, "ts")), n))
    gap, grow, snow, cap, leak = r.balance(n)
    rest = gap + grow + snow + cap
    print(f"  balance: top less residual {gap:+.3f}, growing ice {grow:+.3f}, snow {snow:+.3f}, above the cap {cap:+.3f}; "
          f"air and water keep {rest:+.3f} W/m2 (limit 0.3); not accounted for {leak:+.3f}")
    if abs(rest) > 0.3:
        print(f"  still {'warming' if rest > 0 else 'cooling'}: about {abs(rest):.1f} to {abs(rest) / 0.7:.1f} K to go "
              "at 1 to 0.7 W/m2 per K [estimate]")
    if n >= 10:
        slope = summary(r.per_year(lambda y: g.mean(r.map(y, "ts")), n))[2] * G_EARTH_YEAR / r.block
        unsettled = "" if abs(slope) < 0.02 and abs(rest) <= 0.3 else "NOT SETTLED "
        print(f"  settled by the decided rule (trend below 0.02 K/yr, balance within 0.3): {'NO' if unsettled else 'yes'} ({slope:+.4f} K/yr)")
        TAG = unsettled + mark
    wall = [float((y / "finished").read_text().split("=")[1]) for y in r.years]
    print(f"  ten more years would take about {10 * np.median(wall) / 3600:.1f} h (this run's usual speed)")
    return TAG


def load(path, n):
    """The run, or None (said in print) if it doesn't exist or has fewer than n finished years."""
    have = len(list(path.glob("y[0-9][0-9]/finished")))
    if have < n:
        print(f"\n{path.name}: {have} finished years, {n} are needed: not read")
        return None
    return Run(path)


# item 4: name -> (paper's name, mark 1, mark 2, mark 3, paper's speeds as read off its figures)
ITEM4 = {"i4_3700k": ("slow", "yes", "no", "no", "about 3", "about 1 against 5"),
         "i4_3000k": ("intermediate", "yes", "no", "yes", "at most about 14", "about 10 against -3"),
         "i4_2600k": ("fast", "no", "yes", "not used", "over 40", "off its scale")}


def held(name, released):
    """True if the winds of this run may not be read yet (question 388)."""
    return (name.startswith("i4_") or name == "hab1") and name not in released


SPEED_LIMIT = 59.0  # P-2: 14 to 43.8 is 29.8 wide, half of it 14.9, 43.8 + 14.9 = 58.7; the owner's number is 59
# item 4, limits of rows 1 and 2 by planet (row 3 binds all three). Owner, 28 Dec 2026: rule (d), no limits for the slow planet;
# 29 Dec 2026, question 389, "G only the middle planet.": the 59 binds the intermediate planet only
LIMITS = {"i4_3700k": (None, None), "i4_3000k": (0.0, SPEED_LIMIT), "i4_2600k": (0.0, None)}
NO_LIMIT = {"i4_3700k": "the slow planet has no limit in rows 1 and 2; its speed counts in row 3",
            "i4_2600k": "the fast planet has no limit in row 2 (owner, 29 Dec 2026): the published 'over 40' has no upper end; rows 1 and 3 bind it"}


def judged(maps, lat, w):
    """Item 4's two numbers of one year, from u at LEVELS (level, latitude, longitude): the zonal-mean eastward wind over the
    equator (100-250 hPa, 10S-10N) and its speed (200-300 hPa, 60S-60N), means over pressure and area [m/s]."""
    u = maps.mean(axis=2)
    return belt(on_levels(u, None, 100, 250), lat, w, 0, 10), belt(on_levels(u, None, 200, 300), lat, w, 0, 60)


def step(low, high):
    """high less low, its error, and whether ten more years of drift would change the answer (up, down, within the error)."""
    (m0, e0, s0), (m1, e1, s1) = low, high
    d, e, s = m1 - m0, math.hypot(e0, e1), s1 - s0
    now, later = [0 if abs(v) <= e else math.copysign(1, v) for v in (d, d + 10 * s)]
    return d, e, now != later


def both(a, b):
    """The words of two runs in front of a row that rests on both."""
    return "".join(w for w in ("NOT SETTLED ", "LONGWAVE FAULT ", "DAY 1 EXCUSED ") if w in a + b)


def item4_steps(speed, tags):
    """Row 3 of the rule: the speed grows from the slow over the intermediate to the fast planet."""
    print("\nrow 3, speed grows from slow to fast (the rule asks: both steps up, each larger than its error)")
    for lo, hi in (("i4_3700k", "i4_3000k"), ("i4_3000k", "i4_2600k")):
        if lo in speed and hi in speed:
            d, e, flip = step(speed[lo], speed[hi])
            print(f"  {both(tags[lo], tags[hi])}{lo} to {hi}: {d:+.3f} +/- {e:.3f} m/s, {'larger' if abs(d) > e else 'NOT larger'} than its error"
                  + ("; DRIFT COULD CHANGE IT" if flip else ""))
        else:
            print(f"  {lo} to {hi}: not read, a run is missing or held")


def item4(out, released=(), only=None, marks=None):
    speed, tags = {}, {}
    for name, (regime, m1, m2, m3, p2, p3) in ITEM4.items():
        if only is not None and name not in only:
            continue
        r = load(out / name, N + 1)
        if r is None:
            continue
        tags[name] = head(r, N, (marks or {}).get(name, ""))
        if held(name, released):
            print("  WINDS NOT READ: held until released (question 388)")
            continue
        lat, w, lon = r.lat, r.w, r.grid.lon
        sub = r.meta["config"]["orbit"]["substellar_lon"]
        maps = {y: np.stack([r.map(y, f"u{p}") for p in LEVELS]) for y in r.years[-N:]}
        rows = np.array([judged(maps[y], lat, w) for y in r.years[-N:]])
        print("  THE RULE (owner, 28 and 29 Dec 2026):")
        low, high = LIMITS[name]
        line("row 1: eastward over the equator, 100-250 hPa, 10S-10N [m/s]", rows[:, 0], low)
        speed[name] = line("row 2: speed, 200-300 hPa, 60S-60N [m/s]", rows[:, 1], high, paper="" if high else p2)
        if name in NO_LIMIT:
            print("    " + NO_LIMIT[name])
        print("  DRAWN, NOT JUDGED:")
        print(f"  Haqq-Misra et al. call this planet {regime}: mark 1 {m1}, mark 2 {m2}, mark 3 {m3} (its figures show a warmer planet of "
              "the same star)")
        old = r.per_year(lambda y: old_marks(y, r.meta, lat, w), N)
        k6 = LEVELS.index(600)
        res, east, west = [], [], []
        for y in r.years[-N:]:
            psi = walker(maps[y], lat, r.radius, r.gravity)
            c = cells(psi[k6], lon, sub)
            res.append(np.abs(psi[-1]).max() / np.abs(psi).max())
            east.append(c[1] if c else 0.0)
            west.append(c[2] if c else 0.0)
            print(f"    {y.name}: rising air at {c[0] - sub:+.0f} deg from the star, cells {c[1]:.0f} east, {c[2]:.0f} west, "
                  f"strength {c[3] / 2e11:.0f}e11 kg/s" if c else f"    {y.name}: no rising air within 90 deg of the star")
        line("mark 1: shorter of the two cells at 600 hPa [deg]", np.minimum(east, west), paper="at least 90, fast planet less")
        print(f"    mass flow left at 1000 hPa: {max(res):.2f} of the strongest (0 would be exact)")
        line("mark 2, the OLD way: sigma 0.2-0.3, 60S-60N [m/s]", old[:, 0], paper=p2)
        if name == "i4_3000k":
            m, (lo, hi) = rows[:, 1].mean(), THAI_MARK2
            print(f"    published models of a like planet (THAI Hab 1): {lo} to {hi} m/s; this run is "
                  + ("above them all" if m > hi else "inside their spread" if m >= lo else "below them all"))
        side = {"east of the star": ((lon - sub) % 360) < 180, "west of the star": ((lon - sub) % 360) >= 180}
        for label, k in side.items():
            x = [belt(on_levels(maps[y][:, :, k].mean(axis=2), None, 200, 300), lat, w, 0, 60) for y in r.years[-N:]]
            line(f"row 2's speed, {label} [m/s]", x)
        x = [maps[y].mean(axis=2)[LEVELS.index(100):].max() for y in r.years[-N:]]
        line("strongest zonal-mean wind at 100 hPa and below [m/s]", x, paper="colour scale ends at 40")
        line("mark 3: 45-75 deg less 0-20 deg, sigma 0.3-0.4 [m/s]", old[:, 1], paper=p3)
        line("wind over the equator, sigma 0.1-0.25 [m/s]", old[:, 2])
    item4_steps(speed, tags)


# the same quantity in the four published models of THAI Hab 1, a like planet (tools/thai_hab1_winds.py): lowest, highest
THAI_MARK2 = (35.1, 43.8)

ITEM6 = {1200: (0.45, 230, 47), 1600: (0.49, 246, 48), 2000: (0.51, 266, 58), "1200_355": (0.45, 237.5, None)}  # the last: 355 ppm CO2


def item6(out, only=None, marks=None):
    got, tags = {}, {}
    for s, (alb, ts, lw) in ITEM6.items():
        if only is not None and f"i6_s{s}" not in only:
            continue
        r = load(out / f"i6_s{s}", N + 1)
        if r is None:
            continue
        tags[s] = head(r, N, (marks or {}).get(f"i6_s{s}", ""))
        g = r.grid
        print(f"  paper: albedo {alb}, T_s {ts} K (Table 1); "
              + (f"day-side cloud warming about {lw} W/m2 (Yang & Abbot 2014, Fig. 5d)" if lw else "355 ppm CO2, its sensitivity run; information, not part of the sweep"))
        a = r.per_year(lambda y: 1 - g.mean(r.map(y, "asr")) / g.mean(r.map(y, "rsdt")), N)
        c = r.per_year(lambda y: g.mean(r.map(y, "clt"), "day"), N)
        got[s] = (line("row A: albedo, reflected / incoming", a), line("row B: day-side cloud cover", c), line("global T_s [K], again for the steps", r.per_year(lambda y: g.mean(r.map(y, "ts")), N)))
        line("albedo, mean of each lit point's own", r.per_year(lambda y: g.paper_albedo(r.map(y, "asr"), r.map(y, "rsdt")), N))
        line("day-side cloud warming [W/m2]", r.per_year(lambda y: g.mean(r.map(y, "olr_cs") - r.map(y, "olr"), "day"), N))
        line("ice cover, day side", r.per_year(lambda y: g.mean(r.map(y, "sic"), "day"), N))
    print("\nsteps (the rule asks: up, and larger than the error)")
    for lo, hi in ((1200, 1600), (1600, 2000)):
        if lo in got and hi in got:
            for i, row in enumerate(("row A, albedo", "row B, day-side cover")):
                d, e, changes = step(got[lo][i], got[hi][i])
                flip = "; DRIFT COULD CHANGE IT" if changes else ""
                print(f"  {both(tags[lo], tags[hi])}{row:22} {lo} to {hi}: {d:+.4f} +/- {e:.4f}, {'larger' if abs(d) > e else 'NOT larger'} than its error{flip}"
                      + (f"; paper {ITEM6[hi][0] - ITEM6[lo][0]:+.2f}" if i == 0 else ""))
    if 1200 in got and "1200_355" in got:
        for i, (row, paper) in enumerate((("albedo", "0.00"), ("day-side cover", "not given"), ("global T_s [K]", "+7.5"))):
            d, e, changes = step(got[1200][i], got["1200_355"][i])
            print(f"  {both(tags[1200], tags['1200_355'])}355 ppm CO2 less none, {row}: {d:+.4f} +/- {e:.4f}; paper {paper}{'; DRIFT COULD CHANGE IT' if changes else ''}")


def freeze_state(r):
    """('frozen' | 'open' | 'neither', reason), item 5's words: ice on 99 % five years in a row; or below 90 % and settled."""
    ice = r.per_year(lambda y: r.grid.mean(r.map(y, "sic")))
    run = 0
    for x in ice:
        run = run + 1 if x >= FROZEN else 0
        if run == 5:
            return "frozen", ice, "ice on at least 99 % for five years in a row"
    if len(r.years) <= 10:
        return "neither", ice, f"{len(r.years)} years: too short to call open"
    gap, grow, snow, cap, _ = r.balance(10)
    rest = gap + grow + snow + cap
    slope = summary(r.per_year(lambda y: r.grid.mean(r.map(y, "ts")), 10))[2] * G_EARTH_YEAR / r.block
    why = f"ten years: trend {slope:+.4f} K/yr (0.02), balance {rest:+.3f} W/m2 (0.3), ice {ice[-10:].max():.3f}, cap flow {cap:+.3f}"
    return ("open" if ice[-10:].max() < OPEN and abs(slope) < 0.02 and abs(rest) <= 0.3 else "neither"), ice, why


def item5(out):
    for name, star in (("i5_sun", "Sun"), ("i5_adleo", "AD Leo")):
        r = load(out / name, 1)
        if r is None:
            continue
        word, ice, why = freeze_state(r)
        ts = r.per_year(lambda y: r.grid.mean(r.map(y, "ts")))
        alb = r.per_year(lambda y: 1 - r.grid.mean(r.map(y, "asr")) / r.grid.mean(r.map(y, "rsdt")))
        print(f"\n{name} ({star}), 1122 W/m2, OUR ice and snow albedo: {len(r.years)} years. INFORMATION, not the gate.")
        for i in range(len(r.years)):
            print(f"  year {i + 1:2d}: ice {ice[i]:.3f}  T_s {ts[i]:.2f} K  albedo {alb[i]:.3f}")
        print(f"  the rule's state: {word} ({why})")
        if len(r.years) > 10:  # decided with question 381: the first pass counts, the trends of all years stand beside it
            tr = [summary(ts[e - 10 : e])[2] * G_EARTH_YEAR / r.block for e in range(11, len(ts) + 1)]
            print("  ten-year trends from year 11 on [K/yr]: " + " ".join(f"{x:+.3f}" for x in tr))
    print("\nTo be read one way only (question 379): our bright ice and snow help the expected sign. The reverse sign would point to a "
          "fault; the expected sign says little.")


def self_test():
    lon = np.arange(64) * 5.625
    c = cells(np.sin(np.radians(lon - 180.0 + 1e-6)), lon, 180.0)
    assert abs(c[0] - 180) < 1 and abs(c[1] - 180) < 6 and abs(c[2] - 180) < 6, c
    c = cells(np.sin(3 * np.radians(lon - 180.0 + 1e-6)), lon, 180.0)
    assert c[1] < 70 and c[2] < 70, c
    x = np.sin(np.radians(lon - 180.0 + 1e-6))
    x[40] = -0.05  # a weak reversal inside the eastern cell
    assert abs(cells(x, lon, 180.0)[1] - 180) < 6
    x = np.sin(np.radians(lon - 180.0 + 1e-6))
    x[34] = -0.05  # and one close to the rising air
    assert abs(cells(x, lon, 180.0)[1] - 180) < 6
    x[33:37] = -0.3  # a strong one ends it
    assert extent(x, 32, +1, 5.625)[0] < 10
    assert cells(np.ones(64), lon, 180.0) is None

    class Fake:  # item 5's words on made-up years
        block = 365.0

        def __init__(self, ice, ts, rest=0.0):
            self.years, self.data, self.rest, self.grid = list(range(len(ice))), {"sic": ice, "ts": ts}, rest, self

        def map(self, y, name):
            return self.data[name][y]

        def mean(self, x):
            return x

        def per_year(self, f, n=None):
            return np.array([f(y) for y in (self.years if n is None else self.years[-n:])])

        def balance(self, n):
            return self.rest, 0.0, 0.0, 0.0, 0.0

    flat = [280.0] * 12
    assert freeze_state(Fake([0.5] + [0.995] * 5, flat))[0] == "frozen"
    assert freeze_state(Fake([0.995] * 4 + [0.98] + [0.995] * 4, flat))[0] == "neither"
    assert freeze_state(Fake([0.2] * 10, flat))[0] == "neither" and freeze_state(Fake([0.2] * 12, flat))[0] == "open"
    assert freeze_state(Fake([0.2] * 12, flat, 0.5))[0] == "neither" and freeze_state(Fake([0.95] * 12, flat))[0] == "neither"
    assert freeze_state(Fake([0.2] * 12, [280 - 0.05 * i for i in range(12)]))[0] == "neither"
    lat = np.degrees(np.arcsin(np.linspace(-0.97, 0.97, 32)))
    u = np.ones((len(LEVELS), 32, 64)) * np.cos(np.radians(lon - 90))[None, None, :]
    psi = walker(u, lat, 1.0e6, 10.0)
    assert abs(psi[-1].max() / (math.pi * 1e6 * 1e5 / 10.0) - 1) < 0.01, psi[-1].max()
    assert abs(belt(on_levels(u[:, :, :1].mean(axis=2) * 0 + 7.0, None, 200, 300), lat, np.ones(32), 0, 60) - 7) < 1e-12
    # item 4's limits: the speed binds the intermediate planet alone, the equator row the intermediate and the fast one
    assert set(LIMITS) == set(ITEM4) and [n for n in ITEM4 if LIMITS[n][1] is not None] == ["i4_3000k"] and LIMITS["i4_3000k"][1] == 59
    assert [n for n in ITEM4 if LIMITS[n][0] is not None] == ["i4_3000k", "i4_2600k"] and LIMITS["i4_2600k"][0] == 0
    assert set(NO_LIMIT) == {n for n in ITEM4 if LIMITS[n][1] is None}
    # item 4's rows: the right layer, belt and weight, and the three answers of a step
    p = np.array(LEVELS, float)
    ones = np.ones((len(LEVELS), 32, 64))
    a, b = judged(ones * p[:, None, None], lat, np.ones(32))
    assert abs(a - 175) < 1e-9 and abs(b - 250) < 1e-9, (a, b)
    a, b = judged(ones * (abs(lat) <= 10)[None, :, None], lat, np.ones(32))
    assert a == 1 and abs(b - (abs(lat) <= 10).sum() / (abs(lat) <= 60).sum()) < 1e-12
    assert judged(-ones, lat, np.ones(32)) == (-1.0, -1.0)
    assert step((3, 1, 0), (14, 1, 0))[2] is False and step((14, 1, 0), (15, 1, 0.3))[2] is True
    assert step((3, 0, 0.0), (4, 0, -0.2))[2] is True
    half = np.linspace(0, 1, 11)
    v = np.arange(10.0)[:, None] * np.ones((1, 32))
    assert abs(layer(v, half, 0.2, 0.4)[0] - 2.5) < 1e-12


def main():
    planet_gate.argv()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["item4", "item5", "item6", "stop", "old", "test"])
    ap.add_argument("path", nargs="?")
    ap.add_argument("--wind-released", default="", metavar="NAMES")
    a = ap.parse_args()
    self_test()
    released = tuple(x for x in a.wind_released.split(",") if x)
    if a.what == "test":
        print("self-test passed")
        return 0
    if not a.path:
        ap.error("a folder is needed")
    p = pathlib.Path(a.path)
    if a.what == "stop":
        word, _, why = freeze_state(Run(p))
        print(f"{word}: {why}")
        return 10 if word != "neither" else 0
    if a.what == "old":
        for part in p.resolve().parts:
            if held(part.removesuffix("_t21"), released):
                print(f"{p}: WINDS NOT READ: held until released (question 388)")
                return 1
        meta = json.loads((p / "meta.json").read_text())
        lat, w = np.degrees(np.array(meta["grid"]["lat"], float)), np.array(meta["grid"]["weights"], float)
        m = old_marks(p, meta, lat, w)
        print(f"{p.name}: mark 2 (sigma 0.2-0.3, 60S-60N) {m[0]:.1f} m/s, mark 3 {m[1]:+.1f}, equator {m[2]:.1f}, strongest {m[3]:.1f}")
        return 0
    if a.what == "item4":
        item4(p, released)
    else:
        {"item5": item5, "item6": item6}[a.what](p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
