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
8. (Added after the code review, 2026-12-18.) (a) Runoff on a synthetic run (a fake run with an
   `mrro` field, mixed land and sea cells): the routed runoff equals Σ mrro × model cell area over
   the model cells that hold fine land, to 1e-9, and the share not routed is that of the cells
   without fine land. (b) A world without sea routes into a sink: outflow to sinks = runoff to 1e-9,
   no index −1 wraps. (c) --res coarser than the model rows does not crash. (d) Two reference rivers
   in one model basin count once.
9. (Added 2026-12-18, owner ruling 4.) `tools/rivers_reference_dai2002.json` holds Table 2 rows 1-10 of
   Dai & Trenberth (2002): ten rivers numbered 1-10, in descending order of the mouth volume, each
   discharge equal to the volume converted with 365.25 d (to 1 m3/s), each station point a valid
   latitude and longitude, no river with more than one point (nothing merged), and the names of the table.

10. (Added 2026-12-18 with the lake balance, owner ruling 7; written before its first run.) On the bowl of rule 2
   with an evaporation field E: (a) E·A > inflow: the bowl is a terminal lake, nothing leaves it, all its
   inflow evaporates, its wet area equals inflow/E to one cell's area, and its depth is reduced (the deepest
   cell keeps water); (b) E·A < inflow, mode "closed": nothing evaporates, everything passes; mode "all": the
   outflow is the inflow − E·A to 1e-9; (c) every case closes the budget, outflow + sinks + lake
   evaporation = runoff, to 1e-9; (d) E = 0 gives the same outflow into every sea cell as no lake balance,
   to 1e-9; (e) every lake has exactly one outlet.
   (Amended after the first run: (d) failed, 4.9e-2. With the balance every lake leaves at its spill cell (e);
   without it, rim cells of a filled flat may drain out of the lake elsewhere, to other sea cells. (d) now
   asks for the same total outflow to the sea and no lake evaporation, to 1e-9, and reports the largest
   per-sea-cell difference.)
   (Added after the code review; both failed on the code before the fix (wet cells 0 and 0; the label): (f) a terminal lake whose evaporating area is smaller than
   its lowest cell, and one with a flat bottom, still have wet cells (depth > 0); (g) every cell that drains into a
   terminal lake carries the lake's own basin label, whose outflow is 0, not a sea cell's.)

Usage: .venv/bin/python -I tools/test_rivers.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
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


def test_review():
    import tempfile
    import test_downscale as td
    from world_data import open_run
    with tempfile.TemporaryDirectory() as tmp:
        d, _ = td.fake_world(pathlib.Path(tmp) / "w", nlat=8)
        w = open_run(d)
        rng = np.random.default_rng(3)
        mrro = rng.uniform(0, 2e-5, (12, w.nlat, w.nlon)).astype(np.float32)
        np.save(d / "climatology/monthly_mrro.npy", mrro)
        h = np.asarray(w.heightmap())
        jr, kc = w.cells_of(*h.shape)
        num = np.zeros((w.nlat, w.nlon))
        den = np.zeros((w.nlat, w.nlon))
        cosr = np.cos(np.pi / 2 - np.pi * (np.arange(h.shape[0]) + 0.5) / h.shape[0])[:, None] * np.ones((1, h.shape[1]))
        idx = (jr[:, None] * np.ones((1, h.shape[1]), int), kc[None, :] * np.ones((h.shape[0], 1), int))
        np.add.at(num, idx, cosr * (h > 0))
        np.add.at(den, idx, cosr)
        np.save(d / "fields/land_123456.npy", num / den)  # the model's land fraction, as box_average gives it
        w = open_run(d)
        for res, name in [(180 / 64, "fine"), (180 / 4, "coarser than the model rows")]:
            nlat_f = int(round(180 / res))
            nlon_f = 2 * nlat_f
            relief = rivers.ds.FineRelief(w.heightmap(), nlat_f, nlon_f)
            try:
                elev, land = rivers.relief_on_grid(w, nlat_f, nlon_f, relief)
                sea = rivers.connected_sea(land < 0.5, rivers.model_ocean_on_grid(w, nlat_f, nlon_f))
                run, what, total = rivers.runoff_on_grid(w, nlat_f, nlon_f, sea)
            except Exception as e:  # noqa: BLE001
                check(f"8c. {name}: no crash", False, repr(e))
                continue
            check(f"8c. {name}: no crash", True)
            if name != "fine":
                continue
            lat = np.pi / 2 - np.pi * (np.arange(nlat_f) + 0.5) / nlat_f
            area = (w.radius ** 2 * (np.sin(lat + np.pi / (2 * nlat_f)) - np.sin(lat - np.pi / (2 * nlat_f)))
                    * 2 * np.pi / nlon_f)
            routed = float((run * area[:, None]).sum() / 1000)
            jrow, kcol = w.cells_of(nlat_f, nlon_f)
            has_land = np.zeros((w.nlat, w.nlon), bool)
            np.logical_or.at(has_land, (jrow[:, None] * np.ones((1, nlon_f), int), kcol[None, :] * np.ones((nlat_f, 1), int)), ~sea)
            # model cell areas exactly as the fine cells tile them
            cell_area = np.zeros((w.nlat, w.nlon))
            np.add.at(cell_area, (jrow[:, None] * np.ones((1, nlon_f), int), kcol[None, :] * np.ones((nlat_f, 1), int)),
                      area[:, None] * np.ones((1, nlon_f)))
            expect = float((mrro.astype(float).mean(0) * cell_area * has_land).sum() / 1000)
            check("8a. runoff: routed = Σ mrro × area over cells with fine land", abs(routed - expect) <= 1e-9 * expect,
                  f"rel. {abs(routed - expect) / expect:.1e}; {(~has_land).sum()} cells without fine land, of {has_land.size}")
            check("8a. runoff: zero on the sea", (run[sea] == 0).all() and "mrro" in what)
    # 8b. no sea
    nlat, nlon = 20, 40
    lat, (J, I) = grid(nlat, nlon)
    sea0 = np.zeros((nlat, nlon), bool)
    z0 = 100.0 + (J - 10.0) ** 2 + (I - 20.0) ** 2
    run0 = np.full((nlat, nlon), 1e-5)
    res = rivers.route(z0, sea0, run0, lat, R)
    tin = res["q_local"].sum()
    sink = res["outflow"].sum()
    check("8b. no sea: everything reaches the sink", abs(sink - tin) <= 1e-9 * tin and res["outflow"][10, 20] == sink,
          f"{sink:.6g} vs {tin:.6g}, at the pit {res['outflow'][10, 20]:.6g}")
    check("8b. no sea: one basin, labelled by the pit", (res["basin"] == 10 * nlon + 20).all())
    # 8d. two rivers in one basin
    bas = np.zeros((4, 8), np.int64)
    mq = np.zeros(32)
    mq[0] = 10.0
    out = rivers.compare({"rivers": [{"name": "A", "discharge_m3s": 1, "point": [60, 10]},
                                     {"name": "B", "discharge_m3s": 1, "point": [-60, 200]}]}, bas, mq, 4, 8)
    check("8d. one basin counts once", out["in_top20"] == 1 and out["rivers"][1]["shares_a_basin_with"] == ["A"],
          str(out["in_top20"]))


def test_lakes():
    nlat, nlon = 40, 80
    lat, (J, I) = grid(nlat, nlon)
    runoff = np.full((nlat, nlon), 1e-5)
    sea = J >= nlat - 8
    z = np.where(sea, -100.0, (nlat - J) * 50.0)
    bowl = (np.abs(J - 15) <= 3) & (np.abs(I - 40) <= 4)
    rim = z[bowl].max() + 10
    z[(np.abs(J - 15) <= 4) & (np.abs(I - 40) <= 5)] = rim
    # a cone with distinct heights (ties at the level are dry: the wet area moves by one cell at a time)
    z[bowl] = (rim - 300.0 + 5.0 * (np.abs(J - 15) + np.abs(I - 40)) + 0.01 * (J * nlon + I) / (nlat * nlon))[bowl]
    base = rivers.route(z, sea, runoff, lat, R)
    lake = base["lake"] > 1e-6
    area = (R ** 2 * (np.sin(lat + np.pi / (2 * nlat)) - np.sin(lat - np.pi / (2 * nlat))) * 2 * np.pi / nlon)[:, None] \
        * np.ones((1, nlon))
    a_full = float(area[lake].sum())

    def bud(res):
        return abs(res["outflow"].sum() + res["lake_evaporation"] - res["q_local"].sum()) / res["q_local"].sum()

    def the_lake(res):
        return max(res["lakes"], key=lambda x: x["area_km2"])

    probe = rivers.route(z, sea, runoff, lat, R, np.where(lake, 1e-15, 0.0), "all")
    inflow = the_lake(probe)["inflow_m3s"]
    # (a) a large E: terminal
    e_big = 2.0 * inflow * 1000.0 / a_full  # kg m-2 s-1: E·A = 2 × inflow
    res = rivers.route(z, sea, runoff, lat, R, np.full((nlat, nlon), e_big), "closed")
    lk = the_lake(res)
    wet_want = inflow * 1000.0 / e_big
    wet = float(area[res["lake"] > 1e-9].sum())
    ok = lk["terminal"] and abs(lk["evaporation_m3s"] - inflow) <= 1e-9 * inflow and lk["outflow_m3s"] == 0.0 \
        and abs(wet - wet_want) <= area[lake].max() and 0 < res["lake"].max() < base["lake"].max()
    check("10a. E·A > inflow: a terminal lake, inflow evaporated, wet area = inflow/E", ok,
          f"inflow {inflow:.4g} m3/s, evaporated {lk['evaporation_m3s']:.4g}, wet {wet / 1e6:.0f} km2 (want "
          f"{wet_want / 1e6:.0f}, full {a_full / 1e6:.0f}), depth {res['lake'].max():.0f} of {base['lake'].max():.0f} m")
    check("10c. terminal: budget to 1e-9", bud(res) <= 1e-9, f"{bud(res):.1e}")
    # (b) a small E
    e_small = 0.5 * inflow * 1000.0 / a_full
    rc = rivers.route(z, sea, runoff, lat, R, np.full((nlat, nlon), e_small), "closed")
    ra = rivers.route(z, sea, runoff, lat, R, np.full((nlat, nlon), e_small), "all")
    lc, la = the_lake(rc), the_lake(ra)
    check("10b. E·A < inflow, closed: nothing evaporates", lc["evaporation_m3s"] == 0.0 and not lc["terminal"]
          and abs(lc["outflow_m3s"] - inflow) <= 1e-9 * inflow, f"out {lc['outflow_m3s']:.4g}")
    check("10b. E·A < inflow, all: outflow = inflow - E·A", abs(la["outflow_m3s"] - 0.5 * inflow) <= 1e-9 * inflow
          and abs(la["evaporation_m3s"] - 0.5 * inflow) <= 1e-9 * inflow, f"out {la['outflow_m3s']:.4g} of {inflow:.4g}")
    check("10c. open lakes: budget to 1e-9", max(bud(rc), bud(ra)) <= 1e-9, f"{bud(rc):.1e} {bud(ra):.1e}")
    r0 = rivers.route(z, sea, runoff, lat, R, np.zeros((nlat, nlon)), "all")
    d = abs(r0["outflow"].sum() - base["outflow"].sum()) / base["outflow"].sum()
    per_cell = np.abs(r0["outflow"] - base["outflow"]).max() / base["outflow"].sum()
    check("10d. E = 0: the same total outflow as without the balance, no lake evaporation",
          d <= 1e-9 and r0["lake_evaporation"] == 0.0, f"{d:.1e}; largest per-sea-cell difference {per_cell:.1e} "
          "(water leaves each lake at its spill)")
    outs = [x["outlets"] for r in (res, rc, ra, r0) for x in r["lakes"]]
    check("10e. every lake has one outlet", set(outs) == {1}, f"{sorted(set(outs))}")
    # (g) the catchment of the terminal lake (res) is its own basin
    lk_id = lk["id"]
    in_lake = res["lake_id"] == lk_id
    lab_t = set(np.unique(res["basin"][in_lake]).tolist())
    upstream = base["basin"] == base["basin"][in_lake][0]  # the cells that drained through the lake without balance
    ok = len(lab_t) == 1 and res["outflow"].ravel()[lab_t.pop()] == 0.0 \
        and (res["basin"][upstream & ~sea] == res["basin"][in_lake][0]).sum() > in_lake.sum()
    check("10g. a terminal lake's catchment has the lake's own label, with outflow 0", ok,
          f"{int((res['basin'] == res['basin'][in_lake][0]).sum())} cells")
    # (f) a tiny evaporating area, and a flat bottom
    e_huge = 1e6 * inflow * 1000.0 / a_full
    rt = rivers.route(z, sea, runoff, lat, R, np.full((nlat, nlon), e_huge), "closed")
    zf = z.copy()
    zf[bowl] = rim - 300.0
    rf = rivers.route(zf, sea, runoff, lat, R, np.full((nlat, nlon), e_big), "closed")
    ok = the_lake(rt)["terminal"] and (rt["lake"] > 0).sum() >= 1 and the_lake(rf)["terminal"] \
        and (rf["lake"] > 0).sum() >= 1
    check("10f. a wet area below one cell, and a flat bottom: still wet", ok,
          f"wet cells {(rt['lake'] > 0).sum()} and {(rf['lake'] > 0).sum()}")
    # (h) open water for drawing (owner ruling on question 128): a spilling depression is open water where deeper
    # than 1 m; a terminal lake's wet cells are open water at any depth
    zs = z.copy()
    for jc, ic, dd in ((25, 15, 0.5), (25, 65, 2.0)):  # two flat 5x5 plateaus with a pit 0.5 m and 2 m deep
        box = (np.abs(J - jc) <= 2) & (np.abs(I - ic) <= 2)
        h0 = zs[box].max() + 5.0
        zs[box] = h0
        zs[jc, ic] = h0 - dd
    rs = rivers.route(zs, sea, runoff, lat, R, np.full((nlat, nlon), e_small), "closed")
    shallow, deep = rs["lake_id"][25, 15], rs["lake_id"][25, 65]
    spill = [x for x in rs["lakes"] if x["id"] in (shallow, deep)]
    ok = shallow >= 0 and deep >= 0 and not any(x["terminal"] for x in spill) \
        and rs["water_class"][25, 15] == 0 and rs["water_class"][25, 65] == 2 \
        and np.array_equal(rs["water_class"], np.where(rs["lake"] > 1.0, 2, 0)) and rs["lake_evaporation"] == 0.0
    check("10h. spilling depressions: class 2 'filled depression (not lakes)' only deeper than 1 m, no evaporation", ok,
          f"pits {rs['lake'][25, 15]:.2f} m -> {rs['water_class'][25, 15]}, {rs['lake'][25, 65]:.2f} m -> "
          f"{rs['water_class'][25, 65]}; lake evaporation {rs['lake_evaporation']}")
    tl = res["lake_id"] == lk_id
    shallow_wet = int((tl & (res["lake"] > 0) & (res["lake"] <= 1.0)).sum())
    ok = np.array_equal(res["water_class"][tl], np.where(res["lake"][tl] > 0, 1, 0)) and (res["water_class"][tl] == 1).any() \
        and rivers.WATER_CLASSES[1] == "lake" \
        and rivers.WATER_CLASSES[2] == "filled depression (floodplain or wetland, not lakes)"
    check("10h. a terminal lake: all its wet cells are class 1 'lake' (owner's names)", ok,
          f"{int((res['water_class'][tl] == 1).sum())} cells ({shallow_wet} of them 1 m deep or less)")


def test_dai():
    import json
    ref = json.loads((pathlib.Path(__file__).resolve().parent / "rivers_reference_dai2002.json").read_text())
    rv = ref["rivers"]
    vols = [r["mouth_vol_km3_yr"] for r in rv]
    check("9. Dai & Trenberth: rows 1-10 in order of the mouth volume", [r["no"] for r in rv] == list(range(1, 11))
          and vols == sorted(vols, reverse=True), f"{vols}")
    conv = max(abs(r["discharge_m3s"] - r["mouth_vol_km3_yr"] * 1e9 / (365.25 * 86400)) for r in rv)
    check("9. Dai & Trenberth: discharge = volume / 365.25 d", conv <= 0.5, f"max diff {conv:.2f} m3/s")
    ok = all("points" not in r and -90 <= r["point"][0] <= 90 and -180 <= r["point"][1] <= 360 for r in rv)
    names = [r["name"] for r in rv]
    check("9. Dai & Trenberth: one station point each, the table's names", ok and names == [
        "Amazon", "Congo", "Orinoco", "Changjiang", "Brahmaputra", "Mississippi", "Yenisey", "Parana", "Lena", "Mekong"],
        f"{names}")


def main():
    test_lakes()
    test_dai()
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
    test_review()
    print(f"test_rivers: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
