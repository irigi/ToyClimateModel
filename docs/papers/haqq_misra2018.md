# Haqq-Misra et al. (2018): circulation regimes of synchronous rotators (record only)

Haqq-Misra, J., E. T. Wolf, M. Joshi, X. Zhang, and R. K. Kopparapu (2018), *Demarcating circulation
regimes of synchronously rotating terrestrial planets within the habitable zone*, ApJ 852, 67. Read as
arXiv:1710.00435v4. P7 scouting pass of 2026-12-13 (record, not acceptance). Case:
`cases/bench/haqq_misra2018/hm18_3000k_t21.toml`.

- Simulations are those of Kopparapu et al. (2017): Earth-sized aquaplanets with 1 bar N₂, water vapour the
  only greenhouse gas, a **swamp ocean** (no heat capacity), CAM with correlated-k radiation (HITRAN 2012),
  BT-Settl spectra of 4500, 4000, 3700, 3300, 3000 and 2600 K stars; synchronous rotation, period from
  Kepler's law, eq. (1) (§2). The per-case luminosity, mass, flux and period are in Kopparapu et al.
  (2017), ApJ 845, 5 (read, arXiv:1705.10362), Table 1. Kopparapu §2: CAM 4°×5°, 40 levels to ∼1 mb,
  a **50 m thermodynamic slab** ocean without heat transport (HM18 says "swamp ocean"; the slab is used),
  CICE sea ice, ocean albedo 0.07 / 0.06 (visible / near-IR), sea ice 0.67 / 0.3, snow 0.8 / 0.68.
- Case run: T_eff 3000 K, L 0.00183 L☉, M 0.143 M☉, F 0.955 F⊕, P 8.83 d (Kopparapu Table 1), a Rhines
  rotator by HM18's classification. Blackbody star, broadband ocean albedo, model sea-ice albedo.
- Regimes (abstract, §5): slow rotators, T_eff 3300–4500 K, rotation period > 20 days (day–night
  overturning; Rossby radius and Rhines length > planetary radius); Rhines rotators, 3000–3300 K, period
  ≈ 5–20 days (thermally direct day–night circulation plus mid-latitude turbulence-driven zonal jets);
  rapid rotators, < 3000 K, period < 5 days (partial-hemisphere zonal circulation, banded clouds beneath
  the substellar point; Rossby radius < planetary radius). TRAPPIST-1e (6.1 d) is "close to the rapid
  rotator regime" (§6).

Noda et al. (2017), Icarus 282, 1–18 (the alternative comparator of SPEC.md P7 item 4): the Kyoto
repository and CORE links returned HTML instead of the PDF; not read.

## Scouting result (2026-12-13, record)

`hm18_3000k_t21` aborted at day 303.8 on the dilute-moisture guard (q > 0.1 kg/kg for 101 steps) after warming
[run with the fault of the longwave at zero CO2] 3.5 K per 100 days with a planetary albedo falling to 0.084 under 80 % cloud cover. See
`docs/scouting/p7_scouting_2026-12-13.md`.
