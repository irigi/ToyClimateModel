#!/usr/bin/env python3
"""Records beside the verdict of the rain-evaporation pair (ordered on 2026-12-22 while the run was going, before any result): no
rule, no limit, nothing here enters tools/rain_evap_pair.py.

    python tools/rain_evap_records.py RUN

1. Rain by latitude band and kind, scored years of RUN against the control year: means over every step. Did the tropical rain belt
   move? Latitude of the zonal-mean maximum between 30S and 30N (parabola through the largest row and its neighbours) and the
   area-weighted centroid of the rain between 20S and 20N. "Moved" = outside the range of the same number over the control and the
   saved years of the same settings (two- and three-year means and one year, 6-hourly).
2. The rain rows of the P5 scorecard (tools/scorecard.py, thresholds unchanged) for both.
3. Added on 2026-12-23, AFTER the result, because the monsoon row of 2 has only a lower limit: its number (JJA - DJF, 10-25N, 70-90E)
   by year and kind, beside GPCP and the saved years.
"""
import json
import pathlib
import sys

import water_budget as wb  # first: it limits the threads
import numpy as np

import rain_evap_pair as pair
import scorecard

EDGES = (0, 15, 30, 60, 90)
ROWS = ("global-mean precipitation", "zonal-mean precipitation", "tropical peak", "subtropical minima", "annual precipitation map",
        "monsoon", "G ≤ 2.0")


def bands(lat):
    """[(name, rows)] from north to south; every row in exactly one."""
    north = [(f"{a}-{b}N", (lat > a) & (lat <= b)) for a, b in zip(EDGES, EDGES[1:])][::-1]
    return north + [(f"{a}-{b}S", (lat < -a) & (lat >= -b)) for a, b in zip(EDGES, EDGES[1:])]


def belt(z, lat, w):
    """(latitude of the maximum, centroid) of the zonal mean rain z; w: row weights."""
    i = np.where(abs(lat) < 30)[0]
    k = i[z[i].argmax()]
    a, b, c = z[k - 1], z[k], z[k + 1]
    x = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c < 0 else 0.0
    j = abs(lat) < 20
    return float(lat[k] + x * (lat[k + 1] - lat[k - 1]) / 2), float((lat * z * w)[j].sum() / (z * w)[j].sum())


def kinds(run):
    """Zonal means [mm/day], every step."""
    b, sec, tot = wb.Budget(pathlib.Path(run)), 0.0, 0.0
    names = b.h["diag"]
    for _, s, get in b.each():
        sec, tot = sec + s, tot + s * get("heat_diag").mean(-1)
    z = {n: tot[names.index(n)] / sec * 86400 if n in names else np.zeros(64) for n in ("precip_ls", "precip_conv", "precip_evap")}
    return {"ground": sum(z.values()), "large-scale formed": z["precip_ls"], "convective": z["precip_conv"], "evaporated": -z["precip_evap"]}


def monsoon(p, lat, lon, w):
    """JJA - DJF mean over the scorecard's monsoon box of the monthly maps p (12, lat, lon)."""
    m = scorecard.in_box(lat, lon, (10, 25, 70, 90))
    return float(((p[5:8].mean(0) - p[[11, 0, 1]].mean(0)) * w)[m].sum() / w[m].sum())


def monsoon_years(run, lat, lon, w):
    """[{kind: mm/day}] of each year of the budgets, every step."""
    b, out = wb.Budget(pathlib.Path(run)), []
    names = b.h["diag"]
    kind = [n for n in ("precip_ls", "precip_conv", "precip_evap") if n in names]
    months = [(m, {n: get("heat_diag")[names.index(n)] * 86400 for n in kind}) for m, _, get in b.each()]
    for i in range(0, len(months), 12):
        y = dict(months[i:i + 12])
        if sorted(y) != list(range(12)):
            raise SystemExit("the budgets do not hold whole years")
        d = {n: monsoon(np.array([y[m][n] for m in range(12)]), lat, lon, w) for n in kind}
        out.append({"ground": sum(d.values())} | d)
    return out


def p5(run):
    run = pathlib.Path(run)
    scorecard.ROOT, save, np.save = wb.DATA, np.save, lambda *a, **k: None  # the suite would write into the run's folder
    try:
        meta, c, info, diag = scorecard.load(run)
        m = scorecard.world_metrics(run, meta, c, info, diag)
        rows = scorecard.earth_amip(run, meta, c, info, diag, m)
    finally:
        np.save = save
    r = m["earth_amip"]
    v = {ROWS[0]: f"{r['global_precip_mm_day']:.3f} mm/day", ROWS[1]: f"{r['zonal_precip_corr']:.3f}",
         ROWS[2]: f"{r['tropical_peak']['mm_day']:.2f} mm/day at {r['tropical_peak']['lat']:.1f}",
         ROWS[3]: f"{r['subtropical_min_NH_mm_day']:.2f} north, {r['subtropical_min_SH_mm_day']:.2f} south mm/day",
         ROWS[4]: f"{r['precip_map_corr']:.3f}", ROWS[5]: f"{r['monsoon_jja_minus_djf_mm_day']:.2f} mm/day", ROWS[6]: f"{m['storm_index_G']:.2f}"}
    return {n: (bool(ok), v[k]) for n, ok in rows for k in ROWS if n.startswith(k)}


def main():
    run = sys.argv[1]
    lat, lon, w2 = wb.grid()
    w = w2[:, 0]
    t, k = kinds(run), kinds(pair.CONTROL)
    out = {"bands": {}, "belt": {}, "p5": {}}
    print("RAIN BY LATITUDE [mm/day], every step, test (control): at the ground | large-scale formed | convective | evaporated on the way")
    for n, r in bands(lat) + [("globe", abs(lat) <= 90)]:
        f = lambda z: float((z * w)[r].sum() / w[r].sum())  # noqa: E731
        d = out["bands"][n] = {x: (f(t[x]), f(k[x])) for x in t}
        print(f"  {n}: " + " | ".join(f"{a:.2f} ({b:.2f})" for a, b in d.values()))
    q = wb.DATA / "out/q56"
    z = {n: np.load(q / r / "climatology/mean_precip.npy").astype(float).mean(-1) * 86400
         for n, r in (("saved years 2-3", "t42_cand_x81"), ("saved years 2-6", "t42_gate_x81"), ("saved year 7", "gate_view"))}
    ref = {"control": belt(k["ground"], lat, w)} | {n: belt(x, lat, w) for n, x in z.items()}
    mine = belt(t["ground"], lat, w)
    print("\nTROPICAL RAIN BELT: latitude of the maximum, centroid 20S-20N\n  test: " + f"{mine[0]:+.2f}, {mine[1]:+.2f}")
    for n, x in ref.items():
        print(f"  {n}: {x[0]:+.2f}, {x[1]:+.2f}")
    for i, n in enumerate(("maximum", "centroid")):
        x = [r[i] for r in ref.values()]
        print(f"  {n}: {'moved' if not min(x) <= mine[i] <= max(x) else 'not moved'} by this measure (range {min(x):+.2f} to {max(x):+.2f}; "
              f"test - control {mine[i] - ref['control'][i]:+.2f} degrees)")
    out["belt"] = {"test": mine} | ref
    a, b = p5(run), p5(pair.CONTROL)
    print("\nP5 RAIN ROWS, test | control")
    for n in a:
        print(f"  {n}: {'pass' if a[n][0] else 'FAIL'} {a[n][1]} | {'pass' if b[n][0] else 'FAIL'} {b[n][1]}")
    out["p5"] = {"test": a, "control": b}
    obs = np.load(wb.DATA / "reference/derived/t42/pr.npy").astype(float)
    out["monsoon"] = {"test": monsoon_years(run, lat, lon, w2), "control": monsoon_years(pair.CONTROL, lat, lon, w2), "GPCP": monsoon(obs, lat, lon, w2)}
    for n, r in (("saved years 2-3", "t42_cand_x81"), ("saved years 2-6", "t42_gate_x81"), ("saved year 7", "gate_view")):
        out["monsoon"][n] = monsoon(np.load(q / r / "climatology/monthly_precip.npy").astype(float) * 86400, lat, lon, w2)
    print("\nMONSOON ROW'S NUMBER [mm/day] (added after the result)")
    for n, x in out["monsoon"].items():
        print(f"  {n}: " + ("; ".join(", ".join(f"{k} {v:.2f}" for k, v in y.items()) for y in x) if isinstance(x, list) else f"{x:.2f}"))
    out["zonal"] = {"lat": lat.tolist(), "test": {n: x.tolist() for n, x in t.items()}, "control": {n: x.tolist() for n, x in k.items()}}
    wb.dump(out, "pair_records.json")


if __name__ == "__main__":
    main()
