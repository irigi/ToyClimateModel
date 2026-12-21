# Question 181: snow under and on the forest canopy — design note (no code)

Written 2026-12-21 on `pv-3d`, for the coordinator's step 3 (ruling 4 of 2026-12-20: "a design note from published
schemes, not an invented one"); **extended the same day with Essery (2013) and Roesch et al. (2001)**, which the owner
supplied, and with the snow-covered maxima of Gao et al. (2005). **Design only: nothing is built, no default, criterion
or SPEC.md changes, nothing is tuned.** Only sources that were opened are cited, with the page numbers printed on the
page.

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
| Lawrence et al., *Technical Description of version 5.0 of the Community Land Model (CLM)*, NCAR (the "CLM5.0 Documentation"), 337 pp. | **opened and read** in the parts of §3; downloaded 2026-12-21 from `https://www2.cesm.ucar.edu/models/cesm2/land/CLM50_Tech_Note.pdf` | `/home/blue-whale/Projects/ToyClimateModel/out/papers/clm50_tech_note.pdf` |
| Essery, R. (2013), "Large-scale simulations of snow albedo masking by forests", GRL 40, 5521–5525, doi:10.1002/grl.51008 | **opened and read in full** (5 pp.; identity checked on the title page, p. 5521: title, author, journal, volume, pages and DOI as cited in question 181); supplied by the owner 2026-12-21 | `/home/blue-whale/Projects/ToyClimateModel/out/papers/essery2013.pdf` |
| Roesch, A., Wild, M., Gilgen, H. & Ohmura, A. (2001), "A new snow cover fraction parametrization for the ECHAM4 GCM", Clim. Dyn. 17, 933–946, doi:10.1007/s003820100153 | **opened and read** pp. 933–941, 944–945 (identity checked on the title page, p. 933: title, the four authors, Climate Dynamics (2001) 17: 933–946); supplied by the owner 2026-12-21. The DOI is not printed on the PDF's pages; it is the one question 181 gives | `/home/blue-whale/Projects/ToyClimateModel/out/papers/roesch2001.pdf` |
| Gao, F., Schaaf, C. B., Strahler, A. H., Roesch, A., Lucht, W. & Dickinson, R. (2005), JGR 110, D01104, doi:10.1029/2004JD005190 | **opened**, Tables 1 and 2 (pp. 7 and 11 of 13) and ¶12–16 (p. 4); used here only for the snow-covered maxima (§3C); its snow-free values are ruling 7's check (entry of 2026-12-21 (3)) | `/home/blue-whale/Projects/ToyClimateModel/out/papers/gao2005.pdf` |

Page numbers: CLM5 printed page numbers (PDF page = printed + 8); Essery and Roesch the journal page numbers (Essery
PDF page = printed − 5520, Roesch PDF page = printed − 932); Gao "n of 13". Sources cited only through these papers
(CLASS: Verseghy 1991; ECHAM5: Roesch & Roeckner 2006; Moody et al. 2007 beyond its abstract) were **not opened**.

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

## 3A. What Essery (2013) does (transcribed)

Essery compares three ways climate models compute the albedo of snow-covered forest (the classes of Qu & Hall 2007),
**run offline with observed snow and vegetation as inputs** (p. 5521, ¶4), against MODIS MCD43C3 broadband white-sky
albedo, 2006–2010, 0.5° Northern Hemisphere grid (p. 5521 ¶3, p. 5523 ¶10).

- **Eq. (1)** (Qu & Hall type 3, e.g. MOSES), p. 5521:
  α = (1 − f_s) α₀ + f_s α_s,
  α₀, α_s the snow-free and deep-snow albedos, "both of which depend on vegetation type", f_s the snow-covered fraction
  of the surface.
- **Eq. (2)** (Qu & Hall type 2, ECHAM5 [Roesch & Roeckner 2006], CLASS), pp. 5521–5522:
  α = f_g [(1 − f_s) α_g0 + f_s α_gs] + (1 − f_g) [(1 − f_c) α_c0 + f_c α_cs],
  f_g the canopy gap fraction, α_gs, α_g0 the albedos of snow on the ground and of snow-free ground, f_c the
  snow-covered fraction of the canopy with albedo α_cs, α_c0 the snow-free canopy. "ECHAM5 sets α_cs = 0.2 and
  calculates the gap fraction as f_g = exp(−Λ) for forests with plant area index Λ (including leaves and stems)"
  (p. 5522). Note the extinction: ECHAM5 as Essery describes it uses e^{−Λ} with the plant area index; Roesch et al.
  (2001, eq. 8, CLASS) use e^{−0.5 LAI} or e^{−1.5 LAI} by leaf type (§3B).
- **Two-stream** (Qu & Hall type 1, CLM [Oleson et al. 2010]): "for dense needleleaf forests which completely mask the
  albedo of the underlying ground, CLM parameter values give a snow-free albedo of 0.1 and a maximum albedo of 0.25
  with snow on the canopy" (p. 5522).
- **Fitted parameters, Table 1** (p. 5523): eq. (1) fitted to MODIS albedo maps (Powell's method, mean squared
  difference) with AVHRR or MODIS land cover:

  | PFT | α₀ AVHRR | α_s AVHRR | α₀ MODIS | α_s MODIS |
  |---|---|---|---|---|
  | broadleaf tree | 0.13 | 0.23 | 0.16 | 0.17 |
  | needleleaf tree | 0.08 | 0.17 | 0.06 | 0.06 |
  | grass | 0.18 | 0.52 | 0.17 | 0.55 |
  | shrub | 0.14 | 0.50 | 0.13 | 0.62 |

  "The fitted parameters depend on the land cover data used and should be regarded as effective values" (p. 5525,
  ¶16). The needleleaf α_s with MODIS land cover equals its α₀: snow has no visible effect on that PFT's effective
  albedo.
- **Inputs of the snow-covered test (§3.1, p. 5523):** f_s = 1, f_c = 0; March leaf and stem areas of Lawrence & Chase
  (2007), "giving area-average plant area indices of 3.1 for needleleaf trees and 0.8 for deciduous broadleaf trees".
- **Result, Table 2** (p. 5523), snow-covered albedo against MODIS:

  | method | bias | RMS | correlation |
  |---|---|---|---|
  | eq. (1), MODIS land cover (fitted) | 0.004 | 0.05 | 0.92 |
  | eq. (1), AVHRR land cover (fitted) | 0.01 | 0.09 | 0.75 |
  | eq. (2), f_c = 0 | 0.02 | 0.07 | 0.88 |
  | eq. (2), f_c = 1 | 0.05 | 0.08 | 0.87 |
  | two-stream, f_c = 0 | 0.03 | 0.07 | 0.89 |
  | two-stream, f_c = 1 | 0.08 | 0.11 | 0.86 |

  "Assuming complete canopy snow cover (f_c = 1) increases positive biases" (p. 5523 ¶11). Conclusion (p. 5524 ¶16):
  "Despite great differences in complexity, the three parametrizations gave similar predictions"; "Most of the
  correlation between predicted and observed albedos came from land cover data." Roesch & Roeckner (2006) found ECHAM5's
  boreal winter albedo too high "due to the use of unrealistically low values for plant area indices" (p. 5524 ¶14).
- **Canopy snow (§3.2, p. 5523), eq. (3):** dS_c/dt = c S_f − τ⁻¹ S_c, interception efficiency c = 0.25, removal
  timescale τ = 10 days; S_c ≤ S_c,max = 0.2 Λ (unit not printed; Roesch eq. 12 gives the same 0.2 in mm, i.e.
  kg m⁻², per unit LAI); "all snows are removed from the canopy when the air temperature exceeds 0 °C"; f_c = S_c/S_c,max.
- **Snow-cover fraction:** Essery uses **no** snow-cover-fraction formula: f_s comes from IMS 24 km binary snow maps
  averaged to 0.5° (p. 5523 ¶13), an observation. Bare ground takes a MODIS-derived snow-free albedo map (Houldcroft et
  al. 2009) (p. 5523 ¶13).

## 3B. What Roesch et al. (2001) do (transcribed)

ECHAM4 at T42; the paper replaces ECHAM4's snow cover fraction (SCF) and its forest snow albedo.

- **ECHAM4 before (the control), p. 934:** α_sfc = (1 − f_s) α_sb + f_s α_s (eq. 1); f_s = S_n/(S_n + S_n*), S_n the snow
  water equivalent in metres, S_n* = 0.01 m (eq. 2); α_s = α_smax − (α_smax − α_smin)(T_s − T₀)/(T_m − T₀), T₀ = 263.15 K,
  T_m = 273.15 K (eq. 3); α_smin(a_f) = a_f α_smin(a_f = 1) + (1 − a_f) α_smin(a_f = 0) and the same for α_smax (eq. 4),
  a_f the forest fraction; Table 1 (p. 934): snow on land a_f = 0: 0.4 / 0.8, a_f = 1: 0.3 / 0.4 (α_smin / α_smax);
  land ice 0.6 / 0.8; sea ice 0.5 / 0.75.
- **SCF, flat non-forested land (§4.1, p. 937), eq. 6:** f_s = b tanh(a S_n), **a = 100 m⁻¹, b = 0.95**, a
  Marquardt least-squares fit to NOAA/NESDIS weekly snow charts against USAF snow-depth climatology on T106 cells with
  < 10 % forest and σ_z < 300 m (monthly fits Dec–Mar: a = 105, 98, 102, 103 m⁻¹, b = 0.96, 0.96, 0.94, 0.95).
  Greenland and Antarctica were excluded from the fit (p. 937).
- **SCF, mountains (§4.2, p. 938), eq. 7** (Météo-France form, Douville et al. 1995a):
  f_s = 0.95 tanh(100 S_n) √[1000 S_n / (1000 S_n + ε + 0.15 σ_z)], σ_z the standard deviation of the subgrid
  orography in metres, here from a 30″ (about 1 km) global DEM (p. 938); ε a small number. It tends to eq. 6 for small σ_z.
- **Snow-covered forest (§4.3.1, p. 939), from CLASS (Verseghy 1991):**
  - sky view factor SVF = e^{−0.5 LAI} (needleleaf trees), e^{−1.5 LAI} (broadleaf trees) (eq. 8);
  - α_for = SVF · α_g + (1 − SVF) α_c (eq. 9), α_g the albedo of the ground under the canopy; "the snow albedo on the
    ground is assumed to be the same as in the open area" (Pomeroy & Dion 1996);
  - α_c = f_sc α_sc + (1.0 − f_sc) α_c,snowfree (eq. 10), α_sc = 0.20 "from values given in the literature";
  - f_sc = S_nc/S_nc,max (eq. 11), S_nc,max = a₁ · LAI, a₁ = 0.2 mm (eq. 12): "for LAI = 5, an amount of snow equal to
    1 kg m⁻² … is sufficient to fill the canopy storage capacity".
- **Interception store (§4.3.2, pp. 939–940):** ∂S_nc/∂t = P_sc − S_nc [f(T₁) + f(v)] − E_sc (eq. 13);
  f(T₁) = (C₁ + T₁)/C₂, C₁ = −270.15 K, C₂ = 1.87 × 10⁵ K s, zero below −3 °C (eq. 14); f(v) = v/C₃, C₃ = 1.56 × 10⁵ m,
  v the 10 m wind (eq. 15). (CLM5's eqs. 7.14–7.16 are these, "similar to Roesch et al. (2001)".)
- **Validation (p. 940–941):** BOREAS Old Jack Pine, April 1996, with LAI = 3, SCF from eq. 6, α_c,snowfree = 0.083,
  snow albedo 0.8 → 0.4 by eq. 3: "the upper albedo limit of approximately 0.25 is well simulated"; deficiencies: the
  rise after slight snowfall too high (canopy capacity perhaps 2× too small), the fall after snowfall too slow, "in
  cases with low sun, the influence of the sky view factor (SVF) is occasionally overestimated" (p. 941).
- **Whole grid box, eq. 16 (p. 941):** α = [1 − a_f(1 − SVF)] · [f_s,nf α_s + (1 − f_s,nf) α_snfr] + a_f (1 − SVF) α_for,
  "the canopy openings must be counted to the forest-free part"; the list under it defines α_for as "forest albedo
  (Eq. 10)", i.e. the closed-canopy α_c of eq. 10, not eq. 9 (otherwise the ground would be counted twice). f_s,nf from
  eq. 7, α_snfr the snow-free unforested albedo.
- **Effect in ECHAM4 (Table 4, p. 944, MOD3 against CTRL, NH land with snow in February, annual means):** surface
  albedo 0.29 against 0.31 (−0.02), 2 m temperature +0.6 K; differences about 3× larger in MAM (p. 944). "A crude
  estimate of the maximum surface albedo of snow-covered evergreen forests, as calculated with CLASS, leads to a value
  of approximately 0.25 … (1) SVF = 5–6 % (Eq. 8 for needleleaf trees with LAI = 6), and (2) snow on the ground with
  α_s = 0.8", against ECHAM4's 0.4 (p. 945).

## 3C. Snow-covered forest maxima from Gao et al. (2005) (for scale only)

Gao Table 1 (p. 7 of 13): "latitude-averaged maximum totally snow-covered albedo" (SNO_max; the 3-year maximum of 10°
band means of annual maxima over 100 % snow-covered, high-quality CMG pixels, p. 4 ¶14), white-sky:

| IGBP class | visible, 70–60 / 60–50 / 50–40 / 40–30°N | shortwave, same bands |
|---|---|---|
| 1 evergreen needleleaf | 0.279 / 0.278 / 0.246 / 0.228 | 0.249 / 0.258 / 0.241 / 0.227 |
| 3 deciduous needleleaf | 0.425 / 0.436 / – / – | 0.357 / 0.368 / – / – |
| 5 mixed forest | 0.285 / 0.289 / 0.273 / – | 0.243 / 0.268 / 0.261 / – |
| 10 grasslands | 0.831 / 0.839 / 0.847 / 0.843 | 0.701 / 0.721 / 0.729 / 0.711 |

These are upper bounds ("high-surface-albedo upper boundaries", p. 4 ¶15), not the means a model cell should match;
Moody et al. (2007)'s 0.36 / 0.39 (abstract) remain the target named in question 181. Both are Earth observations:
anything fitted to them is Earth tuning (§5).

## 4. What a toy-model version could be (proposals, for the owner; nothing built)

The toy model has one tree type (no needleleaf/broadleaf split), no LAI, no canopy heights, no canopy water store and
one bulk snow mass S per land cell; snow on grass and bare ground covers s_g = S/(S + S_c) (S_c = 8.8 kg m⁻², an Earth-tuned
value of 2026-12-03, `config/blocks.rs:546-548`, `surface/albedo.rs:52`); the snow albedo is CAM6's (0.96 / 0.68 dry, `surface/albedo.rs:48`).

- **Option G — gap fraction / sky view (Roesch et al. 2001 eqs. 8–10 and 16; Essery 2013 eq. 2 = ECHAM5).** Split the
  tree weight f into f·SVF, which sees the ground (ground snow by the model's own s_g; the snow-free ground under trees
  takes the grass albedo — **my choice**, Roesch's α_snfr is "the albedo of unforested and snow free surfaces"), and
  f·(1 − SVF), the closed canopy α_c = f_sc α_sc + (1 − f_sc) α_tree (eq. 10). SVF = e^{−k·LAI} (eq. 8). f_sc either 0
  (Essery's f_c = 0 case) or the present s_t until a store exists. **No new state.** Constants: k and LAI for the one
  tree type, α_sc = 0.20 (Roesch p. 939, broadband; using it in both bands is **an assumption**).
- **Option A — CLM two-stream** (as before: CLM5 eqs. 3.1–3.7, 3.58–3.59; §3). Same ground-through-gaps term, angle- and
  band-resolved. Needs the coefficients of eqs. 3.23–3.57 (not transcribed), L + S per type, and the cosine of the
  zenith angle in the surface call.
- **Option I — interception store** (CLM5 7.5, 7.13–7.16, 7.25; Essery eq. 3; Roesch eqs. 11–15). Adds a prognostic
  S_c per land cell to G or A, giving f_sc. Needs its own water and energy bookkeeping and closure tests.
- **Option F — Essery eq. 1 with fitted deep-snow albedos per type** (Table 1, p. 5523): α = (1 − f_s)α₀ + f_s α_s with
  α_s(tree) from the fit. Broadband only.
- **Option E4 — ECHAM4's forest-dependent snow albedo** (Roesch eqs. 3–4, Table 1, p. 934): the snow albedo itself falls
  with the forest fraction (0.4 / 0.8 at a_f = 0 to 0.3 / 0.4 at a_f = 1).
- **Not a masking option, recorded only — SCF S:** Roesch eq. 6 (f_s = 0.95 tanh(100 S_n)) or eq. 7 (with σ_z) in place
  of S/(S + S_c). It changes every snowy land cell, the PV-off Earth included, so it is a default change (owner
  rule 4) and an Earth tuning question, not part of question 181.

**Expected, not measured** (arithmetic on the formulas for a pure forest cell, ground fully snow-covered by dry snow,
α_tree 0.05 / 0.23, f_sc = 0 or 1, visible band unless marked): the present scheme with S = 100 kg m⁻² gives s_t = 0.029
and 0.077. Option G gives:

| k (eq. 8) | LAI | SVF | visible, f_sc = 0 | visible, f_sc = 1 | near-IR, f_sc = 0 |
|---|---|---|---|---|---|
| 0.5 (needleleaf) | 3.0 (Roesch's BOREAS value, p. 940) | 0.223 | 0.253 | 0.370 | 0.330 |
| 0.5 | 3.1 (Essery's NH needleleaf mean, p. 5523) | 0.212 | 0.243 | 0.361 | 0.326 |
| 1.5 (broadleaf) | 3.1 | 0.010 | 0.059 | 0.207 | 0.234 |
| 1.5 | 0.8 (Essery's deciduous broadleaf mean) | 0.301 | 0.324 | 0.429 | 0.366 |

So the result is set almost entirely by k·LAI: the same scheme spans 0.06–0.43 in the visible. The model's measured 0.128
(question 181) is a cell mean over monthly means with partial snow and mixed cover, not a pure-state number; the table
is not compared with it one to one.

## 5. Check against "one general model", per option

| option | inputs | on an invented planet? | constants to choose or fit |
|---|---|---|---|
| G | f, S (→ s_g), T_s (snow albedo), per-type k, LAI, α_sc | **yes**: f, S, T_s are the model's state; k, LAI, α_sc are constants, the same on every planet | k: 0.5 or 1.5 (sourced, but the model's single tree type forces a choice — **mine to label**); LAI: no generic sourced constant (3 at one BOREAS site; 3.1 an NH area mean from Lawrence & Chase maps; 6 in Roesch's p. 945 estimate) |
| A | f, S, μ (sun), per-type L + S, χ_L, leaf/stem optics, snow optics | **yes**, if L + S is a constant (never the MODIS LAI map) | L + S; leaf optics from CLM Table 3.1 per type (sourced, Earth-measured, used unchanged) |
| I | snowfall, T, wind, S_c (new state) | **yes** (all model fields) | c = 0.25, τ = 10 d (Essery) or C₁–C₃ (Roesch) or CLM's: sourced Earth constants, used unchanged |
| F | f_s, per-type α₀, α_s | constants exist anywhere, **but** they are effective values of a fit to MODIS Earth albedo with a given Earth land-cover map ("depend on the land cover data used", p. 5525) and broadband only (the model's band split follows the star, `albedo.rs:62`); needleleaf α_s = α₀ means snow is invisible on trees by construction | α_s per type = a fit to Earth observations |
| E4 | a_f (= f), T_s | **yes** | Table 1 values are ECHAM4's; they replace CAM6 snow albedo on all land |
| S (not masking) | S, σ_z | **yes** if σ_z comes from the planet's own heightmap (the model has no subgrid σ_z yet: no match for `subgrid`/`orog_std` in `crates/toyclim-core/src`); a = 100 m⁻¹, b = 0.95 are an Earth fit that excluded Greenland and Antarctica | a, b |

**No option needs an Earth-only input**, provided LAI / L + S and tree heights are per-type constants and σ_z is the
planet's own. Essery's and CLM's *experiments* used Earth maps (IMS snow, Lawrence & Chase LAI, MODIS land cover,
Houldcroft soil albedo); a toy-model version takes none of them.

**What would have to be fitted, and who decides.** Option G has two free numbers for the one tree type (k and LAI, or
their product). Choosing them from an opened source and labelling the choice is design; **choosing them so that the
model's snowy-forest albedo matches MODIS (Moody 2007, Gao 2005 SNO_max, Essery's maps) is Earth tuning**: allowed only
on Earth targets, logged in `docs/tuning.md`, and **not while Earth is frozen without the owner** (owner rule 7; ruling 7
of 2026-12-20: PV cannot become the default without a new Earth tuning). The same holds for α_s in option F (a fit by
definition), Roesch's a, b, and any change of S_c.

## 6. Ranking (coordinator asked for it; nothing chosen, nothing built)

1. **G, gap fraction / sky view, f_sc = 0 first.** Evidence: in Essery's test the unfitted eq. (2) with f_c = 0 scores bias
   0.02, RMS 0.07, r 0.88 against MODIS, close to the fitted eq. (1) (0.004 / 0.05 / 0.92) and as good as the two-stream
   (0.03 / 0.07 / 0.89) (Table 2, p. 5523); Roesch et al. reproduce BOREAS's upper albedo limit ≈ 0.25 with it (p. 941)
   and lower ECHAM4's NH snow-season albedo by 0.02 (Table 4, p. 944). It adds exactly the missing term (ground snow
   through the gaps), needs no new state, keeps two bands, and passes §5. Against it: the result is set by k·LAI
   (§4 table), which has no generic sourced value for a single tree type; low-sun overestimate (Roesch p. 941); too-low
   PAI made ECHAM5 too bright (Essery p. 5524).
2. **A, CLM two-stream.** Same skill in Essery's test (Table 2), physically fuller (sun angle, bands), but "much too long
   to reproduce" in a short paper (Essery p. 5522), coefficients not transcribed, and the same L + S problem as G. Worth
   it only if G's angle error matters.
3. **I, interception store** (add-on to 1 or 2). Essery: f_c = 1 raises the bias (0.02 → 0.05 for eq. 2, p. 5523); the
   store changes albedo for days after snowfall (Roesch Fig. 6, p. 941) but adds a prognostic with conservation tests
   (owner rule 2). Later, if at all.
4. **F, fitted α_s per type.** Best fit, but a fit to Earth by construction, land-cover-dataset dependent and broadband;
   it hides the mechanism (needleleaf α_s = α₀). Fails the spirit of one general model on other stars.
5. **E4, ECHAM4 snow albedo by forest fraction.** The scheme Roesch et al. replaced; 0.4 for boreal winter forest against
   CLASS's 0.25 (p. 945); changes snow albedo on all land.

**Recommendation:** option **G with f_sc = 0**, as a **future step, off by default** (a vegetation key, default "off",
bitwise identical when off), built only after its single-column tests (energy closure of the tile, f = 0 returns
today's albedo exactly, pure-forest values against the §4 arithmetic). k and LAI taken from an opened source and marked
as a choice (for example k = 0.5, LAI = 3 from Roesch's BOREAS validation), never fitted to MODIS while Earth is frozen.
Turning it on is a default change and part of the next Earth tuning: owner (rule 4, ruling 7 of 2026-12-20).

## 7. Not done

- CLM's two-stream solution coefficients (σ, s₁, h₁–h₁₀; eqs. 3.36–3.57, p. 28) not transcribed.
- No sourced generic LAI (or L + S) for a single tree type; CLASS (Verseghy 1991) and Roesch & Roeckner (2006) not
  opened.
- Roesch et al. pp. 942–943 and 946 (MOD1/MOD2 results, references) not read in detail.
- No code, no test, no run.
