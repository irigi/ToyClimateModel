"""Join the output of consecutive run segments into one run directory (owner decision on questions 39
and 40, ruling 3; from out/q38/t42/joinclim.py and join10.py, arithmetic unchanged).

A long run made of segments (each continued from the restart of the one before, each writing its own
online climatology) is joined so that tools/scorecard.py and tools/equilibrium.py, unchanged, score
the whole window:

- climatology: the raw f64 sums and sample counts that crates/toyclim-core/src/io/climatology.rs
  writes (`sums_*.npy`, `sums.json`) are added; the means are formed as the model forms them,
  f64 sum / count, with the maps cast to f32 (zonal means stay f64);
- stations: the series are concatenated, each segment from the first time after the last time of
  the segment before;
- diagnostics.csv: the rows are concatenated by step, a row whose step is not after the last kept
  step is dropped (the first row of a continued segment repeats the restart step);
- meta.json is that of the last segment; `fields` is a symbolic link to the last segment's fields.

Read only on the segments. Usage:

    .venv/bin/python -I tools/join_climatology.py <out> <segment_1> <segment_2> [...]

The segments must be given in time order and their climatologies must have the same maps, zonal
fields, sampling interval and months. Test: tools/test_join_climatology.py (two halves of one run
give that run's climatology).
"""
import argparse
import json
import os
import pathlib

import numpy as np


def join_diagnostics(out, runs):
    """Concatenate diagnostics.csv by step; copy the last meta.json. Returns the number of rows."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "meta.json").write_text((runs[-1] / "meta.json").read_text())
    head, rows, last = None, [], -1
    for r in runs:
        lines = (r / "diagnostics.csv").read_text().splitlines()
        if head not in (None, lines[0]):
            raise SystemExit(f"{r}: diagnostics columns differ from the first segment")
        head = lines[0]
        for x in lines[1:]:
            s = int(x.split(",", 1)[0])
            if s <= last:
                continue
            last = s
            rows.append(x)
    (out / "diagnostics.csv").write_text("\n".join([head] + rows) + "\n")
    return len(rows)


def join_climatology(out, runs):
    """Add the climatology sums of the segments and form the means as the model does."""
    c0 = out / "climatology"
    c0.mkdir(parents=True, exist_ok=True)
    infos = [json.loads((r / "climatology/sums.json").read_text()) for r in runs]
    for k in ("maps", "zonal", "every_steps", "months"):
        if not all(i[k] == infos[0][k] for i in infos):
            raise SystemExit(f"climatology '{k}' differs between the segments")
    info = dict(infos[-1])
    info["start_s"] = infos[0]["start_s"]
    info["count"] = sum(i["count"] for i in infos)
    info["monthly_count"] = [sum(x) for x in zip(*(i["monthly_count"] for i in infos))]

    def total(name):
        return sum(np.load(r / "climatology" / f"sums_{name}.npy") for r in runs)

    n = info["count"]
    for z in info["zonal"] + ["ps"]:
        s = total(f"zonal_{z}")
        np.save(c0 / f"sums_zonal_{z}.npy", s)
        np.save(c0 / f"zonal_{z}.npy", s / n)
    mc = np.array(info["monthly_count"], float)
    for m in info["maps"]:
        shape = np.load(runs[-1] / "climatology" / f"mean_{m}.npy").shape
        s = total(f"mean_{m}")
        np.save(c0 / f"sums_mean_{m}.npy", s)
        np.save(c0 / f"mean_{m}.npy", (s / n).astype(np.float32).reshape(shape))
        mshape = np.load(runs[-1] / "climatology" / f"monthly_{m}.npy").shape
        s = total(f"monthly_{m}")
        np.save(c0 / f"sums_monthly_{m}.npy", s)
        with np.errstate(invalid="ignore"):  # a month without samples is NaN, as the model writes it
            mon = s.reshape(12, -1) / mc[:, None]
        np.save(c0 / f"monthly_{m}.npy", mon.astype(np.float32).reshape(mshape))
    (c0 / "sums.json").write_text(json.dumps(info, indent=2))
    return info, [i["count"] for i in infos]


def join_stations(out, runs):
    """Concatenate the station series, each segment after the last time of the one before."""
    if not (runs[-1] / "stations").is_dir():
        return 0
    st = out / "stations"
    st.mkdir(exist_ok=True)
    (st / "stations.json").write_text((runs[-1] / "stations/stations.json").read_text())
    t = [np.load(r / "stations/time.npy") for r in runs]
    keep = [np.ones(len(t[0]), bool)] + [t[i] > t[i - 1].max() for i in range(1, len(t))]
    names = sorted(p.name for p in (runs[-1] / "stations").glob("*.npy"))
    for f in names:
        np.save(st / f, np.concatenate([np.load(r / "stations" / f)[k] for r, k in zip(runs, keep)]))
    return int(sum(k.sum() for k in keep))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("segments", type=pathlib.Path, nargs="+")
    a = ap.parse_args()
    rows = join_diagnostics(a.out, a.segments)
    info, counts = join_climatology(a.out, a.segments)
    times = join_stations(a.out, a.segments)
    fields = a.out / "fields"
    if not fields.exists() and (a.segments[-1] / "fields").is_dir():
        os.symlink(os.path.relpath(a.segments[-1] / "fields", a.out), fields)
    print("diagnostics", rows, "rows; climatology", info["count"], "samples from", counts,
          "start_s", info["start_s"], "; stations", times, "times")


if __name__ == "__main__":
    main()
