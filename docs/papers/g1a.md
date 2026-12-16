# Sources for P10 G1a (plates, sea-floor age and depth)

Fetched and read 2026-12-15 (owner decision on questions 43, 46 and 47, ruling 6 and step 7). The paper wins over
SPEC.md and over `docs/plans/p10-tectonic-history.md` where they differ.

## Read

- **Parsons, B. & Sclater, J. G. (1977).** An analysis of the variation of ocean floor bathymetry and heat flow with
  age. *J. Geophys. Res.* 82(5), 803–827, doi:10.1029/JB082i005p00803. Open copy:
  https://topex.ucsd.edu/geodynamics/parsons_sclater77.pdf (25 pages; read through `pdftotext`; not committed).
  - **Eq. (21)** (p. 819): d(t) = 2500 + 350 t^{1/2} m, t in m.y.B.P., "holding for 0 < t < 70".
  - **Eq. (22)** (p. 819): d(t) = 6400 − 3200 exp(−t/62.8) m, "a good approximation for t > 20 m.y.B.P.".
  - The abstract states the same two relations (0–70 Myr; older than 20 Myr).
  - **Eq. (18)** (assumed constants, p. 818): ρ_m = 3.33 g cm⁻³ (mantle at 0 °C), ρ_w = 1.0 g cm⁻³,
    c_p = 0.28 cal g⁻¹ °C⁻¹. Fitted plate (abstract): thickness 125 ± 10 km, base temperature 1350 ± 275 °C,
    expansion coefficient (3.2 ± 1.1) × 10⁻⁵ °C⁻¹.
  - **Implementation choice (not in the paper):** the two relations overlap on 20–70 Myr and are not equal at a
    fixed switch age (at 70 Myr 5428 m against 5350 m). The code switches where they are equal, t* = 26.27 Myr
    (d = 4294 m), so the depth is continuous; the largest difference between the two forms anywhere on 20–70 Myr
    is 78 m (at 70 Myr), below the scatter of the paper's data.
- **Christensen, N. I. & Mooney, W. D. (1995).** Seismic velocity structure and composition of the continental
  crust: a global view. *J. Geophys. Res.* 100(B6), 9761–9788, doi:10.1029/95JB00259. **Abstract only**
  (USGS Publications Warehouse 70210156): "The mean crustal density calculated from our model is 2830 kg/m³".
  Recorded for the continental isostasy of G1a, which is **not built** in this session (below).

- **White, R. S., McKenzie, D. & O'Nions, R. K. (1992).** Oceanic crustal thickness from seismic measurements and rare
  earth element inversions. *J. Geophys. Res.* 97(B13), 19683–19715, doi:10.1029/92JB01749. Read (the owner's copy,
  2026-12-16). Abstract: "the igneous section of oceanic crust averages 7.1 ± 0.8 km thick away from anomalous regions such
  as fracture zones and hot-spots, with extremal bounds of 5.0–8.5 km" → `NEW_OCEAN_CRUST_THICKNESS` = 7100 m (was a
  7000 m placeholder). Fig. 8 caption: equivalent depths "d = 2.8 d_m/3.3 + d_w/3.3", i.e. crust 2.8 and mantle
  3.3 g cm⁻³ → `RHO_OCEANIC_CRUST` = 2800 kg m⁻³.
- **Christensen, N. I. & Mooney, W. D. (1995)**, now read in full (the owner's copy): weighted average continental crustal
  thickness 41.1 km (abstract; Table: 41.0 ± 6.2 km), extended crust 30.5 km, orogens 46.3 km; "mean crustal density of
  2830 kg/m³" (p. 9778) → `RHO_CONTINENTAL_CRUST`.
- **Stein, C. A. & Stein, S. (1992).** A model for the global variation in oceanic depth and heat flow with lithospheric
  age. *Nature* 359, 123–129, doi:10.1038/359123a0. Read (the owner's scan). p. 125: the PSM parameters "mantle density
  3,330 kg m⁻³, water density 1,000 kg m⁻³" (kept in GDH1) → `RHO_MANTLE`, `RHO_WATER`. GDH1 (p. 126), recorded, not
  used (the depth law stays Parsons & Sclater, as SPEC.md and the accepted plan cite): plate 95 km, basal temperature
  1,450 °C, α 3.1 × 10⁻⁵ K⁻¹, ridge depth 2,600 m; d(t) = 2,600 + 365 t^½ m (t < 20 Myr), d = 5,651 − 2,473 exp(−0.0278 t) m
  (t ≥ 20 Myr) (the two agree at 20 Myr: 4232 and 4233 m); q(t) = 510 t^−½ mW m⁻² (t ≤ 55 Myr), 48 + 96 exp(−0.0278 t)
  (t > 55 Myr).

## Isostasy and sea level (built 2026-12-16; owner decision on questions 48–52, step 7)

- **Airy balance** (hydrostatics, no source beyond the definition, like Rodrigues' formula below; Turcotte & Schubert not
  read): equal pressure at a compensation depth under a continental column (crust h of ρ_c, top at e above the datum) and
  a reference ocean column (water d_ref, oceanic crust h_o of ρ_o, mantle ρ_m): e = h (1 − ρ_c/ρ_m) − d_ref (1 − ρ_w/ρ_m)
  − h_o (1 − ρ_o/ρ_m).
- **Assumption (mine, stated):** the reference column is old sea floor, d_ref = 6400 m, the asymptote of Parsons &
  Sclater eq. (22), because continental lithosphere is old and cold; against the 2500 m ridge the same crust would stand
  2.7 km higher. With the 41.1 km mean crust: e = 563 m (Earth's mean land height in ETOPO5 834 m, `reference/derived/earth_heightmap.npy`; recorded, not
  fitted).
- **Sea level:** the ocean volume is a parameter of the world, conserved; by default what the first moment holds below the
  datum (sea level 0 there). At each moment the sea level s solves Σ area · max(0, s − z) = V exactly (sorted heights).
  For acceptance row 2 the volume is solved once from the final moment for the requested land fraction.

## Not read

- Turcotte & Schubert, *Geodynamics* (Airy isostasy): a book; not read (the balance is written from hydrostatics).
- Bird (2003), Müller et al. (2008), Cortial et al. (2019) and the other papers of the plan's section 8 belong to
  G1b, G2 and the records; not fetched.

## Euler-pole motion

Rigid rotation of a plate about a pole p̂ by an angle ω Δt (Rodrigues' formula) needs no source beyond the
definition: x' = x cos θ + (p̂ × x) sin θ + p̂ (p̂ · x)(1 − cos θ). A plate's crust lives on its own copy of the
grid and only its rotation changes, so the crust fields are never interpolated (plan section 5.1).
