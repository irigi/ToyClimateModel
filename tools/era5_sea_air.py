#!/usr/bin/env python3
"""ERA5 monthly climatology at 1.5 degrees for tools/sea_air.py (docs/plans/sea-air-dryness.md).

    .venv/bin/python -I tools/era5_sea_air.py [OUT.npz]

Source: WeatherBench 2 (Rasp et al. 2024), ERA5 hourly climatology 1990-2019 (Hersbach et al. 2020), 4 times a day,
240 x 121 with poles, Copernicus licence, read over HTTPS without an account. Each block is decoded in memory, summed by
calendar month (day-of-year 1-365 of a 365-day year, as tools/era5_wb2.py) and dropped; only monthly means are written:
q, t, w (omega) [month, level, lat, lon] at 400-1000 hPa and sp, lhf (as stored) [month, lat, lon], latitude south to north.
"""
import json
import pathlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numcodecs.blosc as blosc
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ("https://storage.googleapis.com/weatherbench2/datasets/era5-hourly-climatology/"
        "1990-2019_6h_240x121_equiangular_with_poles_conservative.zarr")
V3 = {"q": "specific_humidity", "t": "temperature", "w": "vertical_velocity"}
V2 = {"sp": "surface_pressure", "lhf": "mean_surface_latent_heat_flux"}
MONTH = np.repeat(np.arange(12), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])


def get(rel):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(f"{BASE}/{rel}", timeout=300) as r:
                return r.read()
        except OSError:
            if attempt == 4:
                raise


def coord(name, dtype):
    return np.frombuffer(blosc.decompress(get(f"{name}/0")), dtype)


def main():
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out/sea-air/era5_monthly.npz"
    meta = json.loads(get(".zmetadata"))["metadata"]
    level, lat, lon = coord("level", "<i8"), coord("latitude", "<f8"), coord("longitude", "<f8")
    assert (np.diff(lat) > 0).all() and level[-1] == 1000
    res = {"level": level[6:].astype(float), "lat": lat, "lon": lon}
    for key, name in {**V3, **V2}.items():
        three = key in V3
        z = meta[f"{name}/.zarray"]
        assert z["chunks"] == ([4, 30, 3, 240, 121] if three else [4, 30, 240, 121]) and z["order"] == "C"
        acc, cnt = np.zeros((12, 13 if three else 1, 121, 240)), np.zeros(12)

        def one(job):
            d, c = job
            x = np.frombuffer(blosc.decompress(get(f"{name}/0.{d}." + (f"{c}." if three else "") + "0.0")), "<f4")
            return d, c, x.reshape(4, 30, 3 if three else 1, 240, 121).astype(float).mean(0)

        with ThreadPoolExecutor(3) as ex:
            for d, c, x in ex.map(one, [(d, c) for d in range(13) for c in ((2, 3, 4) if three else (0,))]):
                for i in range(30):
                    n = 30 * d + i
                    if n < 365:
                        k = slice(3 * c, min(3 * c + 3, 13)) if three else slice(0, 1)
                        acc[MONTH[n], k] += x[i, : k.stop - k.start].transpose(0, 2, 1)
                        cnt[MONTH[n]] += c in (0, 2)
        mean = acc / cnt[:, None, None, None]
        res[key] = (mean[:, 6:] if three else mean[:, 0]).astype(np.float32)
        assert np.isfinite(res[key]).all(), key
        print(key, "done", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **res)


if __name__ == "__main__":
    main()
