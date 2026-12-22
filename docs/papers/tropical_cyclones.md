# Tropical cyclones: potential intensity, genesis, size, other planets

Literature note for the design of invented storms in the drawn detail (`docs/plans/fine-detail.md` §12; owner,
2026-12-18). Written 2026-12-18 from the papers in `out/papers/` and from what could be opened online.

**How far each paper was read**:
- **full**: the whole text.
- **abstract**: only the abstract or metadata. Publisher sites refused automated download.
- **secondary**: the equation is copied from an open paper that restates it; that paper is named.

Equations are given as printed, with their numbers. The advisor named several papers from memory. Corrections to that
list are in section 6.

## 1. Potential intensity (PI)

**Bister, M. & Emanuel, K. A. (2002).** Low frequency variability of tropical cyclone potential intensity. 1.
Interannual to interdecadal variability. *J. Geophys. Res.* 107(D24), 4801. doi:10.1029/2001JD000776. **Full**
(`out/papers/bister2002.pdf`).

- **Eq. (3)**, p. ACL 26-3: Vm² = (Ts/T0) (Ck/CD) [CAPE* − CAPE]|m.
  - Vm is the largest **gradient** wind.
  - Ts is the sea-surface temperature; T0 is the mean outflow temperature.
  - Ck and CD are the exchange coefficients of enthalpy and momentum.
  - CAPE* is the CAPE of air lifted from saturation at sea-surface temperature and pressure; CAPE is that of
    boundary-layer air. Both are taken at the radius of maximum wind (|m).
  - Ts/T0, not the Carnot (Ts − T0)/Ts, comes from dissipative heating (Bister & Emanuel 1998).
- **Eq. (4)**: cp Ts ln(p0/pm) = ½ Vm² + CAPE|m. It gives the surface pressure pm at the radius of maximum wind from
  the ambient p0. Eqs. (3) and (4) are solved together by iteration, because CAPE depends on pressure (¶19).
- **Inputs** (¶19–21):
  - Ck/CD;
  - the SST;
  - temperature on levels up to 70 hPa, and humidity in the lower troposphere (RH set to 50 % above the lowest 8
    levels "has a negligible effect");
  - the surface pressure.
  - PI is not computed over land.
- **Sensitivities** (Table 2):
  - SST −0.1 K: −0.7 m/s.
  - Boundary-layer RH −10 %: +1.7 m/s.
  - Temperature at 925–200 hPa −0.25 K: almost none.
  - PI is sensitive to the temperature at 100 hPa.
- **Not in the paper**: no value of Ck/CD, no algorithm for T0, and no Coriolis parameter (PI as written does not
  depend on rotation).

**Further PI papers**:
- **Emanuel (1986)**, *J. Atmos. Sci.* 43, 585–605, doi:10.1175/1520-0469(1986)043<0585:AASITF>2.0.CO;2
  (abstract). Air–sea heat transfer alone can maintain a cyclone.
- **Emanuel (1988)**, *J. Atmos. Sci.* 45, 1143–1155, doi:10.1175/1520-0469(1988)045<1143:TMIOH>2.0.CO;2
  (abstract). Beyond a critical state there is no solution.
- **Emanuel (1995)**, *J. Atmos. Sci.* 52, 3969–3976, doi:10.1175/1520-0469(1995)052<3969:SOTCTS>2.0.CO;2
  (abstract). Ck/CD in real hurricanes lies between 0.75 and 1.5.
- **Bister & Emanuel (1998)**, *Meteorol. Atmos. Phys.* 65, 233–240, doi:10.1007/BF01030791 (metadata).
  Dissipative heating.

**Ck/CD in practice**: **0.7** in Komacek et al. (2020, eq. 3).

**T0**: the temperature at the level of neutral buoyancy of a boundary-layer parcel lifted adiabatically (Camargo et
al. 2007, p. 4821).

**Surface pressure**: no theory paper gives PI as a function of the atmosphere's total pressure. It enters only
through the saturation mixing ratio (in CAPE*) and through eq. (4). Komacek et al. (2020, Table 2) is the only
planetary test.

## 2. Genesis: indices, ventilation, humidity, shear, rotation

**Camargo, S. J., Emanuel, K. A. & Sobel, A. H. (2007).** Use of a genesis potential index to diagnose ENSO effects on
tropical cyclone genesis. *J. Climate* 20, 4819–4834. doi:10.1175/JCLI4282.1. **Full** (`camargo2007.pdf`).

- **GP** (p. 4820, unnumbered; the form of Emanuel & Nolan 2004, a conference preprint with no DOI):
  GP = |10⁵ η|^{3/2} (H/50)³ (Vpot/70)³ (1 + 0.1 Vshear)^{−2}.
  - η is the absolute vorticity at 850 hPa [s⁻¹].
  - H is the relative humidity at 600 hPa [%].
  - Vpot is the PI [m/s].
  - Vshear is |V200 − V850| [m/s].
- The constants other than the shear's are "entirely arbitrary", and the exponents are rounded to half integers.
- It is a rate per area and time only up to a missing factor.
- It uses no SST threshold on purpose: there are "no grounds for believing that 26°C is a constant of nature".
- It behaves like a threshold in PI, shear and RH. High vorticity cannot compensate when the others are unfavourable.
  Absolute vorticity shows no threshold at any finite value (p. 4823).
- Its spatial patterns agree only qualitatively with observed genesis.
- PI in the appendix, eq. (A1): as Bister & Emanuel eq. (3).

**Tang, B. & Emanuel, K. (2010).** Midlevel ventilation's constraint on tropical cyclone intensity. *J. Atmos. Sci.*
67, 1817–1830. doi:10.1175/2010JAS3318.1 (abstract).
- Ventilation lowers the steady intensity below PI.
- It sets a minimum intensity below which a storm decays.
- It sets an upper bound of ventilation beyond which no steady cyclone exists.

**Tang, B. & Emanuel, K. (2012).** A ventilation index for tropical cyclones. *Bull. Amer. Meteor. Soc.* 93,
1901–1912. doi:10.1175/BAMS-D-11-00165.1 (abstract). Genesis favours a low ventilation index. The formula, as
restated by Komacek et al. (2020; secondary):
- **eq. (1)**: VI = u_shr χm / u_p, with u_shr the shear from σ = 0.85 to the tropopause;
- **eq. (2)**: χm = (s_m^sat − s_m)/(s_SST^sat − s_b), at σ = 0.6. The terms are the mid-level entropy deficit
  over the air–sea disequilibrium.

**Hoogewind, K. A., Chavas, D. R., Schenkel, B. A. & O'Neill, M. E. (2020).** *J. Climate* 33, 1725.
doi:10.1175/JCLI-D-18-0862.1 (abstract). Source of the thresholds used by Komacek et al. (2020, Table 1); each is
Earth's 95th percentile at genesis:
- VI ≤ 0.145;
- |η| ≥ 1.2 × 10⁻⁵ s⁻¹ at σ = 0.85;
- u_p ≥ 33 m/s.

**Chavas, D. R. (2017).** *J. Atmos. Sci.* 74, 2989–2996. doi:10.1175/JAS-D-17-0061.1 (abstract). Source of the
**ventilated PI**, as restated by Komacek et al. (2020; secondary):
- eqs. (5)–(8): ũ³ − ũ + λ = 0, with ũ = u_p,VI / u_p, λ = c₁ VI and c₁ = 2/(3√3 VI_thresh);
- ũ = 1 at small VI and 0.577 at the threshold, 0 above it.

**Chavas, D. R., Camargo, S. J. & Tippett, M. K. (2025).** Tropical cyclone genesis potential using a ventilated
potential intensity. *J. Climate* 38, 1667–1689. doi:10.1175/JCLI-D-24-0186.1. Read in the arXiv preprint
(2404.01572), whose coefficients may differ from the published ones.
- **eq. (4)**: ṽ³ − ṽ + (2/(3√3)) VI/VI_max = 0, with ṽ = vPI/PI.
- **eqs. (5)–(6)**: the closed form.
- **eq. (8)**: GPI_v = (135.5 vPI η_c)^{4.90} cos φ.
  - η_c = min(3.7 × 10⁻⁵ s⁻¹, η) (Tippett et al. 2011).
  - The cos φ is the area of a latitude-longitude cell, not a rule by latitude.

**Further genesis papers**:
- **Tippett, Camargo & Sobel (2011)**, *J. Climate* 24, 2335–2357, doi:10.1175/2010JCLI3811.1 (abstract). Genesis
  stops growing with vorticity above a threshold.
- **Emanuel (2010)**, *JAMES* 2, doi:10.3894/JAMES.2010.2.1 (abstract). A GPI with an entropy deficit χ. The form
  in Chavas et al. 2025, eq. (11), is secondary: |η|³ χ^{−4/3} max(PI − 35, 0)² (25 + Vs)^{−4}. The definition of
  χ is not verified.

## 3. Size and the radial wind profile

**Holland, G. J. (1980).** An analytic model of the wind and pressure profiles in hurricanes. *Mon. Wea. Rev.* 108,
1212–1218. doi:10.1175/1520-0493(1980)108<1212:AAMOTW>2.0.CO;2. **Full** (`holland1980.pdf`, a scan).

- **eq. (3)**: p = pc + (pn − pc) exp(−A/r^B).
- **eq. (4)**: Vg = [A B (pn − pc) exp(−A/r^B) / (ρ r^B) + r² f²/4]^{1/2} − r f/2. f enters only here.
- **eq. (6)**: Rw = A^{1/B}.
- **eqs. (7)–(8)**: Vm = (B/(ρ e))^{1/2} (pn − pc)^{1/2}, with ρ = 1.15 kg m⁻³ assumed.
- B lies between 1 and 2.5 (climatologically 1.5–2.5), and grows as the central pressure falls.
- The paper names its own limits: it cannot represent supergradient winds or very sharp gradients.

**Chavas, D. R., Lin, N. & Emanuel, K. (2015).** A model for the complete radial structure of the tropical cyclone wind
field. Part I. *J. Atmos. Sci.* 72, 3647–3662. doi:10.1175/JAS-D-15-0014.1 (abstract; the method is secondary, from
Chen & Chavas 2023).

- An inner solution (Emanuel & Rotunno 2011, doi:10.1175/JAS-D-10-05024.1) is joined to an outer one (Emanuel 2004,
  doi:10.1017/CBO9780511735035.010) at a point where both wind and its slope match.
- **Inner** (Chen & Chavas 2023, eqs. 1–2): (M/Mm)^{2 − Ck/CD} = 2 (r/rm)² / (2 − Ck/CD + (Ck/CD)(r/rm)²), with
  M = r V + ½ f r² and Mm = rm Vm + ½ f rm².
- **Outer** (eq. 5): ∂M/∂r = χ (r V)² / (r0² − r²), with χ = 2 CD / W_cool.
  - It comes from Ekman suction balancing the radiative subsidence W_cool.
  - The wind is zero at the outer radius r0.
  - It is integrated inward.
- **Inputs**: Vm and one radius (rm or r0), plus f, CD, W_cool and Ck/CD.
- **Typical values** (Lu & Chavas 2022): W_cool = 0.002 m/s, CD = 0.0015, Ck/CD = 1.

**Chavas, D. R. & Knaff, J. A. (2022).** A simple model for predicting the tropical cyclone radius of maximum wind from
outer size. *Wea. Forecasting* 37, 563–579. doi:10.1175/WAF-D-21-0103.1. **Full**, as published
(`out/papers/chavas_knaff2022.pdf`, 2026-12-22).
- M = rV + f r²/2 (eq. 1). M17.5 = R17.5 · 17.5 m/s + f R17.5²/2 (eq. 2); Mm = (Mm/M17.5) M17.5 (eq. 3);
  Rmax = (Vm/f)(√(1 + 2 f Mm/Vm²) − 1) (eq. 4). All p. 565.
- **Eq. 7 and Table 2, Extended Best Track, p. 570:**
  Mm/M17.5 = 0.699 exp(−0.00618 (Vm − 17.5) − 0.00210 (Vm − 17.5)(f R17.5/2)), Vm in m/s. 95 % ranges: b 0.677 to 0.721,
  β_Vmax −0.00893 to −0.00344, β_VfR −0.00257 to −0.00164. Fit to their theory: 0.606, −0.00484, −0.00144; TC-OBS: 0.735,
  −0.00657, −0.00184. **These are the constants in the code** (question 151).
- The arXiv preprint (2106.11809v1, June 2021), used until 2026-12-22, prints 0.608, −0.00767, −0.00183 (theory 0.618,
  −0.00594, −0.00134; TC-OBS 0.630, −0.00727, −0.00161).
- Fitted on North Atlantic storms (EBT 2004–2020, west of 50°W, south of 30°N, further from the coast than R17.5, Vmax
  ≥ 20 m/s, 6–250 km Rmax; N = 1366; p. 568). R17.5 is the mean of the non-zero quadrant radii **times 0.85**, because the
  best track gives the outermost radius in a quadrant (p. 568): an estimate of the azimuthal mean, as our profile's is. Its median
  in the sample is 145.6 km, with a median Rmax of 37.0 km and Vmax of 33.4 m/s (Fig. 4, p. 569). Latitude enters only through f.
- Rmax is overestimated below about 40 km and underestimated by about 20 % above it (regression slope 0.76, p. 570). Eq. 8, an optional
  bias adjustment ((Rmax − 9.02 km)/0.76), "has no obvious physical explanation" (p. 574): not used.
- They fit to observations because the C15 theory has "nonnegligible biases, particularly an overestimation of wind speeds at
  intermediate radii beyond Rmax" (p. 566; Chavas et al. 2015 and Chavas & Lin 2016 themselves report an *under*estimation there).

**Emanuel, K. (2000).** *Mon. Wea. Rev.* 128, 1139 (read). Average intensification about 12 and decline about
8 m s⁻¹ per day for storms not limited by falling PI (abstract; p. 1144), similar over warm and cold water; storms
limited by landfall decline at about 20 m s⁻¹ per day, "about twice" the intensification rate (p. 1148). North
Atlantic best tracks from 1958, western North Pacific from 1970.

**Chavas, D. R. & Emanuel, K. A. (2010).** *Geophys. Res. Lett.* 37. doi:10.1029/2010GL044558 (abstract). Earth's
median r12 is 197 km and r0 is 423 km; the size distribution is about log-normal.

**How size scales**:
- **Chavas & Emanuel (2014)**, *J. Atmos. Sci.* 71, 1663–1680, doi:10.1175/JAS-D-13-0155.1 (abstract). On an
  f-plane the length scale is **V_p/f**; the deformation radius "is shown not to be fundamental". The prefactor was not
  seen.
- **Khairoutdinov & Emanuel (2013)**, *JAMES* 5, 816–825, doi:10.1002/2013MS000253 (abstract). The inner core scales
  as PI/f, and the spacing between storms as the deformation radius.
- **Wang, Lin & Chavas (2022)**, *J. Atmos. Sci.* 79, 3001–3025, doi:10.1175/JAS-D-21-0325.1 (abstract). The
  equilibrium outer radius scales as V_Carnot/f.
- **Chavas, Lin, Dong & Lin (2016)**, *J. Climate* 29, 2923–2939, doi:10.1175/JCLI-D-15-0731.1. **Full** (section 8). On Earth,
  V_p/f explains observed sizes poorly, except perhaps as an upper bound.
- **Chavas & Lin (2016)**, Part II of the complete profile, *J. Atmos. Sci.* 73, 3093–3113, doi:10.1175/JAS-D-15-0185.1. **Full**
  (section 8).
- **Lu, K.-Y. & Chavas, D. R. (2022).** Tropical cyclone size is strongly limited by the Rhines scale. *J. Atmos.
  Sci.* 79, 2109–2124. doi:10.1175/JAS-D-21-0224.1. **Full** (arXiv 2108.08496).
  - **eq. (4)**: R_Rh = √(Uc / (2π β)).
  - The vortex shrinks towards the vortex Rhines scale by radiating Rossby waves.
  - On a sphere, β caps the size where V_p/f grows without bound (towards f = 0).
- **Chen, J. & Chavas, D. R. (2023).** *J. Atmos. Sci.* 80, 1163–1176. doi:10.1175/JAS-D-22-0156.1. **Full** (arXiv
  2207.07154).
  - Over land (drier and rougher ground) the storm weakens and shrinks towards a near-zero potential size.
  - It does so over a transient period, not at once.
  - Its size follows v_m/f during that time.
- **Wang & Chavas (2023)**, *J. Atmos. Sci.*, doi:10.1175/JAS-D-23-0088.1 (abstract). Size relaxes towards
  equilibrium over 10–15 days.

**Pressure from wind**: Chavas, Reed & Knaff (2017), *Nature Comms* 8, 1360, doi:10.1038/s41467-017-01546-9.
**Full**.
- The pressure deficit follows from gradient-wind balance of the wind profile (**eq. 1**, **eqs. 11–13**:
  ΔP ≈ F(Vm, ½ f r0)).
- It scales with the ambient density through β = (½ f r0)² / (Rd Tρ0).

## 4. Other planets

**Komacek, T. D., Chavas, D. R. & Abbot, D. S. (2020).** Hurricane genesis is favorable on terrestrial exoplanets
orbiting late-type M dwarf stars. *ApJ* 898, 115. doi:10.3847/1538-4357/aba0b9. **Full**
(`Komacek_2020_ApJ_898_115.pdf`).

- **Setup**: ExoCAM at 4° × 5°, tidally locked aquaplanets.
- **Metrics**: eqs. (1)–(3) VI, χm and PI (Ck/CD = 0.7); **eq. (4)** η = ζ + 2Ω sin φ; eqs. (5)–(8) the ventilated
  PI; **eq. (9)** the GPI.
- **Rotation**: favourable for 4 d 47.5 %, 8 d 91.1 %, 10 d 83.3 %, 12 d 6.9 %, 16 d 0 % (Table 2).
  - Fast rotators: superrotation gives strong shear and a high VI.
  - Slow rotators: too little f and too little PI.
  - At Earth's flux and pressure, genesis is unfavourable for P ≳ 16 d.
- **Surface pressure**:
  - 0.5 bar is favourable: 100 % at 8 d, 87.8 % at 16 d.
  - 4 bar is not: 6.4 % and 8.3 % (a warmer surface, more shear).
- **Gravity**: 0.71 g and 1.41 g change little at 8 d. Both give 0 % at 16 d.
- **Radius**: 0.5 R⊕ gives 0 % (PI too low). 2 R⊕ at 16 d gives 33 %; a larger planet acts like faster rotation.
- **Star type**: Teff 2600–3000 K is favourable near Earth's flux. 4000 K, at 74–87 d, has a favourable VI but low PI
  ("weaker tropical storms").
- The favourable regions lie on the day side, north and south of the substellar point.

**Yan, M. & Yang, J. (2020).** Hurricanes on tidally locked terrestrial planets: fixed surface temperature experiments.
*A&A* 643, A37. doi:10.1051/0004-6361/202038203. **Full** (arXiv 2007.02560, `out/papers/2007.02560v2.pdf`).

- **Setup**: CAM4 at about 50 km, aquaplanet, prescribed SST.
- **Control run** (P = 6 d, SST 315/310 K): 154 hurricanes in 4 years.
  - 30–50 m/s and 950–980 hPa.
  - Eye, eyewall, spiral bands, and a warm core of about 4 K.
  - About 1500 km across on the day side and about 500 km on the night side.
  - Life: 40–50 days on the day side, 10–20 on the night side.
  - Genesis lies in the Matsuno–Gill Rossby gyres; storms drift with the environmental wind.
- **Rotation**: 10, 20 and 40 d give 88, 34 and 21 storms. At 40 d they form only near the substellar point (weaker f,
  steadier air, drier night side).
- **Cooler SST** gives few or none: "hurricane formation on tidally locked planets requires a warmer surface due to
  their slower rotation rates and stronger wind shears".
- **Background gas**:
  - H₂ or He give none, although the GPI is high (moist air is lighter than the background, eq. 3). **The GPI fails
    when the composition differs from Earth's.**
  - Size shrinks with molecular weight. The deformation radius NH/f is comparable in size but does not follow the
    latitude dependence: "a better scaling was not found".

**Garcia, Smith, Chavas & Komacek (2024).** Tropical cyclones on tidally locked rocky planets: dependence on rotation
period. *ApJ* 965, 5. doi:10.3847/1538-4357/ad2ea5. **Full** (arXiv 2402.16687).
- Slab ocean at about 50 km resolution.
- The 8 d case has the most and strongest storms; at 16 d none reach hurricane force.
- All storms form on the day side near the substellar point. None form on the night side, where a boundary-layer
  inversion makes VI small or undefined.
- Size (the radius of the 8 m/s wind) grows with the rotation period, "given the increase of the Rhines and inverse-f
  scales".
- Earth's favourability metrics work on these planets.

**Chavas, D. R. & Reed, K. A. (2019).** Dynamical aquaplanet experiments with uniform thermal forcing. *J. Atmos. Sci.*
76, 2257–2274. doi:10.1175/JAS-D-19-0001.1 (abstract).
- With rotation rate and radius varied, **the genesis rate collapses onto one function of f**.
- It peaks where the inverse-f scale equals the Rhines scale.
- The storms' distance from the equator is set by the equatorial Rhines or deformation scale, **not by a minimum f**.
- The outer size follows the smaller of the two scales.
- This is the main source for "no rule by latitude".

**Other planets, further papers**:
- **Cronin & Chavas (2019)**, *J. Atmos. Sci.* 76, doi:10.1175/JAS-D-18-0357.1 (abstract). Storms exist on dry
  surfaces too, but weaker relative to PI and smaller. Spontaneous genesis fails when the surface is dry and cold, but
  existing storms survive there.
- **Merlis, Zhou, Held & Zhao (2016)**, *GRL* 43, 2859, doi:10.1002/2016GL067730 (full). On an f-plane the density
  of storms rises about linearly with f. On a sphere it is lower, because of the poleward β-drift.
- **Bin, Tian, Lin & Wang (2018)**, *Icarus* 299, 364–369, doi:10.1016/j.icarus.2017.08.007 (metadata). Low GPI in
  the middle of M dwarfs' habitable zones.
- **Tokano (2013)**, *Icarus* 223, 766–774, doi:10.1016/j.icarus.2013.01.023 (metadata). Titan's polar seas (methane).
- **Emanuel et al. (1995)**, Hypercanes, *JGR* 100, 13755, doi:10.1029/95JD01368 (abstract). Above a critical SST
  the PI solution fails.

**Dependence on star type**: only through the climate it makes (SST, rotation period of a tidally locked orbit, shear).
No paper gives a direct dependence.

**Dependence on gravity and surface pressure**: only Komacek et al. (2020, Table 2), and Yan & Yang (2020) through the
scale height. No theory paper was found.

## 5. Not opened: DOIs only

| Paper | DOI |
|---|---|
| Emanuel 1986, 1988, 1995 | see section 1 |
| Bister & Emanuel 1998 | 10.1007/BF01030791 |
| Tang & Emanuel 2010 | 10.1175/2010JAS3318.1 |
| Tang & Emanuel 2012 (BAMS, the ventilation index) | 10.1175/BAMS-D-11-00165.1 |
| Tang & Emanuel 2012 (JAS) | 10.1175/JAS-D-11-0232.1 |
| Hoogewind et al. 2020 (the thresholds) | 10.1175/JCLI-D-18-0862.1 |
| Chavas 2017 (ventilated PI) | 10.1175/JAS-D-17-0061.1 |
| Emanuel 2010 (GPI with χ) | 10.3894/JAMES.2010.2.1 |
| Tippett et al. 2011 | 10.1175/2010JCLI3811.1 |
| Chavas, Lin & Emanuel 2015 (complete profile) | 10.1175/JAS-D-15-0014.1 |
| Emanuel & Rotunno 2011 | 10.1175/JAS-D-10-05024.1 |
| Emanuel 2004 (book chapter, outer solution) | 10.1017/CBO9780511735035.010 |
| Holland, Belanger & Fritz 2010 | 10.1175/2010MWR3317.1 |
| Chavas & Emanuel 2010, 2014 | 10.1029/2010GL044558; 10.1175/JAS-D-13-0155.1 |
| Khairoutdinov & Emanuel 2013 | 10.1002/2013MS000253 |
| Zhou, Held & Garner 2014; 2017 | 10.1175/JAS-D-13-0190.1; 10.1175/JAS-D-16-0195.1 |
| Wang, Lin & Chavas 2022 | 10.1175/JAS-D-21-0325.1 |
| Wang & Chavas 2023 | 10.1175/JAS-D-23-0088.1 |
| Chavas & Reed 2019 | 10.1175/JAS-D-19-0001.1 |
| Cronin & Chavas 2019 | 10.1175/JAS-D-18-0357.1 |
| Merlis & Held 2019 (review) | 10.1007/s40641-019-00133-y |
| Bin et al. 2018 | 10.1016/j.icarus.2017.08.007 |
| Tokano 2013 | 10.1016/j.icarus.2013.01.023 |

## 6. The advisor's list, checked

- "Yan & Yang": verified. It is in *A&A* 643, A37 (2020), not ApJ Letters.
- "Komacek, Chavas & Abbot": verified (ApJ 898, 115).
- "Bister & Emanuel": verified (2002 in `out/papers/`). The dissipative-heating paper is the 1998 one; Emanuel 1995
  is about exchange coefficients and the eye.
- "Holland": verified (1980).
- "Chavas, Lin & Emanuel": verified (2015, JAS 72). Only its abstract could be opened.
- "Size scales with rotation": V_p/f on an f-plane (Chavas & Emanuel 2014; Khairoutdinov & Emanuel 2013), capped by the
  Rhines scale on a sphere (Lu & Chavas 2022). **A prefactor such as "0.1 V_p/f" was not found in any source that could
  be opened.**
- The Zhou, Held & Garner paper with coupled SST is from 2017 (the 2014 paper is a parameter study).
- The Chavas & Reed 2019 title is "Dynamical aquaplanet experiments with uniform thermal forcing".

## 7. Read in full for question 114 (owner's copies, `out/papers/`, 2026-12-18)

The owner supplied the full texts of Bister & Emanuel 2002, Tang & Emanuel 2012, Hoogewind et al. 2020, Chavas, Lin &
Emanuel 2015, Chavas & Emanuel 2014, Chavas 2017 and Chavas & Reed 2019. What the viewer's storms take from each
(constants as transcribed in `crates/toyclim-core/src/atlas/detail/storms.rs`, each with its equation there):

| Paper | Used for | Taken as printed |
|---|---|---|
| Bister & Emanuel 2002, eqs. 3–4 | potential intensity | Vm² = (Ts/T0)(Ck/CD)[CAPE* − CAPE]\|m; cp Ts ln(p0/pm) = ½Vm² + CAPE\|m; reversible parcel; T0 at the level of neutral buoyancy; boundary-layer RH held. Eq. 4 is implemented in its printed form (cp, no ambient-CAPE term). |
| Komacek et al. 2020 | Ck/CD = 0.7 (owner ruling 2); thresholds (Table 1) | VI ≤ 0.145, \|η850\| ≥ 1.2 × 10⁻⁵ s⁻¹, PI ≥ 33 m/s |
| Hoogewind et al. 2020 | thresholds on daily means; growth time | "one day represents a reasonable timescale": e-folding 1 day (used until question 134 replaced it with Emanuel's 2000 rates). Their SST ≥ 22 °C filter is an Earth filter and is **not** used (ruling 3). |
| Tang & Emanuel 2012, eqs. 1–3 | ventilation index | Λ = shear χm / PI; χm at σ = 0.6 from eq. 2; entropy from eq. 3 with Lv0 = 2.555 × 10⁶ J/kg. The translation term (eq. 5, 1.17 c^0.63) is not added: the model's own background flow carries the storm. |
| Chavas 2017, eq. 19 | ventilated PI | ṽ³ − ṽ + λ = 0, λ = 2 VI / (3√3 × 0.145) (Komacek eqs. 5–8) |
| Chavas, Lin & Emanuel 2015 | the wind profile | inner Emanuel & Rotunno 2011 (eqs. 6–7), outer Emanuel 2004 (eqs. 2–3) joined where their M and dM/dr meet; CD(V) of eq. 11 (Donelan); W_cool = 2 mm/s; surface wind = 0.85 × gradient wind (footnote 2, after Powell 2003) |
| Chavas & Emanuel 2014 | size | r0 ≈ 0.44 Vp/f only from a figure: **not** used |
| Chavas & Reed 2019, eqs. 1, 2, 12 | outer radius | r0 = min(Uf/\|f\|, (π/2)√(Uβ/β)) with Uβ = 10 m/s and Uf the local potential intensity, against r2 (the radius of 2 m/s). The paper gives the scaling only qualitatively (no prefactor, compared with CAM5 storms): since question 116 the bound is multiplied by a factor (0.69; 0.62 since 2026-12-22, question 151), calibrated once on Earth on Chavas & Emanuel's (2010) measured median r12, 197 km (`docs/tuning.md`). |
| Holland 1980 eq. 4; Chavas, Reed & Knaff 2017 eq. 1 | pressure | gradient-wind balance of the storm's gradient-level wind, integrated inward from r0, ρ = psl/(Rd tas) |
| Chavas, Lin & Emanuel 2015, p. 3657 | the eye | V(r < rm) = V(rm)(r/rm)^0.15; the paper's Fig. 2 is reproduced (test `cle15_figure_2`, at an assumed f = 5 × 10⁻⁵ s⁻¹) |
| Hart 2003, eq. 2 and pp. 591–593 (read) | frontal test | B = h(Z600 − Z900 right of motion − left), 500 km semicircles, threshold 10 m, 24 h running mean; only where `thk900_600` (or `phi600` and `phi900`) is saved |
| Bengtsson et al. 2007, Tellus 59A, 539, doi:10.1111/j.1600-0870.2007.00251.x | tracking | a track is followed on 850 hPa vorticity ≥ 0.5 × 10⁻⁵ s⁻¹; a TC for part of its life |
| Ullrich & Zarzycki 2017, GMD 10, 1069, doi:10.5194/gmd-10-1069-2017 | linking | candidates within 8° great-circle distance per 6 h, gaps up to two 6-hourly steps |
| Chavas & Emanuel 2010, GRL 37, doi:10.1029/2010GL044558 | size target | measured median r12 197 km (their r0 423 km is derived with their own outer-model constants; not used) |
| Knaff & Zehr 2007, Wea. Forecasting 22, 71, doi:10.1175/WAF965.1 | the wind–pressure check (a record, `tools/storm_stats.py`) | eq. 7: MSLP = 23.286 − 0.483 Vsrm − (Vsrm/24.254)² − 12.587 S − 0.483 φ + Penv [kt, hPa, °], RMSE 5.8 hPa, Vsrm = Vmax − 1.5 c^0.63; S of the Small / Large composites 0.18 / 0.83 (Table 1); eq. 6: Rmax = 66.785 − 0.09102 Vmax + 1.0619 (φ − 25) km. Latitude enters only this check, never a rule. |
| Emanuel 2000, MWR 128, 1139 (read) | the strength rates (question 134) | `GROW_RATE`, `DECAY_RATE`, `LAND_RATE` |
| Chavas & Knaff 2022, as published (read; eq. 7 and Table 2, p. 570) | radius of largest wind | eqs. 2–4, 7 from the radius of 17.5 m/s; CLE15 from (vm, rm) |

Still without a paper (assumptions, marked in the code, the design and the legend), and the DOI that would settle each:

| Assumption | Value | DOI to settle it |
|---|---|---|
| Surface inflow angle | 20° | Zhang & Uhlhorn 2012, 10.1175/JAMC-D-11-0221.1 |
| Eye radius | 0.6 rm | (none found) |
| Warm-core test | t250: 3×3 mean − 7×7 mean ≥ 0.5 K (Yan & Yang); t850 not colder | Hart 2003, 10.1175/1520-0493(2003)131<0585:ACPSDF>2.0.CO;2 |
| Fade with the warm core; end of the drawn life | smoothstep(0, 0.5 K); 18 h without (owner accepted, 2026-12-18) | (none) |
| Hart ramp | 2 m below B = 10 m | (none) |
| Bands, eye appear | 17→33 m/s, 30→40 m/s | (none: drawing) |

## 8. Question 150: does outer size depend on intensity, and can the inner radius be corrected? (read 2026-12-22)

Read in full: Chavas & Lin (2016), "CL16"; Chavas, Lin, Dong & Lin (2016), "C16". **Reading only: nothing is built.**

### 8.1 Outer size as a function of intensity: no such law is published here

- **CL16 say the opposite.** Measures of the outer circulation are "largely independent of intensity, unlike rm" (p. 3094). A storm's life
  is a change of Vm at a fixed r0; storms differ mainly in r0 (p. 3098; p. 3102). The model "makes no assumption about the scaling of r0 but
  rather simply externalizes it into a free parameter" (p. 3102); "the lone remaining requirement is an external model for the free parameter r0"
  (p. 3109).
- **C16 measured it** (QuikSCAT 1999–2009, latitude ≤ 30°, p. 2928 and Fig. 3): the median r12 rises by 7.51 km per m/s (95 % range 5.5 to
  9.5) up to an azimuthal-mean Vm of 32 m/s, and is flat from 32 to 50 m/s (slope between −2.3 and 3.3, not different from zero). Their reason: in a
  weak storm r12 lies within the inner region. So it is not a law for r0, and CLE15's profile already contains the mechanism.
- **Environment** (C16): the mean size follows Vp/f only weakly; Vp/f may scale the upper bound (p. 2932, Fig. 5c). It rises with the relative
  sea temperature by 47.7 km/K (r12) and 97.0 km/K (r0) (p. 2933). That is a regression on Earth, relative to the mean of
  30°S–30°N, and "not itself a length scale" (p. 2936): not planet-independent, and undefined on a tidally locked planet.
- **Spread** (C16, p. 2930, Table 1): log-normal; r12 median 303 km, coefficient of variation 0.43; r0 median 881 km, 0.27 (N = 578).

### 8.2 The inner radius of the merged profile

- **CL16, eq. (9), p. 3096:** Mm/M0 = F(Vm, f r0; Ck/Cd, Wcool/Cd), with M0 = f r0²/2 (eq. 5) and the outer solution
  ∂M̃/∂r̃ = γ (M̃ − r̃²)²/(1 − r̃²), γ = f r0/(Wcool/Cd) (eqs. 6–7, p. 3095). This is the solution the code already has, not a correction.
- **Its bias depends on where it is anchored** (Fig. 4, p. 3100): fitted to the observed radius of a 10–13 m/s wind, rm is "nearly
  unbiased" at all intensities up to about 55 m/s; fitted at intermediate winds the bias "approaches 40%".
- **Slopes** (p. 3101): ln(Mm/M0) on ln Vm and ln(f r0): −0.56 and −0.52 in the model, −0.71 and −0.36 observed. No intercept is
  printed, so this is no usable formula. **Model against observed rm** (p. 3106): slope 0.48, intercept 22.5 km; too small mainly above about 60 km. Inverted, it
  gives a negative radius for our strong storms (13 km).
- **Ck/Cd as a function of Vm** (Chavas, Lin & Emanuel 2015, Fig. 7, p. 3656; used by CL16, p. 3095): Ck/Cd = 0.00055 Vm² − 0.0259 Vm + 0.763, from 0.4 to 1. The code
  uses 0.7. It is a "tunable parameter" fitted on Earth (CL16, p. 3095). At 55 m/s, Ck/Cd 0.5 to 1 moves rm only from 13.4 to 16.2 km (CL16, p. 3099).
- **The published correction is Chavas & Knaff (2022)**: the same M ratio, fitted to observations instead of theory. It is built.

### 8.3 What each would need

| Relation | Input | In the model? | Planet-independent? |
|---|---|---|---|
| r12 against Vm (C16, p. 2928) | Vm | yes | no: an Earth regression; flat above 32 m/s |
| Vp/f (C16, p. 2932) | potential intensity, f | yes | yes, as an upper bound; the code has it (Chavas & Reed 2019) |
| Relative sea temperature (C16, p. 2933) | sea temperature, tropical mean | yes on Earth | no |
| Log-normal spread (C16, p. 2930) | a random number per storm | no (would be invented) | no: Earth's spread |
| Mm/M0 (CL16, eq. 9) | Vm, r0, f, Ck/Cd, Wcool, Cd | yes | yes; already used |
| Ck/Cd(Vm) (CLE15, p. 3656) | Vm | yes | form yes, numbers fitted on Earth |

### 8.4 What this says about the narrow ring

- CL16's own example gives a ring as narrow as ours: Vm 55 m/s, r0 700 km, f 5 × 10⁻⁵ s⁻¹ gives r12 218 km and rm 13.4–16.2 km (p. 3099, Fig. 3).
  The narrow ring is what the published profile gives **for that outer size**.
- **Our strong storms are smaller than the observed ones.** C16's median r12 for Vm ≥ 32 m/s and latitude ≤ 30° is 303 km (interquartile 227–400). The
  factor's target, 197 km (Chavas & Emanuel 2010), is a median that C16 call too low, "likely because of" weaker storms and poor
  data coverage in it (p. 2930). The drawn points with the same limits have a median
  r12 of 224 / 234 / 244 km (explorer / gate / coupled year (†), factor 0.62; saved listings, no new run). (†) surface still warming +0.16 K/decade at
  c5; estimated 0.2–0.3 K still to come.
- C16 (p. 2936): at 40 m/s and 20°, 50 % more r0 gives 73 % more rm. A larger outer size widens the ring, more than in proportion.

### 8.5 Proposal (options; nothing built, no preference tested)

- **(a) Leave it.** One factor, target 197 km. The narrow ring and question 133 stay recorded limitations.
- **(b) A better measured target for the same single factor:** C16's median r12, 303 km, compared with the drawn points of the same limits (Vm ≥ 32 m/s,
  latitude ≤ 30°). The limits select the Earth sample used for the calibration only; the rule itself gets no latitude or intensity term, and the factor
  stays one number for every planet. For it: the newer data set, better filtered, and the profile's outer part is then compared where its authors trust it. Against
  it: a change of target, so it needs a ruling; the all-storm r12 will exceed 197 km; not measured whether a factor reaches it, because the model
  vortex's own radius (r2) also caps r0.
- **(c) Ck/Cd(Vm) of CLE15** in the profile's inner part. For it: it is the authors' own choice. Against it: small effect on rm (above), an Earth fit, and a second value
  beside the 0.7 of the potential intensity.
- **(d) A memory of size:** r0 relaxing slowly towards its equilibrium, O(10) days (CL16, p. 3109; C16, p. 2936). Physical and planet-independent in form.
  Needs Wang & Chavas (2023), doi:10.1175/JAS-D-23-0088.1, of which only the abstract has been read.
- **Not proposed:** a size that grows with intensity (no source; C16 find none above 32 m/s), relative sea temperature, inverted regressions, a random size.

**Suggested order:** (b) if a new target is allowed, judged on r12 alone and with question 133 only reported; then read the paper for (d). Neither is expected to close
question 133: that is a guess, not a measurement.
