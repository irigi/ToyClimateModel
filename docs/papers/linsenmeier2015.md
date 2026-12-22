# Linsenmeier, Pascale & Lucarini (2015): high obliquity and eccentric orbits

Linsenmeier, M., S. Pascale, and V. Lucarini (2015), *Climate of Earth-like planets with high
obliquity and eccentric orbits: implications for habitability conditions*, Planet. Space Sci. 105,
43–59. Read as arXiv:1401.5323 (Fig. 3 read off the rendered page 11).
Transcribed for the P7 scouting pass of 2026-12-13 (record, not acceptance).
Case: `cases/bench/linsenmeier2015/lin15_e00o90_t21.toml`.

## Configuration (Tables 1–2, §2)

PlaSim, T21, 10 levels; aquaplanet; radius 6300 km; Ω = 7.29×10⁻⁵ s⁻¹; g = 9.81 m s⁻²; CO₂ 380 ppm;
year 360 d; day 24 h; ocean albedo 0.069; slab 50 m (10 m in one sensitivity run), ρ = 1030 kg m⁻³,
c = 4180 J kg⁻¹ K⁻¹, no horizontal diffusion; 0-layer Semtner sea ice, albedo 0.7, density 920,
c 2070, conductivity 2.03 W m⁻¹ K⁻¹, thickness 0.1 m to h_i,max (Table 1: 9 m; Table 2: 3 m for all
listed experiments); S* = 1365 W m⁻². Experiment E00o90: e = 0, θ = 90°, ω = 0°, 50 m, 3 m.

## Key numbers (Fig. 3 left, warm state at S = S*, read off the plot, ±2 K)

θ = 90°, e = 0: annual-mean T_s ≈ 296 K at the equator and ≈ 317 K at the poles (pole − equator
≈ +21 K); polar annual range ≈ 312–327 K. θ = 0°: ≈ 304 K equator, ≈ 210–215 K poles. Critical
obliquity for the reversal of the annual-mean insolation gradient θ_c ≈ 55° (§2.2).

θ = 60°, e = 0 (experiment E00o60, Table 2: 50 m, h_i,max 3 m; read 2026-12-15 from arXiv:1401.5323v4 and the
PDF page 11): the only obliquity above θ_c other than 90° that the paper ran (Table 1: θ ∈ {0, 60, 90}).
No numbers in the text; Fig. 3 left (red), read off the plot, ±2 K: annual mean ≈ 300 K at the equator,
≈ 308 K at the poles (pole − equator ≈ +8 K); annual minimum–maximum ≈ 300–316 K at the poles, ≈ 297–302 K
at the equator. Fig. 4(b): monthly zonal-mean T_s (shading only). §3: annual-mean meridional heat transport
"nearly zero at θ = 60°" (Fig. 6a). Owner decision on question 42 (ruling 2): this case is the obliquity
benchmark, case `cases/bench/linsenmeier2015/lin15_e00o60_t21.toml`; o90 is recorded NOT MET.

## What the model can and cannot do (scouting)

- Sea-ice albedo fixed at 0.7: no key (model's own). Ocean constants: the model's water.
- The model's own full physics (semigray, diagnostic clouds), not PlaSim's.

## Scouting result (2026-12-13, record)

`lin15_e00o90_t21` aborted at day 1581.9 (fifth polar summer) on the dilute-moisture guard (q > 0.1 kg/kg for
101 steps); spectral Courant reached 0.840 with 248 steps above 0.8. See `docs/scouting/p7_scouting_2026-12-13.md`.

## Acceptance series (2026-12-22, default model)

0, 23.5, 54, 60, 90° (`lin15_def_o*_t21.toml` and `_cont.toml`, 20 years): item 7 NOT MET; pole − equator changes sign at 45.7°; the 90° case completes
without the humidity abort. Numbers: docs/progress.md, entry 2026-12-22 (3).
