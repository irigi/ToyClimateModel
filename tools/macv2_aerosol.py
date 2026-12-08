#!/usr/bin/env python3
"""Earth aerosol of the semi-gray scheme from the MACv2 climatology (owner decision of 2026-12-09, ruling 4).

Source: S. Kinne, "The MACv2 aerosol climatology", Tellus B 71 (2019), doi:10.1080/16000889.2019.1623639;
the description and the data from ftp://ftp-projects.mpimet.mpg.de/aerocom/climatology/MACv2_2018/
(reference/raw/macv2/, fetched 2026-12-08: documents/climatology_Tellus_1906/MACv2_clima_2019_06.pdf,
550nm/README, spectral/ssp_30bands/README_nc3, the total-aerosol files gt_t_* (solar, the 14 RRTM
band centres) and gt_i_* (infrared, 16 bands), monthly 1x1 degree, the 2005 state).

What is taken, all global annual means (area weights cos lat; AOD-weighted SSA, scattering-weighted g, the
mixing rules of section 5.2 of the description):
- shortwave: AOD, SSA and g at each band centre, averaged over each band of the scheme (vis below
  vis_edge 0.75 um, near-IR above) with the flux of a 5772 K black body as the weight; AOD
  interpolated log-log between the centres, SSA and g linear in ln(lambda);
- the SSA in the files at 1.78-3.47 um is 0.02-0.37 (medians 0.04-0.05) while AOD continues smoothly
  from 1.46 um; that is not physical for sea salt and dust and neither the README nor the description
  explains it, so SSA and g are held at their 1.46 um values beyond 1.46 um (an assumption, stated);
- longwave: the absorption optical depth AOD (1 - SSA) of the 8.85, 9.75, 11.2 and 13.2 um bands,
  averaged with the window-band (8-14 um) Planck flux at 280 K as the weight; the scheme's longwave
  is non-scattering, so the scattered part is dropped (stated);
- vertical profile: the ECHAM-HAM fractions of the total AOD in four height layers (Table 3 of the
  description: 0-1 km 0.364, 1-3 km 0.457, 3-6 km 0.097, 6-12 km 0.059), converted to sigma with the
  US standard atmosphere (1976) pressures at 1, 3, 6, 12 km, fitted by the profile of the scheme,
  d tau / d sigma proportional to sigma^m, i.e. the fraction above sigma is sigma^(m+1).

Usage: macv2_aerosol.py DIR   (DIR = reference/raw/macv2)
"""
import pathlib
import sys

import netCDF4 as nc
import numpy as np

H, C, KB = 6.62607015e-34, 2.99792458e8, 1.380649e-23


def planck(lam, t):
    return 1.0 / (lam ** 5 * (np.exp(H * C / (lam * KB * t)) - 1.0))


def gmean(f):
    ds = nc.Dataset(f)
    w = np.cos(np.deg2rad(np.asarray(ds.variables["lat"][:], float)))[None, :, None]
    a, s, g = (np.asarray(ds.variables[k][:], float) for k in ("aod", "ssa", "asy"))
    wb = np.broadcast_to(w, a.shape)
    aod = (a * wb).sum() / wb.sum()
    sca = (a * s * wb).sum() / wb.sum()
    return aod, sca / aod, (a * s * g * wb).sum() / wb.sum() / sca


def main():
    d = pathlib.Path(sys.argv[1]) / "ssp_30bands"
    sw = sorted((int(f.name[5:10]) * 1e-9, gmean(f)) for f in d.glob("gt_t_*nm.nc"))
    sw = [(lam, v) for lam, v in sw if lam < 4e-6]  # the 8 um file is the solar band 3.85-12.2 um
    lam = np.array([x for x, _ in sw])
    aod = np.array([v[0] for _, v in sw])
    ssa = np.array([v[1] for _, v in sw])
    asy = np.array([v[2] for _, v in sw])
    print("solar band centres [um], AOD, SSA, g:")
    for i in range(len(lam)):
        print(f"  {lam[i] * 1e6:6.2f}  {aod[i]:.4f}  {ssa[i]:.3f}  {asy[i]:.3f}")
    held = lam > 1.5e-6
    ssa[held] = ssa[~held][-1]
    asy[held] = asy[~held][-1]
    x = np.geomspace(0.2e-6, 5e-6, 4000)
    a = np.exp(np.interp(np.log(x), np.log(lam), np.log(aod)))
    s = np.interp(np.log(x), np.log(lam), ssa)
    g = np.interp(np.log(x), np.log(lam), asy)
    f = planck(x, 5772.0) * np.gradient(x)
    out = {}
    for name, m in (("vis", x < 0.75e-6), ("nir", x >= 0.75e-6)):
        tau = (f * a)[m].sum() / f[m].sum()
        om = (f * a * s)[m].sum() / (f * a)[m].sum()
        gg = (f * a * s * g)[m].sum() / (f * a * s)[m].sum()
        out[name] = (tau, om, gg)
        print(f"{name}: tau {tau:.4f}  ssa {om:.4f}  g {gg:.4f}")
    lw = sorted((int(f.name[5:10]) * 1e-9, gmean(f)) for f in d.glob("gt_i_*nm.nc"))
    lw = [(lam_, v) for lam_, v in lw if 8e-6 <= lam_ <= 14e-6]
    wl = np.array([planck(lam_, 280.0) for lam_, _ in lw])
    ab = np.array([v[0] * (1 - v[1]) for _, v in lw])
    print("window bands [um], AOD, SSA, absorption AOD:",
          [(round(lam_ * 1e6, 2), round(v[0], 4), round(v[1], 3), round(v[0] * (1 - v[1]), 4)) for lam_, v in lw])
    tau_lw = float((wl * ab).sum() / wl.sum())
    print(f"window absorption tau {tau_lw:.4f}")
    # Table 3, ECHAM total: fraction of the column AOD above 1, 3, 6 km; sigma from US standard 1976
    sig = np.array([898.76, 701.21, 472.18]) / 1013.25
    above = np.array([1 - 0.364, 1 - 0.364 - 0.457, 0.059])
    ms = np.linspace(0.5, 10, 9501)
    err = [((s_ ** (m + 1) - above) ** 2).sum() for m in ms for s_ in [sig]]
    m = float(ms[int(np.argmin(err))])
    print(f"profile exponent m {m:.2f}: fractions above 1/3/6 km {np.round(sig ** (m + 1), 3)} "
          f"against {above}")
    print("[radiation]")
    print(f"aerosol_tau = [{out['vis'][0]:.4f}, {out['nir'][0]:.4f}]")
    print(f"aerosol_ssa = [{out['vis'][1]:.4f}, {out['nir'][1]:.4f}]")
    print(f"aerosol_g = [{out['vis'][2]:.4f}, {out['nir'][2]:.4f}]")
    print(f"aerosol_lw_tau = {tau_lw:.4f}")
    print(f"aerosol_exp = {m:.2f}")


if __name__ == "__main__":
    main()
