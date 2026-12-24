#!/usr/bin/env python3
"""First dry day of the Bushland events: reference evaporation (FAO-56 eq. 6), measured net radiation, albedo and
evaporation by the quarter hour. For the diagnosis in docs/plans/land-soil-resistance.md, section 14.

    python3 -I tools/bare_soil_day1.py out/bare-soil out/bare-soil/forcing

Writes day1.txt: per event a line "file day ETo", then 96 lines "net radiation or nan, ET" of the day.
"""
import importlib.util
import math
import statistics as st
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("forcing", Path(__file__).resolve().parent / "bare_soil_forcing.py")
bf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bf)


def main():
    root, fdir = Path(sys.argv[1]), Path(sys.argv[2])
    out, alb, rows, cache, both = [], [], [], {}, []
    for line in (fdir / "events.txt").read_text().splitlines():
        f = line.split()
        y, site = f[0][:4], f[0][5:7]
        day = int(f[1])
        if y not in cache:
            cache[y] = bf.table(root / f"wx/w{y}.xlsx", 3, "decimal day", {
                "rs": lambda v: v.startswith("Solar"), "rh": lambda v: v.startswith("RH"), "t": lambda v: v.startswith("Air temp"),
                "u": lambda v: v.startswith("Wind speed"), "p": lambda v: v.startswith("Air press")})
        if (y, site) not in cache:
            t = bf.table(root / f"lys/{y}_{site[1]}.xlsx", 5, "decimal doy", {
                "rs": lambda v: v.startswith(site) and "Rs in" in v, "rr": lambda v: v.startswith(site) and "rs refl" in v.lower(),
                "rn": lambda v: v.startswith(site) and "Rn in W" in v})
            stem = next((root / "bushland").glob(f"{y}_{'' if y == '2016' else site[1] + '_'}*.xlsx"))
            t.update(bf.table(stem, 5, "decimal doy", {"et": lambda v: v.startswith(site + " ET"), "p": lambda v: v.startswith(site + " precip"),
                                                       "i": lambda v: v.startswith(site + " irrig")}))
            cache[y, site] = t
        w, t = cache[y], cache[y, site]
        k = range((day - 1) * 96, day * 96)
        g = lambda n: [w[n][s] for s in k if s in w[n]]
        tx, tn, u, p = max(g("t")), min(g("t")), st.mean(g("u")), st.mean(g("p"))
        ea = st.mean(w["rh"][s] / 100 * bf.e_sat(w["t"][s]) for s in k if s in w["rh"] and s in w["t"])
        tm = (tx + tn) / 2
        d = 4098 * bf.e_sat(tm) / (tm + 237.3) ** 2
        gam = 0.665e-3 * p
        vpd = (bf.e_sat(tx) + bf.e_sat(tn)) / 2 - ea

        def reference(rs):
            """ET_o for the day's sunlight [MJ m-2]"""
            rso = (0.75 + 2e-5 * bf.Z) * bf.extraterrestrial(day)
            rnl = 4.903e-9 * ((tx + 273.16) ** 4 + (tn + 273.16) ** 4) / 2 * (0.34 - 0.14 * math.sqrt(ea)) * (1.35 * min(rs / rso, 1) - 0.35)
            return (0.408 * d * (0.77 * rs - rnl) + gam * 900 / (tm + 273) * u * vpd) / (d + gam * (1 + 0.34 * u))

        sun = st.mean(max(x, 0) for x in g("rs"))
        eto = reference(sun * 0.0864)
        # the sunlight of the weather file of 2011 does not belong to this site's days: beside it the lysimeter's own
        own = [t["rs"][s] for s in k if s in t["rs"]]
        own = st.mean(max(x, 0) for x in own) if len(own) == 96 else None
        eto2 = eto if own is None else reference(own * 0.0864)
        both.append((y, day, float(f[4]), eto, eto2))
        a = [s for s in k if s in t["rs"] and s in t["rr"]]
        if len(a) == 96 and sum(t["rs"][s] for s in a) > 96 * 50:
            alb.append(sum(t["rr"][s] for s in a) / sum(t["rs"][s] for s in a))
        water = sum(t["p"].get(s, 0) + t["i"].get(s, 0) for s in k)
        nr = [t["rn"].get(s, math.nan) for s in k]
        n = sum(not math.isnan(x) for x in nr)
        rows.append(f"{f[0][:7]} day {day:3}: ET_o {eto:5.2f}, with the lysimeter's sunlight {eto2:5.2f} (sun {sun:.0f}, " + ("none" if own is None else f"{own:.0f}") + f" W/m2), lysimeter {float(f[4]):5.2f}, water on the day {water:.2f} mm, wind {u:.1f} m/s, "
                    f"{tn:.0f}..{tx:.0f} C, net radiation measured {n}/96" + (f", mean {st.mean(x for x in nr if x == x):.0f} W/m2" if n else ""))
        out.append(f"{f[0]} {day} {eto:.4f}")
        out += [f"{x:.2f} {t['et'].get(s, math.nan):.5f}" for x, s in zip(nr, k)]
    (fdir / "day1.txt").write_text("\n".join(out) + "\n")
    print("\n".join(rows))
    groups = []
    for r in sorted(both):
        if groups and groups[-1][0][0] == r[0] and r[1] - groups[-1][0][1] <= 1:
            groups[-1].append(r)
        else:
            groups.append([r])
    for lab, gs in (("all", groups), ("without 2011", [g for g in groups if g[0][0] != "2011"])):
        o, a, b = (st.mean(st.mean(r[i] for r in g) for g in gs) for i in (2, 3, 4))
        print(f"{lab}, {len(gs)} wettings: lysimeter {o:.2f}, 1.2 ET_o {1.2 * a:.2f}, with the lysimeter's sunlight {1.2 * b:.2f} mm: {o / 1.2 / a:.2f}, {o / 1.2 / b:.2f}")
    print(f"albedo of the measured first days: median {st.median(alb):.3f}, range {min(alb):.3f}-{max(alb):.3f}, {len(alb)} days")


if __name__ == "__main__":
    main()
