# Codron (2012): notes

Codron, F., 2012: *Ekman heat transport for slab oceans.* Clim. Dyn. **38**, 379–389,
doi:10.1007/s00382-011-1031-3.

**Copy.** The author's accepted manuscript (11 pages, "Accepted: Feb 2011"), fetched on
2026-12-05 from https://web.lmd.jussieu.fr/~fcodron/ARTICLES/Codron2012.pdf. Local copy at
`reference/raw/papers/codron2012.pdf` (git-ignored, not redistributed). Read in full on
2026-12-05: the text was extracted with `pdftotext`, and pages 4–5 (eqs. 6–7, Figs. 3–4) were
read as page images. Page numbers below are the manuscript's. The journal version was not
seen; it may differ in layout, and possibly in wording.

## The scheme (section 2)

- **Momentum balance of the mixed layer, eq. (1)** (p. 2): small Rossby number, no relative
  acceleration and no spherical terms; ε is a Rayleigh drag standing for "the various dissipative
  effects (including horizontal momentum fluxes)":
  ε u − f v = −(1/ρ₀) ∂ₓP + ∂_z(u′w′), ε v + f u = −(1/ρ₀) ∂_yP + ∂_z(v′w′).
- **Vertically integrated mass transport, eqs. (2)–(3)** (p. 2): no pressure gradients, and the
  surface turbulent flux equals τ/ρ₀:
  ε M_x − f M_y = τ_x, ε M_y + f M_x = τ_y, so
  **M_x = (ε τ_x + f τ_y) / (ε² + f²), M_y = (ε τ_y − f τ_x) / (ε² + f²)**.
  M is a mass transport per unit width [kg m⁻¹ s⁻¹]. The ocean is homogeneous (ρ₀ constant).
  For ε ≪ f this is the classic Ekman drift; ε keeps it finite at the equator.
- **ε = 1e-5 s⁻¹** "used in the simulations throughout the paper" (p. 8, §5.1). The transition
  latitude where ε = f is 4°; it is 2° for ε = 5e-6 s⁻¹. With the larger ε the equatorial
  upwelling is broader and weaker, but the total upwelled flux and the heat transport away from
  the equator barely change.
- **Heat flux through a boundary** (p. 2): the Ekman flow carries the mixed-layer (slab)
  temperature, and a deep return flow carries exactly the opposite mass flux at a lower
  temperature. The schemes differ in how that return temperature is obtained.

### 1.5-layer scheme (§2.2, Fig. 1, p. 3)

- One prognostic temperature T_s. The return-flow temperature is diagnosed, **eq. (4):
  T_d = α T_s + (1 − α) T₀**, with T₀ the freezing temperature of sea water and **α = 2/3**.
  This gives a return flow about 10° cooler than the surface in the tropics.
- **Eq. (5):** ρ H S ∂T_s/∂t = M₁ (T_s1 − T_d1) − M₂ (T_s2 − T_d2), with S the cell area and 1, 2
  the cell's interfaces (one dimension).
  - The interface temperatures come from the neighbouring cells by "any advection scheme". The
    paper uses upstream (§2.4).
  - Energy is conserved if both cells use the same interface value.
  - A divergent Ekman flux cools the cell, which stands in for upwelling (no explicit upwelling).
- **Which cell the return flow takes T_d from** (reread 2026-12-12). §2.4: "With the upstream scheme,
  the temperature of the advected deep water could become higher than the surface one in the case of a
  strong surface temperature gradient and a weak vertical gradient". T_d ≤ T_s in one cell (eq. 4), so
  this needs T_d from the other cell: upstream of the return flow. The flux is then
  M [T_from − α T_into − (1 − α) T₀]. The paper does not write it out. Model key `ekman_return`.
- **ρ and C are not given.** The diffusive transport of Fig. 4 is 1.04 × the one computed from the
  SST of Fig. 3 with the model's ρ C = 4.0e6 J m⁻³ K⁻¹, so the paper's is about 4.17e6.
- **Optional variable α** (p. 3): α goes from 1/3 for a purely divergent cell (ratio
  (M₁ − M₂)/(|M₁| + |M₂|) → −1) to 1 for a purely convergent one (ratio → 1). This mitigates the
  spurious warming of convergent cells. The paper does not give the form between the end points,
  and does not say whether its aquaplanet runs used it.
- **Full equation, eq. (6)** (p. 4):
  ∂T_s/∂t = (F_a−o + F_i−o)/(ρ C H) − D ΔT_s − (1/(ρ H)) div_H[**M** (T_s − T_d)].
  - The sign of the diffusion term as printed (−D ΔT_s) would anti-diffuse. It is read here as
    +D ∇²T_s, the horizontal diffusion the text describes ("a horizontal diffusion of
    temperature"; the diffusive transport is poleward in Fig. 4).
  - Mass flux and temperatures are evaluated on the cell interfaces.

### 2-layer scheme (§2.3, Fig. 2, p. 3; eq. 7, p. 4)

- Prognostic T_s (surface layer, depth H_s) and T_d (deep layer, depth H_d, "typically between
  150 and 350 m"). All surface fluxes go into the surface layer.
- Horizontal advection: the Ekman mass flux in the surface layer, the opposite return flux in
  the deep layer.
- Vertical mass flux **W = (1/H) div_H M** [kg m⁻² s⁻¹], advected **upstream** (T_s or T_d by
  the sign of W).
- **Eq. (7):** ∂T_s/∂t = (F_a−o + F_i−o + F_c)/(ρ C H_s) − D ΔT_s − (1/(ρ H)) [div_H(**M** T_s)
  − W T_s/d]. The deep layer is "similar, only without the surface fluxes".
- **Convective adjustment** F_c keeps T_d ≤ T_s; it is active in the winter mid- and high
  latitudes.
- Advection: upstream, except meridionally in the 2-layer version, where it is centered (§2.4).

### Implementation and set-up (§2.4, §3, pp. 4–5)

- Atmosphere LMDZ (Hourdin et al. 2006), finite differences, 48 × 48 points (7.5° longitude ×
  3.75° latitude), 19 σ levels. Δt 6 min for the dynamics and 30 min for the physics (the slab
  is stepped with the physics). Some tests at 96 × 96 gave very similar results.
- Slab on the atmospheric grid, with a one-layer thermodynamic sea-ice model (appendix A).
- **Horizontal diffusion D = 25 000 m² s⁻¹** for a single 50 m slab. It was chosen so the
  diffusive heat transport peaks above 1 PW on the aquaplanet, as in full GCMs (Marshall et al.
  2007). With other total depths, D scales inversely with the total depth.
- **Slab depth 50 m** ("a uniform 50-m", §5.3).
- **Aquaplanet experiments (§3):** three runs,
  - (i) inert slab (no transport);
  - (ii) diffusion only;
  - (iii) diffusion plus Ekman, 1.5-layer, and also the 2-layer version.
  - They start from an idealised SST and reach a steady state in about 20 years.
  - Annual means are shown. There is a seasonal cycle (Figs. 6–7).
- **Not stated** for the aquaplanet: the insolation details (obliquity, eccentricity, the
  diurnal cycle), the CO₂, the length of the averaging period, the sea-ice albedos, whether the
  stress passes through sea ice, the wind stress and T₀'s value. Here T₀ = 271.35 K, the model's freezing point of sea water.

## Results to compare (aquaplanet, annual and zonal means)

- **Text** (p. 5):
  - With no transport, the SST peaks sharply at the equator and falls towards the ice edge at
    about 50°.
  - Diffusion warms by 5–10 K. The poleward transport peaks around 1 PW in mid-latitudes.
  - 1.5-layer: the Ekman transport peaks "slightly under 3 PW" in the tropics and turns
    equatorward under the mid-latitude westerlies. A local SST minimum forms at the equator and
    the tropics are much flatter.
  - 2-layer: an intermediate structure. The equatorial minimum is present, with a smaller tropical
    Ekman transport. The deep layer is only about 5 K cooler than the surface.
  - With Ekman transport the ITCZ alternates between the hemispheres, and the annual-mean
    precipitation has two maxima off the equator.
- **Read from Fig. 4** (p. 5; my reading of the plot, ±0.1 PW, ±2°):

  | Run | Total, red: peak (latitude) | Ekman, black | Diffusive, blue |
  |---|---|---|---|
  | diffusion only (top) | = diffusive | — | +1.15 PW at 30°N, −1.15 PW at 30°S |
  | 1.5-layer (middle) | **+3.1 PW at 18°N, −3.0 PW at 19°S** | +2.8 PW at 17°N, −2.6 PW at 17°S; equatorward about 0.5 PW at 35–45° | +1.35 PW at 38°N, −1.3 PW at 37°S |
  | 2-layer (bottom) | **+1.7 PW at 12°N, −1.7 PW at 10°S** | +1.5 PW at 11°N, −1.4 PW at 9°S | +1.05 PW at 35°N, −1.0 PW at 33°S |

- **Read from Fig. 3** (p. 4; zonal-mean slab temperature):
  - no transport: peaks about 27 °C at the equator;
  - diffusion: about 33 °C at the equator;
  - 1.5-layer: **33.0 °C at the equator, with maxima of 34.4 °C (S) and 34.1 °C (N) near ±7.5°**, so
    the equatorial minimum is 1.1–1.4 K deep;
  - the ice edge (−1.8 °C) moves from about 50° (no transport; the text says the same) to about
    65–70° (diffusion, Ekman).
  - *Corrected on 2026-12-12 from the vector curves; until then this read 33.8 °C, 34.8 °C near ±10°
    and 55°.*
- **Digitised curves:** `codron2012_figs.json`, the vector paths of Figs. 3 and 4 (2026-12-12; their
  vertices lie on the paper's 3.75° grid). Peaks: diffusion only ±1.17 / 1.16 PW at ±31.9°; 1.5-layer
  total +3.11 at 16.9°N / −2.97 at 20.6°S, Ekman +2.79 / −2.67 at ±16.9°, diffusive ±1.35 at ±39.4°;
  2-layer total ±1.72 at ±9.4°. The P6a row keeps its transcribed values (+3.1 at 18°N, −3.0 at 19°S).
- **The wind stress is not given**: no figure, table or number (full text searched 2026-12-12).
- **Fig. 5** (2-layer): the deep layer is about 5 K below the surface layer in the tropics, and
  the surface layer has a small equatorial minimum.

## How it maps to SPEC.md §9.4.8 and P6a

- SPEC.md writes M_E = (ε τ − f k×τ)/(ε² + f²). This is eq. (3): k×τ = (−τ_y, τ_x), so
  −f k×τ = (f τ_y, −f τ_x). They agree.
- SPEC.md's return flow "in a layer below at temperature T_d" fits both schemes. P6a is "Ekman
  transport and diffusion", the paper's aquaplanet set; the prognostic thermocline T_d with the
  layer flow belongs to P6b. **Paper over SPEC:** the 1.5-layer scheme (diagnosed T_d, eq. 4)
  is the paper's main scheme and the one whose transport "agrees well" with full GCMs.
- SPEC.md's acceptance compares the poleward heat-transport peak (±30 %, ±6°) and asks for the
  equatorial SST minimum. The paper's numbers for that are the 1.5-layer row above.
