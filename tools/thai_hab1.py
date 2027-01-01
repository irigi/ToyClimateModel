#!/usr/bin/env python3
"""THAI Hab 1: reads a run by the rule in docs/plans/planet-item-rules.md, section "Hab 1".

  .venv/bin/python tools/thai_hab1.py RUN [--blocks 10] [--info]

Blocks of 366 days (60 orbits) at the end of the run. The five rows of SPEC.md section 9 P7 item 3 are means over all blocks
from the saved snapshots (every 6 days); their 95 % error comes from the spread of the block means (Student t, widened
for lag-1 correlation). Then the settling numbers. --info prints no word for the case, only the numbers and each row's place.
"""
import argparse
import json
import math
import pathlib

import numpy as np
import planet_gate

BLOCK = 366.0  # days: 60 orbits of 6.1 d
LF = 3.34e5  # J/kg, latent heat of fusion (surface/mod.rs)
RHO_ICE = 917.0  # kg/m3
# SPEC.md P-2 range of the four models (tools/thai_hab1_reference.py; albedo from Sergeev Table 4)
ROWS = [("global T_s [K]", "ts_g", 224.6, 252.6), ("day-side T_s [K]", "ts_d", 257.6, 270.0),
        ("night-side T_s [K]", "ts_n", 191.6, 235.1), ("cloud cover", "clt_g", 0.028, 1.017),
        ("planetary albedo", "alb_p", 0.19, 0.31)]
EXTRA = [("day-side cloud cover", "clt_d"), ("night-side cloud cover", "clt_n"), ("reflected / incoming light", "alb_e"),
         ("net sunlight - outgoing heat [W/m2]", "toa"), ("open ocean, share of the planet", "open")]
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201,
        12: 2.179, 14: 2.145, 19: 2.093, 29: 2.045}


def t975(df):
    return T975[max(k for k in T975 if k <= df)]


def day_weight(lon_deg, sub_deg):
    """Share of each longitude cell within 90 degrees of the substellar longitude (a point on the terminator: half)."""
    d = np.abs((np.asarray(lon_deg) - sub_deg + 180.0) % 360.0 - 180.0)
    half = 180.0 / len(lon_deg)
    return np.clip((90.0 + half - d) / (2 * half), 0.0, 1.0)


class Grid:
    def __init__(self, meta):
        g = meta["grid"]
        self.w = np.array(g["weights"], float)[:, None]
        self.lon = np.degrees(np.array(g["lon"], float)) if "lon" in g else None
        n = g.get("nlon") or len(g["lon"])
        if self.lon is None:
            self.lon = 360.0 * np.arange(n) / n
        orb = meta["config"]["orbit"]
        self.day = day_weight(self.lon, orb["substellar_lon"])[None, :]

    def mean(self, f, side=None):
        f = np.asarray(f, float)
        wl = np.ones_like(self.day) if side is None else self.day if side == "day" else 1.0 - self.day
        ww = self.w * wl
        return float((f * ww).sum() / ww.sum())

    def paper_albedo(self, asr, rsdt):
        """Sergeev et al. (2022) Table 4 as their tool computes it: the area mean of each lit point's own albedo."""
        lit = np.asarray(rsdt) > 0
        a = np.where(lit, 1.0 - np.asarray(asr, float) / np.where(lit, rsdt, 1.0), 0.0)
        ww = self.w * lit
        return float((a * ww).sum() / ww.sum())


def widen(e):
    """Factor on a standard error for the lag-1 correlation of the residuals e (never below 1)."""
    if len(e) < 3 or not (e @ e) > 1e-20:
        return 1.0
    r = min(max(float((e[1:] @ e[:-1]) / (e @ e)), 0.0), 0.9)
    return math.sqrt((1 + r) / (1 - r))


def summary(x):
    """Mean, 95 % half-width, slope per block and its 95 % half-width of a series of block means."""
    x = np.asarray(x, float)
    n = len(x)
    e = x - x.mean()
    half = t975(n - 1) * x.std(ddof=1) / math.sqrt(n) * widen(e)
    k = np.arange(n) - (n - 1) / 2
    slope = float(k @ x / (k @ k))
    res = e - slope * k
    se = math.sqrt(float(res @ res) / (n - 2) / float(k @ k)) if n > 2 else math.inf
    return x.mean(), half, slope, t975(max(n - 2, 1)) * se * widen(res)


def place(m, h, lo, hi, shift=0.0):
    """inside / outside / undecided: undecided when an edge lies within the error (or, for shift > 0, within the
    warming that heat from growing ice may have caused: the settled planet is at most `shift` colder)."""
    a, b = m - h - shift, m + h
    if a >= lo and b <= hi:
        return "inside"
    if b < lo or a > hi:
        return "outside"
    return "undecided"


def self_test():
    assert abs(day_weight(np.arange(64) * 5.625, 180.0).sum() - 32.0) < 1e-9
    m, h, s, _ = summary([1.0, 2.0, 3.0, 4.0])
    assert abs(m - 2.5) < 1e-12 and abs(s - 1.0) < 1e-12 and h > 0
    assert place(5, 1, 0, 10) == "inside" and place(9.5, 1, 0, 10) == "undecided" and place(12, 1, 0, 10) == "outside"
    assert place(1.5, 1, 0, 10, 1) == "undecided" and place(-2, 1, 0, 10) == "outside"


def main():
    planet_gate.argv()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--blocks", type=int, default=10)
    ap.add_argument("--info", action="store_true")
    a = ap.parse_args()
    if a.blocks < 3:
        raise SystemExit("--blocks: at least 3")
    self_test()
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    g = Grid(meta)
    dt = float(meta["config"]["dt"])
    steps = sorted(int(p.stem.split("_")[-1]) for p in (run / "fields").glob("ts_*.npy"))
    day = {s: s * dt / 86400.0 for s in steps}
    end = day[steps[-1]]
    if end + 1e-6 < a.blocks * BLOCK + 1.0:
        raise SystemExit(f"run ends on day {end:.0f}: too short for {a.blocks} blocks of {BLOCK:.0f} days")

    def load(name, s):
        f = np.load(run / "fields" / f"{name}_{s:06d}.npy")
        f = f.reshape(f.shape[-2:])
        if not np.isfinite(f).all():
            raise SystemExit(f"{name} at step {s}: not finite")
        return f

    series = {k: [] for k in ("ts_g", "ts_d", "ts_n", "clt_g", "clt_d", "clt_n", "alb_p", "alb_e", "toa", "open")}
    edges = [end - (a.blocks - i) * BLOCK for i in range(a.blocks + 1)]
    counts = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        ss = [s for s in steps if lo + 1e-6 < day[s] <= hi + 1e-6]
        counts.append(len(ss))
        if len(ss) < 12:
            raise SystemExit(f"block {lo:.0f}-{hi:.0f}: only {len(ss)} snapshots; at least 12 are needed")
        f = {n: np.mean([load(n, s) for s in ss], axis=0) for n in ("ts", "clt", "asr", "olr", "rsdt", "sic")}
        for key, side in (("g", None), ("d", "day"), ("n", "night")):
            series[f"ts_{key}"].append(g.mean(f["ts"], side))
            series[f"clt_{key}"].append(g.mean(f["clt"], side))
        series["alb_p"].append(g.paper_albedo(f["asr"], f["rsdt"]))
        series["alb_e"].append(1.0 - g.mean(f["asr"]) / g.mean(f["rsdt"]))
        series["toa"].append(g.mean(f["asr"]) - g.mean(f["olr"]))
        series["open"].append(1.0 - g.mean(f["sic"]))

    # settling: daily rows for the temperature trend and the balance, ice thickness for the heat of freezing
    d = np.genfromtxt(run / "diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"] / 86400.0
    area = 4 * math.pi * float(meta["planet"]["radius"]) ** 2
    tb = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (t > lo + 1e-6) & (t <= hi + 1e-6)
        if m.sum() < 12:
            raise SystemExit("diagnostics.csv: fewer than 12 rows in a block; set diagnostics_every")
        tb.append(d["ts"][m].mean())
    _, _, slope, eslope = summary(tb)
    k = 365.25 / BLOCK
    i0, i1 = int(np.argmin(abs(t - edges[0]))), len(t) - 1
    sec = (t[i1] - t[i0]) * 86400.0

    def rate(name):
        return (d[name][i1] - d[name][i0]) / area / sec

    toa, cap = rate("cum_toa_net"), rate("cum_ice_cap")
    air = rate("energy") + rate("latent_energy")
    s0 = min(steps, key=lambda s: abs(day[s] - edges[0]))
    grow = RHO_ICE * LF * (g.mean(load("sit", steps[-1])) - g.mean(load("sit", s0))) / ((day[steps[-1]] - day[s0]) * 86400.0)
    closure = toa + rate("cum_qflux") + cap - air - rate("surface_energy")
    snow = LF * rate("surface_water")  # on a planet without land the stored water is the snow on the sea ice
    ice = grow + snow + cap
    rest = toa + ice

    print(f"{run}: {end:.0f} days, {a.blocks} blocks of {BLOCK:.0f} d ({min(counts)} to {max(counts)} snapshots each)")
    print(f"settling  trend of T_s {slope * k:+.4f} +/- {eslope * k:.4f} K/yr (limit 0.02)")
    print(f"          net flux at the top {toa:+.3f} W/m2, not accounted for {closure:+.4f}; 9.5.2 asks for a difference below 0.3")
    print(f"          heat from growing ice {grow:+.3f}, snow on it {snow:+.3f}, thrown away above the caps {cap:+.3f}; top flux plus these {rest:+.3f}")
    literal = abs(slope * k) < 0.02 and abs(toa - closure) <= 0.3
    # SPEC.md 9.5.2 as amended on 28 Dec 2026 (question 366): heat that only goes into ice counts, the trend's error does not
    decided = abs(slope * k) < 0.02 and abs(rest - closure) <= 0.3
    cap_note = f", with ice removed at {cap:.2f} W/m2" if cap > 0.3 else ""
    trend_ok = abs(slope * k) + eslope * k < 0.02
    own = trend_ok and abs(rest) <= 0.3
    print(f"          settled by the DECIDED rule (9.5.2 as amended 28 Dec 2026): {'yes' if decided else 'no'}"
          f"{'' if abs(slope * k) < 0.02 else ' (trend)'}{'' if abs(rest - closure) <= 0.3 else ' (balance)'}")
    print(f"          for the record: 9.5.2 before that, without the ice: {'yes' if literal else 'no'}; withdrawn own check: "
          f"{'yes' if own else 'no'}{'' if trend_ok else ' (the trend cannot be shown to be below the limit)'}")
    shift = max(ice, 0.0) / 1.0  # K, at a weak 1 W/m2/K: the most the heat of the ice can have warmed the planet (guess)
    print(f"{'row':28} {'mean':>8} {'+/-':>7} {'range':>18}  place" )
    words = []
    for label, key, lo, hi in ROWS:
        m, h, _, _ = summary(series[key])
        w = place(m, h, lo, hi, shift if key.startswith("ts") else 0.0)
        words.append(w)
        print(f"{label:28} {m:8.3f} {h:7.3f} {lo:8.3f} to {hi:7.3f}  {w} (nearest edge {min(m - lo, hi - m):+.3f})")
    for label, key in EXTRA:
        m, h, _, _ = summary(series[key])
        print(f"{label:38} {m:8.3f} {h:7.3f}  printed, not judged")
    if a.info:
        print("INFORMATION RUN: no verdict")
    elif a.blocks != 10:
        print("Hab 1: no word, the rule asks for ten blocks")
    elif not decided:
        print(f"Hab 1: UNDECIDED (not settled{cap_note})")
    else:
        print("Hab 1:", "NOT MET" if "outside" in words else "UNDECIDED" if "undecided" in words else "MET", "at T21" + cap_note)


if __name__ == "__main__":
    main()
