#!/usr/bin/env python3
"""P5 step 1a (owner decision of 2026-12-03): where is the peak wind behind the spectral
Courant number.

    .venv/bin/python -I tools/p5_wind.py RUN_DIR [--gate GATE_DIR] [--png fig] [--json f]

RUN_DIR holds daily 3-D u (the gate continued from its final restart); for each snapshot the
maximum |u| with its level, latitude, longitude and day of year. The spectral Courant number
is max|u|·dt·sqrt(M(M+1))/a. GATE_DIR (optional) gives the per-row max_u of the gate's
diagnostics.csv for the frequency above 0.8.
"""
import argparse
import json
import pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent


def courant(u, dt, M, a):
    return u * dt * np.sqrt(M * (M + 1)) / a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--gate")
    ap.add_argument("--png")
    ap.add_argument("--json")
    a = ap.parse_args()
    d = ROOT / a.run
    meta = json.loads((d / "meta.json").read_text())
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    lon = np.degrees(np.asarray(meta["grid"]["lon"]))
    sig = np.asarray(meta["sigma"])
    cfg = meta["config"]
    dt = float(str(cfg["dt"]).replace("min", "")) * 60 if "min" in str(cfg["dt"]) else float(cfg["dt"])
    M = int(meta["truncation"]) if isinstance(meta["truncation"], (int, float)) else 42
    R = float(meta["planet"]["radius"])
    year = meta["calendar"]["year"]
    files = sorted((d / "fields").glob("u_*.npy"), key=lambda p: int(p.stem.split("_")[1]))
    step_s = None
    rows = []
    zmax_lev = []   # per snapshot: max |u| per level
    for f in files:
        u = np.load(f)  # (lev, lat, lon)
        au = np.abs(u)
        k, j, i = np.unravel_index(np.argmax(au), au.shape)
        step = int(f.stem.split("_")[1])
        rows.append((step, float(au[k, j, i]), int(k), float(lat[j]), float(lon[i]),
                     float(u[k, j, i])))
        zmax_lev.append(au.reshape(au.shape[0], -1).max(axis=1))
    zmax_lev = np.array(zmax_lev)
    steps = np.array([r[0] for r in rows])
    # time from the diagnostics: step -> time_s
    import csv
    diag = list(csv.DictReader(open(d / "diagnostics.csv")))
    st2t = {int(r["step"]): float(r["time_s"]) for r in diag}
    t = np.array([st2t.get(s, np.nan) for s in steps])
    if np.isnan(t).any():
        dts = float(diag[1]["time_s"]) - float(diag[0]["time_s"])
        ds = int(diag[1]["step"]) - int(diag[0]["step"])
        t = steps * dts / ds
    doy = (t % year) / 86400.0
    month = np.minimum((doy / (year / 86400 / 12)).astype(int), 11)
    umax = np.array([r[1] for r in rows])
    lev = np.array([r[2] for r in rows])
    la = np.array([r[3] for r in rows])
    C = courant(umax, dt, M, R)
    out = {"dt": dt, "M": M, "a": R, "n": len(rows),
           "u08": 0.8 * R / (dt * np.sqrt(M * (M + 1))),
           "max": {"u": float(umax.max()), "C": float(C.max()),
                   "sigma": float(sig[lev[umax.argmax()]]), "lat": float(la[umax.argmax()]),
                   "lon": rows[umax.argmax()][4], "doy": float(doy[umax.argmax()]),
                   "signed_u": rows[umax.argmax()][5]},
           "frac_above_08": float((C > 0.8).mean()),
           "level_of_max_counts": {f"{sig[k]:.4f}": int((lev == k).sum())
                                   for k in np.unique(lev)},
           "level_of_max_when_above_08": {f"{sig[k]:.4f}": int(((lev == k) & (C > 0.8)).sum())
                                          for k in np.unique(lev)},
           "lat_of_max_when_above_08": sorted({f"{x:.1f}" for x in la[C > 0.8]}),
           "top_level_max": float(zmax_lev[:, 0].max()),
           "top_level_frac_above_150": float((zmax_lev[:, 0] > 150).mean()),
           "per_level_max": {f"{sig[k]:.4f}": float(zmax_lev[:, k].max())
                             for k in range(len(sig))},
           "per_month": {}}
    names = meta["calendar"]["months"]
    for m in range(12):
        s = month == m
        if s.any():
            out["per_month"][names[m]] = {
                "n": int(s.sum()), "umax": float(umax[s].max()),
                "frac_C_above_08": float((C[s] > 0.8).mean()),
                "top_level_max": float(zmax_lev[s, 0].max()),
                "lat_of_max": float(la[s][umax[s].argmax()]),
                "sigma_of_max": float(sig[lev[s][umax[s].argmax()]])}
    if a.gate:
        g = list(csv.DictReader(open(ROOT / a.gate / "diagnostics.csv")))
        mu = np.array([float(r["max_u"]) for r in g])
        Cg = courant(mu, dt, M, R)
        out["gate_rows"] = {"n": len(g), "max_u": float(mu.max()), "C": float(Cg.max()),
                            "frac_above_08": float((Cg > 0.8).mean())}
    print(json.dumps(out, indent=1))
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
        ax = axs[0]
        for k, c in ((0, "tab:red"), (1, "tab:orange"), (2, "tab:green"), (6, "tab:blue"),
                     (12, "tab:purple")):
            ax.plot(doy, zmax_lev[:, k], ".", ms=3, c=c, label=f"σ {sig[k]:.4f}")
        ax.axhline(out["u08"], c="k", ls="--", label=f"Courant 0.8 ({out['u08']:.0f} m/s)")
        ax.axhline(150, c="0.5", ls=":", label="§9.8 sponge trigger 150 m/s")
        ax.set_xlabel("day of year")
        ax.set_ylabel("max |u| on the level [m/s]")
        ax.legend(fontsize=7)
        ax.set_title("daily max |u| per level (gate continued, 1 year)")
        ax = axs[1]
        ax.semilogy(zmax_lev.max(axis=0), sig, "o-", label="year max")
        ax.semilogy(np.median(zmax_lev, axis=0), sig, "s-", label="median of daily max")
        ax.invert_yaxis()
        ax.axvline(out["u08"], c="k", ls="--")
        ax.axvline(150, c="0.5", ls=":")
        ax.set_xlabel("max |u| [m/s]")
        ax.set_ylabel("σ")
        ax.legend(fontsize=7)
        ax.set_title("profile of the max |u|")
        ax = axs[2]
        sc = ax.scatter(doy, la, c=umax, s=8, cmap="viridis")
        ax.scatter(doy[C > 0.8], la[C > 0.8], s=30, facecolors="none", edgecolors="r",
                   label="Courant > 0.8")
        plt.colorbar(sc, ax=ax, label="max |u| [m/s]")
        ax.set_xlabel("day of year")
        ax.set_ylabel("latitude of the max")
        ax.legend(fontsize=7)
        ax.set_title("where the daily max is")
        fig.tight_layout()
        fig.savefig(ROOT / a.png, dpi=110)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
