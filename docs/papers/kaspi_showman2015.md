# Kaspi & Showman (2015): terrestrial exoplanets over a wide range of parameters

Kaspi, Y., and A. P. Showman (2015), *Atmospheric dynamics of terrestrial exoplanets over a wide range
of orbital and atmospheric parameters*, ApJ 804, 60. Read as arXiv:1407.6349v2 (19 pages; equations
checked on the rendered page 4; figure values read off the rendered Figs. 8, 14, 15).
Transcribed for the P7 scouting pass of 2026-12-13 (record, not acceptance).
Cases: `cases/bench/kaspi_showman2015/`.

## Configuration (§2.1)

| Item | Value |
|---|---|
| Dynamics | FMS spectral, T42 (up to T170 for fast rotation), 30 σ levels, top full level 0.46 % of p_s; ∇⁸ hyperdiffusion, 12 h at the smallest scale |
| LW | gray two-stream, τ = [f_l σ + (1 − f_l) σ⁴][τ_e + (τ_p − τ_e) sin²θ], τ_e = 8.4, τ_p = 2.2, f_l = 0.2 (eq. 8); σ_SB = 5.6734×10⁻⁸ |
| SW | R_s = S0/4 [1 + Δ_s/4 (1 − 3 sin²θ)] exp(−τ_s σ²), S0 = 1360 W m⁻², Δ_s = 1.2, τ_s = 0.08 (eq. 10); "perpetual equinox" |
| Surface | slab 1 m, c_po = 3989 J kg⁻¹ K⁻¹, ρ = 1035 kg m⁻³, albedo 0.35; roughness 5×10⁻³ (momentum), 10⁻⁵ m (heat, moisture); gustiness 1 m s⁻¹; no clouds, sea ice, snow |
| Moisture | vapour–liquid only, L = 2.5×10⁶, e0 = 610.78 Pa, T0 = 273.16 K, R_v = 461.5 |
| Convection | Betts–Miller-like, 2 h, RH 70 % |
| Gas | R_d = 287, c_p = 1004 J kg⁻¹ K⁻¹ |
| Length | spin-up ≥ 1500 days, averages over ≥ 1500 days |
| Mass sweep (§3.3) | p_s 0.1–100 bar, all else as the reference, **no convection scheme**, optical thickness unchanged (depends only on σ) |

## Key numbers (read off figures unless stated)

- Reference (text, §2.2): Hadley cells to nearly 30°, jet ≈ 30 m s⁻¹ at 45° and 200 hPa.
- Fig. 8a, equator-to-pole T_s difference against rotation rate: ≈ 40 K at Ω_E, ≈ 36 K at Ω_E/4,
  ≈ 29 K at Ω_E/8, ≈ 59 K at 4 Ω_E (read off the plot, ±1 K). Fig. 8b: eddy MSE transport peak
  ≈ 5.4 PW at Ω_E.
- Fig. 15c (mass sweep, no convection): equator-to-pole T_s difference ≈ 46 K at 0.3 bar, ≈ 42 K at
  1 bar, ≈ 37 K at 3 bar. Fig. 14b: equatorial T_s ≈ 295 K (0.3 bar), ≈ 301 K (1 bar), ≈ 305 K (3 bar).

## What the model can and cannot do (scouting)

- No prescribed insolation profile: the P2 form with Δ_s = 1.2 (136 W m⁻² at the poles) cannot be
  set; perpetual equinox with daily-mean insolation (`diurnal = false`, obliquity 0) gives 0 at the poles.
  This biases the equator-to-pole difference upward; recorded as a problem.
- SW absorption along the slant path in the model; fixed roughness not settable (Charnock).
- Since 2026-12-15 (owner decision on questions 39 and 42, ruling 6): `[orbit] p2_insolation = 1.2` sets the
  eq. 10 profile at the top (442 W m⁻² equator, 136 poles) and `[boundary_layer] z0_ocean = [5e-3, 1e-5]` the
  roughness; used in `cases/bench/kaspi_showman2015/ks15_rot1_p2_t21.toml` and `ks15_rot8th_p2_t21.toml`.
- Since 2026-12-17 (physics review 2026-12, finding 2; owner ruling 2 of that day): without a
  diurnal cycle the slant path uses the insolation-weighted daily-mean cos zenith (π/4 at the equator,
  falling towards the poles) in place of a fixed 0.5. The scouting numbers of the seven gray cases
  without the P2 profile (`ks15_p03_t21`, `ks15_p03_iso_t21`, `ks15_p1_iso_t21`, `ks15_p3_t21`,
  `ks15_p3_iso_t21`, `ks15_rot1_t21`, `ks15_rot8th_t21`) were made
  with the fixed 0.5 and are not rerun; they are records, not accepted results. On `ks15_rot1_t21`
  (days 60–120) the change is −3.3 W m⁻² absorbed globally (−6.9 at 0–30°, +5.6 at 60–90°) and
  −1.5 K at the polar surface. The two P2 runs keep 0.5 and stay valid.
