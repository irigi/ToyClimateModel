"""Clear-sky radiative heating-rate profiles of the semi-gray scheme against RRTMG on a run's own columns,
surface to model top (owner decision on question 25, 2026-12-08, step 3a). Diagnosis only; nothing is
fitted here.

    .rrtmg/bin/python -I tools/heating_rates.py out/<run> --out <dir> [--snapshots 12] [--lon-stride 4]
        [--procs 2] [--refine 4]

Columns: `--snapshots` snapshots evenly over years 2 on, every `--lon-stride`-th longitude, every
latitude (as `tools/radiation_attrib.py`); weight = Gaussian weight. The Sun of each column comes from
the run's orbit at the snapshot time (`radiation_attrib.sun`), so the fixed-UTC snapshots sample the
local time through the longitudes and the means are diurnal and seasonal means; night columns have no
shortwave. Surface albedo: rebuilt from the snapshot tiles (`radiation_attrib.rebuilt_albedo`), the
same for both schemes. Clear sky only: clouds are left out of both, so the upwelling longwave that
reaches the stratosphere is the clear-sky one.

Heating of layer k: (g / c_p) (F_k - F_{k+1}) / (p_{k+1} - p_k) with F the net downward flux at the
half levels (the scheme: `toyclim radiation`, lw_down - lw_up + sw_net; RRTMG: climlab's TdotLW_clr and
TdotSW_clr). Cases:

- scheme `S`: the run's own `[radiation]` knobs (longwave defaults, shortwave Earth ozone `ozone_tau`,
  `ozone_p`); `S_sw0`: the same with `ozone_tau` 0 (the scheme's shortwave ozone heating is S - S_sw0);
  `S_lwo3`: `S` + `lw_ozone_tau` 0.0438 at `ozone_p`, width 1 (question 22 fit); `S_co2`: the CO2 band
  of question 11 (`out/p4/radfit/band3`, Jeevanjee et al. 2021; c_win = c_ref) instead of the P3 longwave knobs.
- RRTMG `R`: CO2 400 ppm, climlab's APE gases, the APE ozone at the column's latitude (as
  `radiation_attrib`), in both bands; `R_noO3`, `R_noCO2` (longwave), `R_dryst` (longwave, q above
  100 hPa set to 1e-9: the stratospheric water) and `R_sw_noO3` (shortwave). The cooling a gas carries
  is R - R_without (overlap included in each). RRTMG's clear-sky OLR with and without ozone and the
  scheme's OLR are kept per column (`R_olr`, `S_olr`) for the ozone-term fit.
- Level spacing: `S` and `R` on columns with every layer split into `--refine` layers (half levels
  equally spaced in ln p, the top layer in p; T and q interpolated in ln p at the new full levels,
  held constant beyond the end levels), the heating then averaged back onto the model layers
  (mass-weighted). The difference from the plain columns is the level-spacing term of the heating.
- Fixed dynamical heating (FDH) estimate of the temperature the scheme difference is worth: the
  damping rate a_k = -[Q_R(T + 1 K above 100 hPa) - Q_R(T)]_k (RRTMG longwave + shortwave), and
  dT_k = (Q_S - Q_R)_k / a_k, layer by layer on the band-mean profiles. With the dynamical heating
  held, a scheme that heats a layer by dQ more than RRTMG holds it dT warmer.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402

LW_OZONE_TAU = 0.0438
CO2_BAND = pathlib.Path(__file__).resolve().parent.parent / "out/p4/radfit/band3/calibration.json"


def rrtmg(c):
    """Clear-sky heating [K/day] per layer: dict of the RRTMG cases for column c."""
    import climlab
    p = 0.5 * (c["ph"][1:] + c["ph"][:-1]) / 100.0
    o3 = ra.ozone_profile(c["lat"], p)
    out, olr = {}, []

    def lw(q, oz, co2, t=None):
        r = climlab.radiation.RRTMG_LW(state=ra._domain(c["ph"], c["t"] if t is None else t, c["ts"]),
                                       specific_humidity=q.copy())
        r.absorber_vmr["CO2"] = co2
        r.absorber_vmr["O3"] = o3 if oz else 0.0 * p
        r.compute_diagnostics()
        olr.append(float(np.asarray(r.diagnostics["OLRclr"]).ravel()[0]))
        return np.asarray(r.diagnostics["TdotLW_clr"], float).ravel()

    def sw(oz, t=None):
        if c["s0"] <= 0.0:
            return np.zeros(len(p))
        av, an = c["albedo"]
        r = climlab.radiation.RRTMG_SW(state=ra._domain(c["ph"], c["t"] if t is None else t, c["ts"]),
                                       specific_humidity=c["q"].copy(), insolation=c["s0"], coszen=c["mu0"],
                                       asdir=av, asdif=av, aldir=an, aldif=an)
        r.absorber_vmr["CO2"] = ra.CO2 * 1e-6
        r.absorber_vmr["O3"] = o3 if oz else 0.0 * p
        r.compute_diagnostics()
        return np.asarray(r.diagnostics["TdotSW_clr"], float).ravel()

    q = c["q"]
    out["R_lw"] = lw(q, True, ra.CO2 * 1e-6)
    out["R_sw"] = sw(True)
    if c.get("full", True):
        out["R_lw_noO3"] = lw(q, False, ra.CO2 * 1e-6)
        out["R_lw_noCO2"] = lw(q, True, 0.0)
        out["R_lw_dryst"] = lw(np.where(p < 100.0, 1e-9, q), True, ra.CO2 * 1e-6)
        out["R_sw_noO3"] = sw(False)
        tp = c["t"] + np.where(p < 100.0, 1.0, 0.0)
        out["R_lw_t1"] = lw(q, True, ra.CO2 * 1e-6, tp)
        out["R_sw_t1"] = sw(True, tp)
        out["R_olr"] = np.array([olr[0], olr[1]])  # with ozone, without ozone
    return out


def scheme(cols, knobs, g, cp, olr_out=None):
    r = ra.toyclim(cols, knobs)
    if olr_out is not None:
        olr_out.extend(x["olr"] for x in r)
    lw, sw = [], []
    for c, x in zip(cols, r):
        dp = np.diff(c["ph"])
        fl = np.asarray(x["lw_down"]) - np.asarray(x["lw_up"])
        fs = np.asarray(x["sw_net"])
        lw.append(g / cp * (fl[:-1] - fl[1:]) / dp * 86400.0)
        sw.append(g / cp * (fs[:-1] - fs[1:]) / dp * 86400.0)
    return np.array(lw), np.array(sw)


def refine(c, n):
    """Split every layer into n (ln p; the top layer, from 0, linearly in p)."""
    ph = c["ph"]
    new = [0.0]
    for k in range(len(ph) - 1):
        a, b = ph[k], ph[k + 1]
        if a <= 0.0:
            sub = np.linspace(a, b, n + 1)[1:]
        else:
            sub = np.exp(np.linspace(np.log(a), np.log(b), n + 1))[1:]
        new.extend(sub.tolist())
    new = np.array(new)
    pf = 0.5 * (ph[1:] + ph[:-1])
    pn = 0.5 * (new[1:] + new[:-1])
    lt = np.interp(np.log(pn), np.log(pf), c["t"])
    lq = np.exp(np.interp(np.log(pn), np.log(pf), np.log(np.maximum(c["q"], 1e-12))))
    return {**c, "ph": new, "t": lt, "q": lq, "full": False}


def coarsen(h, ph_fine, n):
    dp = np.diff(ph_fine)
    return (h * dp).reshape(-1, n).sum(axis=1) / dp.reshape(-1, n).sum(axis=1)


def build_columns(run, snapshots, stride):
    """The clear-sky columns of the run (see the module doc): list of dicts, latitudes, weights."""
    orbit = run.meta["config"]["orbit"]
    omega = float(run.meta["config"]["planet"].get("rotation_rate") or 7.292e-5)
    lat_r = np.radians(run.lat)
    cols, lat, w = [], [], []
    for s in run.pick(snapshots):
        t, q, ps, ts, land, sic, snw = (run.f(n, s).astype(float) for n in
                                        ("t", "q", "ps", "ts", "land", "sic", "snw"))
        # model time (s - 1) dt, as tools/radiation_attrib.py: the radiation of step s runs at its start
        dec, flux, sub = ra.sun(orbit, (s - 1) * run.dt, omega)
        for j in range(len(run.lat)):
            for i in range(0, len(run.lon), stride):
                mu = np.sin(lat_r[j]) * np.sin(dec) + np.cos(lat_r[j]) * np.cos(dec) * np.cos(
                    np.radians(run.lon[i]) - sub)
                alb = ra.rebuilt_albedo(land[j, i], sic[j, i], max(snw[j, i], 0.0), ts[j, i])
                cols.append({"ph": run.half * ps[j, i], "t": t[:, j, i], "q": np.maximum(q[:, j, i], 0.0),
                             "ts": ts[j, i], "lat": run.lat[j], "albedo": alb,
                             "s0": flux * mu if mu > 0.0 else 0.0, "mu0": max(mu, 0.05)})
                lat.append(run.lat[j])
                w.append(run.w[j])
    return cols, np.array(lat), np.array(w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshots", type=int, default=12)
    ap.add_argument("--lon-stride", type=int, default=4)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--refine", type=int, default=4)
    a = ap.parse_args()
    run = ra.Run(a.run)
    pl = run.meta["planet"]
    g, cp = float(pl["gravity"]), float(pl["cp"])
    cols, lat, w = build_columns(run, a.snapshots, a.lon_stride)
    n = len(cols)
    print(f"{n} columns, {sum(c['s0'] > 0 for c in cols)} sunlit", flush=True)
    sw_kn = ra.sw_knobs(run.meta)
    co2 = json.loads(CO2_BAND.read_text())["knobs"]
    co2_lw = {k: v for k, v in co2.items() if k.startswith("lw_")}
    band = list(co2_lw["lw_co2_band"])
    co2_lw["lw_co2_band"] = band + [band[1]] * (4 - len(band))  # band3: c_win = c_ref
    H = {}
    so = []
    H["S_lw"], H["S_sw"] = scheme(cols, sw_kn, g, cp, so)
    H["S_olr"] = np.array(so)
    _, H["S_sw0"] = scheme(cols, {**sw_kn, "ozone_tau": 0.0}, g, cp)
    H["S_lwo3_lw"], _ = scheme(cols, {**sw_kn, "lw_ozone_tau": LW_OZONE_TAU, "ozone_width": 1.0}, g, cp)
    H["S_co2_lw"], _ = scheme(cols, {**sw_kn, **co2_lw}, g, cp)
    t1 = [{**c, "t": c["t"] + np.where(0.5 * (c["ph"][1:] + c["ph"][:-1]) < 1e4, 1.0, 0.0)} for c in cols]
    H["S_lw_t1"], H["S_sw_t1"] = scheme(t1, sw_kn, g, cp)
    fine = [refine(c, a.refine) for c in cols]
    fl, fs = scheme(fine, sw_kn, g, cp)
    H["S_lw_fine"] = np.array([coarsen(x, c["ph"], a.refine) for x, c in zip(fl, fine)])
    H["S_sw_fine"] = np.array([coarsen(x, c["ph"], a.refine) for x, c in zip(fs, fine)])
    print("scheme done", flush=True)
    r = ra._pool_map(rrtmg, cols, a.procs)
    for k in r[0]:
        H[k] = np.array([x[k] for x in r])
    print("rrtmg done", flush=True)
    rf = ra._pool_map(rrtmg, fine, a.procs)
    H["R_lw_fine"] = np.array([coarsen(x["R_lw"], c["ph"], a.refine) for x, c in zip(rf, fine)])
    H["R_sw_fine"] = np.array([coarsen(x["R_sw"], c["ph"], a.refine) for x, c in zip(rf, fine)])
    print("rrtmg fine done", flush=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "heating_columns.npz", lat=lat, w=w, sigma=np.asarray(run.meta["sigma"]),
                        p=np.array([0.5 * (c["ph"][1:] + c["ph"][:-1]) for c in cols]), **H)
    summarize(out)


def summarize(out):
    z = np.load(out / "heating_columns.npz")
    lat, w = z["lat"], z["w"]
    res = {"bands": {}}
    for name, lo, hi in [("global", -91, 91)] + ra.BANDS:
        s = (lat >= lo) & (lat < hi)
        m = {k: (z[k][s] * w[s, None]).sum(0) / w[s].sum() for k in z.files
             if k not in ("lat", "w", "sigma", "S_olr", "R_olr")}
        d = {"p_hPa": m["p"] / 100.0}
        d["S"] = m["S_lw"] + m["S_sw"]
        d["R"] = m["R_lw"] + m["R_sw"]
        d["S_minus_R"] = d["S"] - d["R"]
        d["sw_S_minus_R"] = m["S_sw"] - m["R_sw"]
        d["lw_S_minus_R"] = m["S_lw"] - m["R_lw"]
        d["S_sw_o3"] = m["S_sw"] - m["S_sw0"]
        d["R_sw_o3"] = m["R_sw"] - m["R_sw_noO3"]
        d["R_lw_o3"] = m["R_lw"] - m["R_lw_noO3"]
        d["R_lw_co2"] = m["R_lw"] - m["R_lw_noCO2"]
        d["R_lw_h2o_strat"] = m["R_lw"] - m["R_lw_dryst"]
        d["S_lwo3_term"] = m["S_lwo3_lw"] - m["S_lw"]
        d["S_co2band_minus_S"] = m["S_co2_lw"] - m["S_lw"]
        d["S_co2band_minus_R_lw"] = m["S_co2_lw"] - m["R_lw"]
        d["spacing_S"] = (m["S_lw_fine"] + m["S_sw_fine"]) - d["S"]
        d["spacing_R"] = (m["R_lw_fine"] + m["R_sw_fine"]) - d["R"]
        a_r = -((m["R_lw_t1"] + m["R_sw_t1"]) - d["R"])
        a_s = -((m["S_lw_t1"] + m["S_sw_t1"]) - d["S"])
        d["damping_R"] = a_r
        d["damping_S"] = a_s
        strat = d["p_hPa"] < 100.0
        d["fdh_dT"] = np.where(strat, d["S_minus_R"] / np.where(a_r > 0.02, a_r, np.nan), np.nan)
        d["fdh_dT_sw"] = np.where(strat, d["sw_S_minus_R"] / np.where(a_r > 0.02, a_r, np.nan), np.nan)
        d["fdh_dT_lw"] = np.where(strat, d["lw_S_minus_R"] / np.where(a_r > 0.02, a_r, np.nan), np.nan)
        d["fdh_dT_co2band"] = np.where(strat, (d["S_minus_R"] + d["S_co2band_minus_S"])
                                       / np.where(a_r > 0.02, a_r, np.nan), np.nan)
        d["fdh_dT_lwo3"] = np.where(strat, (d["S_minus_R"] + d["S_lwo3_term"])
                                    / np.where(a_r > 0.02, a_r, np.nan), np.nan)
        res["bands"][name] = {k: np.round(v, 4).tolist() for k, v in d.items()}
    (out / "heating_summary.json").write_text(json.dumps(res, indent=1))
    gl = res["bands"]["global"]
    keys = ["S", "R", "S_minus_R", "sw_S_minus_R", "lw_S_minus_R", "S_sw_o3", "R_sw_o3", "R_lw_o3", "R_lw_co2",
            "R_lw_h2o_strat", "S_lwo3_term", "S_co2band_minus_S", "spacing_S", "spacing_R", "damping_R",
            "fdh_dT", "fdh_dT_co2band"]
    print("global, K/day (fdh in K); levels above 150 hPa")
    print("| p | " + " | ".join(keys) + " |")
    for k, p in enumerate(gl["p_hPa"]):
        if p < 150:
            print(f"| {p:.1f} | " + " | ".join(f"{gl[x][k]:+.2f}" if gl[x][k] == gl[x][k] else "–" for x in keys) + " |")


def figure(out, png, bias_json=None):
    """Global and 20S-20N profiles above 300 hPa: total heating of the scheme and RRTMG, the longwave
    split of RRTMG by gas, and the FDH temperature of the scheme difference (with the CO2-band variant)
    beside the run's temperature bias against ERA5 (humidity_bias.json, optional)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    res = json.loads((out / "heating_summary.json").read_text())["bands"]
    bias = json.loads(pathlib.Path(bias_json).read_text())["by"] if bias_json else None
    fig, ax = plt.subplots(2, 3, figsize=(16, 10), sharey=True)
    for row, band in enumerate(["global", "20S-20N"]):
        d = {k: np.array(v, float) for k, v in res[band].items()}
        p = d["p_hPa"]
        x = ax[row, 0]
        x.plot(d["S"], p, "C0-", lw=2, label="scheme total")
        x.plot(d["R"], p, "k-", lw=2, label="RRTMG total")
        x.plot(d["S_sw_o3"], p, "C0--", label="scheme SW ozone")
        x.plot(d["R_sw_o3"], p, "k--", label="RRTMG SW ozone")
        x.set_title(f"{band}: clear-sky heating [K/day]")
        x = ax[row, 1]
        x.plot(d["lw_S_minus_R"], p, "C3-", lw=2, label="LW scheme − RRTMG")
        x.plot(d["sw_S_minus_R"], p, "C1-", lw=2, label="SW scheme − RRTMG")
        x.plot(d["R_lw_co2"], p, "C2:", label="RRTMG LW by CO₂")
        x.plot(d["R_lw_o3"], p, "C4:", label="RRTMG LW by O₃")
        x.plot(d["R_lw_h2o_strat"], p, "C5:", label="RRTMG LW by H₂O above 100 hPa")
        x.plot(d["S_co2band_minus_S"], p, "C2-.", label="CO₂ band (q11) − scheme LW")
        x.plot(d["spacing_R"], p, "0.5", label="level spacing (RRTMG, ×4 levels)")
        x.set_title(f"{band}: differences and RRTMG terms [K/day]")
        x = ax[row, 2]
        s = p < 100
        x.plot(d["fdh_dT"][s], p[s], "C3-o", label="FDH ΔT, scheme − RRTMG")
        x.plot(d["fdh_dT_co2band"][s], p[s], "C2-s", label="FDH ΔT with the CO₂ band")
        if bias:
            rows = bias[f"ann/all/{band}"]
            x.plot([r["dT_era5"] for r in rows], [r["p"] for r in rows], "k--^", label="run T − ERA5")
        x.set_xlim(-40, 40)
        x.set_title(f"{band}: temperature [K]")
        for xx in ax[row]:
            xx.axvline(0, color="k", lw=0.6)
            xx.legend(fontsize=7)
    for xx in ax.flat:
        xx.set_yscale("log")
        xx.set_ylim(300, 2)
        xx.set_yticks([300, 200, 100, 70, 50, 30, 20, 10, 5, 2])
        xx.set_yticklabels(["300", "200", "100", "70", "50", "30", "20", "10", "5", "2"])
    for xx in ax[:, 0]:
        xx.set_ylabel("p [hPa]")
    fig.suptitle("Clear-sky heating on the T21 control's own columns: semi-gray scheme against RRTMG (APE ozone)")
    fig.tight_layout()
    fig.savefig(png, dpi=100)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "summarize":
        summarize(pathlib.Path(sys.argv[2]))
    elif len(sys.argv) > 3 and sys.argv[1] == "fig":
        figure(pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        main()

