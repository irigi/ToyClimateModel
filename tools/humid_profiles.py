"""Profiles of the humidity bias of several runs (owner decision of 2026-12-08, step 2d), from the
JSON of tools/humidity_bias.py: q / ERA5 − 1 by level in four latitude bands, and the RH under the
IFS mixed-phase rule (ERA5's definition) against ERA5.

    .venv/bin/python -I tools/humid_profiles.py NAME=out/humid/rh/<run>/humidity_bias.json ... --fig <png>
"""

import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BANDS = ["global", "20S-20N", "40-65N", "65-90N"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--fig", required=True)
    a = ap.parse_args()
    runs = [(r.split("=", 1)[0], json.load(open(r.split("=", 1)[1]))) for r in a.runs]
    fig, ax = plt.subplots(1, len(BANDS) + 1, figsize=(19, 6), sharey=True)
    for name, d in runs:
        for x, b in zip(ax, BANDS):
            rows = d["by"][f"ann/all/{b}"]
            x.plot([100 * r["q_era5"] for r in rows], [r["p"] for r in rows], marker="o", ms=3, label=name)
        rows = d["by"]["ann/all/global"]
        ax[-1].plot([100 * r["rh_mixed"] for r in rows], [r["p"] for r in rows], marker="o", ms=3, label=name)
    rows = runs[0][1]["by"]["ann/all/global"]
    ax[-1].plot([100 * r["rh_era5"] for r in rows], [r["p"] for r in rows], "k--", lw=2, label="ERA5")
    for x, b in zip(ax, BANDS):
        x.axvline(0, color="k", lw=0.8)
        x.set_title(f"q / ERA5 − 1, {b}")
        x.set_xlabel("%")
        x.set_xlim(-60, 300)
    ax[-1].set_title("RH (IFS mixed rule), global")
    ax[-1].set_xlabel("%")
    ax[-1].set_xlim(0, 150)
    ax[0].set_ylim(1000, 50)
    ax[0].set_yscale("log")
    ax[0].set_yticks([1000, 850, 700, 500, 300, 200, 100, 50])
    ax[0].set_yticklabels(["1000", "850", "700", "500", "300", "200", "100", "50"])
    ax[0].set_ylabel("p [hPa]")
    ax[-1].legend(fontsize=8)
    fig.suptitle("Annual-mean humidity bias against ERA5 1990–2019, T21 record runs, years 2–3")
    fig.tight_layout()
    fig.savefig(a.fig, dpi=100)


if __name__ == "__main__":
    main()
