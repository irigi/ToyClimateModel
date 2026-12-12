#!/usr/bin/env python3
"""Analytic test of the ocean heat transport against Codron (2012) (question 31, step 4).

    cargo build --release -p toyclim-core --example ekman_offline
    python tools/ekman_analytic.py [--json out.json] [--work DIR]

PASS RULE (stated 2026-12-12, before the first run): for an imposed analytic stress and SST, the
northward Ekman and diffusive heat transports of the code equal an independent evaluation of the
paper's equations to rounding at every latitude:

    |F_code(φ_e) − F_paper(φ_e)| ≤ 1e-12 · max_φ |F_paper|   at every interior row edge φ_e,

for the Ekman transport (both forms of the return flow) and for the diffusive transport, at T21
(32 × 64) and T42 (64 × 128), in two states: zonally symmetric, and with zonal waves in the SST
and in both stress components. The rule with the paper's own stress was withdrawn by the owner
(2026-12-12): the paper does not give its stress.

F_code: `examples/ekman_offline.rs` calls the model's `ocean_transport::heating`; the transport
across an edge is minus the heating summed over everything south of it.
F_paper: written here from the paper, sharing no code with the model, at the interface:
    M_y = (ε τ_y − f τ_x) / (ε² + f²)                              eq. (3), mean of the two rows
    T_d = α T_s + (1 − α) T₀                                       eq. (4)
    F_E = Σ c_w M_y (T_s − T_d) a cos φ_e Δλ                        eqs. (5)–(6), upstream (§2.4)
    F_D = −Σ ρ c_w H D (∂T_s/∂y) a cos φ_e Δλ                       eq. (6), down-gradient
with T_s from the cell the surface flow leaves and T_d from the cell the return flow leaves
("source") or from the cell of the surface flow ("surface").

RECORD (no rule): the same transports against the continuous equations, evaluated with the
analytic stress, SST and SST gradient at φ_e itself: the error of the grid, at T21, T42 and T85.
"""
import argparse
import json
import pathlib
import subprocess
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = ROOT / "target/release/examples/ekman_offline"
A, OMEGA = 6.37122e6, 7.292e-5  # Williamson et al. (1992), the Earth preset
EPS, ALPHA, D, T0 = 1e-5, 2.0 / 3.0, 25000.0, 271.35
CW, RHO, H = 4000.0, 1000.0, 50.0


def stress(lat, lon, wave):
    """Trades and westerlies, easterlies of 0.037 N m⁻² near 23° [N m⁻²]."""
    s, c = np.sin(lat), np.cos(lat)
    tx = -0.02 * c**8 - 0.30 * s**2 * c**6 + 0.12 * (s * c) ** 2 * (1 - np.exp(-((lat / 0.6) ** 6)))
    ty = -0.012 * np.sin(3 * lat) * c
    return tx + wave * 0.03 * c**2 * np.cos(2 * lon + 1.0), ty + wave * 0.02 * c * np.sin(3 * lon)


def sst(lat, lon, wave):
    """About 306 K in the tropics, an equatorial minimum of about 1 K, near freezing at the poles."""
    c = np.cos(lat)
    return 272.0 + 34.0 * c**3 - 2.0 * np.exp(-((lat / 0.12) ** 2)) + wave * 1.5 * c**2 * np.sin(lon - 0.3)


def grid(nlat):
    mu, w = np.polynomial.legendre.leggauss(nlat)
    mu, w = mu[::-1], w[::-1]
    lam = 2 * np.pi * np.arange(2 * nlat) / (2 * nlat)
    edge = np.arcsin(np.clip(1.0 - np.cumsum(w)[:-1], -1, 1))
    return np.arcsin(mu), w, lam, edge


def mass_y(tx, ty, lat):
    f = 2 * OMEGA * np.sin(lat)
    return (EPS * ty - f * tx) / (EPS**2 + f**2)


def code(nlat, wave, form, work):
    lat, w, lam, _ = grid(nlat)
    la, lo = np.meshgrid(lat, lam, indexing="ij")
    tx, ty = stress(la, lo, wave)
    for n, x in (("t", sst(la, lo, wave)), ("taux", tx), ("tauy", ty)):
        np.save(work / f"{n}.npy", np.ascontiguousarray(x))
    subprocess.run([BIN, work, form], check=True)
    area = A * A * w * 2 * np.pi / lam.size
    out = []
    for n in ("ekman", "diffusion"):
        row = np.load(work / f"{n}.npy").sum(axis=1) * area
        out.append(-np.cumsum(row[::-1])[::-1][1:])
    return out


def paper(nlat, wave, form):
    """The paper's equations at the interfaces of the grid."""
    lat, _, lam, edge = grid(nlat)
    dl = 2 * np.pi / lam.size
    fe, fd = np.zeros(edge.size), np.zeros(edge.size)
    for e, phi in enumerate(edge):
        north, south = lat[e], lat[e + 1]
        for lo in lam:
            m = 0.5 * (mass_y(*stress(north, lo, wave), north) + mass_y(*stress(south, lo, wave), south))
            tn, ts = sst(north, lo, wave), sst(south, lo, wave)
            leaves, enters = (ts, tn) if m > 0 else (tn, ts)
            td = ALPHA * (enters if form == "source" else leaves) + (1 - ALPHA) * T0
            width = A * np.cos(phi) * dl
            fe[e] += CW * m * (leaves - td) * width
            fd[e] += -RHO * CW * H * D * (tn - ts) / (A * (north - south)) * width
    return fe, fd


def continuous(nlat, wave):
    _, _, _, edge = grid(nlat)
    lam = 2 * np.pi * np.arange(720) / 720
    la, lo = np.meshgrid(edge, lam, indexing="ij")
    tx, ty = stress(la, lo, wave)
    t, h = sst(la, lo, wave), 1e-5
    dt = (sst(la + h, lo, wave) - sst(la - h, lo, wave)) / (2 * h * A)
    width = 2 * np.pi * A * np.cos(edge)
    return (CW * (mass_y(tx, ty, la) * (1 - ALPHA) * (t - T0)).mean(1) * width,
            -(RHO * CW * H * D * dt).mean(1) * width)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json")
    ap.add_argument("--work")
    a = ap.parse_args()
    work = pathlib.Path(a.work or tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    res, ok = {"rule": 1e-12, "rows": [], "record": []}, True
    print("rule: |F_code - F_paper| <= 1e-12 max|F_paper| at every row edge")
    for nlat, name in ((32, "T21"), (64, "T42")):
        for wave in (0, 1):
            for form in ("source", "surface"):
                for part, fc, fp in zip(("ekman", "diffusion"), code(nlat, wave, form, work), paper(nlat, wave, form)):
                    err = float(np.abs(fc - fp).max() / np.abs(fp).max())
                    good = err <= 1e-12
                    ok &= good
                    res["rows"].append(dict(grid=name, wave=wave, form=form, part=part, peak_PW=float(np.abs(fp).max() / 1e15),
                                            max_rel_error=err, ok=bool(good)))
                    print(f"  {name} {'waves ' if wave else 'zonal '} {form:8s}{part:10s} peak {np.abs(fp).max() / 1e15:.3f} PW"
                          f"  max error {err:.1e}  {'pass' if good else 'FAIL'}")
    print("record: code against the continuous equations, zonal state, NH peak [PW]")
    for nlat, name in ((32, "T21"), (64, "T42"), (128, "T85")):
        lat_e = np.degrees(grid(nlat)[3])
        ce, cd = continuous(nlat, 0)
        for form in ("source", "surface"):
            fe, fd = code(nlat, 0, form, work)
            nh = lat_e > 8
            k = np.argmax(np.where(nh, ce, -np.inf))
            r = dict(grid=name, form=form, lat=float(lat_e[k]), code=float(fe[k] / 1e15), continuous=float(ce[k] / 1e15),
                     rms_ekman=float(np.sqrt(np.mean((fe - ce) ** 2)) / 1e15), rms_diffusion=float(np.sqrt(np.mean((fd - cd) ** 2)) / 1e15))
            res["record"].append(r)
            print(f"  {name} {form:8s} Ekman at {r['lat']:.1f}: code {r['code']:+.3f}, continuous {r['continuous']:+.3f} "
                  f"({100 * (r['code'] / r['continuous'] - 1):+.1f} %); rms Ekman {r['rms_ekman']:.4f}, diffusion {r['rms_diffusion']:.4f}")
    res["pass"] = ok
    print("ANALYTIC TEST", "PASS" if ok else "FAIL")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
