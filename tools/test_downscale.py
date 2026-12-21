"""Tests of tools/world_data.py, tools/downscale.py and koppen.classify_codes (P8 guide, steps 1-2).

RULE (written before the first run of this test, 2026-12-18):

1. Membership: `World.cells_of` bins a heightmap as the model does: the land share it gives per
   cell equals the model's saved `land` field to 1e-6 on every cell (real runs, --real).
2. Cell means preserved (SPEC.md P8 row "to 1e-6 relative"; guide step 2): after downscaling, the
   cos φ-weighted mean of the fine field over every model cell and month equals the model's value
   (for temperature: of the fine temperature reduced to the model's height with the lapse term,
   the guide's "the mean is taken at the model's height"; amended 2026-12-18 after the first
   figure, before any real run passed: keeping the mean at the real relief warmed the valleys)
   - in float64, before writing: precipitation to 1e-6 relative, temperature to 1e-6 K;
   - as written (float32): both to 1e-6 relative;
   on a synthetic world (native grid and --res), and with --real on Earth (out/q56/t42_gate_x81),
   the test world (out/q50/records/testworld_s1) and TropoPlate (out/q50/records/tropoplate_t42_year,
   4096 x 8192, and at 0.25 degrees).
3. A cell with model rain and no fine rain is filled evenly with the model's value.
4. Precipitation stays >= 0 everywhere.
5. `classify_codes` = `classify`: 0 differences on 20 000 random 12-month, 7-month and 1-month
   climates; on 24-month climates differences only where the two best summer halves have the same
   mean to 1e-12 relative (a tie broken by rounding); with --real 0 differences on every model
   cell of the Earth run.
6. Year (guide step 1, done in viewer part B, rechecked): 27 °C and 1800 mm per 365.25 days is
   "Af" on a 6.1-day and on a 365.25-day year; a one-month calendar classifies from annual values.
7. A run without a heightmap, or without `tas`, fails with a message that names what is missing.
8. Lapse rate (guide step 3; rules in `tools/lapse_rate.py`): an artificial atmosphere with
   5 K/km between 2 m and 850 hPa gives 5 K/km to 1e-9 in every cell with p_s >= 900 hPa, from
   `ps` and also from `psl`; an inversion (-3 K/km) is kept; 20 K/km is capped at g/c_p; cells
   with p_s < 900 hPa are filled from their neighbours (5 K/km around them gives 5); a run without
   `t850` is refused with the reason (amended 2026-12-21, question 197 ruling 1: no fixed 6.5 K/km fallback).
9. (Added after the code review, 2026-12-18.) A 0.6-bar and a 5-bar planet, where 850 hPa is not
   in the lower troposphere anywhere, are refused with the reason (no crash; amended 2026-12-21 as test 8);
   an all-land run without a heightmap (`all_land = true`) is land everywhere with --res.

Usage: .venv/bin/python -I tools/test_downscale.py [--real] [--runs-root DIR]
Exits non-zero on a failure. Writes only to a temporary directory.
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
import downscale  # noqa: E402
import koppen  # noqa: E402
import world_data  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def fake_world(d, nlat=8, nmonths=12, heightmap=True, orbit=None, fields=("tas", "precip"), lapse=0.0065,
               ps0=98000.0, all_land=False):
    """A run folder on a small Gaussian grid with a synthetic heightmap 64 x 128. `lapse`: the synthetic
    atmosphere's lapse rate between 2 m and 850 hPa (its t850 and ps are saved); None: no t850 (a run that
    downscaling refuses, question 197)."""
    d.mkdir(parents=True)
    (d / "climatology").mkdir()
    (d / "fields").mkdir()
    nlon = 2 * nlat
    mu, w = np.polynomial.legendre.leggauss(nlat)
    mu, w = mu[::-1], w[::-1]  # north first
    lat = np.arcsin(mu)
    lon = 2 * np.pi * np.arange(nlon) / nlon
    rng = np.random.default_rng(7)
    LAT, LON = np.meshgrid(lat, lon, indexing="ij")
    m = np.arange(nmonths)[:, None, None]
    tas = 288 - 40 * np.sin(LAT) ** 2 + 10 * np.sin(LAT) * np.cos(2 * np.pi * m / nmonths) + rng.normal(0, 1, (nmonths, nlat, nlon))
    pr = np.maximum(3e-5 * np.cos(LAT) ** 4 * (1 + 0.5 * np.cos(3 * LON + m)) + rng.normal(0, 1e-6, (nmonths, nlat, nlon)), 0)
    pr[:, 3, 5] = 0.0  # a dry cell
    if "tas" in fields:
        np.save(d / "climatology/monthly_tas.npy", tas.astype(np.float32))
    np.save(d / "climatology/monthly_precip.npy", pr.astype(np.float32))
    hm = None
    if heightmap:
        nh, mh = 64, 128
        hl = np.pi / 2 - np.pi * (np.arange(nh) + 0.5) / nh
        hn = 2 * np.pi * (np.arange(mh) + 0.5) / mh
        HL, HN = np.meshgrid(hl, hn, indexing="ij")
        hm = (3000 * np.exp(-((HL - 0.5) ** 2 + (HN - 2.0) ** 2) / 0.05) + 800 * np.cos(2 * HN) * np.cos(HL)
              - 300 + rng.normal(0, 100, HL.shape)).astype(np.float32)
        np.save(d / "heightmap.npy", hm)
    orog = np.zeros((nlat, nlon), np.float32) + 400
    if lapse is not None:  # an atmosphere with the lapse rate `lapse` [K/m] (array (nlat, nlon) or scalar)
        ps = np.full((nmonths, nlat, nlon), ps0)
        ps[:, 2, 3] = 80000.0  # 850 hPa under the ground in one cell
        L = np.log(ps / 85000.0)
        a = 287.04 * L / (2 * 9.80616)
        gam = np.broadcast_to(lapse, (nlat, nlon))[None]
        # tas - t850 = gam (a (tas + t850) - 2)  →  t850 (1 + gam a) = tas (1 - gam a) + 2 gam
        t850 = (tas * (1 - gam * a) + 2 * gam) / (1 + gam * a)
        np.save(d / "climatology/monthly_t850.npy", t850)
        np.save(d / "climatology/monthly_ps.npy", ps)
        tm = tas + 0.0065 * 400 / 2
        np.save(d / "climatology/monthly_psl.npy", ps * np.exp(9.80616 * 400 / (287.04 * tm)))
        tas = tas.astype(np.float64)
        if "tas" in fields:
            np.save(d / "climatology/monthly_tas.npy", tas)
    np.save(d / "fields/orog_123456.npy", orog)  # no step 0, as a restarted segment
    meta = {"truncation": nlat // 2, "grid": {"nlat": nlat, "nlon": nlon, "lat": lat.tolist(),
                                               "lon": lon.tolist(), "mu": mu.tolist(), "weights": w.tolist()},
            "calendar": {"year": 365.25 * 86400, "months": [f"M{i}" for i in range(nmonths)]},
            "planet": {"name": "earth", "radius": 6.37122e6, "rotation_rate": 7.292e-5, "gravity": 9.80616,
                       "gas_constant": 287.04, "cp": 1004.64, "p0": 100000.0},
            "config": {"orbit": orbit or {}, "surface": {"heightmap": str(d / "heightmap.npy") if heightmap else None,
                                                        "all_land": all_land}}}
    (d / "meta.json").write_text(json.dumps(meta))
    return d, hm


def means_ok(info, name):
    f64, f32 = info["cell_mean_check"]["float64"], info["cell_mean_check"]["written_float32"]
    check(f"2. {name}: float64 precip cell means to 1e-6 rel", f64["precip_rel"] <= 1e-6, f"{f64['precip_rel']:.2e}")
    check(f"2. {name}: float64 tas cell means to 1e-6 K", f64["tas_abs_K"] <= 1e-6, f"{f64['tas_abs_K']:.2e} K")
    check(f"2. {name}: written precip to 1e-6 rel", f32["precip_rel"] <= 1e-6, f"{f32['precip_rel']:.2e}")
    check(f"2. {name}: written tas to 1e-6 rel", f32["tas_rel"] <= 1e-6,
          f"{f32['tas_rel']:.2e} ({f32['tas_abs_K']:.2e} K)")


def test_synthetic(tmp):
    d, _ = fake_world(tmp / "syn")
    w = world_data.open_run(d)
    info = downscale.downscale(w, tmp / "syn_out", log=lambda s: None)
    means_ok(info, "synthetic, native 64x128")
    P = np.load(tmp / "syn_out/precip_monthly.npy")
    check("4. precipitation >= 0", P.min() >= 0, f"min {P.min():.3g}")
    info = downscale.downscale(w, tmp / "syn_res", res=180 / 32, log=lambda s: None)
    means_ok(info, "synthetic, --res 5.625 (32x64)")
    # 3. even fill, directly
    F = np.zeros((1, 2, 4))
    K = np.zeros((4, 2))
    K[[0, 1], 0] = 1
    K[[2, 3], 1] = 1
    out, n = downscale.keep_mean_multiplicative(F, np.array([[2.0, 0.0]]), np.array([1.0, 1.0]), K, np.array([0, 0, 1, 1]))
    check("3. a dry fine cell with model rain is filled evenly", n == 1 and np.allclose(out[0, :, :2], 2.0)
          and np.all(out[0, :, 2:] == 0), str(out[0].tolist()))
    # 7. messages
    d2, _ = fake_world(tmp / "aqua", heightmap=False)
    try:
        downscale.downscale(world_data.open_run(d2), tmp / "aqua_out", log=lambda s: None)
        check("7. aquaplanet without --res fails with a message", False)
    except ValueError as e:
        check("7. aquaplanet without --res fails with a message", "heightmap" in str(e), str(e))
    info = downscale.downscale(world_data.open_run(d2), tmp / "aqua_res", res=180 / 32, log=lambda s: None)
    means_ok(info, "aquaplanet, --res")
    d3, _ = fake_world(tmp / "notas", fields=("precip",))
    try:
        downscale.downscale(world_data.open_run(d3), tmp / "notas_out", log=lambda s: None)
        check("7. missing tas named", False)
    except world_data.MissingField as e:
        check("7. missing tas named", "tas" in str(e), str(e))


def test_lapse(tmp):
    import lapse_rate
    for lap, name in [(0.005, "5 K/km"), (-0.003, "inversion -3 K/km")]:
        d, _ = fake_world(tmp / f"lapse{lap}", lapse=lap)
        w = world_data.open_run(d)
        gam, invalid, _ = lapse_rate.model_lapse(w)
        ok = ~invalid
        check(f"8. {name} recovered from ps", np.abs(gam[ok] - lap).max() <= 1e-9, f"max err {np.abs(gam[ok] - lap).max():.2e} K/m")
        check(f"8. {name}: the cell with p_s < 900 hPa filled from neighbours",
              invalid[:, 2, 3].all() and invalid.sum() == invalid.shape[0] and np.allclose(gam[:, 2, 3], lap),
              f"{gam[0, 2, 3]:.6f}")
        (d / "climatology/monthly_ps.npy").unlink()
        gam2, invalid2, note = lapse_rate.model_lapse(w)
        check(f"8. {name} from psl (estimate)", np.abs(gam2[~invalid2] - lap).max() <= 1e-9 and "psl" in note,
              f"max err {np.abs(gam2[~invalid2] - lap).max():.2e}")
    d, _ = fake_world(tmp / "lapse20", lapse=0.02)
    gam, _, _ = lapse_rate.model_lapse(world_data.open_run(d))
    check("8. 20 K/km capped at g/c_p", np.allclose(gam, 9.80616 / 1004.64), f"{gam.max() * 1e3:.3f} K/km")
    d, _ = fake_world(tmp / "lapse_none", lapse=None)
    try:
        downscale.downscale(world_data.open_run(d), tmp / "lapse_none_out", log=lambda s: None)
        check("8. without t850: refused", False, "downscaled")
    except ValueError as e:
        check("8. without t850: refused, the reason named", "refused" in str(e) and "t850" in str(e), str(e))
    d, _ = fake_world(tmp / "lapse_ds", lapse=0.005)
    info = downscale.downscale(world_data.open_run(d), tmp / "lapse_ds_out", log=lambda s: None)
    means_ok(info, "synthetic with the model's lapse rate")
    check("8. downscaling uses the model's lapse rate", "model's lapse rate" in info["method"]["lapse"],
          info["method"]["lapse"])


def test_review(tmp):
    for ps0, name in [(60000.0, "0.6 bar"), (500000.0, "5 bar")]:
        d, _ = fake_world(tmp / f"p{ps0}", lapse=0.005, ps0=ps0)
        try:
            downscale.downscale(world_data.open_run(d), tmp / f"p{ps0}_out", log=lambda s: None)
            check(f"9. {name}: refused", False, "downscaled")
        except ValueError as e:
            check(f"9. {name}: refused with the reason", "refused" in str(e) and "lower troposphere" in str(e), str(e))
        except Exception as e:  # noqa: BLE001
            check(f"9. {name}: no crash", False, repr(e))
    d, _ = fake_world(tmp / "allland", heightmap=False, all_land=True)
    downscale.downscale(world_data.open_run(d), tmp / "allland_out", res=180 / 32, log=lambda s: None)
    land = np.load(tmp / "allland_out/land.npy")
    codes = np.load(tmp / "allland_out/koppen.npy")
    check("9. all-land run: land everywhere, classes everywhere", land.min() == 1.0 and codes.min() >= 0,
          f"land min {land.min()}, codes min {codes.min()}")


def test_koppen():
    rng = np.random.default_rng(1)
    n = 20000
    for nm in (12, 7, 1, 24):
        T = rng.uniform(-50, 40, (n, 1)) + rng.uniform(-25, 25, (n, 1)) * np.sin(2 * np.pi * np.arange(nm) / nm)[None]
        P = rng.lognormal(3.5, 1.5, (n, nm)) * (rng.random((n, 1)) > 0.1)
        v = koppen.classify_codes(T.T, P.T)
        s = np.array([koppen.CODE[koppen.classify(T[i], P[i])] for i in range(n)])
        bad = np.nonzero(v != s)[0]
        if nm != 24:
            check(f"5. classify_codes = classify, {nm} months", bad.size == 0, f"{bad.size} of {n} differ")
        else:
            half = nm // 2
            ties = []
            for i in bad:
                m = sorted(T[i, [(st + q) % nm for q in range(half)]].mean() for st in range(nm))
                ties.append(abs(m[-1] - m[-2]) <= 1e-12 * max(1.0, abs(m[-1])))
            check("5. 24 months: differences only at ties of the summer half", all(ties),
                  f"{bad.size} of {n} differ, all ties: {all(ties)}")
    # 6. the year
    p = 1800.0 / 12  # mm per twelfth of 365.25 days
    c = koppen.classify([27.0] * 12, [p] * 12)
    c6 = koppen.classify([27.0] * 3, [p] * 3)  # 3 months of a 6.1-day year: same rates per Earth month
    check("6. 27 °C, 1800 mm per 365.25 d is Af on a 365.25-day and a 6.1-day year", c == c6 == "Af", f"{c} {c6}")
    c1 = koppen.classify([27.0], [p])
    check("6. one-month calendar classifies from annual values", c1 == "Af", c1)


def test_real(root):
    runs = {"Earth x81": "q56/t42_gate_x81", "test world": "q50/records/testworld_s1",
            "TropoPlate": "q50/records/tropoplate_t42_year"}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for name, rel in runs.items():
            run = root / rel
            if not (run / "meta.json").exists():
                check(f"real run {name} present", False, str(run))
                continue
            w = world_data.open_run(run)
            h = np.asarray(w.heightmap())
            j, k = w.cells_of(*h.shape)
            lat = np.pi / 2 - np.pi * (np.arange(h.shape[0]) + 0.5) / h.shape[0]
            wt = np.broadcast_to(np.cos(lat)[:, None], h.shape).ravel()
            p = (j[:, None] * w.nlon + k[None, :]).ravel()
            num = np.bincount(p, weights=wt * (h.ravel() > 0), minlength=w.nlat * w.nlon)
            den = np.bincount(p, weights=wt, minlength=w.nlat * w.nlon)
            d = np.abs(num / den - w.land_fraction().ravel()).max()
            check(f"1. {name}: land share by cells_of = the model's land", d <= 1e-6, f"max diff {d:.2e}")
            del h
            info = downscale.downscale(w, tmp / name.replace(" ", "_"), log=print)
            means_ok(info, f"{name} {info['grid']['nlat']}x{info['grid']['nlon']}")
            for f in (tmp / name.replace(" ", "_")).glob("*.npy"):
                f.unlink()
            if name == "TropoPlate":
                info = downscale.downscale(w, tmp / "tp025", res=0.25, log=print)
                means_ok(info, "TropoPlate 0.25 degrees")
            if name == "Earth x81":
                T = w.monthly("tas") - 273.15
                P = w.monthly("precip") * koppen.EARTH_MONTH_S
                v = koppen.classify_codes(T, P)
                s = np.array([[koppen.CODE[koppen.classify(T[:, a, b], P[:, a, b])] for b in range(w.nlon)]
                              for a in range(w.nlat)])
                check("5. Earth model cells: classify_codes = classify", (v == s).all(),
                      f"{int((v != s).sum())} of {v.size} differ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true", help="also the real runs (about 5 min, 2 threads)")
    ap.add_argument("--runs-root", default=str(pathlib.Path(__file__).resolve().parents[1] / "out"))
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        test_synthetic(pathlib.Path(tmp))
        test_lapse(pathlib.Path(tmp))
        test_review(pathlib.Path(tmp))
    test_koppen()
    if a.real:
        test_real(pathlib.Path(a.runs_root))
    print(f"test_downscale: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
