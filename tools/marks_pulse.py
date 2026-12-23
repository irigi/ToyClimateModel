"""Measure the pulsing of the H/L marks on a run's hourly "Now" frames (read only; owner's complaint
of 2026-12-21, docs/progress.md entry of that date).

Usage: python tools/marks_pulse.py <run> <storm points.csv or -> <weather psl file index> [days]

Re-implements the centre search of toyclim-core atlas/flow.rs `pressure` (strict max/min
within 1500 km (>= 1.6 grid spacings), >= 1 hPa from the neighbourhood mean, not over
orography > 1000 m, not poleward of 75 deg) on the hourly psl of the weather stream, and the
storm replacement of toyclim-godot play.rs `add_storms` (model L within r0 of a drawn storm
removed, the storm's L added).
"""
import ast
import csv
import json
import sys
import numpy as np

RUN = sys.argv[1]
PTS = sys.argv[2]  # tools/storm_stats.py listing (points.csv), or "-" for none
R = 6371220.0

meta = json.load(open(f"{RUN}/meta.json"))
g = meta["grid"]
g = ast.literal_eval(g) if isinstance(g, str) else g
lat = np.array(g["lat"])
lon = np.array(g["lon"])
nlat, nlon = len(lat), len(lon)
import glob  # noqa: E402
orog = np.load(sorted(glob.glob(f"{RUN}/fields/orog_*.npy"))[0]).reshape(-1)
LA, LO = np.meshgrid(lat, lon, indexing="ij")
xyz = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1).reshape(-1, 3)

maxang = max(1.5e6 / R, 1.6 * np.pi / nlat)
cosmax = np.cos(maxang)
dj = max(int(np.ceil(maxang / (np.pi / nlat))), 1)
cells, nbrs = [], []
for j in range(nlat):
    if abs(lat[j]) > np.radians(75):
        continue
    rows = np.arange(max(j - dj, 0), min(j + dj + 1, nlat))
    cand = (rows[:, None] * nlon + np.arange(nlon)[None, :]).reshape(-1)
    for k in range(nlon):
        i = j * nlon + k
        if orog[i] > 1000.0:
            continue
        c = cand[(xyz[cand] @ xyz[i] >= cosmax) & (cand != i)]
        cells.append(i)
        nbrs.append(c)
L = max(len(c) for c in nbrs)
NB = np.zeros((len(cells), L), int)
M = np.zeros((len(cells), L), bool)
for a, c in enumerate(nbrs):
    NB[a, : len(c)] = c
    M[a, : len(c)] = True
cells = np.array(cells)
cnt = M.sum(1)


def centres(p):
    """p: hPa, flat (nlat*nlon). Returns list of (lat, lon, hpa, kind) kind 1 high 0 low."""
    x = p[cells][:, None]
    y = p[NB]
    is_max = np.all((x > y) | ~M, 1)
    is_min = np.all((x < y) | ~M, 1)
    mean = np.where(M, y, 0).sum(1) / cnt
    d = p[cells] - mean
    ok = (is_max | is_min) & (np.abs(d) >= 1.0)
    out = []
    for a in np.nonzero(ok)[0]:
        i = cells[a]
        out.append((np.degrees(lat[i // nlon]), np.degrees(lon[i % nlon]), p[i], 1 if is_max[a] else 0))
    return out


def dist_km(a, b):
    la1, lo1, la2, lo2 = map(np.radians, (a[0], a[1], b[0], b[1]))
    c = np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(lo1 - lo2)
    return R / 1e3 * np.arccos(np.clip(c, -1, 1))


def compare(prev, cur, dmax=1000.0):
    """Greedy nearest same-kind matching; returns (appear, disappear, jumps)."""
    pairs = []
    for a, p in enumerate(prev):
        for b, c in enumerate(cur):
            if p[3] == c[3]:
                d = dist_km(p, c)
                if d <= dmax:
                    pairs.append((d, a, b))
    pairs.sort()
    ua, ub, jumps = set(), set(), []
    for d, a, b in pairs:
        if a in ua or b in ub:
            continue
        ua.add(a)
        ub.add(b)
        jumps.append(d)
    return len(cur) - len(ub), len(prev) - len(ua), jumps


def load_psl(fi):
    import os
    f = sorted(os.listdir(f"{RUN}/weather/psl"))[fi]
    a = np.load(f"{RUN}/weather/psl/{f}").astype(np.float64)
    step0 = int(f[:-4])
    return (a + 101325.0) / 100.0, step0


def storms_by_step(steps):
    if PTS == "-":
        return {}
    want = set(steps)
    out = {}
    with open(PTS) as fh:
        rows = (l for l in fh if not l.startswith("#"))
        for r in csv.DictReader(rows):
            if r["drawn"] != "1":
                continue
            s = int(r["step"])
            if s in want:
                out.setdefault(s, []).append((float(r["lat"]), float(r["lon"]), float(r["r0_km"])))
    return out


def with_storms(cs, storms):
    for (sla, slo, r0) in storms:
        cs = [c for c in cs if not (c[3] == 0 and dist_km(c, (sla, slo)) < r0)]
        cs = cs + [(sla, slo, np.nan, 2)]
    return cs


def stats(series, label):
    app = dis = 0
    jumps = []
    n = [len(s) for s in series]
    for a, b in zip(series[:-1], series[1:]):
        x, y, j = compare(a, b)
        app += x
        dis += y
        jumps += j
    fr = len(series) - 1
    j = np.array(jumps)
    print(f"{label}: frames {len(series)}, centres/frame {np.mean(n):.1f}, "
          f"appear {app/fr:.2f}/frame, disappear {dis/fr:.2f}/frame, "
          f"changed share {(app+dis)/fr/np.mean(n)*100:.1f}%/frame; "
          f"jump median {np.median(j):.0f} km, p90 {np.percentile(j,90):.0f} km, "
          f">=250 km {np.mean(j>=250)*100:.1f}% of matched; still (0 km) {np.mean(j<1)*100:.1f}%")
    return dict(frames=len(series), per_frame=float(np.mean(n)), appear=app / fr, disappear=dis / fr,
                jump_med=float(np.median(j)), jump_p90=float(np.percentile(j, 90)),
                jump_ge250=float(np.mean(j >= 250)), still=float(np.mean(j < 1)))


def tide(p):
    """p: (T, n) hourly hPa over whole days. Amplitudes of 1 and 2 cycles/day [hPa]."""
    T = p.shape[0]
    days = T / 24.0
    X = np.fft.rfft(p - p.mean(0), axis=0)
    a1 = 2 * np.abs(X[int(round(days))]) / T
    a2 = 2 * np.abs(X[int(round(2 * days))]) / T
    return a1.reshape(nlat, nlon), a2.reshape(nlat, nlon)


if __name__ == "__main__":
    fi = int(sys.argv[3])
    ndays = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    psl, step0 = load_psl(fi)
    T = psl.shape[0]
    flat = psl.reshape(T, -1)
    print(f"file {fi}: first step {step0}, {T} hours")
    # tide over the whole file (whole days)
    Td = (T // 24) * 24
    a1, a2 = tide(flat[:Td])
    def band(a, lo, hi):
        m = (np.abs(np.degrees(lat)) >= lo) & (np.abs(np.degrees(lat)) < hi)
        w = np.cos(lat[m])
        return float((a[m].mean(1) * w).sum() / w.sum())
    for nm, a in (("24 h (S1)", a1), ("12 h (S2)", a2)):
        print(f"tide {nm}: mean amplitude 0-20 deg {band(a,0,20):.2f} hPa, 20-45 {band(a,20,45):.2f}, "
              f"45-75 {band(a,45,75):.2f}; max {a.max():.2f} hPa at lat {np.degrees(lat[np.unravel_index(a.argmax(),a.shape)[0]]):.0f}")
    # centres over the first ndays (hourly frames)
    H = ndays * 24
    raw = [centres(flat[t]) for t in range(H)]
    print("--- per-snapshot search, storms off")
    s_off = stats(raw, "hourly")
    storms = storms_by_step([step0 + 4 * t for t in range(H)])
    ws = [with_storms(raw[t], storms.get(step0 + 4 * t, [])) for t in range(H)]
    print(f"--- storms on (drawn storms in these hours: {sum(len(v) for v in storms.values())} storm-hours)")
    s_on = stats(ws, "hourly+storms")
    # the tide removed: centres on a 24 h running mean (centred) of psl
    print("--- 24 h running mean (centred, 24 hourly samples)")
    cs = np.cumsum(np.vstack([np.zeros((1, flat.shape[1])), flat]), 0)
    rm = [(cs[t + 24] - cs[t]) / 24.0 for t in range(0, min(H + 24, T - 24))]
    rmc = [centres(rm[t]) for t in range(H)]
    s_rm = stats(rmc, "running mean")
    # only the tide removed: subtract the file's mean diurnal/semidiurnal harmonic
    X = np.fft.rfft(flat[:Td] - flat[:Td].mean(0), axis=0)
    d = Td // 24
    Y = np.zeros_like(X)
    for k in (d, 2 * d, 3 * d):
        Y[k] = X[k]
    tidal = np.fft.irfft(Y, n=Td, axis=0)
    detided = flat[:Td] - tidal
    dc = [centres(detided[t]) for t in range(H)]
    s_dt = stats(dc, "tide removed (S1+S2+S3 harmonics of the file)")
    print("--- the per-frame changes split by local hour pattern: appear+disappear per UTC hour of day")
    ev = np.zeros(24)
    for t in range(H - 1):
        x, y, _ = compare(raw[t], raw[t + 1])
        ev[(t + 1) % 24] += x + y
    print("  ", " ".join(f"{int(v)}" for v in ev))
