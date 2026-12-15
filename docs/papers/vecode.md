# VECODE and the vegetation surface parameters (PV): notes

Read on 2026-12-13 for PV item 1 (SPEC.md §9.4.10). Copies were fetched from open repositories
(MPG PuRe, AWI ePIC, Copernicus, an ICTP mailing-list copy of the NCAR note); none is stored in the
repository. For each constant used in `crates/toyclim-core/src/surface/vegetation.rs` the source
and page are given here; the doc comment of that file repeats them.

## Papers read

1. **Brovkin, V., A. Ganopolski and Y. Svirezhev, 1997:** *A continuous climate-vegetation
   classification for use in climate-biosphere studies.* Ecological Modelling **101**, 251–261.
   Copy: MPG PuRe item_2059876, file `ecomod97.pdf` (scanned, no text layer; all 11 pages read
   from the page images).
   - Two plant functional types, trees and grass; f_g + g_g = 1 per land cell (p. 253). Deserts
     are not a separate type: the paper shows f = 0.01 as the desert threshold (p. 258).
   - **Eq. (2)** (p. 255): f(T, P) = f_max f₁(T) P^α / (P^α + f₂(T)),
     f₁(T) = 1 − exp(−β (T − T_min)), f₂(T) = a exp(γ (T − T_min)).
     T is the **mean annual temperature** \[°C\], P the **mean annual precipitation** \[mm/yr\].
   - Constants (p. 257): T_min = −15 °C, f_max = 0.95, α = 3, a = 2.6 × 10⁶, β = 0.45,
     γ = 0.155. Fitted to Olson & Watts (1992) and Leemans & Cramer (1991), Earth only.
   - Not in the paper: growing degree-days, a desert (bare) fraction, any dynamics or time scale.
     The paper notes (p. 259) that eq. (2) overestimates trees in cold oceanic climates because
     the annual mean does not see the seasonal amplitude.
2. **Brovkin, V., J. Bendtsen, M. Claussen, A. Ganopolski, C. Kubatzki, V. Petoukhov and
   A. Andreev, 2002:** *Carbon cycle, vegetation, and climate dynamics in the Holocene:
   Experiments with the CLIMBER-2 model.* Global Biogeochem. Cycles **16**(4), 1139,
   doi:10.1029/2001GB001662. Copy: MPG PuRe item_1593247 (`GBC-16-2002.pdf`); identical AWI copy.
   - The GDD form of VECODE, Appendix A (p. 86-18): eqs. (A8)–(A14):
     df/dt = (f̂ − f)/τ₂ₜ, dv/dt = (v̂ − v)/τ_v, τ_v = τ₂g for v ≥ v_min and τ₂ₜ for v < v_min;
     g = v − f; f̂(G₀, P) = f_max (1 − e^{−c(G₀−G_min)}) P^a / (P^a + a_for (G₀−G_min)² e^{b(G₀−G_min)});
     v̂ = 0 for P ≤ P_min, else min(1, V̂), V̂ = 1 − 1/(1 + a_des (P − P_min)² e^{b(G₀−G_min)}),
     P_min = P₀ e^{b₂(G₀−G_min)}.
   - Table 3 (p. 86-4): f_max = 0.95, v_min = 0.1, G_min = 800 degree-days. **The constants a,
     a_for, a_des, b, b₂, c are listed as "const." without values.**
   - τ₂ₜ, τ₂g are the turnover times of structural biomass of trees and grass, functions of NPP
     (eq. A7, constants m_i not given). **No fixed τ is published here.**
   - G₀ = growing degree-days above 0 °C; f, g, v are fractions of the land cell.
3. **Goosse, H. et al., 2010:** *Description of the Earth system model of intermediate complexity
   LOVECLIM version 1.2.* Geosci. Model Dev. **3**, 603–633, doi:10.5194/gmd-3-603-2010. Copy:
   Copernicus.
   - §2.3 restates eqs. (7)–(8) = Brovkin et al. (2002) (A11)–(A14).
   - Table 3 (p. 611): f_max 0.95; G_min 800 degree-days; P_r⁰ = 28 mm/yr; albedo of trees 0.13,
     grass 0.20, desert 0.33, bright sand desert 0.40 (broadband); **bucket depth forest 0.25 m,
     grass 0.15 m, desert 0.10 m**. Again no values for c, a, a_for, b, a_des, b₂.
4. **Bathiany, S., M. Claussen and K. Fraedrich, 2012:** *Implications of climate variability for
   the detection of multiple equilibria and for rapid transitions in the atmosphere-vegetation
   system.* Clim. Dyn. **38**, 1775–1790, doi:10.1007/s00382-011-1037-x. Copy: MPG PuRe
   item_993634 (pp. 1775–1779 read).
   - **Eq. (1)** (p. 1777), VECODE's equilibrium vegetated fraction for dry deserts as used in
     PlaSim-VECODE: V* = 1 − d*, d* = 1 for P < P₁, 0 for P > P₂, else
     1.03 / (1 + α ((P − β e^{γδ/2}) / e^{γδ})²) − 0.03, with P₁ = β e^{γδ/2},
     P₂ = β e^{γδ/2} + e^{γδ}/√(0.03 α); **α = 0.0011, β = 28 mm/yr, γ = 1.7 × 10⁻⁴ K⁻¹ d⁻¹,
     δ = GDD₀ − 900 K d** (the paper writes "900 K"; GDD₀ is in K d). δ < 0 is allowed; d* is
     reset to 0 when negative. This is the (A12)–(A14) form with a_des = α, P₀ = β,
     b₂ = γ/2, b = −2γ, G_min = 900, plus the 1.03/0.03 smoothing that makes V* continuous at P₂.
   - Eq. (2): dV/dt = (V* − V)/τ; "a similar equation is solved for tree cover"; grass = V − trees.
   - Fig. 3 (p. 1778): VECODE's grass τ from NPP at 27 °C, 280 ppm: about 5–40 years, shorter in
     wetter years.
   - Table 1 (p. 1778) PlaSim-VECODE parameters: background albedo trees 0.12, grass 0.16,
     desert 0.28 (0.40 Sahara); roughness trees 1.5 m, grass 0.05 m, desert 0.05 m; bucket
     trees 0.5 m, grass 0.2 m, desert 0.1 m. Equilibrium mode: the atmosphere runs 10 years,
     the averaged climate gives the equilibrium fractions for the next iteration (Claussen 1994).
5. **Brovkin, V., M. Claussen, V. Petoukhov and A. Ganopolski, 1998:** *On the stability of the
   atmosphere-vegetation system in the Sahara/Sahel region.* J. Geophys. Res. **103**(D24),
   31613–31624. Copy: MPG PuRe item_1593257.
   - Eq. (5): dV/dt = (V*(P) − V)/τ; τ "ranges from years to decades".
   - Table 2: vegetation albedo 0.15, desert 0.35; **vegetation roughness 0.1 m, desert
     roughness 0.004 m**.
6. **Claussen, M., C. Kubatzki, V. Brovkin, A. Ganopolski, P. Hoelzmann and H.-J. Pachur, 1999:**
   *Simulation of an abrupt change in Saharan vegetation in the mid-Holocene.* Geophys. Res. Lett.
   **26**, 2037–2040. Copy: MPG PuRe item_1810390.
   - p. 2039: in CLIMBER-2 "semidesert vegetation has a biomass turnover of years to a decade (as
     compared to a century for boreal forests)".
7. **Brovkin, V. et al., 2003:** *Stability analysis of the climate-vegetation system in the
   northern high latitudes.* Climatic Change **57**, 119–138. Copy: AWI ePIC 13576.
   - p. 129: CLIMBER-2's lowest allowed tree albedo is 0.05 (visible) / 0.23 (near-IR), the BATS
     evergreen needleleaf values.
8. **Dickinson, R. E., A. Henderson-Sellers and P. J. Kennedy, 1993:** *Biosphere-Atmosphere
   Transfer Scheme (BATS) Version 1e as coupled to the NCAR Community Climate Model.* NCAR
   Tech. Note NCAR/TN-387+STR, doi:10.5065/D67W6959. Copy: ICTP RegCNET list attachment (80 pp.).
   - Table 2 (p. 21), types 2 (short grass), 3 (evergreen needleleaf tree), 8 (desert):
     vegetation albedo λ < 0.7 µm 0.10 / 0.05 / 0.20; λ > 0.7 µm 0.30 / 0.23 / 0.40;
     roughness 0.02 / 1.0 / 0.05 m; rooting-zone depth 1.0 / 1.5 / 1.0 m; upper soil layer 0.1 m.
   - p. 19, eq. (1a,b) and p. 45: snow cover of the ground S_cv = d/(0.1 m + d); **fraction of
     vegetation covered by snow F_sn = d/(10 z₀v + d)** (d snow depth, z₀v the vegetation
     roughness): tall canopies mask the snow.
9. **Petoukhov, V. et al., 2000:** *CLIMBER-2 … Part I.* Clim. Dyn. **16**, 1–17. Copy: MPG PuRe.
   §4 only: land types forest/grass/desert, BATS-based, vegetation per Brovkin et al. (1997).
   No constants.

## Not fetched or not read

- **The constants c, a, a_for, b of the GDD tree equation (Brovkin et al. 2002, A11)** and the
  NPP-dependent τ (A7, m_i): not in any source I could open. The PIK technical report on VECODE
  cited by Brovkin et al. (2002) ("in preparation") was not found. Cramer et al. (2001, Global
  Change Biol. 7, 357) has a VECODE appendix but every open copy (HAL, PuRe) refused automated
  access. Brovkin et al. (1997) itself has only the T-based eq. (2).
- **Second search, 2026-12-13 (owner question 36, step (c)): the GDD tree constants are still
  not found.** Read: Brovkin et al. (2002, GBC 16, 1139) again (Table 3 and Appendix A: a, a_for,
  b, c listed as "const."); Brovkin, Ganopolski, Claussen, Kubatzki & Petoukhov (1999, Global
  Ecol. Biogeogr. 8, 509–517; AWI ePIC 13568, all 6 pages: VECODE described in words as a
  function of precipitation, temperature and growing degree-days, no equations, no constants);
  the Clim. Past 18, 1897 (2022) CLIMBER-2 Sahara paper, §2.1 (cites Brovkin et al. 1997 for the
  method and Brovkin et al. 2002 for the parameter values; the last third of the page was not
  read). Not open: Cramer et al. (2001) on HAL (bot check again) and on PIK PuRe (item_11485, no
  file attached); Brovkin et al. (2006, Clim. Dyn.) at UCLouvain (returned an HTML page, not the
  PDF). The form stays as it is (ruling 6); a seasonal form is proposed in `docs/progress.md`.
- **Third search, 2026-12-16 (owner decision on questions 43–45, ruling 5): the constants are not in the owner's
  copies either.** Read in full from `out/papers` (not committed): Cramer et al. (2001, Global Change Biol. 7, 357–373;
  VECODE is one of six DGVMs; Table 1 describes the processes in words, no equations or constants) and Brovkin et al.
  (2006, Clim. Dyn. 26, 587; the EMIC land-cover intercomparison; no VECODE constants). So c, a, a_for, b were
  **fitted** to the 1997 form over Earth's present land (`tools/fit_tree_gdd.py`, f_max 0.95 and G_min 800 K d
  published): c 1.0 (at its bound), a 3.148, a_for 34.18, b 3.73 × 10⁻⁵; rms 0.158 against eq. (2), the "large"
  side of the rule stated before the fit (> 0.15). The difference sits in cells with GDD₀ ≤ 800 K d (14.6 % of
  land, 86 % of the squared difference), the cold oceanic climates where eq. (2) overestimates trees (Brovkin et al.
  1997, p. 259). **Assumption, not adopted; the code is unchanged** (owner stop, question 47).
  **Owner decision on questions 43, 46 and 47, ruling 5 (option (a)):** the difference is accepted as the intended
  effect of G_min; the constants go in as fitted (full precision, `VegetationParams::default`), labelled an
  assumption, c at its upper bound; selectable as `[vegetation] tree_form = "gdd_a11"`, the 1997 form stays the
  default (`"brovkin1997"`); vegetation itself stays off by default, no 3-D coupling yet.
- Wang, Mysak, Wang & Brovkin (2005, Clim. Dyn. 24, 469): not open.
- The ECHAM5 report (Roeckner et al. 2003, MPI Report 349) was opened to look for a bare-soil
  evaporation rule; its land chapter does not give one. No other source for "β of bare soil
  limited to a thin top layer" was read.
- Ramankutty & Foley (1999), Fraedrich et al. (1999), Kleidon et al. (2000), Claussen (1998):
  not needed for item 1, not read.

## What the code uses (see docs/pv-vegetation-design.md for the reasons)

| Quantity | Value | Source |
|---|---|---|
| tree equilibrium f*(T, P) | eq. (2) with f_max 0.95, α 3, T_min −15 °C, a 2.6e6, β 0.45, γ 0.155 | Brovkin et al. 1997, p. 255, 257 |
| vegetated equilibrium v*(GDD₀, P) | eq. (1) with α 0.0011, β 28 mm/yr, γ 1.7e-4, GDD offset 900 K d | Bathiany et al. 2012, p. 1777 |
| dynamics on f and v, v_min 0.1, τ_v switch | (A8)–(A10) | Brovkin et al. 2002, p. 86-18, Table 3 |
| τ trees 100 yr, τ grass 10 yr | from "years to a decade" / "a century for boreal forests" | Claussen et al. 1999, p. 2039 (VECODE computes τ from NPP; no fixed value published) |
| albedo trees 0.05 / 0.23, grass 0.10 / 0.30 | BATS types 3 and 2 | Dickinson et al. 1993, Table 2 |
| bare albedo | the model's bare land (SPEC §9.4.6, 0.15 / 0.30) or a soil map | SPEC.md §9.4.6 |
| roughness trees 1.0 m, grass 0.02 m | BATS types 3 and 2 | Dickinson et al. 1993, Table 2 |
| roughness bare 0.004 m | desert | Brovkin et al. 1998, Table 2 |
| canopy snow masking F_sn = d/(10 z₀ₜ + d) | trees only | Dickinson et al. 1993, p. 45 |
| bucket trees 250, grass 150, bare 100 kg m⁻² | bucket depths 0.25 / 0.15 / 0.10 m | Goosse et al. 2010, Table 3 |
