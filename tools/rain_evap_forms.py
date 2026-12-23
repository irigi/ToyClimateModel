#!/usr/bin/env python3
"""Records beside the verdict on the second form of the evaporation of falling rain: control, first and second form side by side
(ordered in docs/progress.md, entries "2026-12-23 (10)" and "(12)"). No rule, no limit; the verdict is tools/rain_evap_general.py score.

    python tools/rain_evap_forms.py          writes out/water_budget/forms_records.json and docs/figures/P7/rain_evap_forms_koppen.png

Runs are only read. Means over the scored years 8 and 9 (first and second form) and over year 7 (control).
"""
import math

import rain_evap_pair as pair  # first: it limits the threads
import water_budget as wb
import numpy as np

import rain_evap_climate as clim
import rain_evap_records as rec
import scorecard

RUNS = {"control": (pair.CONTROL, [7]), "first": (wb.ROOT / "out/q142/years", [8, 9]), "second": (wb.ROOT / "out/q146/years", [8, 9])}
EXPECTED = {"first": "pair_offline.json", "second": "general_offline.json"}
KIND = ("precip_ls", "precip_conv", "precip_evap")


def off(rain, gpcp):
    """|ln(rain / GPCP)|: 0 is the observed rain, the same number for half and for twice of it."""
    return abs(math.log(rain / gpcp))


def by_year(run):
    """[year][kind] maps [mm/yr], every step."""
    b, months = wb.Budget(run), []
    names = b.h["diag"]
    for _, s, get in b.each():
        d = get("heat_diag")
        months.append((s, {k: d[names.index(k)] * wb.YEAR if k in names else np.zeros(d.shape[1:]) for k in KIND}))
    out = []
    for i in range(0, len(months), 12):
        sec = sum(s for s, _ in months[i:i + 12])
        out.append({k: sum(s * d[k] for s, d in months[i:i + 12]) / sec for k in KIND})
    return out


def main():
    lat, lon, w, obs, land, reg = wb.observed()
    reg = reg | {"globe": np.ones_like(land, bool)}
    res = {n: pair.measure(*x)["regions"] for n, x in RUNS.items()}
    year = {n: by_year(x[0]) for n, x in RUNS.items()}
    out = {"regions": {}}
    print("RAIN, 6-hourly means as in the verdict [mm/yr]: control, first, second | GPCP | |ln(rain/GPCP)| | single years first; second")
    for r, m in reg.items():
        g, v = res["control"][r]["gpcp"], [res[n][r]["rain"] for n in RUNS]
        y = {n: [pair.cm(sum(d.values()), m, w) for d in year[n]] for n in RUNS}
        o = [off(x, g) for x in v]
        out["regions"][r] = {"rain": v, "gpcp": g, "ln": o, "years": y}
        worse = " ".join(t for t, k in (("worse than control", 0), ("worse than first", 1)) if o[2] > o[k])
        print(f"  {r}: " + ", ".join(f"{x:.0f}" for x in v) + f" | {g:.0f} | " + ", ".join(f"{x:.2f}" for x in o) + " | "
              + "; ".join("/".join(f"{x:.0f}" for x in y[n]) for n in ("first", "second")) + f" | {worse}")
    print("\nKIND [mm/yr], control, first, second: formed large-scale | large-scale at the ground | convective | share of formed lost, expected")
    import json
    exp = {n: json.loads((wb.OUT / f).read_text()) for n, f in EXPECTED.items()}
    for r in reg:
        x = [res[n][r] for n in RUNS]
        loss = [a["evaporated"] / a["large-scale formed"] for a in x]
        e = [exp[n][r]["loss"] if r in exp[n] else float("nan") for n in EXPECTED]
        out["regions"][r] |= {"loss": loss, "expected": e, "convective": [a["convective"] for a in x]}
        f = lambda k: ", ".join(f"{k(a):.0f}" for a in x)  # noqa: E731
        print(f"  {r}: {f(lambda a: a['large-scale formed'])} | {f(lambda a: a['large-scale formed'] - a['evaporated'])} | {f(lambda a: a['convective'])} | "
              f"{loss[1]:.2f} ({e[0]:.2f}), {loss[2]:.2f} ({e[1]:.2f})")
    row = w[:, 0]
    z = {n: rec.kinds(x[0]) for n, x in RUNS.items()}
    gp = obs.sum(0).mean(-1) / 365.25
    print("\nBY LATITUDE [mm/day] at the ground (convective): control, first, second | GPCP")
    for n, b in rec.bands(lat):
        f = lambda a: float((a * row)[b].sum() / row[b].sum())  # noqa: E731
        print(f"  {n}: " + ", ".join(f"{f(q['ground']):.2f} ({f(q['convective']):.2f})" for q in z.values()) + f" | {f(gp):.2f}")
    print("belt (maximum, centroid): " + "; ".join(f"{n} {rec.belt(q['ground'], lat, row)[0]:+.2f}, {rec.belt(q['ground'], lat, row)[1]:+.2f}" for n, q in z.items()))
    pr = np.load(wb.DATA / "reference/derived/t42/pr.npy").astype(float)
    box = scorecard.in_box(lat, lon, (10, 25, 70, 90))
    south = scorecard.in_box(lat, lon, (0, 30, 60, 112))
    mean = lambda a, m: float((a * w)[m].sum() / w[m].sum())  # noqa: E731
    jja, djf = (lambda a: a[5:8].mean(0)), (lambda a: a[[11, 0, 1]].mean(0))
    print("\nINDIA 10-25N 70-90E: JJA, DJF, JJA - DJF [mm/day] | South Asia 0-30N 60-112E JJA")
    maps = {n: np.load(x[0] / "climatology/monthly_precip.npy").astype(float) * 86400 for n, x in RUNS.items()} | {"GPCP": pr}
    for n, p in maps.items():
        v = [mean(jja(p), box), mean(djf(p), box), mean(jja(p) - djf(p), box), mean(jja(p), south)]
        out.setdefault("india", {})[n] = v
        print(f"  {n}: " + ", ".join(f"{x:.2f}" for x in v[:3]) + f" | {v[3]:.2f}")
    for n in RUNS:
        y = rec.monsoon_years(RUNS[n][0], lat, lon, w)
        print(f"  {n}, JJA - DJF by year and kind: " + "; ".join(", ".join(f"{k} {v:.1f}" for k, v in d.items()) for d in y))
    p5 = {n: rec.p5(x[0]) for n, x in RUNS.items()}
    print("\nP5 RAIN ROWS, control | first | second")
    for k in p5["control"]:
        print(f"  {k}: " + " | ".join(f"{'pass' if q[k][0] else 'FAIL'} {q[k][1]}" for q in p5.values()))
    out["p5"] = p5
    ref = wb.DATA / "reference/derived/t42"
    beck, ld = np.load(ref / "koppen_beck.npy").astype(int), np.load(ref / "land.npy").astype(float)
    cells = (ld >= .5) & (beck > 0)
    wa = w / w.sum() * 4 * np.pi * 6.371**2 * ld * cells
    month = lambda r: tuple(np.load(r / f"climatology/monthly_{q}.npy").astype(float) for q in ("tas", "precip"))  # noqa: E731
    sets = {"second 8-9": month(RUNS["second"][0]), "first 8-9": month(RUNS["first"][0]), "none 2-3": month(clim.CAND), "none 2-6": month(clim.GATE),
            "second 8": clim.hourly_year(RUNS["second"][0], 8), "second 9": clim.hourly_year(RUNS["second"][0], 9),
            "first 8": clim.hourly_year(RUNS["first"][0], 8), "first 9": clim.hourly_year(RUNS["first"][0], 9),
            "control 7": clim.hourly_year(RUNS["control"][0], 7), "view 7": clim.hourly_year(clim.VIEW, 7)}
    c = {n: clim.classes(*x) for n, x in sets.items()} | {"Beck": beck}
    print(f"\nCLASSES (Beck et al. 2018), {wa.sum():.1f} million km2: BW, BS [Mkm2] | observed BW found | model BW right | BW wrong [Mkm2] | main | all 30")
    for n, x in c.items():
        d = out.setdefault("koppen", {})[n] = clim.compare(x, beck, wa)
        print(f"  {n}: {d['BW']:.1f}, {d['BS']:.1f} | {d['BW found']:.2f} | {d['BW right']:.2f} | {d['BW wrong']:.1f} | {d['main']:.3f} | {d['all 30']:.3f}")
    print("  BW share by region: second 8-9, first 8-9, none 2-3, none 2-6, control 7, Beck")
    for name, *b in wb.BOXES:
        m = scorecard.in_box(lat, lon, (b[0], b[1], b[2] % 360, b[3] % 360)) & cells
        s = [float((wa * m * np.char.startswith(clim.NAMES[c[n]], "BW")).sum() / wa[m].sum()) for n in ("second 8-9", "first 8-9", "none 2-3", "none 2-6", "control 7", "Beck")]
        print(f"    {name}: " + ", ".join(f"{x:.2f}" for x in s))
    wb.dump(out, "forms_records.json")
    clim.figure({"Second form (drops), mean of years 8-9": c["second 8-9"], "First form (CAM 3.0), mean of years 8-9": c["first 8-9"],
                 "Without, mean of years 2-3": c["none 2-3"], "Observed (Beck et al. 2018)": beck}, cells, lat, lon, wb.ROOT / "docs/figures/P7/rain_evap_forms_koppen.png")


if __name__ == "__main__":
    main()
