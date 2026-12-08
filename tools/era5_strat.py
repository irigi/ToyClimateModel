"""ERA5 stratospheric temperature and humidity, 70-10 hPa, sampled from the WeatherBench 2 37-level copy
(owner decision on question 25, 2026-12-08: ERA5 is the primary state reference, and step 2 asks for the
100-10 hPa bias; the 13-level climatology of tools/era5_wb2.py stops at 50 hPa).

    .venv/bin/python -I tools/era5_strat.py fetch     # 48-hour means into reference/raw/era5_wb2_strat/
    .venv/bin/python -I tools/era5_strat.py derive    # reference/derived/era5_wb2_strat_monthly.npz

Source: WeatherBench 2 ERA5, hourly, 37 pressure levels, conservatively regridded to 512 x 256
(0.703°), public Google Cloud bucket over HTTPS, no account:
https://storage.googleapis.com/weatherbench2/datasets/era5/1959-2023_01_10-full_37-1h-512x256_equiangular_conservative.zarr
Citations: Hersbach et al. (2020), QJRMS 146, 1999-2049; Rasp et al. (2024), JAMES 16, e2023MS004019.
Licence: Copernicus licence (ERA5), CC BY 4.0 (WeatherBench 2).

**Sampling (an estimate, not a full climatology).** One zarr chunk is 48 consecutive hours of one
level. For each calendar month of the years 1991, 1994, ..., 2018 (10 years spread over the 1990-2019
window of era5_wb2_monthly.npz) the chunk that contains the 15th, 00 UTC is read and averaged over its
48 hours: 10 two-day samples per calendar month and level. Each 48-hour mean is block-averaged
(cos-latitude weighted, 8 x 8 cells) onto the 64 x 32 equiangular grid of era5_wb2_monthly.npz, so the
two files share a grid. The raw chunks (15 MB each) are not kept; the 48-hour means are cached in
reference/raw/era5_wb2_strat/samples.npz. The 50 hPa level is also present in the 1990-2019
climatology, so `derive` reports the sampling error there (sampled minus climatology).
"""

import datetime
import json
import pathlib
import sys
import urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "reference" / "raw" / "era5_wb2_strat"
OUT = ROOT / "reference" / "derived" / "era5_wb2_strat_monthly.npz"
CLIM = ROOT / "reference" / "derived" / "era5_wb2_monthly.npz"
BASE = ("https://storage.googleapis.com/weatherbench2/datasets/era5/"
        "1959-2023_01_10-full_37-1h-512x256_equiangular_conservative.zarr")
VARS = {"temperature": "t", "specific_humidity": "q"}
LEVELS = [70, 50, 30, 20, 10]
YEARS = list(range(1991, 2019, 3))
EPOCH = datetime.datetime(1959, 1, 1)


def fetch_bytes(rel):
    with urllib.request.urlopen(f"{BASE}/{rel}", timeout=600) as r:
        return r.read()


def decode(meta, v, b):
    import numcodecs
    za = meta[f"{v}/.zarray"]
    assert za["order"] == "C" and not za.get("filters")
    x = np.frombuffer(numcodecs.get_codec(za["compressor"]).decode(b), dtype=np.dtype(za["dtype"]))
    return x.reshape(za["chunks"])


def to_64x32(x, lat):
    """(lon 512, lat 256) -> (lat 32, lon 64), cos-latitude weighted 8 x 8 block means. The coarse
    cell centred on 0°E spans 2.8125°W-2.8125°E, so the fine longitudes are rolled by 4 first (the edges
    then agree within half a fine cell, 0.35°); the latitude edges agree exactly."""
    w = np.cos(np.radians(lat))
    x = np.roll(x, 4, axis=0)
    y = (x * w[None, :]).reshape(64, 8, 32, 8).sum(axis=(1, 3)) / (8 * w.reshape(32, 8).sum(axis=1))[None, :]
    return y.T


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    mpath = RAW / "zmetadata.json"
    if not mpath.exists():
        mpath.write_bytes(fetch_bytes(".zmetadata"))
    meta = json.loads(mpath.read_text())["metadata"]
    lev = decode(meta, "level", fetch_bytes("level/0"))
    lat = decode(meta, "latitude", fetch_bytes("latitude/0"))
    cache = RAW / "samples.npz"
    have = dict(np.load(cache)) if cache.exists() else {}
    for v, key in VARS.items():
        nt = meta[f"{v}/.zarray"]["chunks"][0]
        for p in LEVELS:
            k = int(np.where(lev == p)[0][0])
            for y in YEARS:
                for m in range(1, 13):
                    name = f"{key}_{p}_{y}_{m:02d}"
                    if name in have:
                        continue
                    h = int((datetime.datetime(y, m, 15) - EPOCH).total_seconds() // 3600)
                    x = decode(meta, v, fetch_bytes(f"{v}/{h // nt}.{k}.0.0")).astype(float).mean(axis=0)[0]
                    have[name] = to_64x32(x, lat).astype(np.float32)
                    print(name, flush=True)
                np.savez_compressed(cache, **have)
    have["lat"] = lat.reshape(32, 8).mean(axis=1)  # replaces the stored copy on a rerun
    np.savez_compressed(cache, **have)
    (RAW / "DOWNLOADED").write_text(datetime.date.today().isoformat() + "\n" + BASE + "\n")


def derive():
    s = np.load(RAW / "samples.npz")
    out = {"level": np.array(LEVELS, float), "years": np.array(YEARS)}
    for key in VARS.values():
        out[key] = np.stack([np.stack([np.mean([s[f"{key}_{p}_{y}_{m:02d}"] for y in YEARS], axis=0)
                                       for p in LEVELS]) for m in range(1, 13)]).astype(np.float32)
    c = np.load(CLIM)
    out["lat"], out["lon"] = c["lat"], c["lon"]
    assert np.allclose(s["lat"], c["lat"], atol=0.01), (s["lat"][:3], c["lat"][:3])
    np.savez_compressed(OUT, **out)
    i50, j50 = LEVELS.index(50), int(np.where(c["level"] == 50)[0][0])
    g = np.cos(np.radians(c["lat"]))[:, None] * np.ones(len(c["lon"]))[None, :]
    gm = lambda a: float((a * g).sum() / g.sum())
    for key in VARS.values():
        d = out[key][:, i50] - c[key][:, j50]
        print(f"{key} 50 hPa, sampled - 1990-2019 climatology: annual global {gm(d.mean(0)):+.3g}, "
              f"monthly zonal-mean rms {float(np.sqrt((d.mean(-1) ** 2).mean())):.3g}, "
              f"max |monthly zonal| {float(np.abs(d.mean(-1)).max()):.3g}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    {"fetch": fetch, "derive": derive}[sys.argv[1]]()
