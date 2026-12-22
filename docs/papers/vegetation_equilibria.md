# Forest and desert starts: the papers for PV item 5 (guide step 9)

Read 2026-12-18 from the copies the owner fetched into `out/papers/` (not committed). Records of
what the papers did and found, to set our item 5 record beside them; nothing here is a model
constant and nothing is tuned on it.

## Claussen (1998)

Claussen, M. (1998), On multiple solutions of the atmosphere–vegetation system in present-day
climate, *Global Change Biology* 4, 549–559, doi:10.1046/j.1365-2486.1998.t01-1-00122.x
(`out/papers/claussen1998.pdf`, all 11 pages).

- **Model** (pp. 550–552): ECHAM-3.2 at **T21** (about 5.6°), bucket soil (Arno scheme),
  asynchronously coupled with BIOME 1.0 (Prentice et al. 1992), whose 17 biomes are grouped into
  four groups (Table 1, p. 551): **forest** (tropical rain and seasonal forest, **savanna**, warm
  mixed, temperate deciduous, cool mixed, cool conifer, taiga, cold mixed, cold deciduous forest,
  **xerophytic woods/shrub**), **grassland** (warm and cool grass/shrub, **tundra**), **desert**
  (hot, cool and polar desert) and sand desert (an ad hoc type: desert with soil moisture
  availability < 0.05, z0 ≤ 2.0 m, water ≤ 10 % of the cell, p. 552).
- **Surface values per group** (Table 2, p. 552): albedo α, LAI, vegetation ratio c_v, forest ratio
  c_F, roughness z0v: forest 0.14 / 6.0 / 0.9 / 0.75 / 0.700 m; grassland 0.18 / 2.0 / 0.6 / 0.05 /
  0.050 m; desert 0.20 / 0.5 / 0.2 / 0.00 / 0.003 m; sand desert 0.35 / 0.0 / 0.0 / 0.00 / 0.003 m.
- **Coupling** (p. 552): each iteration runs ECHAM 6 years and diagnoses the biomes from the last
  5 (the first year is dropped as an adjustment of soil water); the first iteration runs 12 years
  and its biomes from years 2–6 are not fed back. **Prescribed present-day SST** (as our item 5,
  owner ruling 130 (c)). Four starts: Exp1 all forest, Exp2 grassland, Exp3 desert, Exp4 sand
  desert (inland ice kept); **nine iterations each, 54 years**.
- **Result** (pp. 552–556): two solutions. Exp1–3 (forest, grass, desert starts) end with a
  **small Sahara**; Exp4 (sand desert) with about the present-day Sahara. Global κ among Exp1–3
  0.90–0.92; between Exp1–3 and Exp4 0.72–0.76; sand desert κ₄ < 0.35 in all cases. No
  significant trend over the last 7 iterations (Exp1), 4 (Exp2, Exp4), 6 (Exp3).
- **Areas** (Table 3, p. 553; differences in 10⁶ km², forest, grassland, desert, sand desert;
  0 = not significant at 5 %): Exp1 − Exp4 = **6.6, 2.1, 0, −8.9**; Exp2 − Exp4 = 5.7, 3.4, 0,
  −8.8; Exp3 − Exp4 = 7.6, 2.5, 1.3, −8.8; Exp1 − Exp3 = 0, 0, 1.5, 0; Exp1 − Exp2 = 0.
- **Regions** (Fig. 4, p. 555; Tables 4 and 5, p. 554): **North Africa** Exp1 − Exp4 = 4.8, 2.5,
  1.2, −8.5 (the largest difference anywhere); **Central East Asia** Exp1 − Exp4 = 2.4, 0, −2.7, 0
  (second largest); smaller significant differences in Europe (three cells in Scandinavia,
  physical meaning doubted, p. 555) and Siberia (more forest in Exp1 than Exp3). No multiple
  solutions in boreal latitudes (the forest–snow–albedo feedback does not produce one, p. 557).
- **Mechanism** (pp. 555–556): Charney's albedo feedback over the Sahara/Sahel; with a greener
  Sahara the 200 hPa convergence centre moves from South Africa to the tropical Atlantic, more
  convection over North Africa, the Hadley cell moves north, the tropical easterly jet strengthens
  and reaches farther into the Atlantic.
- No global temperature or precipitation differences are given in the text read.

## Fraedrich, Kleidon & Lunkeit (1999)

Fraedrich, K., A. Kleidon and F. Lunkeit (1999), A green planet versus a desert world:
estimating the effect of vegetation extremes on the atmosphere, *J. Climate* 12, 3156–3163,
doi:10.1175/1520-0442(1999)012<3156:AGPVAD>2.0.CO;2 (`out/papers/fraedrich1999.pdf`, all 8 pages).

**Not an equilibrium study:** two fixed land surfaces, no vegetation dynamics ("this approach
does not consider the known dependencies of vegetation on climate", p. 3163). It bounds the
largest effect, so our forest and desert *starts* should end inside these differences.

- **Set-up** (pp. 3156–3157): ECHAM4 T42 (2.8°), 10 years each, first year discarded; prescribed
  present-day SST and sea ice; the same glacier mask in both. Desert world: albedo 0.28 (or the
  background if larger), forest ratio, vegetation cover and LAI 0, roughness orographic only, soil
  depth 0.1 m. Green planet: albedo 0.12, forest ratio and cover 100 %, LAI 10, roughness 2 m,
  soil water capacity optimised (Kleidon & Heimann 1998a), no drainage.
- **Green minus desert, land** (p. 3157, Fig. 1): evapotranspiration **triples**, precipitation
  **doubles**, runoff **−25 %**, precipitable water **+31 %**; net surface solar **< +5 %**,
  sensible heat **−67 %**, net upward longwave **−30 %**; 2 m temperature over land **about
  −1.2 K** (p. 3158).
- **Atmosphere** (pp. 3158–3162): warmer mid and upper troposphere in 30°-wide belts near 30°N
  and 30°S in DJF, up to about 4 K in NH summer; stronger North Atlantic and North Pacific storm
  tracks; stronger summer monsoons and ITCZ.
- **Ocean and radiation** (p. 3162): global ocean heat imbalance −0.6 × 10¹⁵ W (desert) and
  +1.2 × 10¹⁵ W (green); local net surface heat flux differences up to about 100 W m⁻² along
  western boundary currents; greenhouse effect L_top − L_bottom 160.3 (green) and 163.7 (desert)
  W m⁻², a difference of 3.4 W m⁻².
- No West Africa / Sahel border latitude is given.
