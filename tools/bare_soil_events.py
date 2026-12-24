#!/usr/bin/env python3
"""Drying events of bare soil from the USDA-ARS Bushland (Texas) weighing lysimeters.

Reference of the pass rule in docs/plans/land-soil-resistance.md. Reads the daily water balance
files (CC0; doi:10.15482/USDA.ADC/1526334, .../1528713, .../1528081) and lists the events that the
rule selects. The selection uses rain and irrigation only, never the evaporation. No model.

    python3 -I tools/bare_soil_events.py <folder with the xlsx files> [--json out.json]

Standard library only; the xlsx files are read as zipped XML.
"""
import argparse
import json
import math
import re
import statistics as st
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# Bare windows, day of year [first, last], from the agronomic calendars of the same data sets
# (doi:10.15482/USDA.ADC/1526331, .../1528741, .../1528067). First: the day after the first entry
# of the year that says the LYSIMETER surface itself was tilled, raked or planted. Last: the day
# before emergence (before planting where no emergence is recorded).
WINDOWS = {
    ("1989_Maize", "NE SE"): (76, 126),
    ("1990_Maize", "NE SE"): (12, 137),
    ("1994_Maize", "NE SE"): (106, 123),
    ("1995_W_Soybean", "NW SW"): (111, 149),  # tilled day 39, scales rewired until day 110
    ("2003_E_Soybean", "NE SE"): (140, 147),
    ("2004_E_Soybean", "NE SE"): (134, 139),
    ("2009_E_Sunflower", "NE SE"): (23, 163),
    ("2010_W_Soybean", "NW SW"): (124, 151),
    ("2011_E_Sunflower", "NE SE"): (75, 166),
    ("2013_Maize", "NE SE"): (144, 150),
    ("2013_Maize", "NW SW"): (138, 143),
    ("2016_Maize", "NE SE"): (30, 141),
    ("2016_Maize", "NW SW"): (29, 131),
    ("2018_Maize", "NE SE"): (47, 148),
    ("2018_Maize", "NW SW"): (47, 150),
    ("2019_E_Soybean", "NE SE"): (73, 163),
    ("2019_W_Soybean", "NW SW"): (71, 163),
}
WET_DAY, WET_SUM = 1.0, 10.0  # mm per day, mm per wetting
DRY_DAY, DRY_MIN, DRY_MAX = 0.5, 6, 14  # mm per day, days


def daily(path):
    """{(site, quantity): {day: mm}} of the daily sheet (the third)."""
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = ["".join(t.text or "" for t in si.iter(NS + "t"))
              for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    out, head = {}, None
    for row in ET.fromstring(z.read("xl/worksheets/sheet3.xml")).iter(NS + "row"):
        r = {}
        for c in row:
            v = c.find(NS + "v")
            if v is not None and v.text is not None:
                col = re.match("[A-Z]+", c.get("r")).group()
                r[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
        if head is None:
            head = {k: x.split() for k, x in r.items()}
            continue
        try:
            day = int(float(r["B"]))
        except (KeyError, ValueError):
            continue
        for col, name in head.items():
            if col in "AB":
                continue
            try:
                out.setdefault((name[0], name[1].lower().rstrip(".")), {})[day] = float(r[col])
            except (KeyError, ValueError):
                pass
    return out


def events(d, site, first, last):
    """[(first dry day, n dry days, wetting mm, [ET mm], [dew mm])] of one lysimeter."""
    get = lambda q, k: d.get((site, q), {}).get(k)
    wet = {}
    for k in range(first, last + 1):
        p, i = get("precip", k), get("irrig", k)
        wet[k] = None if p is None else p + (i or 0.0)
    ev, k = [], first
    while k <= last:
        s = 0.0
        while k <= last and wet[k] is not None and wet[k] >= WET_DAY:
            s += wet[k]
            k += 1
        if s >= WET_SUM:
            n = 0
            while (n < DRY_MAX and k + n <= last and wet[k + n] is not None
                   and wet[k + n] < DRY_DAY and get("et", k + n) is not None):
                n += 1
            if n >= DRY_MIN:
                ev.append((k, n, s, [get("et", k + j) for j in range(n)],
                           [get("dew", k + j) or 0.0 for j in range(n)]))
            k += n
        k += s < WET_SUM or k <= last and wet[k] is None
    return ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = []
    for (stem, sites), (first, last) in WINDOWS.items():
        f = next(Path(a.folder).glob(stem + "*.xlsx"))
        d = daily(f)
        by = {s: events(d, s, first, last) for s in sites.split()}
        for s, ev in by.items():
            for k, n, w, et, dew in ev:
                out.append(dict(file=stem, site=s, day=k, n=n, wet=w, et=et, dew=dew))
    print(f"{'file':17}{'site':5}{'day':>4}{'n':>3}{'wet':>7}  ET of the dry days [mm]")
    for e in out:
        print(f"{e['file']:17}{e['site']:5}{e['day']:4}{e['n']:3}{e['wet']:7.1f}  "
              + " ".join(f"{x:4.1f}" for x in e["et"]))
    # one wetting = lysimeter events of one year that start within one day of each other
    groups = []
    for e in sorted(out, key=lambda e: (e["file"][:4], e["day"])):
        g = groups[-1] if groups else None
        if g and g[0]["file"][:4] == e["file"][:4] and e["day"] - g[0]["day"] <= 1:
            g.append(e)
        else:
            groups.append([e])
    pairs = [(x, y) for g in groups for i, x in enumerate(g) for y in g[i + 1:]
             if x["file"] == y["file"] and x["site"][-1] == y["site"][-1] and x["day"] == y["day"]]
    print(f"\n{len(out)} lysimeter events, {len(groups)} wettings, {len(pairs)} twin pairs")
    parts = {"days 1-2": slice(0, 2), "days 1-6": slice(0, 6), "days 5-6": slice(4, 6)}
    for name, part in parts.items():
        r = [2 * (sum(x["et"][part]) - sum(y["et"][part])) / (sum(x["et"][part]) + sum(y["et"][part]))
             for x, y in pairs]
        m = [st.mean(sum(e["et"][part]) for e in g) for g in groups]
        print(f"{name}: mean over wettings {st.mean(m):5.2f} mm, range {min(m):.2f}-{max(m):.2f}; "
              f"one lysimeter against its twin: rms {math.sqrt(st.mean([x * x for x in r]) / 2):.3f}")
    if a.json:
        Path(a.json).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
