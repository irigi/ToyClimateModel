# Merlis & Schneider (2010): tidally locked Earth-like aquaplanets

Merlis, T. M., and T. Schneider (2010), *Atmospheric dynamics of Earth-like tidally locked
aquaplanets*, J. Adv. Model. Earth Syst. 2, 13, doi:10.3894/JAMES.2010.2.13. Read as arXiv:1001.5117
(submitted version, "JAMES-D"). Model details are referred to O'Gorman, P. A., and T. Schneider (2008),
*The hydrological cycle over a wide range of climates simulated with an idealized GCM*, J. Climate 21,
3815–3832 (read, Caltech repository PDF). Transcribed for the P7 scouting pass of 2026-12-13 (record, not
acceptance). Cases: `cases/bench/merlis_schneider2010/`.

## Configuration (paper sections in brackets)

| Item | Value | Source |
|---|---|---|
| Insolation | S_TOA = S0 max(0, cos φ cos(λ − λ0)), S0 = 1367 W m⁻², λ0 = 270°, no diurnal cycle, e = 0, obliquity 0 | M&S eq. 2.1 |
| LW optical depth | τ = τ0 (p/p0)⁴ + τ1 (p/p0), τ1 = 1.2, p0 = 10⁵ Pa; τ0 = (1/p1) ∫₀^ps q dp, p1 = 980 Pa | M&S eqs. 2.2–2.3 |
| SW | S = S_TOA exp(−τs σ²), τs = 0.22 | OGS08 eq. 3 |
| Surface | uniform albedo 0.38; roughness 5×10⁻³ m (momentum), 10⁻⁵ m (heat, moisture); gustiness 1 m s⁻¹ | M&S §2; OGS08 §2 |
| Slab ocean | 1 m, no horizontal transport | OGS08 §2 |
| Convection | Frierson (2007) quasi-equilibrium, RH 70 %, 2 h relaxation, "shallower" shallow convection | M&S §2; OGS08 §2 |
| Moisture | vapour–liquid only, constant L = 2.5×10⁶ J kg⁻¹, e0 = 610.78 Pa, T0 = 273.16 K, R_v = 461.5; no re-evaporation; no cloud radiative effects | M&S §2; OGS08 eq. 4 |
| Rotation | Ω_E = 7.292×10⁻⁵ s⁻¹ (rapid) and Ω_E/365 (slow) | M&S §2c |
| Resolution | T85, 30 σ levels; exponential cutoff filter above wavenumber 40, 1 h at the smallest scale | M&S §2 |
| Length | 4000 days, averages over the last 500 days (1 day = 86400 s) | M&S §2c |

## Key results (numbers as printed; figure values read off contour labels)

- Night-side surface temperature "does not fall below ∼240 K" in either simulation (abstract).
- Slow case: precipitation "≥ 40 mm/day" around the subsolar point; P > E within ∼15° of it (§3b).
  Day-side T_s mimics the insolation; free-tropospheric horizontal temperature variations small above
  ∼750 hPa (§3d, Fig. 9). Fig. 1 contour labels reach 300 K (day side) and 250 K (night side).
  Hadley cell ∼3× Earth's, reaching the pole; weak upper-level superrotation at the equator (§3c).
- Fast case: maximum T_s off the equator near ∼40° latitude, precipitation maximum near ∼15°; equatorial
  superrotation and high-latitude (∼65°) westerly jets (Figs. 6, 11; §4); global precipitation ∼10 % larger
  than in the slow case (§4b). Day–night contrasts "similar" in both cases.
- Figures read 2026-12-18 (arXiv:1001.5117v1 PDF; ±5 K readings): Fig. 1 fast, no 240 K contour near either pole
  (polar T_s 240–250 K); Fig. 13a (fast, antisolar section) near-surface air ~245–255 K at |φ| < 60° with closed 250 K
  inversion pockets, 260–270 K at σ 0.5–0.8 at low latitudes, 240–250 K near the poles; Fig. 9a (slow) near-surface just
  under 250 K, 270 K near σ 0.8 and 0.5. No surface flux is printed or plotted for the night side.
- **Energy carried into the night side, Fig. 10 left (p. 10 of arXiv:1001.5117v1), read 2026-12-22 before any model number was computed.** The curve is
  the vertical and meridional integral of the moist static energy flux divergence against longitude, in W m⁻². The night side (cos zenith ≤ 0) is the
  longitude half 0–180°, so the mean of the curve over 0–180° has the averaging area wanted. Read from the vector coordinates of the figure, not by eye:
  mean convergence 0–180° **239.9 W m⁻² (fast), 221.1 (slow)**; 180–360° −241.8 and −222.9; global mean 0.8 in both.
  By eq. 4.2 (p. 14: ∇·⟨u h⟩ = F_s + Q_rad, time mean) this equals the night-side outgoing longwave when storage is zero; the paper prints no OLR.
  - *Normalisation* (the caption says "integral", the unit is W m⁻²; my inference): it is the area-weighted meridional mean. The absorbed sunlight has a
    kink at the terminators; its slope jump would be 11.6–13.0 W m⁻² per degree for the area mean, 9.4–10.5 for a plain mean over latitude, 23–26 for
    ∫cos φ dφ; the curves have 11.4–12.3. The curve also integrates to zero over longitude, as an area mean must.
  - *Reading error e = 5 W m⁻²*, fixed before the comparison: the drawn line's full width is 4.8 W m⁻²; coordinate steps are 1.6, the global
    residual 0.8. A line graph has no contour interval; half its tick interval (125 W m⁻²) would make any comparison empty.
- No table of numbers in the paper; the substellar maximum, day/night means and jet speeds are only in figures.

## What the model can and cannot do (scouting)

- `scheme = "gray"` has τ = τ_eq [f_l σ + (1 − f_l) σ⁴] + `tau_q`·(vapour above, kg m⁻²). With f_l = 1,
  τ_eq = 1.2 and tau_q = g/p1 = 0.01001 the surface optical depth equals the paper's; the vertical shape of
  the vapour term follows the model's own humidity, not σ⁴ times the column. Closest approximation, not
  the paper's scheme.
  **Built 2026-12-18** (owner ruling 1, guide step C(2)): `[radiation] lw_form = "merlis_schneider"` (off by
  default) gives eq. 2.2 exactly: τ = τ_e (p/p0) + `tau_q` W (p/p0)⁴ with p = σ p_s, W the instantaneous column
  water ("a function of the model's instantaneous column water vapor concentration", §2b, reread from
  arXiv:1001.5117v1 the same day; τ1 = 1.2, p0 = 10⁵ Pa, p1 = 980 Pa confirmed). Cases `ms10_{fast,slow}_lwms_t21.toml`.
- Fixed roughness lengths: `z0_ocean = [5e-3, 1e-5]` (cases `ms10_*_z0_t21.toml`, 2026-12-18).
- SW absorption is along the slant path τ/μ0 in the model; vertical in OGS08.
- The SBM boundary-layer humidity trigger (`bl_trigger_rh`, 0.85) is not part of Frierson (2007); left at
  the model default.
