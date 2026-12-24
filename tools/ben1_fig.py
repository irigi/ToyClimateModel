"""THAI Ben 1: T_s (Turbet et al. 2022, Table 4 and the values printed in their Fig. 8) and the downward longwave at the ground.
    .venv/bin/python tools/ben1_fig.py RUN THAI_DIR OUT.png [REF_DAY REF_NIGHT]   (line-by-line flux of our own columns)"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ben1_budget import load_ours, load_thai, rows
run, thai, out = sys.argv[1:4]
ref = list(map(float, sys.argv[4:6]))
us = rows(*load_ours(run))
printed = {"ExoCAM": (220, 260, 184), "LMD-G": (217, 262, 175), "ROCKE-3D": (216, 265, 166), "UM": (213, 260, 166)}
files = {n: rows(*load_thai(thai, m)) for n, m in (("ExoCAM", "ExoCAM"), ("LMD-G", "LMDG"), ("ROCKE-3D", "ROCKE3D"))}
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
mk = dict(zip(printed, "o^sD"))
for i, p in enumerate(("globe", "day", "night")):
    for n, v in printed.items():
        ax[0].plot(v[i], 2 - i, mk[n], color="#6b6a64", ms=8, mfc="white", label=n if i == 0 else None)
    ax[0].plot(us[p]["ts"], 2 - i, "o", color="#d95926", ms=10, label="ours" if i == 0 else None)
    ax[0].annotate("%.1f" % us[p]["ts"], (us[p]["ts"], 2 - i), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9)
ax[0].plot([209.5, 223.5], [1.82] * 2, color="#6b6a64", lw=2, label="range allowed by the criterion")
ax[0].set(yticks=[2, 1, 0], yticklabels=["globe", "day half", "night half"], ylim=(-0.5, 2.5), xlabel="mean surface temperature [K]", title="Surface temperature: the day agrees, the night does not")
for i, p in enumerate(("day", "night")):
    for n, r in files.items():
        ax[1].plot(r[p]["lwd"], 1 - i, mk[n], color="#6b6a64", ms=8, mfc="white")
    ax[1].plot(us[p]["lwd"], 1 - i, "o", color="#d95926", ms=10)
    ax[1].annotate("ours %.0f" % us[p]["lwd"], (us[p]["lwd"], 1 - i), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9)
    if ref:
        ax[1].plot(ref[i], 1 - i, "D", color="#2a78d6", ms=9, label="our own air, line-by-line absorption" if i == 0 else None)
        ax[1].annotate("%.0f" % ref[i], (ref[i], 1 - i), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9)
ax[1].set(yticks=[1, 0], yticklabels=["day half", "night half"], ylim=(-0.5, 1.5), xlim=(20, 115), xlabel="longwave from the air to the ground [W m$^{-2}$]", title="Longwave reaching the ground")
for a in ax:
    a.grid(axis="x", color="#e4e3de", lw=0.8)
    a.set_axisbelow(True)
    for s in ("top", "right", "left"):
        a.spines[s].set_visible(False)
h, l = ax[0].get_legend_handles_labels()
h2, l2 = ax[1].get_legend_handles_labels()
fig.legend(h + h2, l + l2, ncol=4, loc="lower center", frameon=False, fontsize=9)
fig.tight_layout(rect=(0, 0.12, 1, 1))
fig.savefig(out, dpi=130)
