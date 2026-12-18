"""Linear orographic precipitation of Smith & Barstad (2004) for the P8 downscaling (SPEC.md 9.4.9, guide step 4).

Smith, R. B., and I. Barstad, 2004: A linear theory of orographic precipitation. J. Atmos. Sci. 61, 1377–1391
(`out/papers/smith2004.pdf`, read from the rendered pages; the text layer garbles the formulas). Transcribed:

- (49) P̂(k, l) = C_w i σ ĥ(k, l) / [(1 − i m H_w)(1 + i σ τ_c)(1 + i σ τ_f)], σ = U k + V l, the intrinsic frequency;
  ĥ is the terrain's Fourier transform. P(x, y) is the inverse transform (6).
- (12) m(k, l) = [((N_m² − σ²)/σ²)(k² + l²)]^½, "the proper root must be taken to satisfy a decay or radiation
  condition": for σ² > N_m², m is positive imaginary (decay); otherwise m is real with the sign of σ (radiation;
  the hydrostatic limit (13) is m = (N_m/|σ|)(k² + l²)^½ sgn σ).
- (40) P_trun = max(P + P_∞, 0): P includes the background P_∞; the truncation stands for downslope evaporation.
- Appendix: (A1) ρ_S = e_s(T)/(R_v T); (A4) H_w = −R_v T_ref²/(L γ); (A9) C_w = ρ_Sref Γ_m/γ; (A13)
  N_m² = (g/T)(γ − Γ_m), with γ the environmental and Γ_m the moist-adiabatic lapse rate, both dT/dz (negative).
  The paper: L = 2.5e6 J/kg, R_v = 461 J/(kg K); "positive values of γ are not allowed"; Γ_m averaged over the first
  kilometre is about −9, −8, −7, −6, −5 K/km at T_0 = 253, 263, 273, 283, 293 K; γ = −4 K/km and T_0 = 273 K give
  N_m = 0.0104 s⁻¹, Γ_m/γ = 1.75, H_w = 3.4 km.
- Time constants τ_c (conversion) and τ_f (fallout): "estimates range from 200 to 2000 s"; every worked example of
  the paper (Fig. 3, Table 5, Fig. 5, section 7) uses τ_c = τ_f = 1000 s.
- Fig. 3 (the test case): a triangle ridge, A = 500 m, half-width a = 15 km and 40 km, U = 15 m/s,
  N_m = 0.005 s⁻¹, T_0 = 280 K, γ = −5.8 K/km so Γ_m = −6.5 K/km, ρ_Sref = 7.4 g m⁻³, H_w = 2500 m,
  τ_c = τ_f = 1000 s, S_∞ = 0, hydrostatic (13). Maxima: 2.96 mm/h (a = 15 km), 2.33 mm/h (a = 40 km).
- (50) for a sinusoid, hydrostatic: PE = [(1 + Ĥ²)(1 + β_c²)(1 + β_f²)]^−½, Ĥ = N_m H_w/U, β = U k τ.

Choices (stated; not the paper's):
- On a world: the terrain is the *unresolved* relief, the fine elevation minus the model's orography interpolated
  bilinearly (the model already rains on the relief it resolves; the prototype did the same), on land; 0 at sea
  (land share < 0.5), where the model's spectrally filtered orography is ripple, not relief (code review).
- The parameters are uniform per tile, as the theory assumes: the monthly 850 hPa wind (u850, v850), T_0 = tas,
  γ = −Γ with Γ the model's own lapse rate (`tools/lapse_rate.py`), and p = ps, each the tile mean of the model's
  values. Γ_m is the pseudo-adiabatic lapse rate (the standard formula, with the model's q_s, c_p, R_d, g)
  averaged over the first kilometre of ascent from T_0, p, as the paper averages it: N_m is then the model's own moist stability, as SPEC asks (the guide: "fixed at 0.005 s⁻¹; SPEC asks for
  the model's"). Where (A13) gives N_m² < 0 (moist-unstable), N_m = 0 (irrotational limit, the weakest
  condensation the transfer function allows); where γ ≥ −1 K/km (inversions; Table 3's range is −1 to −7 K/km)
  γ = −1 K/km. Both are counted.
- Tiles: 10° windows on a stride of 5°, each solved on a local plane (dx at the window's central latitude) with a
  5° margin of terrain on every side, whose outer half is tapered to the mean, so that the transform's periodic
  copies stay away from the window; blended with triangular weights, which add up to 1 between windows.
  Poleward of 80° nothing is added. The parameters are the model's values interpolated to the window's centre.
- τ_c = τ_f = 1000 s. The model itself has none: its condensate falls out in one step (question 129).
"""
import numpy as np

import pet

L_WATER = pet.L_WATER  # J/kg; the paper's L, and the model's
R_VAPOR = pet.R_VAPOR  # J/(kg K); the paper: 461
TAU_C = 1000.0  # s, the paper's worked examples
TAU_F = 1000.0
GAMMA_MAX = -1.0e-3  # K/m: the weakest environmental lapse rate allowed (Table 3's range ends at −1 K/km)


def moist_adiabatic(t, p, cp=1004.64, rd=287.04, g=9.80665, latent=L_WATER, rv=R_VAPOR):
    """Γ_m = dT/dz of saturated (pseudo-adiabatic) ascent [K/m, negative]: −g (1 + L r_s/(R_d T)) /
    (c_p + L² r_s ε/(R_d T²)), with r_s the saturation mixing ratio (the standard formula; not the paper's)."""
    eps = rd / rv
    e, _ = pet.esat_water(t)
    rs = eps * e / np.maximum(p - e, 1.0)
    return -g * (1 + latent * rs / (rd * t)) / (cp + latent * latent * rs * eps / (rd * t * t))


def moist_adiabatic_1km(t0, p0, cp=1004.64, rd=287.04, g=9.80665, steps=20):
    """Γ_m as the paper uses it, "averaged over the first kilometer" [K/m]: the temperature change of a saturated
    parcel lifted 1 km from (T_0, p_0), hydrostatic, midpoint steps."""
    t, p, dz = float(t0), float(p0), 1000.0 / steps
    for _ in range(steps):
        tm = t + 0.5 * dz * moist_adiabatic(t, p, cp, rd, g)
        pm = p * np.exp(-g * 0.5 * dz / (rd * t))
        t, p = t + dz * moist_adiabatic(tm, pm, cp, rd, g), p * np.exp(-g * dz / (rd * tm))
    return (t - t0) / 1000.0


def parameters(t0, gamma, p, cp=1004.64, rd=287.04, g=9.80665):
    """C_w [kg m-3], H_w [m], N_m [s-1] by (A1), (A4), (A9), (A13) from T_0 [K], the environmental lapse rate γ
    = dT/dz [K/m] and the surface pressure p [Pa]. Returns a dict; `clipped` says what was limited."""
    gm = moist_adiabatic_1km(t0, p, cp, rd, g)
    clipped = []
    if gamma > GAMMA_MAX:
        clipped.append(f"gamma {gamma * 1e3:.2f} K/km raised to {GAMMA_MAX * 1e3:.0f}")
        gamma = GAMMA_MAX
    rho_s = float(pet.esat_water(t0)[0]) / (R_VAPOR * t0)  # (A1)
    hw = -R_VAPOR * t0 * t0 / (L_WATER * gamma)  # (A4)
    cw = rho_s * gm / gamma  # (A9)
    n2 = g / t0 * (gamma - gm)  # (A13)
    if n2 < 0:
        clipped.append(f"N_m^2 {n2:.2e} set to 0")
        n2 = 0.0
    return {"cw": float(cw), "hw": float(hw), "nm": float(np.sqrt(n2)), "gamma_m": float(gm), "gamma": float(gamma),
            "rho_s": rho_s, "clipped": clipped}


def transfer(k, l, U, V, cw, hw, nm, tau_c=TAU_C, tau_f=TAU_F, hydrostatic=False):
    """The factor of (49) that multiplies ĥ: C_w i σ / [(1 − i m H_w)(1 + i σ τ_c)(1 + i σ τ_f)], m by (12) or (13)."""
    sigma = U * k + V * l
    kk = k * k + l * l
    with np.errstate(divide="ignore", invalid="ignore"):
        if hydrostatic:
            m = nm * np.sqrt(kk) / np.abs(sigma) * np.sign(sigma) + 0j
        else:
            m2 = (nm * nm - sigma * sigma) * kk / (sigma * sigma)
            m = np.where(m2 >= 0, np.sign(sigma) * np.sqrt(np.abs(m2)) + 0j, 1j * np.sqrt(np.abs(m2)))
        f = cw * 1j * sigma / ((1 - 1j * m * hw) * (1 + 1j * sigma * tau_c) * (1 + 1j * sigma * tau_f))
    return np.where(sigma == 0, 0.0, f)


def precip_plane(h, dx, dy, U, V, cw, hw, nm, tau_c=TAU_C, tau_f=TAU_F, hydrostatic=False):
    """The untruncated orographic P [kg m-2 s-1] of (49) on a plane: h[y][x] with row 0 at the *north* edge, x
    eastward; dx, dy in m; U eastward, V northward. The caller pads h with enough flat ground (the transform is
    periodic)."""
    ny, nx = h.shape
    k = 2 * np.pi * np.fft.fftfreq(nx, dx)[None, :]
    l = -2 * np.pi * np.fft.fftfreq(ny, dy)[:, None]  # rows run southward
    return np.real(np.fft.ifft2(np.fft.fft2(h) * transfer(k, l, U, V, cw, hw, nm, tau_c, tau_f, hydrostatic)))


def orographic_month(dh, lat, res_deg, params_at, radius, latmax=80.0):
    """Untruncated orographic P [kg m-2 s-1] on an equirectangular map dh[lat][lon] (row 0 north, periodic in
    longitude; lat the rows' latitudes in radians). Windows of 2s × 2s pixels (s = 5°) on a stride of s, each
    solved on a plane of 4s × 4s (a margin of s around it, tapered to the window's mean at the outer edge, so that
    the transform's periodic copies do not touch the window) with the parameters params_at(lat_c, lon_c) returns
    for the window's centre ({U, V, cw, hw, nm}, or None for nothing), blended with triangular weights that add
    up to 1. Rows poleward of `latmax` get 0. Returns P and the number of windows solved."""
    nlat, nlon = dh.shape
    s = max(int(round(5.0 / res_deg)), 4)
    out = np.zeros((nlat, nlon))
    wsum = np.zeros((nlat, nlon))
    tri = 1.0 - np.abs(np.arange(2 * s) + 0.5 - s) / s
    ramp = np.ones(4 * s)
    ramp[: s // 2] = np.sin(0.5 * np.pi * (np.arange(s // 2) + 0.5) / (s // 2)) ** 2  # the outer half of the margin
    ramp[-(s // 2):] = ramp[: s // 2][::-1]
    taper = ramp[:, None] * ramp[None, :]
    dy = radius * np.radians(res_deg)
    n = 0
    for r0 in range(-s, nlat, s):
        rows_w = np.arange(r0, r0 + 2 * s)
        ok = (rows_w >= 0) & (rows_w < nlat)
        if not ok.any():
            continue
        latc = 90.0 - (r0 + s) * res_deg
        if abs(latc) > latmax:
            continue
        rows_p = np.clip(np.arange(r0 - s, r0 + 3 * s), 0, nlat - 1)
        dx = dy * max(np.cos(np.radians(latc)), 0.05)
        for c0 in range(0, nlon, s):
            cols_p = np.arange(c0 - 2 * s, c0 + 2 * s) % nlon
            sub = dh[np.ix_(rows_p, cols_p)]
            if not np.any(sub != 0):
                continue
            p = params_at(np.radians(latc), np.radians(c0 * res_deg))
            if p is None:
                continue
            m = sub.mean()
            P = precip_plane((sub - m) * taper, dx, dy, p["U"], p["V"], p["cw"], p["hw"], p["nm"])[s:3 * s, s:3 * s]
            cols_w = np.arange(c0 - s, c0 + s) % nlon
            w = (tri[:, None] * tri[None, :])[ok]
            out[np.ix_(rows_w[ok], cols_w)] += w * P[ok]
            wsum[np.ix_(rows_w[ok], cols_w)] += w
            n += 1
    return np.where(wsum > 0, out / np.maximum(wsum, 1e-12), 0.0), n


def world_term(world, elev_rows, orog, gam, lat, res_deg, log=print):
    """The orographic term on the fine grid of a run, per month [kg m-2 s-1], as a generator of (month, P, stats).

    elev_rows(r0, r1) gives the fine elevation; orog the model orography; gam the model lapse rate [month][lat][lon]
    in K/m (positive: cooling with height). Needs monthly u850, v850, tas, ps (MissingField otherwise)."""
    import downscale as ds  # noqa: PLC0415 (downscale imports this module)

    nlat = lat.size
    nlon = 2 * nlat
    lon = 2 * np.pi * (np.arange(nlon) + 0.5) / nlon
    cwts = ds.lon_weights(world.nlon, lon)
    fields = {f: world.monthly(f) for f in ("u850", "v850", "tas", "ps")}  # first: a missing field stops here
    dh = np.empty((nlat, nlon))
    for r0 in range(0, nlat, 256):
        r1 = min(r0 + 256, nlat)
        elev, land = elev_rows(r0, r1)
        # land only: over the sea the model's filtered orography is spectral ripple, not relief
        dh[r0:r1] = np.where(land >= 0.5, elev - ds.bilinear(orog, ds.lat_weights(world.lat, lat[r0:r1]), cwts), 0.0)
    planet = world.meta.get("planet", {})
    cp = float(planet.get("cp", 1004.64))
    rd = float(planet.get("gas_constant", 287.04))
    g = float(planet.get("gravity", 9.80665))
    for m in range(len(world.months)):
        stats = {"nm": [], "hw": [], "cw": [], "clipped_gamma": 0, "clipped_nm": 0}

        def at(la, lo, m=m):
            lw = ds.lat_weights(world.lat, np.array([la]))
            cw1 = ds.lon_weights(world.nlon, np.array([lo]))
            v = {f: float(ds.bilinear(x[m], lw, cw1)[0, 0]) for f, x in fields.items()}
            gm = float(ds.bilinear(gam[m], lw, cw1)[0, 0])
            q = parameters(v["tas"], -gm, v["ps"], cp, rd, g)
            stats["nm"].append(q["nm"])
            stats["hw"].append(q["hw"])
            stats["cw"].append(q["cw"])
            stats["clipped_gamma"] += any(c.startswith("gamma") for c in q["clipped"])
            stats["clipped_nm"] += any(c.startswith("N_m") for c in q["clipped"])
            return {"U": v["u850"], "V": v["v850"], "cw": q["cw"], "hw": q["hw"], "nm": q["nm"]}

        P, n = orographic_month(dh, lat, res_deg, at, world.radius)
        yield m, P, {"windows": n, "nm_median": float(np.median(stats["nm"])) if n else None,
                     "hw_median_m": float(np.median(stats["hw"])) if n else None,
                     "cw_median": float(np.median(stats["cw"])) if n else None,
                     "gamma_raised_to_-1K_per_km": stats["clipped_gamma"], "nm_set_to_0": stats["clipped_nm"]}
