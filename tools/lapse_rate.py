#!/usr/bin/env python3
"""The model's own lower-troposphere lapse rate per cell and month (SPEC.md 9.4.9: "the model's own
climatological lower-troposphere lapse rate per cell and month, not a fixed 6.5 K/km"; P8 guide
step 3), for `tools/downscale.py`, `tools/layers.py` and `tools/step9_stations.py`.

Usage:
    python tools/lapse_rate.py out/<run> [-o fig.png]

**One model (question 197, 2026-12-21).** Γ and the correction t(z) = t − Γ (z − z_model) are computed
in Rust, `toyclim_core::atlas::height`, the code the viewer uses. `model_lapse` runs the headless
`toyclim lapse <run> -o <dir>` (binary: $TOYCLIM_BIN, else target/release/toyclim; build it with
`cargo build --release`) and reads its output. The Python formula below (`model_lapse_python`) is kept
only as the identity test of the Rust code (`tools/test_height.py`); nothing else may call it.

Definition, between the 2 m temperature and 850 hPa, from the monthly climatology:

    Γ = (tas − t850) / (z850 − z_s − 2 m),   z850 − z_s = (R_d T̄ / g) ln(p_s / 850 hPa),
    T̄ = (tas + t850) / 2   (hypsometric equation over the layer)

with R_d and g of the run's planet. p_s is the monthly `ps` where the run saved it; otherwise it is
estimated from the monthly `psl` and the model orography z_s as p_s = psl · exp(−g z_s / (R_d T_m)),
T_m = tas + 0.0065 K/m · z_s / 2 (a stated estimate: the model's own reduction, `levels.rs`, uses
the lowest level's temperature, which the climatology does not keep).

Written rules:
1. **850 hPa must lie in the lower troposphere, above the ground.** The model holds `t850`
   constant below its lowest level (`levels.rs`, `to_pressure`), and on a planet of another
   surface pressure 850 hPa can be far aloft or under the ground. So Γ is computed only where
   0.6 ≤ 850 hPa / p_s ≤ 850/900 (on Earth: p_s ≥ 900 hPa, a layer of about 450 m or more; the
   lower bound, a layer of at most about 4 km, never binds on Earth). Elsewhere (high ground:
   Tibet, the Andes, Antarctica, Greenland) and wherever a value is missing, Γ is filled, month by
   month, by repeated averaging of the filled or valid neighbours among the 8 surrounding cells
   (longitude periodic), from the valid cells inwards. A month with no valid cell gives "not
   available" (downscaling is then refused with the reason; no fixed fallback, question 197).
2. **Inversions** (Γ < 0, tas colder than t850) are kept: under an inversion, higher fine pixels
   are warmer. No lower limit.
3. **Upper limit:** Γ ≤ g / c_p of the planet (the dry adiabat; a steeper mean lapse rate is not
   a sustained climatological state).
4. A month without `t850`, `tas` or a pressure (`ps` or `psl`) gives "not available, field X
   missing"; downscaling is then refused with the reason (no fixed fallback, question 197).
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

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from world_data import MissingField, open_run  # noqa: E402

P850 = 85000.0
RATIO_MAX = 850.0 / 900.0  # 850 hPa / p_s: at least about 450 m of layer
RATIO_MIN = 0.6  # 850 hPa / p_s: at most about 4 km of layer (lower troposphere)
GAMMA_STD = 0.0065  # K/m, only in the p_s estimate from psl


def surface_pressure(world):
    """Monthly p_s [Pa] and how it was obtained: the saved monthly ps; else the monthly means of the saved ps
    snapshots (`fields/ps_<step>.npy`, e.g. 5-daily), each month by the model's calendar; only if neither is there,
    estimated from psl and the orography (owner ruling of 2026-12-18: estimate only if ps is truly missing)."""
    if world.has("ps"):
        return world.monthly("ps"), "saved monthly ps"
    snap = ps_from_snapshots(world)
    if snap is not None:
        return snap
    psl = world.monthly("psl")
    tas = world.monthly("tas")
    zs = np.maximum(world.orography(), 0.0)[None]
    rd = gas_constant(world)
    tm = tas + GAMMA_STD * zs / 2
    return psl * np.exp(-world.gravity * zs / (rd * tm)), "estimated from psl and the orography"


def ps_from_snapshots(world):
    """(monthly means of the ps snapshots, note), or None when there are none or a month has none. The month of
    snapshot step k is the model's (system/calendar.rs): floor(frac(k dt / year) × months); snapshots before the
    climatology's start are not used."""
    files = sorted((world.run / "fields").glob("ps_*.npy"))
    dt = world.config.get("dt")
    if not files or not dt:
        return None
    year = float(world.meta.get("calendar", {}).get("year", 365.25 * 86400.0))
    start = float((world.config.get("climatology") or {}).get("start") or 0.0)
    nm = len(world.months)
    sums, n = None, np.zeros(nm, int)
    for f in files:
        try:
            t = int(f.stem.rsplit("_", 1)[1]) * float(dt)
        except ValueError:
            continue
        if t < start:
            continue
        m = min(int((t / year) % 1.0 * nm), nm - 1)
        a = np.load(f).astype(float)
        sums = np.zeros((nm,) + a.shape) if sums is None else sums
        sums[m] += a
        n[m] += 1
    if sums is None or (n == 0).any():
        return None
    return sums / n[:, None, None], (f"monthly means of the saved ps snapshots ({int(n.sum())} snapshots, "
                                     f"{int(n.min())}-{int(n.max())} per month)")


def gas_constant(world):
    return float((world.meta.get("planet") or {}).get("gas_constant", 287.04))


def heat_capacity(world):
    return float((world.meta.get("planet") or {}).get("cp", 1004.64))


def raw_lapse(tas, t850, ps, rd, g):
    """Γ [K/m] where defined (RATIO_MIN ≤ 850 hPa / p_s ≤ RATIO_MAX), NaN elsewhere."""
    tbar = 0.5 * (tas + t850)
    with np.errstate(invalid="ignore", divide="ignore"):
        dz = rd * tbar / g * np.log(ps / P850) - 2.0
        gam = (tas - t850) / dz
    r = P850 / ps
    return np.where((r >= RATIO_MIN) & (r <= RATIO_MAX), gam, np.nan)


def fill(gam):
    """Fill NaN cells of each month by repeated 8-neighbour averaging of filled cells."""
    out = gam.copy()
    for m in range(out.shape[0]):
        g = out[m]
        if np.isnan(g).all():
            raise ValueError(f"month {m}: no cell where 850 hPa lies in the lower troposphere "
                             "(0.6 <= 850 hPa / p_s <= 850/900)")
        while np.isnan(g).any():
            v = ~np.isnan(g)
            s = np.zeros_like(g)
            n = np.zeros_like(g)
            gz = np.where(v, g, 0.0)
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    if dj == 0 and di == 0:
                        continue
                    sh = np.roll(gz, di, axis=1)
                    vh = np.roll(v, di, axis=1)
                    if dj:
                        sh = np.roll(sh, dj, axis=0)
                        vh = np.roll(vh, dj, axis=0)
                        edge = 0 if dj == 1 else -1  # no wrap over the poles
                        sh[edge] = 0.0
                        vh[edge] = False
                    s += sh
                    n += vh
            new = (~v) & (n > 0)
            g[new] = s[new] / n[new]
        out[m] = g
    return out


ROOT = pathlib.Path(__file__).resolve().parent.parent


class RustLapseUnavailable(RuntimeError):
    """The Rust code could not be run (no binary, a binary without `toyclim lapse`, the run not readable by it).
    Not a property of the run: callers must not fall back to another lapse rate on it (one model, question 197)."""


NOT_AVAILABLE = "the model's lapse rate is not available: "  # the prefix of RunArchive::lapse's errors


def toyclim_bin():
    b = os.environ.get("TOYCLIM_BIN") or str(ROOT / "target/release/toyclim")
    if not pathlib.Path(b).exists():
        raise RustLapseUnavailable(f"{b} not found: build it with `cargo build --release` (or set TOYCLIM_BIN)")
    return b


def rust_lapse(run, out_dir):
    """Run `toyclim lapse <run> -o <out_dir>`; returns lapse.json as a dict. Where the run lacks what Γ needs: a
    missing field raises MissingField, another reason (no cell in the window) ValueError, with the Rust message.
    Anything else (no binary, an old one, a run it cannot open) raises RustLapseUnavailable."""
    r = subprocess.run([toyclim_bin(), "lapse", str(run), "-o", str(out_dir)], capture_output=True, text=True)
    if r.returncode != 0:
        msg = (r.stderr.strip().splitlines() or ["toyclim lapse failed"])[-1].removeprefix("Error: ")
        if not msg.startswith(NOT_AVAILABLE):
            raise RustLapseUnavailable(f"toyclim lapse failed: {r.stderr.strip()[-400:]}")
        raise (MissingField if "missing" in msg else ValueError)(msg)
    return json.loads((pathlib.Path(out_dir) / "lapse.json").read_text())


def model_lapse(world, keep=None):
    """Γ [K/m] per month and cell, the cells filled per month, and a note, from the Rust code
    (`toyclim lapse`; the one height correction of question 197). `keep`: a folder to keep the output in
    (else a temporary one)."""
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(keep or tmp)
        info = rust_lapse(world.run, d)
        gam = np.load(d / "gamma.npy")
        invalid = np.load(d / "filled.npy") > 0.5
    return gam, invalid, info["note"]


def t_at(t, z_model, z_target, gamma):
    """t − Γ (z_target − z_model): `toyclim_core::atlas::height::t_at`, the same formula."""
    return t - gamma * (z_target - z_model)


def model_lapse_python(world):
    """IDENTITY TEST ONLY (tools/test_height.py): the former Python formula, which the Rust code replaces.
    Γ [K/m] per month and cell, the share of cells filled per month, and a note."""
    tas = world.monthly("tas")
    t850 = world.monthly("t850")
    ps, how = surface_pressure(world)
    rd, g = gas_constant(world), world.gravity
    raw = raw_lapse(tas, t850, ps, rd, g)
    invalid = np.isnan(raw)
    gam = np.minimum(fill(raw), g / heat_capacity(world))
    return gam, invalid, f"the model's lapse rate tas to 850 hPa (p_s: {how})"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("-o", "--output", default=None)
    a = ap.parse_args()
    w = open_run(a.run)
    try:
        gam, invalid, note = model_lapse(w)
    except MissingField as e:
        raise SystemExit(f"layer not available: {e}")
    wt = w.weights[:, None] * np.ones((1, w.nlon))
    land = w.land_fraction() >= 0.5
    print(note)
    for m, name in enumerate(w.months):
        gk = gam[m] * 1e3
        print(f"{name:>4}: global {np.average(gk, weights=wt):5.2f} K/km, land {np.average(gk[land], weights=wt[land]):5.2f}, "
              f"range {gk.min():6.2f}..{gk.max():5.2f}, filled {np.average(invalid[m], weights=wt):.3f} of the area")
    if a.output:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        lat, lon = np.degrees(w.lat), np.degrees(w.lon)
        fig, axs = plt.subplots(1, 2, figsize=(13, 3.9), constrained_layout=True)
        for ax, m in zip(axs, (0, len(w.months) // 2)):
            im = ax.pcolormesh(lon, lat, gam[m] * 1e3, vmin=-4, vmax=10, cmap="RdYlBu_r", shading="nearest")
            ax.contour(lon, lat, invalid[m].astype(float), levels=[0.5], colors="k", linewidths=0.6)
            ax.contour(lon, lat, w.land_fraction(), levels=[0.5], colors="0.4", linewidths=0.4)
            ax.set_title(f"{w.run.name}: Γ {w.months[m]} [K/km]; black line: filled (850 hPa not in the lower troposphere)", fontsize=9)
            fig.colorbar(im, ax=ax, shrink=0.9)
        fig.savefig(a.output, dpi=100)
        print(a.output)


if __name__ == "__main__":
    main()
