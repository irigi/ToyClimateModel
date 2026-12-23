#!/usr/bin/env python3
"""The one-year Earth check of the untuned cloud-water prototype (question 146). The rule: docs/progress.md, entry
"2026-12-23 (12)" (coordinator, questions 147 and 148), fixed before the run and not to be changed after it.

    python tools/cloud_water_check.py limits        # the two limits taken from saved runs of the present scheme
    python tools/cloud_water_check.py score RUN     # the rule on the test run (climatology = its last year)
    python tools/cloud_water_check.py score-control # the same code on the control year; the steadiness needs two years: skipped
    python tools/cloud_water_check.py closure RUN   # vapour + cloud water between the gate restart and the run's own restart

Every limit below names its source. None was chosen from a run with the prototype. Run folders are only read.

A  the run is sound          (docs/tuning.md, Earth retuning, section 4, H3; SPEC.md P5 rows, 9.5.1 (1e-9 kg m-2 s-1), 9.5.2, 9.8)
B  the cloud water is steady (July-December, year 8 against 7; limit: year-to-year noise of the present scheme, March-December, `limits`)
C1 the cloud water is of the observed size (E4 <= 1: rms ln(LWP / Cloud_cci) over 5 regions <= ln 2; docs/tuning.md, section 3)
C2 the climate holds         (SPEC.md P5: "at most two rows fail"; the cost row left out, docs/tuning.md, section 7.4)
C3 the radiation is in the P4 bands (criteria 1-3), or within reach of the cover knobs (`reach`)
"""
import argparse
import csv
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import numpy as np  # noqa: E402
import p5_rows  # noqa: E402
import p5_score  # noqa: E402
import scorecard  # noqa: E402
import water_path  # noqa: E402

GATE, CONTROL, SCREEN = ROOT / "out/q56/t42_gate_x81", ROOT / "out/q141/year", ROOT / "out/q56/screen_new.json"
YEAR = 365.25
# P4 criteria 1-3 (SPEC.md P4), global means
BANDS = {"sw_cre": (-60, -30), "lw_cre": (15, 35), "cover": (0.50, 0.75), "net_toa": (-8, 8), "albedo": (0.27, 0.33), "olr": (228, 250)}
WATER = ("water_ratio", "water_max")  # knobs the prototype replaces: held at x81 in the reach
COVER = ("rh_crit_surface", "rh_crit_upper", "conv_coef", "conv_max", "lts_intercept")  # ranges: docs/tuning.md, section 1
T975_4 = 2.776  # Student t, two-sided 95 %, 4 degrees of freedom (five years)


def rows(run):
    with open(run / "diagnostics.csv") as f:
        r = list(csv.DictReader(f))
    return {k: np.array([float(x[k]) for x in r]) for k in ("time_s", "clwvi", "asr", "olr")}


def months(d, year, first=59):
    """The model year after day `first` (59: March to December, 181: July to December): cloud water [g m-2], net TOA [W m-2] (instantaneous global means, 00 UTC)."""
    t = d["time_s"] / 86400 - (year - 1) * YEAR
    s = (t > first) & (t <= YEAR)
    if s.sum() < 50:
        raise SystemExit(f"year {year}: {s.sum()} rows only")
    return np.array([d["clwvi"][s].mean() * 1e3, (d["asr"] - d["olr"])[s].mean()])


def steadiness_limits():
    """95 % range of the difference between two years of the present scheme (years 2-6 of the gate run)."""
    v = np.array([months(rows(GATE), y) for y in range(2, 7)])
    lim = T975_4 * math.sqrt(2) * v.std(0, ddof=1)
    return {"cloud_water": lim[0] / v[:, 0].mean(), "net_toa": lim[1]}


# ---- reach of the cover knobs -----------------------------------------------------------------------------------------
def features(z):
    n = z.shape[1]
    c = [np.ones(len(z))] + [z[:, i] for i in range(n)]
    c += [z[:, i] * z[:, j] for i in range(n) for j in range(i, n)]
    c += [z[:, i] * z[:, j] * z[:, k] for i in range(n) for j in range(i, n) for k in range(j, n)]
    return np.stack(c, 1)


def reach_table(n=200_000):
    """Shifts of the six global numbers that the five cover knobs can make inside their ranges, with the water knobs held at x81:
    a cubic fit of the 1024 offline sets of the last tuning (question 56). Returns (shifts, knobs, fit error)."""
    s = json.loads(SCREEN.read_text())["sets"]
    names = COVER + WATER
    knobs = np.array([[x["knobs"][k] for k in names] for x in s])
    knobs[:, -1] = np.log(knobs[:, -1])
    y = np.array([[x[k] for k in BANDS] for x in s])
    lo, hi = knobs.min(0), knobs.max(0)
    z = 2 * (knobs - lo) / (hi - lo) - 1
    rng = np.random.default_rng(20261223)
    order = rng.permutation(len(z))
    fit, test = order[:800], order[800:]
    c = np.linalg.lstsq(features(z[fit]), y[fit], rcond=None)[0]
    err = np.sqrt(((features(z[test]) @ c - y[test]) ** 2).mean(0))
    here = z[[x["name"] for x in s].index("x81")]
    q = np.tile(here, (n, 1))
    q[:, : len(COVER)] = rng.uniform(-1, 1, (n, len(COVER)))
    shift = np.concatenate([features(x) @ c for x in np.array_split(q, 40)]) - features(here[None]) @ c
    return shift, (q[:, : len(COVER)] + 1) / 2 * (hi - lo)[: len(COVER)] + lo[: len(COVER)], err


def online(run):
    m, c, _, _ = scorecard.load(pathlib.Path(run))
    lat = np.asarray(m["grid"]["lat"])
    w = scorecard.area_weights(lat, len(m["grid"]["lon"]))
    g = {k: scorecard.gmean(np.load(c / f"mean_{k}.npy").reshape(len(lat), -1), w) for k in ("asr", "asr_cs", "olr", "olr_cs", "rsdt", "clt")}
    return np.array([g["asr"] - g["asr_cs"], g["olr_cs"] - g["olr"], g["clt"], g["asr"] - g["olr"], 1 - g["asr"] / g["rsdt"], g["olr"]])


def margins():
    """Largest miss of the offline screen: its shift from the old knobs to the four candidates against the T42 runs of them."""
    s = {x["name"]: np.array([x[k] for k in BANDS]) for x in json.loads(SCREEN.read_text())["sets"]}
    base = online(ROOT / "out/q56/t42_base_new")
    miss = [abs((online(ROOT / f"out/q56/t42_cand_{n}") - base) - (s[n] - s["own"])) for n in ("x784", "x81", "x527", "x804")]
    return np.max(miss, 0)


def reach(values):
    """Is there one set of cover knobs that brings all six numbers into the P4 bands at once, each band narrowed by the margin?"""
    shift, knobs, _ = reach_table()
    m = margins()
    lo, hi = (np.array([BANDS[k][i] for k in BANDS]) for i in (0, 1))
    ok = ((values + shift >= lo + m) & (values + shift <= hi - m)).all(1)
    if not ok.any():
        return 0.0, None, None
    # the set that moves the knobs least, each scaled to its range
    r = knobs.max(0) - knobs.min(0)
    now = [x for x in json.loads(SCREEN.read_text())["sets"] if x["name"] == "x81"][0]["knobs"]
    d = abs((knobs - [now[k] for k in COVER]) / r).max(1)
    i = int(np.argmin(np.where(ok, d, 9)))
    return float(ok.mean()), float((values + shift)[ok, list(BANDS).index("cover")].max()), {"moved": float(d[i]), **dict(zip(COVER, map(float, knobs[i]))), "gives": dict(zip(BANDS, map(float, values + shift[i])))}


def limits():
    s = steadiness_limits()
    print(f"B: cloud water, July-December, year 8 against year 7 (limit from March-December of the present scheme): within {100 * s['cloud_water']:.1f} %; beside it net TOA {s['net_toa']:.2f} W m-2")
    shift, _, err = reach_table()
    m = margins()
    ok = shift[:, 2] + 0.5665 >= 0.5
    print("C3: shifts by the cover knobs from x81 (cover kept >= 0.5); error of the fit; margin (largest miss of the offline screen)")
    for i, k in enumerate(BANDS):
        print(f"  {k}: {shift[ok, i].min():+.3f} to {shift[ok, i].max():+.3f}; {err[i]:.4f}; {m[i]:.4f}")


def score(run, two_years=True):
    run = pathlib.Path(run)
    meta, c, info, diag = scorecard.load(run)
    window = (diag["time_s"][-1] - info["start_s"]) / 86400
    if abs(window - YEAR) > 1:
        raise SystemExit(f"the climatology holds {window} days, not one year")
    w = scorecard.world_metrics(run, meta, c, info, diag)
    s = p5_score.score(run)
    ice = water_path.model(run)
    s["iwp"] = 1e3 * water_path.band_mean(ice["lat"], ice["iwp"], -90, 90)
    verdict = {}

    def line(part, text, ok):
        verdict.setdefault(part, []).append(bool(ok))
        print(f"  {part:2s} {'ok  ' if ok else 'FAIL'} {text}")

    health = scorecard.health_rows(meta)
    line("A", f"run health: {len(health)} rows, failing: {[r[0] for r in health if r[1] == 'fail'] or 'none'}", health and all(r[1] != "fail" for r in health))
    for text, v, lim in (("energy closure of the atmosphere, W m-2", w["energy_closure_atm_W_m2"], 0.5),
                         ("water closure of the system, mm/day", w["water_closure_system_mm_day"], 1e-3),
                         ("water closure of the atmosphere with cloud water, kg m-2 s-1", w["water_closure_kg_m2_s"], 1e-9),
                         ("humidity fixer, % of the vapour per day", w["fixer_percent_per_day"], 1.0), ("G", w["storm_index_G"], 2.0)):
        line("A", f"{text}: {v:.3g} (limit {lim:.3g})", v <= lim)
    if two_years:
        d, lim = rows(run), steadiness_limits()
        a, b = months(d, 7, 181), months(d, 8, 181)
        line("B", f"cloud water July-December, years 7 and 8: {a[0]:.1f}, {b[0]:.1f} g m-2, {100 * (b[0] / a[0] - 1):+.2f} % (limit {100 * lim['cloud_water']:.1f} %)", abs(b[0] / a[0] - 1) <= lim["cloud_water"])
        print(f"     beside it, net TOA: {b[1] - a[1]:+.2f} W m-2")
        a, b = months(d, 7), months(d, 8)
        print(f"     beside it, March-December: {a[0]:.1f}, {b[0]:.1f} g m-2, {100 * (b[0] / a[0] - 1):+.2f} %; net TOA {b[1] - a[1]:+.2f} W m-2 (noise {lim['net_toa']:.2f})")
    line("C1", f"E4 = {s['E']['E4']:.2f} (limit 1)", s["E"]["E4"] <= 1)
    lost = [n for n, ok in zip(p5_rows.SHORT[:-1], s["p5_pass"][:-1]) if not ok]
    line("C2", f"P5 rows failing without the cost row: {len(lost)} (limit 2): {lost}", len(lost) <= 2)
    p = s["p4"]
    v = np.array([p[k] for k in BANDS])
    out = [k for k, x in zip(BANDS, v) if not BANDS[k][0] <= x <= BANDS[k][1]]
    line("C3", f"zonal shape of the cover (P4 criterion 3): {p['shape_notes']}", p["shape"])
    print("     " + ", ".join(f"{k} {x:.3f}" for k, x in zip(BANDS, v)))
    share, cover, best = reach(v)
    now = online(CONTROL)[list(BANDS).index("cover")]
    print(f"     outside the P4 bands: {out or 'none'}; {100 * share:.1f} % of the cover-knob sets bring all six inside; least move: {best}")
    if share > 0:
        print(f"     largest cover among the reaching sets: {cover:.3f} (control {now:.3f})")
    line("C3", "in the P4 bands as it is" if not out else "within reach of the cover knobs" if share > 0 else "out of reach of the cover knobs", not out or share > 0)
    print(f"beside it: rain {s['precip']:.3f} mm/day, J {s['J']:.2f}, E {({k: round(x, 2) for k, x in s['E'].items()})}")
    print(f"beside it: ice water, global mean {s['iwp']:.1f} g m-2, liquid {s['lwp']['global']:.1f} (not judged)")
    bad = [k for k, x in verdict.items() if not all(x)]
    if not bad:
        reached = "within reach only with less cloud than now" if share > 0 and cover < now else "errors within reach of a tuning"
        print("VERDICT: PASS" + (f", {reached}" if out else " as it is"))
    else:
        print("VERDICT: NOT PASSED: " + ("not shown steady (B alone)" if bad == ["B"] else ", ".join(bad)))


def closure(run, start=GATE / "restart"):
    """Vapour and cloud water of the two restarts (mean of both leapfrog levels, free of the time step's 2 dt noise) against
    evaporation less precipitation of the whole run [kg m-2 s-1]."""
    import restart_regrid as rr
    meta = json.loads((pathlib.Path(run) / "meta.json").read_text())
    trunc, nlat, nlon = meta["truncation"], len(meta["grid"]["lat"]), len(meta["grid"]["lon"])
    w = rr.gauss(nlat)[1]

    def state(d):
        head = json.loads((d / "restart.json").read_text())
        sc, ds = head["scalars"], np.diff(head["config"]["sigma_half"])
        out = {}
        for it in (0, 1):
            if (d / f"curr_gtracer{it}_000.npy").exists():
                v = 0.0
                for lev in ("prev", "curr"):
                    ps = np.exp(rr.synth(rr.read_spec(d / f"{lev}_lnps.npy"), trunc, nlat, nlon))
                    col = sum(rr.unpack(d / f"{lev}_gtracer{it}_{k:03d}.npy", nlat * nlon) * ds[k] for k in range(len(ds))).reshape(nlat, nlon)
                    v += 0.5 * ((col * ps).mean(1) * w).sum() / w.sum() / meta["planet"]["gravity"]
                out[it] = v
        return out, sc

    area = 4 * math.pi * meta["planet"]["radius"] ** 2
    (a, sa), (b, sb) = state(pathlib.Path(start)), state(pathlib.Path(run) / "restart")
    span = (sb["steps"] - sa["steps"]) * meta["config"]["dt"]
    ep = ((sb["budget_evap"] - sb["budget_precip"]) - (sa["budget_evap"] - sa["budget_precip"])) / area
    dw = sum(b.values()) - sum(a.values())
    print(f"{run}: {span / 86400:.2f} days; vapour {a[0]:.4f} -> {b[0]:.4f}, cloud water {a.get(1, 0):.4f} -> {b.get(1, 0):.4f} kg m-2; "
          f"change {dw:.6f}, evaporation - rain {ep:.6f}; residual {(dw - ep) / span:.2e} kg m-2 s-1 (limit 1e-9)")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("limits")
    s.add_parser("score").add_argument("run")
    s.add_parser("score-control")
    s.add_parser("closure").add_argument("run")
    o = a.parse_args()
    if o.cmd == "limits":
        limits()
    elif o.cmd == "closure":
        closure(o.run)
    elif o.cmd == "score":
        score(o.run)
    else:
        score(CONTROL, two_years=False)


if __name__ == "__main__":
    main()
