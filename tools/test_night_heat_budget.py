"""Known answers for tools/night_heat_budget.py: a run without some schemes, regions, residual, slab balance.

Usage: python3 tools/test_night_heat_budget.py
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import night_heat_budget as nb


def test_regions_terms_and_slab(tmp_path):
    nlat, nlon, l = 32, 64, 3
    c = tmp_path / "climatology"
    c.mkdir()
    mu = np.polynomial.legendre.leggauss(nlat)[0][::-1]
    lat, lon = np.degrees(np.arcsin(mu)), 360 * np.arange(nlon) / nlon
    names, diag = ["gray_radiation", "shortwave", "advection_h"], ["rsds", "rlds", "rlus", "shf", "lhf", "sfc_net",
                                                                  "olr", "asr", "prsn"]
    sec, dts = 864000.0, 0.5
    seconds = 2 * sec
    meta = {"terms": names, "diag": diag, "steps": 720, "seconds": seconds, "sigma": [0.2, 0.5, 0.9],
            "sigma_half": [0.0, 0.4, 0.8, 1.0], "lat_deg": lat.tolist(), "lon_deg": lon.tolist()}
    (c / "heat_budget.json").write_text(json.dumps(meta))
    (tmp_path / "meta.json").write_text(json.dumps(
        {"planet": {"gravity": 10.0, "cp": 1000.0}, "config": {"surface": {"mixed_layer_depth": 1.0}, "orbit": {"substellar_lon": 270.0}}}))
    g3 = np.ones((l, nlat, nlon))
    terms = np.stack([-2 * g3, 0 * g3, 1 * g3]) / nb.DAY
    ts = 250 + 0 * g3[0]
    ts[5, 16] = 220.0  # night (90 E)
    ts[6, 48] = 100.0  # day (270 E): must not be chosen
    snow, slab = 2e-6, nb.RHO_C * dts / sec
    flux = dict(rsds=0, rlds=200, rlus=180, shf=-3, lhf=1, sfc_net=22, olr=220, asr=0, prsn=snow)
    save = lambda n, x: np.save(c / f"{n}.npy", x)
    save("heat_terms", terms)
    save("heat_storage", -0.9 * g3 / nb.DAY)
    save("heat_t", 240 * g3)
    save("heat_diag", np.stack([flux[d] * g3[0] for d in diag]))
    save("heat_ts", ts)
    save("heat_ts_first", ts)
    save("heat_ts_last", ts + dts)
    save("heat_ps", 1e5 * g3[0])
    r = nb.Run(tmp_path, None)
    assert np.allclose(r.mean(r.b["resid"], "night side"), 0.1)
    assert np.allclose(r.mean(r.b["conv"], "night side"), 0.0)
    w = r.weights["night side"]
    assert (w[0] > 0).sum() == 33 and w[0, 0] > 0 and w[0, 32] > 0
    assert r.coldest == (lat[5], lon[16])
    assert (r.weights["antisolar 30-50"].sum(1) > 0).sum() == 8 and (r.weights["antisolar 0-20"].sum(0) > 0).sum() == 3
    s = nb.surface(r, "night side")
    assert np.isclose(s["sw_abs"], 0) and np.isclose(s["sfc_resid"], 22 - nb.L_F * snow - slab)
    # -2 K/day through the whole column of 1e5 Pa
    assert np.isclose(r.mean((r.b["lw"] * r.wm2).sum(0), "night side"), -2 * 1000 * 1e5 / 10 / nb.DAY)
    nb.report(r, [])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        test_regions_terms_and_slab(Path(d))
    print("ok")
