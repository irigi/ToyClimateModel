# Question 181: snow under and on the forest canopy — design note (no code)

Written 2026-12-21 on `pv-3d`, for the coordinator's step 3 (ruling 4 of 2026-12-20: "a design note from published
schemes, not an invented one"). **Design only: nothing is built, no default, criterion or SPEC.md changes, nothing is
tuned.** Only sources that were opened are cited; the two that could not be opened are listed in §2 with what they
would settle.

## 1. The problem, as measured

- The model's tree part sees snow only on the canopy: s_t = d/(k z₀ₜ + d), d = S/ρ_snow, k = 10, z₀ₜ = 1 m (BATS
  p. 45; `crates/toyclim-core/src/surface/vegetation/cover.rs:49-57`). For 0.2–0.3 m of snow s_t is 0.02–0.03.
- The ground under the trees, and the snow on it, is never seen: the tree tile's albedo is blend(α_tree, α_snow, s_t)
  (`cover.rs:76-80`), whatever the snow on the ground.
- Result (entry "2026-12-20 — PV in 3-D", ruling 3): visible albedo of snow-covered forest cells 0.128 against MODIS
  0.36 (evergreen needleleaf) and 0.39 (mixed forest) at 0.47 µm (Moody et al. 2007, abstract only). Snow masking
  carries +1.54 of the +4.53 W m⁻² clear-sky SW change over land (an estimate from monthly means).

## 2. Sources

| source | state | where |
|---|---|---|
| Lawrence et al., *Technical Description of version 5.0 of the Community Land Model (CLM)*, NCAR (the "CLM5.0 Documentation"), 337 pp. | **opened and read** in the parts below; downloaded 2026-12-21 from `https://www2.cesm.ucar.edu/models/cesm2/land/CLM50_Tech_Note.pdf` | `/home/blue-whale/Projects/ToyClimateModel/out/papers/clm50_tech_note.pdf` |
| Essery (2013), GRL 40, 5521–5525, doi:10.1002/grl.51008 | **not opened**: Wiley 403 (both PDF routes), the CORE copy (`core.ac.uk/download/28974876.pdf`) 403, the Edinburgh research portal 403 (2026-12-21) | — |
| Roesch, Wild, Gilgen & Ohmura (2001), Clim. Dyn. 17, 933–946, doi:10.1007/s003820100153 | **not opened**: Springer answers with a browser challenge; no open copy found | — |

Page numbers below are the **printed** page numbers of the CLM5 note (PDF page = printed + 8). Roesch et al. (2001) is
named only where the CLM note itself cites it.

## 3. What CLM5 does (transcribed)

CLM separates three things the toy model lumps into s_t.

**(a) The ground under the canopy, seen through it.** Radiation in the canopy is a two-stream problem in the
cumulative leaf + stem area L + S (Dickinson 1983, Sellers 1985, as in Bonan 1996; eqs. 3.1–3.2, p. 25):

  −μ̄ dI↑/d(L+S) + [1 − (1 − β)ω] I↑ − ωβ I↓ = ω μ̄ K β₀ e^{−K(L+S)}   (3.1)
  μ̄ dI↓/d(L+S) + [1 − (1 − β)ω] I↓ − ωβ I↑ = ω μ̄ K (1 − β₀) e^{−K(L+S)}   (3.2)

with K = G(μ)/μ, G(μ) = φ₁ + φ₂ μ, φ₁ = 0.5 − 0.633 χ_L − 0.33 χ_L², φ₂ = 0.877 (1 − 2φ₁) (eq. 3.3, p. 25), and
μ̄ = (1/φ₂)[1 − (φ₁/φ₂) ln((φ₁ + φ₂)/φ₁)] (eq. 3.4, p. 25). The lower boundary is the **ground albedo**, and "the direct
beam flux transmitted through the canopy, per unit incident flux, is e^{−K(L+S)}" (p. 27, with eqs. 3.17–3.22). The
ground albedo is (eqs. 3.58–3.59, p. 29)

  α_g = α_soi (1 − f_sno) + α_sno f_sno,

f_sno the snow-covered fraction of the **ground** (§8.1). So snow on the ground under trees brightens the tile through
the gaps of the canopy, by an amount set by L + S and the sun angle. This is the term the toy model lacks.

**(b) Snow on the canopy.** The canopy's optical parameters are weighted by the canopy snow-covered fraction f_can,sno
(eqs. 3.5–3.7, p. 26):

  ω = ω^veg (1 − f_can,sno) + ω^sno f_can,sno, and the same for ωβ and ωβ₀;

intercepted-snow optics ω^sno = 0.8 (vis) / 0.4 (nir), β^sno = β₀^sno = 0.5 (Table 3.2, p. 29, from Sellers et al.
1986). f_can,sno comes from an interception store (p. 79–80):

  f_pi,ice = α_sno {1 − exp[−0.5 (L + S)]}, α_sno = 1   (7.5)
  W_can,sno^max = p_sno (L + S), p_sno = 6 kg m⁻² (Pomeroy et al. 1998)   (7.13)
  unloading q_unl,wind = u W_can,sno / (1.56 × 10⁵ m), q_unl,temp = W_can,sno (T − 270 K) / (1.87 × 10⁵ K s) > 0,
  q_unl,tot = min(q_unl,wind + q_unl,temp, W_can,sno)   (7.14–7.16; "similar to Roesch et al. (2001)")
  f_can,sno = [W_can,sno / (p_sno (L + S))]^{3/20} ≤ 1 for L + S > 0, else 0   (7.25, p. 80)

**(c) Burial of the vegetation by the snowpack** (Wang and Zeng 2009; eqs. 2.1–2.2, p. 17): the exposed areas are
A = A* (1 − f_veg^sno), with f_veg^sno = (z_sno − z_bot)/(z_top − z_bot) for trees and shrubs and
min(z_sno, z_c)/z_c, z_c = 0.2 m, for grass and crops; exposed L, S below 0.05 are set to zero, and "if the sum of
exposed leaf and stem area is zero, then the surface is treated as snow-covered ground".

**(d) Snow cover of the ground** (Swenson and Lawrence 2012; §8.1, pp. 93–95): on snowfall
f_sno^{n+1} = 1 − (1 − tanh(k_accum q_sno Δt))(1 − f_sno^n), k_accum = 0.1 (8.1); on melt
f_sno = 1 − [cos⁻¹(2R_sno − 1)/π]^{N_melt}, R_sno = W_sno/W_max (8.2), N_melt = 200/min(10, σ_topo) (8.3), σ_topo the
standard deviation of elevation inside the cell.

Inputs CLM takes from Earth maps (p. 16, §2.1.3; p. 17, §2.1.4; p. 30): LAI from MODIS (Myneni et al. 2002), tree
heights from ICESat (Simard et al. 2011), soil colour fitted to MODIS albedo, σ_topo from a 1 km DEM. Leaf and stem
optics per plant type: Table 3.1, p. 29 (e.g. needleleaf evergreen boreal χ_L 0.01, α_leaf 0.07 / 0.35, τ_leaf 0.05 /
0.10).

## 4. What a toy-model version could be (proposals, for the owner; nothing chosen)

The toy model has no LAI, no canopy heights, no canopy water store and one bulk snow mass per land cell.

- **Option A (closest to the source):** give the tree type a constant exposed area L + S (a knob per type, the same
  on every planet) and solve CLM's two-stream (3.1–3.2, the coefficients of eqs. 3.23–3.57, pp. 27–28, still to be transcribed) for
  the tree tile over a ground of albedo blend(bare, snow, s_ground) — the model's existing S/(S + S_c) as f_sno. Canopy
  snow by (3.5–3.7) with f_can,sno from the present s_t until an interception store exists. Needs: a source for L + S
  of the tree type as a constant (CLM gives maps, not a constant; **not found**), and the cosine of the zenith angle
  at the surface call (available in the radiation; not checked where).
- **Option B (adds a store):** A plus the interception store (7.5, 7.13–7.16, 7.25): a new prognostic per land cell,
  with its own water and energy bookkeeping and closure tests (owner rule 2). Larger change.
- **Option C (a reduced form):** a closed-form "gap fraction" weighting, e.g. tile albedo from e^{−K(L+S)} between
  canopy and ground. **No opened source gives it**; Essery (2013) is said to fit such a masking form to MODIS (question
  181's description), but it was not opened. Until it is, C would be invented and is not proposed.

Burial (c) matters for grass (z_c = 0.2 m) and is already approximated by the model's S/(S + S_c) for grass and bare
ground; for trees it needs canopy heights, which CLM takes from a map.

**Expected, not measured:** with option A the snowy-forest visible albedo rises from 0.128 towards the MODIS range;
how far depends on L + S, which has no sourced constant yet. No number is estimated here.

## 5. Check against "one general model"

- Every element of options A and B is physics with **per-type constants** plus the model's **own state** (snow mass
  and depth, sun angle, wind, temperature). None needs an Earth map. **Passes**, on condition that:
  - L + S is a per-type constant or comes from the model's own state, **never** the MODIS LAI maps;
  - tree heights (for burial) are per-type constants, **never** the ICESat map;
  - no soil colour fitted to MODIS is used (the bare albedo stays the cell's `land_albedo`, trap T3);
  - σ_topo (8.3), if used, comes from the planet's own heightmap, which every planet (Earth, imported, generated,
    painted) has; a planet without subgrid relief gets the flat limit N_melt = 20.
- Constants fitted to Earth observations (p_sno from Pomeroy et al., snow optics from Sellers et al. 1986, k_accum,
  the unloading constants) are allowed as **Earth-tuned constants used unchanged on every planet**, as VECODE's are.
- Fitting any of these, or L + S, to MODIS snowy-forest albedo is **Earth tuning**: allowed only on Earth targets,
  logged in `docs/tuning.md`, and not while Earth is frozen without the owner (owner rule 7; ruling 7 of 2026-12-20:
  PV cannot become the default without a new Earth tuning).

## 6. Not done

- Essery (2013) and Roesch et al. (2001) not opened (§2). If the owner can supply the PDFs (e.g. through
  `~/Downloads`), they go into `out/papers` and §3–§4 are revisited.
- CLM's two-stream solution coefficients (σ, s₁, h₁–h₁₀; eqs. 3.36–3.57, p. 28) not transcribed.
- No sourced constant L + S for a generic tree type.
- No code, no test, no run.
