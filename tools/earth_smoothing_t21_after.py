"""Added after the reading (docs/plans/earth-smoothing-t21.md, section 6): the raw numbers behind the error rows. No words."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import earth_smoothing_t21 as t  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MM = 86400 * t.YEAR / t.LV
lim = json.loads((ROOT / "docs/plans/earth-smoothing-t21-limits.json").read_text())
Y = {a: [t.load(ROOT / f"out/smooth-t21/{a}/y{k:02d}") for k in range(3, 13)] for a in ("2p4h", "12h")}
R, ok = t.REF, t.REF["ok"]
oro = np.minimum(R["le"].mean(0), R["p"].mean(0))
north = (t.LAT > 0)[:, None]
for a, ys in Y.items():
    m = {k: np.mean([y[k] for y in ys], 0) for k in ("precip", "lhf", "tas", "orog")}
    d = m["tas"] + 0.0065 * (m["orog"] - R["orog"]) - R["tas"]
    s = {n: np.where(north, d[t.pr.SEASONS[n]].mean(0), d[t.pr.SEASONS["DJF" if n == "JJA" else "JJA"]].mean(0)) for n in ("JJA", "DJF")}
    print(f"{a}: land rain {t.mean(m['precip'].mean(0) * t.LV, ok) * MM:.0f} mm/yr (reference {t.mean(R['pr'].mean(0), ok) * MM:.0f}); latent heat {t.mean(m['lhf'].mean(0), ok):.1f} ({t.mean(oro, ok):.1f}); "
          f"2 m T error of land: year {t.mean(d.mean(0), ok):+.2f}, summer {t.mean(s['JJA'], ok):+.2f}, winter {t.mean(s['DJF'], ok):+.2f} K; net top {np.mean([y['numbers'][0] for y in ys]):+.2f} ({R['top']:+.2f})")
print("rain of the regions, model/reference, 2.4 h -> 12 h; and T error of the year, K")
for n, k in R["box"].items():
    q = [np.mean([y["precip"] for y in ys], 0).mean(0) * t.LV for ys in Y.values()]
    e = [(np.mean([y["tas"] for y in ys], 0) + 0.0065 * (ys[0]["orog"] - R["orog"]) - R["tas"]).mean(0) for ys in Y.values()]
    print(f"  {n:22s} {t.mean(q[0], k) / t.mean(R['pr'].mean(0), k):.2f} -> {t.mean(q[1], k) / t.mean(R['pr'].mean(0), k):.2f}   {t.mean(e[0], k):+.1f} -> {t.mean(e[1], k):+.1f}")
for part, i in (("years 3-7", slice(0, 5)), ("years 8-12", slice(5, 10))):
    a, b = (t.scores(ys[i]) for ys in Y.values())
    print(part, "; ".join(f"{k} {b[k] - a[k]:+.3f}" for k in ("LE excess", "rain land", "rain regions", "rain driest", "T months")))
print("made energy by year:", {a: [round(float(y["numbers"][2]), 4) for y in ys] for a, ys in Y.items()})
