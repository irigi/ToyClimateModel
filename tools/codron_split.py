#!/usr/bin/env python3
"""Why the Codron (2012) heat-transport peak is missed: stress, temperature contrast or scheme
(question 31, step 4).

    cargo build --release -p toyclim-core --example ekman_offline
    python tools/codron_split.py RUN --form source|surface [--json out.json] [--fig out.png]

RUN: an Ekman run of cases/bench/codron2012. The paper's SST and transports are the vector curves of
its Figs. 3-4 (docs/papers/codron2012_figs.json). **The paper does not give its wind stress**: the
stress used for it here is INFERRED, the one that gives its Ekman curve from its SST with the scheme
(inverse of eqs. 3-6 at its 3.75° interfaces, zonal and annual means, ε, α of the paper, T₀ 271.35 K,
c_w 4000, meridional stress neglected). So "paper stress, paper SST" returns the paper's curve by
construction up to the grid change; it tests nothing. What is measured: our stress, our SST, and how
much of our own transport the zonal annual means explain.

Offline states on the run's grid, each through the model's own code (examples/ekman_offline.rs):
ours / ours, ours / paper SST, inferred / our SST, inferred / paper SST.
Split at the Ekman peak: F = c_w M ΔT L, ΔT = T_from − α T_into − (1 − α) T₀ ("source"), so
ln(F/F_p) = ln(M/M_p) + ln(ΔT/ΔT_p) + rest (zonal and seasonal covariance in our run, grid).
"""
import argparse
import json
import pathlib
import subprocess
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = ROOT / "target/release/examples/ekman_offline"
A, OMEGA = 6.37122e6, 7.292e-5
EPS, ALPHA, T0, CW = 1e-5, 2.0 / 3.0, 271.35, 4000.0


def cor(lat):
    return 2 * OMEGA * np.sin(np.radians(lat))


def dt_eff(t_north, t_south, northward, form):
    frm = np.where(northward, t_south, t_north)
    into = np.where(northward, t_north, t_south)
    return frm - ALPHA * (into if form == "source" else frm) - (1 - ALPHA) * T0


def paper(form):
    c = json.loads((ROOT / "docs/papers/codron2012_figs.json").read_text())["curves"]
    curve = lambda k, x: np.interp(x, c[k]["lat"][::-1], c[k]["value"][::-1])
    cells = np.arange(-90, 90.1, 3.75)
    e = 0.5 * (cells[1:] + cells[:-1])
    t = curve("sst_ekman", cells) + 273.15
    fe, ft = curve("oht_mid_black", e), curve("oht_mid_red", e)
    dt = dt_eff(t[1:], t[:-1], fe > 0, form)
    width = 2 * np.pi * A * np.cos(np.radians(e))
    m = np.where(np.abs(fe) > 0.02, fe * 1e15 / (CW * width * dt), 0.0)
    tau = -m * (EPS**2 + cor(e) ** 2) / cor(e)
    return dict(cells=cells, t=t, edge=e, ekman=fe, total=ft, dt=dt, m=m, tau=tau)


def offline(tx, ty, t, w, form, work):
    n = len(w)
    for name, x in (("t", t), ("taux", tx), ("tauy", ty)):
        np.save(work / f"{name}.npy", np.repeat(np.asarray(x, float)[:, None], 2 * n, axis=1).copy(order="C"))
    subprocess.run([BIN, work, form], check=True)
    row = lambda k: np.load(work / f"{k}.npy").mean(axis=1) * 2 * np.pi * A * A * w
    north = lambda h: -np.cumsum(h[::-1])[::-1][1:] / 1e15
    return north(row("ekman")), north(row("diffusion"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--form", required=True, choices=["source", "surface"])
    ap.add_argument("--json")
    ap.add_argument("--fig")
    a = ap.parse_args()
    run, work = pathlib.Path(a.run), pathlib.Path(tempfile.mkdtemp())
    meta, c = json.loads((run / "meta.json").read_text()), run / "climatology"
    s = meta["config"]["surface"]
    if (got := s.get("ocean_ekman_return")) is None:
        print(f"note: {run} (build {meta.get('git_hash')}) does not record its return flow; --form {a.form} is taken on trust")
    elif got != a.form:
        raise SystemExit(f"run was made with ekman_return = {got}")
    lat = np.degrees(np.asarray(meta["grid"]["lat"], float))
    w = np.polynomial.legendre.leggauss(len(lat))[1]
    edge = np.degrees(np.arcsin(np.clip(1 - np.cumsum(w)[:-1], -1, 1)))
    ld = lambda n: np.load(c / f"mean_{n}.npy").astype(float).mean(axis=1)
    h = 1000.0 * s["mixed_layer_depth"]
    mx, my, t = ld("uo") * h, ld("vo") * h, ld("tos")
    tx, ty = EPS * mx - cor(lat) * my, EPS * my + cor(lat) * mx
    north = lambda x: -np.cumsum((x * 2 * np.pi * A * A * w)[::-1])[::-1][1:] / 1e15
    fe, fd = north(ld("ocean_ekman_heat")), north(ld("ocean_diff_heat"))
    p = paper(a.form)
    tp = np.interp(lat, p["cells"], p["t"])
    txp = np.interp(lat, p["edge"], p["tau"])
    res = {"run": str(run), "form": a.form, "offline": {}, "split": {}}
    pk = {}
    for hs, g in (("N", 1), ("S", -1)):
        k = np.argmax(np.where(g * edge > 8, g * fe, -9))
        kp = np.argmax(np.where(g * p["edge"] > 8, g * p["ekman"], -9))
        pk[hs] = k
        m = 0.5 * (my[k] + my[k + 1])
        d = float(dt_eff(t[k], t[k + 1], m > 0, a.form))
        mp, dp, fp = p["m"][kp], p["dt"][kp], p["ekman"][kp]
        tl = lambda la: float(np.interp(la, lat[::-1], tx[::-1]))
        lg = {"mass transport": np.log(m / mp), "temperature contrast": np.log(d / dp)}
        lg["rest"] = np.log(fe[k] / fp) - sum(lg.values())
        tot = np.log(fe[k] / fp)
        res["split"][hs] = dict(
            lat=float(edge[k]), ekman=float(fe[k]), total=float((fe + fd)[k]), mass=float(m), dT=d, taux=tl(edge[k]),
            paper=dict(lat=float(p["edge"][kp]), ekman=float(fp), total=float(p["total"][kp]), mass_inferred=float(mp),
                       dT=float(dp), taux_inferred=float(p["tau"][kp])),
            log_share={q: float(v / tot) for q, v in lg.items()}, factor={q: float(np.exp(v)) for q, v in lg.items()})
        r = res["split"][hs]
        print(f"{hs} Ekman peak: ours {fe[k]:+.2f} PW at {edge[k]:.1f}, paper {fp:+.2f} at {p['edge'][kp]:.1f} (x{fe[k] / fp:.2f})")
        print(f"   M {m:+.0f} / inferred {mp:+.0f} kg m-1 s-1 (x{m / mp:.2f}); dT {d:.1f} / {dp:.1f} K (x{d / dp:.2f}); "
              f"rest x{r['factor']['rest']:.2f}; tau_x there {r['taux']:+.4f} / inferred {p['tau'][kp]:+.4f} N m-2")
        print("   share of the Ekman shortfall: " + ", ".join(f"{q} {100 * v:.0f} %" for q, v in r["log_share"].items()))
    for hs, g in (("N", 1), ("S", -1)):
        q = (g * p["edge"] > 8) & (g * p["edge"] < 35)
        k = np.argmin(np.where(q, p["tau"], 9))
        res.setdefault("tau_min_inferred", {})[hs] = (float(p["tau"][k]), float(p["edge"][k]))
        j = np.argmin(np.where((g * lat > 8) & (g * lat < 35), tx, 9))
        res.setdefault("tau_min_ours", {})[hs] = (float(tx[j]), float(lat[j]))
    print("trade maximum: ours", res["tau_min_ours"], "inferred", res["tau_min_inferred"])
    print("offline through the model's code, zonal annual means; Ekman / total peak N, S [PW]:")
    print(f"   run itself                  N {fe[pk['N']]:+.2f} / {(fe + fd)[edge > 8].max():+.2f}   S {fe[pk['S']]:+.2f} / {(fe + fd)[edge < -8].min():+.2f}")
    curves = {}
    for n, (x, y, tt) in {"our stress, our SST": (tx, ty, t), "our stress, paper SST": (tx, ty, tp),
                          "inferred stress, our SST": (txp, 0 * txp, t), "inferred stress, paper SST": (txp, 0 * txp, tp)}.items():
        e, d = offline(x, y, tt, w, a.form, work)
        nh, sh = edge > 8, edge < -8
        v = dict(ekman=(float(e[nh].max()), float(e[sh].min())), total=(float((e + d)[nh].max()), float((e + d)[sh].min())),
                 total_lat=(float(edge[np.argmax(np.where(nh, e + d, -9))]), float(edge[np.argmin(np.where(sh, e + d, 9))])))
        res["offline"][n] = v
        curves[n] = e + d
        print(f"   {n:27s} N {v['ekman'][0]:+.2f} / {v['total'][0]:+.2f} at {v['total_lat'][0]:.1f}   "
              f"S {v['ekman'][1]:+.2f} / {v['total'][1]:+.2f} at {v['total_lat'][1]:.1f}")
    print(f"   paper, Fig. 4               N {p['ekman'].max():+.2f} / {p['total'].max():+.2f}   S {p['ekman'].min():+.2f} / {p['total'].min():+.2f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    if a.fig:
        import sys
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        sys.path.insert(0, str(ROOT / "tools"))
        import era5_stress
        blue, orange, grey = "#2a6fbb", "#d9730d", "0.45"
        fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
        ax[0].plot(lat, tx, color=blue, label="our run (measured)")
        ok = np.abs(p["edge"]) < 50
        ax[0].plot(p["edge"][ok], p["tau"][ok], color=orange, label="inferred for the paper (not published)")
        if (era5_stress.RAW / "samples.npz").exists():
            le, te, _ = era5_stress.profile()
            ax[0].plot(le, te, color=grey, ls=":", label="ERA5, Earth's ocean")
        ax[0].set(title="Zonal wind stress", ylabel="N m⁻²", ylim=(-0.1, 0.2))
        ax[1].plot(lat, t - 273.15, color=blue, label="our run")
        ax[1].plot(p["cells"], p["t"] - 273.15, color=orange, label="paper, Fig. 3")
        ax[1].set(title="Zonal-mean SST", ylabel="°C")
        ax[2].plot(edge, fe + fd, color=blue, label="our run")
        ax[2].plot(p["edge"], p["total"], color=orange, label="paper, Fig. 4")
        ax[2].plot(edge, curves["our stress, paper SST"], color=blue, ls="--", lw=1.2, label="our stress, paper SST (offline)")
        ax[2].plot(edge, curves["inferred stress, our SST"], color=orange, ls="--", lw=1.2, label="inferred stress, our SST (offline)")
        ax[2].set(title="Northward ocean heat transport, total", ylabel="PW")
        for x in ax:
            x.axhline(0, color="0.8", lw=0.6, zorder=0)
            x.set(xlim=(-60, 60), xlabel="latitude [°]", xticks=range(-60, 61, 20))
            x.spines[["top", "right"]].set_visible(False)
            x.legend(fontsize=7.5, frameon=False)
        fig.tight_layout()
        fig.savefig(a.fig, dpi=140)


if __name__ == "__main__":
    main()
