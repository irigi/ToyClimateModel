"""Tests of tools/rivers.py (P8 guide step 5).

RULE (written 2026-12-18 before the first run of this test):

1. Tilted plane: land falling to a sea band; every land cell drains, no lake, and the outflow to
   the sea equals the total runoff to 1e-9 relative.
2. Bowl: a closed depression inside a plateau that falls to the sea becomes a lake (filled to its
   rim, depth = rim height − floor), the lake cells drain (no cell without a path to the sea), and
   outflow + lake gain (0: lakes are open) = total runoff to 1e-9.
3. Two basins: a ridge splits a continent between two seas; each sea's outflow equals the runoff
   of the land on its side of the ridge, to 1e-9.
4. Periodic longitude: a valley crossing 0°E drains across it.
5. Every receiver of a land cell was popped earlier (no cycles), and every land cell has a
   receiver.
6. Filling: W ≥ z everywhere (lake depth ≥ 0).
7. Sea: a below-sea-level pit inside a continent, land in the model, stays land (a filled
   depression that drains); a below-sea-level cell connected to the model's ocean is sea, also
   across 0°E.

Usage: .venv/bin/python -I tools/test_rivers.py
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rivers  # noqa: E402

FAILS = []
R = 6.37122e6


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def grid(nlat, nlon):
    lat = np.pi / 2 - np.pi * (np.arange(nlat) + 0.5) / nlat
    return lat, np.meshgrid(np.arange(nlat), np.arange(nlon), indexing="ij")


def budget(res, sea):
    tin = res["q_local"].sum()
    tout = res["outflow"].sum()
    return abs(tout - tin) / tin


def common(res, sea, name):
    rec = res["rec"]
    land = ~sea.ravel()
    order = res["order"]
    pop = np.full(rec.size, -1)
    pop[order] = np.arange(order.size)
    ok_rec = np.all(rec[land] >= 0)
    r = rec[order]
    earlier = np.all(~land[r] | (pop[r] < np.arange(order.size)))
    check(f"5. {name}: every land cell has a receiver popped earlier", ok_rec and earlier)
    check(f"6. {name}: W >= z (lake depth >= 0)", np.all(res["lake"] >= 0))


def main():
    nlat, nlon = 40, 80
    lat, (J, I) = grid(nlat, nlon)
    runoff = 1e-5 * (1 + 0.5 * np.sin(I / 7.0))  # kg m-2 s-1
    # 1. tilted plane: sea in the southernmost 8 rows, land rising to the north
    sea = J >= nlat - 8
    z = np.where(sea, -100.0, (nlat - J) * 50.0 + I * 0.0)
    res = rivers.route(z, sea, runoff, lat, R)
    check("1. plane: budget to 1e-9", budget(res, sea) <= 1e-9, f"{budget(res, sea):.1e}")
    check("1. plane: no lake", res["lake"].max() == 0.0, f"{res['lake'].max()}")
    common(res, sea, "plane")
    # 2. bowl in a plateau
    zb = z.copy()
    bowl = (np.abs(J - 15) <= 3) & (np.abs(I - 40) <= 4)
    rim = zb[bowl].max() + 10
    zb[(np.abs(J - 15) <= 4) & (np.abs(I - 40) <= 5)] = rim
    zb[bowl] = rim - 300.0
    res = rivers.route(zb, sea, runoff, lat, R)
    depth = res["lake"][bowl]
    check("2. bowl: a lake filled to the rim", np.allclose(depth, 300.0) and (res["lake"][~bowl] == 0).all(),
          f"depth {depth.min():.1f}..{depth.max():.1f}, outside {res['lake'][~bowl].max():.1f}")
    check("2. bowl: budget (lake gain 0) to 1e-9", budget(res, sea) <= 1e-9, f"{budget(res, sea):.1e}")
    common(res, sea, "bowl")
    # 3. two basins: sea west of column 10 and east of column 70, a ridge at column 40
    sea3 = (I < 10) | (I >= 70)
    z3 = np.where(sea3, -100.0, 3000.0 - 60.0 * np.abs(I - 40.0))
    res = rivers.route(z3, sea3, runoff, lat, R)
    q = res["q_local"].reshape(nlat, nlon)
    west_in = q[(~sea3) & (I < 40)].sum() + 0.0
    east_in = q[(~sea3) & (I > 40)].sum()
    ridge = q[(~sea3) & (I == 40)].sum()
    out = res["outflow"]
    w_out, e_out = out[:, :10].sum(), out[:, 70:].sum()
    ok = (abs(w_out - west_in) <= 1e-9 * west_in + ridge) and (abs(e_out - east_in) <= 1e-9 * east_in + ridge)
    split_ridge = abs((w_out - west_in) + (e_out - east_in) - ridge) <= 1e-9 * (west_in + east_in)
    check("3. two basins: each sea gets its side's runoff (the ridge column's to one side)", ok and split_ridge,
          f"west {w_out:.6g}/{west_in:.6g}, east {e_out:.6g}/{east_in:.6g}, ridge {ridge:.4g}")
    check("3. two basins: budget to 1e-9", budget(res, sea3) <= 1e-9, f"{budget(res, sea3):.1e}")
    common(res, sea3, "two basins")
    # 4. a valley across 0°E: land everywhere but one sea cell at column 5; a valley along row 20 falling east
    sea4 = np.zeros((nlat, nlon), bool)
    sea4[20, 5] = True
    z4 = 2000.0 + 0.0 * I
    z4[20, :] = 100.0 + ((5 - I[20]) % nlon) * 1.0  # lowest at column 5, rising westward around the globe
    z4[sea4] = -50.0
    res = rivers.route(z4, sea4, runoff, lat, R)
    rec = res["rec"].reshape(nlat, nlon)
    crosses = rec[20, 0] == 20 * nlon + 1  # column 0 drains east to column 1
    wraps = rec[20, nlon - 1] == 20 * nlon + 0  # the last column drains across 0°E
    check("4. periodic: the valley drains across 0°E", crosses and wraps, f"{rec[20, nlon - 1]} {rec[20, 0]}")
    check("4. periodic: budget to 1e-9", budget(res, sea4) <= 1e-9, f"{budget(res, sea4):.1e}")
    common(res, sea4, "periodic")
    # 7. connected sea
    wet = np.zeros((nlat, nlon), bool)
    wet[:, 75:] = True
    wet[:, :3] = True  # the same ocean across 0°E
    wet[20, 40] = True  # an inland pit
    model_ocean = np.zeros((nlat, nlon), bool)
    model_ocean[:, 76:79] = True
    sea7 = rivers.connected_sea(wet, model_ocean)
    check("7. sea: the inland pit stays land, the ocean across 0°E is sea",
          (not sea7[20, 40]) and sea7[:, 75:].all() and sea7[:, :3].all() and sea7.sum() == 8 * nlat)
    print(f"test_rivers: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
