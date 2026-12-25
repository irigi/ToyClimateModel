#!/usr/bin/env python3
"""ADDITION MADE AFTER THE START of the information year (coordinator, 2026-12-25; docs/plans/lw-info-year.md): layers colder than 150 K,
the lower end of the 54-term form's stated range. Changes no frozen row, range or prediction.

    OMP_NUM_THREADS=1 .venv/bin/python tools/lw_info_cold.py RUN CONTROL

Counts from the snapshots (every 5 days: cells between them are missed; the run's log warns once only), for the discarded year and the year read
apart. Offline: every column of the year(s) with a layer below 150 K, clouds as saved, once as it is and once with those layers held at 150 K."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ladder_sheet as ls  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402
import lw_info_predict as lp  # noqa: E402

LIMIT = 150.0
GW = np.polynomial.legendre.leggauss(64)[1] / 2
W = np.repeat(GW[:, None] / 128, 128, 1)  # share of the globe's area of each cell (symmetric, so the row order does not matter)
load = lambda run, n, s: np.load(run / f"fields/{n}_{s:06d}.npy").astype(float)  # noqa: E731


def day_kind(day):
    """[lat] -1 polar night, 1 polar day, 0 neither, from the sun's declination (orbit taken as a circle)."""
    dec = np.degrees(np.arcsin(np.sin(np.radians(23.44)) * np.sin(np.radians(280 + day / ls.YEAR * 360))))
    return np.where(np.abs(ls.LAT - dec) >= 90, -1, np.where(np.abs(ls.LAT + dec) >= 90, 1, 0))


def coldest(x, day, sig):
    """(value, sigma, latitude, day) of the coldest place of [level, lat] or [level, lat, lon]."""
    i = np.unravel_index(x.argmin(), x.shape)
    return x[i], sig[i[0]], ls.LAT[i[1]], day


tell = lambda v: "%.1f K (sigma %.4f, latitude %+.0f, day %.0f)" % v  # noqa: E731


def main(run, control):
    run, control = pathlib.Path(run), pathlib.Path(control)
    sig = np.array(json.loads((run / "meta.json").read_text())["sigma"])
    h = lp.halves(sig)
    steps = sorted(int(f.stem.split("_")[1]) for f in (run / "fields").glob("t_[0-9]*.npy"))
    start = np.floor(steps[0] / 96 / ls.YEAR + 1e-6) * ls.YEAR
    print("## Layers below 150 K (addition made after the start; no frozen row, range or prediction is changed)\n")
    print("Snapshots every 5 days can miss cells; the log warns once only.\n")
    for y, name in enumerate(("year 7, discarded", "year 8, the year read")):
        ss = [s for s in steps if start + y * ls.YEAR < s / 96 <= start + (y + 1) * ls.YEAR + 1e-6]
        if not ss:
            continue
        cell, zonal, base, hit, area, mass, cols, lats, levels, night, day = [], [], [], [], [], [], [], [], set(), 0, 0
        for s in ss:
            t = load(run, "t", s)
            cell.append(coldest(t, s / 96, sig)), zonal.append(coldest(t.mean(-1), s / 96, sig))
            base.append(coldest(load(control, "t", s), s / 96, sig))
            cold = t < LIMIT
            area.append((cold.any(0) * W).sum()), mass.append((cold * np.diff(h)[:, None, None] * W).sum())
            if cold.any():
                kind = day_kind(s / 96)
                hit.append((s / 96, int(cold.sum()))), levels.update(np.where(cold.any((1, 2)))[0].tolist()), lats.extend(ls.LAT[np.where(cold)[1]])
                night, day = night + int(cold[:, kind == -1].sum()), day + int(cold[:, kind == 1].sum())
                cols += [(s, j, i) for j, i in zip(*np.where(cold.any(0)))]
        print(f"### {name}: {len(ss)} snapshots\n")
        print(f"- coldest cell {tell(min(cell))}; step 1 {tell(min(base))}")
        print(f"- coldest zonal mean {tell(min(zonal))}. Predicted from columns, zonal mean of the coldest month tried: 168 K, single days some 10 K colder")
        print("- coldest cell of each snapshot, day: K at latitude: " + ", ".join("%.0f: %.0f at %+.0f" % (v[3], v[0], v[2]) for v in cell[::3]))
        if not hit:
            print("- no cell below 150 K in any snapshot\n")
            continue
        n, z = [x for x in lats if x > 0], [x for x in lats if x < 0]
        print(f"- {len(hit)} snapshots with cells below 150 K (day: cells): " + ", ".join("%.0f: %d" % x for x in hit))
        print(f"- {sum(x[1] for x in hit)} cells in all, {day} of them in the polar day and {night} in the polar night; sigma " + ", ".join("%.4f" % sig[k] for k in sorted(levels)) + "; latitudes " + " and ".join(f"{min(x):+.0f} to {max(x):+.0f}" for x in (z, n) if x))
        print(f"- share of the globe's area: largest {100 * max(area):.2f} %, mean of the snapshots {100 * np.mean(area):.3f} %; of the air's mass: largest {100 * max(mass):.5f} %, mean {100 * np.mean(mass):.6f} %")
        offline(run, sig, h, len(ss), cols)


def columns(run, h, cols):
    out, olr = [], []
    f, at = None, None
    for s, j, i in cols:
        if s != at:
            f, at = {n: load(run, n, s) for n in ("t", "q", "ps", "ts", "cl", "cldwp", "olr")}, s
        t, ice = f["t"][:, j, i], np.clip((273.15 - f["t"][:, j, i]) / 20, 0, 1)
        cloud = np.stack([f["cl"][:, j, i], f["cldwp"][:, j, i] * (1 - ice), f["cldwp"][:, j, i] * ice])
        out.append(lp.column(h * f["ps"][j, i], t, f["q"][:, j, i], f["ts"][j, i], cloud)), olr.append(f["olr"][j, i])
    return out, np.array(olr)


def offline(run, sig, h, n, cols):
    a, saved = columns(run, h, cols)
    b = [c | dict(t=np.maximum(c["t"], LIMIT).tolist()) for c in a]
    ph, cold, w = np.array([c["p_half"] for c in a]), np.array([c["t"] for c in a]) < LIMIT, np.array([W[j, i] for _, j, i in cols])
    A, B = lp.radiate(a, lp.NEW), lp.radiate(b, lp.NEW)
    ca, d = lp.cooling(A, ph), B[:, 0, 0] - A[:, 0, 0]
    dc = (lp.cooling(B, ph) - ca)[cold]
    print(f"- offline, these {len(cols)} columns (outgoing longwave offline less saved {np.average(A[:, 0, 0] - saved, weights=w):+.2f} W m-2): with the cold layers held at 150 K their outgoing longwave changes by {np.average(d, weights=w):+.4f} W m-2 (largest {np.abs(d).max():.4f}); mean over the globe and the snapshots {(d * w).sum() / n:+.1e} W m-2")
    print(f"- the cold layers' own cooling is {ca[cold].mean():+.3f} K/day and changes by {dc.mean():+.3f} K/day on average (largest {np.abs(dc).max():.3f})")
    print("  *This shows how much the temperature below 150 K itself matters to the fluxes; it is no check of the strengths held at 150 K.*\n")


def selftest():
    assert abs(ls.LAT[0] - 87.86) < 0.01 and abs(W.sum() - 1) < 1e-12, "row 0 is north"
    for d, north in ((172, 1), (355, -1)):
        k = day_kind(6 * ls.YEAR + d)
        assert k[0] == north and k[-1] == -north and k[32] == 0
    x = np.full((26, 64, 128), 200.0)
    x[3, 5, 7] = 140
    assert coldest(x, 9.0, np.arange(26.0))[:2] == (140, 3) and coldest(x, 9.0, np.arange(26.0))[2] == ls.LAT[5]
    print("selftest: as expected")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else main(*sys.argv[1:])
