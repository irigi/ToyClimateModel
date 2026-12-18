"""Tests of tools/orographic.py, Smith & Barstad (2004), and of `downscale.py --orographic` (P8 guide step 4).

RULE (written 2026-12-18 before the first run of this test; the paper's numbers are in orographic.py):

1. The paper's single ridge (Fig. 3; the guide: "peak within 5 %"): the triangle ridge, A = 500 m, U = 15 m/s,
   N_m = 0.005 s⁻¹, H_w = 2500 m, C_w = ρ_Sref Γ_m/γ = 7.4e-3 × 6.5/5.8, τ_c = τ_f = 1000 s, hydrostatic (13),
   truncated (40) with P_∞ = 0. Maximum 2.96 mm/h for a = 15 km and 2.33 mm/h for a = 40 km, each within 5 %;
   the first within 3 km of the crest ("close to the hilltop"), the second on the windward slope between 20 and
   5 km before the crest ("about two-thirds of the way toward the hill crest", 13 km). Also the raw upslope rate
   of the figure (no dynamics, no delays): 15 and 5.6 mm/h to 1 %.
2. (50): over a sinusoid, hydrostatic, the amplitude of P over that of the raw upslope source is
   [(1 + Ĥ²)(1 + β_c²)(1 + β_f²)]^−½, to 1e-6 (Ĥ = 1, β_c = β_f = 3: the paper's 0.1 × 1/√2).
3. With N_m = 0, H_w = 0 and τ = 0, P = C_w U ∂h/∂x, the upslope model (3), to 1e-6 of its maximum.
4. The appendix: Γ_m averaged over the first km is "about" −9, −8, −7, −6, −5 K/km at 253 … 293 K (within
   0.75 K/km); γ = −4 K/km, T_0 = 273 K give N_m = 0.0104 s⁻¹ (within 5 %), Γ_m/γ = 1.75 (within 0.1) and
   H_w = 3.4 km (within 0.1 km). γ ≥ −1 K/km is raised to −1 K/km, N_m² < 0 gives 0, both reported.
5. The windows on the sphere: on a uniform world (one parameter set), a Gaussian hill (a = 30 km, 1000 m) at
   45°N under a westerly gives the single-plane solution to 2 % of its maximum (the plane solved once, large),
   the windward side wet and the lee side with P ≤ 0; the blending weights add to 1 (a flat world gives 0).
   Also at 47.5°N (halfway between two windows' centres) and 67.5°N (added before their first run in the test;
   measured by hand first: 0.54 % and 1.71 %).
   (Amended after the first run, two faults of the test, not of the code: (2) took the largest of 64 samples for
   the amplitude (−1e-3, a sampling error), now the Fourier amplitude; (5) solved the plane with dx at 47.5°,
   while the window that holds the hill is centred at 45°: 5.6 %; now at 45°.)
6. `downscale.py --orographic` on a fake run (test_downscale.fake_world with u850, v850, ps): the precipitation
   cell means are still the model's to 1e-6, and on a hill under a westerly the fine field is wetter on the
   west slope than on the east slope in the hill's cell; without u850 it stops, naming the field.
   Added after the code review: a failed `--orographic` leaves the earlier outputs of the folder untouched and no
   temporary file; a world of sea under a rippled model orography gets no orographic term.

Usage: .venv/bin/python -I tools/test_orographic.py
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import downscale as ds  # noqa: E402
import orographic as o  # noqa: E402
import test_downscale as td  # noqa: E402
from world_data import MissingField, open_run  # noqa: E402

FAILS = []
CW_FIG3 = 7.4e-3 * 6.5 / 5.8


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def ridge(a, hyd=True, tau=1000.0, nm=0.005, hw=2500.0):
    dx = 100.0
    x = (np.arange(20000) - 10000) * dx
    h = 500.0 * np.maximum(1 - np.abs(x) / a, 0)[None, :]
    P = o.precip_plane(h, dx, dx, 15.0, 0.0, CW_FIG3, hw, nm, tau, tau, hydrostatic=hyd)[0]
    return x, np.maximum(P, 0.0) * 3600.0


def test_paper():
    for a, want, lo, hi in ((15e3, 2.96, -3e3, 3e3), (40e3, 2.33, -20e3, -5e3)):
        x, P = ridge(a)
        i = int(P.argmax())
        check(f"1. Fig. 3, a = {a / 1e3:.0f} km: maximum {want} mm/h within 5 %, at the place the text gives",
              abs(P[i] / want - 1) <= 0.05 and lo <= x[i] <= hi, f"{P[i]:.3f} mm/h ({P[i] / want - 1:+.1%}) at "
              f"{x[i] / 1e3:+.1f} km")
        _, Pn = ridge(a, hyd=False)
        print(f"     (non-hydrostatic (12): {Pn.max():.3f} mm/h)")
        raw = CW_FIG3 * 15.0 * 500.0 / a * 3600.0
        check(f"1. Fig. 3, a = {a / 1e3:.0f} km: raw upslope rate", abs(raw / (15.0 if a < 2e4 else 5.6) - 1) <= 0.01,
              f"{raw:.2f} mm/h")
    # 2. (50)
    U, nm, hw, tau = 10.0, 0.01, 1000.0, 1000.0  # Ĥ = 1
    lam = 2 * np.pi * U * tau / 3.0  # β = 3
    n = 64
    dx = lam / n
    x = np.arange(n) * dx
    h = 100.0 * np.cos(2 * np.pi * x / lam)[None, :]
    P = o.precip_plane(h, dx, dx, U, 0.0, 1e-3, hw, nm, tau, tau, hydrostatic=True)[0]
    raw = 1e-3 * U * 100.0 * 2 * np.pi / lam
    want = ((1 + 1.0) * (1 + 9.0) * (1 + 9.0)) ** -0.5
    got = 2 * np.abs(np.fft.rfft(P)[1]) / n / raw  # the amplitude (the largest sample misses it by up to 1.2e-3)
    check("2. (50): sinusoid efficiency", abs(got - want) <= 1e-6 * max(want, 1e-12) + 1e-6 * want,
          f"{got:.6f} vs {want:.6f}")
    # 3. the upslope model
    dx = 500.0
    xx = (np.arange(4096) - 2048) * dx
    yy = (np.arange(256) - 128) * dx
    hh = 800.0 * np.exp(-(xx[None, :] ** 2 + yy[:, None] ** 2) / 20e3 ** 2)
    P = o.precip_plane(hh, dx, dx, 12.0, 0.0, 5e-3, 0.0, 0.0, 0.0, 0.0)
    up = 5e-3 * 12.0 * np.gradient(hh, dx, axis=1)
    # the spectral derivative is exact; compare with the analytic one
    upa = 5e-3 * 12.0 * hh * (-2 * xx[None, :] / 20e3 ** 2)
    err = np.abs(P - upa).max() / np.abs(upa).max()
    check("3. N_m = H_w = τ = 0: the upslope model (3)", err <= 1e-6, f"{err:.1e} (finite difference: "
          f"{np.abs(up - upa).max() / np.abs(upa).max():.1e})")
    # 4. the appendix
    worst = max(abs(o.moist_adiabatic_1km(t, 1e5) * 1e3 - want) for t, want in
                ((253, -9), (263, -8), (273, -7), (283, -6), (293, -5)))
    check("4. Γ_m over the first km within 0.75 K/km of the paper's", worst <= 0.75, f"worst {worst:.2f} K/km")
    q = o.parameters(273.0, -4e-3, 1e5)
    ok = abs(q["nm"] / 0.0104 - 1) <= 0.05 and abs(q["gamma_m"] / q["gamma"] - 1.75) <= 0.1 and abs(q["hw"] - 3400) <= 100
    check("4. γ = −4 K/km, 273 K: N_m, Γ_m/γ, H_w", ok,
          f"N_m {q['nm']:.4f}, ratio {q['gamma_m'] / q['gamma']:.2f}, H_w {q['hw']:.0f} m")
    q1 = o.parameters(283.0, 0.5e-3, 1e5)
    q2 = o.parameters(300.0, -9.5e-3, 1e5)
    check("4. inversion raised to −1 K/km, moist-unstable N_m = 0, reported",
          q1["gamma"] == -1e-3 and q1["clipped"] and q2["nm"] == 0.0 and q2["clipped"], f"{q1['clipped']} {q2['clipped']}")


def test_windows():
    for la0 in (45.0, 47.5, 67.5):  # a window's centre, halfway between two, and far north
        test_window(la0)


def test_window(la0):
    res = 1.0 / 12
    nlat = int(180 / res)
    lat = np.radians(90 - (np.arange(nlat) + 0.5) * res)
    lon_deg = (np.arange(2 * nlat) + 0.5) * res
    R = 6.371e6
    lo0 = 100.0
    rows = np.abs(np.degrees(lat) - la0) < 6
    cols = np.abs(lon_deg - lo0) < 6
    dh = np.zeros((nlat, 2 * nlat))
    LA, LO = np.meshgrid(np.degrees(lat[rows]), lon_deg[cols], indexing="ij")
    ky = R * np.radians(LA - la0)
    kx = R * np.cos(np.radians(la0)) * np.radians(LO - lo0)
    dh[np.ix_(rows, cols)] = 1000.0 * np.exp(-(kx ** 2 + ky ** 2) / 30e3 ** 2)
    par = {"U": 10.0, "V": 0.0, "cw": 5e-3, "hw": 2500.0, "nm": 0.005}
    P, n = o.orographic_month(dh, lat, res, lambda la, lo: par, R)
    # the plane, once, large, with the same dx (the windows use dx at their central latitude: 45° here)
    dy = R * np.radians(res)
    sub = dh[np.ix_(rows, cols)]
    big = np.zeros((1024, 1024))
    big[:sub.shape[0], :sub.shape[1]] = sub
    Pp = o.precip_plane(big, dy * np.cos(np.radians(la0)), dy, **par)[:sub.shape[0], :sub.shape[1]]
    Pw = P[np.ix_(rows, cols)]
    err = np.abs(Pw - Pp).max() / np.abs(Pp).max()
    west = Pw[(np.abs(ky) < 10e3) & (kx < -10e3) & (kx > -40e3)]
    east = Pw[(np.abs(ky) < 10e3) & (kx > 20e3) & (kx < 50e3)]
    check(f"5. {la0}°N: windows on the sphere = the single plane, to 2 % of its maximum", err <= 0.02,
          f"{err:.2%} ({n} windows); the window's dx at its central latitude")
    check(f"5. {la0}°N: westerly: windward wet, lee P <= 0", west.max() > 0 and east.max() <= 0,
          f"west max {west.max() * 3600:.2f} mm/h, east max {east.max() * 3600:.2f}")
    P0, _ = o.orographic_month(np.zeros_like(dh), lat, res, lambda la, lo: par, R)
    check("5. a flat world: 0", np.abs(P0).max() == 0.0)


def test_downscale():
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as t:
        tmp = pathlib.Path(t)
        d, h = td.fake_world(tmp / "w", lapse=0.005)
        w = open_run(d)
        shape = (12, w.nlat, w.nlon)
        np.save(d / "climatology/monthly_u850.npy", np.full(shape, 10.0))
        np.save(d / "climatology/monthly_v850.npy", np.zeros(shape))
        np.save(d / "climatology/monthly_ps.npy", np.full(shape, 9.5e4))
        w = open_run(d)
        info = ds.downscale(w, tmp / "o", res=None, orographic_term=True, log=lambda *a: None)
        err = info["cell_mean_check"]["float64"]["precip_rel"]
        check("6. --orographic: precipitation cell means kept to 1e-6", err <= 1e-6, f"{err:.1e}")
        pr = np.load(tmp / "o/precip_monthly.npy").mean(axis=0)
        elev = np.load(tmp / "o/elev.npy")
        # the highest pixel's row: west of the peak vs east of it, within 5 pixels
        j, i = np.unravel_index(np.argmax(elev), elev.shape)
        wv, ev = pr[j, max(i - 5, 0):i].mean(), pr[j, i + 1:i + 6].mean()
        check("6. a westerly: the west slope wetter than the east slope", wv > ev, f"{wv:.1f} vs {ev:.1f} mm")
        check("6. the parameters are recorded", "orographic" in info and len(info["orographic"]["per_month"]) == 12)
        # the sea: a world of sea under a rippled model orography gets no term (code review)
        nl = 64
        latf = np.pi / 2 - np.pi * (np.arange(nl) + 0.5) / nl
        rip = 300.0 * np.cos(5 * w.lon)[None, :] * np.ones((w.nlat, 1))
        z = np.zeros((nl, 2 * nl))
        gen = o.world_term(w, lambda r0, r1: (z[r0:r1], z[r0:r1]), rip, np.full((12, w.nlat, w.nlon), 0.0065),
                           latf, 180.0 / nl)
        m, P, st = next(gen)
        check("6. sea under a rippled model orography: no term", np.abs(P).max() == 0.0 and st["windows"] == 0,
              f"{st['windows']} windows")
        before = np.load(tmp / "o/precip_monthly.npy").copy()
        (d / "climatology/monthly_u850.npy").unlink()
        try:
            ds.downscale(open_run(d), tmp / "o", orographic_term=True, log=lambda *a: None)
            check("6. without u850: stops naming it", False)
        except MissingField as e:
            check("6. without u850: stops naming it", "u850" in str(e), str(e)[:70])
        after = np.load(tmp / "o/precip_monthly.npy")
        check("6. ... and the earlier outputs are untouched, no temporary file left (code review)",
              np.array_equal(before, after) and not (tmp / "o/orographic_term.tmp.npy").exists())


def main():
    test_paper()
    test_windows()
    test_downscale()
    print(f"test_orographic: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
