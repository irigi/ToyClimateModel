#!/usr/bin/env python3
"""Weather input for the column test on drying bare soil (the test lives on branch land-soil-resistance; test D of docs/plans/land-soil-resistance.md,
sections 6, 7 and 10; the rules there were fixed before the test).

    python3 -I tools/bare_soil_forcing.py out/bare-soil OUTDIR

out/bare-soil holds, from USDA-ARS Bushland, Texas (CC0; not committed): bushland/ (water balance), lys/ (lysimeter
climate files YEAR_E.xlsx, YEAR_W.xlsx: reflected sunlight, longwave), wx/ (15-minute weather wYEAR.xlsx) and
events.json of tools/bare_soil_events.py. One text file per lysimeter and year: a line per 15 minutes with
t [K], q [kg/kg], wind [m/s], p [Pa], absorbed sunlight, downward longwave [W/m2], water [kg/m2], day of the year.
events.txt: file, first dry day, number of dry days, wetting, observed ET of the days [mm].

Known fault of the input (found after the test, kept so that its numbers can be made again): the sunlight in w2011.xlsx does not
follow the lysimeters' own (correlation of the daily means 0.14; 1.00 in 2016 and 2019), so the cloud factor of the formula longwave
is wrong in 2011. The absorbed sunlight is the lysimeters' own there. See section 17 of the plan.

Standard library only. No evaporation enters the weather files.
"""
import json
import math
import re
import statistics as st
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FIRST = {"2009E": 23, "2011E": 75, "2016E": 30, "2016W": 29, "2019E": 73, "2019W": 71}  # bare windows
LAT, Z = math.radians(35.2), 1170.0
SIGMA = 5.670374e-8
STEP = 900.0


def sheet(path, number):
    """Rows of a sheet as {column: text}."""
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    for _, e in ET.iterparse(z.open(f"xl/worksheets/sheet{number}.xml")):
        if e.tag == NS + "row":
            r = {}
            for c in e:
                v = c.find(NS + "v")
                if v is not None and v.text is not None:
                    r[re.match("[A-Z]+", c.get("r")).group()] = ss[int(v.text)] if c.get("t") == "s" else v.text
            e.clear()
            if r:
                yield r


def table(path, number, day_col, want):
    """{name: {slot: value}}; slot = 15-minute interval of the year, by its end. `want`: name -> test on the
    header; the first column that fits is taken."""
    it = sheet(path, number)
    head = {k: " ".join(v.split()) for k, v in next(it).items()}
    day = next(k for k, v in head.items() if v.lower().startswith(day_col))
    col = {n: next((k for k, v in head.items() if f(v)), None) for n, f in want.items()}
    out = {n: {} for n in want}
    for r in it:
        try:
            s = round((float(r[day]) - 1.0) * 96) - 1
        except (KeyError, ValueError):
            continue
        for n, k in col.items():
            try:
                x = float(r[k])
            except (KeyError, ValueError):
                continue
            if math.isfinite(x):
                out[n][s] = x
    return out


def e_sat(tc):
    return 0.6108 * math.exp(17.27 * tc / (tc + 237.3))  # kPa, FAO-56 eq. 11


def extraterrestrial(j):
    """R_a [MJ m-2 day-1], FAO-56 eqs. 21, 23-25."""
    dr = 1 + 0.033 * math.cos(2 * math.pi * j / 365)
    d = 0.409 * math.sin(2 * math.pi * j / 365 - 1.39)
    w = math.acos(-math.tan(LAT) * math.tan(d))
    return 24 * 60 / math.pi * 0.0820 * dr * (w * math.sin(LAT) * math.sin(d) + math.cos(LAT) * math.cos(d) * math.sin(w))


def fill(x, a, b, name, notes):
    """Gaps up to 8 steps linear; longer ones from the same time of the nearest earlier (else later) day. Returns
    the slots of the long gaps."""
    long, s = set(), a
    while s < b:
        if s in x:
            s += 1
            continue
        e = s
        while e < b and e not in x:
            e += 1
        if e - s <= 8 and s - 1 in x and e in x:
            for k in range(s, e):
                x[k] = x[s - 1] + (x[e] - x[s - 1]) * (k - s + 1) / (e - s + 1)
        else:
            long |= set(range(s, e))
        s = e
    for k in sorted(long):
        d = next(n for n in range(1, 366) if (k - 96 * n in x) or (k + 96 * n in x and k + 96 * n not in long))
        x[k] = x.get(k - 96 * d, x.get(k + 96 * d))
    if long:
        notes.append(f"{name}: {len(long)} steps in long gaps")
    return long


def main():
    root, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    ev = json.loads((root / "events.json").read_text())
    runs = {}
    for e in ev:
        runs.setdefault((e["file"][:4], e["site"]), []).append(e)
    lys, wx, albedo = {}, {}, []
    for y in sorted({y for y, _ in runs}):
        w = table(root / f"wx/w{y}.xlsx", 3, "decimal day", {
            "rs": lambda v: v.startswith("Solar"), "rh": lambda v: v.startswith("RH"), "t": lambda v: v.startswith("Air temp"),
            "u": lambda v: v.startswith("Wind speed"), "p": lambda v: v.startswith("Air press"), "rain": lambda v: v.startswith("Average precip")})
        w["p"] = {k: v for k, v in w["p"].items() if 70 < v < 100}
        wx[y] = w
        for side in "EW":
            f = root / f"lys/{y}_{side}.xlsx"
            if not f.exists():
                continue
            for site in ("N" + side, "S" + side):
                t = table(f, 5, "decimal doy", {
                    "rs": lambda v: v.startswith(site) and re.search(r"Rs in", v), "rr": lambda v: v.startswith(site) and re.search(r"Rs reflected", v, re.I),
                    "lw": lambda v: v.startswith(site) and re.search(r"down", v, re.I) and re.search(r"ong", v)})
                t["lw"] = {k: v for k, v in t["lw"].items() if 100 < v < 600}
                lys[y, site] = t
    # daily albedo of the measured bare days
    last = {k: max(e["day"] + e["n"] for e in v) for k, v in runs.items()}
    for (y, site), v in runs.items():
        t = lys[y, site]
        for d in range(FIRST[y + site[1]], last[y, site]):
            k = [s for s in range((d - 1) * 96, d * 96) if s in t["rs"] and s in t["rr"]]
            if len(k) == 96 and sum(t["rs"][s] for s in k) > 96 * 50:
                albedo.append(sum(t["rr"][s] for s in k) / sum(t["rs"][s] for s in k))
    alb = st.median(albedo)
    print(f"albedo of the bare soil: median {alb:.3f} of {len(albedo)} measured days, range {min(albedo):.3f}-{max(albedo):.3f}")
    lines, bias = [], []
    for (y, site), evs in sorted(runs.items()):
        a, b = (FIRST[y + site[1]] - 1) * 96, (last[y, site] - 1) * 96
        w, t, notes = {k: dict(v) for k, v in wx[y].items()}, lys[y, site], []
        gaps = set()
        for k in ("rs", "rh", "t", "u", "p"):
            gaps |= fill(w[k], a, b, k, notes)
        stem = next((root / "bushland").glob(f"{y}_{'' if y == '2016' else site[1] + '_'}*.xlsx"))
        wb = table(stem, 5, "decimal doy", {"p": lambda v: v.startswith(site + " precip"), "i": lambda v: v.startswith(site + " irrig")})
        out, nlw, nrr, nw = [], 0, 0, 0
        for s in range(a, b):
            d = s // 96 + 1
            day = range((d - 1) * 96, d * 96)
            if s == a or s % 96 == 0:
                ea = st.mean(w["rh"][k] / 100 * e_sat(w["t"][k]) for k in day)
                ra = extraterrestrial(d) * 1e6 / 86400
                clear = min(1.0, max(0.0, st.mean(max(w["rs"][k], 0) for k in day) / ((0.75 + 2e-5 * Z) * ra)))
            tk = w["t"][s] + 273.15
            formula = SIGMA * tk**4 * (1 - (0.34 - 0.14 * math.sqrt(ea)) * (1.35 * clear - 0.35))
            other = [lys[q]["lw"][s] for q in lys if q[0] == y and s in lys[q]["lw"]]
            lw = t["lw"].get(s) or (st.mean(other) if other else None)
            if lw is not None:
                nlw += 1
                bias.append((y, formula - lw))
            if s in t["rs"] and s in t["rr"]:
                nrr += 1
                sw = t["rs"][s] - t["rr"][s]
            else:
                sw = w["rs"][s] * (1 - alb)
            if s in wb["p"]:
                water = wb["p"][s] + wb["i"].get(s, 0.0)
            else:
                nw += 1
                water = w["rain"].get(s, 0.0) + wb["i"].get(s, 0.0)
            e = w["rh"][s] / 100 * e_sat(w["t"][s])
            p = w["p"][s]
            q = 0.622 * e / (p - 0.378 * e)
            out.append(f"{tk:.3f} {q:.6e} {max(w['u'][s], 0):.3f} {p * 1000:.0f} {max(sw, 0):.2f} {lw if lw is not None else formula:.2f} {max(water, 0):.5f} {d}")
        name = f"{y}_{site}.txt"
        (dst / name).write_text("\n".join(out) + "\n")
        n = b - a
        print(f"{name}: {n // 96} days, longwave measured {nlw / n:.0%}, reflected sun measured {nrr / n:.0%}, water from the weather file {nw / n:.0%}; "
              f"water {sum(float(x.split()[6]) for x in out):.0f} mm; {'; '.join(notes) or 'no long gap'}")
        for e in evs:
            bad = [d for d in range(e["day"], e["day"] + e["n"]) if gaps & set(range((d - 1) * 96, d * 96))]
            if bad:
                print(f"  event of day {e['day']}: DROPPED, long gap on day {bad}")
                continue
            lines.append(f"{name} {e['day']} {e['n']} {e['wet']:.2f} " + " ".join(f"{x:.4f}" for x in e["et"]))
    (dst / "events.txt").write_text("\n".join(lines) + "\n")
    for lab, x in [("all", [v for _, v in bias])] + [(y, [v for q, v in bias if q == y]) for y in sorted({y for y, _ in bias})]:
        print(f"FAO-56 longwave against the measured, {lab}: bias {st.mean(x):+.1f}, rms {math.sqrt(st.mean([v * v for v in x])):.1f} W/m2, {len(x)} values (not corrected)")
    print(f"{len(lines)} events")


if __name__ == "__main__":
    main()
