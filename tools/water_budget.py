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
MLEN = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
BOXES = [("Sahara", 18, 30, -10, 30), ("Arabia", 18, 28, 42, 55), ("central Asia", 36, 48, 52, 80),
         ("Australia", -30, -20, 120, 140), ("SW US", 30, 40, -120, -105), ("southern Africa", -30, -18, 14, 28)]
# layers by half levels of sigma
LAYERS = {"boundary layer": (0.90330029, 1.0), "lower": (0.64920969, 0.90330029), "middle": (0.39871865, 0.64920969),
          "upper": (0.15039371, 0.39871865), "above": (0.0, 0.15039371)}
FREE = ("lower", "middle", "upper")
# reported groups of the model's terms; every term belongs to exactly one, anything unknown is an error
VGROUP = {"transport": ["sl_advection"], "boundary layer mixing": ["kprofile_boundary_layer"],
          "convection": ["simplified_betts_miller", "dry_adjustment"], "condensation": ["large_scale_condensation"],
          "fixer, clip, filter": ["sl_mass_fixer", "sl_clip", "time_filter"],
          "other schemes": ["two_stream_radiation", "moisture_probe", "precipitation_fall", "diagnostic_clouds", "sponge"]}
HGROUP = {"horizontal advection": ["advection_h"], "vertical motion": ["advection_v", "adiabatic"],
          "radiation": ["two_stream_radiation", "shortwave"], "boundary layer mixing": ["kprofile_boundary_layer"],
          "convection": ["simplified_betts_miller", "dry_adjustment"],
          "condensation": ["large_scale_condensation", "precipitation_fall"], "diffusion": ["hyperdiffusion"],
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
    p = np.load(run / "climatology/monthly_precip.npy").astype(float) * MLEN[:, None, None] * 86400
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


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("saved")
    o = a.parse_args()
    if o.cmd == "saved":
        saved()


if __name__ == "__main__":
    main()
