#!/usr/bin/env python3
"""Downscale a run's monthly climatology to a fine map of the world's relief, keeping every model
cell's mean (SPEC.md 9.4.9, P8: "cell means preserved by the downscaling to 1e-6 relative"), and
classify Köppen climates there. The fine detail is statistical, not model output: every product
says so.

Usage:
    python tools/downscale.py out/<run> [--out DIR] [--res DEG] [--lapse model|K_PER_KM] [--data-root DIR]

- The run is only read; everything is written to --out (default `out/maps/<run name>` under the
  current folder).
- Fine grid: the world's heightmap (`[surface] heightmap` of the run), or with --res a coarser
  equirectangular grid of DEG degrees onto which the heightmap is box-averaged (elevation as the
  mean of max(h, 0), land as the share of pixels above 0 m, as the model does).
- Membership: each fine pixel belongs to the model cell the model itself puts it in when it reads
  a heightmap (`GaussianGrid::box_average`, grid.rs; `world_data.World.cells_of`), and cell means
  are cos φ-weighted over those pixels, as there.
- Temperature (`tas`): the model's value holds at the model's (filtered) height. The field
  reduced to that height, R = bilinear(tas) + a constant per cell and month, has the model's
  value as its mean over every cell; the fine temperature is R − Γ (z_fine − z_model), with
  z_model the model orography interpolated bilinearly. *Choice (stated):* the cell mean is kept
  for the temperature at the model's height, not for the temperature at the real relief, which
  differs from it by Γ times the cell's mean of (z_fine − z_model) (recorded in downscaled.json);
  keeping the latter instead warms every valley under a mountain the filtered orography lowers.
  Γ is the model's own lapse rate per cell and month (`tools/lapse_rate.py`, tas to 850 hPa; computed by
  the Rust code the viewer uses, `toyclim lapse`, question 197),
  interpolated bilinearly; a run without the model's own Γ (no `t850`, no `ps` or `psl`, or no cell with
  850 hPa in the lower troposphere) is refused with the reason: no fixed fallback (question 197).
  `--lapse K_PER_KM` forces a fixed value when asked for explicitly.
- Precipitation (`precip`): bilinear, negatives clipped, then multiplied by a factor per cell and
  month so that the fine mean equals the model's value (the correction redistributes, it does not
  create water). A cell with model rain but no fine rain gets the model's value everywhere.
  With --orographic (guide step 4), before the factor the orographic term of Smith & Barstad (2004) is added
  to the bilinear field and the sum clipped at 0 (their (40), P_trun = max(P + P_∞, 0), with the model's
  precipitation as P_∞): `tools/orographic.py`, from the model's monthly u850, v850, tas, ps and its own lapse
  rate, on the relief the model does not resolve. The factor per cell then keeps the model's mean, so the term
  only moves water within a cell.
- Köppen–Geiger on fine land (`tools/koppen.py`, per 365.25 days; seasonless planets from annual
  values).

Writes to --out: `tas_monthly.npy` [month][lat][lon] K, `precip_monthly.npy` mm per twelfth of
365.25 days, `elev.npy` m, `land.npy` share, `koppen.npy` int8 (−1 sea), all float32 except the
classes; `downscaled.json` (grid, method, cell-mean check, label) and `koppen.png`.

Accuracy (owner, 2026-12-18): the criterion is SPEC's "cell means preserved to 1e-6 relative", met as
written (about 1e-8). Kept in float64 the temperature means hold to about 1e-12 K; storing in float32 adds
up to about 3e-6 K (a 290 K value rounds to about 1.5e-5 K), which is accepted. Temperature keeps the
mean at the model's own height (question 118, owner 2026-12-18), as the label of every product says.
Works in bands of model latitude rows, so a 4096 × 8192 heightmap fits in memory.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import textwrap
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import koppen  # noqa: E402
import lapse_rate  # noqa: E402
import orographic  # noqa: E402
from world_data import MissingField, open_run  # noqa: E402

LABEL = ("Statistical downscaling of model output (not model output): the fine detail comes from "
         "the relief, and each model cell keeps the model's mean (temperature: at the model's own height).")


# ---- interpolation from the Gaussian grid -----------------------------------------------------
def lat_weights(glat, lat):
    """Rows j, j+1 and the weight of row j+1 for target latitudes (radians; the Gaussian grid
    descending); clamped at the poles."""
    j = np.clip(np.searchsorted(-glat, -lat, side="right") - 1, 0, glat.size - 2)
    wj = np.clip((glat[j] - lat) / (glat[j] - glat[j + 1]), 0.0, 1.0)
    return j, wj


def lon_weights(nlon, lon):
    dl = 2 * np.pi / nlon
    x = (lon % (2 * np.pi)) / dl
    k0 = np.floor(x).astype(np.int64) % nlon
    return k0, (k0 + 1) % nlon, x - np.floor(x)


def bilinear(field, lw, cw):
    """field[..., nlat, nlon] at the rows of `lw` = lat_weights(...) and the columns of `cw`."""
    j, wj = lw
    k0, k1, wk = cw
    a = field[..., j, :]
    b = field[..., j + 1, :]
    a = a[..., k0] * (1 - wk) + a[..., k1] * wk
    b = b[..., k0] * (1 - wk) + b[..., k1] * wk
    return a * (1 - wj)[:, None] + b * wj[:, None]


# ---- the fine relief --------------------------------------------------------------------------
class FineRelief:
    """Elevation (mean of max(h, 0)) and land share on the output grid, one row band at a time."""

    def __init__(self, h, nlat, nlon, all_land=False):
        self.h, self.nlat, self.nlon, self.all_land = h, nlat, nlon, all_land
        if h is None:
            return
        ns, ms = h.shape
        self.same = (ns, ms) == (nlat, nlon)
        if not self.same:
            if ns < nlat or ms < nlon:
                raise ValueError(f"--res finer than the heightmap ({ns}x{ms})")
            r = np.arange(ns)
            self.row_of = np.floor((r + 0.5) * nlat / ns).astype(np.int64)  # output row of a source row
            c = np.arange(ms)
            self.col_of = np.floor((c + 0.5) * nlon / ms).astype(np.int64)
            self.wsrc = np.cos(np.pi / 2 - np.pi * (r + 0.5) / ns)

    def rows(self, r0, r1):
        if self.h is None:  # no heightmap: flat, all sea (aquaplanet) or all land
            z = np.zeros((r1 - r0, self.nlon))
            return z, z + (1.0 if self.all_land else 0.0)
        if self.same:
            band = np.asarray(self.h[r0:r1], float)
            return np.maximum(band, 0.0), (band > 0).astype(float)
        src = np.nonzero((self.row_of >= r0) & (self.row_of < r1))[0]
        band = np.asarray(self.h[src[0]:src[-1] + 1], float)
        w = self.wsrc[src][:, None]
        ro = self.row_of[src] - r0
        acc = []
        for x in (np.maximum(band, 0.0) * w, (band > 0) * w, np.broadcast_to(w, band.shape)):
            cs = np.zeros((r1 - r0, band.shape[1]))
            np.add.at(cs, ro, x)
            acc.append(np.stack([np.bincount(self.col_of, weights=cs[o], minlength=self.nlon)
                                 for o in range(r1 - r0)]))
        return acc[0] / acc[2], acc[1] / acc[2]


# ---- cell means -------------------------------------------------------------------------------
def cell_means(F, w, K):
    """Means over the model cells of one model row: F (m, nr, nf), pixel weights w (nr,), K the
    one-hot (nf, nlon) membership of the columns. Returns (m, nlon)."""
    colsum = np.einsum("mrf,r->mf", F, w)
    return colsum @ K / (w.sum() * K.sum(axis=0))


def keep_mean_additive(F, target, w, K, k):
    """Shift F (m, nr, nf) by a constant per cell so that its cell means equal target (m, nlon)."""
    return F + (target - cell_means(F, w, K))[:, None, k]


def keep_mean_multiplicative(F, target, w, K, k):
    """Scale F ≥ 0 (m, nr, nf) per cell so that its cell means equal target (m, nlon) ≥ 0; a cell
    with target > 0 and no fine amount is filled evenly. Returns F and the number of such cells."""
    mean = cell_means(F, w, K)
    ok = mean > 0
    fac = np.where(ok, target / np.where(ok, mean, 1.0), 0.0)
    out = F * fac[:, None, k]
    even = (~ok) & (target > 0)
    if even.any():
        out = np.where(even[:, None, k], np.where(even, target, 0.0)[:, None, k], out)
    return out, int(even.sum())


# ---- the whole map ----------------------------------------------------------------------------
def output_grid(h, res):
    if res is None:
        if h is None:
            raise ValueError("the run has no heightmap (aquaplanet or all land): give --res")
        return h.shape
    nlat = int(round(180.0 / res))
    return nlat, 2 * nlat


def lapse_field(world, lapse):
    """Γ [K/m] per month and cell and a note: the model's own for lapse == "model", else the fixed value
    [K/km] asked for. A run without the model's own Γ is refused (ValueError): one model for every value made below
    the cell, no fixed 6.5 K/km fallback (coordinator ruling 1 on question 197, 2026-12-21)."""
    nm = len(world.months)
    if lapse != "model":
        g = float(lapse) * 1e-3
        return np.full((nm, world.nlat, world.nlon), g), f"fixed {float(lapse)} K/km (asked)"
    try:
        gam, invalid, note = lapse_rate.model_lapse(world)
        share = float(np.average(invalid.mean(axis=0).mean(axis=1), weights=world.weights))
        return gam, f"{note}; {share:.3f} of the area filled from neighbours (850 hPa not in the lower troposphere)"
    except (MissingField, ValueError) as e:
        raise ValueError(f"downscaling refused: the model's own lapse rate is not available ({e}); there is no "
                         "fixed fallback (question 197)") from e


def downscale(world, out_dir, res=None, lapse="model", log=print, orographic_term=False, orographic_steps=None):
    """Downscale `world` (a world_data.World) into out_dir. Returns the information written to
    downscaled.json, with the cell-mean check."""
    t0 = time.time()
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    h = world.heightmap()
    nlat, nlon = output_grid(h, res)
    relief = FineRelief(h, nlat, nlon, world.all_land())
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    lon = 2 * np.pi * (np.arange(nlon) + 0.5) / nlon
    wpix = np.cos(lat)
    jrow, kcol = world.cells_of(nlat, nlon)
    K = np.zeros((nlon, world.nlon))
    K[np.arange(nlon), kcol] = 1.0
    if (K.sum(axis=0) == 0).any() or np.setdiff1d(np.arange(world.nlat), jrow).size:
        raise ValueError(f"the output grid {nlat}x{nlon} is too coarse: a model cell has no pixel")
    tas = world.monthly("tas")
    pr_model = world.monthly("precip")
    n_neg = int((pr_model < 0).sum())
    pr = np.maximum(pr_model, 0.0) * koppen.EARTH_MONTH_S  # mm per twelfth of 365.25 days
    orog = world.orography()
    gam, lapse_note = lapse_field(world, lapse)
    nm = tas.shape[0]
    cw = lon_weights(world.nlon, lon)
    mm = np.lib.format.open_memmap
    oro_info = None
    steps_C, steps_info = None, None
    if orographic_steps is not None:  # tools/orographic_steps.py: the month means of max(P_inf + term, 0) per step
        if orographic_term:
            raise ValueError("--orographic and --orographic-steps exclude each other")
        f = pathlib.Path(orographic_steps)
        if f.name.endswith(".partial.npy"):
            raise ValueError(f"{f} is partial (--max-steps)")
        steps_info = json.loads((f.parent / "oro_steps.json").read_text())
        if pathlib.Path(steps_info["run"]).resolve() != world.run.resolve():
            raise ValueError(f"{f} was made from run {steps_info['run']}, not {world.run}")
        if steps_info.get("partial"):
            raise ValueError(f"{f} is partial (--max-steps)")
        steps_C = np.load(f, mmap_mode="r")
        if steps_C.shape != (nm, nlat, nlon):
            raise ValueError(f"{f} has shape {steps_C.shape}, the downscaling needs {(nm, nlat, nlon)}")
    if orographic_term:  # before any output is opened: a missing field stops here and leaves earlier outputs alone
        oro_path = out / "orographic_term.tmp.npy"
        try:
            O_tmp = mm(oro_path, "w+", np.float32, (nm, nlat, nlon))
            oro_info = []
            for m, Pm, st in orographic.world_term(world, relief.rows, orog, gam, lat, 180.0 / nlat, log):
                O_tmp[m] = Pm * koppen.EARTH_MONTH_S  # mm per twelfth of 365.25 days
                oro_info.append(st)
                log(f"orographic term, month {m + 1}: applied in {st['windows_applied']} of {st['windows_with_relief']} "
                    f"windows (left out: {st['left_out_unstable']} unstable, {st['left_out_gamma_not_negative']} "
                    f"with γ >= 0), N_m median {st['nm_median']}")
            O_tmp.flush()
        except BaseException:
            oro_path.unlink(missing_ok=True)
            raise
    try:
        T_out = mm(out / "tas_monthly.npy", "w+", np.float32, (nm, nlat, nlon))
        P_out = mm(out / "precip_monthly.npy", "w+", np.float32, (nm, nlat, nlon))
        E_out = mm(out / "elev.npy", "w+", np.float32, (nlat, nlon))
        L_out = mm(out / "land.npy", "w+", np.float32, (nlat, nlon))
        C_out = mm(out / "koppen.npy", "w+", np.int8, (nlat, nlon))
        note = koppen.annual_if_needed(world.meta, tas[:, :1, :1], pr[:, :1, :1])[2]

        err = {"tas_abs_K": 0.0, "precip_rel": 0.0}
        relief_K = np.zeros(world.nlon)
        n_even = 0
        for j in range(world.nlat):
            rows = np.nonzero(jrow == j)[0]
            r0, r1 = rows[0], rows[-1] + 1
            assert rows.size == r1 - r0, "the fine rows of a model row are contiguous"
            lw = lat_weights(world.lat, lat[r0:r1])
            w = wpix[r0:r1]
            elev, land = relief.rows(r0, r1)
            gb, zm = bilinear(gam, lw, cw), bilinear(orog, lw, cw)[None]
            dz = gb * (elev[None] - zm)  # K, the lapse term
            R = keep_mean_additive(bilinear(tas, lw, cw), tas[:, j, :], w, K, kcol)
            T = lapse_rate.t_at(R, zm, elev[None], gb)  # the one height correction (question 197)
            P = np.maximum(bilinear(pr, lw, cw), 0.0)
            if orographic_term:
                P = np.maximum(P + O_tmp[:, r0:r1], 0.0)  # Smith & Barstad (40), the model's rain as P_inf
            if steps_C is not None:  # (40) per weather step, averaged over the month (tools/orographic_steps.py)
                P = np.asarray(steps_C[:, r0:r1], float)
            P, ne = keep_mean_multiplicative(P, pr[:, j, :], w, K, kcol)
            n_even += ne
            err["tas_abs_K"] = max(err["tas_abs_K"], float(np.abs(cell_means(R, w, K) - tas[:, j, :]).max()))
            relief_K = np.maximum(relief_K, np.abs(cell_means(dz, w, K)).max(axis=0))
            err["precip_rel"] = max(err["precip_rel"], rel_err(cell_means(P, w, K), pr[:, j, :]))
            T_out[:, r0:r1] = T
            P_out[:, r0:r1] = P
            E_out[r0:r1] = elev
            L_out[r0:r1] = land
            Tk, Pk, _ = koppen.annual_if_needed(world.meta, T - 273.15, P)
            C_out[r0:r1] = np.where(land >= 0.5, koppen.classify_codes(Tk, Pk), -1).astype(np.int8)
        for a in (T_out, P_out, E_out, L_out, C_out):
            a.flush()
        del T_out, P_out, E_out, L_out, C_out
    finally:
        if orographic_term:
            del O_tmp
            oro_path.unlink(missing_ok=True)
    err32 = check_written(out, world, tas, pr, jrow, kcol, wpix, gam)
    info = {
        "label": LABEL,
        "run": str(world.run.resolve()),
        "heightmap": str(world.heightmap_path()) if h is not None else None,
        "grid": {"nlat": nlat, "nlon": nlon, "res_deg": 180.0 / nlat,
                 "projection": "equirectangular, pixel centres, row 0 at the north edge, column 0 "
                               "starting at 0°E"},
        "months": world.months,
        "method": {"tas": "bilinear + a constant per cell and month at the model's height, then the lapse "
                          f"term; lapse rate: {lapse_note}",
                   "lapse": lapse_note,
                   "precip": "bilinear, negatives clipped, " + (
                       "plus the orographic term of Smith & Barstad (2004) on the unresolved relief, clipped at 0 "
                       "(their eq. 40, the model's precipitation as P_inf), " if orographic_term else "")
                   + (f"in place of the bilinear field: the month mean of the orographic term per weather step "
                      f"clipped with the step's precipitation ({orographic_steps}), " if steps_C is not None else "")
                   + "a factor per cell and month",
                   "membership": "the model's own (GaussianGrid::box_average)",
                   "koppen": "Peel et al. 2007, per 365.25 days" + (f"; {note}" if note else "")},
        "units": {"tas_monthly": "K", "precip_monthly": "mm per twelfth of 365.25 days",
                  "elev": "m", "land": "1", "koppen": "class index of tools/koppen.py CLASSES, -1 sea"},
        "cell_mean_check": {"what": "tas: the cell mean of the temperature reduced to the model's height "
                                    "(T + lapse term); precip: the cell mean",
                            "float64": err, "written_float32": err32, "cells_filled_evenly": n_even,
                            "negative_model_precip_values": n_neg,
                            "largest_cell_mean_lapse_term_K": float(relief_K.max())},
        "seconds": round(time.time() - t0, 1),
    }
    if orographic_term:
        info["orographic"] = {"paper": "Smith & Barstad 2004, J. Atmos. Sci. 61, 1377-1391, eqs. 12, 40, 49, A1-A13",
                              "tau_c_s": orographic.TAU_C, "tau_f_s": orographic.TAU_F,
                              "tau_source": "taken from the paper (its worked examples), not the model's (question 129)",
                              "stability": "applied only where N_m^2 > 0 by (A13) and gamma < 0; other windows add "
                                           "0 (owner ruling on question 129); counts per month below",
                              "terrain": "fine elevation minus the model orography (bilinear)",
                              "wind": "monthly u850, v850", "per_month": oro_info}
    if steps_C is not None:
        info["orographic_steps"] = {"file": str(orographic_steps),
                                    **{k: steps_info[k] for k in ("every_hours", "variants", "per_month", "paper")}}
    (out / "downscaled.json").write_text(json.dumps(info, indent=2))
    log(f"downscaled {world.run.name} to {nlat}x{nlon} in {info['seconds']} s; cell means: "
        f"tas {err['tas_abs_K']:.2e} K, precip {err['precip_rel']:.2e} rel (as written, float32: "
        f"{err32['tas_abs_K']:.2e} K = {err32['tas_rel']:.2e} rel, {err32['precip_rel']:.2e} rel)")
    return info


def rel_err(mean, target):
    """Largest relative error; where the target is 0, the absolute fine mean."""
    pos = target > 0
    rel = np.where(pos, np.abs(mean - target) / np.where(pos, target, 1.0), np.abs(mean))
    return float(rel.max())


def check_written(out, world, tas, pr, jrow, kcol, wpix, gam):
    """Cell means of the written float32 fields (summed in float64) against the model's values;
    the temperature reduced to the model's height with the written elevation."""
    T = np.load(out / "tas_monthly.npy", mmap_mode="r")
    P = np.load(out / "precip_monthly.npy", mmap_mode="r")
    E = np.load(out / "elev.npy", mmap_mode="r")
    nlat, nlon = E.shape
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    lon = 2 * np.pi * (np.arange(nlon) + 0.5) / nlon
    cw = lon_weights(world.nlon, lon)
    orog = world.orography()
    K = np.zeros((nlon, world.nlon))
    K[np.arange(nlon), kcol] = 1.0
    e = {"tas_abs_K": 0.0, "tas_rel": 0.0, "precip_rel": 0.0}
    for j in range(world.nlat):
        rows = np.nonzero(jrow == j)[0]
        sl = slice(rows[0], rows[-1] + 1)
        w = wpix[sl]
        lw = lat_weights(world.lat, lat[sl])
        dz = bilinear(gam, lw, cw) * (np.asarray(E[sl], float) - bilinear(orog, lw, cw))[None]
        d = np.abs(cell_means(np.asarray(T[:, sl], float) + dz, w, K) - tas[:, j, :])
        e["tas_abs_K"] = max(e["tas_abs_K"], float(d.max()))
        e["tas_rel"] = max(e["tas_rel"], float((d / np.abs(tas[:, j, :])).max()))
        e["precip_rel"] = max(e["precip_rel"], rel_err(cell_means(np.asarray(P[:, sl], float), w, K), pr[:, j, :]))
    return e


def plot_koppen(out, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    codes = np.load(out / "koppen.npy", mmap_mode="r")
    step = max(1, codes.shape[0] // 1080)
    c = np.asarray(codes[::step, ::step]).astype(float)
    land = c >= 0
    cmap = ListedColormap([col for _, col in koppen.CLASSES])
    fig, ax = plt.subplots(figsize=(12, 6.2), constrained_layout=True)
    ax.imshow(np.where(land, np.nan, 1.0), extent=[0, 360, -90, 90], cmap="Blues", vmin=0, vmax=3)
    ax.imshow(np.where(land, c, np.nan), extent=[0, 360, -90, 90], cmap=cmap, vmin=-0.5,
              vmax=len(koppen.CLASSES) - 0.5, interpolation="nearest")
    present = sorted(set(np.unique(c[land]).astype(int)))
    handles = [plt.Rectangle((0, 0), 1, 1, color=koppen.CLASSES[k][1]) for k in present]
    ax.legend(handles, [koppen.CLASSES[k][0] for k in present], loc="center left",
              bbox_to_anchor=(1.0, 0.5), fontsize=8)
    ax.set_xlabel("longitude [°E]")
    ax.set_ylabel("latitude [°]")
    ax.set_title("\n".join(textwrap.wrap(title, 160)) + "\n" + LABEL, fontsize=9)
    png = out / "koppen.png"
    fig.savefig(png, dpi=110)
    plt.close(fig)
    return png


def class_fractions(codes):
    lat = np.pi / 2 - np.pi * (np.arange(codes.shape[0]) + 0.5) / codes.shape[0]
    cw = np.cos(lat)[:, None]
    c = np.asarray(codes)
    tot = float((cw * (c >= 0)).sum())
    if tot == 0.0:  # no land (an aquaplanet): no class has a share
        return {}
    return {name: float((cw * (c == k)).sum()) / tot for k, (name, _) in enumerate(koppen.CLASSES)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", default=None, help="output folder (default out/maps/<run name>)")
    ap.add_argument("--res", type=float, default=None, help="output grid in degrees (default: the heightmap's)")
    ap.add_argument("--lapse", default="model", help="'model' (the run's own, default) or a fixed K per km")
    ap.add_argument("--data-root", default=None, help="where relative input paths of the run start")
    ap.add_argument("--orographic", action="store_true",
                    help="add the orographic term of Smith & Barstad (2004) before the factor per cell (needs u850, v850, ps)")
    ap.add_argument("--orographic-steps", default=None,
                    help="an oro_steps_<variant>.npy of tools/orographic_steps.py, in place of the bilinear precipitation")
    a = ap.parse_args()
    w = open_run(a.run, a.data_root)
    out = pathlib.Path(a.out or pathlib.Path("out/maps") / w.run.name)
    if out.resolve() == w.run.resolve() or w.run.resolve() in out.resolve().parents:
        raise SystemExit("--out inside the run folder: the run is only read")
    info = downscale(w, out, a.res, a.lapse, orographic_term=a.orographic, orographic_steps=a.orographic_steps)
    print("class  land-area fraction")
    for name, f in class_fractions(np.load(out / "koppen.npy", mmap_mode="r")).items():
        if f > 0.001:
            print(f"{name:<5}  {f:.3f}")
    g = info["grid"]
    print(plot_koppen(out, f"Köppen–Geiger, downscaled to {g['nlat']}x{g['nlon']}: {w.run.name}; "
                           f"lapse rate: {info['method']['lapse']}"))


if __name__ == "__main__":
    main()
