#!/usr/bin/env python3
"""Water and heat budget by process of the gate Earth over dry land (docs/progress.md, entry "2026-12-22 — P7: water and heat
budget by process of the gate Earth"; the reading rules there were committed before any result).

    python tools/water_budget.py saved           # from the saved gate years: place and season of the excess, wind direction
                                                 # on rain days, spread of the relative humidity on rainless days
    python tools/water_budget.py budget RUN      # the budget of a run with heat_budget, vapour_budget and monthly = true
    python tools/water_budget.py figure          # docs/figures/P8/water_budget_dry_land.png from the JSON of `budget`

Run folders are only read. Output: out/water_budget/*.json. Observation: GPCP v2.3 monthly means 1991-2020 (Adler et al. 2018)
on the model grid. The regions are applied here, outside the model. `grid`, `regions`, `qsat` and the form of `evaporation`
are those of tools/dry_rain.py (PR #147), so that both speak of the same cells. Self-test: tools/test_water_budget.py.
"""
import argparse
import json
import os
import pathlib

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "water_budget"
DATA = pathlib.Path(os.environ.get("TOYCLIM_DATA", "/home/blue-whale/Projects/ToyClimateModel"))
G, YEAR, CP, KAPPA = 9.80616, 365.25 * 86400, 1004.64, 287.04 / 1004.64
MLEN = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])  # of the observation
MONTH = YEAR / 12  # of the model, whose calendar has twelve equal months [s]
BOXES = [("Sahara", 18, 30, -10, 30), ("Arabia", 18, 28, 42, 55), ("central Asia", 36, 48, 52, 80),
         ("Australia", -30, -20, 120, 140), ("SW US", 30, 40, -120, -105), ("southern Africa", -30, -18, 14, 28)]
# layers by half levels of sigma
LAYERS = {"boundary layer": (0.90330029, 1.0), "lower": (0.64920969, 0.90330029), "middle": (0.39871865, 0.64920969),
          "upper": (0.15039371, 0.39871865), "above": (0.0, 0.15039371)}
FREE = ("lower", "middle", "upper")
# reported groups of the model's terms; every term belongs to exactly one, anything unknown is an error
VGROUP = {"transport": ["sl_advection"], "boundary layer mixing": ["kprofile_boundary_layer"],
          "convection": ["simplified_betts_miller", "dry_adjustment"], "condensation": ["large_scale_condensation", "cloud_water"],
          "rain evaporation": ["rain_evaporation"], "fixer, clip, filter": ["sl_mass_fixer", "sl_clip", "time_filter"],
          "other schemes": ["two_stream_radiation", "moisture_probe", "precipitation_fall", "diagnostic_clouds", "sponge"]}
HGROUP = {"horizontal advection": ["advection_h"], "vertical motion": ["advection_v", "adiabatic"],
          "radiation": ["two_stream_radiation", "shortwave"], "boundary layer mixing": ["kprofile_boundary_layer"],
          "convection": ["simplified_betts_miller", "dry_adjustment"],
          "condensation": ["large_scale_condensation", "cloud_water", "precipitation_fall"], "rain evaporation": ["rain_evaporation"], "diffusion": ["hyperdiffusion"],
          "other numerics": ["truncation", "semi_implicit", "energy_fixer", "time_filter"],
          "other schemes": ["moisture_probe", "diagnostic_clouds", "sponge"]}
TOL_K_DAY, TOL_MM_YR = 0.01, 1.0


# ---- pure functions (tested) ------------------------------------------------------------------------------------------
def grid(nlat=64, nlon=128):
    x, w = np.polynomial.legendre.leggauss(nlat)
    return np.degrees(np.arcsin(x[::-1])), np.arange(nlon) * 360.0 / nlon, w[::-1][:, None] * np.ones(nlon)


def regions(p_year, land, lat, lon):
    """Masks from the observed annual rain [mm/yr], the land fraction and the boxes; never from the model's rain."""
    la, lo = np.meshgrid(lat, (lon + 180) % 360 - 180, indexing="ij")
    ld, low = land >= 0.5, abs(la) < 60
    driest, dry = ld & (p_year < 250), ld & (p_year >= 250) & (p_year < 500)
    m = {"driest": driest, "driest <60°": driest & low, "dry": dry, "dry <60°": dry & low, "rest": ld & (p_year >= 500)}
    for n, s, no, w, e in BOXES:
        m[n] = ld & (la >= s) & (la <= no) & (lo >= w) & (lo <= e)
    return m | {"all land": ld}


def qsat(t, p):
    """Mixed-phase saturation of the IFS (Cy41r2 Part IV, eqs. 7.4-7.6, 7.90), the rule of the model's gate Earth."""
    e = lambda a3, a4: 611.21 * np.exp(a3 * (t - 273.16) / (t - a4))  # noqa: E731
    al = np.clip((t - 250.16) / 23.0, 0, 1) ** 2
    es = np.minimum(al * e(17.502, 32.19) + (1 - al) * e(22.587, -0.7), 0.5 * p)
    eps = 287.04 / 461.5
    return eps * es / (p - (1 - eps) * es)


def dry_axis(p_year, land, lat):
    """Rows of the least land-mean observed rain between 10° and 45° in the (north, south)."""
    ld = land >= 0.5
    z = np.where(ld.any(1), (p_year * ld).sum(1) / np.maximum(ld.sum(1), 1), np.inf)
    return [int(np.where((s * lat >= 10) & (s * lat <= 45), z, np.inf).argmin()) for s in (1, -1)]


def season_flank(lat, axis):
    """warm [12, lat] (May-Oct north, Nov-Apr south) and poleward [lat] (the axis row included)."""
    may_oct = (np.arange(12) >= 4) & (np.arange(12) <= 9)
    warm = np.where(lat > 0, may_oct[:, None], ~may_oct[:, None])
    a = np.where(lat > 0, lat[axis[0]], -lat[axis[1]])
    return warm, abs(lat) >= a - 1e-9


def displaced(shares):
    """The reading fixed in the plan, from the four shares of the net annual excess."""
    x = max(shares)
    return ("consistent with a displaced rain belt or storm track" if x >= 2 / 3 else
            "not the main explanation" if x <= 0.5 else "partly")


def quadrant(u, v, lat):
    """Where the wind blows from: 0 poleward, 1 equatorward, 2 west, 3 east (the larger component decides)."""
    to_pole = v * np.sign(lat)
    return np.where(abs(v) >= abs(u), np.where(to_pole < 0, 0, 1), np.where(u > 0, 2, 3))


def group(names, terms, groups):
    """Sums of terms [term, ...] per group; every name must be in exactly one group."""
    of = {n: g for g, ns in groups.items() for n in ns}
    unknown = set(names) - set(of)
    if unknown:
        raise ValueError(f"terms without a group: {sorted(unknown)}")
    return {g: sum((terms[i] for i, n in enumerate(names) if of[n] == g), np.zeros(terms.shape[1:])) for g in groups}


def layer_index(half):
    """{layer: indices of the model levels in it}; the edges must be half levels."""
    out = {}
    for n, (a, b) in LAYERS.items():
        i, j = (int(abs(np.asarray(half) - x).argmin()) for x in (a, b))
        if max(abs(half[i] - a), abs(half[j] - b)) > 1e-6:
            raise ValueError(f"layer {n}: its edges are not half levels of this run")
        out[n] = np.arange(i, j)
    return out


def evaporation(formed, rh, qs, dp, ke=1e-5, dt=900.0, base_rh=0.8, rain_share=None):
    """Share of the condensate `formed` [kg m-2 s-1 per level, top to bottom] that evaporates below the levels where it forms:
    E = ke (1 - RH) F^1/2 (Sundqvist 1988 as in CAM 3.0, NCAR/TN-464 p. 96, eq. 4.139: ke = 1e-5 for stratiform rain), only in
    levels with RH < base_rh, bounded by the flux and by saturation in one step. `rain_share`: share of the time in which it
    rains; the flux while it rains is F / rain_share. No feedback of the added vapour. Returns the lost share [...]."""
    f = np.zeros(formed.shape[1:])
    lost = np.zeros(formed.shape[1:])
    s = 1.0 if rain_share is None else np.clip(rain_share, 1e-3, 1)
    for k in range(len(formed)):
        dry = np.clip(1 - rh[k], 0, None) * (rh[k] < base_rh)
        e = np.minimum(ke * dry * np.sqrt(f / s), dry * qs[k] / dt) * dp[k] / G * s
        e = np.minimum(e, f)
        lost += e
        f = f - e + np.clip(formed[k], 0, None)
    tot = np.clip(formed, 0, None).sum(0)
    return np.where(tot > 0, lost / np.where(tot > 0, tot, 1), 0.0)


# ---- the saved gate years ---------------------------------------------------------------------------------------------
def observed():
    lat, lon, w = grid()
    obs = np.load(DATA / "reference/derived/t42/pr.npy").astype(float) * MLEN[:, None, None]
    land = np.load(DATA / "reference/derived/t42/land.npy")
    return lat, lon, w, obs, land, regions(obs.sum(0), land, lat, lon)


def hourly(run, n):
    meta = json.loads((run / "weather/weather.json").read_text())
    f = next(x for x in meta["fields"] if x["name"] == n)
    for c in sorted((run / "weather" / n).glob("*.npy")):
        yield np.load(c, mmap_mode="r").astype(np.float32) / f["scale"] + f["offset"]


def daily(run, n):
    rest, out = np.empty((0, 64, 128), np.float32), []
    for a in hourly(run, n):
        a = np.concatenate([rest, a])
        k = len(a) // 24
        out.append(a[: k * 24].reshape(k, 24, 64, 128).mean(1))
        rest = a[k * 24:]
    return np.concatenate(out)


LEV = np.array([300, 400, 500, 600, 700, 850.0]) * 100  # the levels of the column relative humidity of tools/dry_rain.py


def saturation_fraction(q, t, ps, sig, weights):
    """sum q m / sum q_sat m on the pressure levels LEV (linear in p between sigma levels, constant beyond them)."""
    p = sig[:, None, None] * ps
    out = []
    for lv in LEV:
        k = np.clip((p < lv).sum(0), 1, len(sig) - 1)
        take = lambda a: (np.take_along_axis(a, k[None] - 1, 0)[0], np.take_along_axis(a, k[None], 0)[0])  # noqa: E731
        (p0, p1), (q0, q1), (t0, t1) = take(p), take(np.clip(q, 0, None)), take(t)
        x = np.clip((lv - p0) / (p1 - p0), 0, 1)
        out.append((q0 + x * (q1 - q0), t0 + x * (t1 - t0)))
    q, t = (np.stack(x) for x in zip(*out))
    return (q * weights).sum(0) / (qsat(t, LEV[:, None, None]) * weights).sum(0)


def level_weights(ps):
    edge = np.concatenate([[LEV[0]], 0.5 * (LEV[1:] + LEV[:-1]), [LEV[-1]]])
    return np.diff(edge)[:, None, None] * (LEV[:, None, None] < ps)


def rainless(run, reg, w, wt, hours_run=False):
    """Per model year and region: area mean relative humidity on rainless snapshots by the proxy (rain at the snapshot
    < 0.1 mm/day) and, for a run with the hourly stream, by the 24 h around the snapshot."""
    meta = json.loads((run / "meta.json").read_text())["config"]
    sh, dt = np.array(meta["sigma_half"]), meta["dt"]
    sig = 0.5 * (sh[1:] + sh[:-1])
    steps = sorted(int(f.stem.split("_")[1]) for f in (run / "fields").glob("q_[0-9]*.npy"))
    if hours_run:
        time = np.concatenate([np.load(f) for f in sorted((run / "weather/time").glob("*.npy"))])
        hp = np.concatenate(list(hourly(run, "precip")))
    acc = {}
    for s in steps:
        if s == 0:
            continue
        year = int((s * dt - 1) // YEAR) + 1
        q, t, ps, pr = (np.load(run / f"fields/{n}_{s:06d}.npy").astype(float) for n in ("q", "t", "ps", "precip"))
        rh = saturation_fraction(q, t, ps, sig, wt)
        masks = {"proxy": pr * 86400 < 0.1}
        if hours_run:
            i = int(abs(time - s * dt).argmin())
            masks["24 h"] = hp[max(i - 11, 0): i + 13].mean(0) * 86400 < 0.1
        for d, ok in masks.items():
            for n, m in reg.items():
                a = acc.setdefault((year, d, n), [0.0, 0.0, 0.0, 0])
                ww = w * (m & ok)
                a[0] += (rh * ww).sum()
                a[1] += ww.sum()
                a[2] += w[m].sum()
                a[3] += 1
    return {f"{y}|{d}|{n}": {"rh": a[0] / a[1], "share": a[1] / a[2], "snapshots": a[3]} for (y, d, n), a in acc.items()}


def saved():
    lat, lon, w, obs, land, reg = observed()
    q56 = DATA / "out/q56"
    run = q56 / "gate_view"
    p = np.load(run / "climatology/monthly_precip.npy").astype(float) * MONTH
    axis = dry_axis(obs.sum(0), land, lat)
    warm, pole = season_flank(lat, axis)
    res = {"axis_lat": [float(lat[a]) for a in axis], "excess": {}, "wind": {}}
    print(f"dry-belt axis {lat[axis[0]]:.1f}, {lat[axis[1]]:.1f}")
    classes = {n: reg[n] for n in ("driest <60°", "dry <60°")}
    classes["both <60°"] = classes["driest <60°"] | classes["dry <60°"]
    ex = p - obs
    for n, m in classes.items():
        tot = (ex.sum(0) * w)[m].sum()
        d = {"annual_mm": tot / w[m].sum(), "boxes": {}, "hemisphere": {}, "quarter": {}}
        for sn, ws in (("warm", warm), ("cold", ~warm)):
            for fn, fl in (("poleward", pole), ("equatorward", ~pole)):
                c = m & fl[:, None]
                x = ((ex * ws[:, :, None]).sum(0) * w)
                d["boxes"][f"{sn}, {fn}"] = {"share": x[c].sum() / tot, "area": w[c].sum() / w[m].sum(),
                                             "mm": x[c].sum() / max(w[c].sum(), 1e-30)}
                for hn, h in (("north", lat > 0), ("south", lat < 0)):
                    d["hemisphere"][f"{hn}, {sn}, {fn}"] = x[c & h[:, None]].sum() / tot
        for k, q in enumerate(("DJF", "MAM", "JJA", "SON")):
            mon = [(3 * k + 11 + i) % 12 for i in range(3)]
            for hn, h in (("north", lat > 0), ("south", lat < 0)):
                for fn, fl in (("poleward", pole), ("equatorward", ~pole)):
                    d["quarter"][f"{hn}, {q}, {fn}"] = (ex[mon].sum(0) * w)[m & h[:, None] & fl[:, None]].sum() / tot
        d["reading"] = displaced([b["share"] for b in d["boxes"].values()])
        res["excess"][n] = d
        print(f"\n{n}: excess {d['annual_mm']:.0f} mm/yr -> {d['reading']}")
        for k, b in d["boxes"].items():
            print(f"  {k}: {100 * b['share']:.0f} % of the excess on {100 * b['area']:.0f} % of the area ({b['mm']:+.0f} mm)")
        print("  by hemisphere [%]: " + "; ".join(f"{k} {100 * x:.0f}" for k, x in d["hemisphere"].items()))
        print("  by quarter [%]: " + "; ".join(f"{k} {100 * x:.0f}" for k, x in d["quarter"].items()))
    pd = daily(run, "precip") * 86400
    from_ = quadrant(daily(run, "u850"), daily(run, "v850"), lat[:, None])
    ps = np.load(run / "climatology/monthly_ps.npy").astype(float).mean(0)
    names = ("poleward", "equatorward", "west", "east")
    for n, m in classes.items():
        c = m & (ps >= 87000)
        ww = np.broadcast_to(w, pd.shape)[:, c]
        a, f, wet = pd[:, c], from_[:, c], pd[:, c] >= 1
        d = {"area_used": w[c].sum() / w[m].sum()}
        for i, q in enumerate(names):
            d[q] = {"days": ((f == i) * ww).sum() / ww.sum(), "rain_days": ((f == i) * wet * ww).sum() / (wet * ww).sum(),
                    "rain": (a * (f == i) * wet * ww).sum() / (a * wet * ww).sum()}
        res["wind"][n] = d
        print(f"\nwind direction, {n} ({100 * d['area_used']:.0f} % of the area): share of all days / of rain days / of their rain")
        print("  " + "; ".join(f"from {q} {100 * d[q]['days']:.0f} / {100 * d[q]['rain_days']:.0f} / {100 * d[q]['rain']:.0f}"
                               for q in names))
    wt = level_weights(ps)  # one set of cells and levels for every year
    rh = rainless(q56 / "t42_gate_x81", reg, w, wt) | rainless(run, reg, w, wt, True)
    res["rainless_rh"] = rh
    print("\ncolumn relative humidity on rainless snapshots: years 2-7 by the proxy | mean, sd, range | year 7 by 24 h rain (share of time)")
    for n in reg:
        y = np.array([rh[f"{k}|proxy|{n}"]["rh"] for k in range(2, 8)])
        d = rh[f"7|24 h|{n}"]
        print(f"{n}: " + " ".join(f"{x:.3f}" for x in y) + f" | {y.mean():.3f}, {y.std(ddof=1):.4f}, {np.ptp(y):.3f} | "
              f"{d['rh']:.3f} ({d['share']:.2f}; proxy {rh[f'7|proxy|{n}']['share']:.2f})")
    dump(res, "saved.json")


def dump(res, name):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(res, indent=1, default=float))


# ---- the budget of a run ----------------------------------------------------------------------------------------------
class Budget:
    """The monthly folders of a run, one after the other: `each()` gives (month, seconds of model time, arrays)."""

    def __init__(self, run):
        self.dirs = sorted((run / "climatology").glob("budget_*"))
        self.h = json.loads((self.dirs[0] / "heat_budget.json").read_text())
        self.v = json.loads((self.dirs[0] / "vapour_budget.json").read_text())

    def each(self):
        for d in self.dirs:
            v = json.loads((d / "vapour_budget.json").read_text())
            yield json.loads((d / "month.json").read_text())["month"], v["steps"] * v["dt"], lambda n, d=d: np.load(d / f"{n}.npy")


def rate_bins(edges, cold):
    """Bins counted as weak condensation: below 5.8e-8 kg/kg/s, or below 1.0e-8 where the monthly mean T is below freezing."""
    return int(np.searchsorted(edges, 1.0e-8 if cold else 5.8e-8)) + 1


def saved_rain(reg, w):
    """Rain [mm/yr] of the saved years of the same settings: means of years 2-3 and 4-6 and year 7."""
    q = DATA / "out/q56"
    p = {k: (np.load(q / r / "climatology/monthly_precip.npy").astype(float) * MONTH).sum(0)
         for k, r in (("2-3", "t42_cand_x81"), ("2-6", "t42_gate_x81"), ("7", "gate_view"))}
    y = [p["2-3"], (5 * p["2-6"] - 2 * p["2-3"]) / 3, p["7"]]
    return {n: [float((a * w)[m].sum() / w[m].sum()) for a in y] for n, m in reg.items()}


def budget(run):
    run = pathlib.Path(run)
    lat, lon, w, obs, land, reg = observed()
    b = Budget(run)
    half = np.array(b.v["sigma_half"])
    sig, ds = np.array(b.v["sigma"]), np.diff(half)
    lay = layer_index(half)
    clim = lambda n: np.load(run / f"climatology/monthly_{n}.npy").astype(float)  # noqa: E731
    ps, rh, prec, pls, pcv, ev = (clim(n) for n in ("ps", "rh", "precip", "precip_ls", "precip_conv", "evap"))
    fields = {k: {n: {g: np.zeros(26) for g in list(gr) + ["storage"]} for n in reg} for k, gr in (("v", VGROUP), ("h", HGROUP))}
    est = {n: {g: np.zeros(26) for g in ("advection_h", "advection_v")} for n in reg}
    mass = {n: np.zeros(26) for n in reg}
    check = {n: np.zeros(7) for n in reg}  # rain, large-scale, convective, evaporation from maps; three from the terms
    step = {n: np.zeros(4) for n in reg}  # the same three from the model's own diagnostics of every step; precip_evap (negative)
    weak = {n: np.zeros((3, 26)) for n in reg}  # far from saturated at 0.5, 0.6, 0.7 and weak
    parts = {n: np.zeros((4, 26)) for n in reg}  # all condensate; weak; mean RH < 0.6; weak at the sea's edge and RH < 0.6
    evap_ = {n: np.zeros((6,)) for n in reg}
    hum = {n: np.zeros((12, 5, 5)) for n in reg}
    total, seen = 0.0, np.zeros(12)
    share_wet = rain_share(run)
    for m, sec, get in b.each():
        total += sec
        seen[m] += sec
        dp = ds[:, None, None] * ps[m]
        kg = dp / G * sec  # kg m-2 s of each layer in this month
        vt, vs, ht, hs = get("vapour_terms"), get("vapour_storage"), get("heat_terms"), get("heat_storage")
        vg = group(b.v["terms"], vt, VGROUP) | {"storage": vs}
        hg = group(b.h["terms"], ht, HGROUP) | {"storage": hs}
        q, t = get("vapour_q"), get("heat_t")
        bins = get("vapour_ls_rate")
        cold = t < 273.15
        diag = get("heat_diag")[[b.h["diag"].index(k) for k in ("precip_ls", "precip_conv", "evap")]]
        on_way = get("heat_diag")[b.h["diag"].index("precip_evap")] if "precip_evap" in b.h["diag"] else 0 * diag[0]
        diag = np.concatenate([diag, on_way[None]])
        nw, nc = rate_bins(b.v["ls_rate_edges"], False), rate_bins(b.v["ls_rate_edges"], True)
        w_ = np.where(cold, bins[:nc].sum(0), bins[:nw].sum(0))
        sea = np.where(cold, bins[:nc].sum(0), bins[: nw - 1].sum(0))
        cond = bins.sum(0)
        p = sig[:, None, None] * ps[m]
        qs = qsat(t, p)
        dqs = (qsat(t + 0.5, p) - qsat(t - 0.5, p))
        lost = [evaporation(cond * dp / G, rh[m], qs, dp, base_rh=x, rain_share=s)
                for x in (0.7, 0.8, 0.9) for s in (share_wet[m], None)]
        cond_col = (cond * kg).sum(0)
        adv = {"transport": vg["transport"], "all vapour": vs, "radiation": hg["radiation"], "vertical": hg["vertical motion"],
               "horizontal": hg["horizontal advection"]}
        vi = {n: b.v["terms"].index(n) for n in ("large_scale_condensation", "simplified_betts_miller", "kprofile_boundary_layer")}
        for n, r in reg.items():
            ww = w[r] / w[r].sum()
            mean = lambda a: (a[..., r] * ww).sum(-1)  # noqa: E731
            mass[n] += mean(kg)
            for k, g in vg.items():
                fields["v"][n][k] += mean(g * kg)
            for k, g in hg.items():
                fields["h"][n][k] += mean(g * kg)
            for k in est[n]:
                est[n][k] += mean(get(f"vapour_{k}") * kg)
            check[n] += [mean(x[m]) * sec for x in (prec, pls, pcv, ev)] + [
                s * mean((vt[vi[k]] * kg).sum(0)) for k, s in
                (("large_scale_condensation", -1), ("simplified_betts_miller", -1), ("kprofile_boundary_layer", 1))]
            step[n] += mean(diag) * sec
            weak[n] += [mean(w_ * kg * (rh[m] < x)) for x in (0.5, 0.6, 0.7)]
            parts[n] += [mean(x) for x in (cond * kg, w_ * kg, cond * kg * (rh[m] < 0.6), sea * kg * (rh[m] < 0.6))]
            evap_[n] += [mean(x * cond_col) for x in lost]
            for i, idx in enumerate(lay.values()):
                den_q, den_s = mean((q * dp)[idx].sum(0)), mean((qs * dp)[idx].sum(0))
                for j, k in enumerate(adv):
                    x, den = (adv[k], den_q) if j < 2 else (-dqs * adv[k], den_s)
                    hum[n][m, i, j] += sec * 86400 * mean((x * dp)[idx].sum(0)) / den
    if (seen <= 0).any() or abs(total / YEAR - 1) > 1e-3:
        print(f"NOT A WHOLE YEAR: {total / 86400:.2f} days; every 'mm/yr' below is for that time only")
    for n in reg:
        hum[n] /= np.maximum(seen, 1)[:, None, None]
    res = {"run": str(run), "days": total / 86400, "regions": {}, "rain_saved": saved_rain(reg, w)}
    for n in reg:
        d = res["regions"][n] = {"vapour": {}, "heat": {}, "estimate": {}, "check": check[n].tolist(),
                               "every_step": step[n].tolist()}
        for name, idx in lay.items():
            d["vapour"][name] = {k: float(x[idx].sum()) for k, x in fields["v"][n].items()}
            d["heat"][name] = {k: float(x[idx].sum() / mass[n][idx].sum() * 86400) for k, x in fields["h"][n].items()}
            d["estimate"][name] = {k: float(x[idx].sum()) for k, x in est[n].items()}
        for k, f in (("vapour", VGROUP), ("heat", HGROUP)):
            for name in lay:
                x = d[k][name]
                x["residual"] = x["storage"] - sum(x[g] for g in f)
        rain = (prec[:, reg[n]] * w[reg[n]]).sum(1)
        d["humidity"] = {"months": [int(i) for i in np.where(rain > rain.mean())[0]],
                         "rates": {nm: hum[n][rain > rain.mean(), i].mean(0).tolist() for i, nm in enumerate(lay)}}
        c = parts[n][0].sum()
        d["store"] = {"weak and dry": (weak[n].sum(1) / c).tolist(), "weak": parts[n][1].sum() / c, "dry": parts[n][2].sum() / c,
                      "weak (sea) and dry": parts[n][3].sum() / c}
        d["above_0.65"] = float(parts[n][0][: lay["middle"][-1] + 1].sum() / c)
        d["evaporated"] = {k: float(x / check[n][4]) for k, x in zip(
            [f"{x} {s}" for x in (0.7, 0.8, 0.9) for s in ("while raining", "all the time")], evap_[n])}
        d["levels"] = {"condensation": parts[n][0].tolist(), "sigma": sig.tolist()}
        d["readings"] = readings(d, None)
    for n in reg:
        res["regions"][n]["readings"] = readings(res["regions"][n], res["regions"]["rest"])
    if seen.all():
        ps7 = np.load(DATA / "out/q56/gate_view/climatology/monthly_ps.npy").astype(float).mean(0)
        rh_ = rainless(run, reg, w, level_weights(ps7), True)  # the cells and levels of `saved`
        for n in reg:
            res["regions"][n]["rainless_rh"] = {k.split("|")[1]: v["rh"] for k, v in rh_.items() if k.split("|")[2] == n}
            res["regions"][n]["gpcp"] = float((obs.sum(0) * w)[reg[n]].sum() / w[reg[n]].sum())
    dump(res, "budget.json")
    report(res)


def rain_share(run):
    """Share of the hours of each calendar month with rain above 0.1 mm/day [12, lat, lon], from the hourly stream."""
    time = np.concatenate([np.load(f) for f in sorted((run / "weather/time").glob("*.npy"))])
    n, c, i = np.zeros((12, 64, 128)), np.zeros(12), 0
    for a in hourly(run, "precip"):
        mon = np.minimum(((time[i: i + len(a)] / YEAR) % 1 * 12).astype(int), 11)
        i += len(a)
        for m in np.unique(mon):
            n[m] += (a[mon == m] * 86400 > 0.1).sum(0)
            c[m] += (mon == m).sum()
    return n / np.maximum(c, 1)[:, None, None]


def free(d, k, g):
    """A group's total over the free troposphere [mm/yr]; for heat the pressure-weighted mean [K/day]."""
    if k == "vapour":
        return sum(d[k][x][g] for x in FREE)
    th = [LAYERS[x][1] - LAYERS[x][0] for x in FREE]
    return sum(t * d[k][x][g] for t, x in zip(th, FREE)) / sum(th)


def sinks(d):
    """Shares of the vapour sinks and sources of the free troposphere. Vertical and horizontal transport are one term here."""
    x = {g: free(d, "vapour", g) for g in VGROUP}
    neg, pos = -sum(v for v in x.values() if v < 0), sum(v for v in x.values() if v > 0)
    return ({g: -v / neg for g, v in x.items() if v < 0} if neg else {}), ({g: v / pos for g, v in x.items() if v > 0} if pos else {})


def readings(d, wet):
    """The five readings of the plan."""
    s = sinks(d)[0]
    verdict = lambda yes, no: "both" if yes and no else "for" if yes else "against" if no else "between"  # noqa: E731
    out = {}
    # the other sinks, with the transport split: the vertical part (centred estimate) dries where the horizontal part feeds
    vert = sum(d["estimate"][x]["advection_v"] for x in FREE)
    x = {g: free(d, "vapour", g) for g in VGROUP if g != "transport"}
    x |= {"vertical": vert, "horizontal": free(d, "vapour", "transport") - vert}
    loss, gain = -sum(v for v in x.values() if v < 0), sum(v for v in x.values() if v > 0)
    c, other = -x["condensation"] / loss, max(-v / loss for g, v in x.items() if g != "condensation")
    source = (max(x["vertical"], 0) + max(x["horizontal"], 0)) / gain
    out["1 no other drying"] = [c, source, other, verdict(c >= .75 and source >= .75, other >= .5)]
    e, ab = d["evaporated"]["0.8 while raining"], d["above_0.65"]
    out["2 no rain evaporation"] = [e, ab, verdict(ab >= .5 and e >= .25, e < .1)]
    if wet is not None:
        k = s.get("convection", 0.0)
        kw = sinks(wet)[0].get("convection", 0.0)
        out["3 convection dries too little"] = [k, kw, verdict(k < .1 and kw >= .3, k >= kw)]
    r = -free(d, "heat", "radiation")
    lat_, desc = free(d, "heat", "condensation") / r, free(d, "heat", "vertical motion") / r
    out["4 weak subsidence"] = [lat_, desc, verdict(lat_ >= .5, desc >= .75)]
    x = d["store"]["weak and dry"][1]
    out["5 cloud store"] = [x, "for" if x >= 1 / 3 else "against" if x < .1 else "partly"]
    return out


def numerics(d, k):
    """{layer: numerical terms / largest physical term}; above 0.1 the layer is not read."""
    num = ("fixer, clip, filter",) if k == "vapour" else ("diffusion", "other numerics")
    out = {}
    for name, x in d[k].items():
        phys = max(abs(v) for g, v in x.items() if g not in num + ("storage", "residual"))
        out[name] = abs(sum(x[g] for g in num)) / phys if phys else 0.0
    return out


def report(res):
    R = res["regions"]
    print(f"{res['days']:.2f} days\n\nRAIN [mm/yr]: this year | saved years 2-3, 4-6, 7 | inside their range")
    for n, d in R.items():
        s, p = res["rain_saved"][n], d["check"][0]
        print(f"{n}: {p:.0f} | " + " ".join(f"{x:.0f}" for x in s) + f" | {'yes' if min(s) - .5 <= p <= max(s) + .5 else 'NO'}")
    print("\nCLOSURE: largest |residual| per region: vapour [mm/yr], heat [K/day]; terms / maps (6-hourly samples) / every step: "
          "large-scale, convective, evaporation [mm/yr]; ok against the maps, against every step")
    for n, d in R.items():
        rv, rh = (max(abs(x["residual"]) for x in d[k].values()) for k in ("vapour", "heat"))
        c = d["check"]
        good = lambda x: "ok" if all(abs(a - b) <= max(5, .02 * abs(b)) for a, b in zip(c[4:], x)) else "FAIL"  # noqa: E731
        e = d["every_step"]
        print(f"{n}: {rv:.1e} {'ok' if rv <= TOL_MM_YR else 'FAIL'}, {rh:.1e} {'ok' if rh <= TOL_K_DAY else 'FAIL'} | "
              + ", ".join(f"{a:.1f} / {b:.1f} / {s:.1f}" for a, b, s in zip(c[4:], c[1:4], e)) + f" {good(c[1:4])}, {good(e)}")
    for k, u in (("vapour", "mm/yr"), ("heat", "K/day")):
        for n, d in R.items():
            gs = list(next(iter(d[k].values())))
            print(f"\n{k.upper()} [{u}] {n}: layer | " + " | ".join(gs) + " | numerics / largest")
            nm = numerics(d, k)
            for name, x in d[k].items():
                print(f"  {name} | " + " | ".join(f"{x[g]:.{0 if k == 'vapour' else 2}f}" for g in gs) + f" | {nm[name]:.2f}")
            if k == "vapour":
                print("  transport as horizontal + vertical centred advection (rest = estimate of interpolation mixing): " + "; ".join(
                    f"{a} {e['advection_h']:+.0f} {e['advection_v']:+.0f} ({d[k][a]['transport'] - e['advection_h'] - e['advection_v']:+.0f})"
                    for a, e in d["estimate"].items()))
    print("\nRELATIVE HUMIDITY in the months with more rain than the mean [1/day]: by layer d ln q/dt by transport (all: storage) | -d ln q_sat/dt by "
          "radiation, vertical motion, horizontal advection")
    for n, d in R.items():
        print(f"{n} (months {[i + 1 for i in d['humidity']['months']]}): " + "; ".join(
            f"{a} {x[0]:+.2f} ({x[1]:+.3f}) | {x[2]:+.2f} {x[3]:+.2f} {x[4]:+.2f}" for a, x in d["humidity"]["rates"].items() if a != "above"))
    print("\nCONDENSATE: share above sigma 0.65 | weak | mean RH < 0.6 | both, RH < 0.5, 0.6, 0.7 | both, sea's edge | offline loss at base RH 0.7, "
          "0.8, 0.9: while raining (all the time)")
    for n, d in R.items():
        s, e = d["store"], d["evaporated"]
        print(f"{n}: {d['above_0.65']:.2f} | {s['weak']:.2f} | {s['dry']:.2f} | " + " ".join(f"{x:.2f}" for x in s["weak and dry"])
              + f" | {s['weak (sea) and dry']:.2f} | " + " ".join(f"{e[f'{x} while raining']:.2f} ({e[f'{x} all the time']:.2f})" for x in (.7, .8, .9)))
    if "rainless_rh" in R["rest"]:
        print("\nFOR THE PAIR: rain of every step [mm/yr], GPCP, ratio | column relative humidity on rainless days (24 h; proxy)")
        for n, d in R.items():
            p, r = sum(d["every_step"][i] for i in (0, 1, 3)), d["rainless_rh"]
            print(f"{n}: {p:.0f} {d['gpcp']:.0f} {p / d['gpcp']:.2f} | {r['24 h']:.3f}; {r['proxy']:.3f}")
    print("\nREADINGS")
    for n, d in R.items():
        print(n + ": " + "; ".join(f"{k}: " + " ".join(f"{v:.2f}" if isinstance(v, float) else v for v in x) for k, x in d["readings"].items()))


def figure():
    """Driest class below 60° and the wet land class side by side: what each process does to the vapour and to the heat of
    each layer."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    res = json.loads((OUT / "budget.json").read_text())
    R, run = res["regions"], pathlib.Path(res["run"])
    unit = "Vapour, mm/yr" if abs(res["days"] - 365.25) < 1 else f"Vapour, mm in {res['days']:.0f} days"
    control = run.parts[-2:] == ("q141", "year")  # the figure of the docs; any other run gets its own file beside its numbers
    ink, soft, gain, loss = "#191919", "#666666", "#257de0", "#f47230"
    plt.rcParams.update({"font.size": 8, "axes.edgecolor": "#cccccc", "text.color": ink})
    rows = [("upper", "0.15–0.40"), ("middle", "0.40–0.65"), ("lower", "0.65–0.90"), ("boundary layer", "0.90–1")]
    vg = ["transport", "boundary layer mixing", "convection", "condensation", "fixer, clip, filter"]
    hg = ["horizontal advection", "vertical motion", "radiation", "boundary layer mixing", "convection", "condensation",
          "diffusion", "other numerics"]
    if any(R[n]["vapour"][r].get("rain evaporation") for n in ("driest <60°", "rest") for r, _ in rows):
        vg.insert(4, "rain evaporation")
        hg.insert(6, "rain evaporation")
    cols = [("vapour", "driest <60°", vg), ("vapour", "rest", vg), ("heat", "driest <60°", hg), ("heat", "rest", hg)]
    name = {"driest <60°": "driest land, below 60°\n(observed < 250 mm/yr)", "rest": "wetter land\n(observed ≥ 500 mm/yr)"}
    fig, axs = plt.subplots(4, 5, figsize=(14, 9), gridspec_kw={"wspace": 0.05, "hspace": 0.18,
                                                                "width_ratios": [1, 1, 0.55, 1, 1]})
    for ax in axs[:, 2]:
        ax.set_axis_off()  # room for the names of the heat terms
    axs = axs[:, [0, 1, 3, 4]]
    for j, (k, n, gs) in enumerate(cols):
        big = max(abs(R[n][k][r][g]) for r, _ in rows for g in gs) * 1.6
        for i, (r, s) in enumerate(rows):
            ax, v = axs[i, j], [R[n][k][r][g] for g in gs]
            y = np.arange(len(gs))[::-1]
            ax.barh(y, v, 0.62, color=[gain if x > 0 else loss for x in v])
            ax.axvline(0, color="#999999", lw=0.8)
            for a, x in zip(y, v):
                ax.annotate(f"{x:+.0f}" if k == "vapour" else f"{x:+.2f}", (x, a), (3 if x >= 0 else -3, 0), va="center",
                            textcoords="offset points", ha="left" if x >= 0 else "right", color=ink, fontsize=7)
            ax.set(xlim=(-big, big), ylim=(-0.6, len(gs) - 0.4), yticks=y)
            ax.set_yticklabels(gs if j in (0, 2) else [], color=soft)
            ax.tick_params(length=0, colors=soft)
            ax.set_xticks([])
            for e in ("top", "right", "left", "bottom"):
                ax.spines[e].set_visible(False)
            if i == 0:
                ax.set_title((unit if k == "vapour" else "Heat, K/day") + "\n" + name[n], loc="left", fontsize=8.5)
            if j == 0:
                ax.text(-0.85, 0.5, f"{r}\nσ {s}", transform=ax.transAxes, ha="center", va="center", rotation=90, fontsize=9)
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (gain, loss)]
    fig.legend(h, ["adds vapour or heat", "removes it"], loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(0.9, 0.955))
    fig.suptitle(f"Gate Earth, T42, {'one year (control of question 141)' if control else run}: what each process does to each layer (bar lengths compare within a column)",
                 x=0.06, y=0.975, ha="left", fontsize=11)
    f = ROOT / "docs/figures/P8/water_budget_dry_land.png" if control else OUT / f"budget_{run.parent.name}_{run.name}.png"
    f.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(f, dpi=130, bbox_inches="tight", facecolor="white")
    print(f)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("saved")
    s.add_parser("budget").add_argument("run")
    s.add_parser("figure")
    o = a.parse_args()
    if o.cmd == "saved":
        saved()
    elif o.cmd == "budget":
        budget(o.run)
    else:
        figure()


if __name__ == "__main__":
    main()
