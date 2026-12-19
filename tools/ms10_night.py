#!/usr/bin/env python3
"""Night-side diagnosis of a Merlis & Schneider (2010) gray run from its saved output (no new run).

Owner ruling of 2026-12-18 (benchmark item 1, point 2): compare the night-side air temperature at the
lowest level and aloft, and the surface energy terms (downward LW, sensible heat, upward LW), with the
paper's figures; evidence only.

Sources, all from the run directory:
  climatology/mean_{ts,tas,t850,t500,evap}.npy  time means over the climatology window;
  restart/                                      the final instantaneous state (spectral T, ln ps;
                                                grid q), synthesised to the grid here.
The spectral synthesis follows crates/toyclim-core/src/spectral (m-major packing, orthonormal P̄ without
the Condon-Shortley phase, real field = m=0 + 2 Re of m>0, Gaussian latitudes north to south); it is checked
against the saved ps field written at the same step (printed as `ps check`).

The downward LW at the surface is recomputed from that final state with the run's own gray scheme
(gray.rs: tau per lw_form, down[k+1] = down[k] tr + B_k (1 - tr), no diffusivity factor). The upward LW
is sigma T_s^4 of the time-mean T_s. The latent heat is L E with the time-mean evaporation. The sensible
heat was not saved: it is given only as the residual of the time-mean slab balance
(no ocean transport, storage ~0 over the window): SH_down = sigma T_s^4 + L E - LW_down, where
LW_down is the final-state value (so the residual mixes a snapshot with time means; stated as such).

usage: ms10_night.py RUN_DIR [--substellar 270] [--step N]
"""
import argparse
import glob
import json
import os

import numpy as np

SIGMA_SB = 5.670374419e-8
L_V = 2.5e6
P0_MS10 = 1.0e5


def pbar(m, lmax, mu):
    s = np.sqrt(np.maximum(1.0 - mu * mu, 0.0))
    eps = lambda l: 0.0 if (l < m or l == 0) else np.sqrt((l * l - m * m) / (4.0 * l * l - 1.0))
    out = np.zeros((lmax + 1 - m, mu.size))
    pmm = np.full(mu.size, np.sqrt(0.5))
    for k in range(1, m + 1):
        pmm = pmm * np.sqrt((2 * k + 1) / (2 * k)) * s
    out[0] = pmm
    if lmax > m:
        out[1] = np.sqrt(2 * m + 3.0) * mu * pmm
    for l in range(m + 2, lmax + 1):
        i = l - m
        out[i] = (mu * out[i - 1] - eps(l - 1) * out[i - 2]) / eps(l)
    return out


def synth(spec, mmax, mu, nlon):
    lam = 2 * np.pi * np.arange(nlon) / nlon
    g = np.zeros((mu.size, nlon))
    k = 0
    for m in range(mmax + 1):
        n = mmax + 1 - m
        p = pbar(m, mmax, mu)  # (n, nlat)
        c = spec[k:k + n, 0] + 1j * spec[k:k + n, 1]
        fm = c @ p  # (nlat,)
        if m == 0:
            g += fm.real[:, None]
        else:
            g += 2 * (fm[:, None] * np.exp(1j * m * lam)[None, :]).real
        k += n
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--substellar", type=float, default=270.0)
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.run, "meta.json")))
    cfg = meta["config"]
    rad = cfg["physics"]["radiation"]
    g_acc = meta["planet"]["gravity"]
    nlat, nlon, mmax = meta["grid"]["nlat"], meta["grid"]["nlon"], meta["truncation"]
    sig = np.array(meta["sigma"])
    nl = sig.size
    half = np.array(cfg["sigma_half"]) if cfg.get("sigma_half") else None
    mu, _ = np.polynomial.legendre.leggauss(nlat)
    mu = mu[::-1]  # north to south
    lat = np.degrees(np.arcsin(mu))
    lon = 360.0 * np.arange(nlon) / nlon
    r = os.path.join(a.run, "restart")
    ld = lambda f: np.load(os.path.join(r, f))
    ps = np.exp(synth(ld("curr_lnps.npy"), mmax, mu, nlon))
    # the prognostic temperature is stored as the deviation from the planet's t_ref
    t_ref = meta["planet"]["t_ref"]
    t = t_ref + np.stack([synth(ld(f"curr_tmp_{k:03d}.npy"), mmax, mu, nlon) for k in range(nl)])
    q = np.stack([ld(f"curr_gtracer0_{k:03d}.npy").reshape(nlat, nlon) for k in range(nl)])
    last = sorted(glob.glob(os.path.join(a.run, "fields", "ps_*.npy")))[-1]
    ps_saved = np.load(last).reshape(nlat, nlon)
    print(f"ps check vs {os.path.basename(last)}: max |diff| {np.abs(ps - ps_saved).max():.3g} Pa "
          f"(range {ps_saved.min():.0f}-{ps_saved.max():.0f})")
    if half is None:
        # sigma_half: midpoints are layer centres of the model's L26; rebuild from meta if not saved
        raise SystemExit("sigma_half not in meta")
    half = np.asarray(half)
    dsig = np.diff(half)
    # gray LW, per column
    tau_eq, f_l, tau_q = rad.get("tau_eq", 1.2), rad.get("f_linear", 1.0), rad.get("tau_q", 0.0)
    form = rad.get("lw_form", "frierson")
    lwd = np.zeros((nlat, nlon))
    for j in range(nlat):
        for i in range(nlon):
            p_s = ps[j, i]
            dp = dsig * p_s
            qq = q[:, j, i]
            if form == "merlis_schneider":
                w = (qq * dp).sum() / g_acc
                x = half * p_s / P0_MS10
                tau = tau_eq * (f_l * x + (1 - f_l) * x ** 4) + tau_q * w * x ** 4
            else:
                above = np.concatenate([[0.0], np.cumsum(qq * dp) / g_acc])
                tau = tau_eq * (f_l * half + (1 - f_l) * half ** 4) + tau_q * above
            down = 0.0
            for k in range(nl):
                tr = np.exp(-(tau[k + 1] - tau[k]))
                down = down * tr + SIGMA_SB * t[k, j, i] ** 4 * (1 - tr)
            lwd[j, i] = down
    c = lambda n: np.load(os.path.join(a.run, "climatology", f"mean_{n}.npy")).astype(float)
    ts, tas, t850, t500, ev = c("ts"), c("tas"), c("t850"), c("t500"), c("evap")
    ev_scale = 1.0 if ev.max() < 1e-2 else 1.0 / 86400.0  # kg m-2 s-1 or mm/day
    lh = L_V * ev * ev_scale
    lwu = SIGMA_SB * ts ** 4
    sh_res = lwu + lh - lwd
    w = np.cos(np.radians(lat))[:, None] * np.ones((1, nlon))
    dlon = ((lon - a.substellar + 180) % 360) - 180
    cosz = np.cos(np.radians(lat))[:, None] * np.cos(np.radians(dlon))[None, :]
    night = cosz <= 0
    anti = np.abs(((lon - a.substellar) % 360) - 180) <= 6.0  # the T21 columns within 10 deg
    t_low, t_mid = t[-1], t[np.argmin(np.abs(sig - 0.5))]
    k700 = np.argmin(np.abs(sig - 0.7))

    def nm(x):
        return float((x * w)[night].sum() / w[night].sum())

    out = {"run": os.path.basename(a.run.rstrip("/")), "lw_form": form,
           "night_mean": {"ts": nm(ts), "tas_2m": nm(tas), "t_lowest_final": nm(t_low),
                          "t850": nm(t850), "t700_final": nm(t[k700]), "t500": nm(t500),
                          "t500_final": nm(t_mid),
                          "lw_up": nm(lwu), "lw_down_final": nm(lwd), "latent_up": nm(lh),
                          "sh_down_residual": nm(sh_res)}}
    print(json.dumps(out))
    print("antisolar section (mean of the columns within 6 deg of the antisolar meridian), by latitude:")
    jm, im = np.unravel_index(np.argmin(np.where(night, ts, np.inf)), ts.shape)
    print(f"night minimum of mean T_s: {ts[jm, im]:.1f} K at lat {lat[jm]:.1f}, lon {lon[im]:.1f}; there "
          f"T_low {t_low[jm, im]:.1f} (final), t850 {t850[jm, im]:.1f}, t500 {t500[jm, im]:.1f}, "
          f"LW up {lwu[jm, im]:.0f}, LW down {lwd[jm, im]:.0f} (final), LE {lh[jm, im]:.1f}, "
          f"SH residual {sh_res[jm, im]:.0f} W m-2")
    print(" lat    Ts   tas  T_low  t850  T700  t500  LWup  LWdn  LE  SHres  (T_low, T700, LWdn: final state)")
    for j in range(nlat):
        sel = anti[None, :][0]
        f = lambda x: x[j, sel].mean()
        print(f"{lat[j]:5.1f} {f(ts):5.1f} {f(tas):5.1f} {f(t_low):5.1f} {f(t850):5.1f} {f(t[k700]):5.1f} {f(t500):5.1f} "
              f"{f(lwu):5.0f} {f(lwd):5.0f} {f(lh):4.0f} {f(sh_res):5.0f}")


if __name__ == "__main__":
    main()
