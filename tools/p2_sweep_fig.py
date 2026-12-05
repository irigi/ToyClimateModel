"""P2 instellation sweep of 2026-12-05 (out/p5/H/sweep). Sweep figure: annual-mean global T_s (daily diagnostics) and global sea-ice cover at each
year-end output (instantaneous, file name = step, dt 20 min at T21) per member, with the 100 % parent run."""
# .venv/bin/python -I tools/p2_sweep_fig.py docs/figures/P5/instellation_sweep.png
import glob, json, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
Y = 365.25 * 86400
def annual(r):
    d = np.genfromtxt(r + "/diagnostics.csv", delimiter=",", names=True, usecols=(1, 43))
    t, ts = d["time_s"][1:], d["ts"][1:]; y = np.floor((t - 1) / Y).astype(int)
    u = np.unique(y); return u + 1, np.array([ts[y == k].mean() for k in u])
def ice(r):
    m = json.load(open(r + "/meta.json")); lat = np.array(m["grid"]["lat"]); nn = len(m["grid"]["lon"])
    w = np.cos(lat); out = []
    for f in sorted(glob.glob(r + "/fields/sic_*.npy"), key=lambda s: int(s.split("_")[-1][:-4])):
        s = np.load(f).astype(float).reshape(len(lat), nn).mean(1)
        out.append((int(f.split("_")[-1][:-4]) * 1200.0 / Y, (s * w).sum() / w.sum()))
    return np.array(out).T
fig, ax = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
cols = {100: "k", 98: "C0", 96: "C1", 94: "C2", 92: "C3", 90: "C4", 88: "C5"}
runs = {100: "out/p5/F/rerun/slab_t21_400"} | {p: f"out/p5/H/sweep/s{p}" for p in (98, 96, 94, 92, 90, 88)}
for p, r in runs.items():
    yr, ts = annual(r)
    if p == 100: sel = yr >= 30; yr, ts = yr[sel], ts[sel]
    ax[0].plot(yr, ts, "-o", ms=3, color=cols[p], label=f"{p} %")
    if p != 100:
        x, s = ice(r); ax[1].plot(x, s, "-o", ms=3, color=cols[p], label=f"{p} %")
ax[0].set_ylabel("global annual-mean T_s [K]"); ax[0].legend(ncol=4, fontsize=8); ax[0].grid(alpha=.3)
ax[1].set_ylabel("global sea-ice fraction\n(year-end instant)"); ax[1].set_xlabel("model year"); ax[1].grid(alpha=.3)
ax[0].axvline(45, color="grey", ls=":"); ax[1].axvline(45, color="grey", ls=":")
fig.suptitle("P2 instellation sweep, T21 slab 50 m, frozen P5 defaults; members from the 100 % state at year 45")
fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110)
