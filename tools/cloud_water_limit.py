#!/usr/bin/env python3
"""Read the cloud-water limit E4n on finished T42 Earth runs: docs/plans/cloud-water-limit.md, sections 4, 6 and 8.
Written blind and tested on made-up fields only (tools/test_cloud_water_limit.py).

    .venv/bin/python -I tools/cloud_water_limit.py --run NAME PATH START END [--run ...] [--json out.json]

START and END are the scoring window in days, fixed in writing before the call; they must equal the climatology window
in the run's stored configuration (its start; the run's length) and span whole years. Each run gets its own verdict;
runs are not ranked. The frozen table and masks are recognised by their SHA-256; the script, table and masks must be
committed, and the commit is printed.

Quantities, 30 in all, g m-2, on the 1-degree cells of the frozen table (nearest model cell), weighted by
cos(latitude): L in clear-of-rain sea and in rainy sea and I over all cells of the band, in five regions; plus the
5 % check in the same 15 areas. L = mean(clwvi) x sum(liquid) / sum(liquid + ice) of the area over the snapshots, I
the same with the ice; liquid = cl cldwp (1 - f), f = clamp((273.15 - T) / 20, 0, 1).

Five variants: all snapshots; odd; even; T - 1 K; T + 1 K. Fail: the same region and quantity fails in all five. Pass:
all five pass. Otherwise undecided. If in any area the snapshot total and the clwvi map differ by more than 5 %:
undecided, with the cause. Undecided is not a pass. Bracket ends are inside.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = ROOT / "docs/plans/cloud-water-limit.json"
MASKS = ROOT / "docs/plans/cloud-water-limit-masks.npz"
SHA = {TABLE: "3c431fbd372adbc603a7dad4be00e1ee7c2f84220ae378c57ec874e51e347d13",
       MASKS: "ab27b2190da54513b41b7f5aa4b9fc85bd7dd9aa85290471b6438c0da3062e60"}
REG = {"N ocean 40-60N": (40, 60), "N subtropics 15-40N": (15, 40), "tropics 15S-15N": (-15, 15),
       "S subtropics 15-40S": (-40, -15), "S ocean 40-60S": (-60, -40)}
AREAS = ("clear", "rainy", "band")
VARIANTS = ("all", "odd", "even", "T-1K", "T+1K")
LAT1 = np.arange(-89.5, 90)
W1 = np.cos(np.radians(LAT1))[:, None] * np.ones((1, 360))
DAY, YEAR = 86400.0, 365.25
NARROW, CHECK, MIN_PER_YEAR = 0.15, 0.05, 48


class NoReading(Exception):
    """The procedure stops here; there is no replacement for what is missing."""


def frozen():
    for f, want in SHA.items():
        if hashlib.sha256(f.read_bytes()).hexdigest() != want:
            raise NoReading(f"{f.name} is not the frozen file")
    m = np.load(MASKS)
    return json.loads(TABLE.read_text()), {"clear": m["clear"], "rainy": m["rainy"]}


def commit():
    """Commit of the reading; the script and the frozen files must be committed."""
    files = [str(f.relative_to(ROOT)) for f in (pathlib.Path(__file__).resolve(), TABLE, MASKS)]
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)  # noqa: E731
    if git("ls-files", "--error-unmatch", *files).returncode or git("diff", "--quiet", "HEAD", "--", *files).returncode:
        raise NoReading("the script or the frozen files are not committed as they are")
    return git("rev-parse", "HEAD").stdout.strip()


def seconds(v, bare=1.0):
    if isinstance(v, (int, float)):
        return float(v) * bare
    for suf, f in (("day", DAY), ("min", 60.0), ("h", 3600.0), ("s", 1.0)):
        if v.endswith(suf):
            return float(v[: -len(suf)]) * f
    raise NoReading(f"duration {v!r} not understood")


def nearest(meta):
    """Row and column of the model cell nearest to each 1-degree cell, from the grid's own latitudes and longitudes."""
    lat, lon = (np.degrees(np.asarray(meta["grid"][k], float)) for k in ("lat", "lon"))
    if (len(lat), len(lon)) != (64, 128):
        raise NoReading(f"grid {len(lat)} x {len(lon)}: the frozen table is for T42 (64 x 128)")
    d = np.abs((np.arange(0.5, 360)[:, None] - lon[None, :] + 180) % 360 - 180)
    return np.abs(LAT1[:, None] - lat[None, :]).argmin(1), d.argmin(1)


def areas(masks):
    out = {}
    for r, (lo, hi) in REG.items():
        band = ((LAT1 > lo) & (LAT1 < hi))[:, None] & np.ones((1, 360), bool)
        out.update({(r, "clear"): band & masks["clear"], (r, "rainy"): band & masks["rainy"], (r, "band"): band})
    return out


def read(run, start, end, masks):
    """Area means [g m-2]: the clwvi map, and liquid and ice of every snapshot for T, T - 1 K and T + 1 K."""
    run = pathlib.Path(run)
    need = [run / "meta.json", run / "climatology/mean_clwvi.npy", run / "climatology/sums.json"]
    lost = [str(f.relative_to(run)) for f in need if not f.exists()]
    if lost:
        raise NoReading("missing: " + ", ".join(lost))
    meta = json.loads(need[0].read_text())
    cfg = meta["config"]
    moist = cfg.get("moisture") or {}
    if moist.get("condensable", "water") != "water" or moist.get("phases", "vapour_liquid_ice") != "vapour_liquid_ice":
        raise NoReading("the phase rule is that of water with ice")
    c0, c1 = seconds(cfg["climatology"]["start"]) / DAY, seconds(cfg["length"]) / DAY
    if abs(c0 - start) > 1e-6 or abs(c1 - end) > 1e-6:
        raise NoReading(f"window {start}-{end} days is not the run's own, {c0}-{c1}")
    years = (end - start) / YEAR
    if round(years) < 1 or abs(years - round(years)) * YEAR > 1:
        raise NoReading(f"the window is {years:.3f} years, not whole years")
    s = json.loads(need[2].read_text())
    want = (end - start) * DAY / seconds(cfg["climatology"]["every"])
    if abs(s["start_s"] / DAY - start) > 1e-6 or abs(s["count"] - want) > 1.5:
        raise NoReading(f"the clwvi map holds {s['count']} samples from day {s['start_s'] / DAY}, expected {want:.0f}")
    dt, every = seconds(cfg["dt"]), float(meta["output_interval_s"])
    n0, n1 = int(np.ceil(start * DAY / every - 1e-9)), int(np.floor(end * DAY / every + 1e-9))
    steps = [round(n * every / dt) for n in range(n0, n1 + 1)]
    if len(steps) < MIN_PER_YEAR * round(years):
        raise NoReading(f"{len(steps)} snapshots in {years:.0f} years, at least {MIN_PER_YEAR} a year needed")
    path = lambda v, n: run / "fields" / f"{v}_{n:06d}.npy"  # noqa: E731
    lost = [f"{v}_{n:06d}" for n in steps for v in ("cl", "cldwp", "t") if not path(v, n).exists()]
    if lost:
        raise NoReading(f"{len(lost)} snapshot files missing, the first {lost[0]}")
    jy, jx = nearest(meta)
    ar = areas(masks)
    pick = np.array([(m * W1).ravel() / W1[m].sum() for m in ar.values()])  # area x 1-degree cell
    cell = (jy[:, None] * 128 + jx[None, :]).ravel()
    w = np.array([np.bincount(cell, p, 64 * 128) for p in pick])  # area x model cell; the same mean, computed once
    clwvi = np.load(need[1]).astype(float).ravel() * 1e3
    if clwvi.size != 64 * 128 or not np.isfinite(clwvi).all():
        raise NoReading("mean_clwvi has another shape or holds NaN")
    liq, ice, maps = np.zeros((3, len(steps), len(ar))), np.zeros((3, len(steps), len(ar))), np.zeros(64 * 128)
    for i, n in enumerate(steps):
        c, p, t = (np.load(path(v, n)).astype(float).reshape(-1, 64 * 128) for v in ("cl", "cldwp", "t"))
        q = 1e3 * c * p
        if not (np.isfinite(q).all() and np.isfinite(t).all()):
            raise NoReading(f"snapshot {n} holds NaN")
        for j, d in enumerate((0.0, -1.0, 1.0)):
            f = np.clip((273.15 - (t + d)) / 20.0, 0.0, 1.0)
            liq[j, i], ice[j, i] = w @ (q * (1 - f)).sum(0), w @ (q * f).sum(0)
            if j == 0:
                maps += (q * (1 - f)).sum(0) / len(steps)
    return {"areas": list(ar), "clwvi": w @ clwvi, "liq": liq, "ice": ice, "days": np.array(steps) * dt / DAY,
            "liq_map": maps, "steps": len(steps), "cell": cell}


def values(d):
    """{variant: {(region, area): (L, I)}} and the 5 % check {(region, area): snapshots / map - 1}."""
    n = d["steps"]
    # "odd": 1st, 3rd, ... snapshot of the window
    pick = {"all": (0, slice(None)), "odd": (0, slice(0, n, 2)), "even": (0, slice(1, n, 2)),
            "T-1K": (1, slice(None)), "T+1K": (2, slice(None))}
    out = {}
    for v, (j, s) in pick.items():
        liq, ice = d["liq"][j, s].mean(0), d["ice"][j, s].mean(0)
        tot = np.where(liq + ice > 0, liq + ice, np.nan)  # an area without cloud water has no phase share
        f = np.where(liq + ice > 0, liq / tot, 0.0)
        out[v] = {a: (d["clwvi"][k] * f[k], d["clwvi"][k] * (1 - f[k] if liq[k] + ice[k] > 0 else 0.0))
                  for k, a in enumerate(d["areas"])}
    tot = (d["liq"][0] + d["ice"][0]).mean(0)
    with np.errstate(divide="ignore", invalid="ignore"):
        chk = np.where(d["clwvi"] > 0, tot / d["clwvi"] - 1, np.where(tot > 0, np.inf, 0.0))
    return out, {a: float(chk[k]) for k, a in enumerate(d["areas"])}


def quantity(table, region, area, li):
    """State of one quantity: ("pass" | "fail" | "between", value, low, high)."""
    m = table["limits"][region]
    x = li[1] if area == "band" else li[0]
    lo, hi = {"clear": (m["low"], m["high"]), "rainy": (m["rainy_low"], m["rainy_high"]),
              "band": (m["ice_low"], m["ice_high"])}[area]
    if lo <= x <= hi:
        return "pass", x, lo, hi
    if area == "band" and 0.5 * lo <= x < lo:
        return "between", x, lo, hi  # a cloud without snow could rightly hold this
    return "fail", x, lo, hi


def score(table, region, x):
    m = table["limits"][region]
    return abs(np.log(x / m["centre"])) / np.log(m["factor"]) if x > 0 else np.inf


def judge(table, vals, check):
    """(verdict, rows, reasons). rows: region, area, base value, limits, states of the five variants, note."""
    rows, reasons, fails, narrow = [], [], [], []
    for r in REG:
        for a in AREAS:
            q = {v: quantity(table, r, a, vals[v][(r, a)]) for v in VARIANTS}
            st = [q[v][0] for v in VARIANTS]
            x, lo, hi = q["all"][1:]
            note = ""
            if set(st) == {"fail"}:
                fails.append((r, a))
                c = table[f"{r} | clear"]
                near = lambda y: (1 - NARROW) * min(c["cci"], c["mw"]) <= y <= (1 + NARROW) * max(c["cci"], c["mw"])  # noqa: E731,B023
                if a == "clear" and near(x):
                    narrow.append((r, a))
                note = "FAIL, narrow" if (r, a) in narrow else "FAIL"
            elif set(st) != {"pass"}:
                note = "not settled"
                reasons.append(f"{r}, {a}: " + ", ".join(f"{v} {s}" for v, s in zip(VARIANTS, st)))
            rows.append({"region": r, "area": a, "value": float(x), "low": lo, "high": hi, "states": st, "note": note,
                         "variants": {v: float(q[v][1]) for v in VARIANTS}, "check": check[(r, a)],
                         **({"s": float(score(table, r, x))} if a == "clear" else {})})
    off = [f"5 % check, {r}, {a}: snapshots / map - 1 = {e:+.3f}" for (r, a), e in check.items() if not abs(e) <= CHECK]
    if off:
        return "undecided", rows, off
    if fails:
        return ("fail, narrow" if len(narrow) == len(fails) else "fail"), rows, [f"{r}, {a}" for r, a in fails]
    return ("undecided", rows, reasons) if reasons else ("pass", rows, [])


def information(d, masks):
    """No weight, not to be cited for or against the verdict."""
    out = []
    mon = np.floor((d["days"] % YEAR) / (YEAR / 12)).astype(int) % 12
    ar = areas(masks)
    for r in REG:
        k = d["areas"].index((r, "clear"))
        s = [d["liq"][0, np.isin(mon, m), k].mean() for m in ((11, 0, 1), (2, 3, 4), (5, 6, 7), (8, 9, 10))]
        x = d["liq_map"][d["cell"]].reshape(180, 360)[ar[(r, "clear")]]
        out.append(f"{r:22s} snapshot liquid DJF MAM JJA SON " + " ".join(f"{y:6.1f}" for y in s)
                   + "   cells 10/50/90 % " + " ".join(f"{y:6.1f}" for y in np.percentile(x, (10, 50, 90))))
    return out


def report(name, table, masks, d):
    vals, check = values(d)
    verdict, rows, why = judge(table, vals, check)
    print(f"\n== {name}: {verdict.upper()} ==   ({d['steps']} snapshots; largest s_r "
          f"{max(r['s'] for r in rows if 's' in r):.3f}, limit 1)")
    names = {"clear": "liquid, clear of rain", "rainy": "liquid, rainy sea", "band": "ice, land and sea"}
    for r in rows:
        print(f"{r['region']:22s} {names[r['area']]:22s} {r['value']:7.1f}  in {r['low']:6.1f} - {r['high']:6.1f}  "
              + (f"s {r['s']:.3f}  " if "s" in r else " " * 9) + "/".join(x[0] for x in r["states"])
              + f"  check {100 * r['check']:+5.1f} %  {r['note']}")
    for x in why:
        print("  because:", x)
    print("  states p/f/b = pass, fail, between, in the order " + ", ".join(VARIANTS))
    print("  For information only, not to be cited for or against the verdict:")
    info = information(d, masks)
    for x in info:
        print("   ", x)
    return {"verdict": verdict, "why": why, "rows": rows, "information": info}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", nargs=4, action="append", required=True, metavar=("NAME", "PATH", "START", "END"))
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    try:
        head = commit()
        table, masks = frozen()
    except NoReading as e:
        raise SystemExit(f"no reading: {e}")
    print(f"E4n, commit {head}")
    out = {"commit": head, "runs": {}}
    for name, path, start, end in a.run:
        try:
            out["runs"][name] = report(name, table, masks, read(path, float(start), float(end), masks))
        except NoReading as e:
            print(f"\n== {name}: NO READING == {e}")
            out["runs"][name] = {"verdict": "no reading", "why": [str(e)]}
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
