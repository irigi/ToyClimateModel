"""Tests of tools/layers.py (P8 guide step 6).

RULE (written 2026-12-18 before the first run of this test):

1. Whittaker: a point inside each of the nine polygons (found by a grid search inside that polygon,
   away from the others) gets that polygon's id; points colder than −20 °C, hotter than 32 °C or wetter
   than 500 cm get 0 (outside); the same rain rate per 365.25 days gives the same code on a 6.1-day orbit
   (the annual totals are per Earth year, as Köppen).
2. Biotemperature (Holdridge 1966): months [−5, 10, 35, 20, 0, 30, 31, −1, 15, 15, 15, 15] °C give
   (10 + 20 + 0 + 30 + 15·4) / 12 = 10.0 °C exactly; a year at 25 °C gives 25.
3. Ohmura et al. (1992): required P at T = 0 is 645 mm, at T = 5 °C 2350 mm; the inverse returns the
   temperature to 1e-9; below the vertex (−16.44 °C) the requirement is the vertex value (negative), so
   any P > 0 makes a glacier.
4. Snow line: T_s = 10 °C at z_model = 1000 m, Γ_s = 6.5 K/km, P = 1500 mm gives
   z = 1000 + (10 − T*(1500)) / 0.0065 with T* = (−296 + √(296² − 36·(645 − 1500)))/18, to 1e-6 m;
   Γ_s ≤ 0.1 K/km or P ≤ 0 gives NaN.
5. Warmest three months: a cyclic year peaking in month 0 picks months 11, 0, 1 (index 11).
6. Wind rose: a constant west wind (u = +5, v = 0) puts all samples in the sector "from west" (index
   12) and the 4–6 m/s bin; a north wind (v = −3) in sector 0, bin 2–4; each cell sums to 1.
7. On a synthetic run (no weather stream, no uo/vo, snow at the cap in one cell all year): `glacier`
   is written with exactly that cell; wind roses and ocean currents are "not available" with the field
   named; holdridge and p_pet are "not available" with the reason; no file is written for a layer that
   is not available.
9. (Added after the code review, 2026-12-18.) (a) The snow cap comes from the run's echo `surface.snow_cap`:
   a run with cap 2000 and snow at 2000 in one cell all year has that cell as glacier. (b) A month
   without samples (NaN) gives "not available", not a crash. (c) A downscaled folder of another run is
   refused ("not available", naming both runs). (d) A weather stream read chunk by chunk with uneven
   files (one field one sample longer) gives the same rose as the whole stream cut to the common length;
   an unreadable chunk gives "not available".
8. Real runs (with --real): Earth x81 (downscaled at full resolution), t42_explorer (weather stream:
   wind roses) and eq6 (uo, vo: currents) give every layer they have the inputs for; the Earth
   `glacier` mask includes Antarctica and Greenland cells and the snow line in the Alps cell
   (46.5°N, 8–11°E) lies between 2000 and 4000 m (Ohmura Fig. 1c: 2.7–3.2 km; expected, not a criterion).
   Amended after the first run (2026-12-18): the glacier check runs on eq6, not x81. x81 is 6 years from
   a cold start, and its snow peaks at 2108 kg m⁻², below the 5000 cap, so its mask is empty, which is
   right for that run. eq6 is an equilibrated Earth.

Usage: .venv/bin/python -I tools/test_layers.py [--real --runs-root /home/blue-whale/Projects/ToyClimateModel/out]
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import layers  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def test_pure():
    from matplotlib.path import Path
    biomes = json.loads((layers.HERE / "whittaker_biomes.json").read_text())["biomes"]
    paths = {b["id"]: Path(np.column_stack([b["temp_c"], b["precip_cm"]])) for b in biomes}
    T, P = np.meshgrid(np.linspace(-15, 30, 181), np.linspace(1, 440, 440))
    pts = np.column_stack([T.ravel(), P.ravel()])
    # well inside: the point and its 8 neighbours at ±0.5 °C, ±2 cm (independent of the polygon's winding)
    ins = {}
    for i, p in paths.items():
        ok = np.ones(len(pts), bool)
        for dt in (-0.5, 0.0, 0.5):
            for dp in (-2.0, 0.0, 2.0):
                ok &= p.contains_points(pts + [dt, dp])
        ins[i] = ok
    probe_t, probe_p, want = [], [], []
    for i in paths:
        only = ins[i] & ~np.any([ins[k] for k in paths if k != i], axis=0)
        k = np.nonzero(only)[0]
        if k.size:
            probe_t.append(pts[k[k.size // 2], 0])
            probe_p.append(pts[k[k.size // 2], 1])
            want.append(i)
    got = layers.whittaker_codes(probe_t, probe_p, biomes)
    check("1. Whittaker: a point inside each polygon gets its id", list(got) == want and len(want) == 9,
          f"{list(got)} vs {want}")
    out = layers.whittaker_codes([-20, 32, 25], [50, 50, 500], biomes)
    check("1. Whittaker: outside the diagram gives 0", (out == 0).all(), str(out))
    m = np.array([-5, 10, 35, 20, 0, 30, 31, -1, 15, 15, 15, 15], float)[:, None]
    check("2. biotemperature", abs(layers.biotemperature(m)[0] - 10.0) < 1e-12
          and abs(layers.biotemperature(np.full((12, 1), 25.0))[0] - 25.0) < 1e-12, f"{layers.biotemperature(m)[0]}")
    check("3. Ohmura: 645 mm at 0 °C, 2350 mm at 5 °C",
          layers.ohmura_required(0.0) == 645.0 and abs(layers.ohmura_required(5.0) - 2350.0) < 1e-9)
    tt = np.array([-10.0, -2.0, 0.0, 3.0, 8.0])
    check("3. Ohmura: the inverse", np.allclose(layers.ohmura_temperature(layers.ohmura_required(tt)), tt, atol=1e-9, rtol=0))
    check("3. Ohmura: below the vertex, the vertex value", layers.ohmura_required(-30.0) == layers.ohmura_required(layers.T_VERTEX)
          and layers.ohmura_required(-30.0) < 0)
    tstar = (-296 + np.sqrt(296 ** 2 - 36 * (645 - 1500))) / 18
    z = layers.snow_line(np.array([10.0]), np.array([0.0065]), np.array([1500.0]), np.array([1000.0]))[0]
    check("4. snow line", abs(z - (1000 + (10 - tstar) / 0.0065)) < 1e-6, f"{z:.3f} m")
    nan = layers.snow_line(np.array([10.0, 10.0]), np.array([0.00005, 0.0065]), np.array([1500.0, 0.0]), np.array([0.0, 0.0]))
    check("4. snow line: NaN for no lapse rate or no rain", np.isnan(nan).all())
    year = np.cos(2 * np.pi * np.arange(12) / 12)[:, None]
    k, ts = layers.warmest_three(year)
    check("5. warmest three months (cyclic)", k[0] == 11, f"{k[0]}")
    u = np.full((10, 2, 3), 5.0)
    v = np.zeros_like(u)
    r = layers.wind_rose(u, v)
    check("6. wind rose: west wind", r[..., 12, 2].min() == 1.0 and abs(r.sum(axis=(2, 3)) - 1).max() < 1e-12)
    r = layers.wind_rose(np.zeros_like(u), np.full_like(u, -3.0))
    check("6. wind rose: north wind", r[..., 0, 1].min() == 1.0)


def test_synthetic(tmp):
    import test_downscale as td
    import downscale
    d, _ = td.fake_world(tmp / "w", lapse=0.005)
    w = layers.open_run(d)
    snw = np.zeros((12, w.nlat, w.nlon), np.float32)
    land = w.land_fraction() >= 0.5 if (d / "fields").glob("land_*.npy") and list((d / "fields").glob("land_*.npy")) else None
    if land is None:  # the fake world has no land snapshot: write one (land everywhere the heightmap is above 0)
        h = np.asarray(w.heightmap())
        jr, kc = w.cells_of(*h.shape)
        num = np.zeros((w.nlat, w.nlon))
        den = np.zeros((w.nlat, w.nlon))
        idx = (jr[:, None] * np.ones((1, h.shape[1]), int), kc[None, :] * np.ones((h.shape[0], 1), int))
        np.add.at(num, idx, (h > 0).astype(float))
        np.add.at(den, idx, 1.0)
        np.save(d / "fields/land_123456.npy", num / den)
        w = layers.open_run(d)
        land = w.land_fraction() >= 0.5
    j, i = np.argwhere(land)[0]
    snw[:, j, i] = 5000.0
    np.save(d / "climatology/monthly_snw.npy", snw)
    downscale.downscale(layers.open_run(d), tmp / "maps", log=lambda s: None)
    info = layers.make_layers(d, tmp / "maps", tmp / "maps/further", log=lambda s: None)
    rec = info["layers"]
    g = np.load(tmp / "maps/further/glacier.npy")
    check("7. glacier: exactly the cell at the cap", g.sum() == 1 and g[j, i] == 1, f"{g.sum()}")
    check("7. wind rose not available, field named", rec["wind_rose"]["status"] == "not available"
          and "uas" in rec["wind_rose"]["why"], rec["wind_rose"].get("why", ""))
    check("7. ocean currents not available, field named", rec["ocean_currents"]["status"] == "not available"
          and "uo" in rec["ocean_currents"]["why"], rec["ocean_currents"].get("why", ""))
    check("7. holdridge, p_pet not available with the reason",
          all(rec[n]["status"] == "not available" and rec[n]["why"].startswith("layer not available") for n in ("holdridge", "p_pet")))
    names = {p.name for p in (tmp / "maps/further").iterdir()}
    check("7. no file for a layer not available", not ({"wind_rose.npy", "ocean_u.npy"} & names), str(sorted(names)))
    check("7. fine layers written", all(rec[n]["status"] == "written" for n in ("whittaker", "biotemperature", "glacier_possible")))
    # rule 1, the orbit: the same run with a 6.1-day year gives the same Whittaker map (totals per 365.25 days)
    meta = json.loads((d / "meta.json").read_text())
    meta["calendar"]["year"] = 6.1 * 86400
    (d / "meta.json").write_text(json.dumps(meta))
    downscale.downscale(layers.open_run(d), tmp / "maps61", log=lambda s: None)
    layers.make_layers(d, tmp / "maps61", tmp / "maps61/further", log=lambda s: None)
    a, b = np.load(tmp / "maps/further/whittaker.npy"), np.load(tmp / "maps61/further/whittaker.npy")
    check("1. Whittaker: a 6.1-day year gives the same map (per 365.25 days)", (a == b).all() and len(set(a[a > 0].tolist())) >= 1,
          f"classes {sorted(set(a.ravel().tolist()))}")


def test_review(tmp):
    import test_downscale as td
    import downscale
    d, _ = td.fake_world(tmp / "r", lapse=0.005)
    w = layers.open_run(d)
    h = np.asarray(w.heightmap())
    jr, kc = w.cells_of(*h.shape)
    num = np.zeros((w.nlat, w.nlon))
    den = np.zeros((w.nlat, w.nlon))
    idx = (jr[:, None] * np.ones((1, h.shape[1]), int), kc[None, :] * np.ones((h.shape[0], 1), int))
    np.add.at(num, idx, (h > 0).astype(float))
    np.add.at(den, idx, 1.0)
    np.save(d / "fields/land_123456.npy", num / den)
    meta = json.loads((d / "meta.json").read_text())
    meta["config"]["surface"]["snow_cap"] = 2000.0
    (d / "meta.json").write_text(json.dumps(meta))
    w = layers.open_run(d)
    j, i = np.argwhere(w.land_fraction() >= 0.5)[0]
    snw = np.zeros((12, w.nlat, w.nlon), np.float32)
    snw[:, j, i] = 2000.0
    np.save(d / "climatology/monthly_snw.npy", snw)
    info = layers.make_layers(d, tmp / "none", tmp / "r_out", log=lambda s: None)
    g = np.load(tmp / "r_out/glacier.npy")
    check("9a. snow cap from surface.snow_cap (2000)", g.sum() == 1 and g[j, i] == 1, info["layers"]["glacier"]["label"][-60:])
    snw[3] = np.nan
    np.save(d / "climatology/monthly_snw.npy", snw)
    info = layers.make_layers(d, tmp / "none", tmp / "r_out2", log=lambda s: None)
    check("9b. a month without samples: not available, no crash", info["layers"]["glacier"]["status"] == "not available",
          info["layers"]["glacier"].get("why", "")[:80])
    # 9c: a downscaled folder of another run
    d2, _ = td.fake_world(tmp / "other", lapse=0.005)
    downscale.downscale(layers.open_run(d2), tmp / "other_maps", log=lambda s: None)
    info = layers.make_layers(d, tmp / "other_maps", tmp / "r_out3", log=lambda s: None)
    why = info["layers"]["whittaker"].get("why", "")
    check("9c. a downscaled folder of another run is refused", info["layers"]["whittaker"]["status"] == "not available"
          and "other" in why and str(d) in why, why[:120])
    # 9d: uneven weather chunks
    wd = d / "weather"
    for n in ("time", "uas", "vas"):
        (wd / n).mkdir(parents=True)
    (wd / "weather.json").write_text(json.dumps({"dtype": "<f2", "every_s": 3600.0, "nlat": w.nlat, "nlon": w.nlon,
                                                  "fields": [{"name": "uas", "offset": 0.0, "scale": 1.0},
                                                             {"name": "vas", "offset": 0.0, "scale": 1.0}]}))
    rng = np.random.default_rng(1)
    U = rng.normal(0, 6, (25, w.nlat, w.nlon)).astype(np.float16)
    V = rng.normal(0, 6, (25, w.nlat, w.nlon)).astype(np.float16)
    np.save(wd / "time/00000000.npy", np.arange(10.0))
    np.save(wd / "uas/00000000.npy", U[:10])
    np.save(wd / "vas/00000000.npy", V[:10])
    np.save(wd / "time/00000010.npy", np.arange(15.0))
    np.save(wd / "uas/00000010.npy", U[10:25])
    np.save(wd / "vas/00000010.npy", V[10:24])  # one sample short: still being written
    rose, n, _ = layers.wind_rose_stream(d)
    want = layers.wind_rose(np.concatenate([U[:10], U[10:24]]).astype(np.float32), np.concatenate([V[:10], V[10:24]]).astype(np.float32))
    check("9d. uneven chunks: the same rose as the stream cut to the common length", n == 24 and np.allclose(rose, want, atol=1e-12),
          f"{n} samples")
    (wd / "vas/00000010.npy").write_bytes(b"\x93NUMPY broken")
    try:
        layers.wind_rose_stream(d)
        check("9d. an unreadable chunk: not available", False)
    except layers.Unavailable as e:
        check("9d. an unreadable chunk: not available", True, str(e)[:60])


def test_real(root):
    tmp = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")))
    x81 = root / "q56/t42_gate_x81"
    info = layers.make_layers(x81, pathlib.Path("out/maps/x81"), tmp / "x81", log=print)
    rec = info["layers"]
    w = layers.open_run(x81)
    g = np.load(tmp / "x81/glacier.npy")
    lat = np.degrees(w.lat)
    check("8. x81: no glacier (snow below the cap in a 6-year run)", g.sum() == 0 and rec["glacier"]["max_snw_kg_m2"] < 5000,
          f"max snw {rec['glacier']['max_snw_kg_m2']:.0f}")
    z = np.load(tmp / "x81/snow_line.npy")
    j = int(np.argmin(np.abs(lat - 46.5)))
    alps = z[j, int(8 / 360 * w.nlon):int(11 / 360 * w.nlon) + 1]
    check("8. Earth: Alps snow line 2000-4000 m (expected)", np.all((alps > 2000) & (alps < 4000)), f"{alps.round(0)}")
    ex = root / "p9/t42_explorer"
    info = layers.make_layers(ex, tmp / "none", tmp / "ex", log=print)
    check("8. explorer: wind roses written", info["layers"]["wind_rose"]["status"] == "written",
          f"{info['layers']['wind_rose'].get('samples')} samples")
    eq6 = root / "q38/t42/eq6"
    info = layers.make_layers(eq6, tmp / "none", tmp / "eq6", log=print)
    check("8. eq6: ocean currents written", info["layers"]["ocean_currents"]["status"] == "written")
    w = layers.open_run(eq6)
    lat = np.degrees(w.lat)
    g = np.load(tmp / "eq6/glacier.npy")
    gr = g[(lat > 65) & (lat < 80)][:, int(300 / 360 * w.nlon):int(330 / 360 * w.nlon)].sum()
    check("8. Earth (eq6): glacier in Antarctica and Greenland", g[lat < -75].sum() > 50 and gr > 3,
          f"Antarctica {g[lat < -75].sum()}, Greenland band {gr}, total {g.sum()}")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--runs-root", default="/home/blue-whale/Projects/ToyClimateModel/out")
    a = ap.parse_args()
    test_pure()
    with tempfile.TemporaryDirectory() as t:
        test_synthetic(pathlib.Path(t))
    with tempfile.TemporaryDirectory() as t:
        test_review(pathlib.Path(t))
    if a.real:
        test_real(pathlib.Path(a.runs_root))
    print(f"test_layers: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
