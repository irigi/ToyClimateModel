"""Reference columns of the longwave repair: fit set and held-out set (docs/plans/lw-dry-repair.md, section 3).

    .rrtmg/bin/python tools/lw_repair_columns.py OUT_DIR [GATE_RUN]

Writes fit.npz, held.npz, earth.npz, limit.npz (pressure at the half levels, t, q, ts, gravity, tropopause half level, kind) and prints
the number of columns by domain and the SHA-256 of the arrays. No radiation is computed here. The CO2 amounts are applied to every
column afterwards (CO2_FIT, CO2_HELD). No column comes from an exoplanet benchmark.

fit    a fixed grid of made-up columns.
held   made-up columns drawn at random (seed 20261224) from the continuous ranges; other values than the grid.
earth  saved clear-sky columns of the gate Earth, held-out only: snapshots other than the 12 used in the measurement of
       2026-12-23 (2), 20 per bin of water vapour path (seed 20261225).
limit  the moist series of addition (f).
Kinds: iso (one temperature), adiabat (dry adiabat to a cap), night (the adiabat with a cold ground and a surface inversion),
moist (pseudo-adiabat at fixed relative humidity). Above the cap: isothermal, or warming towards the top (`warm`)."""
import hashlib, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import calibrate_radiation as cal

HALF = cal.l26_half()
CO2_FIT = [0, 100, 400, 1600, 10000]
CO2_HELD = [0, 200, 400, 800, 1600, 3200]
DRY, MOIST = 0.01, 3.0  # kg m-2 of vapour: dry below, moist above, between
QMAX = 0.1              # the model's limit of dilute vapour (SPEC.md P-5): wetter columns are left out or drawn again
PS_MIN = (0.3e5, 3e5)   # the range every pass must cover; outside it: extension blocks


def warm_top(ph, t, trop, top):
    """Temperature rising linearly in ln p from the tropopause to `top` at 1 hPa."""
    p = 0.5 * (ph[1:] + ph[:-1])
    k = p < ph[trop]
    x = np.log(ph[trop] / p[k]) / np.log(ph[trop] / 100.0) if ph[trop] > 100 else 0
    t = t.copy()
    t[k] += np.clip(x, 0, 1) * np.maximum(top - t[k], 0)
    return t


def make(kind, ps, ts, cap, rh=0.0, g=9.81, warm=0.0, inv=0.0):
    ph = HALF * ps
    p = 0.5 * (ph[1:] + ph[:-1])
    if kind == "iso":
        t, q, trop = np.full(len(p), ts), np.zeros(len(p)), -1
    elif kind == "moist":
        ph, t, q = cal.moist_adiabat(ts, ps, rh, HALF, cap)
        trop = int((t <= cap + 1e-9).sum())
    else:
        t = np.maximum(ts * (p / ps) ** (cal.RD / cal.CP), cap)
        q = np.zeros(len(p))
        trop = int((t <= cap + 1e-9).sum())
        if kind == "night":  # the lowest 15 % of the air falls linearly in p to ts - inv/2, the ground is ts - inv
            x = np.clip((p / ps - 0.85) / 0.15, 0, 1)
            t0 = np.interp(0.85, p / ps, t)
            t = np.where(x > 0, t0 + x * (ts - 0.5 * inv - t0), t)
            ts = ts - inv
    if warm and trop > 0:
        t = warm_top(ph, t, trop, warm)
    return ph, t, q, float(ts), g, trop, kind


def fit_set():
    c = []
    for ps in (0.3e5, 1e5, 3e5):
        c += [make("iso", ps, ts, 0) for ts in (160.0, 200.0, 240.0, 280.0, 320.0)]
        for ts in (180.0, 220.0, 260.0, 300.0):
            for cap, warm in ((150.0, 0.0), (190.0, 260.0)):
                if cap < ts - 10:
                    c.append(make("adiabat", ps, ts, cap, warm=warm))
                    c.append(make("night", ps, ts, cap, warm=warm, inv=30.0))
        for ts in (210.0, 230.0, 250.0, 270.0, 290.0, 310.0):
            for rh, cap, warm in ((0.3, 180.0, 0.0), (0.6, 200.0, 260.0), (1.0, 200.0, 0.0)):
                if cap < ts - 10:
                    c.append(make("moist", ps, ts, cap, rh, warm=warm))
    return [x for x in c if x[2].max() <= QMAX]


def limit_set():
    """Addition (f): one saturated-air series at 1 bar with the ground from 280 K to the last column with q <= 0.1."""
    c = [make("moist", 1e5, float(ts), 200.0, 1.0) for ts in range(280, 341, 5)]
    return [x for x in c if x[2].max() <= QMAX]


def held_set():
    r = np.random.default_rng(20261224)
    c = []
    for lo, hi, n in ((*PS_MIN, 1), (0.1e5, 0.3e5, 0.2), (3e5, 10e5, 0.2)):  # required range, then the two extension blocks
        def draw(kind, tlo, thi, m):
            end = len(c) + int(round(m * n))
            while len(c) < end:
                ps = float(np.exp(r.uniform(np.log(lo), np.log(hi))))
                ts, g = float(r.uniform(tlo, thi)), float(np.exp(r.uniform(np.log(3.0), np.log(25.0))))
                cap = float(r.uniform(150.0, min(220.0, ts - 15.0))) if kind != "iso" else 0.0
                warm = float(r.uniform(230.0, 280.0)) if r.random() < 0.5 else 0.0
                x = make(kind, ps, ts, cap, float(r.uniform(0.2, 1.0)), g, warm, float(r.uniform(5.0, 45.0)))
                if x[2].max() <= QMAX:
                    c.append(x)
        draw("iso", 150.0, 320.0, 20)
        draw("adiabat", 170.0, 320.0, 50)
        draw("night", 200.0, 300.0, 30)
        draw("moist", 200.0, 255.0, 50)
        draw("moist", 255.0, 312.0, 90)
    return c


def wmo(ph, t, q, g):
    """Half level of the WMO thermal tropopause: the lowest level where the lapse rate falls to 2 K/km or less and its mean to every
    level within 2 km above stays at or below it; searched above 500 hPa (0.5 of the surface pressure)."""
    p = 0.5 * (ph[1:] + ph[:-1])
    tv = t * (1 + 0.608 * q)
    z = np.zeros(len(p))
    for k in range(len(p) - 2, -1, -1):
        z[k] = z[k + 1] + cal.RD / g * 0.5 * (tv[k] + tv[k + 1]) * np.log(p[k + 1] / p[k])
    for k in range(len(p) - 1, 1, -1):
        if p[k] > 0.5 * ph[-1]:
            continue
        up = [j for j in range(k - 1, -1, -1) if z[j] - z[k] <= 2000.0] or [k - 1]
        if all((t[k] - t[j]) / (z[j] - z[k]) * 1e3 <= 2.0 for j in up):
            return k
    return -1


def earth_set():
    import earth_dry_lw as e
    r = np.random.default_rng(20261225)
    G = e.Gate()
    mid = set(G.mid())
    steps = [s for s in G.steps if s not in mid][::5]
    j, i = np.nonzero((np.arange(128)[None] + 3 * np.arange(64)[:, None]) % 8 == 2)
    (ph, t, q, ts, _), J, _, _ = e.gather(G, [(s, j, i) for s in steps])
    pw = (q * np.diff(ph, axis=1)).sum(1) / cal.G
    c = []
    for lo, hi in zip(e.BINS[:-1], e.BINS[1:]):
        x = np.nonzero((pw >= lo) & (pw < hi))[0]
        for k in sorted(r.choice(x, min(20, len(x)), False)):
            c.append((ph[k], t[k], q[k], float(ts[k]), cal.G, wmo(ph[k], t[k], q[k], cal.G), "earth"))
    return c


def pw(c):
    return float((c[2] * np.diff(c[0])).sum() / c[4])


def save(out, name, c):
    a = dict(ph=np.array([x[0] for x in c]), t=np.array([x[1] for x in c]), q=np.array([x[2] for x in c]),
             ts=np.array([x[3] for x in c]), g=np.array([x[4] for x in c]), trop=np.array([x[5] for x in c]))
    h = hashlib.sha256(b"".join(np.round(a[k], 6).astype("<f8").tobytes() for k in sorted(a))).hexdigest()
    a["pw"] = np.array([pw(x) for x in c])
    np.savez(out / f"{name}.npz", kind=np.array([x[6] for x in c]), **a)
    ps, w = a["ph"][:, -1], a["pw"]
    core = (ps >= PS_MIN[0] * (1 - 1e-9)) & (ps <= PS_MIN[1] * (1 + 1e-9))
    print(f"{name}: {len(c)} columns, sha256 {h[:16]}")
    for lab, m in (("0.3-3 bar", core), ("below 0.3 bar", ps < PS_MIN[0] * (1 - 1e-9)), ("above 3 bar", ps > PS_MIN[1] * (1 + 1e-9))):
        if m.any():
            print(f"  {lab}: dry {(w[m] < DRY).sum()}, between {((w[m] >= DRY) & (w[m] < MOIST)).sum()}, moist {(w[m] >= MOIST).sum()}; "
                  f"T_s {a['ts'][m].min():.0f}-{a['ts'][m].max():.0f} K, air {a['t'][m].min():.0f}-{a['t'][m].max():.0f} K, "
                  f"vapour to {w[m].max():.0f} kg/m2, q to {a['q'][m].max():.3f}, no tropopause {(a['trop'][m] <= 0).sum()}")
    return a


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    save(out, "fit", fit_set())
    save(out, "held", held_set())
    save(out, "limit", limit_set())
    e = save(out, "earth", earth_set())
    print("earth tropopause [hPa]: min, median, max", np.percentile(e["ph"][np.arange(len(e["ts"])), e["trop"]] / 100, [0, 50, 100]).round(0))
    from earth_dry_lw import inside
    for n in ("fit", "held", "earth"):
        z = np.load(out / f"{n}.npz")
        m = (z["pw"] >= MOIST) & (z["ph"][:, -1] <= 1.0501e5) & (z["ph"][:, -1] >= PS_MIN[0])
        print(n, "moist columns up to 1.05 bar:", m.sum(), "of these at least 90 % of the mass inside RRTMG's tables:", int((inside(z["ph"][m], z["t"][m]) >= 0.9).sum()))
    h = HALF
    for ps in (0.3e5, 0.5e5, 1e5):  # the columns today's constants were fitted to (tools/calibrate_radiation.py)
        x = [np.mean([inside(a[None], b[None])[0] for a, b, _ in (cal.moist_adiabat(ts, ps, r, h) for r in (0.5, 0.75, 1.0))]) for ts in range(250, 311, 10)]
        print(f"P3 fit set, {ps / 1e5:g} bar, T_s 250-310 K: share of the mass inside RRTMG's tables", " ".join(f"{v:.2f}" for v in x))
