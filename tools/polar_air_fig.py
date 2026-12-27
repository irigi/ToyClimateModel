#!/usr/bin/env python3
"""Figure of docs/plans/investigation-polar-air.md, step 3: heating of the air poleward of 80 degrees.
  tools/polar_air_fig.py FAST SLOW RUN_3BAR RUN_1BAR OUT.png      (run folders of polar_air_budget.py)"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import polar_air_budget as pab  # noqa: E402

S = [("eddy", "eddies", "#2a78d6", "-"), ("mmc", "zonal-mean flow", "#1baf7a", "--"), ("bl", "boundary layer", "#eda100", "-"),
     ("lw", "longwave", "#4a3aa7", "-"), ("latent", "convection + condensation", "#e34948", ":"), ("num", "numerics", "#898781", ":")]
fast, slow, p3, p1 = (pab.Run(x) for x in sys.argv[1:5])
ring = pab.RINGS[0]
for r in (fast, slow, p3, p1):
    for m in [r.all] + r.parts:
        m.r["latent"] = m.r["conv"] + m.r["cond"]
fig, ax = plt.subplots(1, 3, figsize=(15, 5.6), width_ratios=[1, 1, 1.35])
for a, r, name in ((ax[0], fast, "Item 1, fast"), (ax[1], slow, "Item 1, slow")):
    m = r.all
    for k, lab, c, ls in S:
        a.plot(m.ring(m.r[k], *ring[1:]), m.sig, ls, color=c, lw=2, label=lab)
    a.axvline(0, color="#c3c2b7", lw=1, zorder=0)
    a.set(ylim=(1, 0.2), xlim=(-4.2, 4.2), xlabel="K per day", title=f"{name}: heating by level")
ax[0].set_ylabel("σ")
lays = pab.LAYERS[1:5]
for i, (k, lab, c, _) in enumerate(S):
    d, e = [], []
    for lay in lays:
        (v, s), (v0, s0) = (r.stat(lambda m: m.layer(k, ring, lay)) for r in (p3, p1))
        d.append(v - v0)
        e.append(2.8 * np.hypot(s, s0))
    y = np.arange(4) + (i - 2.5) * 0.14
    ax[2].barh(y, d, 0.12, xerr=e, color=c, error_kw=dict(ecolor="#3d3d3a", lw=1))
ax[2].axvline(0, color="#c3c2b7", lw=1, zorder=0)
ax[2].set(yticks=range(4), yticklabels=["σ " + x[0] for x in lays], xlabel="W m⁻²; whiskers 2.8 se",
          title="Item 9: 3 bar minus 1 bar, by layer")
ax[2].invert_yaxis()
for a in ax:
    a.grid(axis="x", color="#e1e0d9", lw=0.6)
    a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
h, lab = ax[0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper center", ncol=6, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(sys.argv[5], dpi=120)
