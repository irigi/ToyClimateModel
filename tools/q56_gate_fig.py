"""Question 56, gate run of x81: zonal means of rain, SW and LW cloud radiative effect and cloud cover against the
references (GPCP rain, CERES EBAF Ed4.1 CRE and cover, `reference/derived/t42/`), beside path N (the present
default's gate). Annual means of the online climatology (years 2-6).

    .venv/bin/python -I tools/q56_gate_fig.py NAME=RUN ... --png docs/figures/q56/gate_zonal.png
"""
import argparse
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAY = 86400.0


def zonal(run):
    m = json.loads((run / "meta.json").read_text())
    mu = np.asarray(m["grid"]["mu"], float)
    nlat, nlon = len(mu), 2 * len(mu)
    c = run / "climatology"
    f = lambda n: np.load(c / f"mean_{n}.npy").astype(float).reshape(nlat, nlon).mean(axis=1)  # noqa: E731
    return np.degrees(np.arcsin(mu)), np.asarray(m["grid"]["weights"], float), {"P": f("precip") * DAY, "SW": f("asr") - f("asr_cs"),
                                       "LW": f("olr_cs") - f("olr"), "clt": f("clt")}, m["truncation"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", metavar="NAME=RUN")
    ap.add_argument("--png", type=pathlib.Path, required=True)
    a = ap.parse_args()
    runs = [(n, ROOT / p) for n, p in (x.split("=", 1) for x in a.runs)]
    lat, w, _, tr = zonal(runs[0][1])
    ref = ROOT / f"reference/derived/t{tr}"
    r = lambda n: np.load(ref / f"{n}.npy").astype(float).mean(axis=0).mean(axis=-1)  # noqa: E731
    obs = {"P": r("pr"), "SW": r("cre_sw_ceres"), "LW": r("cre_lw_ceres"), "clt": r("clt_ceres")}
    lab = {"P": ("precipitation [mm/day]", "GPCP"), "SW": ("SW cloud radiative effect [W m⁻²]", "CERES EBAF"),
           "LW": ("LW cloud radiative effect [W m⁻²]", "CERES EBAF"), "clt": ("total cloud cover", "CERES EBAF")}
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True)
    gm = lambda z: float((z * w).sum() / w.sum())  # noqa: E731
    for k, axi in zip(("P", "SW", "LW", "clt"), ax.flat):
        axi.plot(lat, obs[k], color="k", lw=2, label=f"{lab[k][1]} ({gm(obs[k]):.2f})")
        for (n, p), col in zip(runs, ("C0", "C3", "C2", "C1")):
            z = zonal(p)[2][k]
            axi.plot(lat, z, color=col, lw=1.5, label=f"{n} ({gm(z):.2f})")
        axi.set_ylabel(lab[k][0])
        axi.grid(alpha=0.3)
        axi.legend(fontsize=8, title="global mean in brackets", title_fontsize=8)
    for axi in ax[1]:
        axi.set_xlabel("latitude [°]")
        axi.set_xlim(-90, 90)
    fig.suptitle("Earth AMIP T42, years 2–6: zonal annual means against the references")
    fig.tight_layout()
    a.png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.png, dpi=110)
    print(a.png)


if __name__ == "__main__":
    main()
