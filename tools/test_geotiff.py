"""Tests of tools/geotiff.py (P8 guide step 7).

RULE (written 2026-12-18 before the first run of this test):

1. Values: arrays of float32, uint8, int16, uint16 and int32 read back exactly with Pillow (an
   independent TIFF reader, installed with matplotlib) for the types it decodes; with GDAL for all.
2. GDAL (`--gdal-python`, an interpreter with rasterio; not a project dependency) reads the whole-sphere
   file with bounds (0, −90, 360, 90) to 1e-9, pixel size (360/W, 180/H), north up, a geographic CRS on a
   sphere: semi-major = semi-minor = the given radius (Earth 6 371 220 m; Mars 3 389 500 m) to 1e-6 m.
3. A window (lon_left 350, lat_top 10, 0.25°) has bounds (350, 10 − 0.25 H, 350 + 0.25 W, 10).
4. GDAL reads the nodata value and the ImageDescription (the label) back.
5. The value at a given longitude/latitude, read through GDAL's own coordinate transform (rasterio
   `index`), is the array value at that pixel: (lon 12.5°, lat 46.5°) and (lon 359.9°, lat −89.9°).
6. Real export (`--real DIR`, the `layers/` folder of `tools/export_layers.py` on Earth x81): every
   GeoTIFF opens in GDAL, geographic on the model sphere, with bounds (0, −90, 360, 90); temp_annual at
   (12.5°E, 46.5°N), (290°E, −20°N) and (0.04°E, 89.96°N) equals the mean of the downscaled monthly tas
   there (float32, to 1e-4 K); koppen_codes equals koppen.npy at those points; every file has the
   label in its description.
7. (Added after the code review, 2026-12-18.) Exports of a synthetic world (tools/test_downscale.py
   fake_world, with layers.py and a rivers folder): (a) a 3 389 500 m world, downscaled from a relative
   run path and exported from another folder, writes 3 389 500 m into every GeoTIFF (GeoDoubleParams,
   read with Pillow); a downscaled.json whose run is not found stops the export with a reason, and
   `--radius` overrides; (b) layers.json is strict JSON (no NaN); (c) glacier_fine.tif is −1 exactly
   where the downscaled land is < 0.5; (d) a rivers folder of another run is not exported, with a
   status naming both runs.

Usage: .venv/bin/python -I tools/test_geotiff.py [--gdal-python /path/to/python-with-rasterio]
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import geotiff  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


GDAL_SCRIPT = r"""
import json, sys, rasterio
out = {}
for spec in json.loads(sys.argv[1]):
    with rasterio.open(spec["path"]) as r:
        a = r.read(1)
        crs = r.crs
        wkt = crs.to_wkt() if crs else ""
        d = {"bounds": list(r.bounds), "res": list(r.res), "width": r.width, "height": r.height,
             "dtype": r.dtypes[0], "nodata": r.nodata, "geographic": bool(crs and crs.is_geographic),
             "desc": r.tags().get("TIFFTAG_IMAGEDESCRIPTION", ""), "wkt": wkt,
             "transform": list(r.transform)[:6], "sum": float(a.astype("float64").sum())}
        try:
            from pyproj import CRS
            e = CRS.from_wkt(wkt).ellipsoid
            d["a"], d["b"] = e.semi_major_metre, e.semi_minor_metre
        except Exception as ex:  # rasterio without pyproj: parse the WKT
            import re
            m = re.search(r'SPHEROID\["[^"]*",([0-9.eE+-]+),([0-9.eE+-]+)', wkt) or re.search(r'ELLIPSOID\["[^"]*",([0-9.eE+-]+),([0-9.eE+-]+)', wkt)
            d["a"] = float(m.group(1)) if m else None
            d["invf"] = float(m.group(2)) if m else None
        d["probe"] = [float(a[r.index(lon, lat)]) for lon, lat in spec.get("probe", [])]
        d["probe_rc"] = [list(r.index(lon, lat)) for lon, lat in spec.get("probe", [])]
        out[spec["path"]] = d
print(json.dumps(out))
"""


def test_review(tmp):
    import shutil
    import test_downscale as td
    import downscale
    import export_layers
    import layers
    from PIL import Image
    from world_data import open_run
    run, _ = td.fake_world(tmp / "runs" / "mars", lapse=0.005)
    meta = json.loads((run / "meta.json").read_text())
    meta["planet"]["radius"] = 3389500.0
    meta["config"]["surface"]["snow_cap"] = 5000.0
    (run / "meta.json").write_text(json.dumps(meta))
    w = open_run(run)
    h = np.asarray(w.heightmap())
    jr, kc = w.cells_of(*h.shape)
    num = np.zeros((w.nlat, w.nlon))
    den = np.zeros((w.nlat, w.nlon))
    idx = (jr[:, None] * np.ones((1, h.shape[1]), int), kc[None, :] * np.ones((h.shape[0], 1), int))
    np.add.at(num, idx, (h > 0).astype(float))
    np.add.at(den, idx, 1.0)
    np.save(run / "fields/land_123456.npy", num / den)
    snw = np.where(num / den >= 0.5, 5000.0, 0.0)[None].repeat(12, 0).astype(np.float32)  # all land at the cap
    np.save(run / "climatology/monthly_snw.npy", snw)
    cwd = os.getcwd()
    try:
        os.chdir(tmp)
        downscale.downscale(open_run("runs/mars"), tmp / "ds", log=lambda s: None)  # a relative run path
    finally:
        os.chdir(cwd)
    layers.make_layers(run, tmp / "ds", tmp / "ds" / "further", log=lambda s: None)
    # (d) a rivers folder of another run
    (tmp / "ds" / "rivers").mkdir()
    np.save(tmp / "ds" / "rivers" / "discharge.npy", np.ones((90, 180), np.float32))
    (tmp / "ds" / "rivers" / "rivers.json").write_text(json.dumps({"run": "/elsewhere/other_run", "label": "x"}))
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    try:
        os.chdir(elsewhere)
        out = export_layers.export(tmp / "ds")
    finally:
        os.chdir(cwd)
    radii = {}
    for f in sorted(out.glob("*.tif")):
        with Image.open(f) as im:
            radii[f.name] = im.tag_v2[34736]
    ok = radii and all(abs(v[0] - 3389500.0) < 1e-6 and abs(v[1] - 3389500.0) < 1e-6 for v in radii.values())
    check("7a. a relative run path, exported from another folder: the planet's radius in every GeoTIFF", ok,
          f"{len(radii)} files, {sorted({v[0] for v in radii.values()})}")
    txt = (out / "layers.json").read_text()

    def no_nan(c):
        raise ValueError(f"non-JSON constant {c}")
    try:
        js = json.loads(txt, parse_constant=no_nan)
        check("7b. layers.json is strict JSON", True, f"biotemperature nodata {js['biotemperature']['nodata']!r}")
    except ValueError as e:
        check("7b. layers.json is strict JSON", False, str(e))
    g = np.array(Image.open(out / "glacier_fine.tif"))
    land = np.load(tmp / "ds" / "land.npy") >= 0.5
    check("7c. glacier_fine: -1 exactly at sea, 0/1 on land", np.array_equal(g == -1, ~land) and set(np.unique(g[land])) <= {0, 1}
          and (g == 1).any(), f"values {sorted(np.unique(g))}, glacier pixels {(g == 1).sum()}")
    st = js.get("river_discharge", {}).get("status", "")
    check("7d. rivers of another run are not exported", not (out / "river_discharge.tif").exists()
          and "other_run" in st and str(run.resolve()) in st, st[:100])
    dj = json.loads((tmp / "ds" / "downscaled.json").read_text())
    check("7a. downscaled.json records the resolved run", dj["run"] == str(run.resolve()), dj["run"])
    dj["run"] = "no/such/run"
    (tmp / "ds" / "downscaled.json").write_text(json.dumps(dj))
    try:
        export_layers.export(tmp / "ds", tmp / "ds" / "x")
        check("7a. a run that is not found stops the export", False)
    except SystemExit as e:
        check("7a. a run that is not found stops the export", "--radius" in str(e), str(e)[:90])
    out2 = export_layers.export(tmp / "ds", tmp / "ds" / "y", radius=1234567.0)
    with Image.open(out2 / "temp_annual.tif") as im:
        check("7a. --radius overrides", abs(im.tag_v2[34736][0] - 1234567.0) < 1e-6)
    shutil.rmtree(tmp / "ds" / "x", ignore_errors=True)


def test_real(layers_dir, gdal_python):
    d = layers_dir.parent  # the downscaled folder
    pts = [[12.5, 46.5], [290.0, -20.0], [0.04, 89.96]]
    tifs = sorted(layers_dir.glob("*.tif"))
    specs = [{"path": str(p), "probe": pts if p.stem in ("temp_annual", "koppen_codes") else []} for p in tifs]
    res = json.loads(subprocess.run([gdal_python, "-I", "-c", GDAL_SCRIPT, json.dumps(specs)],
                                    capture_output=True, text=True, check=True).stdout)
    T = np.load(d / "tas_monthly.npy", mmap_mode="r")
    K = np.load(d / "koppen.npy", mmap_mode="r")
    nm, h, w = T.shape
    rc = [(int((90 - la) / 180 * h), int(lo / 360 * w)) for lo, la in pts]
    for p in tifs:
        r = res[str(p)]
        is_river = p.stem.startswith("river_")
        ok = r["geographic"] and abs(r["a"] - 6371220.0) < 1e-6 and np.allclose(r["bounds"], [0, -90, 360, 90], atol=1e-9) \
            and ("not model output" in r["desc"] or "model's own fields" in r["desc"])
        check(f"6. {p.name}: GDAL opens it, model sphere, whole globe, labelled", ok,
              f"{r['width']}x{r['height']} {r['dtype']}" + (" (rivers grid)" if is_river else ""))
    t = res[str(layers_dir / "temp_annual.tif")]
    want = [float(np.asarray(T[:, i, j], np.float64).mean() - 273.15) for i, j in rc]
    check("6. temp_annual at three points = mean of the downscaled tas", np.allclose(t["probe"], want, atol=1e-4, rtol=0),
          f"{np.round(t['probe'], 4)} vs {np.round(want, 4)} at rows/cols {t['probe_rc']} (expected {rc})")
    k = res[str(layers_dir / "koppen_codes.tif")]
    check("6. koppen_codes at three points = koppen.npy", k["probe"] == [float(K[i, j]) for i, j in rc], f"{k['probe']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gdal-python", default=None)
    ap.add_argument("--real", default=None, help="the layers/ folder written by tools/export_layers.py")
    a = ap.parse_args()
    from PIL import Image
    rng = np.random.default_rng(5)
    tmp = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")))
    H, W = 90, 180
    arrays = {
        "f32": rng.normal(280, 20, (H, W)).astype(np.float32),
        "u8": rng.integers(0, 255, (H, W)).astype(np.uint8),
        "i16": rng.integers(-30000, 30000, (H, W)).astype(np.int16),
        "u16": rng.integers(0, 65535, (H, W)).astype(np.uint16),
        "i32": rng.integers(-2 ** 31, 2 ** 31 - 1, (H, W)).astype(np.int32),
    }
    specs = []
    for k, arr in arrays.items():
        p = tmp / f"{k}.tif"
        nod = {"u8": 255, "u16": 65535}.get(k, -9999)
        geotiff.write_geotiff(p, arr, 6371220.0, nodata=nod,
                              description=f"test {k}: statistical post-processing (label)")
        try:
            im = np.array(Image.open(p))
            check(f"1. Pillow reads {k} exactly", im.shape == arr.shape and np.array_equal(im.astype(arr.dtype), arr))
        except Exception as e:  # noqa: BLE001
            print(f"     (Pillow does not decode {k}: {e!r})")
        specs.append({"path": str(p), "probe": [[12.5, 46.5], [359.9, -89.9]], "kind": k})
    pm = tmp / "mars.tif"
    geotiff.write_geotiff(pm, arrays["f32"], 3389500.0, planet="Mars", nodata=float("nan"))
    specs.append({"path": str(pm), "kind": "mars"})
    pw = tmp / "window.tif"
    win = arrays["f32"][:40, :60]
    geotiff.write_geotiff(pw, win, 6371220.0, lon_left=350.0, lat_top=10.0, dlon=0.25, dlat=0.25)
    specs.append({"path": str(pw), "kind": "window"})
    if not a.gdal_python:
        print("GDAL checks skipped: give --gdal-python (an interpreter with rasterio)")
    else:
        res = json.loads(subprocess.run([a.gdal_python, "-I", "-c", GDAL_SCRIPT, json.dumps(specs)],
                                        capture_output=True, text=True, check=True).stdout)
        for s in specs:
            r = res[s["path"]]
            k = s["kind"]
            if k in arrays:
                arr = arrays[k]
                check(f"1. GDAL reads {k}: dtype and sum", r["dtype"] == str(arr.dtype)
                      and abs(r["sum"] - float(arr.astype(np.float64).sum())) <= 1e-6 * max(1, abs(float(arr.astype(np.float64).sum()))),
                      f"{r['dtype']}")
                check(f"2. {k}: bounds, pixel size, geographic",
                      np.allclose(r["bounds"], [0, -90, 360, 90], atol=1e-9) and np.allclose(r["res"], [2.0, 2.0])
                      and r["geographic"] and r["transform"][1] == 0.0 and r["transform"][3] == 0.0 and r["transform"][4] < 0,
                      f"{r['bounds']} {r['res']} geographic={r['geographic']} affine={r['transform']}")
                check(f"2. {k}: sphere of the Earth model radius", r["a"] is not None and abs(r["a"] - 6371220.0) < 1e-6
                      and (r.get("b") is None or abs(r["b"] - 6371220.0) < 1e-6) and (r.get("invf") in (None, 0.0)),
                      f"a={r['a']} b={r.get('b')} invf={r.get('invf')}")
                exp_nodata = {"u8": 255, "u16": 65535}.get(k, -9999)
                check(f"4. {k}: nodata and label", r["nodata"] == exp_nodata and "label" in r["desc"], f"{r['nodata']} '{r['desc'][:30]}'")
                want = [float(arr[int((90 - 46.5) / 2), int(12.5 / 2)]), float(arr[H - 1, W - 1])]
                check(f"5. {k}: the value at a longitude/latitude through GDAL's transform", r["probe"] == want,
                      f"{r['probe']} vs {want} at {r['probe_rc']}")
            elif k == "mars":
                check("2. Mars: sphere of 3 389 500 m", abs(r["a"] - 3389500.0) < 1e-6 and (r.get("b") is None or abs(r["b"] - 3389500.0) < 1e-6),
                      f"a={r['a']} b={r.get('b')}")
                check("4. Mars: nodata NaN", r["nodata"] is not None and np.isnan(r["nodata"]))
            else:
                check("3. window bounds", np.allclose(r["bounds"], [350, 10 - 0.25 * 40, 350 + 0.25 * 60, 10], atol=1e-9), f"{r['bounds']}")
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        test_review(pathlib.Path(t))
    if a.real and a.gdal_python:
        test_real(pathlib.Path(a.real), a.gdal_python)
    print(f"test_geotiff: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
