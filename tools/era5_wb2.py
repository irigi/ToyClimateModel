"""ERA5 monthly climatology from the WeatherBench 2 copy (owner decision of 2026-12-08, ruling 4).

    .venv/bin/python -I tools/era5_wb2.py fetch      # raw chunks into reference/raw/era5_wb2/
    .venv/bin/python -I tools/era5_wb2.py derive     # reference/derived/era5_wb2_monthly.npz

Source: the WeatherBench 2 ERA5 hourly climatology 1990-2019 (6-hourly, day-of-year), conservatively
regridded to 64 x 32 equiangular (5.625°), public Google Cloud bucket, read over HTTPS with no account:
https://storage.googleapis.com/weatherbench2/datasets/era5-hourly-climatology/1990-2019_6h_64x32_equiangular_conservative.zarr
Citations: Hersbach, H. et al. (2020): The ERA5 global reanalysis. Q. J. R. Meteorol. Soc. 146,
1999-2049; Rasp, S. et al. (2024): WeatherBench 2: A benchmark for the next generation of data-driven
global weather models. J. Adv. Model. Earth Syst. 16, e2023MS004019. Licence: Copernicus licence
(ERA5), CC BY 4.0 (WeatherBench 2 derived data).

Each variable of the store is one zarr v2 chunk (blosc), decoded here with `numcodecs` (allowed by the
owner on 2026-12-08); no zarr or gcsfs package is used. `derive` averages the 4 hours and the days of
each calendar month (day-of-year 1-365 of a 365-day year; day 366 dropped) and writes
t [K], q [kg/kg], rh [fraction, as stored: ERA5's own relative humidity], (12, 13, nlat, nlon) on the
13 pressure levels, and tcwv [kg m-2], sp [Pa] (12, nlat, nlon); latitude south to north as stored,
longitude 0..354.375°E.
"""

import datetime
import json
import pathlib
import sys
import urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "reference" / "raw" / "era5_wb2"
OUT = ROOT / "reference" / "derived" / "era5_wb2_monthly.npz"
BASE = ("https://storage.googleapis.com/weatherbench2/datasets/era5-hourly-climatology/"
        "1990-2019_6h_64x32_equiangular_conservative.zarr")
VARS3 = ["temperature", "specific_humidity", "relative_humidity"]
VARS2 = ["total_column_water_vapour", "surface_pressure"]
COORDS = ["level", "latitude", "longitude", "dayofyear", "hour"]


def get(rel, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"download {BASE}/{rel}", flush=True)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(f"{BASE}/{rel}", timeout=600) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    tmp.rename(dest)


def fetch():
    get(".zmetadata", RAW / "zmetadata.json")
    meta = json.loads((RAW / "zmetadata.json").read_text())["metadata"]
    for v in VARS3 + VARS2 + COORDS:
        nd = len(meta[f"{v}/.zarray"]["shape"])
        get(f"{v}/" + ".".join(["0"] * nd), RAW / f"{v}.chunk")
    (RAW / "DOWNLOADED").write_text(datetime.date.today().isoformat() + "\n" + BASE + "\n")


def read(v):
    import numcodecs
    meta = json.loads((RAW / "zmetadata.json").read_text())["metadata"]
    za = meta[f"{v}/.zarray"]
    assert za["chunks"] == za["shape"] and za["order"] == "C" and not za.get("filters")
    raw = numcodecs.get_codec(za["compressor"]).decode((RAW / f"{v}.chunk").read_bytes())
    x = np.frombuffer(raw, dtype=np.dtype(za["dtype"])).reshape(za["shape"])
    fill = za.get("fill_value")
    x = x.astype(float)
    if isinstance(fill, (int, float)) and fill is not None:
        x[x == fill] = np.nan
    return x


def derive():
    doy = read("dayofyear").astype(int)
    lev, lat, lon = read("level"), read("latitude"), read("longitude")
    ends = np.cumsum([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    month = np.searchsorted(ends, doy, side="left")  # doy 1..365 -> 0..11; 366 -> 12 (dropped)
    out = {"level": lev, "lat": lat, "lon": lon}
    for v, key in zip(VARS3 + VARS2, ["t", "q", "rh", "tcwv", "sp"]):
        x = read(v).mean(axis=0)  # mean over the 4 hours -> (doy, [level], lon, lat)
        m = np.stack([x[month == k].mean(axis=0) for k in range(12)])
        out[key] = np.swapaxes(m, -1, -2).astype(np.float32)  # -> (..., lat, lon)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **out)
    g = np.cos(np.radians(lat))[:, None]
    print(f"wrote {OUT}: levels {lev.tolist()}, lat {lat[0]:.2f}..{lat[-1]:.2f}, "
          f"global annual tcwv {float((out['tcwv'].mean(0) * g).sum() / (g.sum() * len(lon))):.2f} kg m-2")


if __name__ == "__main__":
    {"fetch": fetch, "derive": derive}[sys.argv[1]]()
