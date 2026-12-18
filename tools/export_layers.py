#!/usr/bin/env python3
"""Export map layers for other tools (map makers, game engines, GIS) at the heightmap
resolution, from the output of tools/downscale.py (statistical downscaling: `layers.json` and every
GeoTIFF's ImageDescription carry the label).

Usage:
    python tools/export_layers.py <downscaled dir> [--outdir <downscaled dir>/layers] [--no-geotiff]

Writes equirectangular layers (row 0 = north, column 0 = 0°E, same size as the heightmap):
- `temp_annual`, `temp_warmest`, `temp_coldest` (°C), `precip_annual` (mm per 365.25 days): a 16-bit
  grayscale PNG (linear over the range given in `layers.json`) and a float32 GeoTIFF of the values;
- `koppen.png`: RGB with the usual Köppen colours (ocean transparent), `koppen_codes.png`: 8-bit class
  index (255 = ocean), `koppen.tif`: int16 codes (−1 = sea);
- `elevation.tif` (m, the cell-mean relief of the grid) and, when present, the fine layers of
  `<downscaled>/further` (`tools/layers.py`: whittaker, biotemperature, glacier_possible, glacier) and
  of `<downscaled>/rivers` (`tools/rivers.py`: discharge, lake depth, basin) as GeoTIFFs;
- `layers.json`: value ranges, units, class names and colours, and each file.

GeoTIFFs (`tools/geotiff.py`): uncompressed, single band, geographic grid on a sphere of the planet's
radius (from the run's meta.json; Earth: the model's 6 371 220 m sphere, not WGS84).
Works in bands of rows: a 4096 × 8192 heightmap fits in memory.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import zlib
import struct

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import geotiff  # noqa: E402
import koppen  # noqa: E402


def write_png(path, arr, bitdepth, color):
    """Minimal PNG writer (no external dependencies). arr: uint8/uint16 (H, W) or (H, W, 4)."""
    h, w = arr.shape[:2]
    if color:
        ctype, data = 6, arr.astype(np.uint8)
    else:
        ctype = 0
        data = arr.astype(">u2") if bitdepth == 16 else arr.astype(np.uint8)
    raw = b"".join(b"\x00" + data[r].tobytes() for r in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, bitdepth, ctype, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    pathlib.Path(path).write_bytes(png)


def scale16(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1) * 65535


def tif(out, name, arr, ctx, nodata=None, unit="", extra=None, label=None):
    """A GeoTIFF of `arr` and its record in layers.json; `label` (default: the downscaling's) goes into
    its description."""
    if not ctx["geotiff"]:
        return
    h, w = arr.shape
    geotiff.write_geotiff(out / f"{name}.tif", arr, ctx["radius"], dlon=360.0 / w, dlat=180.0 / h, nodata=nodata,
                          description=f"{name} [{unit}]. {label or ctx['label']}", planet=ctx["planet"])
    rec = ctx["meta"].setdefault(name, {})
    nd = "nan" if isinstance(nodata, float) and np.isnan(nodata) else nodata  # JSON has no NaN
    rec.update({"geotiff": f"{name}.tif", "unit": unit, "nodata": nd, "dtype": str(arr.dtype)} | (extra or {}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("downscaled", help="the --out folder of tools/downscale.py")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--no-geotiff", action="store_true")
    ap.add_argument("--radius", type=float, default=None,
                    help="the planet's radius [m] for the GeoTIFFs (default: from the run's meta.json)")
    a = ap.parse_args()
    export(a.downscaled, a.outdir, not a.no_geotiff, a.radius)


def same_run(a, b):
    try:
        return a is not None and b is not None and pathlib.Path(a).resolve() == pathlib.Path(b).resolve()
    except (TypeError, OSError):
        return False


def find_planet(dj, d):
    """The planet record of the run named in downscaled.json; a relative run path (older folders) is
    looked for from the current folder and from the downscaled folder's ancestors."""
    run = dj.get("run")
    if run:
        p = pathlib.Path(run)
        for c in [p] if p.is_absolute() else [p] + [a / p for a in d.resolve().parents]:
            try:
                return json.loads((c / "meta.json").read_text())["planet"], c
            except (OSError, KeyError, ValueError, TypeError):
                continue
    raise SystemExit(f"export_layers: the run's meta.json is needed for the planet's radius and was not found "
                     f"(downscaled.json names run {run!r}); give --radius")


def export(downscaled, outdir=None, geotiff_on=True, radius=None):
    d = pathlib.Path(downscaled)
    dj = json.loads((d / "downscaled.json").read_text())
    label = dj["label"]
    if radius is not None:
        planet, run = {"radius": radius, "name": "planet"}, dj.get("run")
    else:
        planet, run = find_planet(dj, d)
    T = np.load(d / "tas_monthly.npy", mmap_mode="r")
    P = np.load(d / "precip_monthly.npy", mmap_mode="r")
    codes = np.load(d / "koppen.npy", mmap_mode="r")
    nm, h, w = T.shape
    out = pathlib.Path(outdir or d / "layers")
    out.mkdir(parents=True, exist_ok=True)
    meta = {"label": label, "projection": "equirectangular, row 0 = north edge, column 0 = 0°E", "shape": [h, w],
            "crs": f"geographic, sphere of radius {float(planet.get('radius', 6371220.0)):.1f} m"}
    ctx = {"geotiff": geotiff_on, "radius": float(planet.get("radius", 6371220.0)),
           "planet": str(planet.get("name") or "planet").capitalize(), "label": label, "meta": meta}
    fields = {k: np.empty((h, w), np.float32) for k in ("temp_annual", "temp_warmest", "temp_coldest", "precip_annual")}
    for r0 in range(0, h, 256):
        r1 = min(r0 + 256, h)
        t = np.asarray(T[:, r0:r1], np.float64) - 273.15
        fields["temp_annual"][r0:r1] = t.mean(0)
        fields["temp_warmest"][r0:r1] = t.max(0)
        fields["temp_coldest"][r0:r1] = t.min(0)
        # amounts per twelfth of 365.25 days in each calendar month: 12 x the mean month
        fields["precip_annual"][r0:r1] = np.asarray(P[:, r0:r1], np.float64).mean(0) * 12.0
    for name, lo, hi in [("temp_annual", -60.0, 50.0), ("temp_warmest", -60.0, 50.0), ("temp_coldest", -60.0, 50.0),
                         ("precip_annual", 0.0, 6000.0)]:
        write_png(out / f"{name}.png", scale16(fields[name], lo, hi), 16, False)
        unit = "degC" if name.startswith("temp") else "mm per 365.25 days"
        meta[name] = {"png": f"{name}.png", "min": lo, "max": hi, "unit": unit, "encoding": "uint16 linear"}
        tif(out, name, fields[name], ctx, unit=unit)
    del fields
    c = np.asarray(codes).astype(np.int16)
    rgba = np.zeros(c.shape + (4,), np.uint8)
    for k, (_, col) in enumerate(koppen.CLASSES):
        rgb = [int(col[i:i + 2], 16) for i in (1, 3, 5)]
        rgba[c == k] = rgb + [255]
    write_png(out / "koppen.png", rgba, 8, True)
    del rgba
    write_png(out / "koppen_codes.png", np.where(c >= 0, c, 255), 8, False)
    meta["koppen"] = [{"code": k, "name": n, "color": col} for k, (n, col) in enumerate(koppen.CLASSES)]
    tif(out, "koppen_codes", c, ctx, nodata=-1, unit="class code (layers.json 'koppen'), -1 sea")
    del c
    tif(out, "elevation", np.load(d / "elev.npy", mmap_mode="r").astype(np.float32), ctx, unit="m")
    fu = d / "further"
    try:
        fj = json.loads((fu / "further_layers.json").read_text())
    except (OSError, ValueError):
        fj = {}
    fl = fj.get("layers", {})
    further_other = fj and not same_run(fj.get("run"), run)
    for name, unit, kind in [("whittaker", "class code (further_layers.json), 0 outside, -1 sea", "i"),
                             ("biotemperature", "degC", "f"), ("glacier_possible", "1 above the snow line, -1 sea", "i"),
                             ("glacier_fine", "1 glacier (SPEC glacier mask), 0 land without, -1 sea", "i")]:
        f = fu / f"{name}.npy"
        if f.exists() and further_other:
            meta[name] = {"status": f"not exported: {fu} was made from run {fj.get('run')}, not {run}"}
        elif f.exists():
            arr = np.load(f, mmap_mode="r")
            g = fl.get("glacier") or {}
            lab = g.get("fine_label") if name == "glacier_fine" else (fl.get(name) or {}).get("label")
            if kind == "i":
                tif(out, name, np.asarray(arr).astype(np.int16), ctx, nodata=-1, unit=unit, label=lab)
            else:
                tif(out, name, np.asarray(arr).astype(np.float32), ctx, nodata=float("nan"), unit=unit, label=lab)
        else:
            meta[name] = {"status": f"not available: {f} missing (run tools/layers.py)"}
    rv = d / "rivers"
    try:
        rj = json.loads((rv / "rivers.json").read_text())
    except (OSError, ValueError):
        rj = {}
    rlab = rj.get("label") or ("Rivers and lakes routed from the model's runoff climatology (statistical "
                               "post-processing, not model output).")
    rivers_other = rj and not same_run(rj.get("run"), run)
    for name, unit, kind in [("discharge", "m3/s", "f"), ("lake_depth", "m (filled depressions)", "f"),
                             ("water_class", "class: 1 lake (terminal lakes); 2 filled depression (floodplain or wetland, "
                                             "not lakes), spilling and deeper than 1 m; 0 neither", "u"), ("basin", "basin id (flat index of the mouth), -1 sea", "b")]:
        f = rv / f"{name}.npy"
        if f.exists() and rivers_other:
            meta[f"river_{name}"] = {"status": f"not exported: {rv} was made from run {rj.get('run')}, not {run}"}
        elif f.exists():
            arr = np.load(f, mmap_mode="r")
            arr = np.asarray(arr).astype({"b": np.int32, "u": np.uint8}.get(kind, np.float32))
            tif(out, f"river_{name}", arr, ctx, nodata=-1 if kind == "b" else None, unit=unit, label=rlab,
                extra={"note": "rivers grid (tools/rivers.py --res), not the heightmap grid"})
        else:
            meta[f"river_{name}"] = {"status": f"not available: {f} missing (run tools/rivers.py)"}
    (out / "layers.json").write_text(json.dumps(meta, indent=2, allow_nan=False))
    print(out)
    return out


if __name__ == "__main__":
    main()
