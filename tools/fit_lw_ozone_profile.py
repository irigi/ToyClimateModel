"""Refit the vertical placement of the longwave ozone term (owner decision on question 25, 2026-12-08,
step 3b): `lw_ozone_tau`, `lw_ozone_p` and `lw_ozone_width` (its own Gaussian in ln p, apart from the
shortwave ozone), with the RRTMG ozone longwave heating-rate profile and the ozone OLR effect as joint
targets. Base longwave knobs: the P3 defaults; shortwave: the run's Earth ozone (unchanged). Offline;
nothing is adopted.

    .rrtmg/bin/python -I tools/fit_lw_ozone_profile.py out/<run> --heating <dir of heating_rates.py>
        --out <dir> [--snapshots 8 --lon-stride 8]   (the same column set as the heating run)

Targets, from `tools/heating_rates.py` on the same columns (RRTMG, APE ozone, CO2 400 ppm):
- per column, the ozone OLR effect dOLR_R = OLR(ozone) - OLR(no ozone);
- per layer, the ozone longwave heating dQ_R = Q_LW(ozone) - Q_LW(no ozone), as means over the seven
  latitude bands, at the layers above 200 hPa (the band-mean pressure of the layer).
Model: the scheme's dOLR_S and dQ_S between the term on and `lw_ozone_tau` 0.

**Weights, stated before fitting:** cost = mean_columns[(dOLR_S - dOLR_R)^2] / (1 W m-2)^2
+ mean_{bands, layers above 200 hPa}[(dQ_S - dQ_R)^2] / (0.1 K/day)^2, i.e. a column-rms OLR error of
1 W m-2 counts as much as a band-profile rms heating error of 0.1 K/day. Area weights: Gaussian weights
for the column mean; the bands and layers equally in the second term. Also fitted, for reference only:
the same form with the OLR term alone (the question 22 target) and the heating term alone.
Search: Nelder-Mead in (ln tau, ln p, ln width), from the question 22 values (0.0438, 6429.6 Pa, 1),
then from two more starts (p 1000 and 20 000 Pa); the best is kept.
"""

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import heating_rates as hr  # noqa: E402
import radiation_attrib as ra  # noqa: E402

SIG_OLR, SIG_Q = 1.0, 0.1
P_TOP = 200.0  # hPa


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--heating", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshots", type=int, default=8)
    ap.add_argument("--lon-stride", type=int, default=8)
    a = ap.parse_args()
    from scipy.optimize import minimize

    run = ra.Run(a.run)
    pl = run.meta["planet"]
    g, cp = float(pl["gravity"]), float(pl["cp"])
    cols, lat, w = hr.build_columns(run, a.snapshots, a.lon_stride)
    z = np.load(pathlib.Path(a.heating) / "heating_columns.npz")
    assert len(cols) == len(z["lat"]) and np.allclose(lat, z["lat"]), "column set differs from the heating run"
    d_olr_r = z["R_olr"][:, 0] - z["R_olr"][:, 1]
    d_q_r = z["R_lw"] - z["R_lw_noO3"]
    bands = [(lat >= lo) & (lat < hi) for _, lo, hi in ra.BANDS]
    bmean = lambda x: np.array([(x[s] * w[s, None]).sum(0) / w[s].sum() for s in bands])  # noqa: E731
    pb = bmean(z["p"]) / 100.0
    sel = pb < P_TOP
    qr_b = bmean(d_q_r)
    sw_kn = ra.sw_knobs(run.meta)
    base_olr = []
    base_lw, _ = hr.scheme(cols, sw_kn, g, cp, base_olr)
    base_olr = np.array(base_olr)
    cache = {}

    def model(x):
        key = tuple(np.round(x, 10))
        if key not in cache:
            tau, p, wd = np.exp(x)
            kn = {**sw_kn, "lw_ozone_tau": float(tau), "lw_ozone_p": float(p), "lw_ozone_width": float(wd)}
            o = []
            lw, _ = hr.scheme(cols, kn, g, cp, o)
            cache[key] = (np.array(o) - base_olr, lw - base_lw)
        return cache[key]

    def parts(x):
        do, dq = model(x)
        c_olr = float((((do - d_olr_r) ** 2) * w).sum() / w.sum()) / SIG_OLR ** 2
        c_q = float((((bmean(dq) - qr_b)[sel]) ** 2).mean()) / SIG_Q ** 2
        return c_olr, c_q

    fits = {}
    for name, fn in [("joint", lambda x: sum(parts(x))), ("olr_only", lambda x: parts(x)[0]),
                     ("heating_only", lambda x: parts(x)[1])]:
        best = None
        for p0 in (6429.6, 1000.0, 20000.0):
            x0 = np.log([0.0438, p0, 1.0])
            r = minimize(fn, x0, method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-5, "maxiter": 400})
            if best is None or r.fun < best.fun:
                best = r
        tau, p, wd = np.exp(best.x)
        do, dq = model(best.x)
        c_olr, c_q = parts(best.x)
        res = bmean(dq) - qr_b
        fits[name] = {
            "lw_ozone_tau": float(tau), "lw_ozone_p": float(p), "lw_ozone_width": float(wd),
            "cost_olr": c_olr, "cost_heating": c_q,
            "dolr_scheme": float((do * w).sum() / w.sum()), "dolr_rrtmg": float((d_olr_r * w).sum() / w.sum()),
            "dolr_column_rms": float(np.sqrt((((do - d_olr_r) ** 2) * w).sum() / w.sum())),
            "dolr_band_residual": [float(((do - d_olr_r)[s] * w[s]).sum() / w[s].sum()) for s in bands],
            "heating_rms_by_level": np.sqrt((res ** 2).mean(axis=0)).round(4).tolist(),
            "heating_band_profiles_scheme": bmean(dq).round(4).tolist(),
        }
        print(f"{name}: tau {tau:.4f}, p {p:.0f} Pa, width {wd:.3f}; dOLR {fits[name]['dolr_scheme']:+.2f} "
              f"(RRTMG {fits[name]['dolr_rrtmg']:+.2f}), column rms {fits[name]['dolr_column_rms']:.2f}; "
              f"heating rms above {P_TOP:.0f} hPa {np.sqrt((res[sel] ** 2).mean()):.3f} K/day", flush=True)
    # the question 22 term (shortwave placement) on the same columns, for comparison
    q22 = {**sw_kn, "lw_ozone_tau": 0.0438, "ozone_width": 1.0}
    o = []
    lw22, _ = hr.scheme(cols, q22, g, cp, o)
    res22 = bmean(lw22 - base_lw) - qr_b
    fits["q22"] = {"lw_ozone_tau": 0.0438, "lw_ozone_p": float(sw_kn.get("ozone_p", 1000.0)), "lw_ozone_width": 1.0,
                   "dolr_scheme": float(((np.array(o) - base_olr) * w).sum() / w.sum()),
                   "dolr_rrtmg": float((d_olr_r * w).sum() / w.sum()),
                   "dolr_column_rms": float(np.sqrt((((np.array(o) - base_olr - d_olr_r) ** 2) * w).sum() / w.sum())),
                   "dolr_band_residual": [float(((np.array(o) - base_olr - d_olr_r)[s] * w[s]).sum() / w[s].sum())
                                          for s in bands],
                   "heating_rms_by_level": np.sqrt((res22 ** 2).mean(axis=0)).round(4).tolist(),
                   "heating_band_profiles_scheme": bmean(lw22 - base_lw).round(4).tolist()}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summ = {"weights": {"sigma_olr_W_m2": SIG_OLR, "sigma_heating_K_day": SIG_Q, "layers_above_hPa": P_TOP},
            "band_pressure_hPa": pb.round(3).tolist(), "rrtmg_band_profiles": qr_b.round(4).tolist(),
            "bands": [b for b, _, _ in ra.BANDS], "fits": fits}
    (out / "lw_ozone_profile_fit.json").write_text(json.dumps(summ, indent=1))
    gp = (z["p"] * w[:, None]).sum(0) / w.sum() / 100.0
    print("global mean ozone LW heating [K/day]: p | RRTMG | q22 | joint | heating_only")
    gm = lambda x: (x * np.array([w[s].sum() for s in bands])[:, None]).sum(0) / w.sum()  # noqa: E731
    for k in range(len(gp)):
        if gp[k] < 300:
            print(f"| {gp[k]:.1f} | {gm(qr_b)[k]:+.3f} | {gm(np.array(fits['q22']['heating_band_profiles_scheme']))[k]:+.3f} | "
                  f"{gm(np.array(fits['joint']['heating_band_profiles_scheme']))[k]:+.3f} | "
                  f"{gm(np.array(fits['heating_only']['heating_band_profiles_scheme']))[k]:+.3f} |")


def figure(out, png):
    """Global-mean ozone LW heating of RRTMG and of the fitted terms; dOLR residual by band."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    s = json.loads((pathlib.Path(out) / "lw_ozone_profile_fit.json").read_text())
    p = np.array(s["band_pressure_hPa"]).mean(0)
    # band weights: equal-area bands are not equal; use cos-weighted band areas
    edges = [(-90, -65), (-65, -40), (-40, -20), (-20, 20), (20, 40), (40, 65), (65, 90)]
    aw = np.array([np.sin(np.radians(b)) - np.sin(np.radians(a)) for a, b in edges])
    gm = lambda x: (np.array(x) * aw[:, None]).sum(0) / aw.sum()  # noqa: E731
    fig, ax = plt.subplots(1, 2, figsize=(13, 6))
    ax[0].plot(gm(s["rrtmg_band_profiles"]), p, "k-o", lw=2, label="RRTMG ozone LW")
    for k, c in [("q22", "C0"), ("joint", "C3"), ("olr_only", "C2"), ("heating_only", "C1")]:
        f = s["fits"][k]
        ax[0].plot(gm(f["heating_band_profiles_scheme"]), p, c + "-", label=f"{k}: τ {f['lw_ozone_tau']:.4f}, "
                   f"p {f['lw_ozone_p'] / 100:.1f} hPa, w {f['lw_ozone_width']:.2f}")
    ax[0].axvline(0, color="k", lw=0.6)
    ax[0].set_yscale("log")
    ax[0].set_ylim(300, 2)
    ax[0].set_yticks([300, 200, 100, 50, 30, 20, 10, 5, 2])
    ax[0].set_yticklabels(["300", "200", "100", "50", "30", "20", "10", "5", "2"])
    ax[0].set_xlim(-0.6, 0.8)
    ax[0].set_xlabel("K/day")
    ax[0].set_ylabel("p [hPa]")
    ax[0].set_title("Global-mean longwave heating by ozone")
    ax[0].legend(fontsize=8)
    x = np.arange(len(s["bands"]))
    for n, (k, c) in enumerate([("q22", "C0"), ("joint", "C3"), ("olr_only", "C2"), ("heating_only", "C1")]):
        ax[1].bar(x + 0.2 * (n - 1.5), s["fits"][k]["dolr_band_residual"], 0.2, color=c, label=k)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_xticks(x)
    ax[1].set_xticklabels(s["bands"])
    ax[1].set_ylabel("ΔOLR scheme − RRTMG [W m⁻²]")
    ax[1].set_title("Ozone OLR effect, residual by band")
    ax[1].legend(fontsize=8)
    fig.suptitle("Longwave ozone term: vertical placement fits on the T21 control's columns (2048, clear sky)")
    fig.tight_layout()
    fig.savefig(png, dpi=100)


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "fig":
        figure(sys.argv[2], sys.argv[3])
    else:
        main()

