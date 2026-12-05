"""Instellation sweep table (P2 acceptance 6, record): climatology of each member (years 51-60),
global T_s and sea-ice cover, ice edge = most equatorward latitude whose zonal annual-mean
concentration is >= 0.15 (per hemisphere), T_s trend of the last 5 / 10 annual means.
    .venv/bin/python -I tools/p2_sweep_table.py RUN [...]"""
import json, sys, numpy as np
Y = 365.25 * 86400
for r in sys.argv[1:]:
    m = json.load(open(r + "/meta.json")); lat = np.degrees(m["grid"]["lat"]); w = np.cos(np.radians(lat))
    nl, nn = len(lat), len(m["grid"]["lon"])
    g = lambda k: np.load(f"{r}/climatology/mean_{k}.npy").astype(float).reshape(nl, nn)
    ts, sic = g("ts"), g("sic")
    gm = lambda a: float((a.mean(1) * w).sum() / w.sum())
    z = sic.mean(1)
    n = lat[(lat > 0) & (z >= 0.15)]; s = lat[(lat < 0) & (z >= 0.15)]
    d = np.genfromtxt(r + "/diagnostics.csv", delimiter=",", names=True)
    t = d["time_s"]; yrs = np.floor((t[1:] - 1) / Y).astype(int)
    am = np.array([d["ts"][1:][yrs == y].mean() for y in np.unique(yrs)])
    tr = lambda k: np.polyfit(np.arange(k), am[-k:], 1)[0]
    print(f"{r.split('/')[-1]}: T_s {gm(ts):.2f} K, ice {gm(sic):.3f}, edge N "
          f"{(n.min() if n.size else float('nan')):.1f} / S {(-s.max() if s.size else float('nan')):.1f}, "
          f"trend 5 / 10 yr {tr(5):+.3f} / {tr(10):+.3f} K/yr, last annual means "
          f"{' '.join(f'{x:.2f}' for x in am[-5:])}")
