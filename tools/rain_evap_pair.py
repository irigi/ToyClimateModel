#!/usr/bin/env python3
"""The rain-evaporation pair (question 142 (ii), rule in docs/progress.md, "Question 142 (ii)"): the gate Earth with
`[condensation] reevaporation = true` against the control without it.

    python tools/rain_evap_pair.py offline           # expected loss of falling rain, from the control year only
    python tools/rain_evap_pair.py score RUN         # the rule on years 2 and 3 of the test run, with the rows beside it
    python tools/rain_evap_pair.py score-control     # the same code on the control year: must return the known control numbers

Run folders are only read. Output: out/water_budget/pair_*.json. Self-test: tools/test_rain_evap_pair.py.
"""
import argparse
import json
import os
import pathlib

import water_budget as wb  # first: it limits the threads
import numpy as np

CONTROL = pathlib.Path(os.environ.get("TOYCLIM_CONTROL", wb.ROOT / "out/q141/year"))
CLASS = "driest <60°"
KE, LV, LF, STEP = 1.0e-5, 2.5e6, 3.34e5, 1800.0  # the model's; the physics acts over 2 dt (leapfrog)


# ---- offline ----------------------------------------------------------------------------------------------------------
def fall(formed, t, q, p, dp, cloud, dt=STEP):
    """Evaporation of falling precipitation as in crates/toyclim-core/src/physics/rain_evaporation.rs, for one state: `formed`
    [kg m-2 s-1 per level, top first], all arrays [lev, ...]. The state does not take up the vapour. Snow: the ice fraction of the
    layer where it forms, melting above 273.15 K without a limit. Returns the evaporated flux per level."""
    rain, snow = np.zeros(formed.shape[1:]), np.zeros(formed.shape[1:])
    out = np.zeros(formed.shape)
    for k in range(len(formed)):
        rain, snow = np.maximum(rain, 0), np.maximum(snow, 0)  # rounding
        f = rain + snow
        ice = np.where(f > 0, snow / np.where(f > 0, f, 1), 0)
        qs = wb.qsat(t[k], p[k])
        slope = (LV + ice * LF) / wb.CP * (wb.qsat(t[k] + .05, p[k]) - wb.qsat(t[k] - .05, p[k])) / .1
        dry = np.clip(1 - q[k] / qs, 0, 1)
        e = np.minimum(KE * (1 - cloud[k]) * dry * np.sqrt(f), np.clip(qs - q[k], 0, None) / (dt * (1 + slope))) * dp[k] / wb.G
        e = np.minimum(e, f)
        out[k] = e
        new = np.clip((273.15 - t[k]) / 20, 0, 1)
        rain, snow = rain - e * (1 - ice) + (1 - new) * formed[k], snow - e * ice + new * formed[k]
        warm = t[k] > 273.15
        rain, snow = np.where(warm, rain + snow, rain), np.where(warm, 0, snow)
    return out


def offline():
    """For every 5-daily snapshot of the control year and every cell with large-scale rain at that moment: the rain of that step,
    formed over the levels as in the month's condensate of the cell (vapour_ls_rate, every step), falls through the air of the
    snapshot. Loss = evaporated / formed, summed over snapshots and cells with area weights."""
    lat, lon, w, _, _, reg = wb.observed()
    run, b = CONTROL, wb.Budget(CONTROL)
    ds, sig = np.diff(b.v["sigma_half"]), np.array(b.v["sigma"])
    shape = {m: get("vapour_ls_rate").sum(0) * ds[:, None, None] for m, _, get in b.each()}
    dt = json.loads((run / "meta.json").read_text())["config"]["dt"]
    time = np.concatenate([np.load(f) for f in sorted((run / "weather/time").glob("*.npy"))])
    conv = np.concatenate(list(wb.hourly(run, "precip_conv")))
    steps = sorted(int(f.stem.split("_")[1]) for f in (run / "fields").glob("q_[0-9]*.npy"))
    start = float(b.v["start_day"]) * 86400
    formed, lost, lost_nc, ground, days = [], [], [], [], []
    for s in steps:
        if s * dt <= start:
            continue
        get = lambda n: np.load(run / f"fields/{n}_{s:06d}.npy").astype(float)  # noqa: E731
        i = int(abs(time - s * dt).argmin())
        ls = np.clip(get("precip") - np.clip(conv[i], 0, None), 0, None)
        m = min(int(((s * dt - 1) / wb.YEAR) % 1 * 12), 11)
        c = shape[m]
        tot = c.sum(0)
        f = np.where(tot > 0, c / np.where(tot > 0, tot, 1), 0) * ls
        ps = get("ps")
        a = (get("t"), get("q"), sig[:, None, None] * ps, ds[:, None, None] * ps)
        formed.append(f.sum(0))
        lost.append(fall(f, *a, get("cl")).sum(0))
        lost_nc.append(fall(f, *a, np.zeros(f.shape)).sum(0))
        ground.append(ls)
        days.append(s * dt / 86400)
    formed, lost, lost_nc, ground = (np.stack(x) for x in (formed, lost, lost_nc, ground))
    rng, res = np.random.default_rng(1), {}
    print(f"{len(days)} snapshots, day {days[0]:.1f} to {days[-1]:.1f}")
    for n, r in reg.items():
        ww = w[r]
        sf, sl, sn = ((x[:, r] * ww).sum(1) for x in (formed, lost, lost_nc))
        pick = rng.integers(0, len(sf), (2000, len(sf)))
        boot = sl[pick].sum(1) / sf[pick].sum(1)
        res[n] = {"loss": float(sl.sum() / sf.sum()), "se": float(boot.std()), "without the cloud factor": float(sn.sum() / sf.sum()),
                  "formed_mm_yr": float(sf.mean() / ww.sum() * wb.YEAR), "used": float(sf.sum() / (ground[:, r] * ww).sum())}
        d = res[n]
        print(f"{n}: loss {d['loss']:.3f} ± {d['se']:.3f} (no cloud factor {d['without the cloud factor']:.3f}); large-scale rain at the "
              f"snapshots {d['formed_mm_yr']:.0f} mm/yr, with a condensate profile {d['used']:.3f}")
    wb.dump(res, "pair_offline.json")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("offline")
    o = a.parse_args()
    offline()


if __name__ == "__main__":
    main()
