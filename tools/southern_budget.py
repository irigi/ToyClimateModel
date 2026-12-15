"""Heat budget of the Southern Ocean surface by term, coupled run against a slab run and observations (owner decision
on question 38, step 3). Existing output only.

    .venv/bin/python -I tools/southern_budget.py --root DIR --run NAME=DIR [--run ...] --fit DIR [--fit DIR] [--lat -55]

The coupled runs stored T_s, TOA fluxes, latent heat and the ocean's heating, not the surface radiation or sensible heat.
Those three are ESTIMATED from monthly maps with linear fits to runs of the same radiation and exchange code that stored them
(--fit: the P9 explorer runs, AMIP, T42 and T21; each run uses the fit of its own resolution), sea cells (land < 0.1) at 40-80 N and S:
  atmospheric solar absorption / rsdt ~ pw, sqrt(pw), clwvi, clt, sea ice, cloud effect / rsdt, mean sun;
  rlds / (sigma tas^4) ~ ln pw, clt, clwvi, tas;   shf ~ w dT, dT, w, 1, sea ice, sic dT (dT = ts - tas);   rlus = sigma ts^4.
Printed: the rms of each fit per cell and month, its area-mean error south of the latitude in the fit runs, and for each
run the CLOSURE: estimated net surface flux + ocean heating. Storage is not subtracted (it is not stored), so the closure is
zero only for a run in equilibrium over the averaged years. It is not used in the fits, so it is their test.
Signs: positive = into the surface water/ice. W m^-2 of sea area south of the latitude.
Observations: CERES EBAF Ed4.1 (TOA and surface radiation), NCEP/NCAR latent and sensible heat 1991-2020 (a model product,
weakly constrained here); their sum does not close, the residual is printed, not distributed.
"""
import argparse
import json
import pathlib

import netCDF4
import numpy as np

SB = 5.670374e-8


def load(d):
    d = pathlib.Path(d)
    m = json.loads((d / "meta.json").read_text())
    g = m["grid"]
    lat = np.degrees(np.asarray(g["lat"]))
    w = np.asarray(g["weights"])
    nl = len(np.asarray(g["lon"]))
    land = np.load(sorted(d.glob("fields/land_*.npy"))[0]).reshape(len(lat), nl).astype(float)
    cnt = np.asarray(json.loads((d / "climatology/sums.json").read_text())["monthly_count"], float)

    def mo(k):
        p = d / "climatology" / f"monthly_{k}.npy"
        return np.load(p).astype(float).reshape(-1, len(lat), nl) if p.exists() else None

    return dict(d=d, lat=lat, area=np.repeat(w[:, None], nl, 1) * 2 * np.pi * m["planet"]["radius"] ** 2 / nl,
                land=land, mo=mo, mw=cnt / cnt.sum())


def feats(r):
    f = {k: r["mo"](k) for k in "rsdt asr asr_cs ts tas sic pw clwvi clt wlow".split()}
    s = np.maximum(f["rsdt"], 1.0)
    dt = f["ts"] - f["tas"]
    one = np.ones_like(s)
    sw = [one, f["pw"], np.sqrt(f["pw"]), f["clwvi"], f["clt"], f["sic"], (f["asr_cs"] - f["asr"]) / s, s / 400]
    lw = [one, np.log(f["pw"]), f["clt"], f["clwvi"], (f["tas"] - 273) / 10]
    sh = [f["wlow"] * dt, dt, f["wlow"], one, f["sic"], f["sic"] * dt]
    return f, s, [np.stack(x, -1) for x in (sw, lw, sh)]


def targets(r, f):
    g = {k: r["mo"](k) for k in "surface_heat rlds rlus shf lhf".split()}
    swn = g["surface_heat"] + g["rlus"] - g["rlds"] + g["shf"] + g["lhf"]
    return swn, g["rlds"], g["shf"], g["rlus"]


def fit(runs):
    xs, ys, ws = [[], [], []], [[], [], []], [[], [], []]
    for r in runs:
        f, s, X = feats(r)
        swn, rlds, shf, _ = targets(r, f)
        al = np.abs(r["lat"])[:, None]
        sel = np.broadcast_to((r["land"] < 0.1) & (al > 40) & (al < 80), s.shape)
        aw = np.sqrt(np.broadcast_to(r["area"], s.shape) / r["area"].sum())
        bb = SB * f["tas"] ** 4
        for i, (y, scale, m) in enumerate([((f["asr"] - swn) / s, s, sel & (f["rsdt"] > 5)), (rlds / bb, bb, sel),
                                           (shf, np.ones_like(s), sel)]):
            xs[i].append(X[i][m]); ys[i].append(y[m]); ws[i].append(((aw * scale)[m], aw[m]))  # noqa: E702
    beta = []
    for i, n in enumerate(["SW absorbed by the air", "LW down", "sensible heat"]):
        X, y = np.concatenate(xs[i]), np.concatenate(ys[i])
        w, aw = (np.concatenate([x[k] for x in ws[i]]) for k in (0, 1))
        b = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
        beta.append(b)
        rms = np.sqrt((((X @ b - y) * w) ** 2).sum() / (aw ** 2).sum())
        print(f"fit on {len(runs[0]['lat'])} rows, {n:24s} rms per cell and month {rms:.1f} W m^-2")
    return beta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--fit", action="append", default=[])
    ap.add_argument("--lat", type=float, default=-55.0)
    ap.add_argument("--json")
    a = ap.parse_args()
    fits = [load(d) for d in a.fit]
    beta = {}
    for n in sorted({len(r["lat"]) for r in fits}):
        beta[n] = fit([r for r in fits if len(r["lat"]) == n])

    def budget(r):
        f, s, X = feats(r)
        b = beta[len(r["lat"])]
        W = r["area"] * (1 - r["land"]) * (r["lat"] < a.lat)[:, None]
        av = lambda x: float(np.tensordot(r["mw"], (x * W).sum((1, 2)), 1) / W.sum())
        swn = np.where(f["rsdt"] > 5, f["asr"] - s * (X[0] @ b[0]), f["asr"])
        return f, av, dict(sw=av(swn), lwd=av(SB * f["tas"] ** 4 * (X[1] @ b[1])), lwu=-av(SB * f["ts"] ** 4),
                           sh=-av(X[2] @ b[2]))

    for r in fits:
        f, av, e = budget(r)
        swn, rlds, shf, rlus = targets(r, f)
        t = dict(sw=av(swn), lwd=av(rlds), lwu=-av(rlus), sh=-av(shf))
        print("fit run", r["d"].name, " estimate minus stored:", {k: round(e[k] - t[k], 2) for k in e}, "stored:",
              {k: round(v, 1) for k, v in t.items()}, "net stored", round(av(r["mo"]("surface_heat")), 2))
    out = {}
    for spec in a.run:
        n, d = spec.split("=")
        r = load(d)
        f, av, e = budget(r)
        g = lambda k: 0.0 if r["mo"](k) is None else av(r["mo"](k))
        e |= dict(lh=-g("lhf"), ocean=g("ocean_ekman_heat") + g("ocean_diff_heat"), asr=g("asr"), olr=g("olr"),
                  asr_cs=g("asr_cs"), olr_cs=g("olr_cs"), ts=g("ts"), tas=g("tas"), sic=g("sic"), clt=g("clt"),
                  clwvi=1e3 * g("clwvi"), pw=g("pw"))
        e["net"] = sum(e[k] for k in "sw lwd lwu sh lh".split())
        e["closure"] = e["net"] + e["ocean"]
        e["air_conv"] = -(e["asr"] - e["olr"]) - e["ocean"]  # atmosphere's own transport into the cap over sea, if steady
        out[n] = e
    # observations on the first run's grid-independent 1-degree / Gaussian grids
    root = pathlib.Path(a.root) / "reference"
    c = netCDF4.Dataset(root / "raw/ceres_ebaf/CERES_EBAF_Ed4.1_2001-2020.nc")
    hm = load(a.run[0].split("=")[1])
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) / 365.25

    def omean(x, la, lo):
        la, lo = np.asarray(la), np.asarray(lo) % 360
        i = np.abs(hm["lat"][None] - la[:, None]).argmin(1)
        nl = hm["land"].shape[1]
        j = np.round(lo / (360 / nl)).astype(int) % nl
        W = (1 - hm["land"][np.ix_(i, j)]) * np.cos(np.radians(la))[:, None] * (la < a.lat)[:, None]
        return float(np.tensordot(days, (np.ma.filled(x, np.nan) * W).sum((1, 2)) / W.sum(), 1))

    v = lambda k: omean(c[k][:], c["lat"][:], c["lon"][:])
    o = dict(sw=v("sfc_net_sw_all_mon"), lwd=v("sfc_lw_down_all_mon"), lwu=-v("sfc_lw_up_all_mon"),
             asr=v("solar_mon") - v("toa_sw_all_mon"), olr=v("toa_lw_all_mon"),
             asr_cs=v("solar_mon") - v("toa_sw_clr_t_mon"), olr_cs=v("toa_lw_clr_t_mon"),
             clt=v("cldarea_total_daynight_mon") / 100)
    for k, n in (("lh", "lhtfl"), ("sh", "shtfl")):
        f = netCDF4.Dataset(root / f"raw/ncep_{n}/{n}.sfc.mon.ltm.1991-2020.nc")
        o[k] = -omean(f[n][:], f["lat"][:], f["lon"][:])
    o["net"] = sum(o[k] for k in "sw lwd lwu sh lh".split())
    out["obs"] = o
    keys = "sw lwd lwu sh lh net ocean closure asr olr asr_cs olr_cs clt clwvi pw ts tas sic air_conv".split()
    print(f"\nsea area south of {a.lat}:\n{'':10s}" + "".join(f"{n:>14s}" for n in out))
    for k in keys:
        print(f"{k:10s}" + "".join(f"{e[k]:14.3f}" if k in e else f"{'-':>14s}" for e in out.values()))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
