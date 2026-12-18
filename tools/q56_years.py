"""Per-year pseudo-runs for the noise rule of the Earth retuning (docs/tuning.md, "Earth retuning with both shortwave
keys: the rule", section 7.3: J and the row count also for years 2 and 3 separately).

A run keeps one climatology for its whole window (years 2 to the last). This tool writes, for a run and a set of model years, a
pseudo-run folder that the scoring tools (`tools/p5_score.py`, `tools/energy_diag.py`) read as a run:
  - `fields/`: links to the 5-day snapshots of those years only (the scores that read snapshots after the climatology
    start, e.g. the winter low cloud and the liquid water path, then see only those years);
  - `climatology/`: the run's own files, except the mean and monthly maps of every field that is also saved as a
    5-day snapshot, which are replaced by the mean of those years' snapshots (instantaneous, every 5 days at one time
    of day, against the run's 6-hourly means). The other maps (e.g. rh_low, huss, evap, the zonal statistics behind the
    Hadley cells) stay the two-year means: those terms do not change between the pseudo-years;
  - `diagnostics.csv`: the rows of those years only; `meta.json`, `run_health.json`, `restart/` as the run's.
The same construction for all scored years together ("yall"; years 2 to the last whole year of the run's length) measures the error of the snapshot substitution against the
run's real score. These are estimates for the noise rule, not the score of the run.

Measured on the checkpoint-2 runs (`out/q53/t42_default`, `t42_base_both`): the substitution is biased (5-day
instantaneous snapshots at one time of day): y23 against the real score, SW CRE −53.7 against −48.7 W m⁻², J 22.22
against 17.79 (default), 29.38 against 23.55 (baseline); row counts lose the map correlation, the diurnal range and G.
So only the **difference** between the years is used: J(year) ≈ J(run) + J_snap(year) − J_snap(yall) (default: 18.14 /
17.47; baseline: 24.06 / 23.06), and no per-year row count is claimed. `diagnostics.csv` is written at the same 5-day
cadence (73 rows a year, instantaneous), so global energy per year is biased the same way (baseline net TOA −5.00 from it
against −6.14 from the climatology); per-year globals are likewise given as the climatology value plus the year's
difference in `diagnostics.csv`.

    .venv/bin/python -I tools/q56_years.py out/q56/t42_base_new --out out/q56/years
"""
import argparse
import csv
import json
import pathlib
import shutil

import numpy as np


def build(run, out, years, tag):
    meta = json.loads((run / "meta.json").read_text())
    dt = float(meta["config"]["dt"])
    year = float(meta["calendar"]["year"])
    dst = out / f"{run.name}_{tag}"
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "fields").mkdir(parents=True)
    (dst / "climatology").mkdir()
    for f in ("meta.json", "run_health.json"):
        if (run / f).exists():
            shutil.copy(run / f, dst / f)
    if (run / "restart").exists():
        (dst / "restart").symlink_to((run / "restart").resolve())
    inyear = lambda t: int(t // year) + 1 in years  # noqa: E731  (model year 1 = [0, year))
    snaps = {}
    for f in sorted((run / "fields").glob("*_*.npy")):
        name, st = f.stem.rsplit("_", 1)
        if not st.isdigit():
            continue
        t = int(st) * dt
        if inyear(t):
            (dst / "fields" / f.name).symlink_to(f.resolve())
            snaps.setdefault(name, []).append((t, f))
    replaced = []
    for f in (run / "climatology").iterdir():
        name = f.name
        target = dst / "climatology" / name
        var = None
        for kind in ("mean_", "monthly_"):
            if name.startswith(kind) and name.endswith(".npy"):
                var = (kind, name[len(kind):-4])
        if var and var[1] in snaps:
            kind, v = var
            arr = [(t, np.load(p).astype(np.float64)) for t, p in snaps[v]]
            if kind == "mean_":
                np.save(target, np.mean([a for _, a in arr], axis=0).astype(np.float32))
            else:
                old = np.load(f)
                mon = np.zeros_like(old, dtype=np.float64)
                for m in range(12):
                    sel = [a for t, a in arr if int((t % year) / (year / 12.0)) == m]
                    mon[m] = np.mean(sel, axis=0) if sel else old[m]
                np.save(target, mon.astype(old.dtype))
            replaced.append(name[:-4])
        else:
            target.symlink_to(f.resolve())
    with open(run / "diagnostics.csv") as fi, open(dst / "diagnostics.csv", "w", newline="") as fo:
        r = csv.reader(fi)
        w = csv.writer(fo)
        head = next(r)
        w.writerow(head)
        it = head.index("time_s")
        for row in r:
            if inyear(float(row[it])):
                w.writerow(row)
    return dst, sorted(replaced)


def windows(run):
    """[(tag, years)]: each scored year (2 to the last whole year of the run's length) and all of them ("yall")."""
    meta = json.loads((run / "meta.json").read_text())
    n = int(round(float(meta["config"]["length"]) / float(meta["calendar"]["year"])))
    if n < 3:
        raise SystemExit(f"{run}: {n} year(s); the noise rule needs at least years 2 and 3")
    return [(f"y{k}", {k}) for k in range(2, n + 1)] + [("yall", set(range(2, n + 1)))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    for run in a.runs:
        for tag, ys in windows(run):
            dst, rep = build(run, a.out, ys, tag)
            print(f"{dst}: {len(list((dst / 'fields').iterdir()))} snapshot files; replaced maps: {' '.join(rep)}")


if __name__ == "__main__":
    main()
