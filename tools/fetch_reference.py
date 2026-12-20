#!/usr/bin/env python3
"""Earth reference data for the `earth_amip` scorecard and case (SPEC.md §9.5.3).

    .venv/bin/python -I tools/fetch_reference.py [--download-only] [--truncations 21 42]
    .venv/bin/python -I tools/fetch_reference.py --only etopo2022_60s   # optional sources

Optional sources (`OPTIONAL`, downloaded only when named with `--only`):

- `etopo2022_60s`: ETOPO 2022 surface elevation, 60 arc-seconds, as the GeoTIFF NOAA
  distributes (466 MB); a real GDAL-written GeoTIFF for the world import of P10 (G3b,
  `toyclim world import --format geotiff`), and the top of the ice sheets for `--landice`.
- `etopo2022_60s_bed`: ETOPO 2022 bedrock elevation (beneath the ice sheets), 60 arc-seconds,
  GeoTIFF; with the surface it gives the land-ice map of `--landice`.

`--landice` (coordinator ruling R8, 2026-12-20) downloads both ETOPO 2022 grids and writes
`t<N>/land_ice.npy`: the land-ice fraction of each Gaussian cell's land, float32 (nlat, nlon),
for the case key `[surface.land] ice`. A 60″ pixel is ice where surface − bedrock > 0 and land
where surface > 0; the fraction is the area-weighted share of the cell's land pixels that are
ice (0 where a cell has no land pixel). Beside it `t<N>/land_ice.json` (the map's header):
sources, URLs, version, citation, download dates, the rule, and the ice areas.

Downloads public data with fixed URLs (no account) into `reference/raw/<source>/`, then
writes regridded arrays to `reference/derived/`:

- `t<N>/<field>.npy`: monthly (12, nlat, nlon) or static (nlat, nlon) float32 maps on the
  model's Gaussian grid for truncation N (rows north to south, column k at longitude
  2πk/nlon, the layout of the model's climatology output);
- `earth_heightmap.npy`: ETOPO5 elevation [m] as an equirectangular heightmap for the
  model's `geography` key (row 0 at 90°N, column 0 at 0°E; ≤ 0 is ocean);
- `earth_crust1_continental.npy`: CRUST1.0 crustal type as continental (1) or oceanic (0) on its
  1° grid (180, 360), row 0 at 89.5°N, column 0 centred at 0.5°E (P10 G2: the crust type of
  Earth's moment); `--crust1` downloads and writes only this (with its note raw/crust1_type/SOURCE.md);
- `SOURCES.md`: URL, download date, citation and licence of every source.
- CERES EBAF TOA fluxes, CRE and cloud area (`*_ceres.npy`, monthly), for the P4 cloud
  comparison (`tools/cre_bands.py`).
- `t<N>/potveg_*.npy`: Ramankutty & Foley (1999) potential vegetation as forest / grass /
  desert (PV; class table in `docs/papers/potveg_rf99.md`): `potveg_frac` (3, nlat, nlon)
  fractions of each cell's classified area, `potveg_class` its majority (0 none, 1 forest,
  2 grass, 3 desert), `potveg_classified_area` the cell's share of all classified area, and the
  `_open_desert` variants (open shrubland counted as desert) and `_claussen` (Claussen 1998's
  grouping: savanna and dense shrubland as forest; reported only). `--potveg` fetches the source
  alone (with its note `raw/potveg_rf99/SOURCE.md`) and makes only these.
- IBTrACS v04r01 tropical cyclone best tracks since 1980 (raw netCDF only, read by
  `tools/storm_stats.py`; `--only ibtracs` fetches it alone).

Regridding: the source is interpolated bilinearly (periodic in longitude) onto a 0.25°
grid, then box-averaged onto the Gaussian cells (cell edges from the Gaussian weights,
area-weighted), the same binning as the model's heightmap reader. Missing values (land in
the SST and sea-ice data) are first filled by repeated neighbour averaging, so that cells
with some land carry the SST of the nearby ocean. The Köppen map is categorical: each
Gaussian cell takes the majority class of its land pixels.

The script sends nothing but the HTTP requests for these files.
"""
import argparse
import datetime
import pathlib
import shutil
import urllib.request
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "reference" / "raw"
DERIVED = ROOT / "reference" / "derived"
PSL = "https://downloads.psl.noaa.gov/Datasets"

# name -> (url, file name, citation, licence)
OPTIONAL = {"etopo2022_60s", "etopo2022_60s_bed"}
SOURCES = {
    "gpcp": (
        f"{PSL}/gpcp/precip.mon.ltm.1991-2020.nc", "precip.mon.ltm.1991-2020.nc",
        "Adler, R.F. et al. (2018): The Global Precipitation Climatology Project (GPCP) "
        "monthly analysis (new version 2.3) and a review of 2017 global precipitation. "
        "Atmosphere 9, 138. Long-term monthly means 1991-2020 from NOAA PSL.",
        "public domain (NOAA PSL)"),
    "ncep_air2m": (
        f"{PSL}/ncep.reanalysis.derived/surface_gauss/air.2m.mon.ltm.1991-2020.nc",
        "air.2m.mon.ltm.1991-2020.nc",
        "Kalnay, E. et al. (1996): The NCEP/NCAR 40-year reanalysis project. Bull. Amer. "
        "Meteor. Soc. 77, 437-471. 2 m air temperature, long-term monthly means 1991-2020.",
        "public domain (NOAA PSL)"),
    "ncep_hgt_gauss": (
        f"{PSL}/ncep.reanalysis.derived/surface_gauss/hgt.sfc.gauss.nc", "hgt.sfc.gauss.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis model orography on its T62 Gaussian "
        "grid (the orography of the 2 m temperature).",
        "public domain (NOAA PSL)"),
    "ncep_slp": (
        f"{PSL}/ncep.reanalysis.derived/surface/slp.mon.ltm.1991-2020.nc",
        "slp.mon.ltm.1991-2020.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis sea-level pressure, long-term monthly "
        "means 1991-2020.",
        "public domain (NOAA PSL)"),
    "ncep_uwnd": (
        f"{PSL}/ncep.reanalysis.derived/pressure/uwnd.mon.ltm.1991-2020.nc",
        "uwnd.mon.ltm.1991-2020.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis zonal wind on pressure levels, "
        "long-term monthly means 1991-2020.",
        "public domain (NOAA PSL)"),
    "ncep_uflx": (
        f"{PSL}/ncep.reanalysis.derived/surface_gauss/uflx.sfc.mon.ltm.1991-2020.nc",
        "uflx.sfc.mon.ltm.1991-2020.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis zonal momentum flux at the surface (T62 "
        "Gaussian grid), long-term monthly means 1991-2020 (owner decision of 2026-12-06, "
        "step 1c: the trade-wind stress).",
        "public domain (NOAA PSL)"),
    "ncep_land": (
        f"{PSL}/ncep.reanalysis/surface_gauss/land.sfc.gauss.nc", "land.sfc.gauss.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis land-sea mask on its T62 Gaussian grid "
        "(the ocean points of ncep_uflx).",
        "public domain (NOAA PSL)"),
    "oisst_sst": (
        f"{PSL}/noaa.oisst.v2/sst.ltm.1991-2020.nc", "sst.ltm.1991-2020.nc",
        "Reynolds, R.W. et al. (2002): An improved in situ and satellite SST analysis for "
        "climate. J. Climate 15, 1609-1625. NOAA OI SST V2, long-term monthly means "
        "1991-2020.",
        "public domain (NOAA PSL)"),
    "oisst_icec": (
        f"{PSL}/noaa.oisst.v2/icec.ltm.1991-2020.nc", "icec.ltm.1991-2020.nc",
        "Reynolds et al. (2002), NOAA OI SST V2 sea-ice concentration, long-term monthly "
        "means 1991-2020.",
        "public domain (NOAA PSL)"),
    "oisst_lsmask": (
        f"{PSL}/noaa.oisst.v2/lsmask.nc", "lsmask.nc",
        "Reynolds et al. (2002), NOAA OI SST V2 land-sea mask.",
        "public domain (NOAA PSL)"),
    "snowcover": (
        f"{PSL}/snowcover/snowcover.mon.ltm.nc", "snowcover.mon.ltm.nc",
        "Robinson, D.A., Estilow, T.W. and NOAA CDR Program: NOAA Climate Data Record of "
        "Northern Hemisphere snow cover extent (Rutgers), long-term monthly means as "
        "distributed by NOAA PSL.",
        "public domain (NOAA PSL)"),
    "etopo5": (
        "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO5/TOPO/ETOPO5/ETOPO5.DAT",
        "ETOPO5.DAT",
        "NOAA National Geophysical Data Center (1988): Data Announcement 88-MGG-02, "
        "Digital relief of the surface of the Earth (ETOPO5), 5 arc-minute grid.",
        "public domain (NOAA NCEI)"),
    "crust1_type": (
        "https://igppweb.ucsd.edu/~gabi/crust1/crust1.0-addon.tar.gz", "crust1.0-addon.tar.gz",
        "Laske, G., Masters, G., Ma, Z. and Pasyanos, M. (2013): Update on CRUST1.0 - A 1-degree "
        "Global Model of Earth's Crust. Geophys. Res. Abstracts 15, EGU2013-2658; "
        "http://igppweb.ucsd.edu/~gabi/rem.html (crustal type add-on, CNtype1-1.txt).",
        "no licence stated; free download, citation requested (not redistributed here)"),
    "etopo2022_60s": (
        "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/60s_surface_elev_gtif/"
        "ETOPO_2022_v1_60s_N90W180_surface.tif",
        "ETOPO_2022_v1_60s_N90W180_surface.tif",
        "NOAA National Centers for Environmental Information (2022): ETOPO 2022 15 Arc-Second "
        "Global Relief Model. doi:10.25921/fd45-gt74 (60 arc-second surface elevation GeoTIFF).",
        "public domain (NOAA NCEI)"),
    "etopo2022_60s_bed": (
        "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/60s_bed_elev_gtif/"
        "ETOPO_2022_v1_60s_N90W180_bed.tif",
        "ETOPO_2022_v1_60s_N90W180_bed.tif",
        "NOAA National Centers for Environmental Information (2022): ETOPO 2022 15 Arc-Second "
        "Global Relief Model. doi:10.25921/fd45-gt74 (version 1, 60 arc-second bedrock "
        "elevation beneath the ice sheets, GeoTIFF).",
        "public domain (NOAA NCEI)"),
    "beck_kg": (
        "https://ndownloader.figshare.com/files/12407516", "Beck_KG_V1.zip",
        "Beck, H.E., Zimmermann, N.E., McVicar, T.R., Vergopolan, N., Berg, A. and Wood, "
        "E.F. (2018): Present and future Köppen-Geiger climate classification maps at 1-km "
        "resolution. Sci. Data 5, 180214. doi:10.6084/m9.figshare.6396959 (present "
        "1980-2016, 0.5° map).",
        "CC BY 4.0"),
    "ceres_ebaf": (
        "https://zenodo.org/api/records/10426438/files/CERES_EBAF_Ed4.1_2001-2020.nc/content",
        "CERES_EBAF_Ed4.1_2001-2020.nc",
        "Loeb, N.G. et al. (2018): Clouds and the Earth's Radiant Energy System (CERES) "
        "Energy Balanced and Filled (EBAF) top-of-atmosphere (TOA) Edition-4.0 data "
        "product. J. Climate 31, 895-918. Data: CERES EBAF TOA and Surface Edition 4.1, "
        "doi:10.5067/TERRA-AQUA/CERES/EBAF_L3B.004.1 (NASA LaRC ASDC), monthly means "
        "2001-2020 as extracted by T. Eidhammer (NCAR), Zenodo doi:10.5281/zenodo.10426438 "
        "(the NASA copy needs an Earthdata login).",
        "CC BY 4.0 (Zenodo extract); NASA data, no restrictions"),
    # Owner decision of 2026-12-07, step 1b (clear-sky OLR, CERES against RRTMG): a second
    # reanalysis, daily columns, and the greenhouse gases of the CERES period. Raw only.
    "ncep2_air_p": (
        f"{PSL}/ncep.reanalysis2.derived/LTMs/pressure/air.mon.ltm.1991-2020.nc",
        "air.mon.ltm.1991-2020.nc",
        "Kanamitsu, M. et al. (2002): NCEP-DOE AMIP-II Reanalysis (R-2). Bull. Amer. Meteor. "
        "Soc. 83, 1631-1643. Air temperature on pressure levels, long-term monthly means "
        "1991-2020.",
        "public domain (NOAA PSL)"),
    "ncep2_rhum_p": (
        f"{PSL}/ncep.reanalysis2.derived/LTMs/pressure/rhum.mon.ltm.1991-2020.nc",
        "rhum.mon.ltm.1991-2020.nc",
        "Kanamitsu et al. (2002), NCEP-DOE Reanalysis 2 relative humidity on pressure levels, "
        "long-term monthly means 1991-2020 (R-2 has no specific humidity on pressure levels).",
        "public domain (NOAA PSL)"),
    "ncep_daily_air_2015": (
        f"{PSL}/ncep.reanalysis.dailyavgs/pressure/air.2015.nc", "air.2015.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis daily-mean air temperature on pressure "
        "levels, 2015 (with reference/raw/ncep_daily_p/shum.2015.nc).",
        "public domain (NOAA PSL)"),
    "ncep_skt": (
        f"{PSL}/ncep.reanalysis.derived/surface_gauss/skt.sfc.mon.ltm.1991-2020.nc",
        "skt.sfc.mon.ltm.1991-2020.nc",
        "Kalnay et al. (1996), NCEP/NCAR reanalysis skin temperature (T62 Gaussian grid), "
        "long-term monthly means 1991-2020.",
        "public domain (NOAA PSL)"),
    "gml_co2": (
        "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_gl.txt", "co2_annmean_gl.txt",
        "Lan, X., Tans, P. and Thoning, K.W.: Trends in globally-averaged CO2 determined from "
        "NOAA Global Monitoring Laboratory measurements (annual global means).",
        "public domain (NOAA GML)"),
    "gml_ch4": (
        "https://gml.noaa.gov/webdata/ccgg/trends/ch4/ch4_annmean_gl.txt", "ch4_annmean_gl.txt",
        "Lan, X., Thoning, K.W. and Dlugokencky, E.J.: Trends in globally-averaged CH4, N2O "
        "and SF6 determined from NOAA Global Monitoring Laboratory measurements (CH4).",
        "public domain (NOAA GML)"),
    "gml_n2o": (
        "https://gml.noaa.gov/webdata/ccgg/trends/n2o/n2o_annmean_gl.txt", "n2o_annmean_gl.txt",
        "Lan, Thoning and Dlugokencky, NOAA GML trends (N2O annual global means).",
        "public domain (NOAA GML)"),
    "gml_cfc11": (
        "https://gml.noaa.gov/aftp/data/hats/cfcs/cfc11/combined/HATS_global_F11.txt",
        "HATS_global_F11.txt",
        "Montzka, S.A. et al., NOAA GML HATS combined data set, CFC-11 global means.",
        "public domain (NOAA GML)"),
    "gml_cfc12": (
        "https://gml.noaa.gov/aftp/data/hats/cfcs/cfc12/combined/HATS_global_F12.txt",
        "HATS_global_F12.txt",
        "Montzka et al., NOAA GML HATS combined data set, CFC-12 global means.",
        "public domain (NOAA GML)"),
    "gml_ccl4": (
        "https://gml.noaa.gov/aftp/data/hats/solvents/CCl4/combined/HATS_global_CCl4.txt",
        "HATS_global_CCl4.txt",
        "Montzka et al., NOAA GML HATS combined data set, CCl4 global means.",
        "public domain (NOAA GML)"),
    "potveg_rf99": (
        "https://sage-public-files.s3.amazonaws.com/global-potential-vegetation/potveg_nc.tar.gz",
        "potveg_nc.tar.gz",
        "Ramankutty, N. and Foley, J.A. (1999): Estimating historical changes in global land "
        "cover: croplands from 1700 to 1992. Global Biogeochemical Cycles 13(4), 997-1027, "
        "doi:10.1029/1999GB900046. SAGE global potential vegetation, 0.5 deg (vegtype_0.5.nc).",
        "free download (SAGE dataset index); no licence text found"),
    "ibtracs": (
        "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-"
        "stewardship-ibtracs/v04r01/access/netcdf/IBTrACS.since1980.v04r01.nc",
        "IBTrACS.since1980.v04r01.nc",
        "Knapp, K. R., Kruk, M. C., Levinson, D. H., Diamond, H. J. & Neumann, C. J. (2010): "
        "The International Best Track Archive for Climate Stewardship (IBTrACS): unifying "
        "tropical cyclone best track data. Bull. Amer. Meteor. Soc. 91, 363-376, "
        "doi:10.1175/2009BAMS2755.1. Data: Gahtan, J. et al. (2024): IBTrACS Project, "
        "Version 4r01, subset since 1980, NOAA NCEI, doi:10.25921/82ty-9e16.",
        "publicly available from NOAA NCEI (no licence stated; citation requested)"),
}

# Ramankutty & Foley (1999) classes 1..15 -> 1 forest, 2 grass, 3 desert, 0 left out
# (15 polar desert/rock/ice). Table and reasons: docs/papers/potveg_rf99.md (written before
# any model map). POTVEG_OPEN_AS_DESERT: the sensitivity with 12 (open shrubland) as desert.
POTVEG_CLASS = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1,
                9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 3, 15: 0}


def download(names, force=False):
    for name in names:
        url, fname, _, _ = SOURCES[name]
        d = RAW / name
        d.mkdir(parents=True, exist_ok=True)
        f = d / fname
        if f.exists() and not force:
            continue
        print(f"download {url}")
        tmp = f.with_suffix(f.suffix + ".part")
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as out:
            shutil.copyfileobj(r, out)
        tmp.rename(f)
        (d / "DOWNLOADED").write_text(datetime.date.today().isoformat() + "\n")


def raw(name):
    return RAW / name / SOURCES[name][1]


# ---------------------------------------------------------------------------------------
# grids and regridding


def gaussian_grid(trunc):
    """(lat [rad, north to south], lon [rad], mu edges north to south) of the model grid."""
    nlat = {21: 32, 42: 64, 63: 96, 85: 128}[trunc]
    nlon = 2 * nlat
    x, w = np.polynomial.legendre.leggauss(nlat)
    mu = x[::-1]
    w = w[::-1]
    edges = np.concatenate([[1.0], 1.0 - np.cumsum(w)])
    edges[-1] = -1.0
    return np.arcsin(mu), 2 * np.pi * np.arange(nlon) / nlon, edges


FINE = 0.25  # degrees


def fine_grid():
    lat = 90 - FINE * (np.arange(int(180 / FINE)) + 0.5)
    lon = FINE * (np.arange(int(360 / FINE)) + 0.5)
    return lat, lon


def to_fine(field, lat, lon):
    """Bilinear interpolation of field[..., lat, lon] (lon in degrees, any start, regular)
    onto the 0.25° grid; latitudes outside the source range take the edge row."""
    lat = np.asarray(lat, float)
    lon = np.mod(np.asarray(lon, float), 360.0)
    order = np.argsort(lon)
    lon = lon[order]
    field = field[..., order]
    if lat[0] > lat[-1]:
        lat = lat[::-1]
        field = field[..., ::-1, :]
    flat, flon = fine_grid()
    # latitude weights
    jy = np.clip(np.searchsorted(lat, flat) - 1, 0, len(lat) - 2)
    ty = np.clip((flat - lat[jy]) / (lat[jy + 1] - lat[jy]), 0.0, 1.0)
    # periodic longitude
    lonx = np.concatenate([lon, [lon[0] + 360.0]])
    fx = np.concatenate([field, field[..., :1]], axis=-1)
    flon_w = np.where(flon < lonx[0], flon + 360.0, flon)
    ix = np.clip(np.searchsorted(lonx, flon_w) - 1, 0, len(lonx) - 2)
    tx = (flon_w - lonx[ix]) / (lonx[ix + 1] - lonx[ix])
    a = fx[..., jy, :]
    rows = a[..., :, ix] * (1 - tx) + a[..., :, ix + 1] * tx
    b = fx[..., jy + 1, :]
    rows1 = b[..., :, ix] * (1 - tx) + b[..., :, ix + 1] * tx
    return rows * (1 - ty)[:, None] + rows1 * ty[:, None]


def bin_index(src_lat_deg, src_lon_deg, trunc):
    """Gaussian cell (j, k) of every pixel of an equirectangular grid, and its area weight."""
    _, glon, edges = gaussian_grid(trunc)
    nlat, nlon = len(edges) - 1, len(glon)
    mu = np.sin(np.radians(src_lat_deg))
    j = np.clip(np.searchsorted(-edges, -mu, side="right") - 1, 0, nlat - 1)
    dl = 2 * np.pi / nlon
    k = (np.floor((np.radians(src_lon_deg) + 0.5 * dl) / dl).astype(int)) % nlon
    w = np.cos(np.radians(src_lat_deg))
    return j, k, w, nlat, nlon


def box_average(fine, trunc, lat=None, lon=None, mask=None):
    """Area-weighted mean of fine[..., lat, lon] over each Gaussian cell. `mask` (lat, lon)
    selects contributing pixels; cells with none get NaN."""
    if lat is None:
        lat, lon = fine_grid()
    j, k, w, nlat, nlon = bin_index(lat, lon, trunc)
    cell = (j[:, None] * nlon + k[None, :]).ravel()
    ww = np.broadcast_to(w[:, None], (len(lat), len(lon))).ravel()
    if mask is not None:
        ww = ww * mask.ravel()
    wsum = np.bincount(cell, ww, nlat * nlon)
    lead = fine.shape[:-2]
    flat = fine.reshape(-1, len(lat) * len(lon))
    out = np.array([np.bincount(cell, ww * f, nlat * nlon) for f in flat])
    with np.errstate(invalid="ignore", divide="ignore"):
        out = out / wsum
    return out.reshape(lead + (nlat, nlon))


def majority(classes, lat, lon, trunc, nclass):
    """Majority class (ignoring 0 = no data) of the pixels in each Gaussian cell; 0 where
    a cell has no classified pixel. Also returns the classified-area fraction."""
    j, k, w, nlat, nlon = bin_index(lat, lon, trunc)
    cell = (j[:, None] * nlon + k[None, :]).ravel()
    ww = np.broadcast_to(w[:, None], classes.shape).ravel()
    c = classes.ravel().astype(int)
    hist = np.zeros((nlat * nlon, nclass + 1))
    np.add.at(hist, (cell, c), ww)
    total = hist.sum(axis=1)
    best = hist[:, 1:].argmax(axis=1) + 1
    best[hist[:, 1:].sum(axis=1) == 0] = 0
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = hist[:, 1:].sum(axis=1) / total
    return best.reshape(nlat, nlon), frac.reshape(nlat, nlon)


def fill_missing(field, iters=2000):
    """Fill NaNs of field[..., lat, lon] by repeated averaging of the 4 neighbours (periodic
    in longitude); known values are kept."""
    f = field.copy()
    miss = np.isnan(f)
    if not miss.any():
        return f
    f[miss] = np.nanmean(field)
    for _ in range(iters):
        up = np.concatenate([f[..., :1, :], f[..., :-1, :]], axis=-2)
        dn = np.concatenate([f[..., 1:, :], f[..., -1:, :]], axis=-2)
        avg = 0.25 * (up + dn + np.roll(f, 1, -1) + np.roll(f, -1, -1))
        f[miss] = avg[miss]
    return f


# ---------------------------------------------------------------------------------------
# readers


def nc(name, var):
    import netCDF4

    with netCDF4.Dataset(raw(name)) as d:
        v = d.variables[var]
        v.set_auto_maskandscale(True)
        data = np.ma.filled(v[:].astype(np.float64), np.nan)
        lat = np.asarray(d.variables["lat"][:], float)
        lon = np.asarray(d.variables["lon"][:], float)
        extra = {}
        if "level" in d.variables:
            extra["level"] = np.asarray(d.variables["level"][:], float)
        units = getattr(v, "units", "")
    return data, lat, lon, extra, units


def etopo5():
    """ETOPO5 as (2160, 4320) float32, row 0 at 90°N, column 0 at 0°E (big-endian int16)."""
    h = np.fromfile(raw("etopo5"), dtype=">i2").reshape(2160, 4320).astype(np.float32)
    lat = 90 - (np.arange(2160) + 0.5) / 12.0
    lon = (np.arange(4320) + 0.5) / 12.0
    return h, lat, lon


# CRUST1.0 crustal types counted as oceanic (CNtype1_key.txt): A1 normal oceanic, A0 oceans 3 Myr
# and younger, B- melt-affected oceanic crust and oceanic plateaus, V1 inactive ridge (Alpha Ridge),
# Y3 Caspian Sea oceanic. Every other type (shields, platforms, orogens, arcs, rifts, extended crust,
# shelves C-, slopes and margins S-, T-, U-, thinned Red Sea V2, plateau with continental crust W-,
# Caspian depression Y1, Black Sea Y2) is continental: an assumption for the transitional types.
CRUST1_OCEANIC = ("A1", "A0", "B-", "V1", "Y3")


def crust1_continental():
    """CRUST1.0 crust type, 1 = continental, as (180, 360) float32, row 0 at 89.5°N, column 0 at 0.5°E.

    The file runs from 89.5°N / 179.5°W, longitude the inner loop (readme of the add-on)."""
    import tarfile

    with tarfile.open(raw("crust1_type")) as t:
        # (the archive also holds macOS "._" metadata files of the same names)
        name = [n for n in t.getnames()
                if n.endswith("CNtype1-1.txt") and not pathlib.Path(n).name.startswith("._")][0]
        text = t.extractfile(name).read().decode()
    codes = np.array([line.split() for line in text.splitlines() if line.strip()])
    assert codes.shape == (180, 360), codes.shape
    cont = (~np.isin(codes, CRUST1_OCEANIC)).astype(np.float32)
    # column 0 is centred at 179.5°W; roll so that it is centred at 0.5°E
    return np.roll(cont, -180, axis=1)


def write_crust1():
    DERIVED.mkdir(parents=True, exist_ok=True)
    c = crust1_continental()
    np.save(DERIVED / "earth_crust1_continental.npy", c)
    lat = 89.5 - np.arange(180)
    print(f"earth_crust1_continental.npy {c.shape}, continental area share "
          f"{np.average(c.mean(axis=1), weights=np.cos(np.radians(lat))):.3f}")


def beck_kg():
    """Beck et al. (2018) present-day 0.5° map: (classes 0..30, lat, lon), 0 = sea."""
    from PIL import Image

    z = zipfile.ZipFile(raw("beck_kg"))
    name = [n for n in z.namelist() if n.endswith("present_0p5.tif")][0]
    d = RAW / "beck_kg" / "extract"
    d.mkdir(exist_ok=True)
    tif = d / pathlib.Path(name).name
    if not tif.exists():
        tif.write_bytes(z.read(name))
    a = np.array(Image.open(tif))
    nlat, nlon = a.shape
    lat = 90 - (np.arange(nlat) + 0.5) * 180.0 / nlat
    lon = -180 + (np.arange(nlon) + 0.5) * 360.0 / nlon
    # roll so that column 0 starts at 0°E
    shift = nlon // 2
    return np.roll(a, -shift, axis=1), lat, np.mod(np.roll(lon, -shift), 360.0)


def potveg():
    """Ramankutty & Foley (1999) 0.5° classes (lat, lon), 0 = no data; lat/lon in degrees,
    column 0 at 0°E."""
    import tarfile
    import netCDF4

    d = RAW / "potveg_rf99" / "extract"
    nc_file = d / "vegtype_0.5.nc"
    if not nc_file.exists():
        d.mkdir(exist_ok=True)
        with tarfile.open(raw("potveg_rf99")) as t:
            m = t.getmember("vegtype_0.5.nc")
            t.extract(m, d, filter="data")
    with netCDF4.Dataset(nc_file) as f:
        v = np.ma.filled(f.variables["vegtype"][0, 0].astype(np.float64), 0.0)
        lat = np.asarray(f.variables["latitude"][:], float)
        lon = np.asarray(f.variables["longitude"][:], float)
    v[(v < 1) | (v > 15)] = 0
    c = v.astype(int)
    order = np.argsort(np.mod(lon, 360.0))
    return c[:, order], lat, np.mod(lon, 360.0)[order]


def potveg_maps(truncs):
    """Forest/grass/desert fractions of the classified area of each Gaussian cell, its
    majority class, and the check of the class areas against the 0.5° source (within 2 %
    of land, guide docs/plans/guides/vegetation-3d.md step 6)."""
    c, lat, lon = potveg()
    w = np.cos(np.radians(lat))[:, None] * np.ones(len(lon))[None, :]
    report = []
    # _claussen: the grouping of Claussen (1998, Table 1): savanna and xerophytic woods/shrub as
    # forest; R&F has no xerophytic class, dense shrubland (11) taken for it (an assumption).
    # Reported only, never the judged score (owner, 2026-12-18).
    variants = {"": {}, "_open_desert": {12: 3}, "_claussen": {9: 1, 11: 1}}
    for tag, change in variants.items():
        open_as_desert = bool(tag)
        table = dict(POTVEG_CLASS)
        table.update(change)
        lut = np.zeros(16, int)
        for k, t in table.items():
            lut[k] = t
        t3 = lut[c]
        src = np.array([(w * (t3 == i)).sum() for i in (1, 2, 3)])
        src = src / src.sum()
        for t in truncs:
            j, k, ww, nlat, nlon = bin_index(lat, lon, t)
            cell = (j[:, None] * nlon + k[None, :]).ravel()
            area = np.zeros((4, nlat * nlon))
            np.add.at(area, (t3.ravel(), cell), w.ravel())
            classified = area[1:].sum(axis=0)
            with np.errstate(invalid="ignore", divide="ignore"):
                frac = area[1:] / classified
            maj = np.where(classified > 0, frac.argmax(axis=0) + 1, 0)
            # share of each class on the grid: majority class, weighted by classified area
            grid = np.array([(classified * (maj == i)).sum() for i in (1, 2, 3)])
            grid = grid / grid.sum()
            d = DERIVED / f"t{t}"
            d.mkdir(parents=True, exist_ok=True)
            np.save(d / f"potveg_frac{tag}.npy",
                    np.nan_to_num(frac).reshape(3, nlat, nlon).astype(np.float32))
            np.save(d / f"potveg_class{tag}.npy", maj.reshape(nlat, nlon).astype(np.int8))
            if not open_as_desert:
                np.save(d / "potveg_classified_area.npy",
                        (classified / classified.sum()).reshape(nlat, nlon).astype(np.float32))
            diff = grid - src
            ok = np.all(np.abs(diff) <= 0.02)
            report.append((tag or "main", t, src, grid, ok))
            print(f"potveg{tag} t{t}: source forest/grass/desert "
                  f"{src[0]:.4f}/{src[1]:.4f}/{src[2]:.4f}, grid majority "
                  f"{grid[0]:.4f}/{grid[1]:.4f}/{grid[2]:.4f}, largest difference "
                  f"{np.abs(diff).max():.4f} of land -> {'PASS' if ok else 'FAIL'} (2 %)")
    return report


# ---------------------------------------------------------------------------------------
# derived fields


EARTH_RADIUS_KM = 6371.0088  # IUGG mean radius, for the ice areas only


def etopo2022_gtif(name):
    """An ETOPO 2022 60″ GeoTIFF as float32 (lat, lon), row 0 north, with the pixel-centre
    latitudes and longitudes [degrees] (cell-registered 10800 × 21600, or grid-registered
    10801 × 21601)."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    with Image.open(raw(name)) as im:
        a = np.asarray(im, dtype=np.float32)
    ny, nx = a.shape
    if (ny, nx) == (10800, 21600):
        lat = 90.0 - (np.arange(ny) + 0.5) / 60.0
        lon = -180.0 + (np.arange(nx) + 0.5) / 60.0
    elif (ny, nx) == (10801, 21601):
        a = a[:, :-1]  # the last column repeats the first (180°E = 180°W)
        lat = 90.0 - np.arange(ny) / 60.0
        lon = -180.0 + np.arange(nx - 1) / 60.0
    else:
        raise SystemExit(f"{raw(name)}: unexpected shape {a.shape}")
    return a, lat, lon


def landice_maps(truncs):
    """`t<N>/land_ice.npy` and its header `t<N>/land_ice.json` (see the module doc)."""
    import json

    srf, lat, lon = etopo2022_gtif("etopo2022_60s")
    bed, lat_b, lon_b = etopo2022_gtif("etopo2022_60s_bed")
    if srf.shape != bed.shape or not (np.array_equal(lat, lat_b) and np.array_equal(lon, lon_b)):
        raise SystemExit("ETOPO 2022 surface and bedrock grids differ")
    dl = np.radians(1.0 / 60.0)
    px_km2 = EARTH_RADIUS_KM ** 2 * dl * dl * np.cos(np.radians(lat))  # per row
    lon2 = lon[None, :]
    # ice areas of the map's rule (ice on land), and for reference of surface - bed > 0 alone
    # (which also catches ocean pixels where the two grids' bathymetry differs) and of land with
    # a larger difference (the sensitivity of the rule to small differences)
    regions = ("antarctica_south_of_60S", "greenland_59_84N_75_10W", "elsewhere")
    tests = {"land_and_diff_gt_0": None, "diff_gt_0_any_pixel": None,
             "land_and_diff_gt_1m": None, "land_and_diff_gt_10m": None,
             "land_and_diff_gt_20m": None}
    areas = {t: {r: 0.0 for r in regions} for t in tests}
    sums = {t: None for t in truncs}
    band = 450
    for r0 in range(0, len(lat), band):
        r1 = min(r0 + band, len(lat))
        s, b = srf[r0:r1], bed[r0:r1]
        ice = (s - b) > 0
        land = s > 0
        la = lat[r0:r1, None]
        a = np.broadcast_to(px_km2[r0:r1, None], ice.shape)
        in_ant = la < -60
        in_grl = (la > 59) & (la < 84) & (lon2 > -75) & (lon2 < -10)
        diff = s - b
        for t, m in (("land_and_diff_gt_0", ice & land), ("diff_gt_0_any_pixel", ice),
                     ("land_and_diff_gt_1m", land & (diff > 1)),
                     ("land_and_diff_gt_10m", land & (diff > 10)),
                     ("land_and_diff_gt_20m", land & (diff > 20))):
            ant = m & in_ant
            grl = m & in_grl
            areas[t]["antarctica_south_of_60S"] += float(a[ant].sum())
            areas[t]["greenland_59_84N_75_10W"] += float(a[grl].sum())
            areas[t]["elsewhere"] += float(a[m & ~ant & ~grl].sum())
        for t in truncs:
            j, k, w, nlat, nlon = bin_index(lat[r0:r1], lon, t)
            cell = (j[:, None] * nlon + k[None, :]).ravel()
            ww = np.broadcast_to(w[:, None], ice.shape).ravel()
            lw = ww * land.ravel()
            acc = np.stack([np.bincount(cell, lw, nlat * nlon),
                            np.bincount(cell, lw * ice.ravel(), nlat * nlon)])
            sums[t] = acc if sums[t] is None else sums[t] + acc
    stamp = {n: (RAW / n / "DOWNLOADED").read_text().strip()
             for n in ("etopo2022_60s", "etopo2022_60s_bed")}
    for t in truncs:
        _, glon, edges = gaussian_grid(t)
        nlat, nlon = len(edges) - 1, len(glon)
        with np.errstate(invalid="ignore", divide="ignore"):
            frac = np.where(sums[t][0] > 0, sums[t][1] / sums[t][0], 0.0)
        frac = np.clip(frac, 0.0, 1.0).reshape(nlat, nlon).astype(np.float32)
        d = DERIVED / f"t{t}"
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "land_ice.npy", frac)
        landf = d / "land.npy"
        cells = None
        if landf.exists():
            lm = np.load(landf) > 0
            cells = {"land_cells": int(lm.sum()), "glacier_cells_ice_ge_0.5": int((lm & (frac >= 0.5)).sum())}
        header = {
            "field": "land-ice fraction of each Gaussian cell's land, float32 (nlat, nlon), row 0 "
                     "north, column k at longitude 2*pi*k/nlon; for [surface.land] ice",
            "rule": "60 arc-second pixel is ice where ETOPO 2022 surface minus bedrock > 0 and "
                    "land where surface > 0; fraction = cos(lat)-weighted share of the cell's "
                    "land pixels that are ice; 0 where the cell has no land pixel",
            "truncation": t,
            "sources": [{"name": n, "url": SOURCES[n][0], "version": "ETOPO 2022 v1, 60 arc-second",
                         "citation": SOURCES[n][2], "licence": SOURCES[n][3],
                         "downloaded": stamp[n]} for n in ("etopo2022_60s", "etopo2022_60s_bed")],
            "ice_area_million_km2": {t: {k: round(v / 1e6, 4) for k, v in r.items()}
                                     for t, r in areas.items()},
            "published_for_comparison": "NSIDC Ice Sheet Quick Facts: Antarctic Ice Sheet almost "
                                        "14 million km2, Greenland Ice Sheet 1.7 million km2",
            "earth_radius_km": EARTH_RADIUS_KM,
            "cells_against_reference_land_npy": cells,
            "written_by": "tools/fetch_reference.py --landice",
        }
        (d / "land_ice.json").write_text(json.dumps(header, indent=1) + "\n")
        print(f"land_ice t{t}: {cells}")
    print(json.dumps(header["ice_area_million_km2"], indent=1))


def derive(truncs):
    DERIVED.mkdir(parents=True, exist_ok=True)
    h, hlat, hlon = etopo5()
    np.save(DERIVED / "earth_heightmap.npy", h)
    write_crust1()
    print(f"earth_heightmap.npy {h.shape}, land fraction "
          f"{np.average((h > 0).mean(axis=1), weights=np.cos(np.radians(hlat))):.3f}")

    kg, klat, klon = beck_kg()

    sea = nc("oisst_lsmask", "mask")[0][0] > 0.5  # OISST: 1 = ocean

    def fine(name, var, scale=1.0, offset=0.0, level=None, fill=False, ocean_only=False):
        data, lat, lon, extra, _ = nc(name, var)
        if level is not None:
            data = data[:, list(extra["level"]).index(level)]
        data = data * scale + offset
        if ocean_only:
            data = np.where(sea, data, np.nan)
        if fill:
            data = fill_missing(data)
        return to_fine(data, lat, lon)

    # Rutgers snow cover covers 0.5-89.5°N only: extend with NaN rows (no data) to 89.5°S
    # so the southern hemisphere is missing rather than copied from the edge row.
    snc, slat, slon, _, _ = nc("snowcover", "snowcover")
    if slat[0] < slat[-1]:
        snc, slat = snc[:, ::-1], slat[::-1]
    sh = -(np.arange(len(slat)) + 0.5)
    snc = np.concatenate([snc, np.full_like(snc, np.nan)], axis=1) / 100.0
    slat = np.concatenate([slat, sh])

    fields = {
        "pr": fine("gpcp", "precip"),  # mm/day
        "tas": fine("ncep_air2m", "air"),  # K
        "psl": fine("ncep_slp", "slp", scale=100.0),  # hPa -> Pa
        "ua200": fine("ncep_uwnd", "uwnd", level=200.0),  # m/s
        "tos": fine("oisst_sst", "sst", offset=273.15, fill=True, ocean_only=True),  # K
        # % -> fraction; land is missing in the source and filled from the nearby ocean
        "sic": np.clip(fine("oisst_icec", "icec", scale=0.01, fill=True, ocean_only=True),
                       0.0, 1.0),
        "snc": to_fine(snc, slat, slon),  # fraction, NaN south of ~0.5°N
    }
    # CERES EBAF Ed4.1 TOA, 12-month climatology 2001-2020 (W m-2, positive as named;
    # clear sky "for total region", the definition comparable with a model's clear-sky
    # call; CRE = clear - all for SW (negative = cooling) and LW, as in the file)
    for k, var in [("rsdt_ceres", "solar_mon"), ("rsut_ceres", "toa_sw_all_mon"),
                   ("rsutcs_ceres", "toa_sw_clr_t_mon"), ("rlut_ceres", "toa_lw_all_mon"),
                   ("rlutcs_ceres", "toa_lw_clr_t_mon"), ("cre_sw_ceres", "toa_cre_sw_mon"),
                   ("cre_lw_ceres", "toa_cre_lw_mon"), ("cre_net_ceres", "toa_cre_net_mon")]:
        fields[k] = fine("ceres_ebaf", var)
    fields["clt_ceres"] = fine("ceres_ebaf", "cldarea_total_daynight_mon", scale=0.01)
    # MODIS-derived visible cloud optical depth (daytime) in the EBAF file
    fields["cldtau_ceres"] = fine("ceres_ebaf", "cldtau_total_day_mon")
    hgt, glat, glon, _, _ = nc("ncep_hgt_gauss", "hgt")
    fields["orog_tas_ref"] = to_fine(hgt[0] if hgt.ndim == 3 else hgt, glat, glon)

    for t in truncs:
        d = DERIVED / f"t{t}"
        d.mkdir(exist_ok=True)
        for k, v in fields.items():
            g = box_average(v, t).astype(np.float32)
            np.save(d / f"{k}.npy", g)
        # topography and land fraction from ETOPO5 (as the model computes them)
        elev = box_average(np.maximum(h, 0.0), t, hlat, hlon)
        land = box_average((h > 0).astype(np.float64), t, hlat, hlon)
        np.save(d / "orog.npy", elev.astype(np.float32))
        np.save(d / "land.npy", land.astype(np.float32))
        cls, frac = majority(kg, klat, klon, t, 30)
        np.save(d / "koppen_beck.npy", cls.astype(np.int8))
        np.save(d / "koppen_beck_landfrac.npy", frac.astype(np.float32))
        print(f"t{t}: {', '.join(sorted(fields))}, orog, land, koppen_beck")
    write_sources()


def write_sources():
    lines = ["# Reference data sources (written by tools/fetch_reference.py)", "",
             "| source | URL | downloaded | citation | licence |", "|---|---|---|---|---|"]
    for name, (url, _, cit, lic) in SOURCES.items():
        stamp = RAW / name / "DOWNLOADED"
        date = stamp.read_text().strip() if stamp.exists() else "?"
        lines.append(f"| {name} | {url} | {date} | {cit} | {lic} |")
    (DERIVED / "SOURCES.md").write_text("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--download-only", action="store_true")
    ap.add_argument("--force", action="store_true", help="download again")
    ap.add_argument("--truncations", type=int, nargs="+", default=[21, 42])
    ap.add_argument("--potveg", action="store_true",
                    help="only the potential vegetation map (PV, guide step 6)")
    ap.add_argument("--crust1", action="store_true", help="only CRUST1.0's crust type (P10 G2)")
    ap.add_argument("--landice", action="store_true",
                    help="only the land-ice map t<N>/land_ice.npy from ETOPO 2022 (ruling R8)")
    ap.add_argument("--only", nargs="+", choices=sorted(SOURCES),
                    help="download only these sources, each with a note raw/<source>/SOURCE.md "
                    "(nothing is derived; derived/SOURCES.md is left alone)")
    a = ap.parse_args()
    if a.potveg:
        a.only = ["potveg_rf99"]
    if a.crust1:
        a.only = ["crust1_type"]
    if a.landice:
        a.only = ["etopo2022_60s", "etopo2022_60s_bed"]
    # optional sources (OPTIONAL) only when named with --only
    download(a.only or [n for n in SOURCES if n not in OPTIONAL], a.force)
    if a.only:
        # the shared list (`derived/SOURCES.md`) is written only by a full run: a source
        # fetched alone gets its note beside its file
        for name in a.only:
            url, _, cit, lic = SOURCES[name]
            stamp = (RAW / name / "DOWNLOADED").read_text().strip()
            (RAW / name / "SOURCE.md").write_text(
                f"# {name}\n\n- URL: {url}\n- downloaded: {stamp}\n- citation: {cit}\n"
                f"- licence: {lic}\n")
        if a.potveg and not a.download_only:
            potveg_maps(a.truncations)
        if a.crust1:
            write_crust1()
        if a.landice and not a.download_only:
            landice_maps(a.truncations)
    elif not a.download_only:
        derive(a.truncations)
        potveg_maps(a.truncations)


if __name__ == "__main__":
    main()
