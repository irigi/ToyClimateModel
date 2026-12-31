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
| LW optical depth | τ = τ0 (p/p0)⁴ + τ1 (p/p0), τ1 = 1.2, p0 = 10⁵ Pa; τ0 = (1/p1) ∫₀^ps q dp, p1 = **98 Pa** (final version, p. 3; the submitted version prints 980 Pa) | M&S eqs. 2.2–2.3 |
| SW | S = S_TOA exp(−τs σ²), τs = 0.22 | OGS08 eq. 3 (M&S do not print the 0.22, see the last section) |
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
  τ_eq = 1.2 and tau_q = g/p1 = 0.01001 (980 Pa; 0.1001 with the published 98 Pa) the surface optical depth equals the paper's; the vertical shape of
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

## Set-up comparison, read afresh (2026-12-22; before any code or run of the "paper" cases)

Read: M&S = arXiv:1001.5117v1, §2 and §2a–c (its pages 2–3); OGS08 = O'Gorman & Schneider (2008) §2 (journal pages 3816–3817).
M&S p. 2: "Other model details can be found in O'Gorman and Schneider (2008)", except the radiation; so an OGS08 choice counts as
printed unless M&S replace it. "Ours" = `ms10_{fast,slow}_lwms_t21.toml` on main b9c3a30, with the config echo of the saved fast run;
code paths are under `crates/toyclim-core/src/`. This table was made by reading only; nothing was built or run.

### Printed and different

| # | Choice | Printed (page) | Ours, code | What it needs |
|---|---|---|---|---|
| D1 | Shortwave path | S = S_TOA exp(−τ_s σ²): vertical, no zenith angle (OGS08 p. 3817, eq. 3) | exp(−Δτ/μ₀), μ₀ ≥ 0.05: `physics/radiation/gray.rs:245,250` | small key; none exists |
| D2 | Water phases | only vapour–liquid, constant L (M&S p. 2; OGS08 p. 3817) | L_f = 3.34e5 J/kg, condensate below 273.15 K part snow: `physics/condensation.rs:101–130`, used by condensation, convection, fall and surface; `saturation = "liquid"` changes the curve only | small key; `Condensable::without_fusion` exists, but only the TJ16 bundle uses it (`physics/registry.rs:196`) |
| D3 | q from vapour pressure | the relation is **not** approximated (OGS08 p. 3816, footnote 1), so q = εe/(p − (1−ε)e) | q = εe/p on the liquid curve: `physics/condensation.rs:149`. By arithmetic at 1000 hPa: ours 1.4 % lower at 300 K, 0.015 % at 240 K | small key; `ifs_mixed` has the exact relation but another curve |
| D4 | Deep convection, enthalpy closure | where drying outweighs warming (P_q > P_T) the humidity time scale is lengthened; no shift of the reference temperature there (OGS08 p. 3817) | uniform shift of T_ref in every deep case, Frierson (2007): `physics/convection.rs:442` | small key; none exists |
| D5 | Convection trigger | the scheme is Frierson (2007) except D4 (OGS08 p. 3817); no humidity trigger is printed | `bl_trigger_rh` = 0.85 by default: `physics/convection.rs:430` | existing key, `bl_trigger_rh = 0` |
| D6 | **Virtual temperature** | "We take account of the effect of water vapor on the density of air (virtual temperature effect)" (OGS08 p. 3817) | not in the dynamics: hydrostatic and pressure-gradient terms use T (`primitive/tendencies.rs:207–208`, `primitive/vertical.rs:97`, `physics/condensation.rs:3`); only the boundary layer has it. By arithmetic T_v − T = 3.3 K at 300 K, 80 % humidity, 1000 hPa and 0.03 K at 240 K | **more than a small key**: a change of the dynamical core; SPEC.md §9.6 lists it under P11, which needs the owner's go-ahead |
| D7 | Water-vapour advection | finite-volume scheme (OGS08 p. 3817) | semi-Lagrangian with a global fixer: `primitive/semi_lagrangian.rs` | **more than a small key**: a new transport scheme |
| D8 | Sub-grid filter | exponential cutoff filter on wavenumbers > 40, 1 h at the smallest resolved scale (M&S p. 2) | ∇⁸ on all wavenumbers, 2.4 h at the truncation: `spectral/ops.rs:33` | new key; the values belong to T85: at T21 no wavenumber is above 40, at T42 two are. M&S p. 2: most features are similar at T42 or with other filters; p. 11: superrotation is sensitive to both |
| D9 | Averaging | last 500 of 4000 days; dissipation adjusted in the first 3000 (M&S p. 3) | fast days 365–1460, slow 365–1095 | case file only |
| D10 | Resolution, levels | T85, 30 unequal σ levels (M&S p. 2) | T21/T42, 26 levels | listed, not part of the step (ruling 1) |

### Printed, but the words allow more than one reading

| # | Choice | Printed (page) | Ours, code | Remark |
|---|---|---|---|---|
| A1 | Gustiness | "an additive gustiness term of 1 m s⁻¹ in surface velocities" (OGS08 p. 3817); no formula | (u² + v² + 1²)^½: `physics/boundary_layer.rs:186–187` | read as \|v\| + 1 the exchange speed is higher by 41 % at 1 m/s, 18 % at 5 m/s, 9 % at 10 m/s, the same at 0. Not decided here |

### Printed and the same

| Choice | Printed (page) | Ours, code |
|---|---|---|
| Insolation | S0 max(0, cos φ cos(λ − 270°)), 1367 W m⁻², e = 0, obliquity 0 (M&S p. 2, eq. 2.1) | same: `system/orbit.rs:205` |
| Longwave optical depth | eqs. 2.2–2.3, τ₁ 1.2, p₀ 10⁵ Pa, p₁ **98 Pa** (final version, p. 3; submitted version 980 Pa) | same since 2026-12-31: `lw_form = "merlis_schneider"`; `tau_q` 0.1001 against g/p₁ = 0.10006 (0.04 %); before, 0.01001 |
| Shortwave optical depth | τ_s = 0.22, σ² (OGS08 p. 3817) | same value (the path is D1) |
| Surface albedo | 0.38, reflected light leaves directly (M&S p. 2; OGS08 p. 3817) | same |
| Roughness | 5e-3 m momentum, 1e-5 m heat and moisture (M&S p. 2) | same: `z0_ocean` |
| Ocean | 1 m, no heat transport (OGS08 p. 3816); water unlimited (M&S p. 2) | same |
| Convection | 70 %, 2 h, "shallower" (M&S p. 2; OGS08 p. 3817) | same values |
| Saturation vapour pressure | L 2.5e6, R_v 461.5, e₀ 610.78 Pa, T₀ 273.16 K (OGS08 p. 3817, eq. 4) | same: `physics/condensation.rs:101` (the step to q is D3) |
| Large-scale condensation | at 100 %; no re-evaporation; no liquid kept (OGS08 p. 3817; M&S p. 2) | same |
| Clouds | no radiative effect (M&S p. 2) | same |
| Column mass | unchanged by rain and evaporation (OGS08 p. 3817, footnote 2) | same: `mass_fixer` keeps the dry mass, water is a tracer |
| Boundary layer, type | k-profile similar to Troen & Mahrt (1986), height computed (OGS08 p. 3817) | same type, Frierson et al. (2006) form: `physics/boundary_layer.rs` |
| Rotation | 7.292e-5 s⁻¹ and 1/365 of it (M&S p. 3) | 7.29197e-5 s⁻¹ and 1/365 |

### Not printed in either paper: listed, not matched

- The stability functions. OGS08 p. 3817 prints only "Monin–Obukhov similarity theory", allowing an unstable layer (footnote 1);
  ours are the fits of Louis (1979), `physics/surface_flux.rs:91`. The exchange under stable air stays as it is (ruling 3).
- The constants of the k-profile (critical Richardson number, surface-layer fraction); the σ values of the 30 levels.
- R_d, c_p, planet radius, mean surface pressure, heat capacity of the slab's water. g appears only in a scale estimate
  (9.8 m s⁻², M&S p. 3; ours 9.80616).
- Time step, time filter, sponge at the top (ours σ < 0.02, 1 day), energy fixer, heating by friction, initial state of M&S.

Not read for this table: Frierson (2007) itself; D4 and D5 rest on what OGS08 print about it and on our code's own description.

### After the rulings on questions 231 and 232 (2026-12-22, before any run)

Frierson (2007), *The dynamics of idealized convection schemes and their effect on the zonally averaged tropical circulation*, J. Atmos.
Sci. 64, 1959–1976, doi:10.1175/JAS3935.1, §2 read (the author's copy, atmos.uw.edu/~dargan/papers/f07a.pdf; the journal site refused the download).

- **D4 can be written from print.** Frierson p. 1961, eqs. 1–6: δq = −(q − q_ref)/τ, δT = −(T − T_ref)/τ, P_q and P_T their column integrals (P_T times c_p/L);
  deep convection where both are positive; T_ref shifted uniformly so that P_T = P_q. OGS08 p. 3817: where the enthalpy change of the humidity
  adjustment is the greater one, the humidity time scale is lengthened instead. So for P_q > P_T > 0: τ_q = τ P_q/P_T, no shift, precipitation P_T;
  for P_T ≥ P_q the shift stays.
- **D5 confirmed:** the criterion is P_T > 0 and P_q > 0 (p. 1961); no humidity trigger.
- **D6 has a second part, found here:** Frierson's reference profile is a "virtual pseudoadiabat", the vapour of parcel and environment counts in the
  buoyancy (p. 1962). Ours compares temperatures (`physics/convection.rs`, CAPE loop). It is the same physics as D6, so it is listed with it and not corrected.
- **Built** (general, off by default): D1 `[radiation] sw_path = "vertical"`; D2 `[moisture] phases = "vapour_liquid"`; D3 `[moisture] saturation =
  "liquid_exact"`; D4 `[convection] deep_closure = "lengthen_tau_q"`. By the case file: D5 `bl_trigger_rh = 0`, D9 4000 days, last 500 averaged.
- **Cases:** `ms10_{fast,slow}_paper_{t21,t42}.toml`. Listed and not corrected: D6, D7, D8, D10, A1.

### Deformation radius against the grid (arithmetic, a record; it decides nothing)

Equator: L = (c/β)^½, the definition M&S print (p. 11, with c from the Brunt–Väisälä frequency; they give ∼10° for the fast case). At 45°: L = c/f, the
usual definition with the same c (not from the paper). N from the mean potential temperature between σ 0.85 and 0.25, H = R T/g of the same
layer, from the zonal means of the old T21 runs `ms10_{fast,slow}_lwms` (|φ| < 10° and 35–55°). M&S do not print how c follows from N, so both
c = N H and c = N H/π (first baroclinic mode of a layer of depth H) are given.

| case | N [s⁻¹] | H [km] | c = N H: equator, 45° | c = N H/π: equator, 45° |
|---|---|---|---|---|
| fast | 0.018 | 7.9 | 22° (2490 km), 12° (1360 km) | 13° (1400 km), 3.9° (430 km) |
| slow | 0.016 | 7.8 | larger than the planet | larger than the planet |

| | T21 | T42 | T85 (paper) |
|---|---|---|---|
| grid spacing at the equator | 5.6° (625 km) | 2.8° (313 km) | 1.4° (156 km) |
| half of the shortest wavelength, 180°/M | 8.6° (953 km) | 4.3° (477 km) | 2.1° (235 km) |

In the fast case the equatorial radius spans at least two T21 grid cells; the smaller mid-latitude value (3.9°) is below the T21 spacing, 1.4 T42 cells and 2.8 T85 cells.
## Turbulent exchange under stable air: the cited sources beside ours (read 2026-12-22; differences only, no change)

M&S name O'Gorman & Schneider (2008, "OGS08", doi:10.1175/2007JCLI2065.1, Caltech repository PDF) for the model details, and that paper
names Frierson et al. (2006, "FHZ06", J. Atmos. Sci. 63, 2548–2566, doi:10.1175/JAS3753.1, GFDL PDF). OGS08 footnote 1 (p. 3816) says its GCM
differs from FHZ06 "by using a Monin–Obukhov scheme that allows for an unstable boundary layer" and in "several differences in parameter values".
OGS08 prints no stability function, no critical Richardson number and no diffusivity formula. So the formulas below are FHZ06's; that M&S used
the same ones on the stable side is **not established** by what these papers print. Ri_a = bulk Richardson number between surface and lowest level z_a.

| | M&S / OGS08 (printed) | FHZ06 (printed) | ours (`crates/toyclim-core/src/physics/`) |
|---|---|---|---|
| Surface exchange, stable | "Drag coefficients are calculated using Monin–Obukhov similarity theory", no formula (OGS08 p. 3817) | C = κ² ln(z_a/z₀)⁻² (1 − Ri_a/Ri_c)² for 0 < Ri_a < Ri_c; C = 0 for Ri_a > Ri_c; Ri_c = 1 (eqs. 13–14, Table 1, p. 2552) | Louis (1979): C = C_N / (1 + 4.7 Ri_a)², no cutoff (`surface_flux.rs` 38, 96, 102–112). Ratio to neutral, FHZ06 / ours: Ri_a 0.1: 0.81 / 0.46; 0.3: 0.49 / 0.17; 0.5: 0.25 / 0.089; 1: 0 / 0.031 |
| Gustiness in the surface wind | 1 m s⁻¹, "additive" (OGS08 p. 3817) | none (p. 2553) | 1 m s⁻¹, added in quadrature (`boundary_layer.rs` 186–187; default `surface_flux.rs` 76); also in Ri(z) (`boundary_layer.rs` 218) |
| Boundary-layer height h | "dynamically determined" (OGS08 p. 3817) | lowest height where Ri(z) = g z [Θ_v(z) − Θ_v(z_a)] / Θ_v(z_a) / v(z)² exceeds Ri_c (eq. 16, p. 2553) | the same with Ri_c = 1 (`boundary_layer.rs` 213–225) |
| Diffusivity for z < f_b h, stable | "k-profile scheme, similar to that of Troen and Mahrt (1986)" (OGS08 p. 3817) | K_b = κ u_a √C z [1 + (Ri/Ri_c) ln(z/z₀) / (1 − Ri/Ri_c)]⁻¹ (eq. 20, p. 2553) | the same form (`boundary_layer.rs` 228–239), but u_a √C holds the Louis C above; 0 for Ri_a ≥ 1 |
| Diffusivity for f_b h < z < h | not printed | K_b(f_b h) (z/f_b h) [1 − (z − f_b h)/((1 − f_b) h)]² (eq. 18, p. 2553) | the same, f_b = 0.1 (`boundary_layer.rs` 240–248) |
| Diffusivity above h | not printed | zero: K goes "to zero at the top of the boundary layer" (p. 2553) | zero (`background_k` = 0, `boundary_layer.rs` 58, 250) |

**The difference on the stable side:** for the same Ri_a our surface exchange coefficient is 1.7 to 2.9 times smaller than FHZ06's between Ri_a 0.1 and
0.5, equal near 0.8, and above 1 it keeps about 3 % of the neutral value where FHZ06 has no exchange at all. √C in K carries the same difference
(a factor 0.59–0.76 between 0.1 and 0.5). The height rule, the profile and the zero above h are the same.

## The published version differs from the one we transcribed (added 2026-12-30)

Everything above was read in the *submitted* manuscript (arXiv:1001.5117v1). The *final* paper (J. Adv. Model. Earth Syst. 2, Art. 13, in final form 14 June 2010; open copy at the Caltech repository, record vhdgr-khw60) was read on 2026-12-30:
- **p1 = 98 Pa** (p. 3, below eq. 2.4), not 980 Pa. `tau_q` = g/p1 would be 0.1001 per kg m^-2; all `ms10_*` cases had 0.01001 on that day.
  **Corrected on 2026-12-31** (owner, question 425) in the judged cases `ms10_{fast,slow}_paper_{t21,t42}`. The old settings are kept as `ms10_{fast,slow}_paper_980pa_{t21,t42}`, "the 980 Pa case". The older test cases (`_t21`, `_z0_`, `_lwms_`, `_heat_`, `_night_*`) keep 0.01001: they document runs that were made with it.
- Eq. 2.2 (p. 2) gives the sunlight as S_TOA exp[-(p/p0)^2] without the factor 0.22; the paper's own outgoing longwave (new lower row of Fig. 1) does not fit that, so 0.22 of O'Gorman & Schneider (2008) is kept as the likely value.
- Slab of 5 m of water (p. 2; ours 1 m); eq. 2.4 has the mixing ratio r (ours q); time step 200 s (ours 10 and 15 min at T42); 1 day = 86400 s as before. **Not decided, not changed.**
- New: outgoing longwave maps (Fig. 1), equatorial wind averaged over the depth against rotation (Fig. 14; -7.1 m/s for the fast case), day-night contrast against rotation (Fig. 15).

### The three open differences: where they come from and how large they are (2026-12-31; nothing changed)

**The 0.22 in the sunlight comes from O'Gorman & Schneider (2008) alone.**

| text | sunlight in the air |
|---|---|
| OGS08, p. 3817, eq. 3 | S = S_TOA exp(-tau_s sigma^2), "where tau_s = 0.22" |
| M&S submitted (arXiv:1001.5117v1) | no equation; p. 2 sends the reader to OGS08 for "other model details" |
| M&S published, p. 2, eq. 2.2 | S(p) = S_TOA exp[-(p/p0)^2], p0 = 10^5 Pa: no factor, so a depth of 1 at the ground |

Absorbed sunlight = S_TOA [1 - 0.38 exp(-tau)] (albedo 0.38, reflected light leaves directly). Calculated, W/m2; the globe with 0.22 also **measured** in the T42 run with 98 Pa: 237.5 (air 67.5, ground 170.0), largest value 949.8.

| | incoming | with 0.22: air + ground = total | published eq. 2.2: air + ground = total | change |
|---|---|---|---|---|
| globe | 341.75 | 67.5 + 170.0 = **237.5** | 216.0 + 77.9 = **294.0** | **+56.5** |
| substellar point | 1367 | 270.0 + 680.2 = **950.1** | 864.1 + 311.8 = **1175.9** | **+225.8** |

- **The case by the published eq. 2.2** would be `tau_sw = 1.0` instead of 0.22, no other key. The planet absorbs 24 % more, but the ground gets 54 % less: expected (not calculated): weaker evaporation and rain on the day side and more stable air. The planet's emission temperature rises from 254.4 to 268.3 K (calculated). What the ground does was not calculated.
- **The paper's own figure speaks against it (inferred).** In a steady climate the outgoing longwave equals the absorbed sunlight. In Fig. 1 (published, by eye) the highest line is 250 W/m2 in the slow case and 280 in the fast one, with lines every 10. So no place reaches 260 and 290, and a mean of 294 is impossible; 237.5 fits. The factor seems to be missing in print. The authors have not confirmed this.

**Slab, 5 m published (p. 2), 1 m ours (from OGS08, p. 3816):** the sunlight never changes, so the depth acts only through weather. Its adjustment time grows from about 9 to 15 days to 46 to 77 (estimate, radiation alone). Mean T_s: **warmer by at most about 0.1 K (globe) and 0.3 K (ring and coldest point)**. This is an estimate, 1.5 var(T_s)/T_s from the measured spread of 50 snapshots (4.7 K globe, 6.6 K ring); an effect through the exchange with the air is not in it.

**Mixing ratio r (published eq. 2.4), specific humidity q ours:** r = q/(1 - q) is larger, so the depth of the vapour grows by **0.9 % over the globe, at most 1.7 %, 0.04 % in the ring** (measured on five saved states of the 98 Pa run). Warmer by **about 0.03 K** (estimate: ten times the depth gave the planet +6.3 K, taken as logarithmic).

Tests and the run proposed: [investigation-item1.md](../plans/investigation-item1.md).
