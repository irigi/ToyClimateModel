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


# ---- the rule ---------------------------------------------------------------------------------------------------------
# docs/progress.md of 2026-12-22, "Question 142 (ii)" (coordinator); fixed before the run and not to be changed after it
RAIN0, GPCP, HALF, FIFTH, RH_RISE, CHANCE = 349.0, 116.2, 233.0, 302.0, 0.024, 25.0
RH0 = 0.328  # rainless column humidity (24 h definition) of the control: mean of year 7 of gate_view (0.331) and of the control year (0.325)
GLOBAL_MAX = 3.4


def verdict(rain, rise):
    """Rain [mm/yr] of the driest class below 60 deg and the rise of its humidity on rainless days."""
    if rain <= HALF:
        return "Main cause" if rise <= RH_RISE else "Moved, not removed"
    return "Not the main cause" if rain > FIFTH else "Contributes"


def gone(rain):
    """(share of the excess that goes, its chance error)"""
    x = RAIN0 - GPCP
    return (RAIN0 - rain) / x, CHANCE / x


def cm(f, m, w):
    return float((f * w)[m].sum() / w[m].sum())


def measure(run, years):
    """Everything the rule and the rows beside it need; `years` are the model years (1 = the first) the maps must cover."""
    import contextlib
    import io
    import scorecard
    lat, lon, w, obs, land, reg = wb.observed()
    reg = reg | {"globe": np.ones_like(land, bool)}
    run = pathlib.Path(run)
    meta, c, info, diag = scorecard.load(run)
    t0, days = info["start_s"], (diag["time_s"][-1] - info["start_s"]) / 86400
    if abs(t0 / wb.YEAR - (min(years) - 1)) > 1e-6 or abs(days / 365.25 - len(years)) > 1e-3 or info["count"] < 1460 * len(years):
        raise SystemExit(f"the maps start on day {t0 / 86400} and hold {days} days, {info['count']} samples: not years {years}")
    f = lambda n: np.load(c / f"mean_{n}.npy").astype(float)  # noqa: E731
    b = wb.Budget(run)
    names, sec, step = b.h["diag"], 0.0, 0.0
    for _, s, get in b.each():
        sec, step = sec + s, step + s * get("heat_diag")
    step = step / sec
    if abs(sec / 86400 / 365.25 - len(years)) > 1e-3:
        raise SystemExit(f"the budgets hold {sec / 86400} days, not {len(years)} years")
    d = lambda n: step[names.index(n)] * wb.YEAR if n in names else np.zeros_like(w)  # noqa: E731
    lay, ds, t = wb.layer_index(np.array(b.v["sigma_half"])), np.diff(b.v["sigma_half"]), f("t")
    low = {n: np.tensordot(ds[lay[n]], t[lay[n]], 1) / ds[lay[n]].sum() for n in ("boundary layer", "lower")}
    ps7 = np.load(wb.DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
    rh = wb.rainless(run, reg, w, wb.level_weights(ps7), True)
    p = f("precip") * wb.YEAR
    res = {"run": str(run), "years": list(years), "regions": {}}
    for n, m in reg.items():
        ry = {k: [rh[f"{y}|{k}|{n}"]["rh"] for y in years] for k in ("24 h", "proxy")}
        res["regions"][n] = {
            "rain": cm(p, m, w), "gpcp": cm(obs.sum(0), m, w), "rh": float(np.mean(ry["24 h"])), "rh_years": ry,
            "every step": cm(d("precip_ls") + d("precip_conv") + d("precip_evap"), m, w), "large-scale formed": cm(d("precip_ls"), m, w),
            "convective": cm(d("precip_conv"), m, w), "evaporated": -cm(d("precip_evap"), m, w), "evaporation": cm(d("evap"), m, w),
            "tas": cm(f("tas"), m, w), "T boundary layer": cm(low["boundary layer"], m, w), "T lower": cm(low["lower"], m, w)}
    m = scorecard.world_metrics(run, meta, c, info, diag)
    with contextlib.redirect_stdout(io.StringIO()):
        rows = scorecard.earth_energy(run, meta, c, info, diag, m)
    res["global_rain"] = m["global_precip_mm_day"]
    res["energy"] = {k: v for k, v in m["earth_energy"].items() if isinstance(v, float)}
    res["energy rows"] = {n: bool(ok) for n, ok in rows}
    res["water_closure_mm_day"], res["energy_closure_W_m2"] = m["water_closure_system_mm_day"], m["energy_closure_atm_W_m2"]
    return res


def score(run, years):
    """The run beside the control year, and the rule."""
    r, k = measure(run, years), measure(CONTROL, [7])
    x = r["regions"][CLASS]
    rise = x["rh"] - RH0
    r["verdict"], (r["share gone"], r["share error"]) = verdict(x["rain"], rise), gone(x["rain"])
    print(f"{r['run']}, model years {years}; in brackets: control year\n\nRULE (question 142 (ii)), {CLASS}")
    print(f"  rain, 6-hourly mean: {x['rain']:.1f} mm/yr (control of the rule {RAIN0:.0f}; limits {HALF:.0f} and {FIFTH:.0f}; every step {x['every step']:.1f})")
    print(f"  share of the excess over GPCP that goes: {r['share gone']:.2f} +- {r['share error']:.2f}")
    print(f"  column humidity on rainless days (24 h): {x['rh']:.3f}, rise {rise:+.3f} from {RH0} (limit {RH_RISE}); by year {np.round(x['rh_years']['24 h'], 3)}")
    print(f"  VERDICT: {r['verdict']}\n\nBESIDE IT")
    print(f"  global rain {r['global_rain']:.3f} mm/day ({k['global_rain']:.3f}; limit {GLOBAL_MAX}: {'met' if r['global_rain'] <= GLOBAL_MAX else 'NOT met'})")
    for n, v in r["energy"].items():
        print(f"  {n}: {v:.3f} ({k['energy'][n]:.3f})")
    for n, ok in r["energy rows"].items():
        print(f"  {'pass' if ok else 'FAIL'} ({'pass' if k['energy rows'][n] else 'FAIL'}) {n}")
    print(f"  water closure {r['water_closure_mm_day']:.1e} mm/day, energy closure {r['energy_closure_W_m2']:.3f} W/m2")
    print("\nKIND OF RAIN at the ground [mm/yr], every step, test (control): convective rain does not evaporate in the scheme (ruling 3)")
    for n in (CLASS, "globe"):
        v = [(e["convective"], e["large-scale formed"] - e["evaporated"], e["large-scale formed"]) for e in (d["regions"][n] for d in (r, k))]
        print(f"  {n}: convective {v[0][0]:.0f} ({v[1][0]:.0f}), large-scale {v[0][1]:.0f} ({v[1][1]:.0f}), large-scale formed {v[0][2]:.0f} ({v[1][2]:.0f})")
    print("\nREGIONS: rain | every step | GPCP | formed large-scale, convective, evaporated on the way, evaporation at the ground [mm/yr] | "
          "rainless humidity | tas, T of the boundary layer, T of the lower layer [K]")
    for n, d in r["regions"].items():
        for a, e in (("", d), ("   control", k["regions"][n])):
            print(f"  {n if not a else a}: {e['rain']:.0f} | {e['every step']:.0f} | {e['gpcp']:.0f} | {e['large-scale formed']:.0f}, "
                  f"{e['convective']:.0f}, {e['evaporated']:.0f}, {e['evaporation']:.0f} | {e['rh']:.3f} | {e['tas']:.2f}, "
                  f"{e['T boundary layer']:.2f}, {e['T lower']:.2f}")
    wb.dump({"test": r, "control": k}, "pair_score.json" if pathlib.Path(run) != CONTROL else "pair_score_control.json")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("offline")
    s.add_parser("score").add_argument("run")
    s.add_parser("score-control")
    o = a.parse_args()
    if o.cmd == "offline":
        offline()
    elif o.cmd == "score":
        score(o.run, [8, 9])
    else:
        score(CONTROL, [7])


if __name__ == "__main__":
    main()
