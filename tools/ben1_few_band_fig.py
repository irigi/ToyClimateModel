"""Figure of Ben 1 with the 54-term longwave: python tools/ben1_few_band_fig.py RUN CONTROL R2 THAI_DIR OUT.png"""
import json, pathlib, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ben1_budget import MODELS, load_ours, load_thai, weights

run, control, r2, thai, out = sys.argv[1:]
RUNS = (("today's form (judged run)", control, "#257de0"), ("54 terms", run, "#f47230"), ("R2's constants", r2, "#00b894"))
INK = "#52514e"
plt.rcParams.update({"text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": "#c3c2b7", "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})


def by_angle(lat, lon, sub, ts, edges=np.arange(0, 181, 15)):
    """Area mean of T_s in rings around the point under the star."""
    w, _ = weights(lat, lon, sub)
    a = np.degrees(np.arccos(np.clip(np.cos(np.radians(lat))[:, None] * np.cos(np.radians(lon - sub))[None], -1, 1)))
    return 0.5 * (edges[1:] + edges[:-1]), np.array([np.average(ts[m], weights=w[m]) for m in ((a >= lo) & (a < hi) for lo, hi in zip(edges, edges[1:]))])


f, ax = plt.subplots(1, 3, figsize=(14, 4.4), constrained_layout=True)
ax[0].axhspan(209.5, 223.5, color="#eeede8", lw=0)
ax[0].text(1090, 222.9, "accepted range", ha="right", va="top")
x, ys = None, []
for m in MODELS:
    lat, lon, sub, g = load_thai(thai, m)
    x, y = by_angle(lat, lon, sub, g["ts"])
    ys.append(y)
ax[1].fill_between(x, np.min(ys, 0), np.max(ys, 0), color="#e1e0d9", lw=0, label="published models (5 files)")
for n, r, c in RUNS:
    d = np.genfromtxt(pathlib.Path(r) / "diagnostics.csv", delimiter=",", names=True)
    ax[0].plot(d["time_s"] / 86400, d["ts"], "o-", color=c, lw=2, ms=4, label=n)
    lat, lon, sub, g = load_ours(r)
    ax[1].plot(*by_angle(lat, lon, sub, g["ts"]), color=c, lw=2, label=n)
files = sorted(pathlib.Path(run, "fields").glob("t_[0-9]*.npy"))
day = np.array([int(p.stem.split("_")[1]) / 72 for p in files])
T = np.array([np.load(p).min((1, 2)) for p in files])
s = json.loads(pathlib.Path(run, "meta.json").read_text())["sigma"]
for k, st in ((0, "-"), (1, "--"), (2, ":"), (3, "-.")):
    ax[2].plot(day, T[:, k], st, color="#f47230", lw=2, label="layer at %.0f hPa" % (1000 * s[k]))
ax[2].axhline(150, color=INK, lw=1, label="lower edge of the form's range")
for a in ax[:1]:
    a.axvline(366, color="#c3c2b7", lw=1)
    a.text(376, 283, "mean taken from here", va="top")
ax[0].set(xlabel="day", ylabel="global surface temperature [K]", title="Global surface temperature, every 61 days")
ax[1].set(xlabel="angle from the point under the star [°]", ylabel="surface temperature [K]", xticks=range(0, 181, 30), title="From the day side to the night side, mean of days 366-1098")
ax[2].set(xlabel="day", ylabel="coldest cell [K]", ylim=(130, 210), title="54 terms: coldest cell of the top four layers")
for a in ax:
    a.legend(frameon=False)
f.savefig(out, dpi=110)
