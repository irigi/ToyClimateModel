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

## Not read

- Stein, C. A. & Stein, S. (1992), Nature 359, 123 (GDH1, the later depth–age model): paywalled; not read. SPEC.md
  cites Parsons & Sclater (1977), which is used.
- Turcotte & Schubert, *Geodynamics* (Airy isostasy, crust densities): a book, not open; not read.
- The full text of Christensen & Mooney (1995): not open; only the abstract.
- No source read yet for the thickness and density of oceanic crust, which the isostasy of a continent relative to
  the sea floor needs; so continental elevation and the sea level from a conserved ocean volume are not built.
- Bird (2003), Müller et al. (2008), Cortial et al. (2019) and the other papers of the plan's section 8 belong to
  G1b, G2 and the records; not fetched.

## Euler-pole motion

Rigid rotation of a plate about a pole p̂ by an angle ω Δt (Rodrigues' formula) needs no source beyond the
definition: x' = x cos θ + (p̂ × x) sin θ + p̂ (p̂ · x)(1 − cos θ). A plate's crust lives on its own copy of the
grid and only its rotation changes, so the crust fields are never interpolated (plan section 5.1).
