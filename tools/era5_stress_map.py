"""ERA5 annual-mean surface stress over the ocean as maps on a model grid (owner decision on question 33,
2026-12-13, step 2: the layer alone under the ERA5 stress).

    .venv/bin/python -I tools/era5_stress_map.py fetch                  # reference/raw/era5_stress/map_years.npz
    .venv/bin/python -I tools/era5_stress_map.py regrid RUN_DIR OUT_DIR  # OUT_DIR/mean_tauu.npy, mean_tauv.npy

Source and sampling as tools/era5_stress.py (ARCO-ERA5, Carver and Merose 2023; ERA5, Hersbach et al. 2020,
QJRMS 146, 1999-2049; Copernicus licence): the same 360 hourly fields (years 1991, 1994, ..., 2018; days 5, 15,
25 of each month; one hour per day rotating through 00, 06, 12, 18 UTC), here of both components,
mean_eastward_turbulent_surface_stress and mean_northward_turbulent_surface_stress (N m⁻², stress on the
surface, positive east / north, mean over the hour). Each year's 36 fields are averaged at 0.25°; the ten
annual means are kept, so the spread between years gives the sampling error. An estimate, not a full
climatology.

`regrid` averages the ocean pixels (land_sea_mask < 0.5) of each cell of the run's Gaussian grid (cell edges:
the Gaussian-weight latitude edges, longitudes ± half a cell; pixels weighted by cos latitude). That is the
stress on the water, the quantity the wind-driven ocean takes; a cell without ocean pixels gets 0. Output
float32 [lat][lon], north to south as the model writes, the layout tools/ocean_steady reads.
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import sys
import urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "reference" / "raw" / "era5_stress"
BASE = "https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
VARS = ("mean_eastward_turbulent_surface_stress", "mean_northward_turbulent_surface_stress")
YEARS = list(range(1991, 2019, 3))


def chunk(var, idx, za):
    import numcodecs
    with urllib.request.urlopen(f"{BASE}/{var}/{idx}.0.0", timeout=300) as r:
        raw = r.read()
    x = np.frombuffer(numcodecs.get_codec(za["compressor"]).decode(raw), dtype=za["dtype"])
    return x.reshape(za["shape"][1:]).astype(np.float64)


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"{BASE}/.zmetadata", timeout=300) as r:
        meta = json.loads(r.read())["metadata"]
    assert meta["time/.zattrs"]["units"] == "hours since 1900-01-01 00:00:00"
    t0 = datetime.datetime(1900, 1, 1)
    when = []
    for y in YEARS:
        for m in range(1, 13):
            for d in (5, 15, 25):
                when.append(datetime.datetime(y, m, d, 6 * (len(when) % 4)))
    hour = lambda t: int((t - t0).total_seconds() // 3600)  # noqa: E731
    lsm = chunk("land_sea_mask", hour(when[0]), meta["land_sea_mask/.zarray"])
    out = {}
    for var in VARS:
        za = meta[f"{var}/.zarray"]
        acc = {y: np.zeros(za["shape"][1:]) for y in YEARS}

        def one(t, var=var, za=za):
            x = chunk(var, hour(t), za)
            assert np.isfinite(x).all(), (var, t)
            return t.year, x

        with cf.ThreadPoolExecutor(6) as ex:
            for y, x in ex.map(one, when):
                acc[y] += x / 36.0
        out[var] = np.array([acc[y] for y in YEARS], dtype=np.float32)
        print(var, "done", flush=True)
    np.savez(RAW / "map_years.npz", taux=out[VARS[0]], tauy=out[VARS[1]], lsm=lsm.astype(np.float32),
             lat=90 - 0.25 * np.arange(721), lon=0.25 * np.arange(1440), years=YEARS)
    (RAW / "DOWNLOADED_MAP").write_text(f"{datetime.date.today()}\n{BASE}/{{{','.join(VARS)}}}\n")


def regrid(run, out):
    run, out = pathlib.Path(run), pathlib.Path(out)
    meta = json.loads((run / "meta.json").read_text())
    lat = np.asarray(meta["grid"]["lat"])
    lon = np.degrees(np.asarray(meta["grid"]["lon"]))
    w = np.asarray(meta["grid"]["weights"]) if "weights" in meta["grid"] else None
    nlat, nlon = len(lat), len(lon)
    if w is None:  # Gaussian weights from the latitudes
        w = np.polynomial.legendre.leggauss(nlat)[1]
    assert lat[0] > lat[-1], "expects north to south"
    mu = 1 - np.concatenate([[0], np.cumsum(w / w.sum() * 2)])
    edge = np.degrees(np.arcsin(np.clip(mu, -1, 1)))  # north to south
    s = np.load(RAW / "map_years.npz")
    plat, plon, ocean = s["lat"], s["lon"], s["lsm"] < 0.5
    cosw = np.cos(np.radians(plat))[:, None] * np.ones((1, len(plon)))
    res = {}
    for key in ("taux", "tauy"):
        yrs = s[key].astype(np.float64)
        f = np.zeros((len(yrs), nlat, nlon))
        for j in range(nlat):
            rs = (plat <= edge[j]) & (plat > edge[j + 1]) if j < nlat - 1 else (plat <= edge[j])
            for i in range(nlon):
                d = (plon - lon[i] + 180) % 360 - 180
                cs = np.abs(d) < 180 / nlon
                wpix = (cosw[np.ix_(rs, cs)] * ocean[np.ix_(rs, cs)])
                if wpix.sum() > 0:
                    f[:, j, i] = (yrs[:, rs][:, :, cs] * wpix).sum(axis=(1, 2)) / wpix.sum()
        res[key] = f
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "mean_tauu.npy", res["taux"].mean(0).astype(np.float32))
    np.save(out / "mean_tauv.npy", res["tauy"].mean(0).astype(np.float32))
    np.save(out / "years_tauu.npy", res["taux"].astype(np.float32))
    np.save(out / "years_tauv.npy", res["tauy"].astype(np.float32))
    (out / "SOURCE.txt").write_text(__doc__ + f"\nregridded to the grid of {run} (T{meta['truncation']})\n")
    print(out, "T", meta["truncation"], "max |tau|", float(np.hypot(res["taux"].mean(0), res["tauy"].mean(0)).max()))


if __name__ == "__main__":
    {"fetch": lambda: fetch(), "regrid": lambda: regrid(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
