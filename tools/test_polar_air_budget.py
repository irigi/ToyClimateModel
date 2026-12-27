"""polar_air_budget.py on made-up runs with known answers (python3 tools/test_polar_air_budget.py or pytest)."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import polar_air_budget as pab  # noqa: E402

A, G, CP, R = 6.371e6, 9.8, 1004.0, 287.0
KAPPA = R / CP
NAMES = ["gray_radiation", "large_scale_condensation", "shortwave", "advection_h", "advection_v", "adiabatic",
         "truncation", "semi_implicit", "hyperdiffusion", "energy_fixer", "time_filter"]


def make(d, transient, stationary, nlat=64, day=0, nlon=16, L=60):
    """Two samples: a mean meridional cell of zero divergence in total, a standing and a passing wave in v, omega, T."""
    mu, w = np.polynomial.legendre.leggauss(nlat)
    mu, w = mu[::-1], w[::-1]
    phi = np.arcsin(mu)
    half = np.linspace(0, 1, L + 1)
    sig = 0.5 * (half[1:] + half[:-1])
    ps = 1e5
    lam = 2 * np.pi * np.arange(nlon) / nlon
    c = np.cos(phi)
    # mass flux V cos = v0 sin(phi) cos^2(phi) cos(pi sigma); omega = p_s sigma-dot from continuity
    V = 3e5 * np.sin(phi) * c * np.cos(np.pi * sig)[:, None]
    dvdmu = 3e5 * (1 - 3 * mu**2) / A  # d(V cos)/d(a mu) / cos(pi sigma)
    W = -dvdmu * np.sin(np.pi * sig)[:, None] / np.pi
    T = 250 + 30 * c**2 * np.ones((L, 1)) + 40 * sig[:, None]
    ev, ew, et = c**2 * np.sin(np.pi * sig)[:, None], c**2 * np.sin(np.pi * sig)[:, None], c**2 * np.ones((L, 1))
    sums = np.zeros((6, L, nlat))
    maps = np.zeros((5, L, nlat, nlon))
    for sign in (1, -1):
        wave = (stationary + sign * transient) * np.cos(lam)
        x = [W[..., None] + 0.05 * ew[..., None] * wave, V[..., None] + 5e5 * ev[..., None] * wave,
             T[..., None] + 4 * et[..., None] * wave, np.zeros((L, nlat, nlon)), np.full((L, nlat, nlon), 0.001)]
        for i, y in enumerate(x):
            maps[i] += y
        for f in range(2):
            for k in range(3):
                sums[f * 3 + k] += (x[f] * x[2 + k]).mean(-1)
    amp = 0.5 * (stationary**2 + transient**2)
    # exact heating [K/s]
    fv, fw = 5e5 * 4 * c**4 * np.sin(np.pi * sig)[:, None] * amp, 0.05 * 4 * c**4 * np.sin(np.pi * sig)[:, None] * amp
    dfv = 5e5 * 4 * amp * np.sin(np.pi * sig)[:, None] * 5 * c**3 * mu / A / 1.0
    eddy = (dfv - 0.05 * 4 * c**4 * amp * np.pi * np.cos(np.pi * sig)[:, None] + KAPPA * fw / sig[:, None]) / ps
    dTdphi = -60 * c * mu
    mmc = (-V * dTdphi / A - W * 40 + KAPPA * T * W / sig[:, None]) / ps
    terms = np.zeros((len(NAMES), L, nlat, nlon))
    terms[NAMES.index("advection_h")] = (mmc + eddy)[..., None]
    terms[0] = -(mmc + eddy)[..., None]
    out = Path(d) / "climatology"
    out.mkdir(parents=True)
    for n, y in (("terms", terms), ("storage", np.zeros((L, nlat, nlon))), ("t", maps[2] / 2),
                 ("ps", np.full((nlat, nlon), ps)), ("ts", np.full((nlat, nlon), 270.0))):
        np.save(out / f"heat_{n}.npy", y)
    np.save(out / "sums_eflux_sigma_zonal.npy", sums)
    np.save(out / "sums_eflux_sigma_map.npy", maps)
    (out / "heat_budget.json").write_text(json.dumps({"terms": NAMES, "seconds": 2.0, "start_day": day, "end_day": day + 5, "sigma": list(sig),
                                                      "sigma_half": list(half), "lat_deg": list(np.degrees(phi))}))
    (out / "eflux.json").write_text(json.dumps({"count": 2}))
    (Path(d) / "meta.json").write_text(json.dumps({"planet": {"radius": A, "gravity": G, "cp": CP, "gas_constant": R},
                                                   "grid": {"weights": list(w)}}))
    return mmc * pab.DAY, eddy * pab.DAY


def check(transient, stationary, nlat):
    with tempfile.TemporaryDirectory() as d:
        mmc, eddy = make(Path(d) / "b0", transient, stationary, nlat)
        m = pab.Mean([Path(d) / "b0"])
        for lo, hi in ((80, 90), (60, 90), (30, 60), (0, 20)):
            r = lambda k: m.ring(m.r[k], lo, hi)
            big = np.abs(m.ring(eddy, lo, hi)).max() + 1e-9
            assert np.abs(r("mmc") - m.ring(mmc, lo, hi)).max() < 0.02 * max(np.abs(mmc).max(), 1e-3), (lo, "mmc")
            tra, sta = r("tra_h") + r("tra_v"), r("sta_h") + r("sta_v")
            if transient and not stationary:
                assert np.abs(sta).max() < 1e-9 and np.abs(tra - m.ring(eddy, lo, hi)).max() < 0.05 * big, (lo, "transient")
            if stationary and not transient:
                assert np.abs(tra).max() < 1e-9 and np.abs(sta - m.ring(eddy, lo, hi)).max() < 0.05 * big, (lo, "standing")
        # flux convergences move heat about, they make none
        assert abs((m.r["tra_h"] + m.r["sta_h"]).dot(m.w)).max() < 1e-9
        # layers add up to the column
        ring = pab.RINGS[1]
        parts = sum(m.layer("winds", ring, x) for x in pab.LAYERS[:-1])
        assert abs(parts - m.layer("winds", ring, pab.LAYERS[-1])) < 1e-9
        # two equal blocks: the same mean, no scatter
        make(Path(d) / "b1", transient, stationary, nlat, day=5)
        run = pab.Run(d)
        v, e = run.stat(lambda x: x.layer("eddy", ring, pab.LAYERS[2]))
        assert len(run.parts) == 2 and abs(v - m.layer("eddy", ring, pab.LAYERS[2])) < 1e-9 and e < 1e-9
        # a gap between blocks, or a cut one, is refused
        make(Path(d) / "b2", transient, stationary, nlat, day=11)
        try:
            pab.Run(d)
        except SystemExit:
            return
        raise AssertionError("gap between blocks accepted")


def test_split():
    for nlat in (32, 64):  # T21, T42
        check(1.0, 0.0, nlat)
        check(0.0, 1.0, nlat)
        check(0.7, 0.7, nlat)


def test_changed_runs():
    import polar_air_change as pac
    assert pac.words(2.5, 0.5, 2.0) == "carries a share" and pac.words(2.5, 1.0, 2.0) == "not shown"
    assert pac.words(1.5, 0.1, 2.0) == "acts, too small to count" and pac.words(-1.5, 0.1, 2.0) == "acts, too small to count"
    assert pac.words(-2.5, 0.1, 2.0) == "the wrong way" and pac.words(-2.5, 0.1, -2.3) == "carries a share"
    with tempfile.TemporaryDirectory() as d:
        for i in range(3):  # days 0-5, 5-10, 10-15
            make(Path(d) / f"b{i}", 0.0, 0.0, 32, day=5 * i)
            # block i: all air warmer by i, the air above sigma 0.4 by another 2 i
            f = Path(d) / f"b{i}/climatology/heat_t.npy"
            x = np.load(f) + i
            x[np.array(json.loads(f.with_name("heat_budget.json").read_text())["sigma"]) < 0.4] += 2 * i
            np.save(f, x)
        r, old = pab.Run(d, (5, 15)), pab.Run(d, (0, 10))
        assert len(r.parts) == 2 and r.all.period == [(5, 10), (10, 15)]
        v, e = pac.combine(pac.LOW, [(1, r), (-1, old)])
        assert abs(v - 1) < 1e-9 and abs(e - 0.5 * 2 ** 0.5) < 1e-9  # blocks 1, 2 against 0, 1
        v, e = pac.combine(pac.EXCESS, [(1, r), (-1, old)])  # the common warming drops out of X in each block
        assert abs(v - 2) < 1e-9 and abs(e - 2 ** 0.5) < 1e-9
        for bad in ((4, 15), (5, 14), (20, 30)):
            try:
                pab.Run(d, bad)
            except SystemExit:
                continue
            raise AssertionError(f"window {bad} accepted")


if __name__ == "__main__":
    test_split()
    test_changed_runs()
    print("ok")
