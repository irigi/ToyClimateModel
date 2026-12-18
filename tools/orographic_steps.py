"""The orographic term of Smith & Barstad (2004) per saved weather step (owner rulings on questions 129 and 190).

Statistical post-processing of model output, not model output. For each selected step of a run's weather stream
(every `--every-hours`, default 6, counted from the stream's first sample; `--max-steps` writes
`*.partial.*` files, which never replace a complete result and which downscale refuses):

- the parameters of each window (tools/orographic.py `Windows`) at its centre: U, V = the step's u850, v850;
  T_0 = the step's tas; γ = −Γ, Γ the model's monthly lapse rate (`downscale.lapse_field`, as the monthly term);
  p = the monthly ps (`lapse_rate.surface_pressure`: the saved monthly ps, else the monthly means of the saved ps
  snapshots, and only if both are missing estimated from psl and the orography; the output says which). Then C_w, H_w, N_m² by (A1), (A4), (A9), (A13) (`orographic.parameters`);
- two results, side by side (owner, question 190):
  - **stable**: the term only in windows with N_m² > 0 and γ < 0 (owner ruling on question 129); other windows add 0;
  - **all**: also the windows with N_m² ≤ 0, with the paper's (12) evaluated as written, N_m² negative (m is then
    imaginary: a decaying response; no floor, no substitute value). This reading of "all windows" is this tool's,
    recorded in the P8 entry and accepted by the owner as such (2026-12-18). Windows with γ ≥ 0 have no H_w (A4) and are left out of both;
- P_inf = the step's precipitation (bilinear, negatives clipped); each result is max(P_inf + term, 0), the paper's
  (40), per step.

The month of a step is the model's (system/calendar.rs): floor(frac(t / year) × number of months). Written to
--out: `oro_steps_stable.npy`, `oro_steps_all.npy` ([month][lat][lon] float32, the mean over the month's selected
steps in mm per twelfth of 365.25 days) and `oro_steps.json` (steps per month, windows applied and left out per
reason, run time). `downscale.py --orographic-steps <file>` then uses one of them in place of the clipped bilinear
precipitation, before the factor per cell that keeps the model's monthly means.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))

import argparse  # noqa: E402
import json  # noqa: E402
import pathlib  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import downscale as ds  # noqa: E402
import koppen  # noqa: E402
import lapse_rate  # noqa: E402
import layers  # noqa: E402
import orographic as o  # noqa: E402
from world_data import open_run  # noqa: E402

LABEL = ("Orographic term of Smith & Barstad (2004) per weather step: statistical post-processing of model output, "
         "not model output.")
FIELDS = ("u850", "v850", "tas", "precip")
VARIANTS = ("stable", "all")


def step_terms(W, centre_values, gam_c, ps_c, consts):
    """The window terms of one step: ({window: term} stable, {window: term} unstable only, counts). centre_values:
    {field: [window] values}; gam_c, ps_c: [window] values for the step's month."""
    cp, rd, g = consts
    stable, unstable = {}, {}
    n = {"stable": 0, "unstable": 0, "gamma_not_negative": 0}
    for i in range(len(W.centres)):
        q = o.parameters(float(centre_values["tas"][i]), -float(gam_c[i]), float(ps_c[i]), cp, rd, g)
        if q["left_out"] == "gamma_not_negative":
            n["gamma_not_negative"] += 1
            continue
        p = {"U": float(centre_values["u850"][i]), "V": float(centre_values["v850"][i]), "cw": q["cw"],
             "hw": q["hw"], "n2": q["n2"]}
        if q["left_out"] is None:
            stable[i] = W.window_term(i, p)
            n["stable"] += 1
        else:
            unstable[i] = W.window_term(i, p)
            n["unstable"] += 1
    return stable, unstable, n


def at_centres(world, W):
    """Bilinear weights of the windows' centres: the field's values there are (lw @ f @ cw.T) at (row, col)."""
    lats = np.array(sorted({c[0] for c in W.centres}))
    lons = np.array(sorted({c[1] for c in W.centres}))
    lw = ds.lat_weights(world.lat, lats)
    cw = ds.lon_weights(world.nlon, lons)
    ri = np.searchsorted(lats, [c[0] for c in W.centres])
    ci = np.searchsorted(lons, [c[1] for c in W.centres])
    return lambda f: ds.bilinear(f, lw, cw)[..., ri, ci]


def run_steps(world, out, res=None, every_hours=6.0, log=print, max_steps=None):
    """Compute both results into out; returns the information written to oro_steps.json."""
    t0 = time.time()
    out = pathlib.Path(out)
    gen = layers.weather_chunks(world.run, FIELDS, with_time=True)  # a missing stream or field stops here
    first = next(gen, None)
    if first is None:
        raise layers.Unavailable("the weather stream has no samples")
    h = world.heightmap()
    nlat, nlon = ds.output_grid(h, res)
    relief = ds.FineRelief(h, nlat, nlon, world.all_land())
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    lon = 2 * np.pi * (np.arange(nlon) + 0.5) / nlon
    gam, lapse_note = ds.lapse_field(world, "model")
    ps, ps_note = lapse_rate.surface_pressure(world)  # saved ps (monthly, else snapshots); estimated only if missing
    orog = world.orography()
    nm = len(world.months)
    year = float(world.meta.get("calendar", {}).get("year", 365.25 * 86400.0))
    dh = o.unresolved_relief(world, relief.rows, orog, lat)
    W = o.Windows(dh, lat, 180.0 / nlat, world.radius, cache=True)
    centre = at_centres(world, W)
    gam_c, ps_c = centre(gam), centre(ps)
    consts = o.planet_constants(world)
    lw_all, cw_all = ds.lat_weights(world.lat, lat), ds.lon_weights(world.nlon, lon)
    out.mkdir(parents=True, exist_ok=True)
    part = ".partial" if max_steps is not None else ""  # a timing run never replaces a complete result
    tmp = {v: out / f"oro_steps_{v}{part}.tmp.npy" for v in VARIANTS}
    sums = {v: np.lib.format.open_memmap(tmp[v], "w+", np.float32, (nm, nlat, nlon)) for v in VARIANTS}
    count = np.zeros(nm, np.int64)
    stats = [{"steps": 0, "windows_with_relief": len(W.centres), "stable": 0, "unstable": 0, "gamma_not_negative": 0}
             for _ in range(nm)]
    every_s = first[1]
    stride = max(int(round(every_hours * 3600.0 / every_s)), 1)
    k = 0
    done = 0
    cur, acc = None, None

    def flush():
        if cur is not None:
            for v in VARIANTS:
                sums[v][cur] += acc[v].astype(np.float32)

    try:
        for ch, every, times in _chain(first, gen):
            if max_steps is not None and done >= max_steps:
                break
            if every != every_s:
                raise ValueError("the weather stream changes its interval")
            for s in range(times.size):
                if (k + s) % stride:
                    continue
                if max_steps is not None and done >= max_steps:
                    break
                m = min(int((times[s] / year) % 1.0 * nm), nm - 1)
                if m != cur:
                    flush()
                    cur, acc = m, {v: np.zeros((nlat, nlon)) for v in VARIANTS}
                vals = {f: centre(ch[f][s]) for f in ("u850", "v850", "tas")}
                st, un, n = step_terms(W, vals, gam_c[m], ps_c[m], consts)
                pinf = np.maximum(ds.bilinear(np.maximum(ch["precip"][s], 0.0).astype(float), lw_all, cw_all), 0.0)
                O_st = W.blend(st)
                acc["stable"] += np.maximum(pinf + O_st, 0.0)
                both = dict(st)
                both.update(un)
                acc["all"] += np.maximum(pinf + W.blend(both), 0.0)
                count[m] += 1
                stats[m]["steps"] += 1
                for key in ("stable", "unstable", "gamma_not_negative"):
                    stats[m][key] += n[key]
                done += 1
                if done % 50 == 0:
                    log(f"{done} steps, {time.time() - t0:.0f} s")
            k += times.size
        flush()
        missing = [world.months[m] for m in range(nm) if count[m] == 0]
        if missing and max_steps is None:
            raise layers.Unavailable(f"no weather step in month(s) {', '.join(missing)}")
        for v in VARIANTS:
            for m in np.flatnonzero(count):
                sums[v][m] = sums[v][m] / count[m] * koppen.EARTH_MONTH_S
            sums[v].flush()
        del sums
        for v in VARIANTS:
            tmp[v].replace(out / f"oro_steps_{v}{part}.npy")
    except BaseException:
        for v in VARIANTS:
            tmp[v].unlink(missing_ok=True)
        raise
    for st in stats:
        asked = st["steps"] * st["windows_with_relief"]
        st["share_left_out_stable"] = (st["unstable"] + st["gamma_not_negative"]) / asked if asked else None
        st["share_left_out_all"] = st["gamma_not_negative"] / asked if asked else None
    info = {"label": LABEL, "run": str(world.run.resolve()), "grid": {"nlat": nlat, "nlon": nlon},
            "every_hours": every_hours, "stream_every_s": every_s, "stride": stride,
            "paper": "Smith & Barstad 2004, J. Atmos. Sci. 61, 1377-1391, eqs. 12, 40, 49, A1-A13",
            "tau_c_s": o.TAU_C, "tau_f_s": o.TAU_F, "tau_source": "taken from the paper (its worked examples)",
            "lapse": lapse_note, "surface_pressure": ps_note,
            "variants": {"stable": "windows with N_m^2 > 0 and gamma < 0 only (owner, question 129)",
                         "all": "also windows with N_m^2 <= 0, eq. 12 with N_m^2 as it is: this tool's reading of "
                                "'all windows', beyond the paper's stable assumption, accepted by the owner as such "
                                "(question 190, 2026-12-18); gamma >= 0 left out (no H_w)"},
            "units": "mm per twelfth of 365.25 days, the mean over the month's selected steps of max(P_inf + term, 0)",
            "per_month": stats, "partial": bool(max_steps is not None), "seconds": round(time.time() - t0, 1)}
    (out / f"oro_steps{part}.json").write_text(json.dumps(info, indent=2))
    return info


def _chain(first, gen):
    yield first
    yield from gen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=float, default=None, help="output grid in degrees (default: the heightmap's)")
    ap.add_argument("--every-hours", type=float, default=6.0)
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--max-steps", type=int, default=None, help="stop after this many steps (timing only)")
    a = ap.parse_args()
    w = open_run(a.run, a.data_root)
    out = pathlib.Path(a.out)
    if w.run.resolve() in out.resolve().parents or out.resolve() == w.run.resolve():
        raise SystemExit("--out inside the run folder: the run is only read")
    info = run_steps(w, out, a.res, a.every_hours, max_steps=a.max_steps)
    for m, st in enumerate(info["per_month"]):
        print(f"{w.months[m]}: {st['steps']} steps; left out (stable) {st['share_left_out_stable']}, (all) "
              f"{st['share_left_out_all']}")
    print(f"done in {info['seconds']} s -> {out}")


if __name__ == "__main__":
    main()
