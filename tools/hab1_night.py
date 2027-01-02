#!/usr/bin/env python3
"""THAI Hab 1, a look inside the night half: heat carried over, cold layer, clouds and heat down, ice; ours beside the four models.
Information, no verdict; reads no wind. What each line is and what is not saved: docs/plans/hab1-columns.md, "Inside the night half".

  .venv/bin/python tools/hab1_night.py --bin PROGRAM --models reference/thai_hab1 --start RUN/y10 RUN/y11 ... RUN/y20
  .venv/bin/python tools/hab1_night.py --bin PROGRAM --models reference/thai_hab1 RUN        # one folder: no error, no snow change

--start: the saved state at the beginning of the years read. Errors are 95 % from the spread of the pieces (one piece = one block).
Heat of the air of one half (W per m2 of that half; + = gained):
    carried in = heat lost at the top - light taken up by air and ground + heat given to the ground + heat stored in the air,
with heat given to the ground = net flux of the surface solve - Lf x snowfall (crates/toyclim-core/src/physics/driver.rs, SFC_NET).
Both halves have the same area, so day + night of "carried in" must be zero: that sum is the remainder of the air.
Moisture's share = Lv x (precipitation - evaporation + change of the vapour); dry = the rest (heat, height and motion).
Ground: ice, snow and cap free Lf x (their growth); that must equal the heat taken from the ground: the remainder of the ground.
"""
import argparse
import json
import math
import pathlib
import sys

import netCDF4
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import red_star_columns as r  # noqa: E402
from red_star_warmth import SB, TABLE4  # noqa: E402
from thai_hab1 import LF, RHO_ICE, Grid, summary  # noqa: E402
from thai_hab1_reference import field, side_means  # noqa: E402

CP, DAY = 1039.0, 86400.0
HALVES = ("day", "night")
PLEV = (85000.0, 70000.0)


def levels(t, p, where):
    """Temperature at the pressures `where`, linear in ln p. t, p: (level, place), p rising along the first axis."""
    out = np.empty((len(where), t.shape[1]))
    for i in range(t.shape[1]):
        out[:, i] = np.interp(np.log(where), np.log(p[:, i]), t[:, i])
    return out


# ---- ours -------------------------------------------------------------------------------------------------------------------
class State:
    """A saved state: air temperature on levels, heat and vapour of the air, heat down at the ground by our own radiation."""

    def __init__(self, folder, binary, grid):
        cols, _, _ = r.year_end(folder)
        t, q, ph = (np.array([c[k] for c in cols]).T for k in ("t", "q", "p_half"))
        p, dp = 0.5 * (ph[1:] + ph[:-1]), np.diff(ph, axis=0)
        g = cols[0]["gravity"]
        shape = (r.NLAT, r.NLON)
        self.low = t[-1].reshape(shape)
        self.at = levels(t, p, PLEV).reshape(2, *shape)
        self.ts = np.array([c["ts"] for c in cols]).reshape(shape)
        self.vapour = (q * dp).sum(0).reshape(shape) / g
        self.dry = CP * (t * dp).sum(0).reshape(shape) / g  # the air's change of heat at constant pressure
        self.down = [r.ours(binary, cols, k)[:, 3].reshape(shape) for k in (False, True)]
        self.ice, self.snow = (np.load(pathlib.Path(folder) / "restart" / f"grid_{n}.npy").reshape(-1)[: r.NLAT * r.NLON].reshape(shape) for n in ("ice_h", "ice_snow"))


def ours(pieces, start, binary):
    meta = json.loads((pieces[0] / "meta.json").read_text())
    g = Grid(meta)
    shape = (len(meta["grid"]["lat"]), -1)
    dt = float(meta["config"]["dt"])
    states = [State(p, binary, g) for p in pieces]
    first = State(start, binary, g) if start else None
    maps, n_snap, snow_all = [], 0, []
    for p in pieces:
        f = {k: np.load(p / "climatology" / f"mean_{k}.npy").astype(float).reshape(shape)
             for k in ("ts", "tas", "asr", "olr", "olr_cs", "clt", "clwvi", "sic", "shf", "lhf", "rlds", "rlus", "sfc_net", "precip", "evap", "pw", "t850")}
        steps = sorted(int(x.stem.split("_")[-1]) for x in (p / "fields").glob("sit_*.npy"))
        d = np.genfromtxt(p / "diagnostics.csv", delimiter=",", names=True)
        end = float(d["time_s"][-1])
        clim = json.loads((p / "climatology/sums.json").read_text())
        length = clim["count"] * clim["every_steps"] * dt  # the years of the climatology
        use = [s for s in steps if end - length + 1 < s * dt <= end + 1]
        load = lambda n, s: np.load(p / "fields" / f"{n}_{s:06d}.npy").astype(float).reshape(shape)  # noqa: E731
        f["cap"] = np.mean([load("ice_cap_flux", s) for s in use], axis=0)
        f["sit"] = np.mean([load("sit", s) for s in use], axis=0)
        n_snap += len(use)
        before = [s for s in steps if s * dt <= end - length + 1]
        f["_sit0"] = load("sit", before[-1]) if before else None
        k = d["time_s"] > end - length + 1
        f["_global"] = {n: float(d[n][k].mean()) for n in ("prsn", "precip", "evap")} if "precip" in d.dtype.names else {"prsn": float(d["prsn"][k].mean())}
        f["_length"] = length
        maps.append(f)
    sec = sum(f["_length"] for f in maps)
    out = {}
    for h in HALVES:
        m = lambda x: g.mean(x, h)  # noqa: E731
        each = {}
        for f in maps:
            lv = m(f["lhf"]) / m(f["evap"])
            snow = m(np.where(f["tas"] < 273.15, f["precip"], 0.0))  # kg/m2/s; not saved as a map: all of it where the air is below 0 C
            e = {"T_s": m(f["ts"]), "air at 2 m": m(f["tas"]), "air at 850 hPa (map)": m(f["t850"]), "heat lost at the top": m(f["olr"]), "the same, clear sky": m(f["olr_cs"]),
                 "light taken up": m(f["asr"]), "cloud cover": m(f["clt"]), "cloud water [g/m2]": 1e3 * m(f["clwvi"]), "vapour [kg/m2]": m(f["pw"]),
                 "heat down at the ground": m(f["rlds"]), "ground gives off": m(SB * f["ts"] ** 4), "air to ground, touch": -m(f["shf"]), "air to ground, vapour": -m(f["lhf"]),
                 "ice cover": m(f["sic"]), "ice thickness [m]": m(f["sit"]), "ground, net": m(f["sfc_net"]), "snowfall, heat": LF * snow, "cap": m(f["cap"]),
                 "moisture carried in": lv * (m(f["precip"]) - m(f["evap"])), "_snow": snow}
            e["carried in"] = e["heat lost at the top"] - e["light taken up"] + e["ground, net"] - e["snowfall, heat"]
            e["identity"] = e["heat down at the ground"] - m(f["rlus"]) + e["air to ground, touch"] + e["air to ground, vapour"] - e["ground, net"]  # night: 0
            for k, v in e.items():
                each.setdefault(k, []).append(v)
        res = {k: (summary(v)[:2] if len(v) > 2 else (float(np.mean(v)), math.nan)) for k, v in each.items()}
        lv = m(maps[0]["lhf"]) / m(maps[0]["evap"])

        def add(k, x):
            res[k] = summary(x)[:2] if len(x) > 2 else (float(np.mean(x)), math.nan)

        add("_states: T_s", [m(s.ts) for s in states])
        add("air, lowest level (states)", [m(s.low) for s in states])
        add("air at 850 hPa (states)", [m(s.at[0]) for s in states])
        add("air at 700 hPa (states)", [m(s.at[1]) for s in states])
        add("_states: heat down, clear sky", [m(s.down[0]) for s in states])
        add("_states: heat down", [m(s.down[1]) for s in states])
        if first:
            last = states[-1]
            store = {"dry": (m(last.dry) - m(first.dry)) / sec, "moist": lv * (m(last.vapour) - m(first.vapour)) / sec}
            grow = {"ice growing": LF * RHO_ICE * (m(last.ice) - m(first.ice)) / sec, "snow lying down": LF * (m(last.snow) - m(first.snow)) / sec}
        else:
            s0 = maps[0]["_sit0"]
            store = {"dry": math.nan, "moist": math.nan}
            grow = {"ice growing": LF * RHO_ICE * (m(states[-1].ice) - m(s0)) / sec if s0 is not None else math.nan, "snow lying down": math.nan}
        for k, v in {**{f"stored in the air, {k}": v for k, v in store.items()}, **grow}.items():
            res[k] = (v, math.nan)
        a = lambda v: 0.0 if math.isnan(v) else v  # noqa: E731
        res["carried in"] = (res["carried in"][0] + a(store["dry"]) + a(store["moist"]), res["carried in"][1])
        res["moisture carried in"] = (res["moisture carried in"][0] + a(store["moist"]), res["moisture carried in"][1])
        res["dry heat carried in"] = (res["carried in"][0] - res["moisture carried in"][0], math.nan)
        res["taken from the ground"] = (-res["ground, net"][0] + res["snowfall, heat"][0], res["ground, net"][1])
        res["remainder of the ground"] = (res["taken from the ground"][0] - grow["ice growing"] - grow["snow lying down"] - res["cap"][0], math.nan)
        out[h] = res
    glob = {k: float(np.mean([f["_global"][k] for f in maps if k in f["_global"]])) for k in maps[0]["_global"]}
    both = lambda k: 0.5 * (out["day"][k][0] + out["night"][k][0])  # noqa: E731
    print(f"{len(pieces)} piece(s), {sec / DAY:.0f} days, {n_snap} snapshots of ice; {len(states)} saved state(s) for the air on levels and the clear-sky heat down")
    print("CHECKS")
    print(f"  air: carried into the day half plus into the night half (must be 0)          {out['day']['carried in'][0] + out['night']['carried in'][0]:+8.3f} W/m2")
    print(f"  moisture alone, the same                                                      {out['day']['moisture carried in'][0] + out['night']['moisture carried in'][0]:+8.3f}")
    print(f"  ground, day half / night half: taken from it less what froze                 {out['day']['remainder of the ground'][0]:+8.3f} {out['night']['remainder of the ground'][0]:+8.3f}")
    print(f"  night half: heat down - up + touch + vapour less the saved net flux           {out['night']['identity'][0]:+8.3f}")
    print(f"  snowfall of the planet by the 0 C rule / saved, as heat                       {both('snowfall, heat'):8.3f} {LF * glob['prsn']:8.3f}")
    print(f"  night half, heat down: ten-year mean / mean of the states by our radiation    {out['night']['heat down at the ground'][0]:8.2f} {out['night']['_states: heat down'][0]:8.2f}")
    print(f"  night half, 850 hPa: ten-year mean / mean of the states                       {out['night']['air at 850 hPa (map)'][0]:8.2f} {out['night']['air at 850 hPa (states)'][0]:8.2f}")
    print(f"  night half, T_s: ten-year mean / mean of the states                           {out['night']['T_s'][0]:8.2f} {out['night']['_states: T_s'][0]:8.2f}")
    return out


# ---- the four models, from their published time-mean files (computed here, not printed in the papers unless said) ------------------------
def model(folder, name):
    d = netCDF4.Dataset(folder / f"Hab1_time_mean_{name}.nc")
    lat, lon = field(d, "latitude"), field(d, "longitude")

    def v(n):
        return field(d, n)

    two = None
    if name == "ExoCAM":
        ts, olr, olrc, asr, cover, water = v("TS"), v("FLNT"), v("FLNTC"), v("FSNT"), v("CLDTOT"), v("TGCLDLWP") + v("TGCLDIWP")
        t, p, pw = v("T"), v("air_pressure"), v("TMQ")
        down, ice, thick = SB * ts**4 - v("FLNS"), v("ICEFRAC"), None
    elif name == "LMDG":
        ts, olr, olrc, asr, cover, water = v("tsurf"), v("OLR"), v("OLRcs"), v("ASR"), v("CLFt"), 1e3 * v("h2o_ice_col")
        t, p, pw = v("temp"), v("p"), v("h2o_vap_col")
        down, thick = v("fluxsurflw"), v("h2o_ice_surf") / RHO_ICE
        ice = (thick > 0).astype(float)
    elif name == "ROCKE3D":
        ts, olrc, asr, cover, water = v("tgrnd") + 273.15, v("olrcs"), v("srnf_toa"), v("totcld") / 100.0, v("lwp") + v("iwp")
        olr = olrc - v("lwcrf_toa")
        t, p, pw = v("t"), v("p_3d") * 100.0, None
        down, ice, thick, two = v("lwds"), 1.0 - v("FOOPN"), None, v("tsavg") + 273.15
    else:
        ts, olr, olrc, cover = v("STASH_m01s00i024"), v("STASH_m01s02i205"), v("STASH_m01s02i206"), v("STASH_m01s09i217")
        asr, water = v("STASH_m01s01i207") - v("STASH_m01s01i205"), 1e3 * (v("STASH_m01s30i405") + v("STASH_m01s30i406"))
        t, p, pw = v("STASH_m01s16i004"), v("STASH_m01s00i408"), v("STASH_m01s30i461")
        down, ice, thick = v("STASH_m01s02i201") + SB * ts**4, None, None  # its ground has emissivity 1 in THAI
    k = np.argsort(p.mean(axis=(1, 2)))
    t, p = t[k], p[k]
    shape = t.shape[1:]
    at = levels(t.reshape(len(t), -1), p.reshape(len(t), -1), PLEV).reshape(2, *shape)
    f = {"T_s": ts, "air at 2 m": two, "air, lowest level (states)": t[-1], "air at 850 hPa (states)": at[0], "air at 700 hPa (states)": at[1], "heat lost at the top": olr,
         "the same, clear sky": olrc, "light taken up": asr, "cloud cover": cover, "cloud water [g/m2]": water, "vapour [kg/m2]": pw, "heat down at the ground": down,
         "ground gives off": SB * ts**4, "ice cover": ice, "ice thickness [m]": thick}
    got = {n: None if x is None else side_means(x, lat, lon) for n, x in f.items()}
    if abs(got["the same, clear sky"][0] - got["heat lost at the top"][0] - TABLE4[name][1]) > 0.6:
        raise SystemExit(f"{name}: the clouds' effect on heat is not the one printed in Table 4")
    return {h: {n: None if x is None else x[i + 1] for n, x in got.items()} for i, h in enumerate(HALVES)}


# ---- where the night half's extra warmth sits ---------------------------------------------------------------------------------
def lm(x, y):
    return (x - y) / math.log(x / y) if abs(x - y) > 1e-9 else x


def split(a, b):
    """Night half, a less b, in kelvin of the ground's emission temperature, exact by logarithmic means, two views of the same number.
    From the top: ground gives off = heat lost / (1 - share held back). From below: ground gives off = heat down + all the rest."""
    ea, eb = a["ground gives off"], b["ground gives off"]
    ta, tb = (ea / SB) ** 0.25, (eb / SB) ** 0.25
    t = lm(ta, tb) / 4
    la, lb = a["heat lost at the top"], b["heat lost at the top"]
    ca, cb = a["the same, clear sky"], b["the same, clear sky"]
    olr, leak = lm(la, lb), lm(la / ea, lb / eb)
    top = {"more heat to lose": t * (la - lb) / olr, "clear air": -t * (ca / ea - cb / eb) / leak, "clouds": t * ((ca - la) / ea - (cb - lb) / eb) / leak}
    e = lm(ea, eb)
    low = {"heat down": t * (a["heat down at the ground"] - b["heat down at the ground"]) / e,
           "the rest": t * ((ea - a["heat down at the ground"]) - (eb - b["heat down at the ground"])) / e}
    assert abs(sum(top.values()) - (ta - tb)) < 1e-6 and abs(sum(low.values()) - (ta - tb)) < 1e-6
    return ta - tb, top, low


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bin", type=pathlib.Path, required=True)
    ap.add_argument("--models", type=pathlib.Path, required=True)
    ap.add_argument("--start", type=pathlib.Path)
    ap.add_argument("run", type=pathlib.Path, nargs="+")
    a = ap.parse_args()
    o = ours(a.run, a.start, a.bin.resolve())
    m = {n: model(a.models, n) for n in TABLE4}
    for h in reversed(HALVES):
        print(f"\n{h.upper()} HALF, W/m2 or K unless said; models: computed from their files; - = not in the file")
        print(f"{'':36}{'ours':>9}{'+/-':>7}" + "".join(f"{n:>9}" for n in m))
        for k, (x, e) in o[h].items():
            if not k.startswith("_") and k != "identity":
                print(f"{k:36}{x:9.3f}{e:7.3f}" + "".join(f"{'-':>9}" if m[n][h].get(k) is None else f"{m[n][h][k]:9.3f}" for n in m))
        x = {k: v[0] for k, v in o[h].items()}
        print(f"{'850 hPa less T_s':36}{x['air at 850 hPa (map)'] - x['T_s']:9.2f}{'':7}" + "".join(f"{m[n][h]['air at 850 hPa (states)'] - m[n][h]['T_s']:9.2f}" for n in m))
        for k in ("air, lowest level (states)", "air at 700 hPa (states)"):
            print(f"{k.split(' (')[0] + ' less T_s':36}{x[k] - x['_states: T_s']:9.2f}{'':7}" + "".join(f"{m[n][h][k] - m[n][h]['T_s']:9.2f}" for n in m))
        print(f"{'heat down, clear sky (states)':36}{x['_states: heat down, clear sky']:9.2f}   of all-sky {x['_states: heat down']:.2f}; models: not in the files")
    night = {k: v[0] for k, v in o["night"].items()}
    print("\nNIGHT HALF: the ground's emission temperature, ours less the model [K], and where it sits (two views of the same difference)")
    print(f"{'':10}{'total':>8}" + "".join(f"{k:>19}" for k in ("more heat to lose", "clear air", "clouds")) + "  |" + "".join(f"{k:>12}" for k in ("heat down", "the rest")))
    for n in m:
        t, top, low = split(night, m[n]["night"])
        print(f"{n:10}{t:8.2f}" + "".join(f"{x:19.2f}" for x in top.values()) + "  |" + "".join(f"{x:12.2f}" for x in low.values()))


if __name__ == "__main__":
    main()
