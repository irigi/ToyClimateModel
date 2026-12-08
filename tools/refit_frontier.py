"""Figure of the longwave refit frontier (owner decision of 2026-12-07, step 2): residual rms of the
P3 fit and of the refits with the mean 1-bar term at several scales, read from their calibration.md.

    .rrtmg/bin/python -I tools/refit_frontier.py . docs/figures/lwo3/refit_frontier.png
"""
import json, re, sys, pathlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
root = pathlib.Path(sys.argv[1])
def parse(md):
    t = md.read_text()
    row = lambda p: [float(x) for x in re.search(rf"\| {p} bar \(fitted\) \| 126 \| ([^|]+)\| ([^|]+)\| ([^|]+)\| ([^|]+)\|", t).groups()]
    m = re.search(r"mean OLR residual[^|]*\| ([-+0-9.]+)", t)
    sl = float(re.search(r"dOLR/dT_s[^|]*\| ([0-9.]+)", t).group(1))
    co = float(re.search(r"ΔOLR 400 → 800[^|]*\| ([0-9.]+)", t).group(1))
    return {"0.3": row("0.3"), "0.5": row("0.5"), "1.0": row("1.0"), "mean": float(m.group(1)) if m else None, "slope": sl, "co2": co}
runs = {"P3 (recorded)": root / "docs/radiation/calibration.md"}
for s in ["1.0", "0.5", "025", "0.1"]:
    runs[f"scale {s.replace('025', '0.25')}"] = root / f"out/lwo3/cal_m{s}/calibration.md"
d = {k: parse(v) for k, v in runs.items()}
d["P3 (recorded)"]["mean"] = -4.37
out = {k: v for k, v in d.items()}
(root / "out/lwo3/frontier.json").write_text(json.dumps(out, indent=1))
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
xs = [d[k]["mean"] for k in d]
for p, c in [("0.3", "C0"), ("0.5", "C1"), ("1.0", "C2")]:
    ax[0].plot(xs, [d[k][p][1] for k in d], "o-", color=c, label=f"OLR rms, {p} bar")
    ax[1].plot(xs, [d[k][p][3] for k in d], "o-", color=c, label=f"LW↓ rms, {p} bar")
for a, p in zip(ax, [1, 3]):
    for k in d:
        a.annotate(k, (d[k]["mean"], d[k]["0.5"][p]), fontsize=7, rotation=30)
    a.axvspan(-1, 1, color="0.9")
    a.set_xlabel("mean OLR residual at 1 bar, 270–300 K [W m⁻²] (target ±1, grey)")
    a.set_ylabel("W m⁻²"); a.grid(alpha=0.3); a.legend(fontsize=8)
ax[0].set_title("OLR residual rms against RRTMG (no ozone)")
ax[1].set_title("Surface LW↓ residual rms against RRTMG (no ozone)")
fig.suptitle("Longwave refit frontier: P3 weights + mean 1-bar term at scale 1.0 → 0.1 W m⁻²")
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=110)
for k in d: print(k, d[k])
