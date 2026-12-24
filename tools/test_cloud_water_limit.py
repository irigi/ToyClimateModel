"""Tests of tools/cloud_water_limit.py on made-up fields only (docs/plans/cloud-water-limit.md, section 6). No model
run is opened.

RULE (written with the test, 2026-12-24):
1. Weights: on random fields the area means equal a plain cell-by-cell loop to 1e-9 relative, with the grid stored
   north first and south first.
2. Verdicts on made-up runs: known water inside every range: pass, and the read values are the ones put in (1e-5
   relative); twice and half the middle value in one region alone: fail in every region; just above the range and within
   15 % of the microwave value: fail, narrow; the same beside a wide failure: fail; ice at 0.7 of the lower end:
   undecided; ice at 0.4 of it: fail; odd and even snapshots on two sides of a limit: undecided; a limit crossed only
   with T + 1 K: undecided; snapshots 6 % off the map: undecided even where a region fails; 4 % off: no effect.
3. Ends: a value exactly on a limit passes; the next number above fails.
4. No reading: missing field, snapshot, window not the run's own, window not whole years, other grid, NaN.
5. The made-up files have the model's names: every key and file name the script reads is found in the Rust code that
   writes them. (Added after the code review of 2026-12-24: the first version of script and test used a key "start"
   that the model does not write.)

Usage: .venv/bin/python -I tools/test_cloud_water_limit.py
"""
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cloud_water_limit as cw  # noqa: E402

LAT = np.degrees(np.arcsin(np.polynomial.legendre.leggauss(64)[0]))[::-1]
LON = np.arange(128) * 360 / 128
START, END, DT = 365.25, 730.5, 900.0
STEPS = [round(d * 86400 / DT) for d in range(370, 731, 5)]
TABLE, MASKS = cw.frozen()
MID = {r: TABLE["limits"][r] for r in cw.REG}
# a value inside both liquid ranges, and an ice value inside its range
GOOD = {r: (np.sqrt(max(m["low"], m["rainy_low"]) * min(m["high"], m["rainy_high"])),
            np.sqrt(m["ice_low"] * m["ice_high"])) for r, m in MID.items()}


def write(root, li, lat=LAT, lon=LON, warm=290.0, scale=None, map_factor=1.0, nan=False):
    """Run with uniform water in each region's rows [g m-2]. li: {region: (L, I)}; warm: temperature of the liquid
    layer; scale(i): factor of snapshot i. The layers: 0 ice at 230 K, 1 liquid, 2 a cell without cloud but with a
    path that must not count (cl = 0)."""
    (root / "fields").mkdir(parents=True)
    (root / "climatology").mkdir()
    liq, ice = np.zeros((2, len(lat), len(lon)))
    for r, (lo, hi) in cw.REG.items():
        rows = np.unique(np.abs(cw.LAT1[(cw.LAT1 > lo) & (cw.LAT1 < hi)][:, None] - lat[None, :]).argmin(1))
        # a model row shared by two regions goes to the one further north; see `target`
        liq[rows], ice[rows] = np.array(li[r])[:, None, None]
    f = min(max((273.15 - warm) / 20, 0), 1)
    t = np.stack([0 * liq + 230.0, 0 * liq + warm, 0 * liq + 250.0]).astype("f4")
    cl = np.stack([0 * liq + 0.4, 0 * liq + 0.25, 0 * liq]).astype("f4")
    s = np.array([1.0 if scale is None else scale(i) for i in range(len(STEPS))])
    for i, n in enumerate(STEPS):
        p = np.stack([(ice - liq * f / (1 - f)) / 0.4, liq / (1 - f) / 0.25, 0 * liq + 99.0]) * 1e-3 * s[i]
        if nan and i == 3:
            p[0, 0, 0] = np.nan
        for v, x in (("cl", cl), ("cldwp", p.astype("f4")), ("t", t)):
            np.save(root / "fields" / f"{v}_{n:06d}.npy", x)
    np.save(root / "climatology/mean_clwvi.npy", ((liq + ice) * 1e-3 * s.mean() * map_factor).astype("f4"))
    (root / "climatology/sums.json").write_text(json.dumps({"count": 1461, "start_s": START * 86400, "every_steps": 24}))
    (root / "meta.json").write_text(json.dumps({
        "grid": {"lat": np.radians(lat).tolist(), "lon": np.radians(lon).tolist()}, "output_interval_s": 432000.0,
        "config": {"dt": DT, "length": END * 86400, "climatology": {"start": START * 86400, "every": 21600.0},
                   "moisture": {"condensable": "water"}}}))
    return root


def go(li, **k):
    with tempfile.TemporaryDirectory() as d:
        r = cw.read(write(pathlib.Path(d) / "r", li, **k), START, END, MASKS)
    v, c = cw.values(r)
    return cw.judge(TABLE, v, c), v, c


def one(r, liq=None, ice=None):
    """All regions good, one changed."""
    d = dict(GOOD)
    d[r] = (GOOD[r][0] if liq is None else liq, GOOD[r][1] if ice is None else ice)
    return d


def refuses(why, li=GOOD, spoil=None, start=START, end=END, **k):
    with tempfile.TemporaryDirectory() as d:
        root = write(pathlib.Path(d) / "r", li, **k)
        if spoil:
            spoil(root)
        try:
            cw.read(root, start, end, MASKS)
        except cw.NoReading as e:
            assert why in str(e), (why, str(e))
            return
    raise AssertionError(f"read although: {why}")


def main():
    # 1 weights
    rng = np.random.default_rng(1)
    for lat in (LAT, LAT[::-1]):
        with tempfile.TemporaryDirectory() as d:
            root = write(pathlib.Path(d) / "r", GOOD, lat=lat)
            x = rng.random((64, 128)).astype("f4")
            np.save(root / "climatology/mean_clwvi.npy", x)
            r = cw.read(root, START, END, MASKS)
        for k, (reg, area) in enumerate(r["areas"]):
            lo, hi = cw.REG[reg]
            s = n = 0.0
            for i in range(180):
                la = i - 89.5
                if not lo < la < hi:
                    continue
                j = min(range(64), key=lambda q: abs(lat[q] - la))
                for o in range(360):
                    if area == "band" or MASKS[area][i, o]:
                        c = min(range(128), key=lambda q: min(abs(o + 0.5 - LON[q]), 360 - abs(o + 0.5 - LON[q])))
                        w = np.cos(np.radians(la))
                        s, n = s + w * float(x[j, c]) * 1e3, n + w
            assert abs(r["clwvi"][k] / (s / n) - 1) < 1e-9, (reg, area)
    print("1 weights ok, both row orders")

    # 2 verdicts. Region edges at 15 and 40 degrees fall between model rows, so a row can serve two regions: the
    # values read are compared where the region is uniform (all regions equal), and by verdict elsewhere.
    flat = {r: (50.0, 90.0) for r in cw.REG}
    (v, rows, why), val, chk = go(flat)
    for x in val.values():
        for (_, a), (liq, ice) in x.items():
            assert abs(liq / 50 - 1) < 1e-5 and abs(ice / 90 - 1) < 1e-5
    assert v == "fail" and why == ["N ocean 40-60N, clear", "S ocean 40-60S, clear"], (v, why)  # 50 is below 56 and 60
    (v, rows, why), val, chk = go(GOOD)
    assert v == "pass" and max(abs(c) for c in chk.values()) < 1e-5, (v, why)
    for r in cw.REG:
        for x in (2 * MID[r]["centre"], 0.5 * MID[r]["centre"]):
            (v, rows, why), *_ = go(one(r, liq=x))
            assert v == "fail" and f"{r}, clear" in why, (r, x, v, why)
    r = "tropics 15S-15N"
    n = "N ocean 40-60N"
    just = 0.5 * (MID[r]["high"] + 1.15 * TABLE[f"{r} | clear"]["mw"])
    (v, rows, why), *_ = go(one(r, liq=just))
    assert v == "fail, narrow" and why == [f"{r}, clear"], (v, why)
    both = one(r, liq=just)
    both[n] = (2 * MID[n]["centre"], GOOD[n][1])
    assert go(both)[0][0] == "fail"
    (v, rows, why), *_ = go(one(r, ice=0.7 * MID[r]["ice_low"]))
    assert v == "undecided" and len(why) == 1 and "between" in why[0], (v, why)
    assert go(one(r, ice=0.4 * MID[r]["ice_low"]))[0][0] == "fail"
    assert go(one(r, ice=1.1 * MID[r]["ice_high"]))[0][0] == "fail"
    # odd / even: the phase share changes from snapshot to snapshot, the total map does not
    with tempfile.TemporaryDirectory() as d:
        dat = cw.read(write(pathlib.Path(d) / "r", GOOD), START, END, MASKS)
    k = dat["areas"].index((r, "clear"))
    up = MID[r]["high"]
    tot = dat["clwvi"][k]
    dat["liq"][:, 0::2, k], dat["liq"][:, 1::2, k] = 1.02 * up, 0.96 * up
    dat["ice"][:, :, k] = tot - dat["liq"][:, :, k]
    v, rows, why = cw.judge(TABLE, *cw.values(dat))
    assert v == "undecided" and "odd fail" in why[0] and "even pass" in why[0], (v, why)
    # T: liquid layer at 263.15 K, half ice; 1 K moves 5 % of its water from one phase to the other
    (v, rows, why), val, _ = go(one(r, liq=0.97 * up, ice=150.0), warm=263.15)
    assert v == "undecided" and "T-1K pass" in why[0] and "T+1K fail" in why[0], (v, why)
    assert abs(val["T+1K"][(r, "clear")][0] / val["all"][(r, "clear")][0] - 1.1) < 1e-3
    (v, rows, why), *_ = go(one(r, liq=4 * MID[r]["centre"]), map_factor=1 / 1.06)
    assert v == "undecided" and "5 % check" in why[0], (v, why)
    assert go(GOOD, map_factor=1 / 1.04)[0][0] == "pass"
    print("2 verdicts ok: pass, fail, fail narrow, undecided (ice, odd/even, T, 5 % check)")

    # 3 ends
    for r, m in MID.items():
        for area, lo, hi in (("clear", "low", "high"), ("rainy", "rainy_low", "rainy_high"),
                             ("band", "ice_low", "ice_high")):
            q = lambda x: cw.quantity(TABLE, r, area, (x, x))[0]  # noqa: E731,B023
            assert q(m[lo]) == q(m[hi]) == "pass" and q(np.nextafter(m[hi], 1e9)) == "fail"
            assert q(np.nextafter(m[lo], 0)) == ("between" if area == "band" else "fail")
        assert cw.quantity(TABLE, r, "band", (0, 0.5 * m["ice_low"]))[0] == "between"
        assert abs(cw.score(TABLE, r, m["high"]) - 1) < 1e-12 and abs(cw.score(TABLE, r, m["low"]) - 1) < 1e-12
    print("3 ends ok")

    # 4 no reading
    refuses("missing", spoil=lambda p: (p / "climatology/mean_clwvi.npy").unlink())
    refuses("snapshot files missing", spoil=lambda p: (p / "fields" / f"cldwp_{STEPS[5]:06d}.npy").unlink())
    refuses("not the run's own", start=300.0)
    refuses("NaN", nan=True)
    refuses("grid", lat=np.linspace(87, -87, 32), lon=np.arange(64) * 360 / 64)

    def cut(p):
        m = json.loads((p / "meta.json").read_text())
        m["config"]["length"] = 600 * 86400
        (p / "meta.json").write_text(json.dumps(m))
    refuses("whole years", spoil=cut, end=600.0)
    print("4 refusals ok")

    # 5 names as in the writer's code
    src = cw.ROOT / "crates"
    for f, names in {"toyclim-core/src/io/climatology.rs": ('"count": c.count', '"start_s": c.start', '"sums.json"',
                                                            'format!("mean_{name}.npy")'),
                     "toyclim-core/src/io/meta.rs": ("pub output_interval_s: f64", "pub grid: &'a GaussianGrid",
                                                     "pub config: serde_json::Value"),
                     "toyclim-core/src/grid.rs": ("pub lat: Vec<f64>", "pub lon: Vec<f64>"),
                     "toyclim-core/src/config/mod.rs": ("pub dt: Duration", "pub length: Duration",
                                                        "pub moisture: Option<", "pub climatology: Option<"),
                     "toyclim-core/src/config/blocks.rs": ("pub start: Duration", "pub every: Duration",
                                                           "pub condensable: String", "pub phases: Option<String>"),
                     "toyclim-core/src/config/duration.rs": ("s.serialize_f64(self.0)",),
                     "toyclim-core/src/primitive/levels.rs": ('"cl" | "cldwp" =>', '"t" =>'),
                     "toyclim-headless/src/main.rs": ('format!("{f}_{:06}.npy", model.step_count())',)}.items():
        text = (src / f).read_text()
        for n in names:
            assert n in text, (f, n)
    print("5 names ok")

    d = dict(cw.values(dat)[0])
    assert d and cw.information(dat, MASKS)
    print("all ok")


if __name__ == "__main__":
    main()
