"""ERA5 surface stress over the ocean, zonal means, sampled from the public ARCO-ERA5 copy
(owner decision on question 31, 2026-12-12, step 4: compare the runs' trade stress with ERA5).

    .venv/bin/python -I tools/era5_stress.py fetch     # reference/raw/era5_stress/samples.npz
    .venv/bin/python -I tools/era5_stress.py show

Source: ARCO-ERA5 (Carver, R. W., and Merose, A., 2023: ARCO-ERA5: An Analysis-Ready Cloud-Optimized
Reanalysis Dataset. 22nd Conf. on AI for Env. Science, Denver, CO, Amer. Meteor. Soc., 4A.1; citation
checked on 2026-12-12 against the README of github.com/google-research/arco-era5), hourly, 0.25°, public bucket over HTTPS, no
account: https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3
Variable mean_eastward_turbulent_surface_stress (metss, N m⁻², the stress on the surface, positive
eastward, mean over the hour). Hersbach et al. (2020), QJRMS 146, 1999-2049. Copernicus licence.

**Sampling (an estimate, not a full climatology):** the years 1991, 1994, ..., 2018 (those of
tools/era5_strat.py), days 5, 15 and 25 of each month, one hour per day, rotating through 00, 06, 12
and 18 UTC: 360 hourly fields. Each is reduced to its zonal mean over ocean cells (land_sea_mask
< 0.5, all longitudes) and the field is not kept. The standard error of the annual mean comes from the
spread of the 10 annual means.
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
VAR = "mean_eastward_turbulent_surface_stress"
YEARS = list(range(1991, 2019, 3))


def chunk(var, idx, za):
    import numcodecs
    with urllib.request.urlopen(f"{BASE}/{var}/{idx}.0.0", timeout=300) as r:
        raw = r.read()
    x = np.frombuffer(numcodecs.get_codec(za["compressor"]).decode(raw), dtype=za["dtype"])
    return x.reshape(za["shape"][1:]).astype(float)


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"{BASE}/.zmetadata", timeout=300) as r:
        meta = json.loads(r.read())["metadata"]
    assert meta["time/.zattrs"]["units"] == "hours since 1900-01-01 00:00:00"
    za = meta[f"{VAR}/.zarray"]
    t0 = datetime.datetime(1900, 1, 1)
    when = []
    for y in YEARS:
        for m in range(1, 13):
            for d in (5, 15, 25):
                when.append(datetime.datetime(y, m, d, 6 * (len(when) % 4)))
    hour = lambda t: int((t - t0).total_seconds() // 3600)
    ocean = chunk("land_sea_mask", hour(when[0]), meta["land_sea_mask/.zarray"]) < 0.5

    def one(t):
        x = chunk(VAR, hour(t), za)
        assert np.isfinite(x).all(), t
        return np.where(ocean, x, 0).sum(axis=1) / np.maximum(ocean.sum(axis=1), 1)

    with cf.ThreadPoolExecutor(6) as ex:
        z = np.array(list(ex.map(one, when)))
    np.savez(RAW / "samples.npz", z=z, lat=90 - 0.25 * np.arange(721), n_ocean=ocean.sum(axis=1),
             year=[t.year for t in when], month=[t.month for t in when])
    (RAW / "DOWNLOADED").write_text(f"{datetime.date.today()}\n{BASE}/{VAR}\n")
    print("samples", z.shape)


def profile():
    """(lat, annual-mean ocean zonal-mean τ_x, its standard error)."""
    s = np.load(RAW / "samples.npz")
    years = np.array([s["z"][s["year"] == y].mean(axis=0) for y in YEARS])
    return s["lat"], years.mean(axis=0), years.std(axis=0, ddof=1) / np.sqrt(len(YEARS))


def show():
    lat, m, e = profile()
    for la in range(-50, 51, 5):
        k = np.argmin(np.abs(lat - la))
        print(f"{la:4d}  {m[k]:+.4f} ± {e[k]:.4f}")


if __name__ == "__main__":
    {"fetch": fetch, "show": show}[sys.argv[1]]()
