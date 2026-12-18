"""Tests of tools/pet.py (Priestley & Taylor 1972) and the P/PET layer of tools/layers.py (P8, owner ruling 7).

RULE (written 2026-12-18 before the first run of this test):

1. The paper's numbers: s/(s+γ) at 1000 hPa is 0.56 ± 0.01 at 10 °C and 0.82 ± 0.015 at 35 °C. The wider
   margin at 35 °C is the latent heat: the model's L is constant (2.5e6 J/kg), the paper's falls with
   temperature; with L = 2.42e6 J/kg (35 °C) the value is within 0.005 of 0.82.
   (Amended after the first run: the last claim failed, 0.8296. L alone moves 0.834 to 0.830; the rest is s from
   the exact q_s rather than the psychrometric form s = ε (de_s/dT)/p: with both, 0.824, the check now made.)
2. The saturation curve is the model's liquid-water one: e_s(273.16 K) = 611.21 Pa exactly; s = ∂q_s/∂T equals
   a centred finite difference of q_s to 1e-6 relative, at 250, 280, 300 and 320 K and 500, 1000 hPa.
3. Single column: PE = 1.26 s/(s+γ) A / L for A = 100 W m-2, to 1e-12 relative; A < 0 gives PE = 0; PE rises
   with temperature and falls with pressure at fixed A.
4. The layer on a synthetic run (tools/test_downscale.py fake_world with shf, lhf, ts, ps): P/PET on land
   equals the annual precipitation over the annual PE recomputed here, to 1e-6 relative, NaN at sea; without
   shf it is "not available", naming shf; without a land snapshot,
   naming land (added after the code review).

Usage: .venv/bin/python -I tools/test_pet.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import layers  # noqa: E402
import pet  # noqa: E402
import test_downscale as td  # noqa: E402
from world_data import open_run  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def qsat(t, p, rd=287.04):
    eps = rd / pet.R_VAPOR
    e, _ = pet.esat_water(t)
    return eps * e / (p - (1 - eps) * e)


def main():
    r10, r35 = float(pet.pt_ratio(283.15, 1e5)), float(pet.pt_ratio(308.15, 1e5))
    check("1. s/(s+γ) at 10 °C = 0.56 ± 0.01", abs(r10 - 0.56) <= 0.01, f"{r10:.4f}")
    check("1. s/(s+γ) at 35 °C = 0.82 ± 0.015", abs(r35 - 0.82) <= 0.015, f"{r35:.4f}")
    r35l = float(pet.pt_ratio(308.15, 1e5, latent=2.42e6))
    _, de = pet.esat_water(308.15)
    s_psy = (287.04 / pet.R_VAPOR) * de / 1e5
    r35p = float(s_psy / (s_psy + 1004.64 / 2.42e6))
    check("1. L(35 °C) = 2.42e6 J/kg and s = ε (de_s/dT)/p: within 0.005 of 0.82", abs(r35p - 0.82) <= 0.005,
          f"{r35p:.4f} (L alone: {r35l:.4f})")
    check("2. e_s(273.16 K) = 611.21 Pa", float(pet.esat_water(273.16)[0]) == 611.21)
    worst = 0.0
    for t in (250.0, 280.0, 300.0, 320.0):
        for p in (5e4, 1e5):
            h = 1e-3
            fd = (qsat(t + h, p) - qsat(t - h, p)) / (2 * h)
            eps = 287.04 / pet.R_VAPOR
            e, de = pet.esat_water(t)
            q = qsat(t, p)
            s = q * de / e * (1 + (1 - eps) * q / eps)
            worst = max(worst, abs(s / fd - 1))
    check("2. s = finite difference of q_s to 1e-6", worst <= 1e-6, f"{worst:.1e}")
    a = 100.0
    want = 1.26 * pet.pt_ratio(293.15, 9e4) * a / pet.L_WATER
    got = float(pet.pe_mass(a, 293.15, 9e4))
    check("3. PE = 1.26 s/(s+γ) A/L", abs(got / want - 1) <= 1e-12, f"{got * 3.15576e7:.1f} mm/yr")
    check("3. A < 0: PE = 0", float(pet.pe_mass(-50.0, 293.15, 9e4)) == 0.0)
    check("3. PE rises with T, falls with p", pet.pe_mass(a, 300.0, 9e4) > pet.pe_mass(a, 290.0, 9e4)
          and pet.pe_mass(a, 290.0, 6e4) > pet.pe_mass(a, 290.0, 9e4))
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        tmp = pathlib.Path(t)
        d, _ = td.fake_world(tmp / "w", lapse=0.005)
        w = open_run(d)
        rng = np.random.default_rng(3)
        shape = (12, w.nlat, w.nlon)
        land = np.zeros((w.nlat, w.nlon))
        land[:, : w.nlon // 2] = 1.0
        np.save(d / "fields/land_123456.npy", land)
        for name, v in [("shf", rng.uniform(-20, 60, shape)), ("lhf", rng.uniform(0, 120, shape)),
                        ("ts", rng.uniform(260, 310, shape)), ("ps", rng.uniform(6e4, 1.02e5, shape))]:
            np.save(d / f"climatology/monthly_{name}.npy", v)
        w = open_run(d)
        out = tmp / "out"
        out.mkdir()
        rec = layers.p_pet_layer(w, out, {})["p_pet"]
        got = np.load(out / "p_pet.npy").astype(float)
        pe = pet.pe_mass(w.monthly("shf") + w.monthly("lhf"), w.monthly("ts"), w.monthly("ps")).mean(axis=0)
        pr = np.maximum(w.monthly("precip").mean(axis=0), 0.0)
        want = np.where(land >= 0.5, pr / pe, np.nan)
        ok = rec["status"] == "written" and np.allclose(got[land >= 0.5], want[land >= 0.5], rtol=1e-6) \
            and np.isnan(got[land < 0.5]).all()
        check("4. P/PET on land = P / PE; NaN at sea", ok, f"median {np.nanmedian(got):.3f}")
        (d / "climatology/monthly_shf.npy").unlink()
        rec = layers.p_pet_layer(open_run(d), out, {})["p_pet"]
        check("4. without shf: not available, naming shf", rec["status"] == "not available" and "shf" in rec["why"],
              rec.get("why", "")[:80])
        json.dumps(rec)
        np.save(d / "climatology/monthly_shf.npy", rng.uniform(-20, 60, shape))
        for f in (d / "fields").glob("land_*.npy"):
            f.unlink()
        rec = layers.p_pet_layer(open_run(d), out, {})["p_pet"]
        check("4. without a land snapshot: not available, naming land", rec["status"] == "not available"
              and "land" in rec["why"], rec.get("why", "")[:80])
    print(f"test_pet: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
