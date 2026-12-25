"""New columns for the last version of the few-band longwave (docs/plans/lw-dry-repair.md, 10.23): the unseen sets and the practice set `warm`.

    .rrtmg/bin/python tools/lw_new_columns.py OUT_DIR     writes OUT_DIR/unseen/{held,earth,limit}.npz and OUT_DIR/practice/warm.npz

Rules of tools/lw_repair_columns.py (section 3 of the plan) with other seeds; `earth` and `warm` from snapshots of the gate Earth that no other set uses.
Prints numbers of columns and input ranges only. Computes no radiation."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calibrate_radiation as cal
import lw_repair_columns as old

HELD, EARTH, WARM = 20261324, 20261325, 20261328


def held():
    real = np.random.default_rng
    np.random.default_rng = lambda seed: real(HELD)  # the rules of held_set unchanged, only its seed
    try:
        return old.held_set()
    finally:
        np.random.default_rng = real


def snapshots():
    import earth_dry_lw as e
    G = e.Gate()
    mid = set(G.mid())
    free = [s for s in G.steps if s not in mid]
    used, new, warm = free[::5], free[2::5], free[4::5]
    assert not (set(new) | set(warm)) & (set(used) | mid) and not set(new) & set(warm)
    return e, G, new, warm


def from_earth(e, G, steps, bins, seed, offset):
    r = np.random.default_rng(seed)
    j, i = np.nonzero((np.arange(128)[None] + 3 * np.arange(64)[:, None]) % 8 == offset)
    (ph, t, q, ts, _), *_ = e.gather(G, [(s, j, i) for s in steps])
    pw, c = (q * np.diff(ph, axis=1)).sum(1) / cal.G, []
    for lo, hi in bins:
        x = np.nonzero((pw >= lo) & (pw < hi))[0]
        assert len(x) >= 20, (lo, hi, len(x))
        c += [(ph[k], t[k], q[k], float(ts[k]), cal.G, old.wmo(ph[k], t[k], q[k], cal.G), "earth") for k in sorted(r.choice(x, 20, False))]
    return c


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1])
    for d in ("unseen", "practice"):
        (out / d).mkdir(parents=True, exist_ok=True)
        assert not list((out / d).glob("*.npz")), f"{out / d} already holds columns"
    e, G, new, warm = snapshots()
    print("snapshots: unseen earth", len(new), "warm", len(warm))
    old.save(out / "unseen", "held", held())
    old.save(out / "unseen", "earth", from_earth(e, G, new, list(zip(e.BINS[:-1], e.BINS[1:])), EARTH, 6))
    old.save(out / "unseen", "limit", old.limit_set())
    old.save(out / "practice", "warm", from_earth(e, G, warm, [(20, 40), (40, 1e3)], WARM, 4))
