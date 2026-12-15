# THAI: TRAPPIST-1 Habitable Atmosphere Intercomparison

- Protocol: Fauchez, T. J., et al. (2020), *TRAPPIST-1 Habitable Atmosphere Intercomparison (THAI):
  motivations and protocol version 1.0*, Geosci. Model Dev. 13, 707–716 (read, journal PDF).
- Part I (dry): Turbet, M., et al. (2022), Planet. Sci. J. 3, 211 (read, arXiv:2109.11457v2).
- Part II (moist): Sergeev, D. E., et al. (2022), Planet. Sci. J. 3, 212 (read, arXiv:2109.11459v2).

Transcribed for the P7 scouting pass of 2026-12-13 (record, not acceptance). Cases: `cases/bench/thai/`.

## Planet and star (Fauchez Table 1; Turbet / Sergeev Table 1)

Star 2600 K BT-Settl spectrum, Fe/H = 0. a = 0.02928 AU; orbital = rotation period 6.1 d; obliquity 0;
e = 0; S = 900 W m⁻²; radius 5798 km (Turbet) / 5797 km (Sergeev); g = 9.12 m s⁻²
(Fauchez: 0.910 R⊕, 0.930 g⊕, 0.772 M⊕).

## Cases (Fauchez Table 2)

| | Ben 1 | Hab 1 |
|---|---|---|
| Atmosphere | 1 bar N₂ + 400 ppm CO₂, 28 g mol⁻¹, dry | same, with water |
| Initial state | isothermal 300 K | isothermal 300 K |
| Surface | land only (sand), albedo 0.3 | slab ocean, albedo 0.06 (liquid), 0.25 (ice or snow), fixed bolometric |
| Heat capacity | 2×10⁶ J m⁻³ K⁻¹; thermal inertia 2000 J m⁻² K⁻¹ s⁻¹ᐟ² | 4×10⁶ J m⁻³ K⁻¹; 12 000 |
| Roughness | 0.01 m (momentum), 0.001 m (heat) | same |
| Depth | > 3 m | 100 m, no horizontal heat transport |
| Caution | no sub-grid gravity-wave drag, no CO₂ condensation | same |

Hab 1* (Fauchez §3): only atmosphere, planet and star constrained; each model's own parameterizations.
Sergeev Table 2: the slab depths actually used were 100 m (ExoCAM), 20 m (LMD-G), 90 m (ROCKE-3D),
1 m (UM); "it does not affect the time averaged steady state of the atmosphere".

## Key results

Turbet et al. (2022) Table 4, Ben 1 (ExoCAM / LMD-G / ROCKE-3D / UM): T_s 220 / 217 / 216 / 213 K;
OLR 160 / 160 / 164 / 162 W m⁻²; planetary albedo 0.29 / 0.30 / 0.27 / 0.28.

Sergeev et al. (2022) Table 4, Hab 1 (ExoCAM / LMD-G / ROCKE-3D / UM): T_s 245.6 / 242.2 / 244.0 / 231.6 K;
CRE_SW −37.9 / −21.8 / −44.6 / −48.1; CRE_LW 15.5 / 5.1 / 9.3 / 10.1; net CRE −22.4 / −16.8 / −35.3 / −38.0;
day-side CRE −46.0 / −33.2 / −70.9 / −70.9; night-side CRE −0.3 / −1.2 / 0.3 / −5.0 W m⁻²;
planetary albedo 0.24 / 0.22 / 0.27 / 0.28. Text (§3.1): day-side mean T_s 261 K (UM) to 268 K
(ExoCAM); the UM day–night contrast is ≈ 20 K larger than in the other three; total cloud fraction
77 % in ROCKE-3D (highest); LMD-G cloud water path 3.3×10⁻² kg m⁻² (lowest). The night-side mean T_s
is not printed (figures only).

## What the model can and cannot do (scouting)

- Stellar spectrum: blackbody at T_eff only (SPEC.md P-5 envelope); BT-Settl not available.
- Fixed ice and snow albedo 0.25: no key; the model's own sea-ice albedo is used (so the run is between
  Hab 1 and Hab 1*).
- Fixed ocean roughness: Charnock over the ocean in the model; not set.
- Land planet: no geography key for "all land"; a uniform 1 m heightmap (`out/scout/thai_all_land.npy`,
  git-ignored) is used for Ben 1.
- Since 2026-12-15 (owner decision on questions 39 and 42, ruling 6) the three are keys, off by default:
  `[surface] ice_snow_albedo = 0.25`, `[boundary_layer] z0_ocean = [0.01, 0.001]`, `[surface] geography =
  "all_land"`; used in `cases/bench/thai/hab1_keys_t21.toml` and `ben1_land_t21.toml`.
