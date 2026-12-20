#!/usr/bin/env python3
"""The four mountain boxes of SPEC.md P8 (guide step 4): windward minus lee, and correlation with WorldClim, of the
downscaled annual precipitation with and without the orographic term of Smith & Barstad (2004).

Usage:
    python tools/orographic_boxes.py --plain out/maps/<run>_plain --oro out/maps/<run>_oro \\
        --worldclim DIR [--boxes docs/plans/p8_step4_boxes.toml] [--out DIR]

- The boxes, the sides and the rules are in the boxes file (fixed before the first comparison).
- --plain and --oro are `downscale.py` outputs on the 1/12° grid (`precip_monthly.npy`, `land.npy`), without and
  with `--orographic` (monthly term) or `--orographic-steps` (the term per weather step, question 129's
  ruling; recorded as "oro_method" in boxes.json); DIR holds WorldClim 2.1's 5-minute monthly precipitation,
  `wc2.1_5m_prec_01.tif` …
  `_12.tif` (Fick & Hijmans 2017; https://www.worldclim.org/data/worldclim21.html; mm per month, int16,
  −32768 for no data, columns from 180°W; read with Pillow).
- Writes `boxes.json` and `boxes.png` to --out (default: --oro). The downscaled fields are statistical
  post-processing, not model output, and the figure says so.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABEL = ("Downscaled precipitation: statistical post-processing of model output (not model output); the model's "
         "mean is kept in every model cell.")


def worldclim_annual(d, nlat, nlon):
    """The annual WorldClim precipitation [mm] on the grid with column 0 at 0°E; NaN where there is no data."""
    from PIL import Image  # noqa: PLC0415

    tot = None
    for m in range(1, 13):
        a = np.array(Image.open(pathlib.Path(d) / f"wc2.1_5m_prec_{m:02d}.tif")).astype(float)
        a[a <= -32768] = np.nan
        tot = a if tot is None else tot + a
    if tot.shape != (nlat, nlon):
        raise SystemExit(f"WorldClim is {tot.shape}, the downscaled grid {nlat}x{nlon}: use the 5-minute files")
    return np.roll(tot, nlon // 2, axis=1)  # columns from 180°W -> from 0°E


def orographic_method(info):
    """Which orographic term a `downscale.py` output holds, from its downscaled.json: "monthly" (--orographic),
    "per_step" (--orographic-steps, question 129's ruling; stable or all windows, question 190: boxes.json names the
    file), or None (plain)."""
    if "orographic" in info and "orographic_steps" in info:
        raise SystemExit("downscaled.json names both orographic terms; downscale.py refuses that")
    if "orographic" in info:
        return "monthly"
    if "orographic_steps" in info:
        return "per_step"
    return None


def region(lat_rng, lon_rng, lat, lon):
    lo = np.mod(np.array(lon_rng, float), 360.0)
    inlon = (lon >= lo[0]) & (lon <= lo[1]) if lo[0] <= lo[1] else (lon >= lo[0]) | (lon <= lo[1])
    return ((lat >= lat_rng[0]) & (lat <= lat_rng[1]))[:, None] & inlon[None, :]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plain", required=True)
    ap.add_argument("--oro", required=True)
    ap.add_argument("--worldclim", required=True)
    ap.add_argument("--boxes", default=str(ROOT / "docs/plans/p8_step4_boxes.toml"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    boxes = tomllib.loads(pathlib.Path(a.boxes).read_text())["box"]
    fields = {}
    for k, d in (("plain", a.plain), ("oro", a.oro)):
        fields[k] = np.load(pathlib.Path(d) / "precip_monthly.npy", mmap_mode="r")
    info_oro = json.loads((pathlib.Path(a.oro) / "downscaled.json").read_text())
    oro_method = orographic_method(info_oro)
    # the per-step file names its variant: oro_steps_stable (stable windows only) or oro_steps_all (question 190)
    oro_steps_file = (info_oro.get("orographic_steps") or {}).get("file")
    if oro_method is None:
        raise SystemExit(f"{a.oro} was downscaled without --orographic or --orographic-steps")
    if orographic_method(json.loads((pathlib.Path(a.plain) / "downscaled.json").read_text())) is not None:
        raise SystemExit(f"{a.plain} was downscaled with the orographic term")
    land = np.load(pathlib.Path(a.oro) / "land.npy", mmap_mode="r")
    nlat, nlon = land.shape
    lat = 90.0 - (np.arange(nlat) + 0.5) * 180.0 / nlat
    lon = (np.arange(nlon) + 0.5) * 360.0 / nlon
    wc = worldclim_annual(a.worldclim, nlat, nlon)
    out = pathlib.Path(a.out or a.oro)
    out.mkdir(parents=True, exist_ok=True)
    res, panels = [], []
    for b in boxes:
        bx = region(b["box"]["lat"], b["box"]["lon"], lat, lon)
        rows = np.nonzero(bx.any(axis=1))[0]
        cols = np.nonzero(bx.any(axis=0))[0]
        sl = np.ix_(rows, cols)
        ok = (np.asarray(land[sl]) >= 0.5) & np.isfinite(wc[sl])
        ann = {k: np.asarray(f[:, rows][:, :, cols]).sum(axis=0).astype(float) for k, f in fields.items()}
        ann["worldclim"] = wc[sl]
        r = {"name": b["name"], "wind": b["wind"], "land_pixels": int(ok.sum())}
        for side in ("windward", "lee"):
            m = region(b[side]["lat"], b[side]["lon"], lat, lon)[sl] & ok
            r[side + "_pixels"] = int(m.sum())
            for k, v in ann.items():
                r.setdefault(side, {})[k] = float(v[m].mean())
        r["windward_minus_lee"] = {k: r["windward"][k] - r["lee"][k] for k in ann}
        obs = np.sign(r["windward_minus_lee"]["worldclim"])
        r["sign_as_observed"] = {k: bool(np.sign(r["windward_minus_lee"][k]) == obs) for k in ("plain", "oro")}
        r["correlation"] = {k: float(np.corrcoef(ann[k][ok], ann["worldclim"][ok])[0, 1]) for k in ("plain", "oro")}
        r["oro_correlates_better"] = r["correlation"]["oro"] > r["correlation"]["plain"]
        res.append(r)
        panels.append((b, rows, cols, ann, ok))
        print(f"{b['name']:<15} windward-lee [mm]: WorldClim {r['windward_minus_lee']['worldclim']:7.0f}  plain "
              f"{r['windward_minus_lee']['plain']:7.0f}  oro {r['windward_minus_lee']['oro']:7.0f}   r: plain "
              f"{r['correlation']['plain']:.3f}  oro {r['correlation']['oro']:.3f}")
    summary = {"sign_as_observed_all_four": all(r["sign_as_observed"]["oro"] for r in res),
               "sign_as_observed_count": sum(r["sign_as_observed"]["oro"] for r in res),
               "oro_correlates_better_count": sum(r["oro_correlates_better"] for r in res),
               "criterion": "SPEC P8: the sign in all four; the correlation higher than plain interpolation "
                            "(the guide: 3 of 4 is enough for the correlation)"}
    info = {"label": LABEL, "boxes_file": str(pathlib.Path(a.boxes)), "plain": str(pathlib.Path(a.plain).resolve()),
            "oro": str(pathlib.Path(a.oro).resolve()), "oro_method": oro_method,
            "oro_steps_file": oro_steps_file,
            "reference": "WorldClim 2.1, 5-minute, 1970-2000 "
            "(Fick & Hijmans 2017)", "boxes": res, "summary": summary}
    (out / "boxes.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(summary))
    plot(out, panels, res)


def plot(out, panels, res):
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415
    from matplotlib.colors import LogNorm  # noqa: PLC0415
    from matplotlib.patches import Rectangle  # noqa: PLC0415

    fig, axs = plt.subplots(4, 3, figsize=(15, 17), constrained_layout=True)
    norm = LogNorm(100, 5000)
    for i, ((b, rows, cols, ann, ok), r) in enumerate(zip(panels, res)):
        ext = [b["box"]["lon"][0], b["box"]["lon"][1], b["box"]["lat"][0], b["box"]["lat"][1]]
        for k, (key, title) in enumerate((("worldclim", "WorldClim 2.1"), ("plain", "downscaled, plain"),
                                          ("oro", "downscaled + Smith & Barstad"))):
            ax = axs[i, k]
            v = np.where(ok, ann[key], np.nan)
            im = ax.imshow(v, extent=ext, origin="upper", norm=norm, cmap="YlGnBu", interpolation="nearest",
                           aspect="auto")
            for side, col in (("windward", "red"), ("lee", "orange")):
                s = b[side]
                ax.add_patch(Rectangle((s["lon"][0], s["lat"][0]), s["lon"][1] - s["lon"][0],
                                       s["lat"][1] - s["lat"][0], fill=False, ec=col, lw=1.5))
            extra = "" if key == "worldclim" else f"; r = {r['correlation'][key]:.2f}"
            ax.set_title(f"{b['name']} — {title}\nwindward − lee {r['windward_minus_lee'][key]:+.0f} mm{extra}",
                         fontsize=9)
    fig.colorbar(im, ax=axs, shrink=0.4, label="annual precipitation [mm]")
    fig.suptitle("P8 step 4: the four mountain boxes (red: windward, orange: lee; land only). " + LABEL, fontsize=10)
    fig.savefig(out / "boxes.png", dpi=70)
    print(out / "boxes.png")


if __name__ == "__main__":
    main()
