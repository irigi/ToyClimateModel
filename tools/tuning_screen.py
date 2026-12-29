#!/usr/bin/env python3
"""Offline cloud screen of the Earth tuning (docs/plans/earth-tuning.md, section 5, steps 2 to 4; what was to be built:
docs/plans/earth-tuning-screen.md).

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P -I tools/tuning_screen.py RUN --score RUN.json --exe TOYCLIM --check     # always first: the run's own set against its maps
    $P -I tools/tuning_screen.py RUN --score RUN.json --exe TOYCLIM --json out.json --workers 4

RUN.json comes from tools/tuning_score.py. Physics and bookkeeping are those of tools/q53_screen.py and tools/archive/p5_dense.py, whose
functions are used: each set's clouds are diagnosed anew on the run's saved air, the model's own radiation (`toyclim radiation`) gives the
fluxes, and every result is the run's own value plus the offline difference to set 0, the run's own constants. New here:
- five constants are turned, `r_liquid` among them; `rh_crit_surface`, `conv_coef`, `conv_max` stay at the run's values;
- 16 single-change sets, a tenth of the range up and down for all eight constants (cut at the range's ends, the step really made is
  printed): information, never candidates;
- cloud water on the sea areas of E4n, all longitudes: value of a set = the run's own value x (set / set 0), then s, C and J;
- the net and N1 on the exact sum: the run's `cum_toa_net` plus the offline change; H2: |clouds' part of the sunlight error| no larger
  than the run's own;
- choice (section 5, step 4): the two lowest J that lie at least 0.05 of a range apart in one constant, then the set nearest the run's
  constants with a J below set 0. Fewer: the list stays short, nothing is filled up. The set with the smallest cloud error is printed with
  its place in J, as information, and is not run (question 410).

Clouds are fewer while the sun shines, and the snapshots are all from 0 h UTC: the clouds' effect on sunlight of every column is multiplied
by the run's own cover in the hours of sun over its cover at 0 h, from the hourly `clt_now` (docs/plans/earth-tuning-offset.md).
The factor assumes that the daily cycle of clouds does not change with the constants; this is not checked for lts_intercept and r_liquid.
The candidates' real runs judge that.
The screen's radiation is trusted as a GLOBAL MEAN ONLY: by area its offset is large in places (+6.0 W/m2 at 15-40 N clear of rain).
Terms that read sunlight by area: E1 (seven bands), E2 (20 S to 20 N) and, for information, d_sw_trop. They are the run's own band value
plus the offline difference to set 0, so an offset common to all sets cancels. NOT cancelled: an error proportional to the change, and a
daily cycle that shifts with the constants (the factor above is the run's own for every set, also where a set has much more or less cloud).

Round 2 screens the state of a candidate; the reference stays the start run (--start): H2, "J below the start's", "nearest today's
constants" and the mark "without cloud water worse" are then read against it. Set 0, to which the offline differences are taken, is always
the screened run.

An older program ignores `r_liquid` without a word: the tool first asks the program for 17 um, which it must refuse.
State: the first year of the run's climatology window, every second 5-day snapshot, every 8th longitude for the radiation.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "archive"))
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np  # noqa: E402

import cloud_water_limit as cw  # noqa: E402
import p5_dense as pd  # noqa: E402
import p5_offline as po  # noqa: E402
import q53_screen as q53  # noqa: E402
import tuning_score as ts  # noqa: E402
from q13_step1 import SEAS, Run  # noqa: E402
from q13_v4 import insolation, low_cover, rh_cloud, sigma_half, total_cover  # noqa: E402

G, RD = po.G, po.RD
SEED, SETS, GAP = 20261230, 1024, 0.05
KEYS = pd.KEYS + ("r_liquid",)
# (low, high, in log): docs/tuning.md; r_liquid: question 400
RANGES = {"rh_crit_surface": (0.75, 0.95, False), "rh_crit_upper": (0.75, 0.95, False), "water_ratio": (0.005, 0.05, False),
          "water_max": (1e-4, 1e-3, True), "conv_coef": (0.05, 0.25, False), "conv_max": (0.3, 0.8, False),
          "lts_intercept": (-0.75, -0.35, False), "r_liquid": (8.0, 14.0, False)}
TURNED = ("rh_crit_upper", "water_ratio", "water_max", "lts_intercept", "r_liquid")
# keys of [clouds] the sets do not carry: the screen's cloud functions hold them at these values
FIXED = {"scheme": "diagnostic", "rh_crit_exponent": 4.0, "low_cloud": "slingo_lts", "lts_slope": 0.057, "low_thickness": 320.0,
         "low_thickness_pressure": 68000.0, "r_ice": 30.0, "k_lw_liquid": 0.090361}
NO_EFFECT = ("cre_split", "cre_split_low_sigma")
N1 = (-1.98, 4.02)
OFF = "offline off by up to 8 %, steers nothing"  # mark of the ten areas outside J (question 412; S7 of the list is missed as written)
LIMIT = {"albedo": 0.005, "sw_cre": 2.0, "lw_cre": 2.0}  # the check against the run


# ---- sets ---------------------------------------------------------------------------------------------------------------
def scaled(k, x):
    lo, hi, log = RANGES[k]
    return (math.log(x / lo) / math.log(hi / lo)) if log else (x - lo) / (hi - lo)


def unscaled(k, u):
    lo, hi, log = RANGES[k]
    return lo * math.exp(u * math.log(hi / lo)) if log else lo + u * (hi - lo)


def own_set(run, given=None):
    """The run's own constants: its `meta.json`, and the defaults of its program for keys the case does not name."""
    c = dict(run.meta["config"]["physics"]["clouds"])
    for k, v in FIXED.items():
        if c.get(k, v) != v:
            raise SystemExit(f"the run has [clouds] {k} = {c[k]}; the screen computes with {v}")
    odd = sorted(set(c) - set(KEYS) - set(FIXED) - set(NO_EFFECT))
    if odd:
        raise SystemExit(f"[clouds] {', '.join(odd)}: the screen does not know these keys")
    if given:
        return {k: float(given.get(k, 10.0)) if k == "r_liquid" else float(given[k]) for k in KEYS}
    lost = [k for k in KEYS if k not in c and k != "r_liquid"]
    if lost:
        head = run.meta["git_hash"].removesuffix("-dirty")
        if subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", q53.DEFAULTS_X81_COMMIT, head]).returncode:
            raise SystemExit(f"{', '.join(lost)} not in the case, and the program ({head}) is older than today's defaults: give --own")
    d = dict(zip(pd.KEYS, q53.DEFAULTS_X81)) | {"r_liquid": 10.0}
    return {k: float(c.get(k, d[k])) for k in KEYS}


def candidates(own, n=SETS, seed=SEED):
    """n sets by Latin hypercube in the turned constants, the held ones at the run's values."""
    rng = np.random.default_rng(seed)
    u = np.stack([(rng.permutation(n) + rng.random(n)) / n for _ in TURNED], 1)
    return {f"x{i}": own | {k: unscaled(k, u[i, j]) for j, k in enumerate(TURNED)} for i in range(n)}


def singles(own):
    """A tenth of the range up and down in one constant at a time, never outside the range (nor further out than the run is)."""
    out = {}
    for k in KEYS:
        x = scaled(k, own[k])
        for word, d in (("down", -0.1), ("up", 0.1)):
            out[f"{k} {word}"] = own | {k: unscaled(k, min(max(x + d, min(0.0, x)), max(1.0, x)))}
    return out


# ---- clouds and radiation of one snapshot -------------------------------------------------------------------------------
def air(run, step, lons):
    """What the cloud functions need of a snapshot, over the columns of the longitudes `lons` (row by row)."""
    def ld(n):
        a = np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(-1, run.nlat, run.nlon)
        return a[:, :, lons].reshape(a.shape[0], -1)
    cl, cls, t, q, rh, om = (ld(n) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, tsfc, land, sic = (ld(n)[0] for n in ("ps", "ts", "land", "sic"))
    p_half = sigma_half(run)[:, None] * ps[None, :]
    p = run.sigma[:, None] * ps[None, :]
    cs = np.minimum(cls, cl)
    f_ocn = (1 - land) * (1 - sic)
    valid, kb, lts, rcap = pd.stratus_parts(t, rh, p, ps, tsfc, f_ocn)
    return {"n": ps.size, "t": t, "q": q, "rh": rh, "om": om, "ps": ps, "ts": tsfc, "land": land, "sic": sic, "p_half": p_half,
            "dp": np.diff(p_half, axis=0), "p": p, "sig": run.sigma[:, None], "qs": q / np.maximum(rh, 1e-9),
            "cv": np.clip(np.where(cs < 1, 1 - (1 - cl) / np.maximum(1 - cs, 1e-12), 0.0), 0, 1),
            "fi": np.clip((273.15 - t) / 20.0, 0, 1), "dz": RD * t / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6)),
            "f_ocn": f_ocn, "valid": valid, "kb": kb, "lts": lts, "rcap": rcap}


def clouds(a, k, cc0):
    """Cover, in-cloud liquid and in-cloud ice [kg m-2] by layer for the constants k; cc0 = the run's own conv_coef."""
    col = np.arange(a["n"])
    cs = rh_cloud(a["rh"], a["q"], a["om"], a["p"], a["sig"], k["rh_crit_surface"], k["rh_crit_upper"], 4.0, 0.8)
    strat = np.clip(a["f_ocn"] * (0.057 * a["lts"] + k["lts_intercept"]), 0, 1)
    cur = cs[a["kb"], col]
    cs[a["kb"], col] = np.where(a["valid"], np.maximum(cur, np.maximum(0.0, np.minimum(strat, a["rcap"]))), cur)
    cv = np.where(a["cv"] > 0, np.minimum(k["conv_max"], a["cv"] * k["conv_coef"] / cc0), 0.0)
    c = 1 - (1 - cs) * (1 - cv)
    w = np.where(c > 0, np.minimum(k["water_ratio"] * a["qs"], k["water_max"]) * a["dp"] / G, 0.0)
    w = w * pd.cap_factors(c, cs, cv, a["dz"], a["p"])
    return c, (1 - a["fi"]) * w, a["fi"] * w


def sun(orb, rate, time):
    """(declination, flux, longitude under the sun) as crates/toyclim-core/src/system/orbit.rs computes them."""
    e, eps = orb["eccentricity"], math.radians(orb["obliquity"])
    peri, l0 = math.radians(orb["perihelion_longitude"]), math.radians(orb["start_solar_longitude"])
    nu0 = l0 - peri
    e0 = 2 * math.atan2(math.sqrt(1 - e) * math.sin(nu0 / 2), math.sqrt(1 + e) * math.cos(nu0 / 2))
    m = e0 - e * math.sin(e0) + 2 * math.pi * time / orb["year"]
    x = m
    for _ in range(30):
        x -= (x - e * math.sin(x) - m) / (1 - e * math.cos(x))
    # the full turns of the orbit are kept in ls - l0 only modulo a turn: enough for a longitude
    ls = 2 * math.atan2(math.sqrt(1 + e) * math.sin(x / 2), math.sqrt(1 - e) * math.cos(x / 2)) + peri
    red = lambda a: (math.atan2(math.cos(eps) * math.sin(a), math.cos(a)) - a + math.pi) % (2 * math.pi) - math.pi  # noqa: E731
    r = 1 - e * math.cos(x)
    lon = math.radians(orb["substellar_lon"]) - rate * time + (ls - l0) + red(ls) - red(l0)
    return math.asin(math.sin(eps) * math.sin(ls)), orb["instellation"] / r**2, lon


def zenith(run, time, lons):
    """cos zenith and flux on all rows x lons at one moment."""
    d, flux, sub = sun(run.meta["config"]["orbit"], run.meta["planet"]["rotation_rate"], time)
    la, lo = np.radians(run.lat)[:, None], np.radians(run.lon)[None, lons]
    mu = np.maximum(np.sin(la) * math.sin(d) + np.cos(la) * math.cos(d) * np.cos(lo - sub), 0.0)
    return mu, flux * mu


def sunlit(run, start):
    """[month, lat, lon]: cloud cover weighted with the sun of the hour over the cover at the hour of the snapshots (0 h UTC), from the
    hourly `clt_now` of the year beginning at `start` [s]; 1 where that cover is below 0.02 or the sun does not rise. None without the
    stream. Why: docs/plans/earth-tuning-offset.md (clouds are fewer by day, and the snapshots see a longitude always at the same hour)."""
    d = run.path / "weather"
    if not (d / "clt_now").is_dir():
        return None
    info = next(f for f in json.loads((d / "weather.json").read_text())["fields"] if f["name"] == "clt_now")
    time = np.concatenate([np.load(f) for f in sorted((d / "time").glob("*.npy"))])
    lit, light, still = (np.zeros((12, run.nlat, run.nlon)) for _ in range(3))
    count, i, hours = np.zeros(12), 0, 0
    for f in sorted((d / "clt_now").glob("*.npy")):
        for x in np.load(f, mmap_mode="r"):
            if start < time[i] <= start + run.year:
                m = run.month_of(time[i] - 1.0) - 1
                c = np.asarray(x, np.float32) / info["scale"] + info["offset"]
                s = zenith(run, time[i], np.arange(run.nlon))[1]
                lit[m] += s * c
                light[m] += s
                hours += 1
                if time[i] % 86400 == 0:
                    still[m] += c
                    count[m] += 1
            i += 1
    # 8766 hours and about 30 midnights a month; a stream with gaps would silently leave months as they were
    if hours < 8760 or count.min() < 28:
        raise SystemExit(f"{d}: {hours} hours and {count.min():.0f} midnights in the poorest month; the whole year is needed")
    still = still / count[:, None, None]
    ok = (still >= 0.02) & (light > 0)
    return np.where(ok, lit / np.where(ok, light * still, 1.0), 1.0)


def radiate(cols, spec):
    with tempfile.TemporaryDirectory() as d:
        kf, cf = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        kf.write_text(spec["knobs"])
        cf.write_text(json.dumps(cols))
        r = subprocess.run([spec["exe"], "radiation", "--knobs", str(kf), "--columns", str(cf)], capture_output=True, text=True,
                           env=dict(os.environ, RAYON_NUM_THREADS="1"), cwd=ROOT)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return [(x["olr"], x["sw_up_top"], x["lw_down_sfc"], x["sw_atm"]) for x in json.loads(r.stdout)]


def knows_droplets(spec):
    """True if the program refuses a droplet size outside the fit (an older one ignores the input)."""
    c = {"p_half": [0.0, 5e4, 1e5], "t": [250.0, 280.0], "q": [1e-4, 5e-3], "ts": 288.0, "albedo": [0.1, 0.1], "s0": 300.0, "mu0": 0.5,
         "t_eff": 5772.0, "co2_ppm": 400.0, "cloud": [0.0, 0.5, 0.0, 0.05, 0.0, 0.0]}
    radiate([c], spec)
    try:
        radiate([c | {"r_liquid": 17.0}], spec)
    except RuntimeError as e:
        return "r_liquid" in str(e)
    return False


def sea_weights(run):
    """Areas of E4n and the weight of every model cell in each: [area, cell], as in the frozen tool."""
    _, masks = cw.frozen()
    jy, jx = cw.nearest(run.meta)
    ar = cw.areas(masks)
    cell = (jy[:, None] * run.nlon + jx[None, :]).ravel()
    return list(ar), np.array([np.bincount(cell, (m * cw.W1).ravel() / cw.W1[m].sum(), run.nlat * run.nlon) for m in ar.values()])


def do_snapshot(job):
    path, step, stride, sets, spec = job
    run, nk, cc0 = Run(path), len(sets), sets[0]["conv_coef"]
    a = air(run, step, np.arange(0, run.nlon, stride))
    n = a["n"]
    row = np.repeat(np.arange(run.nlat), n // run.nlat)
    snow = np.clip((273.0 - a["ts"]) / 10.0, 0, 1)
    ground = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
    sea = [0.06 * (1 - a["sic"]) + 0.73 * a["sic"], 0.06 * (1 - a["sic"]) + 0.33 * a["sic"]]
    alb = [sea[b] * (1 - a["land"]) + ground[b] * a["land"] for b in range(2)]
    s0, mu = insolation(step * run.dt, run.lat)
    cols = []
    for i in range(n):
        c = {"p_half": a["p_half"][:, i].tolist(), "t": a["t"][:, i].tolist(), "q": a["q"][:, i].tolist(), "ts": float(a["ts"][i]),
             "albedo": [float(alb[0][i]), float(alb[1][i])], "s0": float(s0[row[i]]), "mu0": float(mu[row[i]]), "t_eff": spec["t_eff"],
             "co2_ppm": 400.0, "mu_min": 0.05}
        cols.append(c | ({"spectrum": spec["spectrum"]} if spec["spectrum"] else {}))
    out = {"rad": np.zeros((run.nlat, nk + 1, 4)), "cov": np.zeros((run.nlat, nk)), "lwp": np.zeros((run.nlat, nk)), "wl": np.zeros((nk, 2)),
           "cnt": np.bincount(row, minlength=run.nlat).astype(float),
           "ins": np.bincount(row, weights=[c["s0"] for c in cols], minlength=run.nlat)}

    def add(res, slot):
        for r, x in zip(row, res):
            out["rad"][r, slot] += x

    clear, sun_in = np.array(radiate(cols, spec)), np.array([c["s0"] for c in cols])
    out["over"] = np.zeros((run.nlat, nk))
    add(clear, nk)  # the last slot is the clear sky
    lit = np.ones(n) if spec.get("lit") is None else spec["lit"][run.month_of(step * run.dt) - 1][:, ::stride].ravel()

    def by_day(res):
        """The clouds' effect on sunlight (columns 1 and 3) as it is while the sun shines."""
        res = np.array(res)
        for k in (1, 3):
            res[:, k] = clear[:, k] + lit * (res[:, k] - clear[:, k])
        return res

    win = np.zeros((2, n), bool)
    for w, lo, hi, s in [(0, 40, 60, "DJF"), (1, -60, -40, "JJA")]:
        if run.month_of(step * run.dt) in SEAS[s]:
            win[w] = (run.lat[row] >= lo) & (run.lat[row] <= hi) & (a["land"] < 0.5)
    wrow = np.asarray(run.w)[row]
    out["wlw"] = np.array([float(wrow[m].sum()) for m in win])
    batch, slots = [], []
    for ik, k in enumerate(sets):
        c, liq, ice = clouds(a, k, cc0)
        # 10 um is the program's own value: left out, so that a set without another size runs on an older program too
        size = {} if k["r_liquid"] == 10.0 else {"r_liquid": k["r_liquid"]}
        batch += [cols[i] | {"cloud": [*c[:, i].tolist(), *liq[:, i].tolist(), *ice[:, i].tolist()]} | size for i in range(n)]
        slots.append(ik)
        np.add.at(out["cov"][:, ik], row, total_cover(c))
        np.add.at(out["lwp"][:, ik], row, np.sum(c * liq, axis=0))
        lc = low_cover(c, a["p"])
        out["wl"][ik] = [float(np.sum(wrow[m] * lc[m])) for m in win]
        if len(batch) >= 8192 or ik == nk - 1:
            res = radiate(batch, spec)
            for j, s in enumerate(slots):
                one = by_day(res[j * n:(j + 1) * n]) if spec.get("lit") is not None else res[j * n:(j + 1) * n]
                add(one, s)
                np.add.at(out["over"][:, s], row, np.maximum(np.array(one)[:, 1] - sun_in, 0.0))
            batch, slots = [], []
    if spec["water"]:
        a = air(run, step, np.arange(run.nlon))
        w = sea_weights(run)[1]
        water = np.zeros((nk, 2, len(w)))
        for ik, k in enumerate(sets):
            c, liq, ice = clouds(a, k, cc0)
            water[ik] = 1e3 * (w @ (c * liq).sum(0)), 1e3 * (w @ (c * ice).sum(0))
        q = 1e3 * a_cloud(run, step)
        out["water"], out["water_saved"] = water, np.stack([w @ (q * (1 - a["fi"])).sum(0), w @ (q * a["fi"]).sum(0)])
    return out


def a_cloud(run, step):
    """The snapshot's own grid-mean cloud water [kg m-2] by layer."""
    c, p = (np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(-1, run.nlat * run.nlon) for n in ("cl", "cldwp"))
    return c * p


# ---- results ------------------------------------------------------------------------------------------------------------
def region_values(online, water, areas):
    """The run's own values of E4n (rows of tools/cloud_water_limit.py) x (set / set 0): [{(region, area): g m-2}] per set."""
    have = {(r["region"], r["area"]): r["value"] for r in online}
    out = []
    for w in water:
        out.append({a: have[a] * (w[1 if a[1] == "band" else 0, i] / water[0][1 if a[1] == "band" else 0, i]) for i, a in enumerate(areas)})
    return out


def finish(e, k, score, value, table):
    """Cloud water, J, exact net and the rules of one set into its row e (from p5_dense.summarise)."""
    p4 = score["p5"]["p4"]
    e["knobs"] = dict(k)
    del e["eligible"]  # the old rule's word; "allowed" is this rule's
    e["s"] = {r: float(cw.score(table, r, value[(r, "clear")])) for r in cw.REG}
    e["outside"] = [f"{r}, {a}" for (r, a), x in value.items() if a != "clear"
                    and cw.quantity(table, r, a, (x, x))[0] != "pass"]
    e["C"], e["E4n"] = ts.capped(list(e["s"].values())), max(e["s"].values())
    e["old_E4"] = e["E"].pop("E4")
    e["J"], e["J_without_C"] = ts.totals(e["E"], list(e["s"].values()))
    e["net_exact"] = score["energy"]["net_exact"] + (e["net_toa"] - p4["net_toa"])
    e["n1"] = bool(N1[0] <= e["net_exact"] <= N1[1])
    f = score["p5"]["filters"]
    e["allowed"] = bool(e["crit12"] and e["cover"] >= 0.51 and f["closure"] and f["map_corr"] and 2.4 <= e["p_est"] <= 3.4
                        and e["h2"] and e["n1"] and e["shape"])


def apart(a, b):
    """Largest distance in one of the turned constants, in ranges."""
    return max(abs(scaled(k, a["knobs"][k]) - scaled(k, b["knobs"][k])) for k in TURNED)


def choose(rows, own):
    """[(name, reason)], at most three; `rows` are the candidate sets, `own` the start run (its J and constants; never a candidate)."""
    ok = sorted((e for e in rows if e["allowed"]), key=lambda e: e["J"])
    picked = []
    for e in ok:
        if len(picked) < 2 and all(apart(e, f) >= GAP for f in picked):
            picked.append(e)
    out = [(e["name"], "lowest J") for e in picked]
    near = [e for e in ok if e["J"] < own["J"]]
    if near:
        e = min(near, key=lambda e: apart(e, own))
        if e not in picked:
            out.append((e["name"], "nearest today's constants with J below the start's"))
    return out


def smallest_cloud_error(rows):
    """Information (question 410): {group: (name, |clouds' part of the sunlight error|, J, place in J, how many)}."""
    out = {}
    for group, sel in (("all sets", rows), ("allowed sets", [e for e in rows if e["allowed"]])):
        if sel:
            e = min(sel, key=lambda e: abs(e["d_sw"]))
            out[group] = (e["name"], abs(e["d_sw"]), e["J"], 1 + sum(f["J"] < e["J"] for f in sel), len(sel))
    return out


def gather(run, sets, spec, steps, stride, workers):
    jobs, tot = [(str(run.path), s, stride, sets, spec) for s in steps], None
    with Pool(workers) as pool:
        for r in pool.imap(do_snapshot, jobs):  # in order, so that the sums do not depend on the number of workers
            tot = r if tot is None else {k: tot[k] + r[k] for k in tot}
    return tot


def results(run, score, names, sets, tot, start=None):
    """Rows of all sets; H2 against the run `start` (a score) if given, else against the screened run."""
    p5, lat = score["p5"], np.asarray(run.lat)
    nk = len(sets)
    rows = pd.summarise(run, p5, [tuple(k[x] for x in pd.KEYS) + (True,) for k in sets],
                        [tot["rad"][..., :2], tot["cov"], tot["lwp"], tot["cnt"], tot["wl"], tot["wlw"]], names)
    r = tot["rad"] / tot["cnt"][:, None, None]
    sw = r[:, nk, 1][:, None] - r[:, :nk, 1]
    cool = r[:, :nk, 0] + r[:, :nk, 2] - r[:, :nk, 3]
    d0 = score["energy"]["d_sw"]
    for ik, e in enumerate(rows):
        dq = pd.band_mean(lat, cool[:, ik] - cool[:, 0], -90, 90)
        e["dq_rad"], e["p_est"] = dq, p5["precip"] + dq / q53.LV_RHO
        e["d_sw"] = d0 + pd.band_mean(lat, sw[:, ik] - sw[:, 0], -90, 90)
        e["d_sw_trop"] = score["energy"]["d_sw_trop"] + pd.band_mean(lat, sw[:, ik] - sw[:, 0], -20, 20)
        e["h2"] = bool(abs(e["d_sw"]) <= abs((start or score)["energy"]["d_sw"]))
    for ik, e in enumerate(rows):
        e["over"] = pd.band_mean(lat, tot["over"][:, ik] / tot["cnt"], -90, 90)
    if "water" in tot:
        table, _ = cw.frozen()
        for e, k, v in zip(rows, sets, region_values(score["e4n"]["rows"], tot["water"], sea_weights(run)[0])):
            finish(e, k, score, v, table)
    return rows


def check(run, score, tot, n):
    """Set 0 offline against the run's maps, and its cloud water against the snapshots' own."""
    lat, p4 = np.asarray(run.lat), score["p5"]["p4"]
    r = tot["rad"] / tot["cnt"][:, None, None]
    glob = lambda z: pd.band_mean(lat, z, -90, 90)  # noqa: E731
    off = {"albedo": glob(r[:, 0, 1]) / glob(tot["ins"] / tot["cnt"]), "sw_cre": glob(r[:, 1, 1] - r[:, 0, 1]), "lw_cre": glob(r[:, 1, 0] - r[:, 0, 0])}
    ok = True
    print(f"check of the run's own set, {n} snapshots (offline, the run's maps, difference, limit)")
    for k, lim in LIMIT.items():
        d = off[k] - p4[k]
        ok &= abs(d) <= lim
        print(f"  {k}: {off[k]:.4f}  {p4[k]:.4f}  {d:+.4f}  {lim}  {'ok' if abs(d) <= lim else 'MISSED'}")
    bands = score["p5"]["bands"]
    print("  information, no limit: offset of the clouds' effect by band, sunlight / heat: " + "; ".join(
        f"{b} {pd.band_mean(lat, r[:, 1, 1] - r[:, 0, 1], lo, hi) - bands[b]['sw']:+.1f} / {pd.band_mean(lat, r[:, 1, 0] - r[:, 0, 0], lo, hi) - bands[b]['lw']:+.1f}"
        for b, lo, hi in pd.cre_bands.BANDS[:-1]))
    print(f"  information, no limit: sunlight reflected beyond what comes in, from large factors in single columns: {glob(tot['over'][:, 0] / tot['cnt']):.4f} W/m2")
    for i, a in enumerate(sea_weights(run)[0]):
        j = 1 if a[1] == "band" else 0
        d = tot["water"][0][j, i] / tot["water_saved"][j, i] - 1
        steers = a[1] == "clear"  # question 412: only the five areas in J count
        ok &= abs(d) <= 0.05 or not steers
        print(f"  cloud water, {a[0]}, {'ice' if j else 'liquid'}, {a[1]}: offline / saved - 1 = {d:+.4f}  "
              + (("ok" if abs(d) <= 0.05 else "MISSED") if steers else OFF))
    print("CHECK PASSED" if ok else "CHECK MISSED: one repair, then stop (plan, section 5)")
    return ok


def line(e):
    return (f"J {e['J']:.2f} (without C {e['J_without_C']:.2f}), E4n {e['E4n']:.2f}, exact net {e['net_exact']:+.2f}, cloud effect {e['sw_cre']:.1f}/{e['lw_cre']:.1f}, "
            f"clouds' error {e['d_sw']:+.2f}, rain {e['p_est']:.2f}")


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--score", required=True, help="JSON of tools/tuning_score.py for this run")
    ap.add_argument("--exe", required=True)
    ap.add_argument("--own", help="JSON of the run's own constants, if its program is older than today's defaults")
    ap.add_argument("--start", help="round 2: JSON of tools/tuning_score.py for the START run, the reference of H2 and of the choice")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    run = Run(pathlib.Path(a.run).resolve())
    score = json.loads(pathlib.Path(a.score).read_text())
    if pathlib.Path(score["run"]) != run.path:
        ap.error(f"{a.score} is the score of {score['run']}")
    own = own_set(run, json.loads(pathlib.Path(a.own).read_text()) if a.own else None)
    print("set 0, the run's own constants: " + ", ".join(f"{k} {v:.6g}" for k, v in own.items()))
    star = run.meta["config"]["system"]["star"]
    knobs = {k: v for k, v in run.meta["config"]["physics"]["radiation"].items() if k != "scheme"}
    spec = {"exe": str(pathlib.Path(a.exe).resolve()), "knobs": "".join(f"{k} = {json.dumps(v)}\n" for k, v in knobs.items()),
            "spectrum": star.get("spectrum"), "t_eff": float(star["t_eff"]), "water": True}
    print(f"program {spec['exe']}, sha256 {sha(spec['exe'])[:16]}")
    if not knows_droplets(spec):
        ap.error("this program ignores r_liquid (it accepted 17 um)")
    start = json.loads((run.path / "climatology/sums.json").read_text())["start_s"]
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if start <= t < start + run.year][::2]
    if len(steps) != 37:
        ap.error(f"{len(steps)} snapshots of the first read year, 37 expected")
    spec["lit"] = sunlit(run, start)
    if spec["lit"] is None:
        ap.error("no hourly clt_now in the run's output: the offline sunlight would be 1 to 2 W/m2 off (docs/plans/earth-tuning-offset.md)")
    print(f"clouds' effect on sunlight brought to the hours of sun, factor {np.mean(spec['lit']):.3f} on average")
    if a.check:
        raise SystemExit(0 if check(run, score, gather(run, [own], spec, steps, 8, a.workers), len(steps)) else 1)
    if not a.json:
        ap.error("--json is needed for the record")
    named = {"own": own} | singles(own) | candidates(own)
    names, sets = list(named), list(named.values())
    tot = gather(run, sets, spec, steps, 8, a.workers)
    if not check(run, score, tot | {"rad": tot["rad"][:, [0, len(sets)]]}, len(steps)):
        raise SystemExit("nothing is chosen")
    start_run = json.loads(pathlib.Path(a.start).read_text()) if a.start else None
    rows = results(run, score, names, sets, tot, start_run)
    base, single, cand = rows[0], rows[1:17], rows[17:]
    ref = base if start_run is None else {"J": start_run["J"], "J_without_C": start_run["J_without_C"], "knobs": own_set(Run(pathlib.Path(start_run["run"])))}
    picks, least = choose(cand, ref), smallest_cloud_error(cand)
    print("reference of H2 and of the choice: " + ("the screened run itself (round 1)" if start_run is None else f"the start run {start_run['run']}") + f", J {ref['J']:.2f}")
    print(f"set 0: {line(base)}\nsingle changes, information (change against set 0)")
    for e in single:
        k = e["name"].split()[0]
        if e["name"] == "conv_max up":  # the saved cover is already cut at the run's own conv_max: a higher one cannot show
            print(f"  {e['name']:22s} NOT COMPUTABLE from the saved cover (already cut at {own[k]:.3f})")
            continue
        print(f"  {e['name']:22s} step {scaled(k, e['knobs'][k]) - scaled(k, own[k]):+.3f} of the range: J {e['J'] - base['J']:+.2f}, net {e['net_exact'] - base['net_exact']:+.2f}, "
              f"cloud effect {e['sw_cre'] - base['sw_cre']:+.2f}/{e['lw_cre'] - base['lw_cre']:+.2f}, rain {e['p_est'] - base['p_est']:+.3f}"
              + ("   (too strong where the saved cover was cut at conv_max)" if e["name"] == "conv_coef down" else ""))
    print(f"{len(cand)} sets, allowed {sum(e['allowed'] for e in cand)}; missed by: "
          + ", ".join(f"{w} {sum(not f(e) for e in cand)}" for w, f in (("energy rows", lambda e: e["crit12"]), ("cover", lambda e: e["cover"] >= 0.51),
                      ("rain", lambda e: 2.4 <= e["p_est"] <= 3.4), ("H2", lambda e: e["h2"]), ("N1", lambda e: e["n1"]), ("shape", lambda e: e["shape"]))))
    print(f"information: sunlight reflected beyond what comes in, at most {max(e['over'] for e in rows):.4f} W/m2 in any set (set 0: {base['over']:.4f})")
    by = {e["name"]: e for e in cand}
    for n, why in picks:
        worse = "  WITHOUT CLOUD WATER WORSE THAN THE START RUN" if by[n]["J_without_C"] > ref["J_without_C"] else ""
        print(f"PICK {n} ({why}): {line(by[n])}{worse}\n     " + ", ".join(f"{k} {by[n]['knobs'][k]:.5g}" for k in TURNED))
        print(f"     rainy sea and ice outside their brackets ({OFF}): " + ("; ".join(by[n]["outside"]) or "none"))
    if len(picks) < 3:
        print(f"{len(picks)} of at most 3 picks; the list stays short")
    for group, (n, err, j, place, m) in least.items():
        print(f"information, not run (question 410): smallest cloud error of {group}: {n}, {err:.2f} W/m2, J {j:.2f}, place {place} of {m} in J")
    git = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    pathlib.Path(a.json).write_text(json.dumps({
        "run": str(run.path), "commit": git, "tool_sha256": sha(__file__), "exe": spec["exe"], "exe_sha256": sha(spec["exe"]), "seed": SEED,
        "steps": steps, "own": own, "start": start_run and start_run["run"], "picks": picks, "smallest_cloud_error": least, "sets": rows}, default=float))


if __name__ == "__main__":
    main()
