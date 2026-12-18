"""Tests of tools/make_atlas.py and of the loader's fallbacks for seasonless and flat worlds (P8 guide step 8).

RULE (written 2026-12-18 before the first run of this test):

1. Loader: a run with `months = ["all"]` and only `climatology/mean_<f>.npy` gives `monthly(f)` = the mean as
   [1][lat][lon]; a run without heightmap and without `orog`/`land` snapshots is flat (orography 0) with land 0
   (aquaplanet) or 1 (`all_land`), as `primitive/setup.rs`; a run with a heightmap and no snapshot still raises.
2. The atlas finishes (no exception) on three synthetic worlds: an Earth-like world with a heightmap and 12
   months; a tidally locked aquaplanet with one month and only mean maps; a dry all-land locked world
   without precipitation.
3. Its atlas.json lists every layer of ATLAS_LAYERS exactly once, each either "written" with files that
   exist, or "not available" with a reason that starts "layer not available" and is not empty.
4. On the world with a heightmap the temperature, precipitation, Köppen, elevation, Whittaker,
   biotemperature, snow line and river layers are written; on the locked aquaplanet the temperature
   and precipitation layers are written and the rivers are "not available" because there is no heightmap;
   on the dry world the precipitation layers are "not available" naming the field precip.
   (Amended after the first run on real worlds, 2026-12-18: on a world without land the land-only layers
   Köppen, Whittaker, biotemperature, glacier and glacier_possible are "not available" naming "no land";
   the first version listed all-sea files as written.)
6. (Added after the code review, 2026-12-18.) Making the atlas again into the same folder with a run whose
   downscaling now fails lists no fine layer as written (nothing of the earlier atlas counts); with
   `--no-geotiff` the elevation is written (`elev.npy`).
5. `--real`: the same checks 2-3 on Earth (q56/t42_gate_x81), the test world (q50/records/testworld_s1),
   the locked THAI Hab 1 aquaplanet (q46/runs/hab1_both) and the locked dry THAI Ben 1 (q39b/runs/ben1_land),
   read from `out/atlas/<name>/atlas.json` written by make_atlas (the atlases are made outside the test:
   about 10 min on the shared machine); and on Earth the layers of 4 are written.

Usage: .venv/bin/python -I tools/test_atlas.py [--real]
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
import make_atlas  # noqa: E402
import test_downscale as td  # noqa: E402
from world_data import MissingField, open_run  # noqa: E402

FAILS = []
EARTH_WRITTEN = ["temp_annual", "precip_annual", "koppen", "elevation", "whittaker", "biotemperature", "snow_line",
                 "river_discharge", "lake_depth", "water_class", "basins"]


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def locked(d, all_land=False, fields=("tas", "precip")):
    """A one-month (months = ["all"]) world without heightmap and without orog/land snapshots."""
    d, _ = td.fake_world(d, nmonths=1, heightmap=False, all_land=all_land, lapse=0.005,
                         orbit={"tidally_locked": True, "substellar_lon": 180.0, "obliquity": 0.0, "eccentricity": 0.0})
    for f in (d / "climatology").glob("monthly_*.npy"):
        name = f.name[len("monthly_"):]
        if name[:-4] in fields or name[:-4] not in ("tas", "precip"):
            np.save(d / "climatology" / f"mean_{name}", np.load(f)[0])
        f.unlink()
    for f in (d / "fields").glob("orog_*.npy"):
        f.unlink()
    m = json.loads((d / "meta.json").read_text())
    m["calendar"]["months"] = ["all"]
    m["calendar"]["year"] = 6.1 * 86400
    (d / "meta.json").write_text(json.dumps(m))
    return d


def add_land(d):
    """The land fraction snapshot a run with a heightmap saves (fake_world writes none)."""
    w = open_run(d)
    h = np.asarray(w.heightmap())
    jr, kc = w.cells_of(*h.shape)
    num = np.zeros((w.nlat, w.nlon))
    den = np.zeros((w.nlat, w.nlon))
    idx = (jr[:, None] * np.ones((1, h.shape[1]), int), kc[None, :] * np.ones((h.shape[0], 1), int))
    np.add.at(num, idx, (h > 0).astype(float))
    np.add.at(den, idx, 1.0)
    np.save(d / "fields/land_123456.npy", num / den)


def structure(name, atlas):
    names = [n for n, _, _ in make_atlas.ATLAS_LAYERS]
    rec = atlas["layers"]
    check(f"3. {name}: every layer listed once", sorted(rec) == sorted(names) and len(rec) == len(names),
          f"{atlas['written']} written, {atlas['not_available']} not available")
    bad = []
    root = pathlib.Path(atlas["_out"])
    for n, r in rec.items():
        if r["status"] == "written":
            if not r.get("files") or not all((root / f).exists() for f in r["files"]):
                bad.append(n)
        elif not (r["status"] == "not available" and r.get("why", "").startswith("layer not available")
                  and len(r["why"]) > len("layer not available: ")):
            bad.append(n)
    check(f"3. {name}: each written with its files, or not available with why", not bad, f"{bad}")


def run_atlas(run, out, **kw):
    a = make_atlas.make_atlas(run, out, log=lambda s: None, **kw)
    a["_out"] = str(out)
    return a


def test_synthetic(tmp):
    # 1. loader
    lk = locked(tmp / "locked")
    w = open_run(lk)
    tas = w.monthly("tas")
    check("1. one-month calendar: monthly = the mean as [1][lat][lon]", tas.shape == (1, w.nlat, w.nlon)
          and np.array_equal(tas[0], np.load(lk / "climatology/mean_tas.npy")), f"{tas.shape}")
    check("1. aquaplanet without snapshots: flat, land 0", not w.orography().any() and not w.land_fraction().any())
    dry = locked(tmp / "dry", all_land=True, fields=("tas",))
    wd = open_run(dry)
    check("1. all_land without snapshots: flat, land 1", not wd.orography().any() and (wd.land_fraction() == 1).all())
    hm, _ = td.fake_world(tmp / "hm", lapse=0.005)
    (hm / "fields/orog_123456.npy").unlink()
    try:
        open_run(hm).orography()
        check("1. a heightmap run without orog snapshot still raises", False)
    except MissingField:
        check("1. a heightmap run without orog snapshot still raises", True)
    # 2-4
    earth, _ = td.fake_world(tmp / "earth", lapse=0.005)
    add_land(earth)
    np.save(earth / "climatology/monthly_evap.npy", 0.5 * np.load(earth / "climatology/monthly_precip.npy"))
    a = run_atlas(earth, tmp / "atlas_earth", rivers_res=4.0)
    check("2. Earth-like world: the atlas finishes", True, f"{a['written']} written")
    structure("Earth-like", a)
    miss = [n for n in EARTH_WRITTEN if a["layers"][n]["status"] != "written"]
    check("4. Earth-like: the main layers are written", not miss, f"not written: {miss} "
          + "; ".join(a["layers"][n].get("why", "")[:80] for n in miss))
    cl = a["layers"]["water_class"].get("classes", {})
    check("4. atlas.json names the water classes (owner, question 128)", cl.get("1") == "lake"
          and cl.get("2") == "filled depression (floodplain or wetland, not lakes)", f"{cl}")
    a = run_atlas(lk, tmp / "atlas_locked", rivers_res=2.0)
    check("2. locked aquaplanet: the atlas finishes", True, f"{a['written']} written")
    structure("locked aquaplanet", a)
    ok = all(a["layers"][n]["status"] == "written" for n in ("temp_annual", "precip_annual")) and \
        "heightmap" in a["layers"]["river_discharge"]["why"] and \
        all("no land" in a["layers"][n].get("why", "") for n in make_atlas.LAND_ONLY)
    check("4. locked aquaplanet: temperature and precipitation written, rivers need a heightmap, no land layers", ok,
          a["layers"]["temp_annual"].get("why", "")[:100])
    a = run_atlas(dry, tmp / "atlas_dry", rivers_res=2.0)
    check("2. dry locked world: the atlas finishes", True, f"{a['written']} written")
    structure("dry locked world", a)
    why = a["layers"]["precip_annual"].get("why", "")
    check("4. dry world: precipitation not available, naming precip", a["layers"]["precip_annual"]["status"] == "not available"
          and "precip" in why, why[:100])


def test_review(tmp):
    earth, _ = td.fake_world(tmp / "earth", lapse=0.005)
    add_land(earth)
    np.save(earth / "climatology/monthly_evap.npy", 0.5 * np.load(earth / "climatology/monthly_precip.npy"))
    a = run_atlas(earth, tmp / "atlas", rivers_res=4.0, geotiff=False)
    r = a["layers"]["elevation"]
    check("6. --no-geotiff: elevation written as elev.npy", r["status"] == "written" and r["files"] == ["elev.npy"],
          f"{r}")
    (earth / "climatology/monthly_precip.npy").unlink()
    a = run_atlas(earth, tmp / "atlas", rivers_res=4.0)
    fine = ["temp_annual", "precip_annual", "koppen", "elevation", "whittaker", "biotemperature", "glacier_possible"]
    written = [n for n in fine if a["layers"][n]["status"] == "written"]
    check("6. a second atlas whose downscaling fails lists nothing of the first", not written
          and not (tmp / "atlas" / "tas_monthly.npy").exists(), f"written: {written}; downscale: "
          f"{a['steps']['downscale']['message'][:80]}")


def test_real(root):
    for name in ("t42_gate_x81", "testworld_s1", "hab1_both", "ben1_land"):
        f = root / name / "atlas.json"
        if not f.exists():
            check(f"5. {name}: atlas.json exists (run tools/make_atlas.py first)", False, str(f))
            continue
        a = json.loads(f.read_text())
        a["_out"] = str(root / name)
        check(f"5. {name}: the atlas finished", True, f"{a['written']} written, {a['not_available']} not available, "
                                                      f"{a['seconds']} s")
        structure(name, a)
        if name == "t42_gate_x81":
            miss = [n for n in EARTH_WRITTEN if a["layers"][n]["status"] != "written"]
            check("5. Earth: the main layers are written", not miss, f"not written: {miss}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--atlas-root", default="out/atlas")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        test_synthetic(pathlib.Path(t))
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        test_review(pathlib.Path(t))
    if a.real:
        test_real(pathlib.Path(a.atlas_root))
    print(f"test_atlas: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
