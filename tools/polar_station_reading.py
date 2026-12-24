#!/usr/bin/env python3
"""Summit (Greenland) and South Pole in the dark hours: a model run beside measurements of 2011-2013. The comparison was fixed before any
measured mean was computed (docs/plans/snow-smooth-option.md, section 4a). Read-only, offline; no data are committed.

    .venv/bin/python -I tools/polar_station_reading.py SEB.cdf GML_DIR RUN [RUN_AFTER]

SEB.cdf: "Surface energy budget at Summit, Greenland", doi:10.18739/A2Z37J (CC BY 4.0).
GML_DIR: met/spo_YYYY.txt = https://gml.noaa.gov/aftp/data/meteorology/in-situ/spo/met_spo_insitu_1_obop_hour_YYYY.txt and
         rad/spoYYDDD.dat = https://gml.noaa.gov/aftp/data/radiation/baseline/spo/YYYY/ (one-minute files, SURFRAD columns).
RUN: a run folder with hourly stations (stations/stations.json); RUN_AFTER: the same with the option on, read against RUN.

Dark: zenith >= 90 degrees (measured), sunlight at the top = 0 (model). A month of a year counts with at least 40 % of its dark hours; the months
are weighted by the model's dark hours. Range: smallest to largest of the single years. A month missing in one year takes the
mean of that month in the other years, so that a gap does not pose as weather; a month no year has is left out, in the model too. Heat is positive when the ground draws it from the air.
"""
import argparse
import calendar
import json
import pathlib

import numpy as np

YEARS, ENOUGH, SB, EMISSIVITY = (2011, 2012, 2013), 0.4, 5.670374419e-8, 0.985
ROWS = ("heat", "heat, eddy alone", "heat, formula alone", "skin", "2 m", "skin - 2 m", "wind", "longwave down")
MAIN = ("heat", "skin - 2 m", "wind", "longwave down")


def zenith(year, day, hour, lat, lon):
    """Solar zenith angle [degrees] (declination and equation of time after Spencer 1971; good to about 0.1 degree)."""
    g = 2 * np.pi * (day - 1 + hour / 24) / (366 if calendar.isleap(year) else 365)
    dec = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
           - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    eot = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    h = np.radians(15 * (hour - 12) + lon + eot / 4)
    p = np.radians(lat)
    return np.degrees(np.arccos(np.clip(np.sin(p) * np.sin(dec) + np.cos(p) * np.cos(dec) * np.cos(h), -1, 1)))


def dark_hours(year, lat, lon):
    """Hours with the sun at or below the horizon in each month."""
    n = 366 if calendar.isleap(year) else 365
    d, h = np.meshgrid(np.arange(1, n + 1), np.arange(24) + 0.5, indexing="ij")
    month = np.repeat(np.arange(12), [calendar.monthrange(year, m)[1] for m in range(1, 13)])
    return np.array([(zenith(year, d, h, lat, lon) >= 90)[month == m].sum() for m in range(12)], float)


def summit(path):
    import netCDF4

    d = netCDF4.Dataset(path)

    def get(k):
        x = np.ma.filled(d[k][:].astype(float), np.nan)
        return np.where(np.abs(x + 999) < 1, np.nan, x)

    eddy, formula = get("sh_cv"), get("sh_bulk")
    skin, air = get("Tsurf") + 273.15, get("temp2m") + 273.15
    formula = np.where(np.isfinite(skin), formula, np.nan)  # without a skin temperature the file holds values of 1000 W m-2 and more
    x = {"heat": -np.where(np.isfinite(eddy), eddy, formula), "heat, eddy alone": -eddy, "heat, formula alone": -formula,
         "skin": skin, "2 m": air, "skin - 2 m": skin - air, "wind": get("wind_speed"), "longwave down": get("lwdn")}
    return get("yyyy"), get("mm") - 1, get("zenith") >= 90, 0.5, x, (float(d["lat"][...]), float(d["lon"][...]))


def south_pole(folder):
    folder = pathlib.Path(folder)
    at = {}
    for y in YEARS:
        for line in (folder / f"met/spo_{y}.txt").read_text().splitlines():
            c = line.split()
            wind, air = float(c[6]), float(c[9])
            at[y, int(c[2]), int(c[3]), int(c[4])] = [wind if wind >= 0 else np.nan, air + 273.15 if air > -99 else np.nan]
    rad = {}
    for f in sorted((folder / "rad").glob("spo?????.dat")):
        r = np.array([[float(v) for v in line.split()] for line in f.read_text().splitlines()[2:]])
        down, up = (np.where((r[:, i + 1] == 0) & (r[:, i] > 0), r[:, i], np.nan) for i in (16, 22))
        both = np.isfinite(down) & np.isfinite(up)
        for h in range(24):
            s = both & (r[:, 4] == h)
            if s.sum() >= 30:
                rad[int(r[0, 0]), int(r[0, 2]), int(r[0, 3]), h] = [down[s].mean(), up[s].mean()]
    keys = sorted(set(at) | set(rad))
    v = np.array([at.get(k, [np.nan] * 2) + rad.get(k, [np.nan] * 2) for k in keys])
    y, m, day, h = np.array(keys).T
    doy = np.array([sum(calendar.monthrange(a, i)[1] for i in range(1, b)) + c for a, b, c in zip(y, m, day)])
    dark = np.concatenate([zenith(k, doy[y == k], h[y == k] + 0.5, -89.98, -24.8) for k in YEARS]) >= 90
    wind, air, down, up = v.T
    skin = ((up - (1 - EMISSIVITY) * down) / (EMISSIVITY * SB)) ** 0.25
    none = np.full(y.size, np.nan)
    x = {"heat": up - down, "heat, eddy alone": none, "heat, formula alone": none, "skin": skin, "2 m": air, "skin - 2 m": skin - air,
         "wind": wind, "longwave down": down}
    return y, m - 1, dark, 1.0, x, (-89.98, -24.8)


def weighted(monthly, w):
    """Mean over the months that count, and the share of the weight they carry."""
    ok = np.isfinite(monthly) & (w > 0)
    return (float((monthly[ok] * w[ok]).sum() / w[ok].sum()), float(w[ok].sum() / w.sum())) if ok.any() else (np.nan, 0.0)


def measured(data, w):
    """{row: (mean, smallest, largest, single years, smallest share of the dark covered, months that count)} with the model's month weights w."""
    y, m, dark, step, x, (lat, lon) = data
    full = {k: dark_hours(k, lat, lon) for k in YEARS}
    out = {}
    for row, v in x.items():
        month = np.full((len(YEARS), 12), np.nan)
        for i, k in enumerate(YEARS):
            for j in range(12):
                s = (y == k) & (m == j) & dark & np.isfinite(v)
                if full[k][j] > 0 and s.sum() * step >= ENOUGH * full[k][j]:
                    month[i, j] = v[s].mean()
        with np.errstate(all="ignore"):
            count = np.isfinite(month).sum(0)
            mean = np.where(count > 0, np.nansum(month, 0) / np.maximum(count, 1), np.nan)
        some = np.isfinite(month).any(1)
        single = np.array([weighted(np.where(np.isfinite(x), x, mean), w)[0] if s else np.nan for x, s in zip(month, some)])
        got = np.isfinite(single)
        out[row] = (weighted(mean, w)[0], *((single[got].min(), single[got].max()) if got.any() else (np.nan, np.nan)), single, min(weighted(x, w)[1] for x in month), np.isfinite(mean))
    return out


def model(run, name):
    """Dark means by month, over the window of its climatology, of a run at a station and its dark hours by month (time: seconds since the start of the model's calendar)."""
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    st = json.loads((run / "stations/stations.json").read_text())["stations"]
    j = [s["name"] for s in st].index(name)
    get = lambda k: np.load(run / f"stations/{k}.npy", mmap_mode="r")[:, j].astype(float)
    t = np.load(run / "stations/time.npy").astype(float)
    month = np.minimum((t / float(meta["calendar"]["year"]) % 1.0 * 12).astype(int), 11)
    dark = (get("rsdt") <= 0) & (t > float(meta["config"]["climatology"]["start"]))  # the window of the run's climatology only
    x = {"heat": -get("shf"), "skin": get("ts"), "2 m": get("tas"), "wind": get("sfcwind"), "longwave down": get("rlds")}
    x["skin - 2 m"] = x["skin"] - x["2 m"]
    n = np.bincount(month[dark], minlength=12).astype(float)
    return {k: np.bincount(month[dark], v[dark], 12) / np.maximum(n, 1) for k, v in x.items()}, n


def wind_check(value, low, high):
    if not np.isfinite([value, low, high]).all():
        return "no measurement"
    if value < 0.75 * low:
        return "too low"
    return "too high" if value > 1.25 * high else "within the limits"


def verdict(before, after, mean, low, high):
    """Toward, away, or not to be told apart (section 4a)."""
    if not np.isfinite([before, after, mean, low, high]).all():
        return "no measurement"
    inside = low <= before <= high and low <= after <= high
    if abs(after - before) < high - low or inside:
        return "not to be told apart"
    return "toward" if abs(after - mean) < abs(before - mean) else "away"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("seb")
    p.add_argument("gml")
    p.add_argument("run")
    p.add_argument("after", nargs="?")
    a = p.parse_args()
    for name, data in (("summit", summit(a.seb)), ("south_pole", south_pole(a.gml))):
        old, w = model(a.run, name)
        new = model(a.after, name)[0] if a.after else None
        ref = measured(data, w)
        print(f"\n{name}: dark hours of the model by month " + " ".join(f"{x:.0f}" for x in w))
        over = lambda x, row: weighted(np.where(ref[row][5], x[row], np.nan), w)[0]
        wind = over(old, "wind")
        check = wind_check(wind, *ref["wind"][1:3])
        print(f"  wind check, model {wind:.2f} m/s against {ref['wind'][1]:.2f} to {ref['wind'][2]:.2f}: {check}" + ("" if check == "within the limits" else "; the heat here gives no verdict on the roughness"))
        for row in ROWS:
            mean, low, high, single, share, _ = ref[row]
            text = f"  {row:20s} measured {mean:7.2f} ({low:.2f} to {high:.2f}; years " + " ".join(f"{x:.2f}" for x in single) + f"; dark covered >= {share:.2f})"
            if row in old:
                text += f"; model {over(old, row):7.2f}"
                if new:
                    text += f" -> {over(new, row):7.2f}"
                    if row in MAIN:
                        stop = row == "heat" and check != "within the limits"
                        text += ": no verdict (wind)" if stop else f": {verdict(over(old, row), over(new, row), mean, low, high)}"
            print(text)


if __name__ == "__main__":
    main()
