# Repair of the longwave in dry air and under more CO₂: proposal and pass rule

Stage 1, line 1 (owner's decision of 2026-12-24, entry "(24)"). Written 2026-12-24 on branch `lw-dry-repair`, **before any form was
built, fitted or compared with a reference**. Amended the same day: **section 10 holds where it differs from sections 2–6.** Nothing in the model, a default, a criterion, SPEC.md or `docs/tuning.md` is changed.
Paths are under `crates/toyclim-core/src/` unless they start with another folder.

Marks: **[owner]** = one of the owner's four parts, the core of the rule. **[added]** = an addition (advisor or worker).

## 1. What is wrong today

The longwave has three gray terms: `window` (8–14 µm) and two pseudo-bands for everything else. Flux optical depth per p₀ of air
(`physics/radiation/semigray.rs`):

- rest, weak and strong: (p/p₀)ⁿ [a + b ln(1 + c q)] + d·L(CO₂); a = 0.53 and 7.84
- window: (p/p₀)ⁿ [b_w q] + c_w q² (p/p₀) + d_w·L(CO₂)
- L = ln(CO₂/360) with a curvature; it is almost 0 at 400 ppm

Three faults follow from this form:

1. The constants a absorb over **all** wavelengths outside 8–14 µm even in dry air. Real dry N₂ + CO₂ absorbs near 15 µm and, by
   collisions of N₂, beyond about 25 µm.
2. CO₂ has no place in the spectrum. At 400 ppm its own term is nearly nothing, at 800 ppm it is large through the whole column.
3. Things are baked in that no key names: CO₂ at about 360 ppm, N₂–N₂, and CH₄ + N₂O of the reference (measured on the gate Earth:
   −3.5 W m⁻² at the top, +1.5 at the ground).

**Known from earlier work, and important here:** four fits of this form (questions 25–28) always traded the cooling of the high
atmosphere against OLR and CO₂ forcing. "No weight resolves it" (question 28). In those fits the exponential CO₂ band
(`lw_co2_strat`) went to its lower bound; but the constants a and d stayed free beside it and could do its work. It was never fitted
to moist columns with them removed. In dry air alone, with a and d nearly removed (run R2), it matched the line-by-line fluxes at
1 bar and 400 ppm (0.7 and 2.4 W m⁻² rms).

**New finding, from the temperatures only (no fluxes computed).** Many columns today's constants were fitted to lie outside
RRTMG's temperature tables (±30 K around its reference profile; `tools/lw_repair_columns.py`). Mean share of the mass inside:

| T_s [K] | 250 | 260 | 270 | 280 | 290 | 300 | 310 |
|---|---|---|---|---|---|---|---|
| 0.3 bar | 0.94 | 0.94 | 0.49 | 0.28 | 0.15 | 0.08 | 0.05 |
| 0.5 bar | 0.97 | 0.97 | 0.97 | 0.97 | 0.35 | 0.12 | 0.06 |
| 1 bar | 0.23 | 0.23 | 0.58 | 0.98 | 0.98 | 0.98 | 0.66 |

RRTMG extrapolates there. How large the error is, is **not known**. This is no coding error, but it means that for thin warm air and
cold moist air RRTMG cannot be the reference by the settled rule. The line-by-line code has to carry these columns (section 3).

## 2. The possible forms

| | (a) refit the constants | (b) CO₂ band + N₂–N₂, water as today | (c1) few-band spectral scheme | (c2) k-distribution with simple scaling |
|---|---|---|---|---|
| source | our own form (after Geen et al. 2016) | Jeevanjee et al. (2021), eqs. 1–2; HITRAN N₂–N₂ | Williams (2026), "Simple Spectral Model", eqs. 1–9; HITRAN N₂–N₂ | Chou, Suarez, Liang & Yan (2001), NASA/TM-2001-104606 vol. 19 |
| idea | as section 1 | the exponential CO₂ band replaces a and d; the water terms stay without a place in the spectrum | every term sits at a wavenumber; water and CO₂ fall off exponentially from their band centres | each band has a few absorption strengths with weights |
| dry columns | **no** in general: a constant cannot be right with and without vapour | yes in form | yes in form | yes with N₂–N₂ added |
| moist no worse | yes (it is the present form) | open: vapour and CO₂ overlap only by assumption | open: overlap is explicit, but water has 6 constants plus the continuum instead of 12 terms fitted straight to fluxes | likely; 1 % (mid-latitude summer) and 0.5 % (sub-arctic winter) of line-by-line in the report, with its table option |
| CO₂ at the top | near 400–800 ppm only | yes in form (logarithm comes from the band's shape) | yes in form | yes |
| CO₂ at the tropopause | **no** (fault 2) | yes in form, overlap doubtful | yes in form, overlap explicit | yes |
| cooling above 50 hPa | **no**: four fits show the trade | partly; needs a floor p_D of the broadening | partly; the same floor | above 10 hPa in height **no** with the simple scaling (the report says so and uses tables there) |
| constants fitted by us | 16 | 11 | 14 (starting from published values) | 0–6; about 120 transcribed |
| longwave terms solved | 3 | 7 | 14 | 25–40, more where gases overlap |
| cost per step, estimate | 1 | × 1.3 | × 1.8 | × 3 or more |
| pressure 0.1–10 bar | poor above 1 bar (OLR rms 11 at 2 bar, 19 at 3) | by p-scaling, untested | by p-scaling, untested | made for ≤ 1 bar; by p-scaling, untested |
| CO₂ 0 to ≥ 10 % | 100–10 000 ppm; below 100 a patch | from 0 (no CO₂ = no band); at ≥ 1 % the weak bands near 10 µm are missing | the same, with one weak-band term; ≥ 1 % needs CO₂–CO₂ collisions | weak CO₂ bands included; made near 350 ppm |
| 150–320 K | no temperature dependence | must be added | must be added (Williams leaves it out for lines); form of Chou eq. 4.2 | yes, eq. 4.2 (their fits: 150–350 K for emission) |
| other main gas | no | N₂ only; O₂ and argon counted as N₂; no H₂ | the same | the same |

**Cost.** From records: with 3, 5 and 8 longwave terms the radiation took 29.7, 37.1 and 48.3 % of a T42 step, so each term adds
about 0.10 of the non-radiation time. 14 terms: 2.5 against 1.4, i.e. × 1.8 per step. Those shares come from a busy machine and an
older shortwave; it is an estimate, not a measurement. The existing key `interval` (radiation every hour) would more than undo it, but
that is another change and not part of this repair.

### Recommended: (c1), the few-band spectral scheme

One key, `[radiation] lw_form = "semigray"` (default, unchanged) or `"few_band"`. For term i at wavenumber interval Δν_i:

    τ_i,k = (D/1.66)·{ [κ_i^H2O·h(T)·(p/p_r) + κ_i^cont·(e/e_r)·exp(σ(T_r − T))]·q
                     + κ_i^CO2·h_c(T)·(max(p, p_D)/p_r)·q_CO2 }·Δp/g + τ_i^N2N2 + τ_i^O3

- κ^H2O(ν): flat to 200 cm⁻¹, exponential fall to 1000, rise to 1450, flat to 1700, fall to 2500 (Williams eq. 4); κ^cont two gray
  values (eq. 6, 8); κ^CO2 = κ₀ exp(−|ν − 667|/l) on 500–850 cm⁻¹ (eq. 5, 9). Starting values: Williams, Table 1.
- Emission of term i: the exact Planck integral over Δν_i. So "no absorber" means exactly the ground's emission.
- 14 terms: 10–200, 200–350, 350–500; five over 500–850 (centre, inner and outer on each side); 850–980, 980–1080, 1080–1250;
  1250–1450, 1450–1700, 1700–3000 cm⁻¹. The 980–1080 term is where ozone acts, as the existing `lw_ozone_band` has it.
- **Three things are added to Williams' form,** each with its reason:
  1. *N₂–N₂* from HITRAN, averaged over each interval, tabulated in temperature, ∝ density × mass. **No fitted constant.**
  2. *Temperature dependence* h(T) = 1 + α(T−T_r) + β(T−T_r)² (Chou eq. 4.2), starting from their Table 3: the owner's range
     reaches 150 K, and Williams' form leaves this out.
  3. *Floor p_D* of the pressure broadening (as in `lw_co2_strat`), because lines stop narrowing where molecular motion sets their width.
- Fitted: κ_rot, κ_vr, l_rot, l_vr1, l_vr2, κ_cont1, κ_cont2, κ₀, l, a weak CO₂ term near 10 µm, two temperature factors, p_D, and σ: 14.
  The widths and strengths must stay within a factor of 2 of the published or line-by-line value; a constant at a bound counts as a
  finding and is reported.
- **Stays as it is:** the shortwave, the solver, the cloud and aerosol optics (gray in the longwave), the conservation arithmetic, all
  old keys. Old longwave constants are ignored under the new key; setting both is refused.
- **Numbers from Earth data:** none. All are properties of the gases. Line widths are those in air; with another main gas they are
  wrong by a factor that is not known here. On another planet pressure, gravity and CO₂ enter explicitly.

**Why not (b):** cheapest, but in moist air it keeps water terms with no place in the spectrum, which is where parts 2 and 3 are decided.
**Why not (c2) first:** most accurate, but several times the cost and close to the paused table scheme.

### Fallback: (c2-small)
The same 14 intervals, but in the intervals that fail, two or three strengths instead of one, with weights **computed from the
line-by-line spectra**, not fitted to fluxes, and Chou's scaling. At most 24 terms. No tables in pressure and temperature. If this
fails too, what remains is the correlated-k scheme of `docs/plans/paused/co2-atmospheres.md`; that needs the owner's word.

## 3. Reference columns (fixed now)

`tools/lw_repair_columns.py` makes them; it computes no radiation. The same seeds give the same columns.

| set | use | columns | how | SHA-256 (first 16) |
|---|---|---|---|---|
| `fit` | the fit only | 104 | fixed grid: 0.3, 1, 3 bar; ground 160–320 K; one-temperature, dry adiabats, cold-ground nights, moist; cold and warm tops | 79740d5093ebfa61 |
| `held` | judging only | 336 | drawn at random, seed 20261224; 240 in 0.3–3 bar, 48 in 0.1–0.3 and 48 in 3–10 bar; gravity 3–25 m s⁻² | 7d16244fc23afac6 |
| `earth` | judging only | 160 | saved gate-Earth columns, 20 per vapour bin, seed 20261225; not the 12 snapshots measured on 23 December | 01802d47860fff03 |
| `limit` | addition (f) | 10 | saturated air, 1 bar, ground 280–325 K | 199ab65be86e7ad4 |

- **CO₂ [ppm]:** fit 0, 100, 400, 1600, 10 000. Judged 0, 200, 400, 800, 1600, 3200. Reported 1, 3, 10 %.
- **No column from an exoplanet benchmark.** THAI Ben 1's own columns are in no set; they are read once, at the very end, and only reported.
- The gate-Earth columns come from a run with today's longwave. They serve as air, not as truth.
- Columns with q > 0.1 are left out: the model stops there (SPEC.md P-5).

**Domains** by vapour path w [kg m⁻²] and mass share s inside RRTMG's tables:

| domain | columns in 0.3–3 bar (held / earth) | reference | its error |
|---|---|---|---|
| dry, w < 0.01 | 111 / 0 | line-by-line | 2 W m⁻² OLR, 5 down (settled) |
| moist, w ≥ 3, s ≥ 0.9, p_s ≤ 1.05 bar | 9 / 83 | RRTMG | mean difference to line-by-line, to be measured on the same columns |
| moist, the others | 67 / 7 | line-by-line | the same difference, at least 3 and 5 |
| between, 0.01 ≤ w < 3 | 53 / 70 | both (line-by-line alone where s < 0.9) | their disagreement (settled) |

The third row is **not covered by the settled references**; it is my proposal and question 242.

**Gases of the reference:** N₂, CO₂, H₂O only (question 242). Today's scheme was fitted to a reference with CH₄ + N₂O. To be fair to it, it is
judged against RRTMG **with** them, the new one **without**. So the new one does not win by a change of gases.

**The tropopause** (one half level per column, the same for ours and the reference): in made-up columns the level where the
constructed cap begins; in Earth columns the WMO rule (2 K/km, held for 2 km), searched above half the surface pressure. Here it
gives 78–223 hPa, median 172. Columns without one (one temperature; cap never reached) do not count for the tropopause.

**Forcing** = increase of the net downward longwave when only CO₂ changes; temperature, vapour and ground fixed ("instantaneous"). It is
not the forcing after the stratosphere has adjusted, and may not be quoted as that.

## 4. The pass rule

Judged on `held` + `earth`, required range **0.3–3 bar, 150–320 K, CO₂ 0–3200 ppm, q ≤ 0.1**. Error = ours − reference. "rms" over
columns, each column once; dry and between columns at CO₂ 0, 400, 1600.

**Part 1 [owner] — dry columns.**
- OLR: rms ≤ 3, mean within ± 2, largest ≤ 8 W m⁻². One-temperature columns are left out here (their OLR is right by construction).
- Down at the ground: rms ≤ 5, mean within ± 3, largest ≤ 12 W m⁻².
- Both also separately for 0.3–1 and 1–3 bar and for each of the three CO₂ amounts, with rms ≤ 4 and ≤ 7.
- *Between* columns [added]: distance to the nearer of the two references, rms ≤ 4 (OLR) and ≤ 6 (down).
- For scale: today's scheme is off by 23.9 and 33.1 rms on the generic dry columns of run R2.

**Part 2 [owner] — moist columns no worse than today, quantity by quantity.** 400 ppm. New rms ≤ today's rms + 0.2 W m⁻² (rounding) for:
- (i) OLR; (ii) down at the ground; each on the `earth` and on the `held` moist columns separately;
- (iii) the change of OLR for the whole column warmed by 1 K at fixed relative humidity, + 0.02 W m⁻² K⁻¹;
- (iv) no vapour bin of the `earth` set (3–5, 5–10, 10–20, 20–40, > 40) may have a mean error larger than today's by more than 1 W m⁻².
- Existing limits of SPEC.md P3 stay as they are: offline tests 2, 4 and 5, and 8 W m⁻² rms on the P3 columns, against the reference
  as they define it.

**Part 3 [owner] — CO₂ forcing, 400 → 800 and 400 → 1600 ppm.**
- At the top: mean error within ± 0.5 (doubled) and ± 1.0 (quadrupled) W m⁻²; rms ≤ 0.7 and ≤ 1.4.
- At the tropopause: the same limits.
- Separately for the `earth` columns, dry `held` columns and moist `held` columns.
- For scale: 4.3 against 3.4 at the top and 12.7 against 5.3 at the (older) fixed tropopause today; the two references differ by 0.35–0.38.

**Part 4 [owner] — cooling above 50 hPa.** Reference line-by-line on the same layers, 400 ppm, all columns with at least 3 layers above 50 hPa.
- rms over layers and columns ≤ 0.5 K/day;
- in no layer group (< 5, 5–10, 10–20, 20–50 hPa) a mean error beyond ± 0.5 K/day;
- where the reference's group mean cools by more than 0.5 K/day, ours is between 0.7 and 1.4 times it.
- For scale: today's rms on Earth columns is 1.8 at 7 hPa and 2.7 at 14 hPa.

**Additions [added]**

| | what | limit |
|---|---|---|
| A (advisor a) | each absorber set to zero in turn: H₂O, CO₂, N₂–N₂, O₃. Effect = with − without, ours against line-by-line (O₃: RRTMG) | mean effect within 2 W m⁻² or 15 % (OLR), 4 or 15 % (down), the larger; O₃ only for `earth` columns |
| A′ | what is still baked in | all absorbers zero: OLR = σT_s⁴ and nothing down, to 10⁻⁹ relative. Band by band no term without a named gas. CH₄ + N₂O: named as **missing**, with their size on the same columns |
| B (b) | stated range | the required range above. A block outside it (0.1–0.3 bar; 3–10 bar; CO₂ 1, 3, 10 %) joins the range only if it meets parts 1, 3 and 4 by itself. Outside the stated range the scheme warns at the start, and once in the run when air leaves 150–320 K |
| D (d) | heating by level below 50 hPa | mass-weighted rms per column, averaged: dry ≤ 0.3 K/day; moist no worse than today + 0.02 |
| E (e) | 200 → 400 → 800 → 1600 → 3200 ppm, for a dry polar group (ground < 250 K, w < 2) and a moist tropical one (ground > 295 K, w > 30) | mean error within ± 0.7 W m⁻² per doubling, top and tropopause. Same air with the vapour taken out: where the reference's forcing changes by more than 0.5, ours must change with the same sign |
| F (f) | moist limit, `limit` series | **judged 280–310 K:** each 5 K step of OLR within 3 W m⁻² of line-by-line. **Reported 310–325 K. Out of range above** (question 244) |
| G (g) | limits that need no reference | see below |
| H (h) | clouds' longwave effect before and after on the same clouds; time per step | reported only |

**Conservation, limits and neutrality [added], all as unit tests, must hold exactly:**
- heating summed over the column = difference of the net fluxes, to 10⁻⁹ W m⁻²; ground, top and air close to 10⁻⁶ (P3 test 1);
- one temperature everywhere: OLR = σT⁴ (P3 test 3);
- where the air never gets warmer with height, adding any absorber never raises OLR and never lowers the flux to the ground. (With an
  inversion OLR may rise; there only the second half of the limit is tested, in one-temperature air.)
- vapour × 1000: the flux to the ground is that of the lowest layer, to 10⁻³ relative, in every term that vapour reaches;
- twice the gravity with twice the pressure step gives the same optical depth where broadening is held fixed;
- key off: `scripts/regress` byte-identical; key on: no NaN for CO₂ = 0, q = 0, 100 K and 400 K.

**Verdict**
- **Passed:** all four owner's parts, A, A′, D, E, F and all exact tests.
- **Any owner's part or exact test missed: FAILED.** No part makes up for another. Reported to the coordinator at once with all numbers.
  The key stays off and does not go into an Earth run. What did pass is listed but is not called a pass.
- **Only additions missed (A, A′, D, E, F): "owner's parts passed, additions not".** The key stays off; owner and coordinator decide.
- **Undecided** is not a pass: where the reference's error is larger than a limit, that row is reported "cannot be judged" and named.
- No limit, weight group or column is changed after the first fit. An error in a tool may be repaired; that is disclosed, and all is rescored.

**Number of tries.** At most **3 fit rounds** for (c1): one round = weights and bounds written and committed, then one fit, looked at on `fit`
only. The best on `fit` is scored **once** on `held` + `earth`. If it fails, the fallback gets at most **2 rounds** and one scoring, on
newly drawn `held` and `earth` sets (seeds + 100), since the first ones have been seen. Then it ends, passed or not. The earlier work needed
three revisions of the weights and still failed; that is why the number is fixed.

**Fit weights of round 1 (proposal):** residuals divided by 2 (OLR) and 4 (down) W m⁻², 0.4 per doubling (forcing, top and
tropopause), 0.4 K/day (above 50 hPa) and 0.3 K/day (below); each of the groups dry / between / moist counts the same.

## 5. What the reference codes must compute, and the cost

Timed today, one thread: line-by-line 1.0 s (dry code) and 1.6 s (moist code) per column of 26 layers, 0.8 GB; RRTMG in batches is negligible.
Making today's moist tables took about 4 minutes per gas. (Two columns only; the fluxes were not compared with any scheme of ours.)

1. **Repairs of the line-by-line code, before it is used as reference:** water's self-broadening; 2200–3000 cm⁻¹; pressures 0.5 hPa–10 bar
   (today 2–1080 hPa) and 130–350 K (today 150–325); a finer grid in 500–850 cm⁻¹ for thin air, where today's 0.0025 cm⁻¹ is coarser
   than the lines; CO₂–CO₂ collisions (HITRAN 2024) and CO₂ self-broadening for ≥ 1 %. About 20–30 minutes per gas on 4 threads, about 5 GB of tables.
2. **Checks of its error:** against RRTMG inside the tables; wings cut at 25 cm⁻¹ or not; halved grid; doubled layers. If the known gap of
   5–8 W m⁻² at the ground in moist air stays, it is stated as the error.
3. **Columns:** 104 × 5 + 336 × 6 + 160 × 6 ≈ 3500, plus gases removed, warmed copies, the finer grid and extensions: about 7000 at 2–4 s = 4–8 h
   of one core, **1–2 h on 4 threads**.

## 6. What I expect to fail

1. **Part 4 above 10 hPa: likeliest.** One strength per interval misses the line centres that cool the thinnest air. Chou et al. say so for
   linear pressure scaling below 10 hPa of pressure; the floor p_D is a makeshift.
2. **Part 2 (ii), down at the ground for 3–20 kg m⁻²: about even.** Today's 16 constants were fitted straight to such fluxes; the new ones are
   tied to spectra, and Williams names too little water absorption at the window's edge.
3. **Part 3 at the tropopause in moist tropical air: possible.** It depends on the overlap of vapour with the wings of the CO₂ band.
4. **3 bar, part 1:** broadening linear in pressure, with wings cut off, may be too strong.
5. Expected to pass: part 1 at 0.3–1 bar, part 3 at the top, A′ and the exact tests.

**After a pass, not judged here:** SPEC.md P3 criterion 3 (column climate 283–293 K, doubling 1.5–4.5 K) failed with earlier longwave sets at
295 K. It needs a column run and belongs before any decision to switch on. Without CH₄ + N₂O the new scheme lets about 3.5 W m⁻² more
out on Earth than one that has them; that is right for a planet without these gases and a **known gap** for Earth.

## 7. The advisor's points

| point | taken? | why |
|---|---|---|
| a separable absorbers | yes: A, A′ | CH₄ + N₂O are taken **out** and named as missing. Whether they get a term of their own is question 242 |
| b stated range | yes, with a smaller required part | 0.3–3 bar must pass. 0.1 and 10 bar are computed and join only on their own merit: at 10 bar the reference's own error is not known yet. All cases in the repository lie in 0.3–3 bar and 0–800 ppm |
| c fit and held-out split | yes | section 3, with checksums |
| d heating by level | yes | part 4 and D |
| e several doublings | yes, with one change | "smaller in moist air" holds for the **same** air with and without vapour. A dry polar column has a small forcing because its ground is cold, so the two columns are not compared with each other |
| f moist limit | judged to 310 K, reported to 325, out of range above | the model stops at q > 0.1, reached near 325 K at 1 bar, and SPEC.md P-5 excludes the runaway. Published codes differ by 10 W m⁻² at 300 K, 17 at 320 and 25 at 360 K, and those that level out do so at 287, 292 and 301 W m⁻² (Yang et al. 2016). A limit near 340 K would test the choice of continuum, not our form |
| g limits without a reference | yes, exact tests | monotony only without inversions: a warm layer over cold ground can raise OLR |
| h reported | yes | |

*Today's scheme at the moist limit, from its form only (not computed):* the window closes as q², so it saturates. In the other two terms the optical
depth grows only as ln(1 + c q), while a ceiling needs it to depend on the temperature of the air alone, which means growing with the
vapour itself. So I expect OLR to keep rising beyond the ceiling. The few-band form has optical depth ∝ q and can level out; how high is open.

## 8. Sources

| source | opened | used for |
|---|---|---|
| Williams (2026), JAMES, doi:10.1029/2025MS005405; read as arXiv 2508.09353v1 (2025) | yes, text and appendix | form (c1), Table 1. The printed version was not compared. Its Fortran code is written for Isca and was **not** opened (GPL rule) |
| Jeevanjee, Seeley, Paynter & Fueglistaler (2021), J. Climate 34, 9463 | yes (author's site), searched; the equations as already transcribed in the code | CO₂ band |
| Chou, Suarez, Liang & Yan (2001), NASA/TM-2001-104606 vol. 19 | yes, scan; sections 4–5, Tables 1, 3, 4, 10, results. Its numbers must be read again from the page images before use (poor text layer) | (c2), temperature factor |
| Yang et al. (2016), ApJ, arXiv 1809.01397 | yes, longwave section | moist limit |
| Hogan & Matricardi (2022), JAMES, doi:10.1029/2022MS003033 | yes, searched | ecCKD (16–32 terms, tables, Apache-2.0 by ECMWF's page): stronger than needed, needs tables; not proposed |
| Jeevanjee & Fueglistaler (2020), J. Atmos. Sci. 77, 479 | fetched, not read | – |
| Geen, Czaja & Haigh (2016), GRL 43, 8314 | not opened (as before) | – |
| Goldblatt et al. (2013), Nature Geoscience, doi:10.1038/ngeo1892 | **not opened**; no open copy found on arXiv. The limits come from Yang et al. | – |
| HITRAN lines, N₂–N₂ 2021, CO₂–CO₂ 2024 (listed, not yet downloaded), MT_CKD 4.3 | in use | reference |

No GPL source was opened. PDFs are in `ToyClimateModel/out/papers` (git-ignored).

## 9. Repair and error of the line-by-line code (partial go of 2026-12-24): plan, written before any number

Only section 5, steps 1 and 2. Nothing is fitted, nothing built in Rust, no scheme of ours is scored. No flux is computed for `held` or `earth`.
New code: `tools/lbl_ref.py`. The older `lbl_dry.py` and `lbl_moist.py` stay as they are, so the numbers of 23 December can be repeated.

**Columns of this check** (all on L26, gases N₂, CO₂, H₂O):
- `std`: the five FASCODE/AFGL standard atmospheres (tropical, mid-latitude summer and winter, subarctic summer and winter), from the
  copies on the RFM site of Oxford; temperature and vapour interpolated in ln p. `std-dry`: the same without vapour.
- `p3`: nine pseudo-adiabats of `tools/calibrate_radiation.py` that lie inside RRTMG's tables: 1 bar, 280 / 290 / 300 K, humidity 0.5 and 1;
  0.5 bar, 260 and 280 K, 0.75; 0.3 bar, 250 K, 0.75.
- `fit`: every 5th column of the fit set, for the checks of the code against itself.

**What counts as closed** (line-by-line − RRTMG, columns with ≥ 90 % of the mass inside the tables and p_s ≤ 1.05 bar):

| quantity | mean | rms |
|---|---|---|
| OLR | ± 2 W m⁻² | 2.5 |
| down at the ground | ± 3 W m⁻² | 4 |
| forcing per doubling, top; tropopause (400 → 800, 400 → 1600 ppm) | ± 0.25 | 0.35 |
| cooling above 50 hPa | ± 0.2 K/day | 0.25 K/day |

Half or less of the limits of section 4, so that the reference can carry them. Judged separately for dry (< 0.01), between and moist (≥ 3 kg m⁻²).

**Checks of the code against itself** (on `fit` and `std`): CO₂ wings cut at 25 cm⁻¹ or not; grid halved; layers doubled; absorption from the
tables or computed directly at the layer's pressure and temperature. The vapour lines keep the 25 cm⁻¹ cut: the continuum is defined with it.
**Error per domain and quantity** = the largest of these and of the difference to RRTMG, where RRTMG is valid.

**Expectation, before the numbers.** The gap at the ground in moist air may not be spectroscopy at all. RRTMG lets the temperature vary inside a
layer (it takes the temperatures at the layer's edges); our line-by-line code and our model take each layer as one temperature. In opaque
colours the ground then sees air half a layer higher and colder. I test this apart: the same line-by-line code with both treatments, and both
codes with layers split in four. If that is it, the gap must sit in the opaque regions and vanish when the layers are thin.
If a gap stays, it is split by RRTMG's 16 bands: OLR by its own band output, the downward flux by blocking one band at a time in the lowest layer.
**The code is not adjusted towards RRTMG.**

### 9.1 Judges besides RRTMG (ruling on question 242), written before any of their columns was computed
- **CIRC** (Oreopoulos et al. 2012, paper and data opened): cases 1–5, clear sky, observed columns with 64 or more layers. Fluxes of LBLRTM, also in 1 cm⁻¹ steps.
- **RFMIP** (Pincus et al. 2020, doi:10.1029/2020JD033483; the paper itself could **not** be opened, its data could): 100 columns, input file and the weighted mean
  fluxes of the benchmark models at 61 levels, for 0.5, 2, 4, 8 × CO₂ among others. Our columns, weighted the same way.
- Both contain O₃, CH₄, N₂O and others, ours does not. Their effect is added from RRTMG (with − without). By spectral band CIRC is compared
  directly; there only the bands without those gases count.
- **Counts as agreeing:** the same numbers as in the table above (OLR ± 2, down ± 3 W m⁻², forcing ± 0.25 per doubling), on the mean.
- **How independent are they?** Not fully. RRTMG was built from LBLRTM, and LBLRTM, RRTMG and our code all use a version of the MT_CKD vapour
  continuum. RFMIP has several codes by other groups. A common error of the continuum would not be seen by any of them.

### 9.2 Results (2026-12-24)

**In short:** the repaired code is sound. The old moist gap is not an error of it: the published vapour continuum was revised in December 2023,
and RRTMG still has the older one. The dry gap comes from how RRTMG treats oxygen and nitrogen. Both causes were tested, not only guessed.

**Line-by-line − RRTMG** (19 columns; temperature varying inside the layers in both; RRTMG as our tools run it, with 21 % O₂; mean / rms / largest):

| | dry (5) | between (2) | moist, 3–20 kg m⁻² (6) | moist, ≥ 20 (6) | all moist (12) | closed? |
|---|---|---|---|---|---|---|
| OLR [W m⁻²] | +1.7 / 1.8 / 2.6 | +0.7 / 0.7 / 0.9 | +0.6 / 1.0 / 2.3 | +0.9 / 1.3 / 2.5 | +0.8 / 1.1 / 2.5 | yes |
| down at the ground | −2.0 / 2.0 / 2.2 | +0.7 / 0.9 / 1.2 | −0.8 / 1.5 / 3.4 | **−3.4** / 3.7 / 4.7 | −2.1 / 2.8 / 4.7 | yes by the rule, but not from 20 kg m⁻² on |
| forcing top, 400 → 800 | **−0.28** / 0.30 | −0.08 / 0.09 | | | **−0.30** / 0.33 | **no**, mean (limit 0.25) |
| forcing top, 400 → 1600, per doubling | **−0.36 / 0.38** | −0.09 / 0.10 | | | **−0.36 / 0.39** | **no** |
| forcing tropopause, 400 → 800 | −0.23 / 0.26 | −0.08 / 0.08 | | | −0.23 / 0.26 | yes |
| forcing tropopause, 400 → 1600, per doubling | **−0.30** / 0.33 | −0.06 / 0.07 | | | **−0.27** / 0.30 | **no**, mean |
| cooling above 50 hPa [K/day] | +0.04 / 0.06 | −0.02 / 0.05 | | | −0.01 / 0.08 | yes |

**The moist gap: my expectation was wrong.** Layer treatment explains little: with layers split in four, 4.6 of the 5.7 W m⁻² (tropical
atmosphere) remain. By band the gap sits only in 700–1180 cm⁻¹, the window. The same code with the last continuum before the revision (MT_CKD 4.1.1
instead of 4.3, one file exchanged):

| down at the ground, ours − other | MT_CKD 4.3 | MT_CKD 4.1.1 |
|---|---|---|
| RRTMG, 3–20 / ≥ 20 kg m⁻² | −0.8 / −3.4 | −0.2 / +0.7 |
| RRTMG, all moist: mean / rms | −2.1 / 2.8 | +0.2 / 0.7 |
| LBLRTM 11.1, CIRC cases 1–5 (12, 49, 23, 3, 3 kg m⁻²) | −0.2, **−5.1**, −2.3, +0.9, +0.6 | +0.2, +0.5, +0.4, +0.6, +0.3 |

Mlawer et al. (2024), doi:10.1029/2024JD041366, opened: the revision rests on measured radiance at two sites. It lowers the downward flux in moist
air by about 4.5 W m⁻² and raises OLR by about 0.6. Ours: −5.2 and +0.7 in the tropical atmosphere. They call the vapour–air part
of the new window values considerably uncertain (possible influence of aerosol).

**The dry gap** is a sum of terms with opposite signs, all at places without CO₂ (down at the ground, five columns):
- 1480–1800 cm⁻¹: −1.2 to −2.9. RRTMG has O₂ there, our air has none. **The tools always give RRTMG 21 % O₂**, so "N₂, CO₂, H₂O only" was not
  true for the RRTMG side. In moist air it does not matter (0.02).
- 350–500 cm⁻¹: +1.6 to +2.5. RRTMG has no N₂–N₂ beyond 350 cm⁻¹.
- 10–350 cm⁻¹: −1.5 to −2.2, although our air has more N₂ (100 against 79 %). A mean absorption for the whole band, instead of the true spectrum, would
  give about 12 to 14 more. RRTMG lies in between, so I think it averages in part; that is not proven.
- With O₂ set to zero RRTMG takes the rest as N₂ and moves further off (down −5.7). **RRTMG is no judge of dry air without oxygen**; here
  the line-by-line code stands alone, as settled before.

**Forcing against the independent codes** (RFMIP, 100 columns; RRTMG in all, ours in 36 drawn at random, their mean difference carried over; before the
run I had meant to compute all 100, which would have taken 3 hours):

| | six codes, range | RRTMG | ours | ours − their mean |
|---|---|---|---|---|
| OLR, present day | 261.9–264.0 | 263.9 | 264.6 | +1.6 |
| down at the ground | 315.0–316.2 | 315.1 | 311.9 | **−3.6** (continuum, older in all of them) |
| 2 × CO₂, top | 1.37–1.42 | 1.47 | 1.31 | −0.09 |
| 4 × CO₂, top | 4.03–4.19 | 4.40 | 3.76 | −0.37 (−0.18 per doubling) |
| 2 × / 4 × CO₂, ground | 1.04–1.07 / 3.28–3.37 | 1.13 / 3.77 | 1.09 / 3.45 | +0.04 / +0.12 |

So on forcing RRTMG is a little high and ours a little low. Against the independent codes ours is closed (± 0.25 per doubling).
CIRC, CO₂ doubled (cases 4 → 5): top 1.45 against 1.33 of LBLRTM; near 264 hPa 4.37 against 4.28. The effect of the other gases was taken
from RRTMG, so its error is in these numbers.

**The code against itself** (`fit` every 5th column and the standard atmospheres, 31 columns; the direct computation takes 14 minutes a column, so it ran on 11, not on all as
planned; the wings beyond 25 cm⁻¹ were added on a 1 cm⁻¹ grid, checked against the full sum to 0.02 %). Largest change:
- tables against direct absorption: 0.17 (OLR) and 0.02 W m⁻² (down); grid halved: below 0.01;
- layers doubled: 1.2 W m⁻² (both), forcing 0.16, cooling above 50 hPa 0.8 K/day in single moist-column layers (rms 0.2);
- **CO₂ line wings not cut at 25 cm⁻¹** (mean over columns; the 3-bar largest in brackets):

| surface pressure | OLR | down | forcing top, 400 → 800 | tropopause |
|---|---|---|---|---|
| 0.3 bar (7) | −0.4 | +0.7 | +0.3 | +0.3 |
| 1 bar (17) | −2.7 | +5.3 | +1.8 | +2.0 |
| 3 bar (7) | −12 (24) | +20 (41) | +6.2 (11.6) | +7.7 (11.1) |

  Uncut wings are an upper bound, and at 1 bar the independent codes rule them out: with them the forcing would be about 1.8 too high, without them it is
  0.1–0.2 too low. So the truth lies at about 5–10 % of the uncut effect. **At 3 bar no judge exists.** The same 10 % there gives about 1.2 (OLR), 2 (down) and
  0.6–0.8 W m⁻² per doubling. That is an estimate by scaling, not a measurement.

**Error of the reference per domain** (the largest of all checks; for the limits "cannot be judged"):


| domain | OLR | down | forcing per doubling | cooling > 50 hPa [K/day] | from |
|---|---|---|---|---|---|
| dry, ≤ 1 bar | 2 | 5 | 0.3 | 0.1 | settled values kept; RRTMG +1.7 / −2.0 (−5.7 without O₂) |
| between, ≤ 1 bar | 1 | 1 | 0.2 | 0.1 | RRTMG; six codes for the forcing |
| moist < 20 kg m⁻², ≤ 1 bar | 1 | 1.5 | 0.3 | 0.1 | RRTMG |
| moist ≥ 20, ≤ 1 bar, the continuum once chosen | 1 | 1 | 0.3 | 0.1 | RRTMG and LBLRTM with the same continuum |
| the same, the choice itself | + 1 | + 5 | – | – | MT_CKD 4.3 against 4.1.1 |
| 3 bar | 2 | 5 | **0.8** | 0.1 | wings, by scaling |

(rms or mean, whichever is larger, rounded up; layers of the reference taken as the solver has them.) At 3 bar the forcing error is above the limit of part 3 (± 0.5): those
rows will be "cannot be judged". By surface pressure alone (nothing else of the judging sets was looked at) 108 of the 400 columns in the required range lie above
1.1 bar and 67 above 1.5 bar: under a third, so part 3 stays judgeable as a whole.

**Consequences, for the coordinator before the fit:**
1. **Which continuum (question 242b).** Proposed: MT_CKD 4.3 for the new form. Today's constants were fitted to the older one. In "no worse than today" each scheme
   should therefore be judged against the reference with **its own** continuum: the new one against 4.3, today's against 4.1.1. Otherwise today's scheme
   would carry about 3–5 W m⁻² it is not to blame for, and the new one would win too easily.
2. **The 3 W m⁻² clause of the ruling.** The gap stays above 3 in columns with 20 kg m⁻² or more, but its cause is known and it closes with the
   older continuum. Whether the clause still applies is the coordinator's decision.
3. **Layers (question 242c).** Our solver takes each layer at one temperature. On 26 layers that alone is +1.0 (OLR) and −0.6 (down) in moist air, and up to
   0.8 K/day in single layers above 50 hPa. Proposed: fit and judge against the line-by-line code with the **same** one-temperature layers; otherwise
   constants of gases would absorb an error of the solver. That error is then named apart.
4. **For Earth, later:** the new continuum lets moist air send about 5 W m⁻² less to a tropical sea. That is part of what a switch would change.
5. **3 bar and CO₂ forcing.** Judge part 3 up to about 1 bar and only report 3 bar? That narrows a part of the owner's rule and is not mine to decide (question 245b).
6. **Oxygen** absorbs near 1550 cm⁻¹; in air without vapour that is about 2–3 W m⁻² at the ground. Neither form has it. Named as missing, like ozone's rest.

**Cost, better figure from records** (no build): idle machine, gate Earth: 49.3 ms per step with 3 longwave terms, 58.4 with 5, the latter with aerosol too. So at
most 4.5 ms per term and step, and the work is linear in the number of terms. **22 terms: about × 2.7 per step at most** (against today's dearer step × 1.6–2.1, see 10.5)**.** (Section 2 said × 1.8 for 14; by this figure it is × 2.0.)
To be measured on a quiet machine once it exists. Reference columns: about 5 s each on the finer grid, so 7000 take 10 core hours, 2.5–3 h on 4
threads; no new tables (4.4 GB, remade in 15 minutes).

## 10. Amendment after the rulings on questions 242–246 (coordinator, 2026-12-24)

Written before any fit. Where it differs from sections 2–6, **this section holds**. The fit needs the coordinator's go. The Rust key needs
the owner's word.

### 10.1 The form: c1 with computed strengths in the CO₂ band (question 243)
- Five intervals cover 500–850 cm⁻¹: 500–580, 580–630, 630–700, 700–760, 760–850. The three inner ones get **3** absorption strengths each, the
  two outer ones **2**. The nine other intervals keep one. **22 terms** (limit 24).
- **How a strength is computed: one rule for all gases** (second ruling of 2026-12-24, point 10.1 c). A class of wavenumbers gets the strength that
  reproduces the line-by-line **mean transmission** of its wavenumbers through a stated path of the gas, at the class's reference pressure and temperature:
  exp(−κ u) = mean of exp(−k_ν u). The path u is the gas in all the air above the reference pressure, times 1.66. The geometric mean of the first
  version is dropped: it is exact neither for thin nor for thick paths.
  1. CO₂ alone in N₂ at 400 ppm, 0.0005 cm⁻¹ grid, with everything the reference has for CO₂.
  2. The wavenumbers of an interval are sorted by their absorption at 100 hPa and 230 K. The class limits are fixed shares of the interval.
  3. A class's Planck share is its share of the interval.

  | class | share: 3 classes | share: 2 classes | variant B, only 630–700 | reference state | after |
  |---|---|---|---|---|---|
  | weak (between the lines, wings) | 0.60 | 0.80 | 0.60 | 300 hPa, 250 K | Chou et al. 2001, Table 3: 300 hPa in the wings |
  | middle | 0.30 | – | 0.30 | 100 hPa, 230 K | between the two; mine |
  | strong (line centres) | 0.10 | 0.20 | 0.08 | 30 hPa, 230 K | Chou et al. 2001, Table 3: 30 hPa in the centre; temperature mine |
  | strongest | – | – | 0.02 | 5 hPa, 230 K | advisor's proposal; state mine |

- **Scaling with pressure and temperature:** κ = κ_ref (p/p_ref)^m exp[α(T − T_ref) + β(T − T_ref)²]. **α and β:** least squares in ln κ over the **whole range
  150–320 K** in steps of 10 K at p_ref. Outside it the temperature is clamped to 150 or 320 K. **m:** from κ at p_ref/3 and 3 p_ref. κ is always taken by
  the rule above with the same u. The error of the power law from 1 hPa to 3 bar and of the temperature law from 150 to 320 K is printed and goes into this plan. No floor
  p_D is needed: where molecular motion sets the width, m comes out near 0.
- The sorting assumes that the same wavenumbers are strong at every height. That is the usual assumption of such schemes and its known weakness.
- In the 850–1250 cm⁻¹ intervals the weak CO₂ bands get one strength each by the same rule: 500 hPa, 260 K, path of the whole 1-bar column (as CH₄ and N₂O in 10.2).
- **Vapour in 500–850 cm⁻¹** has one strength per interval, the same in all classes: lines of vapour and CO₂ are taken as unrelated.
- **Two variants, declared now:** **A** = 22 terms as in the table; **B** = a fourth, narrow class in 630–700 cm⁻¹, 23 terms. **The one comparison before round 1
  chooses between them, once:** CO₂ alone (no N₂–N₂, no vapour) in all dry `fit` columns (w < 0.01), same one-temperature layers, 26 layers.
  *Criterion, written before any strength was computed:* **B is taken if** its rms error of the cooling above 50 hPa at 400 ppm (layers and columns together, columns with at least 3 layers there) is at
  least 10 % smaller than A's **and** its rms error of the forcing 400 → 1600 ppm at the top and at the tropopause is in neither place more than 0.1 W m⁻² per doubling
  larger. Otherwise A, which is cheaper. The error by height (< 5, 5–10, 10–20, 20–50, 50–200, 200–500, > 500 hPa) is printed for both. **Nothing else is chosen there.**

**Fitted constants: 9** instead of 14 (today's form: 16): κ_rot, κ_vr, l_rot, l_vr1, l_vr2, κ_cont1, κ_cont2, σ, and one temperature factor of
the vapour lines. All concern vapour. κ₀, l, the weak CO₂ term, the CO₂ temperature factor and p_D are gone. **No CO₂ constant is fitted:** the
forcing and the high cooling (parts 3 and 4) become a real test and not a target of the fit in dry air.

**Tries:** at most **3 fit rounds and one judging in all.** The old fallback (c2-small) is used up by this change. If the form fails, it ends,
and the owner is told; what is left then is the paused table scheme, by the owner's word.
The recipe above may not be changed after the first fit round either. *Allowed before round 1:* the one comparison above, and repairing
errors in the arithmetic it shows (disclosed).

### 10.2 CH₄ and N₂O
- Terms of their own, amounts as inputs `ch4_ppm`, `n2o_ppm`, **zero unless a case sets them**.
- They act inside existing intervals (N₂O 500–630 and 1080–1450, CH₄ 1080–1450 cm⁻¹). No new interval, no fitted constant, no fit round.
- One computed strength per gas and interval, by the rule of 10.1: mean transmission at 1.9 ppm CH₄ and 0.33 ppm N₂O through one Earth atmosphere, 500 hPa and
  260 K; m, α and β as there. It is right near these amounts; for 10 × more it absorbs too much. That goes into the stated range.
- **Judged as an addition:** their joint effect on the `earth` columns within 1 W m⁻² or 30 % of the reference's, whichever is larger, at the top and at
  the ground. A miss is named; it is no failure.
- **Fairness:** where the reference has these gases, the new scheme is judged with them switched on, and today's too as it is (it has them baked in).
  This replaces "the new one without" in section 3. The line lists of CH₄ and N₂O still have to be fetched from HITRAN.

### 10.3 Changes to the pass rule
- **"Cannot be judged"** counts neither for nor against, and is named. If more than **a third of the columns** of one of the owner's parts cannot be
  judged, that part is "not judged", and the verdict goes to the owner as "passed where it could be judged". This replaces "undecided is not a pass".
- **Gravity** enters the form only through the mass of a layer, Δp/g (and with it the amounts of every gas). So no fit column needs another gravity;
  the exact test with twice the gravity (section 4) checks it.
- **Part 3 bounds the stratosphere too:** the change of the air above the tropopause is the difference of its two levels. With both means within
  ± 0.5 W m⁻² it is right within about 1 W m⁻². Today that air loses 8.4 W m⁻² per doubling (4.3 − 12.7), the reference 1.9 (3.4 − 5.3).
- **Questions 244 and 245:** as proposed. **Question 246** goes to the owner.
- **Radiation interval** (radiation less often than each step): not part of this repair. Separate numerical question **243b**.

### 10.4 Draft of the option line for SPEC.md §9.4.1 (allowed by the owner on 2026-12-24, entry "(34)"; it goes in with the Rust key, after the judging)
The default line stays word for word. The option's text:
*(Replaced on 2026-12-24 by the draft in 10.17, which describes the form as it was frozen.)*

### 10.5 Second rulings (coordinator, 2026-12-24, after the advisor), written before the numbers they concern
- **Continuum (242b): decided.** The new form is fitted and judged against the line-by-line code with MT_CKD **4.3**. Today's scheme, in "no worse than today", against the
  same code with **4.1.1**. This is a **dated choice of source**, not a settled truth: it is worth about 5 W m⁻² down at a tropical sea, and Mlawer et al. (2024) call
  the vapour–air part uncertain. The version is written into the option's description. *What follows:* RRTMG is no longer a reference of the rule, it was a check. Today's scheme
  has CH₄ + N₂O baked in; RRTMG's effect of these two (with − without) is added to its reference.
- **The 3 W m⁻² clause is lifted.** The row "the choice itself, + 1 / + 5" in 9.2 is reported and not used in judging.
- **Layers (242c): decided.** Reference and scheme use the same one-temperature layers. **Beside every verdict stands the solver's own error** against the true reference
  (temperature varying inside the layer); part 4 is given in both readings. It is a **limitation of its own**: a source varying within the layer is the known cure, not
  part of this repair. For the true reference the temperature at a layer's edge is interpolated linearly in p, at the bottom extrapolated from the two lowest layers.
- **High pressure (245b):** covered by "cannot be judged"; the owner is told before the fit.
- **Stated range**, in addition: **no O₂ absorption** (about 2–3 W m⁻² at the ground in dry air with 21 % O₂), no halocarbons.
- **Cost:** the implementation computes the Planck values once per interval; test: agreement to rounding with the plain way. **The factor depends on the base step; all numbers are
  estimates, the measurement on a quiet machine is still owed** (the owner wants it in the SPEC.md text):

  | base step, T42, 8 threads | 22 terms |
  |---|---|
  | 49 ms: measured 10–11 December, before the 22-band shortwave became the default (18 December) | up to × 2.7 |
  | about 78 ms: today's default, scaled from records (`docs/plans/radiation-interval.md`, section 5, branch `radiation-interval`) | × 1.6 (2.3 ms per term) to × 2.1 (4.5 ms per term) |

  243b is a line of its own, later, not in this repair.

**The far wings of CO₂, checked at the source (LBLRTM v12.17, `contnm.f90`, `oprop.f90`, release notes; not GPL).** MT_CKD **has** a CO₂ continuum made for lines cut at
25 cm⁻¹, and **our code did not have it**. Three things belong together: (1) from each CO₂ line, inside ± 25 cm⁻¹, (2 − Δ²/625) times its value at the cut is taken off;
(2) the continuum gives that back and adds the wings beyond, computed with line coupling (Niro et al. 2005), ∝ density; (3) the lines themselves need the first-order
coupling coefficients: "must be used … in order to obtain accurate results". Coefficients: AER line file v3.9 (Zenodo 18881607; Lamouroux et al. 2015).
- **All three are taken over as published, whatever the comparison shows.** The data are read from the downloaded files, not copied into the repository.
- *Checks repeated:* the 19 columns of 9.2 (400, 800, 1600 ppm), CIRC, the same 36 RFMIP columns. Limits as before (section 9). If the forcing against the six codes comes
  out worse than ± 0.25 per doubling, I stop and report before the columns.
- *New error at 3 bar:* the largest of (i) the remaining difference to the six codes at 1 bar (2 × CO₂), divided by the effect of the continuum there and multiplied by its effect at 3 bar, and
  (ii) the effect of the coupling at 3 bar, where first order may no longer hold.

### 10.6 Result of the far-wing check, and the ruling on 3 bar (2026-12-24, written before the comparison of 22 against 23 terms and before any fit)
**The three published parts are in. All limits hold.** Forcing in W m⁻², new minus judge, before → after:

| check | before | after |
|---|---|---|
| 2 × CO₂ at the top, seven runs of six line-by-line codes (RFMIP) | −0.09 | **−0.04** |
| 4 × CO₂, same | −0.37 | **−0.18** |
| RRTMG, 19 columns, per doubling at the top: dry (2 × / 4 ×) | −0.28 / −0.36 | −0.13 / −0.16 |
| the same, moist | −0.30 / −0.36 | −0.20 / −0.23 |
| RRTMG at the tropopause: dry | −0.23 / −0.30 | −0.09 / −0.12 |
| the same, moist | −0.23 / −0.27 | −0.14 / −0.15 |

OLR and the flux to the ground move by at most 0.15 in these 19 columns (31 other columns: at most 0.35 up to 1 bar, 1.4 at 3 bar).

**New error of the reference at 3 bar, by the method of 10.5. Final: it is not computed again after a fit.**
- (i) At 1 bar 0.043 is left against the six codes and the new parts changed 0.050: ratio **0.86**. They change the forcing at 3 bar (7 columns) by +0.31 in the mean, 0.39 rms, 0.67 at
  most at the top; +0.36, 0.41 and 0.63 at the tropopause. Times 0.86: **mean 0.27 / 0.31, rms 0.34 / 0.35, worst 0.58 / 0.54 W m⁻² per doubling** (top / tropopause). Before: 0.8.
- (ii) Line coupling alone changes the forcing at 3 bar by 0.03 (two columns; at 1 bar 0.03 in one). So (i) counts: **about 0.35**.

**Ruling (coordinator, question 245b):** the rule was fixed first, so it applies. 0.35 is below the limit 0.5, so **the CO₂ columns up to 3 bar are judged in part 3**. This is the stricter side.
1. Part 3 is printed three ways: all columns, up to 1.1 bar, above 1.1 bar. If the two groups differ in the verdict, that stands in the verdict's first line.
2. Beside it stands: above 1.1 bar the reference rests on an estimate scaled from 1 bar; no independent code checks it; the worst check column is at about 0.6, above the limit. Number of judged
   columns above 0.5: **2 of the 101 counted so far** (0.57 at 2.9 bar, 0.50 at 2.5 bar; rms of all 0.16 at the top, 0.18 at the tropopause; 7 of the 108 columns still to come).
3. The reference with the new CO₂ parts holds for both schemes, today's too.
4. In the draft for SPEC.md (10.4) the owner's sentence stays word for word until the owner says otherwise. **(Done 2026-12-24: the owner took the new sentence, entry (46); 10.4 has it.)** **Possible new sentence beside it:** "CO₂ warming tested up to 3 bar against our own reference only;
   above about 1.1 bar no independent check exists."

### 10.7 The computed strengths, frozen (`tools/lw_strengths.py`, numbers in `tools/lw_strengths.json`)
Computed by the rule of 10.1 and 10.2, before any flux was compared. Error of the pressure law = law ÷ exact − 1.

| gas | cm⁻¹ | variant | share | reference | κ_ref [cm² per molecule] | m | α [K⁻¹] | β [K⁻²] | largest error, 150–320 K | 1 hPa | 10 | 100 | 1000 | 3000 hPa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CH₄ | 1080–1250 | both | 1.00 | 500 hPa, 260 K | 7.455e-22 | 0.297 | +0.0057 | -3.06e-05 | 6 % | -0.07 | +0.18 | +0.07 | +0.01 | +0.14 |
| CH₄ | 1250–1450 | both | 1.00 | 500 hPa, 260 K | 4.463e-21 | 0.332 | +0.0006 | +2.24e-06 | 0 % | -0.01 | +0.10 | +0.02 | +0.00 | +0.03 |
| CO₂ | 500–580 | both | 0.80 | 300 hPa, 250 K | 5.387e-25 | 0.678 | +0.0260 | +5.41e-05 | 31 % | -0.84 | -0.39 | +0.03 | +0.04 | +0.28 |
| CO₂ | 500–580 | both | 0.20 | 30 hPa, 230 K | 1.047e-23 | 0.043 | +0.0383 | -1.71e-04 | 9 % | +0.14 | +0.03 | +0.03 | +0.22 | +0.23 |
| CO₂ | 580–630 | both | 0.60 | 300 hPa, 250 K | 9.479e-23 | 0.668 | +0.0134 | -3.78e-05 | 3 % | -0.54 | -0.04 | +0.06 | +0.07 | +0.45 |
| CO₂ | 580–630 | both | 0.30 | 100 hPa, 230 K | 2.895e-22 | 0.595 | +0.0162 | -5.63e-05 | 1 % | -0.34 | -0.01 | +0.00 | +0.28 | +1.16 |
| CO₂ | 580–630 | both | 0.10 | 30 hPa, 230 K | 2.104e-21 | 0.449 | +0.0095 | -4.70e-05 | 4 % | +0.03 | +0.02 | +0.03 | +2.21 | +6.59 |
| CO₂ | 630–700 | A | 0.60 | 300 hPa, 250 K | 1.617e-21 | 0.503 | +0.0054 | -1.27e-05 | 0 % | +0.78 | +0.14 | -0.00 | -0.00 | +0.11 |
| CO₂ | 630–700 | A | 0.30 | 100 hPa, 230 K | 9.335e-21 | 0.365 | +0.0055 | -1.05e-04 | 14 % | +3.94 | +1.38 | +0.00 | +1.52 | +3.43 |
| CO₂ | 630–700 | A | 0.10 | 30 hPa, 230 K | 3.395e-20 | 0.800 | +0.0012 | -7.32e-05 | 11 % | -0.39 | -0.04 | -0.04 | +19.78 | +68.66 |
| CO₂ | 700–760 | both | 0.60 | 300 hPa, 250 K | 1.122e-22 | 0.661 | +0.0133 | -3.96e-05 | 4 % | -0.29 | +0.25 | +0.08 | +0.10 | +0.48 |
| CO₂ | 700–760 | both | 0.30 | 100 hPa, 230 K | 3.973e-22 | 0.616 | +0.0174 | -7.56e-05 | 3 % | -0.25 | +0.07 | +0.00 | +0.35 | +1.38 |
| CO₂ | 700–760 | both | 0.10 | 30 hPa, 230 K | 2.491e-21 | 0.493 | +0.0107 | -5.40e-05 | 4 % | -0.01 | +0.01 | +0.02 | +2.26 | +6.66 |
| CO₂ | 760–850 | both | 0.80 | 300 hPa, 250 K | 5.898e-25 | 0.770 | +0.0228 | +7.56e-05 | 22 % | -0.87 | -0.42 | +0.01 | +0.02 | +0.20 |
| CO₂ | 760–850 | both | 0.20 | 30 hPa, 230 K | 1.277e-23 | 0.043 | +0.0383 | -1.79e-04 | 10 % | +0.11 | +0.03 | +0.03 | +0.24 | +0.30 |
| CO₂ | 850–980 | both | 1.00 | 500 hPa, 260 K | 1.536e-24 | 0.169 | +0.0250 | -8.98e-05 | 31 % | +1.37 | +0.83 | +0.15 | +0.03 | +0.13 |
| CO₂ | 980–1080 | both | 1.00 | 500 hPa, 260 K | 2.942e-24 | 0.211 | +0.0230 | -1.16e-04 | 17 % | +1.21 | +0.77 | +0.16 | +0.03 | +0.18 |
| CO₂ | 1080–1250 | both | 1.00 | 500 hPa, 260 K | 4.384e-25 | 0.136 | +0.0210 | +1.16e-05 | 23 % | +0.68 | +0.48 | +0.09 | +0.02 | +0.09 |
| CO₂ | 630–700 | B | 0.60 | 300 hPa, 250 K | 1.617e-21 | 0.503 | +0.0054 | -1.27e-05 | 0 % | +0.78 | +0.14 | -0.00 | -0.00 | +0.11 |
| CO₂ | 630–700 | B | 0.30 | 100 hPa, 230 K | 9.335e-21 | 0.365 | +0.0055 | -1.05e-04 | 14 % | +3.94 | +1.38 | +0.00 | +1.52 | +3.43 |
| CO₂ | 630–700 | B | 0.08 | 30 hPa, 230 K | 3.342e-20 | 0.814 | +0.0013 | -7.46e-05 | 11 % | -0.33 | -0.04 | -0.03 | +20.89 | +74.12 |
| CO₂ | 630–700 | B | 0.02 | 5 hPa, 230 K | 1.569e-19 | 0.762 | -0.0019 | -2.25e-05 | 3 % | -0.09 | -0.02 | -0.15 | +33.06 | +151.89 |
| N₂O | 500–580 | both | 1.00 | 500 hPa, 260 K | 2.127e-21 | 0.106 | +0.0017 | -5.15e-06 | 0 % | +1.49 | +0.75 | +0.13 | +0.02 | +0.12 |
| N₂O | 580–630 | both | 1.00 | 500 hPa, 260 K | 1.066e-20 | 0.155 | +0.0001 | +2.31e-06 | 0 % | +1.16 | +0.54 | +0.08 | +0.02 | +0.06 |
| N₂O | 1080–1250 | both | 1.00 | 500 hPa, 260 K | 2.558e-21 | 0.105 | +0.0030 | +1.49e-06 | 1 % | +1.28 | +0.77 | +0.11 | +0.02 | +0.11 |
| N₂O | 1250–1450 | both | 1.00 | 500 hPa, 260 K | 1.709e-20 | 0.310 | +0.0006 | +1.27e-07 | 0 % | +0.54 | +0.42 | +0.11 | +0.02 | +0.22 |

- **The temperature law is good** (at most 31 %, in the weak wings at 150 K; 14 % and less in the inner band).
- **The pressure law is poor far from its reference state:** the strong classes come out 3 to 150 times too strong at 1–3 bar, the middle class of 630–700 cm⁻¹ five times too strong at 1 hPa. The first
  is expected to matter little, because those classes are opaque there. The comparison of the two variants shows how much either costs.

**Numbers told earlier that move by more than 0.1 W m⁻²** (point 3 of the ruling; the same 80 Earth columns of 2026-12-23 (2), 400 → 800 ppm, clear sky, area mean; `ours` and RRTMG unchanged):

| W m⁻² | today's scheme | RRTMG | line-by-line − RRTMG, old → new | best value (RRTMG + that), old → new | today's excess, old → new |
|---|---|---|---|---|---|
| at the top | 4.32 | 3.39 | −0.35 → −0.22 | 3.04 → 3.17 | 1.29 → **1.16** |
| at the fixed tropopause | 12.68 | 5.32 | −0.38 → −0.25 | 4.94 → 5.07 | 7.74 → **7.61** |

The conclusion does not change. "Old" was the code before all repairs of section 9, so the difference is not the continuum alone.

### 10.8 The one comparison before round 1 (2026-12-24): variant B, and a warning
CO₂ alone, 60 dry `fit` columns, same one-temperature layers, new form minus line-by-line; mean / rms / largest.

| | A, 22 terms | B, 23 terms |
|---|---|---|
| **cooling above 50 hPa, 400 ppm** [K/day] | −0.30 / 1.27 / 15.3 | −0.26 / **1.06** / 13.5 |
| forcing per doubling (400 → 1600), top [W m⁻²] | +0.17 / 0.52 / 1.6 | the same |
| **forcing per doubling, tropopause** (45 columns that have one) | **+0.55 / 0.76** / 1.7 | the same |
| OLR, 400 ppm | −0.07 / 0.89 / 3.4 | −0.06 / 0.89 / 3.4 |
| down at the ground, 400 ppm | +0.90 / 2.67 / 16.0 | the same |

| cooling error by height [K/day], mean / rms | < 5 hPa | 5–10 | 10–20 | 20–50 | 50–200 | 200–500 | > 500 |
|---|---|---|---|---|---|---|---|
| A | −1.26 / 2.77 | +0.07 / 0.63 | +0.08 / 0.22 | −0.14 / 0.19 | 0.00 / 0.09 | 0.00 / 0.26 | +0.01 / 0.07 |
| B | −0.96 / 2.29 | −0.01 / 0.59 | +0.02 / 0.20 | −0.14 / 0.19 | 0.00 / 0.09 | 0.00 / 0.26 | +0.01 / 0.07 |
| cooling of the reference | 2.93 | 1.87 | 1.39 | 0.88 | 0.29 | 0.38 | 0.16 |

**By the written criterion B is taken** (rms 17 % smaller, at least 10 % asked; forcing unchanged).

**Warning: with these strengths the form would probably miss part 3, and may miss part 4.** Nobody has judged it: these are `fit` columns, without vapour, 45 or 60 of them.
- *Part 3* allows ± 0.5 W m⁻² in the mean for a doubling. At the tropopause it is +0.55 here; +0.85 at 0.3 bar, +0.68 at 1 bar, +0.12 at 3 bar; **+1.03 in the columns most like a dry Earth** (1 bar, ground 230–300 K: ten columns, eight of them with a tropopause).
  Vapour will hide part of it in the moist columns; how much is not known. No CO₂ constant is fitted, so no fit round can mend it.
- *Part 4* allows 0.5 K/day rms and ± 0.5 in the mean of each height group: 1.06 and −0.96 (< 5 hPa) here, 0.49 rms in the ten columns above. The largest errors are in warm one-temperature columns (280–320 K at 1 hPa).
- *Cause* (`out/lwfix/strengths/why.py`, six columns, a diagnosis that chose nothing). Forcing error at the tropopause:

  | column | frozen form | same classes, strength exact at every layer | 27 classes per interval, exact |
  |---|---|---|---|
  | 1 bar, 300 K | +1.33 | +1.27 | +0.17 |
  | 1 bar, 270 K | +1.25 | +1.10 | +0.22 |
  | 1 bar, 260 K | +0.80 | +0.70 | +0.37 |
  | 0.3 bar, 300 K | +1.67 | +1.57 | 0.00 |
  | 3 bar, 300 K | +1.11 | +0.91 | +0.95 |
  | 0.3 bar, 180 K | +0.24 | +0.25 | +0.13 |

  **It is the small number of strengths, not the pressure and temperature law and not the arithmetic** (at 3 bar something else as well, not found). Each class is a wide range of absorption put into one number.
- *What follows is not mine to choose* (the recipe may still be changed before round 1 only by the coordinator's ruling; the limit is 24 terms, B has 23).

### 10.9 Second recipe for the CO₂ strengths (coordinator's ruling of 2026-12-24 on question 243, after the advisor); written and committed before any candidate was computed
**This is a departure.** Section 10.1 allowed only the comparison of A and B before round 1. This is a **second choice of recipe, made after seeing errors on `fit` columns.** Allowed once. No form was
compared with `held` or `earth`. Strengths fitted to fluxes are not open here. The owner's rule is unchanged in every part.

**Why 0.95 was left at 3 bar, even with 27 classes** (`fit` columns, a diagnosis; error of the forcing at the tropopause, 500–850 cm⁻¹, W m⁻² per doubling, against lines with the same single path of 1.66):

| column | as in 10.8 | (i) CO₂ continuum off in both | (ii) sorted at 1000 hPa, 280 K | (ii) sorted at the column's tropopause | **path of optical depth one** | the same, sorted at the tropopause |
|---|---|---|---|---|---|---|
| 3 bar, 300 K, cold top | +0.85 | +0.91 | +0.33 | +0.33 | **+0.01** | −0.08 |
| 3 bar, 300 K | +0.93 | +0.96 | +0.32 | +0.16 | **−0.01** | 0.00 |
| 3 bar, 270 K | +0.58 | +0.59 | +0.23 | +0.08 | **−0.20** | −0.02 |
| 3 bar, 260 K | +0.67 | +0.69 | +0.36 | +0.07 | **−0.18** | −0.02 |
| 1 bar, 300 K | +0.50 | +0.52 | +0.32 | +0.45 | **−0.06** | −0.09 |
| 1 bar, 270 K | +0.36 | +0.37 | +0.28 | +0.14 | **−0.06** | −0.04 |
| 0.3 bar, 300 K | +0.21 | +0.21 | +0.99 | +0.30 | **−0.02** | −0.02 |

- **(i) Not the continuum.** (iii) Not the Planck weight (≤ 0.05 per interval in 500–1250) nor the edges. Sorting every layer anew changes ≤ 0.01: strong wavenumbers do stay strong.
- **It is the path in my rule of 10.1:** all the gas above the layer. That is far too long for the stronger lines; the mean transmission is then set by the weakest wavenumbers of the class, and it comes out too weak.
- (ii) Another sorting state helps at 3 bar only because it makes classes narrower there; it is worse at 0.3 bar, and with the right path it is not needed.
- *Outside the CO₂ band two errors nearly cancel at 300 K, 3 bar:* one strength each in 850–1250 cm⁻¹ gives about +1.0, and the missing CO₂ bands in 1250–1450 and 1700–3000 cm⁻¹ about −0.9 (dry air; vapour hides much of both). Named as a limitation; **not** changed by this ruling.

**So no addition to the recipe:** no gray continuum term, no other sorting state (two were allowed). The path of optical depth one is in the candidates by the ruling.

**The recipe, the same for all candidates:**
1. Five intervals 500–850 cm⁻¹; wavenumbers taken by their absorption at 100 hPa, 230 K, CO₂ in N₂ at 400 ppm. The highest value of the interval is the upper edge of the strongest class; each next edge is lower by the factor **r = 16, 8 or 4**. No other r.
2. Weight = share of the interval's wavenumbers in the class. Empty classes do not exist.
3. *Merging at the weak end only:* classes that at 3 bar and 3200 ppm (g = 9.81, slant path 1.66, absorption of the sorting state) have an optical depth of the whole column below **0.3** are one class.
4. Strength κ = the value that reproduces the class's mean transmission at the path 1/κ.
5. Reference state: the pressure where the class has optical depth one from above at 400 ppm, between 1 and 1000 hPa. Temperature there: 230 K down to 100 hPa, below that 230 + 18.2 ln(p/100 hPa) K (it goes through the 250 K at 300 hPa of 10.1).
6. m, α, β as in 10.1, each κ by point 4. Everything outside 500–850 cm⁻¹ as frozen in 10.7.

**Terms:** at most **36** in all (the 24 was the plan's limit, not the owner's), 9 of them outside the band. Cost = 1 + (terms − 3) × 2.3 to 4.5 ms ÷ base step (78 ms today, estimate; 49 ms before 18 December).

**Gate**, dry `fit` columns, CO₂ alone, same layers, the numbers of 10.8:
- forcing per doubling at the **tropopause**, mean: within 0.3 over all columns that have one; within 0.4 in each pressure group (0.3, 1, 3 bar); within 0.5 in the Earth-like columns (the ten of 10.8, eight with a tropopause);
- at the **top**, mean within 0.3; rms of both within 0.7;
- **cooling above 50 hPa:** rms within 0.5 K/day in the ten Earth-like columns and over all; mean within ± 0.5 in each height group (< 5, 5–10, 10–20, 20–50 hPa), in both sets.

The candidate with the **fewest terms** that meets all is taken. If one misses only the cooling over all columns, that is **not passed**: stop and report. If none meets the gate: stop, it goes to the owner. In every case stop before round 1.

### 10.10 The gate was read once: no candidate meets it (2026-12-24)
Strengths: `tools/lw_strengths2.json`, committed (5ab0e13) before the gate was read. Error = candidate − line-by-line, dry `fit` columns, CO₂ alone.

| | limit | r = 16, **30 terms** | r = 8, **36 terms** | r = 4, 49 terms (not admissible) |
|---|---|---|---|---|
| forcing per doubling, tropopause, mean of all 45 [W m⁻²] | 0.3 | −0.10 | −0.08 | −0.05 |
| … at 0.3 / 1 / 3 bar | 0.4 | +0.02 / +0.02 / −0.35 | +0.03 / +0.02 / −0.29 | +0.05 / +0.03 / −0.23 |
| … Earth-like (8) | 0.5 | −0.07 | −0.05 | −0.03 |
| … rms | 0.7 | 0.33 | 0.28 | 0.22 |
| forcing at the top, mean / rms | 0.3 / 0.7 | −0.11 / 0.31 | −0.10 / 0.26 | −0.08 / 0.20 |
| **cooling above 50 hPa, rms, Earth-like (10)** [K/day] | 0.5 | **0.67** | **0.58** | **0.54** |
| **the same, all 60** | 0.5 | **0.96** | **0.88** | **0.82** |
| **cooling above 5 hPa, mean, Earth-like / all** | ± 0.5 | **−1.13 / −1.10** | **−0.98 / −0.99** | **−0.91 / −0.91** |
| 5–10, 10–20, 20–50 hPa, mean, largest | ± 0.5 | −0.19 | −0.13 | −0.09 |
| *reported:* OLR, mean / rms [W m⁻²] | – | +0.18 / 0.79 | +0.18 / 0.74 | +0.14 / 0.66 |
| *reported:* down at the ground, mean / rms | – | −1.15 / 2.46 | −0.95 / 2.05 | −0.68 / 1.48 |
| cost per step on 78 ms / on 49 ms (estimates) | – | × 1.8–2.6 / × 2.3–3.5 | × 2.0–2.9 / × 2.5–4.0 | × 2.4–3.7 / × 3.2–5.2 |

**The CO₂ warming is solved:** all forcing tests pass, already with 30 terms. **The cooling above 5 hPa is not:** about 1 K/day too weak. The miss is in the Earth-like columns too, not only over all of them.
By 10.9 this stops here and goes to the owner. No fit was made.

**Why (diagnosis on `fit` columns, chose nothing).** Nearly all of the missing cooling is in 580–760 cm⁻¹; the CO₂ bands the form leaves out (above 1250 cm⁻¹) make 0.05–0.2 K/day. The classes are formed at 100 hPa. Above
5 hPa the lines are much narrower, and wavenumbers that absorb alike at 100 hPa no longer do. Error at the top layer, 580–760 cm⁻¹, K/day:

| column | lines | frozen law | strength exact in each layer | classes sorted anew in each layer |
|---|---|---|---|---|
| 1 bar, top 248 K, 2.4 hPa | 4.80 | −1.44 | −1.59 | **−0.44** |
| 0.3 bar, 280 K throughout, 0.7 hPa | 8.94 | −5.14 | −5.26 | **−1.25** |

So neither more classes nor a better law for pressure and temperature mends it: it is the assumption that strong wavenumbers are strong at every height, which holds below 5 hPa (10.9) and fails above.

**How much it matters** (r = 8; layers above 5 hPa, by the temperature of the top layer):

| top layer | layers | mean error | reference cooling |
|---|---|---|---|
| 140–170 K | 36 | −0.06 | 0.23 |
| 170–200 K | 4 | −0.19 | 0.71 |
| 200–250 K | 12 | −0.99 | 3.23 |
| 250–270 K | 20 | −1.72 | 5.10 |
| above 270 K | 8 | −3.76 | 10.4 |

- Columns above 280 K at the top layer are 6 of 60 and make 58 % of the summed squared error above 50 hPa.
- *By recipe alone, nothing compared:* in `held`, 3 of the 240 columns in 0.3–3 bar are at 280 K or more in the top layer; 5th, 50th and 95th percentile of all 336: 154, 215 and 264 K.
- *Where the model has layers:* L26 at 1 bar (nearly all cases, also the gate Earth) has **one** layer above 5 hPa, at 2.4 hPa; the next is at 7.3 hPa. At 0.3 bar there are three (0.7, 2.2, 4.2 hPa), at 3 bar none. In 24 576 saved
  columns of the gate Earth the top layer has 164–218 K, median 199 K.

**For the owner's decision:** the error is confined to the topmost layer(s) of the model. Three ways, none chosen here: (1) stop the form; (2) accept a stated miss of part 4 above 5 hPa: that **changes
the owner's own rule** ("cooling of the high atmosphere"); (3) one more recipe, in which the classes are formed at low pressure as well: a third choice, and it was not ordered.

### 10.11 Third and last recipe: a table of class strengths (owner's decision of 2026-12-24, entry "(46)", question 243c); written and committed before any of it was computed
**There is no fourth attempt.** A miss ends the recipe changes, whatever nearly passes. The final verdict begins with: **"recipe chosen in three steps after seeing errors on the practice (`fit`) columns".**
Nothing is fitted. `held` and `earth` are not compared with any new form. This departs from the plan's "no tables in pressure and temperature"; the owner knows.

**Sources.** Lacis and Oinas (1991) and Fu and Liou (1992) **could not be opened** (no free copy; publisher and institute refuse). Opened instead: Mlawer et al. (1997, RRTM), which uses and cites the method, and Grossman and Grant
(1993), which describe Lacis and Oinas. Both sort the absorption anew in each homogeneous layer; the class is the same share of the ranked wavenumbers everywhere. Mlawer et al. keep strengths for 59 pressures, equally
spaced in ln p, and interpolate linearly in ln p and T. They also name our second recipe ("a single fixed mapping … for all atmospheric layers"): it has no correlation error, but a wider spread of absorption inside each class.
*Difference:* they take the plain mean over a class; Lacis and Oinas, as cited there, weight by transmission, as our rule does. **Nothing contradicts the recipe.**

**The recipe:**
1. **Two candidates only:** the shares of r = 16 (30 terms) and r = 8 (36 terms), taken unchanged from `tools/lw_strengths2.json`. Order: strongest class first.
2. **Table:** at each grid point the wavenumbers of the interval are ranked by their absorption **at that pressure and temperature**. The class is the same share of the ranking. Its strength κ is the value that reproduces its mean transmission at the path 1/κ (rule 4 of 10.9).
3. **Grid.** Pressure: 10 points equally spaced in ln p, 0.1 hPa to 3000 hPa (factor 3.14, two per decade). Temperature: 150, 184, 218, 252, 286, 320 K.
4. **Between points:** linear in ln p and in T for ln κ. **Outside:** the value at the edge (below 0.1 hPa the width no longer depends on pressure; above 3 bar and outside 150–320 K is outside the stated range).
5. **Spectra:** CO₂ in N₂ (air widths), 0.0005 cm⁻¹, with coupling, pedestal and continuum: the reference's own tables, and the direct computation below their lowest pressure of 0.5 hPa.
6. **Empty classes** cannot occur, since the shares are fixed; a class holds at least one wavenumber. **Opaque and transparent classes** get no special treatment. Absorption has the reference's floor against negative values.
7. Outside 500–850 cm⁻¹: everything as frozen in 10.7.

**Grid accuracy, settled before the gate and not by any flux:** the interpolated strength is compared with the direct one half-way between the points in p, in T and in both. If the largest error exceeds 10 %, the
spacing of the direction that causes it is halved, once.

**Tests before the gate:** values at the grid points equal the direct computation; the error between points; an interval with one gray absorption gives the exact answer; outside the grid the edge value. Then a code review, findings mended;
then the strengths are committed; then the gate of 10.9 is read **once**, every row and number unchanged. The candidate with the fewest terms that meets **all** rows is taken. Pass or miss: stop and report.

**The limitation, named:** the ranking assumes that a wavenumber keeps its rank from layer to layer (correlated absorption). Where lines of different kinds overlap, or widths change much, it does not.
In 10.9 this cost ≤ 0.01 W m⁻² per interval in the forcing at the tropopause (exact ranking with every wavenumber its own class).

**Settled before the gate (2026-12-24):**
- *Grid accuracy, first grid (10 × 6):* largest error half-way between points 28 % in p, 30 % in T, 27 % in both (rms 2.6, 3.7 and 4.8 %). Above 10 % in both directions, so by the rule **both spacings are halved, once: 19 pressures (factor 1.77), 11 temperatures (17 K).** No flux was looked at.
- *Code review (medium):* no error in the strengths; five findings, all in the tests and the call of the gate, all mended: two tests could not fail (tolerance far above the values); the points below 0.5 hPa were not tested;
  the gate would also have run a third candidate that the file does not hold; the comparison with the lines themselves had no limit (now 5 %, set after 1.9 % was seen).
- *Final grid (19 × 11):* rms error between points 0.7–1.4 %; largest 8.6 % with 36 terms, 20 % with 30 terms: 7 of about 12 000 points there are above 10 %, the largest in the weakest class of 580–630 cm⁻¹ near 2 bar. The rule allows one halving, so the grid stays.
- *Tests passed* on the final table: grid points equal the computation (10⁻¹⁵); tables against the lines themselves at most 4.9 % (the same weak class), else 1.4 %; gray interval exact; edges as written.
- Strengths: `tools/lw_strengths3.json`, committed before the gate was read.

### 10.12 The gate, read once: **met by the table with 36 terms** (2026-12-24)
**Recipe chosen in three steps after seeing errors on the practice (`fit`) columns.** The `fit` columns are therefore no blind set for CO₂ any more; `held` and `earth` are: no form with computed strengths was compared with them.

Error = form − line-by-line, CO₂ alone, dry `fit` columns. Forcing in W m⁻² per doubling, cooling in K/day. Bold = outside the limit.

| | limit | 1st: one law, 23 terms | 2nd: equal steps, 30 | 2nd, 36 | 3rd: table, 30 | **3rd: table, 36** |
|---|---|---|---|---|---|---|
| tropopause, mean, all (45) | 0.3 | **+0.55** | −0.10 | −0.08 | −0.17 | −0.15 |
| … 0.3 bar | 0.4 | **+0.85** | +0.02 | +0.03 | −0.09 | −0.09 |
| … 1 bar | 0.4 | **+0.68** | +0.02 | +0.02 | −0.07 | −0.09 |
| … 3 bar | 0.4 | +0.12 | −0.35 | −0.29 | −0.35 | −0.28 |
| … Earth-like (8) | 0.5 | **+1.03** | −0.07 | −0.05 | −0.19 | −0.18 |
| … rms | 0.7 | **0.76** | 0.33 | 0.28 | 0.33 | 0.28 |
| top, mean / rms | 0.3 / 0.7 | +0.17 / 0.52 | −0.11 / 0.31 | −0.10 / 0.26 | −0.13 / 0.30 | −0.11 / 0.25 |
| cooling above 50 hPa, rms, Earth-like (10) | 0.5 | 0.49 | **0.67** | **0.58** | 0.37 | 0.25 |
| … all (60) | 0.5 | **1.06** | **0.96** | **0.88** | **0.504** | 0.37 |
| cooling < 5 hPa, mean, Earth-like | ± 0.5 | not printed | **−1.13** | **−0.98** | **−0.54** | −0.40 |
| … all | ± 0.5 | **−0.96** | **−1.10** | **−0.99** | **−0.56** | −0.42 |
| cooling 5–10, 10–20, 20–50 hPa, largest mean | ± 0.5 | −0.14 | −0.19 | −0.13 | −0.24 | −0.12 |
| *reported:* OLR 400 ppm, mean / rms | – | −0.06 / 0.89 | +0.18 / 0.79 | +0.18 / 0.74 | +0.31 / 0.86 | +0.32 / 0.83 |
| *reported:* down at the ground, mean / rms | – | +0.90 / 2.67 | −1.15 / 2.46 | −0.95 / 2.05 | −1.39 / 2.85 | −1.21 / 2.43 |

The gate of 10.9 did not exist at the first attempt; its numbers are set beside the limits afterwards.

**Taken: 36 terms** (27 classes in 500–850 cm⁻¹: 4, 6, 6, 7, 4; nine intervals outside), `tools/lw_strengths3.json`, variant `r8`. The CO₂ part is frozen. Fitted constants stay 9, all for vapour.

**What it does not show:**
- It is close at two rows: 0.42 of 0.5 for the cooling above 5 hPa, 0.28 of 0.4 at 3 bar. 67 % of the squared cooling error comes from the 6 columns above 280 K at the top.
- The flux to the ground in dry air is 1.2 W m⁻² too small in the mean (rms 2.4). The gate has no row for it; part 1 of the rule judges it.
- Vapour, N₂–N₂ and their overlap with CO₂ are not in it. A pass here is no pass of the owner's rule.

**Cost** (estimate, nothing timed): 36 terms make × 2.0–2.9 of a 78 ms step (today's), × 2.5–4.0 of 49 ms (before 18 December). The look-up should add little: the place in the table is found once per layer for all terms; each class then needs
one interpolation between four values and one exponential, in place of a power and an exponential. The table has 27 × 19 × 11 = 5643 numbers (45 kB). The measurement on a quiet machine is owed.

**How general the table is:**
- It holds for CO₂ as a trace gas in N₂ or air (widths of air), up to the 3200 ppm of the required range, where CO₂'s own broadening is negligible. Gravity, pressure, temperature and amount are free: the table is per molecule.
- Another background gas (H₂, He, much CO₂ or much vapour) changes the line widths: the table must be computed again with that gas's widths (about 20 minutes on one thread, if the widths are published). At 1–10 % CO₂, broadening by CO₂ itself is
  missing; those blocks are judged separately (section 4).
- Nothing in it comes from Earth, from a climate or from a benchmark. The class shares were formed at 100 hPa, 230 K and 400 ppm.

**Next, by the coordinator's word only:** fit round 1 (9 vapour constants, at most 3 rounds, one judging).

### 10.13 The fit of the nine vapour constants: details, round 1, choice of the best round (go of the coordinator, 2026-12-24; written before the tool and before any fit)
**Frozen:** the CO₂ part (10.12), all other computed strengths, the columns, the pass rule. No CO₂ number changes whatever the moist columns show.

**Vapour** (Williams 2026, eqs. 4, 6–8, Table 1; read again from the paper; reference 260 K, 500 hPa, 100 % humidity):
- Lines: κ = κ_i (p/500 hPa) exp[a_w (T − 260 K)]. κ_i of an interval = exp of the Planck-weighted (260 K) mean of ln κ(ν) of his piecewise curve; the curve ends at 2500 cm⁻¹, so the interval 1700–3000 takes its mean to 2500.
- Continuum: κ_cnt (e/e_ref) exp[σ (260 K − T)], κ_cnt1 below 1700 cm⁻¹, κ_cnt2 above. e = vapour pressure, e_ref = saturation at 260 K by the model's formula. Only the part ∝ e, as in the paper: vapour–air continuum is inside the lines' constants.
- Path × 1.66 (he has 1.5). T clamped to 150–320 K. In 500–850 cm⁻¹ all classes of an interval get the same vapour.
- *The ninth constant, a_w,* is mine (he neglects it); it replaces h(T) of section 2, with one constant.

**N₂–N₂:** HITRAN, one strength per interval and temperature (150–320 K, every 10 K) by the rule of 10.2: Planck-weighted mean transmission through one Earth atmosphere (1 bar, 9.81 m s⁻², density at 500 hPa). No fitted constant.
**Left out:** CO₂–CO₂ collisions (below 0.4 % CO₂ negligible), O₂. **CH₄, N₂O:** as 10.2, zero here. **Ozone:** off in both schemes; for addition A the existing key `lw_ozone_band` with the constants of question 26 acts in 980–1080 cm⁻¹
(it splits that interval, so with ozone on there are 37 terms).

| constant | start | bounds |
|---|---|---|
| κ_rot, κ_vr [m² kg⁻¹] | 37, 5 (Williams) | × 0.5 to × 2 |
| l_rot, l_vr1, l_vr2 [cm⁻¹] | 56, 37, 52 (Williams) | × 0.5 to × 2 |
| κ_cnt1, κ_cnt2 [m² kg⁻¹] | 0.004, 0.0002 (Williams) | × 0.5 to × 2 |
| σ [K⁻¹] | 0.02 (Williams, after Mlawer et al. 1997) | 0.01 to 0.04 |
| a_w [K⁻¹] | 0 (Williams neglects it) | −0.02 to 0.04 |

A constant at a bound is a finding and is reported.

**Round 1, weights** (section 4, unchanged; what was left open is settled here):
- Residual ÷ 2 (OLR), ÷ 4 (down at the ground) W m⁻²; ÷ 0.4 W m⁻² per doubling (100 → 400 and 400 → 1600 ppm, top and tropopause); ÷ 0.4 K/day (layers above 50 hPa) and ÷ 0.3 K/day (below, weighted by mass).
- CO₂ 0, 100, 400, 1600 ppm. **10 000 ppm is not in the fit** (outside the required range, and the table lacks CO₂'s own broadening); its errors are printed.
- Cost = sum over the groups *between* (21 columns) and *moist* (23) and the six quantities of the mean squared weighted residual; each of the 12 counts the same. The dry group does not depend on the nine constants; its errors are printed.
- Bounded least squares from the start values and from 8 random starts inside the bounds (seed 20261226); the lowest cost is the round's result. Starts that end elsewhere are reported.

**Rounds 2 and 3** may change weights and bounds only (both written and committed first), not the form.

**Which round is best** (one measure for all rounds, whatever their weights). The rows of parts 1 to 4 that `fit` columns can show, at the rule's own limits, each as ratio |value| ÷ limit:
1. between: rms OLR ÷ 4, down ÷ 6 (0, 400, 1600 ppm);
2. moist, 400 ppm: rms OLR and rms down ÷ (today's rms + 0.2), each scheme against its own reference (10.5);
3. forcing 400 → 1600 ppm, moist and between, top and tropopause: mean ÷ 1.0 and rms ÷ 1.4 (for the quadrupling);
4. moist and between, 400 ppm, above 50 hPa: rms ÷ 0.5; mean of each height group ÷ 0.5.
**Best = fewest ratios above 1; if equal, the smallest root mean square of the ratios.**

**When I stop early:** after a round in which all ratios are ≤ 0.8; or after a round 2 that cures no missed row and lowers the root mean square of the ratios by less than 5 %.
In every case I stop after the last round and report, with the constants committed, before any judging.

**After each round, as information only:** the rows of the CO₂ gate (10.9) in the moist and in the between `fit` columns.


**Review of the two tools (medium) before round 1:** seven findings, all mended, none of them in the form or in the numbers of the CO₂ gate.
- Judging tool: (1) the "more than a third cannot be judged" rule of 10.3 was missing; it now counts columns per owner's part. (2) Part 2 used one reference error (1.5 W m⁻²) for both fluxes and could have called a miss "cannot be judged"; every row now takes the error of table 9.2 for its own columns, and a value outside its limit is marked even where it cannot be judged. (3) The exact tests were not run by `judge`; now they are, and a failure fails the verdict. (4, 5) The self-test could not notice a mixed-up reference; now each variant has its own offset, and 21 made-up errors must each hit exactly the parts they belong to. (7) The blocks with 1, 3, 10 % CO₂ now show rms and groups too.
- Fit tool: (6) the recovery test cannot find a wrong formula, because it uses the same one twice; one layer's optical depth and all residuals are now compared with values worked out separately. They agree.

### 10.14 Vapour fit: rounds 1 to 3 (looked at on `fit` columns only)
**Round 1** (`tools/lw_fewband_round1.json`). All 9 starts end in the same minimum, cost 170.7 → 76.6. At a bound: κ_rot (74, upper), l_vr2 (104, upper), κ_cnt2 (0.0004, upper); σ 0.0395 and κ_cnt1 0.0077 are close to theirs.
Score: **6 of 22 rows above 1**, rms of the ratios 2.26. Missed: between, down at the ground 6.70 of 6; between, cooling above 50 hPa rms 0.71 of 0.5 and 0–5 hPa mean −0.95; moist, rms 3.02, 0–5 hPa −3.96, 5–10 hPa −0.65.
Met with room: moist OLR 4.60 (limit 8.97), moist down 8.01 (10.81), all CO₂ warming rows (ratios ≤ 0.41).

**Finding: the cooling miss above 50 hPa comes from the form of the vapour, not from its constants and not from CO₂.** It is as large with CO₂ taken out (2.9 of 3.0 K/day).
Each interval has *one* vapour strength, proportional to pressure. In thin air the centres of strong lines carry the emission, and they do not weaken with pressure.
`tools/lw_vapour_high.py` (no fit): factor by which both line strengths would have to grow to give the reference's cooling, median: 3.4 at 50–150 hPa, 9.5 at 20–50, 19 at 10–20, 45 at 5–10, 76 at 2–5, 90 above 2 hPa. No set of nine constants can do that.

**Round 2, settled before it runs.** This one quantity makes 56 of the 77 points of the cost and drives constants to their bounds for a gain that cannot be reached.
Only change: moist cooling above 50 hPa counts 0.02 (so about 1 point, like the other groups). It stays in the score with its full limit. Bounds as in round 1.
**Round 3, only if round 2 does not stop it:** as round 2, with the bounds of the constants that sit at a bound opened from × 2 to × 4 (or × 0.5 to × 0.25; σ and a_w stay). To be written here before it runs.

**Round 2** (`tools/lw_fewband_round2.json`). One minimum again, cost 76.3 → 15.6. At a bound: κ_rot 74, κ_vr 10, l_vr2 104, κ_cnt2 0.0004 (all upper).
Score: **5 of 22 above 1**, rms 2.55 (the unreachable rows are a little worse). Cured: between, down 5.23 of 6. Moist OLR 2.77 (today 8.77), moist down 5.34 (today 10.61). Still missed: the five cooling rows (moist rms 3.41, 0–5 hPa −4.51, 5–10 hPa −0.94; between rms 0.73, 0–5 hPa −0.95).
It cured a row, so the stopping rule does not apply.
**Round 3, settled before it runs:** as announced; upper bounds κ_rot 148, κ_vr 20, l_vr2 208, κ_cnt2 0.0008; the rest as round 2.

**Round 3** (`tools/lw_fewband_round3.json`). Cost 76.3 → 13.98. Two minima lie close together: l_vr2 208 (13.98, taken) and l_vr2 84 (14.07); the other constants hardly differ. At a bound even at × 4: κ_rot 148, l_vr2 208, κ_cnt2 0.0008; σ 0.0399 almost.
**Three rounds are done; round 3 is the best by the measure of 10.13.**

| `fit` columns | limit | round 1 | round 2 | round 3 |
|---|---|---|---|---|
| rows above 1, of 22 | | 6 | 5 | **4** |
| rms of the ratios | | 2.26 | 2.55 | 2.28 |
| between: OLR / down rms [W m⁻²] | 4 / 6 | 2.30 / **6.70** | 2.36 / 5.23 | 2.07 / 4.87 |
| moist: OLR / down rms (today 8.77 / 10.61) | 8.97 / 10.81 | 4.60 / 8.01 | 2.77 / 5.34 | 2.15 / 4.99 |
| moist, 400 → 1600 ppm, tropopause mean / rms | 1.0 / 1.4 | 0.23 / 0.54 | 0.41 / 0.63 | 0.48 / 0.69 |
| moist, above 50 hPa: rms; 0–5; 5–10 hPa mean [K/day] | 0.5 | **3.02; −3.96; −0.65** | **3.41; −4.51; −0.94** | **3.12; −4.01**; −0.48 |
| between, above 50 hPa: rms; 0–5 hPa mean | 0.5 | **0.71; −0.95** | **0.73; −0.95** | **0.72; −0.95** |

Constants of round 3: κ_rot 148, κ_vr 8.113, l_rot 51.11, l_vr1 36.07, l_vr2 208, κ_cnt1 0.006277, κ_cnt2 0.0008, σ 0.03985, a_w 0.01774.
They are effective values of a coarse form, not measured properties of vapour: κ_rot is 4 × Williams' value.

**CO₂ gate rows, information** (per doubling, tropopause mean / rms, after rounds 1, 2, 3): dry with N₂–N₂ −0.14 / 0.26 each time; between −0.07, −0.06, −0.05; moist +0.12 / 0.27, +0.20 / 0.31, +0.24 / 0.34. No CO₂ number was changed.

**The whole judging tool on the 40 `fit` columns with all variants** (columns the form was fitted to; not the judging; `out/lwfix/newfit3.txt`): parts 1, 2, 3 met *on these 40 columns (10 of them dry), see the correction below*, **part 4 missed** (rms 2.31, 0–5 hPa −2.27 K/day, ratio 0.54 of 0.7).
Additions met, except E: 1600 → 3200 ppm in moist tropical air +1.21 (top) and +1.23 (tropopause) of 0.7. Exact tests met with these constants. Moist limit within 1.2 of 3 W m⁻² per 5 K. Today's scheme on the same columns misses all four parts.

> **CORRECTION, 2026-12-24, about 21:20:** "part 1 met" was too strong. It rested on 10 dry columns. On all 60 dry `fit` columns one row of part 1 is **missed**: the largest error of the flux to the ground is **+30.9 W m⁻², limit 12**.
> It is one column (no. 73: dry, 3 bar, 320 K throughout, 1600 ppm CO₂; at 400 ppm +4.1). The next largest error in dry columns is 8.0. The other rows of part 1 are met on the 60 columns (one cannot be judged).
> Cause: 850–1250 cm⁻¹ has one CO₂ strength per interval (+35 W m⁻² there, −4 elsewhere), the limit named in 10.9. Vapour has no part in it; no round of the fit could change it. Today's scheme is off by 104 W m⁻² in that column.
> I had printed only the 400 ppm mean and rms of the 60 columns (−0.60 / 2.00) after each round, not this row. **So whether part 1 passes in the judging is open.** (*This count overlooked gravity; see "A limit named before the judging" in 10.18: three columns.*) From the inputs of `held` alone: no dry column above 310 K at 2–3 bar; one at 305 K and 2.1 bar; one above 310 K at 1–2 bar.

**Where the cooling miss sits** (all 104 `fit` columns, by largest vapour above 50 hPa; rms, new / today, K/day):

| mg/kg | none | < 3 | 3–8 | 8–30 | 30–120 | > 120 |
|---|---|---|---|---|---|---|
| `fit` | 0.38 / 2.37 | 0.17 / 0.69 | 0.51 / 1.43 | 1.00 / 2.26 | 1.28 / 2.21 | 4.74 / 8.64 |
| columns in part 4 of the judging | | `held` + `earth`: 351 (with "none") | 18 | 12 | 10 | 9 |

The last line was counted from the columns' vapour alone; no scheme was compared with them.
**Expectation, written before the judging:** weighting the squares by these numbers gives an rms of about 0.8 K/day against 0.5: **part 4 of the owner's rule will probably be missed**, by the 9 to 31 columns with a very wet high atmosphere. Without the 9 wettest it would be about 0.5. All 160 Earth columns have at most 2 mg/kg.

**Cannot be judged, needs a ruling before the judging:** "dry, down, mean" (limit 3) always, because the reference's own error is 5 W m⁻²; two narrow vapour bins of part 2 likewise (3–5 and 5–10 kg m⁻²; in the first the value 5.5 is outside its limit 2.0, two columns). All these columns are also in rows that can be judged, so no part becomes "not judged".

### 10.15 Freeze before the one judging — **NOT USED, kept as a record** (2026-12-24; written before `held` and `earth` were compared with the form)
> **Withdrawn the same evening.** The owner decided question 243d in person, 20:55: "Tell the orchestrator to improve the vapour first." So path B, 10.18. `held` and `earth` were never opened for this freeze (345a810).
> **What carries over to the new freeze:** the rule, the vapour groups, the handling of missing columns, the four hardenings of the ladder step and the ruling on the additions (below).

**Question 243d was decided: path A.** The form is judged as it stands: strengths variant `r8`, 36 terms, vapour constants of round 3. (Coordinator, on the advisor's answer; the owner wrote this evening:
"Please ask all your questions to Fable session and take the answers as if they are mine".) A strength for the vapour's line centres may come later, as a repair of its own with its own rule and newly drawn columns.

**What is frozen:** `tools/lw_judge_freeze_not_used.json` (then `lw_judge_freeze.json`) holds the sha256 of every file the judging reads: constants, strengths, tools, columns and reference columns. The tool compares them before it starts. Commit and the main sums: table at the end of this section.
**Nothing in the rule changes:** limits, rows, columns and "cannot be judged" (10.3) as written. *"Dry, down, mean"* (limit 3 W m⁻², error of the reference 5) is not judged and is named with its value; the rms rows of the same columns are judged.

**Part 4 is printed for all columns and by vapour group** (largest vapour of the column above 50 hPa: up to 8, 8 to 120, above 120 mg/kg; 209, 22 and 9 of the 240 `held` columns in range, and all 160 `earth` columns in the first).
The verdict rests on the rule as written, over all columns. The groups explain it. Today's scheme stands beside each of them, for scale only.

**What follows, fixed now by the coordinator** (the tool prints it):
| result | ladder step 2 |
|---|---|
| parts 1–3 met, part 4 missed, and every row of part 4 met in the group up to 8 mg/kg | allowed, as "not passed: part 4 missed in wet high air", off by default, provided the exact tests and SPEC.md P3 limits that need the Rust key are met too |
| part 4 missed in the group up to 8 mg/kg too, or any of parts 1–3 missed, or an exact test missed | no step; back to the owner |
| rows without numbers, or part 4 missed over all columns but in no single group | no step; back to the coordinator |

*Added by the worker, **confirmed by the coordinator on 2026-12-24:*** the clause "provided … Rust key", the third line, the exact test in the second line, and item 6 below. They only make a step harder.
> **CORRECTION, 2026-12-24, about 21:20:** the expectation that parts 1 to 3 pass (used when this section was written) rested on 10 dry columns; one row of part 1 is missed on all 60 (10.14). The table above stays as it is.

This amends the sentence of section 4 "the key … does not go into an Earth run" for the first line only. "Missed in a group" means: any of the rows of part 4 (rms, four means, their ratios), with the same limits, on that group.
**Additions (ruling of the coordinator, 2026-12-24):** any addition missed is named in the verdict's first block but does not block ladder step 2: that year runs at one fixed CO₂ amount and in today's range, so a miss at 1600 to 3200 ppm says nothing about it.
For everything else (offering the option, the SPEC.md text) section 4 stays: "owner's parts passed, additions not", owner and coordinator decide.
*Exception:* a miss of A, A′ or D on the `earth` columns goes to the coordinator before the step. A′ and the moist row of D were pooled over `held` and `earth`; both get a row for `earth` alone, which counts only for this exception (`earth` has no dry columns). A row without a number counts here like a miss.
**One is expected to be missed: E, 1600 → 3200 ppm in moist tropical air** (+1.2 of 0.7 on the practice columns).

**Failed or missing columns: none is left out silently.**
1. *Before any scheme is computed* the tool counts: every column of `held`, `earth` and `limit` must have its file, every ordered variant in it, the right shape and only finite numbers. One fault stops it with a list ("NOT STARTED"). The one judging is then not used up.
2. *After that* no row filters on missing numbers any more (two places did: the gases one by one, and the sign test of E). A missing number makes its whole row "missing", the row is named, and the verdict cannot be a pass nor allow a step.
3. *NaN from the form itself* in the judged range is a miss (exact test), with the columns named; outside 0.3–3 bar it only keeps that block out.
   Today's scheme and RRTMG are run once on the judged columns before the start, only to see that their numbers are finite.
4. *Left out by the rule itself, and counted in the output:* columns outside 0.3–3 bar (blocks only), without a tropopause (tropopause rows only), with fewer than 3 layers above 50 hPa (part 4 only), dry of one temperature (OLR of part 1 only). `held` columns with little vapour ("between") have rows in part 1's addition and in part 4, none of their own in part 3 (section 4).
5. The verdict goes to `out/lwfix/verdict.txt`, which must not exist yet; a second run is refused. If the run breaks off, no number is shown, the cause is written there, and a new start needs the coordinator's word.
6. *A part of the rule without any row, or with more than a third of its columns not judged, allows neither a pass nor a step.*

**Checks of the tool:** three reviews (medium) of all changes since the first one: 10, 7 and 1 findings, all mended. The worst: a failed exact test without a message would have been printed as "met"; a missing number of *today's* scheme would have counted as a miss of the new one;
a part judged for less than two thirds could have allowed the ladder step; a crash or a full disk could have used up the one run. The mend of the last finding (six lines, as the review proposed) was not reviewed again.
Run so far (the machine is timing something else): the short self-test, seconds. **Owed before the judging, when the timing is over: the full self-test (22 made-up errors) and a rehearsal of the whole `judge` on practice columns** (`tools/lw_judge_rehearsal.py`), about a minute or two together. If either finds a fault, the tool is mended, the freeze renewed and that is disclosed.

**Frozen at commit `8cd80e11e09a`** (all 27 sums: `tools/lw_judge_freeze_not_used.json`)

| what | file | sha256 |
|---|---|---|
| strengths (variant `r8`, 36 terms) | `tools/lw_strengths3.json` | `2a2f0752f24fc260e460e9a1abe4d93f1a4cb3761fc41a31c40671bf4425c94d` |
| vapour constants, round 3 | `tools/lw_fewband_round3.json` | `89ee80313ec5e3ee7aac320c82d5fd5ac5fb912cb47cb6d38ed01cd15a8ff92c` |
| judging tool | `tools/lw_judge.py` | `2566b0176a238f7975fedc334aedf312d0802ac590d095b498363a3dcfc83437` |
| solver | `tools/lw_fewband.py` | `6c7d682124a0c011af7a0786e97e1aff04afd8357255c7f8964ccd6c167e04c9` |
| `held` columns | `out/lwfix/columns/held.npz` | `35bab80ec2a17c72a6623eb39f2009f02759f143ee4bab60ba0fb4ed90abff91` |
| `earth` columns | `out/lwfix/columns/earth.npz` | `1f7bb11525c488b170244aeba77d76738dafb49d75a42531399d8b47f54339ef` |
| `held` reference, 336 files | `out/lwfix/ref/held` | `8bef3ad87ddfae12b78e73bf515a3c51a1c997c30f1a0218785f16a964151407` |
| `earth` reference, 160 files | `out/lwfix/ref/earth` | `d3f32be5be0631f9f1319e08c4cba5f73b080941393a9a137d96cbc0b21a6a4a` |

The column sets are the ones committed before the fit: the sums of section 3 (made from the rounded numbers, not from the file) were computed again and agree. A folder's sum is that of its files' names and sums. For the sums the reference files were read as bytes only.

### 10.16 Verdict of the one judging (2026-12-24, 21:38, on the owner's go in person: "Yes, open the unseen cases and run the final judgment.")
Run once, exactly as frozen at d84c017 (10.20). The tool's opening text, unchanged; **all 636 lines unchanged in `docs/plans/lw-dry-repair-verdict.txt`** (sha256 `4de667b689264a2da223c5964bd2dc790ccf1784ec2e876e6375b96b23ad6093`):
```text
The form was changed FOUR times after errors were seen on the practice columns: three times for CO2 (a fourth class; classes in equal steps; tabulated strengths) and once for vapour (a class for its strongest lines).
The nine vapour constants were fitted in FIVE rounds on the same columns, three before and two after the last change; round 5 is judged (42 terms).
The gate on the practice columns (plan, 10.18) was MISSED in 8 of 139 rows, all in part 4: too little cooling at pressures below 10 hPa where the air there holds more than 8 mg/kg of vapour.
Already missed on the practice columns and not counted in that gate: 'dry, down, largest', +30.9 of 12 W m-2, through column 73 (3 bar, 320 K, 1600 ppm: hot dry air with much CO2). Here the row counts as written.
Expected beforehand: part 4 missed; part 1 open (held columns 30, 37, 43 lie in that hot corner; part 1 is printed with and without them, the verdict rests on all); parts 2 and 3 met; addition E missed.
Anything but 'parts 1 to 3 met and part 4 missed only above 8 mg/kg' goes back to the owner in person.
FAILED: owner's part(s) missed: 2
WHAT FOLLOWS (fixed before): NO STEP: part(s) 2 missed; back to the owner

  MISS: 2 moist air no worse than today [owner] | earth down rms (today 2.50 + 0.2): +4.628, limit 2.703
  MISS: 2 moist air no worse than today [owner] | earth down mean, vapour 3-5 (|today| 2.98 + 1): +5.206, limit 3.978
  MISS: 2 moist air no worse than today [owner] | earth down mean, vapour 5-10 (|today| 1.30 + 1): +3.628, limit 2.300
  MISS: 2 moist air no worse than today [owner] | earth down mean, vapour 40- (|today| 1.08 + 1): +7.692, limit 2.083
  cannot be judged (error of the reference 5.00): 1 dry air [owner] | dry down mean, CO2 0/400/1600: -0.704, limit 3.000
  cannot be judged (error of the reference 1.50): 2 moist air no worse than today [owner] | earth down mean, vapour 10-20 (|today| 0.28 + 1): +1.161, limit 1.280
  exact tests of the form (Python): met
  not run here, need the Rust key: exact tests in the model, offline tests 2, 4, 5 and the 8 W m-2 of SPEC.md P3 (part 2) still open; addition H
  above 1.1 bar the reference's CO2 error is an estimate scaled from 1 bar; no independent code checks it (plan, 10.6)

Columns (all complete, none left out for a missing number):
  held: 336 columns, 8774 ordered variants; judged (0.3-3 bar) 240: dry 111, between 53, moist 76; the other 96 only in the blocks outside the range; left out by the rule itself: 20 without a tropopause (its rows only), 0 with fewer than 3 layers above 50 hPa (part 4 only), 20 dry of one temperature (OLR of part 1 only); part 4 by vapour: 209 up to 8, 22 8 to 120, 9 above 120 mg/kg
  earth: 160 columns, 3858 ordered variants; judged (0.3-3 bar) 160: dry 0, between 70, moist 90; the other 0 only in the blocks outside the range; left out by the rule itself: 0 without a tropopause (its rows only), 0 with fewer than 3 layers above 50 hPa (part 4 only), 0 dry of one temperature (OLR of part 1 only); part 4 by vapour: 160 up to 8, 0 8 to 120, 0 above 120 mg/kg
  limit: 10 columns, 20 ordered variants
```
**Verdict: FAILED, owner's part 2 missed. What follows, fixed before: no step; back to the owner in person.** Parts 1, 3 and 4 are met, and all additions.

| owner's part | row nearest to or beyond its limit | value | limit | solver's own error | today's scheme | met |
|---|---|---|---|---|---|---|
| 1 dry air | OLR, largest (91 columns) | 4.26 W m⁻² | 8 | 0.77 | not printed | **yes** |
| 2 moist air no worse than today | `earth`, flux to the ground, vapour above 40 kg m⁻² (20 columns) | **+7.69** | 2.08 | −1.67 | 1.08 | **NO** |
| 3 CO₂ warming, top and tropopause | moist `held`, 400 → 1600, top, rms (76) | 0.48 | 1.40 | 0.15 | not printed | **yes** |
| 4 cooling above 50 hPa | rms (400) | 0.475 K/day | 0.5 | – | 2.23 | **yes** |

**The four missed rows, all in part 2, all the flux to the ground on the `earth` columns** (all of these have at most 8 mg/kg of vapour above 50 hPa):

| row | columns | value, W m⁻² | limit | today |
|---|---|---|---|---|
| rms, all moist `earth` columns | 90 | +4.63 | 2.70 | 2.50 |
| mean, vapour 3–5 kg m⁻² | 10 | +5.21 | 3.98 | 2.98 |
| mean, vapour 5–10 kg m⁻² | 20 | +3.63 | 2.30 | 1.30 |
| mean, vapour above 40 kg m⁻² | 20 | +7.69 | 2.08 | 1.08 |

The sign says: too much heat radiation to the ground. The other rows of part 2 are met, among them OLR on `earth` 1.30 (today 5.28) and on `held` 1.78 (11.32), and the flux to the ground on `held` 5.66 (10.30).

| part 4, K/day | all | up to 8 mg/kg | 8 to 120 | above 120 |
|---|---|---|---|---|
| columns `held` + `earth` | 400 | 369 | 22 | 9 |
| rms (limit 0.5), new / today | 0.475 / 2.23 | 0.31 / 1.77 | **0.92** / 2.26 | **1.63** / 7.58 |
| mean 0–5 hPa (± 0.5) | −0.42 | −0.29 | **−1.47** | **−1.90** |
| mean 5–10 | −0.29 | −0.25 | **−0.69** | **−1.02** |
| mean 10–20 | −0.21 | −0.22 | −0.33 | +0.09 |
| mean 20–50 | −0.10 | −0.10 | −0.07 | −0.18 |
| ratio 0–5 / 5–10 / 10–20 / 20–50 (0.7–1.4) | 0.79 / 0.86 / 0.91 / 0.94 | 0.83 / 0.87 / 0.91 / 0.93 | **0.67** / 0.73 / 0.85 / 0.95 | **0.69** / 0.85 / 1.01 / 0.98 |
| rms against the true reference (reported) | 0.498 | 0.28 | **0.88** | **2.00** |

Bold = outside the limit. The verdict of part 4 rests on "all". Against the true reference (reported only) the mean of 0–5 hPa would be missed: −0.54 of 0.5.

- **Expected beforehand against found:** part 4 missed → **met**, narrowly. Part 1 open → met. **Part 2 met → MISSED.** Part 3 met → met. Addition E missed → met (+0.54 and +0.45 of 0.7). Parts 2 and 4 and E came out opposite to what I expected; only part 3 was as expected.
  *Read from the rows, no new computing:* the new form's error of the flux to the ground was as large on the practice columns (rms 5.63) as on `earth` (4.63). The limit there was 10.8, because today's scheme is bad on them; on `earth` today's scheme has 2.50. The practice columns could not show this miss.
- **Part 1 with and without columns 30, 37, 43** (the verdict rests on all): "dry, down, largest" 6.3 of 12 with all, 6.3 without, 5.6 for the three alone. Dry OLR rms 1.00, 0.89, 2.74 (limit 3). For the three alone one row is outside: OLR mean +2.22 of 2. Part 1 is met either way.
- **Not judged, with values:** dry, down, mean −0.70 (limit 3, reference error 5); `earth`, down, mean, vapour 10–20 kg m⁻² +1.16 (limit 1.28, reference error 1.5).
- **Part 3 three ways:** all, up to 1.1 bar, and above 1.1 bar: every row met. Above 1.1 bar the reference rests on an estimate; no independent code checks it.
- **Additions, all met:** between (OLR 0.98 of 4, down 4.77 of 6), A, A′, D, E, F. On `earth` alone: every row of A met, A′ 0.000, D 0.250 of 0.362.
- **Blocks outside the range (reported):** 3–10 bar misses parts 1 and 3; 0.1–0.3 bar misses part 4; from 1 % CO₂ on, rows of parts 1, 3 and 4 are missed.
- **Not run in this judging:** the exact tests in the model, offline tests 2, 4, 5 and the 8 W m⁻² of SPEC.md P3, addition H. They need the Rust key.
- *In plain words:* the new heat formula passed three of the four parts of the exam. It cools the high air properly now, which the old one does not. But over moist ground on Earth it sends about 4 to 8 W/m² too much heat down, and there the old one is better. The rule said "no worse than today", so it has not passed. Nothing goes further until the owner decides.

### 10.17 Draft for SPEC.md §9.4.1 (not entered; goes to the coordinator with the verdict)
The default line stays word for word. *Brought to the form of round 5 on 2026-12-24.* The option's text:
> - Longwave option `[radiation] lw_form = "few_band"` (default `"semigray"`, unchanged; **switched off**): 14 wavenumber intervals with 42 absorption terms, after Williams (2026).
>   27 terms sit in the five intervals of the 15 µm band (500–850 cm⁻¹); their CO₂ strengths come from a table by pressure and temperature, computed from line-by-line spectra. Vapour has one strength per
>   interval, with nine constants fitted to line-by-line columns, and in six intervals a second, tabulated one for its strongest lines, computed like those of CO₂. Vapour, CO₂, N₂–N₂, and CH₄ and N₂O if given, each absorb only where they absorb; no constant without a named gas.
>   Rule and verdict: `docs/plans/lw-dry-repair.md`, sections 4 and 10. *[One line with the verdict.]*
>   **Stated limits:** fitted to the vapour description MT_CKD 4.3, a dated choice; no oxygen absorption (and no halocarbons); CO₂ warming tested up to 3 bar against our own reference only;
>   above about 1.1 bar no independent check exists; *[if part 4 is missed: too little cooling above 10 hPa where the air there holds more than 8 mg/kg of vapour]*; too much heat to the ground in hot dry air (above 300 K) with more than 25 kg m⁻² of CO₂ above it; cost per step: *[to be entered once measured on a quiet machine]*.

### 10.18 One more class for the strongest vapour lines (path B; owner's decision of 2026-12-24, 20:55, question 243d); written and committed before anything of it is computed
**This is the fourth change of form after errors were seen on the practice columns** (`fit`), and the last. The four: (1) a fourth class in 630–700 cm⁻¹ (10.8); (2) classes in equal steps (10.9); (3) tabulated strengths (10.11); (4) this one.
Frame, as told to the owner: one computed class per interval, only in intervals without CO₂ classes, at most 44 terms; a gate on practice columns; at most two fit rounds; a missed gate means path A; then one judging on the coordinator's word.
`held` and `earth` stay unopened. No default, criterion, SPEC.md or `docs/tuning.md` change. The CO₂ table stays frozen.

**Which intervals.** Nine lie outside the CO₂ classes; 36 + 9 = 45 would be over the 44. Taken are the **six that hold no CO₂ strength at all: 10–200, 200–350, 350–500, 1250–1450, 1450–1700, 1700–3000 cm⁻¹**: 36 + 6 = **42 terms**.
Reason: they are the vapour's own bands (rotation, and vibration at 6.3 µm). The three left out, 850–1250 cm⁻¹, are the window: one weak CO₂ strength each, and ozone splits one of them; an extra vapour class there would need an assumption on how it overlaps with those gases.
The vapour lines inside the CO₂ band (500–850) keep one strength; what they miss stays missed.

**The class.** The share s of the interval's wavenumbers with the strongest vapour absorption. Rule as for CO₂ (10.11):
1. At each grid point the spectrum is ranked **at that pressure and temperature**; the class is always the same share of the ranking. Its strength reproduces its mean transmission at the path 1/κ.
2. Grid as for CO₂: 19 pressures (0.1–3000 hPa) × 11 temperatures (150–320 K); between points linear in ln p and T for ln κ; outside, the edge value.
3. Spectra: the reference's own vapour lines at their own grid (0.0025 cm⁻¹), widths of air; below 0.5 hPa the direct computation. Vapour's own broadening is left out: it matters only where vapour is several % of the air.
4. The class absorbs by the table, plus the vapour continuum and N₂–N₂ like the rest of its interval. **The rest (share 1 − s) keeps the line curve of Williams with the fitted constants, unchanged in form.**

**How the share is chosen, before its effect on any column is seen.** From spectra alone: no flux, no practice column, no temperature profile.
- Air of 230 K (the sorting state of 10.9), 9.81 m s⁻², vapour the same at all heights: **3, 30 and 300 mg/kg**, one for each vapour group.
- For each interval: transmission from each level to space at 0.5, 1, 2, 5, 10, 20 and 50 hPa, line by line and with two classes (the strong one, and the rest with its own ranked strength).
- What cools a layer to space is the *step* of this transmission across it. J(s) = sum over the 7 layers and the 3 amounts of (step with two classes − step line by line)².
- Shares tried: 0.2, 0.5, 1, 2, 5, 10, 20 %. **The smallest J is taken, interval by interval;** at equal J (to 1 %) the smaller share. If the end of the list wins, that is reported and kept. J is printed for all shares.
- In the form the rest is fitted, not computed; so the chosen share is best for the spectrum, not proven best for the form. It is not changed afterwards.

**What stays fitted:** the nine vapour constants of 10.13, on `fit` only. Nothing in the new class is fitted.
- **Round 4.** Start: round 3's constants, Williams' values and 8 random starts (seed 20261227). Bounds as in round 3. Weights as in round 1, with one change: cooling above 50 hPa counts by the three **vapour groups** instead of *between* and *moist*, each group like one of the other groups (13 mean squares instead of 12). The factor 0.02 of rounds 2 and 3 is gone, since the quantity can now be reached at least in part.
- **Round 5, only if round 4 misses the gate.** One mechanical change: each group × quantity with a missed gate row counts 4 times. Nothing else, no other bounds.
  (Part 4 by group → cooling above 50 hPa of that group, a miss over all columns → all three groups; part 1's *between* and part 2 → OLR or down of that group; part 3 → the forcing at that level of both groups.) If only dry or CO₂ rows are missed, no weight can help: no round 5.

**The gate. Practice columns only; every row must be met.**

| rows | limit | columns | present form (round 3), known already |
|---|---|---|---|
| **G1** part 4, for all columns and for each vapour group: rms | 0.5 K/day | 104: 82 up to 8 mg/kg, 17 from 8 to 120, 5 above | all 40 with variants **2.31**; by finer groups: none 0.38, < 3 0.17, 3–8 0.51; 8–30 **1.00**, 30–120 **1.28**; > 120 **4.74** |
| … mean of 0–5, 5–10, 10–20, 20–50 hPa | ± 0.5 K/day | same | 0–5 hPa: none −0.44, < 3 −0.16, 3–8 **−0.94**, 8–30 **−1.57**, 30–120 **−1.89**, > 120 **−6.19**; all 40: **−2.27**, −0.39, −0.23, −0.14 |
| … ratio to the reference, where its mean is above 0.5 | 0.7–1.4 | same | all 40: **0.54**, 0.89, 0.94, 0.96 |
| **G2** CO₂ gate of 10.9, all 18 rows | as in 10.9 | 60 dry, CO₂ alone | met (10.12); cannot change, the CO₂ table is the same file content; computed again all the same |
| **G3** part 1, dry: OLR and down, all rows of section 4 | as there | 60 dry; 10 with all variants | all others met; "down, mean" cannot be judged |
| … **of these, missed by the present form:** dry, down, **largest** | 12 W m⁻² | 60 | **+30.9** (one column, no vapour in it; see "Tried on the present form") |
| … part 1, *between*: OLR / down rms | 4 / 6 W m⁻² | 21 | 2.07 / 4.87 |
| … part 2, moist: OLR / down rms | 8.97 / 10.81 W m⁻² | 23 | 2.15 / 4.99 |
| … part 2, + 1 K; vapour bins | 0.455 W m⁻² K⁻¹; today + 1 | 23 | 0.146; met, two bins cannot be judged |
| … part 3, 400 → 800 / → 1600 ppm, top and tropopause: mean, rms | 0.5 and 0.7 / 1.0 and 1.4 | 40 with all variants | largest: → 800 +0.10 and 0.20; → 1600 +0.28 and 0.56 |
| … part 3 on *moist* and *between* apart, → 1600 ppm: mean, rms | 1.0, 1.4 | 23, 21 | moist +0.54, 0.73; between −0.13, 0.21 |
| **G4** exact tests of the form | hold | – | met |

- The exact numbers of the present form for these three groups are in the table below; the ones above are the older, finer groups.
- **Printed, not part of the gate** (they are outside the frame): the additions (E misses 1600 → 3200 ppm today, +1.21 and +1.23 of 0.7), the rows *moist* and *between* of part 4, part 4 against the true reference, 1 % CO₂. An addition met today and missed then is named in the report.

**Tried on the present form (round 3), 2026-12-24, before anything of the new class was computed** (`out/lwfix/gate_round3.txt`, `tools/lw_fewband_round3.gate.json`: every row with its value, limit and number of columns).
**17 of 121 rows missed, 4 cannot be judged.** Bold = missed; in brackets the number of columns.

| part 4, K/day | all | up to 8 mg/kg | 8 to 120 | above 120 |
|---|---|---|---|---|
| rms | **+1.51** (104) | +0.36 (82) | **+1.12** (17) | **+4.74** (5) |
| 0-5 hPa mean | **−1.29** (69) | −0.40 (49) | **−1.70** (15) | **−6.19** (5) |
| 0-5 hPa ratio to the reference | **+0.67** (69) | +0.85 (49) | **+0.62** (15) | **+0.45** (5) |
| 5-10 hPa mean | −0.27 (104) | −0.17 (82) | **−0.98** (17) | **+0.50** (5) |
| 5-10 hPa ratio to the reference | +0.89 (104) | +0.91 (82) | **+0.64** (17) | +1.04 (5) |
| 10-20 hPa mean | −0.20 (69) | −0.08 (49) | **−0.84** (15) | +0.27 (5) |
| 10-20 hPa ratio to the reference | +0.92 (69) | +0.94 (49) | **+0.63** (15) | +1.03 (5) |
| 20-50 hPa mean | −0.10 (104) | −0.03 (82) | **−0.56** (17) | +0.17 (5) |
| 20-50 hPa ratio to the reference | +0.94 (104) | +0.96 (82) | **+0.63** (17) | +1.02 (5) |

Outside part 4 **one row is missed: "dry, down, largest", +30.9 of 12 W m⁻², 60 columns** (one column, 10.14). All 18 rows of the CO₂ gate, all of parts 2 and 3 that can be judged, and the exact tests are met.
Cannot be judged: "dry, down, mean" (60 columns; again on 10), the flux to the ground in the vapour bins 3–5 (2 columns) and 5–10 kg m⁻² (5 columns).

*Small numbers:* the rows of parts 1 to 3 on the 40 columns with all variants rest on 10 dry columns (7 with OLR), 7 *between*, 23 moist; the vapour bins on 2, 5, 2, 4 and 10. Part 1 is therefore gated on all 60 dry and 21 *between* columns as well; the +1 K row and 800 ppm exist only on the 40.

**How a row counts that the vapour class cannot change** — *decided 2026-12-24, owner through the advisor* (wording of the advisor, refined by the finding that 3 of the 60 "dry" columns hold a trace of vapour, 0.004 kg m⁻²; "dry" means below 0.01):
1. On every practice column with **exactly zero vapour** (57) all fluxes must equal the present form's to rounding (tool: 1e-9 W m⁻²), and the CO₂ gate (CO₂ alone, all 60) exactly. The CO₂ table is frozen and all nine constants concern vapour. A difference is a tool fault and stops the work.
   *Checked on existing forms:* between the constants of rounds 1, 2 and 3 these 57 columns are equal to the last bit; the 3 with a trace of vapour (19, 53, 88) moved by up to 2.9 W m⁻².
2. Every row that mixes both kinds is printed for each kind. A missed row whose miss comes **only** from zero-vapour columns is printed with value and cause, named in the report and in the verdict's first lines, and counts neither for nor against the gate. The dry rows of part 1 over the 3 trace columns are rows of their own and count as written.
3. Every row that contains vapour stays as written, also one the present form misses. *How the tool reads it:* the row over all its columns counts; one that is met as a whole but missed over its vapour columns alone is shown and is no miss.
4. **The judging itself is untouched:** there every row counts as written.

**Present form under this rule: 16 of 137 rows missed, all in part 4** (16 rows more than above: the trace columns). 6 count neither way: "dry, down, largest" (+30.9 from column 73, zero vapour; over the 3 trace columns 5.2, met) and five the reference cannot judge.
*Two rows added before the first number of the new form:* "between, OLR and down, rms" also over the 7 *between* columns with all variants (139 rows in all).
**No row of G3 is missed because of a column with vapour.** Close to its limit: dry, down, mean over the 3 trace columns −2.99 of 3 (cannot be judged).

**A group with few columns.** Above 120 mg/kg there are 5 columns, all at 0.3 bar: 60 layers above 50 hPa, 15 of them above 5 hPa. No allowance: one row missed there is a missed gate, even through a single column. The rows are also printed with each of the five left out in turn, so that the report can say whether one column does it; this changes no verdict.

**What I expect, written before any number.** Up to 8 mg/kg: met. 8–120: about even. **Above 120 mg/kg: probably missed.** The reference cools there by 11 K/day on average, so 0.5 means an accuracy of 5 %, and one more class has to cover a range of 100 in pressure.
One class of a fixed share also weakens with falling pressure, only less than the present one. The gate is stricter than the owner's rule: that one pools all 400 columns (9 above 120), and could be met with the gate missed.

**Stopping rule, and what "the form as it then is" means:**
1. Round 4 meets the gate: that is the form. No round 5.
2. Round 5 meets it: that is the form.
3. **Neither meets it: path A. No further change of any kind.** Judged is the better of rounds 4 and 5 by the measure of 10.13 (its 22 rows: fewest above 1, then the smallest rms of the ratios).
   *Only if both are worse than round 3 by that same measure* the class has brought nothing: then the form of round 3 with 36 terms is judged, and that is said in the first lines.
4. In every case: stop, report, new freeze, and the one judging on the coordinator's word.

**Tests before the gate is read, limits fixed now.** A miss stops the work and is reported; nothing is tuned to it.
- Grid points equal the direct computation (10⁻⁹). Half-way between points: largest and rms error printed; no further halving, as for CO₂.
- Spectral grid: strengths from the reference's 0.0025 cm⁻¹ against 0.0005 cm⁻¹, at 1, 5, 20 and 100 hPa, 230 K, within **10 %**. Above about 20 hPa the vapour lines are narrower than 0.0025 cm⁻¹; the reference samples them by their large number. A miss here would be a fault of the reference in wet high air, not only of the class.
- An interval with one gray absorption gives the exact answer; with the class's table set equal to the rest, the fluxes equal those of 36 terms; the CO₂ entries are the same as in the frozen file.

**Cost** (estimate, nothing timed): 42 terms: × 2.2–3.3 of a 78 ms step, × 2.8–4.6 of 49 ms (36 terms: 2.0–2.9 and 2.5–4.0). With ozone on, 43 terms. The table grows by 6 × 19 × 11 = 1254 numbers.
**How general it is:** the table is per molecule of vapour in air or N₂; gravity, pressure, temperature and amount are free. Another main gas needs a new table. Nothing in it comes from Earth, a climate or a benchmark.

**First lines of the verdict from now on** (10.16 is changed in this point): the form was changed **four times** after seeing errors on the practice columns (the four named above); the vapour constants were fitted in three rounds before and one or two after the last change; whether the gate was met.

**Tools for it** (written with the plan; reviewed (medium): six findings, all mended. The worst: the gate could have said "met" with a forcing row missed. Self-tests pass, among them the full one of the judging tool; run on the present form only): `tools/lw_vapour_class.py` (share, table, tests, gate, round 5), `tools/lw_fewband.py` (the class in the solver, cooling by vapour group in the fit), `tools/lw_fit_round4.json` (round 4),
`tools/lw_judge.py` (strengths file and first lines come from the freeze file; the rulings on additions; rows for `earth` alone).
**Order when the machine is free:** self-tests of the three tools → gate rows of the present form → share → table and its tests → commit both → round 4 → gate → round 5 only by the rule → commit → stop and report.

**A limit named before the judging: hot dry air with much CO₂ in the column** (2026-12-24, from the practice columns, before any flux of the new form; `out/lwfix/hot_co2.py`).
What counts is the mass of CO₂ above the ground (pressure × mixing ratio / gravity) and the temperature, not ppm. Error of the flux to the ground, W m⁻², present form; in brackets kg CO₂ m⁻²:

| practice column | 0 ppm | 400 | 1600 | 10 000 (outside part 1) |
|---|---|---|---|---|
| 73: 3 bar, 320 K | +11.5 (0) | +4.1 (19) | +30.8 (74) | +63.1 (465) |
| 38: 1 bar, 320 K | −1.0 (0) | −8.0 (6) | −5.9 (25) | +36.1 (155) |
| 4: 0.3 bar, 320 K | −0.8 (0) | −5.1 (2) | −5.2 (7) | +7.1 (46) |
| 84: 3 bar, 299 K | +3.9 (0) | +0.4 (19) | −0.6 (74) | +21.6 (465) |
| 72: 3 bar, 280 K | +5.1 (0) | +1.4 (19) | +6.4 (74) | +31.3 (465) |
| 37: 1 bar, 280 K | −0.6 (0) | −2.5 (6) | −2.9 (25) | +9.1 (155) |
| 71: 3 bar, 240 K | +2.4 (0) | +1.5 (19) | +1.0 (74) | +8.1 (465) |

- **The corner, fixed from this table:** air at the ground **above 300 K** and, at 1600 ppm, **more than 25 kg CO₂ m⁻²**. Rule: just beyond the last practice points that are good (299 K with 74 kg; 320 K with 25 kg). Between them and the bad one (320 K, 74 kg: +30.8) no practice column says where it turns bad.
  Far more CO₂ is bad in cooler air too: at 465 kg already from 280 K. That is outside part 1.
- **Cause:** 850–1250 cm⁻¹ has one CO₂ strength per interval. At 1600 ppm in column 73 this gives +35 of the +31. (Its +11.5 without any CO₂ is a different, smaller error.) **Addition E, 1600 → 3200 ppm in warm moist air (+1.2 of 0.7), is the same weakness seen from the side of the CO₂ warming.** It is not mended now.
- **`held` columns in this corner, from inputs alone: 30** (1.4 bar, 313 K, g 4.6, 76 kg), **37** (1.9 bar, 305 K, g 6.7, 69 kg) **and 43** (2.1 bar, 305 K, g 19.8, 26 kg), all without vapour. Just outside: 50 (297 K, 109 kg) and 20 (295 K, 32 kg).
  **Column 30 has as much CO₂ above it as the practice column that fails, and is 7 K cooler. So the row "dry, down, largest" may well be missed in the judging, and with it part 1.** *This corrects 10.14*, which looked at pressure only and overlooked that weak gravity puts more gas above the ground.
- The judging tool prints part 1 also without these columns, and for them alone (`hot_co2`, reported only). **No column leaves the judging and no limit changes.** The corner was fixed when the inputs of `held` had been looked at; their fluxes were not.

### 10.19 Result of the vapour class: better, but the gate is missed after both rounds (2026-12-24)

**GATE MISSED, 8 of 139 rows after round 4 and the same 8 after round 5** (present form: 16). All 8 are in part 4. By the stopping rule of 10.18, point 3: **no further change; the form is round 5 with 42 terms.** The judging has not started; `held` and `earth` fluxes are unopened.

**Shares, from spectra alone** (`tools/lw_vapour_shares.json`): 10–200: 20 %, 200–350: 20 %, 350–500: 10 %, 1250–1450: 5 %, 1450–1700: 20 %, 1700–3000: 2 %. **Three of six sit at the end of the list (20 %)**; a larger share might have been better there. Kept, as written beforehand.
**Tests of the table, all met:** spectral grid within 0.3 % (limit 10); half-way in pressure and temperature: rms 0.8 %, largest −2.6 %; 57 columns without vapour equal to 2·10⁻¹³ W m⁻²; CO₂ gate and CO₂ entries unchanged; exact tests met.

| part 4, K/day (limit 0.5) | present form | round 4 | round 5 |
|---|---|---|---|
| all 104 columns: rms | 1.51 | 1.00 | **1.00** |
| all: 0–5 hPa mean | −1.29 | −0.91 | **−0.90** |
| up to 8 mg/kg: rms | 0.36 | 0.35 | 0.35 |
| 8 to 120 (17 columns): rms | 1.12 | 0.91 | **0.91** |
| 8 to 120: 0–5 hPa mean; ratio (0.7–1.4) | −1.70; 0.62 | −1.58; 0.64 | **−1.58; 0.64** |
| 8 to 120: 5–10 hPa mean | −0.98 | −0.69 | **−0.69** |
| above 120 (5 columns): rms | 4.74 | 2.97 | **2.96** |
| above 120: 0–5 hPa mean (reference 11.2) | −6.19 | −2.89 | **−2.87** |

Bold: the 8 missed rows. Everything below 10 hPa is now met in every group. The miss above 120 mg/kg does not come from one column: without the worst one the rms is 1.72.

**Rest of the gate, round 5 (present form):** moist OLR rms 2.02 (2.15), moist down 5.63 (4.99; limit 10.8), *between* OLR 1.11 (2.07), down 4.54 (4.87); moist CO₂ warming per doubling × 2, top, mean +0.25 (+0.54). All met. "Dry, down, largest" +30.9 of 12 as before, counts neither way here.
*Not in the gate:* addition E, 1600 → 3200 ppm in warm moist air +1.00 / +1.02 of 0.7, still missed (before +1.21 / +1.23).

**Why round 5 changed almost nothing:** the cooling above 10 hPa is now set by the table, which is not fitted; four times the weight on it moved the rms from 0.909 to 0.908. The nine constants have no more to give there. Three of them sit at a bound (l_vr2, κ_cnt2, σ).
**Round 4 or 5:** by the 22-row measure both have 4 rows above 1; rms of the ratios 1.412 and 1.404 (round 3: 2.283). So round 5, by the rule, by a hair. It is a little worse than round 4 in moist fluxes (OLR 2.02 against 1.52, down 5.63 against 5.19) and a little better in the CO₂ warming.

**My expectation beforehand:** up to 8 met (right); 8–120 about even (**wrong**, missed); above 120 missed (right).

**Constants, round 5:** κ_rot 95.08, κ_vr 7.928, l_rot 57.70, l_vr1 25.19, l_vr2 208, κ_cnt1 0.006729, κ_cnt2 0.0008, σ 0.04, a_w 0.02355 (`tools/lw_fewband_round5.json`, `tools/lw_strengths4.json`).

**For the verdict's first lines:** four changes of form after errors were seen on the practice columns; five rounds of fitting the vapour constants, two of them after the last change; **the gate of 10.18 was missed**; "dry, down, largest" is already missed on the practice columns through column 73 (hot dry air with much CO₂).
**Expected in the judging:** part 4 missed again; part 1 open (three `held` columns in the hot corner); parts 2 and 3 met.

### 10.20 Freeze before the one judging (2026-12-24; `held` and `earth` fluxes unopened; waits for the owner's go in person)
1. **The form:** round 5, 42 terms: `tools/lw_fewband_round5.json` with `tools/lw_strengths4.json` (CO₂ part unchanged since `lw_strengths3.json`). By the measure of 10.13 it is **better than round 3:** both have 4 of 22 rows above 1; rms of the ratios 1.404 against 2.283, largest 4.45 against 8.02.
2. **Both splits are fixed from inputs alone:** the vapour groups above 50 hPa (up to 8, 8 to 120, above 120 mg/kg), and the hot corner with much CO₂ (above 300 K at the ground, more than 25 kg CO₂ m⁻² at 1600 ppm): `held` columns **30, 37 and 43**, no `earth` column.
   Part 1 is printed with them, without them, and for them alone. **The verdict rests on all columns.**
3. **What follows:** ladder step 2 as "not passed" only if parts 1 to 3 are met **and** part 4 is missed only above 8 mg/kg (with the provisos of 10.15: tests that need the Rust key; rows without numbers; more than a third not judged). **Anything else goes back to the owner in person** — also where the tool prints "back to the coordinator", who passes it on.
   Unchanged from the coordinator's rulings: a missed addition is named and does not block the step; a miss of A, A′ or D on the `earth` columns goes to the coordinator before the step.
4. **Rehearsal, with the same tool that opens the unseen columns:** runs through, writes its file once, refuses a second run, leaves its cause after a crash. **It reproduces the numbers of the gate** (`tools/lw_judge_same_numbers.py`):
   39 rows on the 40 columns with all variants, to the three printed digits; 54 rows on all 104 columns (part 4 with its vapour groups, and part 1) through the tool's own reading and rules, to 10⁻¹². No row differs. With the constants of round 4 the comparison fails, as it must.
   *Not compared this way:* the CO₂ gate and the exact tests (no column rows of the judging), and the rows of 10.18 that only the gate has (*moist* and *between* apart, trace of vapour).
   The `judge` command itself ran on the 40 columns, taken once as `held` and once as `earth`; the other 64 lack variants and it would rightly refuse them.
5. **First lines of the verdict:** in the freeze file, word for word as in 10.16. Checked against the records: four changes (10.8, 10.9, 10.11, 10.18); rounds 1 to 3 before the last change, 4 and 5 after it; 8 of 139 rows, of which three are the rms over all layers above 50 hPa and five lie at 0–10 hPa; "all 104 columns" is missed through the two wet groups, the group up to 8 mg/kg is met in every row.
6. **Tools:** self-tests all pass, the full one of the judging tool included. `tools/lw_judge.py` and `tools/lw_fewband.py` unchanged since their last review (medium); the last mends of `lw_vapour_class.py` and the rehearsal script reviewed (low): no finding. After that review one line of the rehearsal (keeps its full output) and the comparison script were written; the judging uses neither.
7. **Expected:** part 4 missed, part 1 open, parts 2 and 3 met, E missed.

All sums: `tools/lw_judge_freeze.json`. The tool compares them before it starts. One run: `tools/lw_judge.py judge tools/lw_judge_freeze.json`, verdict in `out/lwfix/verdict.txt`, which does not exist yet.

### 10.21 One last version: the owner's terms, and the diagnosis that comes first (2026-12-24, 22:50; written before any number of the diagnosis)
**The owner's decision, in person to the advisor, word for word:** "One last version of the formula, and yes to the snow year."
**The terms the owner agreed to, word for word as passed on by the coordinator:**
> 1. Diagnosis first, on the columns now seen (`earth`, `held`): error of the downward flux at the ground by interval and by term, by vapour bin; the same for the 12 hot, wet P3 columns (`lw-few-band` 89a6157: P3 criterion 2 reads 8.88 of 8 for OLR). Reported BEFORE the form is changed.
> 2. One last version, ONE change: water-vapour absorption in warm, wet air computed in place of fitted. If the diagnosis points elsewhere: stop, back to me, no other change.
> 3. The practice set includes Earth-like warm, moist columns; practice limits are absolute numbers in W/m2, not "no worse than today".
> 4. Before the judging: read against the standing P3 criterion 2 (378 columns) and the Earth columns now seen. Every pass-rule row is first run on today's model.
> 5. Freshly drawn unseen columns, generic and Earth-like; the owner's four conditions unchanged; ONE judging; opening them needs the owner's go in person.
> 6. Written beforehand: if it fails, the formula is put aside. No Earth year with the failed form meanwhile.

**Now only step 1. Nothing is fitted, nothing changed in the form, no new column drawn.** Form: round 5, 42 terms. `held` and `earth` are seen from now on and can never judge again. Tool: `tools/lw_diagnose.py`, reviewed before its numbers count.

**a. Split of the error** of the flux to the ground (form − line-by-line, 400 ppm, one temperature per layer), 90 moist `earth` columns:
- *By interval:* the 14 intervals add up to the error. Mean by vapour bin (3–5, 5–10, 10–20, 20–40, above 40 kg m⁻²) with sign, and the sum of the positive and of the negative ones apart. For the rms row: the share of the mean square, mean(error × part) / mean(error²), which also adds up to 1.
- *By term, inside each interval:* the **effect** of a term = flux with everything − flux without that term. Error of a term = its effect in the form − its effect in the line-by-line code. Terms: vapour lines (in the form both classes together), self continuum, foreign continuum, CO₂, N₂. What the five do not explain is the **overlap** (remainder).
  The strongest-lines class is shown for the form alone: the line-by-line code has no such class. The form's fitted continuum goes with vapour pressure, so it counts as self; **it has no foreign continuum at all.** So "lines" and "foreign" can only be read together with care: the fitted lines may stand in for the foreign part.
- New line-by-line runs for it, same tables and rules as before: 400 ppm without self, without foreign, without both, without vapour lines. The tool must first give the stored fluxes of the full run (0.01 W m⁻²).

**b. One substitution, all else as in round 5:** the fitted continuum out, MT_CKD 4.3 in, by interval and temperature, self part times the volume share of vapour, foreign part times the rest, with the pressure and the radiation term as in the reference. Source: the file of version 4.3 (AER; Mlawer et al. 2012, doi:10.1098/rsta.2011.0295; the revision: Mlawer et al. 2024, doi:10.1029/2024JD041366). The average over an interval in two ways, weights = Planck function at the layer's temperature:
- *b1, mean of the coefficient;*
- *b2, mean of the transmission:* k = −k̄ ln⟨exp(−k(ν)/k̄)⟩, that is for the path on which the mean coefficient has optical depth 1. No free number. Self and foreign each for itself.
Then every row of the judging tool on `earth` + `held` and on the 104 practice columns, before and after. *This is a reading on seen columns, no judging.*

**c. The same for the 12 hot, wet P3 columns** (310 K, more than 0.1 kg/kg of vapour: 0.3 bar, two humidities, six CO₂ amounts), OLR and flux to the ground, against the line-by-line code and against RRTMG, with which criterion 2 is judged. RRTMG has CH₄ and N₂O and an older continuum; the difference RRTMG − line-by-line is shown. Criterion 2 over the 378 columns, before and after. 8.88 was the form of round 3; round 5 is read beside it.

**d. What the sources allow:** MT_CKD 4.1.1 − 4.3 in the line-by-line code, in the same rows and intervals.

**The rule, fixed before looking.** The four missed rows: rms; mean 3–5; mean 5–10; mean above 40. For each, *taken away* = 1 − |row after| / |row before|, in three ways: (a) each column's error less its self + foreign error of the split; (b1); (b2).
- **"Points at the continuum":** at least **one half** is taken away in at least **three of the four rows, the row above 40 kg m⁻² among them**, in **all three ways**.
- **"Elsewhere":** anything else, also if only one kind of average passes, or only the wet row. Then stop, back to the coordinator, no other change.
- The P3 columns are read with the same measure (OLR against line-by-line, rms of the 12) and named beside it; if they say something else than the four rows, that is said in the first lines.
- What gets worse elsewhere is reported in full and does not change the answer. Known weakness of b, named now: the nine constants were fitted together with the fitted continuum, so lines may have balanced its fault; after the substitution alone such a balance is gone. That can only make "points at the continuum" harder to reach.

**What I expect** (I know the four rows and the form's equations, nothing by interval): above 40 kg m⁻² the continuum carries more than half; at 3 to 10 kg m⁻² less than half, because little vapour has little self continuum. So by the rule rather "elsewhere".

### 10.22 Result of the diagnosis: by the rule "elsewhere" (2026-12-24, 23:40; seen columns, no judging)
All tables unchanged: `docs/plans/lw-dry-repair-diagnosis.txt`. Tool `tools/lw_diagnose.py`, reviewed (medium, medium, low): three findings, mended or stated.

**Answer by the rule of 10.21: ELSEWHERE. The continuum alone does not carry the miss.** So by term 2: stop, back to the coordinator, no change. Share of each missed row taken away (needed: 0.5 in three of four, the last among them, in all three ways):

| way | rms | 3–5 kg m⁻² | 5–10 | above 40 | passes |
|---|---|---|---|---|---|
| a, continuum error of the split taken off | −0.95 | −1.21 | −1.27 | −0.71 | no |
| b1, MT_CKD 4.3, mean of the coefficient | +0.05 | −0.51 | −0.25 | **+0.53** | no |
| b2, MT_CKD 4.3, mean of the transmission | +0.04 | −0.33 | −0.05 | +0.42 | no |

| the row itself, W m⁻² | rms | 3–5 | 5–10 | above 40 |
|---|---|---|---|---|
| round 5 | 4.63 | +5.21 | +3.63 | +7.69 |
| b1 / b2 | 4.42 / 4.44 | +7.86 / +6.92 | +4.52 / +3.82 | −3.60 / −4.47 |
| limit | 2.70 | 3.98 | 2.30 | 2.08 |

Way a with self and foreign left out together instead of one by one: −0.56, −1.39, −1.74, +0.27: the same answer.

**Error of the flux to the ground by interval** (W m⁻², `earth`; intervals not named are within ±0.02 in every bin):

| cm⁻¹ | 3–5 | 5–10 | 10–20 | 20–40 | above 40 | above 40 after b1 |
|---|---|---|---|---|---|---|
| 350–500 | **+3.32** | +1.48 | +0.30 | +0.09 | +0.02 | +0.02 |
| 500–580 | **+4.35** | **+3.46** | +1.05 | +0.33 | +0.11 | +0.12 |
| 580–630 | +0.19 | +0.42 | +0.36 | +0.19 | +0.10 | +0.12 |
| 700–760 | +0.02 | +0.09 | +0.28 | +0.35 | +0.17 | +0.43 |
| 760–850 | −1.34 | −1.83 | −2.40 | −2.39 | −1.28 | +1.93 |
| 850–980 | −0.36 | −0.48 | −0.71 | −1.11 | +0.17 | −0.00 |
| 980–1080 | −0.01 | +0.16 | +0.81 | +1.73 | **+3.79** | −1.81 |
| 1080–1250 | −1.20 | −1.67 | −2.11 | −1.82 | +1.40 | **−7.69** |
| 1250–1450 | −1.17 | +0.39 | +1.63 | +1.43 | +0.82 | +0.88 |
| 1450–1700 | +0.03 | +0.01 | +0.00 | +0.00 | +0.00 | +0.00 |
| 1700–3000 | +1.35 | +1.59 | +1.93 | +2.39 | **+2.39** | +2.39 |
| positive / negative parts | +9.3 / −4.1 | +7.6 / −4.0 | +6.4 / −5.2 | +6.5 / −5.3 | +9.0 / −1.3 | |
| **all** | **+5.21** | **+3.63** | +1.16 | +1.21 | **+7.69** | −3.60 |

**What this shows**
1. **3 to 10 kg m⁻²: the miss sits at 350–580 cm⁻¹, the flank of the rotation band** (+7.7 and +4.9), partly hidden by −4 elsewhere. The right continuum does not lower it (350–580 after b1: +8.4 and +5.1). So the **fitted vapour lines** are too strong there.
2. **Above 40 kg m⁻²: the fitted continuum is too strong in the window,** 980–1250 cm⁻¹. It has one value for 13 intervals; MT_CKD at 260 K falls from 2.4 · 10⁻²² (850–980) to 1.1 · 10⁻²² (1080–1250) against 4.5 · 10⁻²². With the right one, 1080–1250 turns to −7.7: **the fitted lines are too weak there** and the strong continuum had hidden it.
3. **1700–3000 cm⁻¹: +1.4 to +2.4 in every bin,** not moved by the continuum: lines again.
4. The rows between, 10 to 40 kg m⁻², are met only because errors of ±2 per interval cancel.
5. CO₂ and N₂ carry little. *Care with the split by term:* in intervals that are nearly opaque the single effects and their overlap are large and opposite (lines +102, overlap −101 on average), so it says little there. The table by interval and the substitution say more. The form has no foreign continuum (line by line: 4 to 6 W m⁻² at the ground).

**So: "elsewhere" than the continuum, but not elsewhere than water vapour.** Fitted lines and fitted continuum balance each other's faults. That is my reading, not part of the rule.

**What the substitution makes worse:** `earth` mean at 20–40 kg m⁻² from +1.21 to −3.89 / −4.55 (met → missed); *between* columns, down rms 4.77 → 7.24 / 6.70 of 6 (met → missed; practice columns the same: 4.54 → 6.90 / 6.40); addition E 1600 → 3200 ppm 0.54 → 0.71 / 0.72 of 0.7 (met → missed). Cooling above 50 hPa 0.475 → 0.497 / 0.493 of 0.5 (met).
**Better:** OLR change for +1 K (0.138 → 0.076 / 0.065), `held` down rms 5.66 → 4.68 / 4.82, the OLR steps of the moist limit.

**The 12 hot, wet P3 columns.** *Here a premise of the terms does not hold:*

| W m⁻², mean of the 12 | OLR | down |
|---|---|---|
| form of round 5 − line by line | **−3.0** | +4.8 |
| after b1 / b2 − line by line | +2.0 / +3.0 | +1.5 / +1.4 |
| **RRTMG − line by line** | **+33.7** | +2.9 |
| form of round 5 − RRTMG | −36.7 | +1.9 |
| today's scheme − RRTMG | −7.3 | −5.1 |

- **The miss of criterion 2 (8.97 of 8 with round 5; 8.88 was round 3) is mostly the distance between RRTMG and our line-by-line code, not an error of the form against line by line.** The 12 columns are wet up to the top (5 % vapour at 20 hPa).
  *Likely cause, not proven:* above 95.6 hPa RRTMG changes to its tables for the upper atmosphere, which hold no vapour in several bands, among them 820–980 cm⁻¹ (its source, `rrtmg_lw_setcoef.f90`, `rrtmg_lw_taumol.f90`). The 34 W m⁻² are not split by band.
- **What follows for criterion 2:** a form that agreed exactly with line by line would still have about 34 W m⁻² in these 12 columns, 6.1 of the 8 W m⁻² by themselves. It could pass only with at most 5.3 rms in the other 366 (round 5: 6.2; b1: 5.5; b2: 6.0).
- Criterion 2 over the 378, OLR / down: round 5 8.97 / 4.15; b1 7.89 / 7.99; b2 8.10 / 8.10. With CH₄ and N₂O: 8.40 / 4.63; 7.46 / 8.14; 7.56 / 8.21. So the substitution moves the miss from OLR to the ground.
- By the same measure as the rule (OLR rms against line by line): a −1.96, b1 +0.35, b2 +0.03: "elsewhere" too. For the flux to the ground b takes away 0.70 / 0.73.

**What the sources allow: MT_CKD 4.1.1 − 4.3, flux to the ground:** −0.14, +0.08, +1.32, +3.39, **+5.84** W m⁻² in the five bins, rms 3.32. **Above 40 kg m⁻² two versions of the same source differ by almost three times the limit of that row (2.08).** At 3–10 kg m⁻² they agree within 0.15. This is information only and no allowance: the form is computed with 4.3 and judged against 4.3, so this difference does not enter its error. *(Corrected 2026-12-24, coordinator; my first sentence asked for wider limits.)*

**A fault found on the way, not mended in the old reference:** the line-by-line tables leave out self-broadening above 100 hPa. In very hot, wet columns the stored OLR is too high: 1.0 W m⁻² (`held` 220), 1.7 (`fit` 33), 0.2 and 0.5 (the two hottest of `limit`). On `earth` at most 0.02; nothing at the ground anywhere. The four missed rows are not concerned; one of 76 moist `held` columns is. New columns of that kind need direct lines, as the P3 columns got here.

**Expectation against found:** above 40 the continuum carries more than half (only with b1, 0.53; b2 0.42); at 3 to 10 less than half (right: nothing); by the rule "elsewhere" (right).

**Draft of the one change (nothing built, nothing decided)**
- **A. Continuum only,** MT_CKD 4.3 by interval and temperature: no more terms (42), 2 × 14 values by temperature. **By the numbers above it does not mend part 2** (three of the four rows get no better or worse, a fifth is lost). The lines would have to be fitted again around it. I do not propose it.
- **B. All vapour absorption computed, nothing fitted:** lines ranked and tabulated by pressure and temperature as for CO₂ and as the strong class already is, plus MT_CKD 4.3. The nine constants go. Vapour inside the 15 µm intervals: one computed strength per interval, added to the 27 CO₂ classes.
  *Terms:* 9 intervals outside × 3 classes + 27 = **54** (4 classes: 63; now 42). Cost by the old estimate per term: × 2.5–3.9 of a 78 ms step (63 terms: × 2.8–4.5; 42: × 2.2–3.3); not timed. The limit of 44 terms belonged to path B and would have to go.
  It is one change in the sense of term 2 ("water-vapour absorption computed in place of fitted"), but **larger than the continuum**, and the rule has said "elsewhere". Not tested: how many classes are enough, and whether one strength per 15 µm interval is. Both could be chosen from spectra alone.
- **To be decided by coordinator and owner:** whether B is still the "one change"; how criterion 2 is to be read where RRTMG and line by line differ by 34 W m⁻²; absolute limits in the wettest bin.

### 10.23 The last version: all vapour absorption computed (2026-12-24, late evening; written and committed before anything of it is computed)
**Decision (the owner's, given through the advisor under the owner's standing word, passed on by the coordinator):** draft B of 10.22 is the one change. It is the LAST version with ONE judging; the owner's terms 3 to 6 (10.21) stand. No default, criterion, SPEC.md or `docs/tuning.md` change. No Rust code yet.

**1. The form.** The nine fitted constants go; none comes back. CO2 table (27 classes), the CO2 strengths in 850-1250, CH4, N2O, N2-N2, ozone split, diffusivity 1.66 and layers of one temperature stay as frozen. New is only the vapour:

| choice | taken | reason, before computing |
|---|---|---|
| line spectra | HITRAN lines as in the reference, cut at 25 cm-1 without pedestal, computed directly (no table in between) | the reference's spectroscopy; the continuum belongs to this cut |
| classes in the 9 intervals outside 500-850 | points ranked by line absorption **at the layer's own pressure and temperature**; a class is always the same share of the ranking | as for CO2 and the strong class (10.11, 10.18) |
| weights | Planck function at 260 K for ranking shares and averages | 1700-3000 cm-1 is mostly 1700-2200 in energy; equal weights count nearly empty wavenumbers |
| emission of a class | share f(T) = Planck share, at the emitter's temperature, of the class's points at 500 hPa; by class and T only, not by pressure | exact in air of one temperature (they add up to 1 at every T); a share changing with pressure would break that test |
| strength of a class | the one exact at the path where its optical depth is 1 (`own`) | as for CO2; no free number |
| self-broadening of the lines | second table at a vapour share of 0.1; ln strength linear in the share | the reference has it; vapour broadens itself about 5 times as strongly as air, up to 15 % at Earth's wettest ground. In ln it stays positive beyond 0.1 |
| grid | 19 pressures 0.1-3000 hPa, 11 temperatures 150-320 K, linear in ln p and T for ln strength; edge value outside | the CO2 grid, tested there |
| continuum | MT_CKD 4.3, self and foreign apart, **by class and temperature** (class's points at 500 hPa) outside 500-850; by interval and temperature inside. Factors p and vapour share exact | it varies up to 30-fold inside an interval and goes with the lines |
| kind of average for the continuum | `own` or plain mean, one kind for all; the smaller cost K below at 54 terms | decided by spectra |
| lines with continuum | strengths add inside a class | the ranking already holds their common part |
| 500-850 cm-1 | each CO2 class gets the vapour strength **of its own wavenumbers** (ranked by CO2 at the layer's state): no assumption on overlap. The CO2 class with the largest share may be split into vapour classes, by the count rule | one strength per interval gave +4.4 W m-2 at 500-580; that class holds 85 % of the interval |
| 850-1250 cm-1 | the one CO2 strength is the same in every vapour class; ozone splits each class of 980-1080 | nothing else is known without a joint table; ozone is off by default |

**Shares of the classes, from spectra alone.** Three made-up airs, in no column set: 1 bar, 9.81 m s-2, ground 250, 275, 300 K, T = max(Ts (p/ps)^0.19, 200 K), humidity 70 % below 200 hPa and at most 3, 30, 300 mg/kg above; 18 layers with edges 0, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950, 1000 hPa; CO2 400 ppm. Only transmissions are compared, no fluxes, line by line against classes:
- e1 = rms over airs, levels and both directions of the error of the transmission from a level to the ground or to space, times pi B(260 K) of the interval [W m-2];
- e2 = rms over airs and the layers above 50 hPa of the error of the *step* of the transmission to space, times pi B(230 K), as cooling [K/day].
- **Cost K = sum over intervals of (e1 / 2)^2 + (e2 / 0.5)^2:** each in the size of the limit it serves (about 2 W m-2; 0.5 K/day).
- Cuts from this list of cumulative shares, strongest first: 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, ..., 0.9; every combination tried, smallest K. Every fourth spectral point outside 500-850 (0.01 cm-1), every tenth inside (0.005), line by line on the same points; the final tables use all points.

**2. Number of classes.** One count rule for all 14 intervals: start with one vapour class each (9 + 27 = 36 terms), then give one more class where K falls most, until the number of terms is reached; at most 4 vapour classes per interval.
- **Try 1: 54 terms. Try 2, only if try 1 misses: 64 terms** (the cap). No third. (Four classes in each of the 9 intervals would already be 63 and leave one term for 500-850; so the count goes by spectra, not by a fixed number.)
- With two tries "the smallest" can only mean the smaller of these two.
- **Missed after try 2: the end.** No judging; the formula is put aside; back to the owner.

**3. Practice.** Columns: the 104 (`fit`); the seen `earth` (160) and `held` (336); new `warm`: 40 gate-Earth columns, 20 at 20-40 and 20 above 40 kg m-2, from snapshots in no other set, seed 20261328.
*Rows that count:* (a) every counting row of the judging tool on seen `earth` + `held`, as in the judging; (b) the same rows on the 104; (c) part 2's mean rows for the two bins of `warm`, with the numbers of `earth`; (d) the exact tests. Part 4 by vapour group is printed, as in the judging, and does not count.
*Limits:* absolute numbers, the same as in the judging (for `earth`, down: rms 2.70; bins 3.98, 2.30, 1.28, 1.51, 2.08 W m-2), printed for every row from today's scheme before try 1.
*Less the sampling spread, for part 2:* the moist columns are drawn 2000 times with repetition, inside each vapour bin for `earth` (the new set has 20 per bin too), over all for `held`; seed 20261329. Each time |row| - limit is taken, the limit from today's scheme on the same draw. **Spread = its 95th percentile less its value on the set** (upper half of the 90 % range). Fixed from round 5 before try 1; if the new form's own spread is larger, that one counts. (c) takes the spread of `earth`.
- **met:** |row| <= limit - spread. **expected near the line:** between that and the limit; not "met". **missed:** beyond the limit. Near the line counts as not met for going to try 2. If after try 2 nothing is missed but something is near the line, the practice limit is not met either: I stop and report it as that, by name.
- *Rows no vapour can change:* the rule of 10.18, unchanged, for the 104: missed as a whole but met over the columns with vapour = named, counts neither way (column 73: hot dry air, +30.9 of 12). All 57 columns with exactly no vapour must equal round 5 to 1e-9 W m-2.
- MT_CKD 4.1.1 - 4.3 stands beside the rows as information, no allowance.
- **Every row is first run on today's scheme and on round 5.** Known already: round 5 misses part 4 on the 104 (rms 1.00 of 0.5, 0-5 hPa -0.90 of 0.5) and addition E there; these count.
- *Seen columns only count classes.* No share, strength or average is chosen or changed after a practice number has been seen.

**4. P3 criterion 2,** unchanged and read as written (378 columns, rms against RRTMG, 8 W m-2), beside it: the same against line by line; both without the 12 hot, wet columns; today's scheme and round 5 in all of these. New line-by-line runs for the 63 profiles. If the new form misses it only through the 12: to the owner in person. RRTMG's cause: one of the 12 line by line with the vapour above 95.6 hPa taken out.

**5. Reference.** For all NEW columns: `tools/lbl_columns2.py`, the same code, but vapour lines computed directly at the layer's own share where it is above 0.1, and where it is above 0.002 and the tables hold no self-broadening (above 100 hPa or below 230 K). Below 0.002 self-broadening widens a line by less than 1 %.
Old files and the old verdict stay. Known shifts (stored - direct, 10.22), OLR: `held` 220 +1.0, `fit` 33 +1.7, `limit` 8 and 9 +0.2 and +0.5 W m-2; `earth` at most 0.02; ground nowhere. The whole list over the old columns is computed with the new tool.

**6. New unseen columns** (`tools/lw_new_columns.py`): `held` by the unchanged rules of section 3, seed 20261324 (336 columns); `earth` the same rules, 20 per bin, seed 20261325 (section 3: seeds + 100), snapshots that are in no other set, other grid points. `limit` is the same made-up series again with the mended reference (it is a rule of addition F, not unseen). Folder `out/lwfix/unseen/`. Printed is only: number, complete or not, input ranges. No scheme is run on them, no reference flux is shown. **Opening: the owner's go in person.**

**What I expect, before any number.** Parts 1 and 3: met. Part 2: rms, 3-5, 5-10 clearly better than round 5; above 40 kg m-2 near the line, since diffusivity 1.66 and one-strength CO2 remain. Part 4 on the 104: open, more likely missed at 54 terms. Criterion 2 of P3: missed through the 12.

**Time** (until the freeze is ready): see the progress entry; it rests on 170 s per `held` and 70-100 s per `earth` column and thread, measured in December's runs.

**The hot corner with much CO2 in the new unseen columns** (2026-12-24, 23:45; from the inputs only, no scheme run, no flux looked at). Bounds unchanged, as fixed in 10.18 from practice columns: air at the ground above 300 K, more than 25 kg m-2 of CO2 at 1600 ppm.
21 of the 240 judged `held` columns lie in it, **6 of them dry: 14, 19, 21, 22, 32, 47** (first set: 19, dry 30, 37, 43); none in `earth`.

| unseen `held` | kind | pressure, bar | air at the ground, K | CO2 at 1600 ppm, kg m-2 |
|---|---|---|---|---|
| **14** | one temperature | 2.74 | 310 | **141** |
| **19** | one temperature | 1.65 | 309 | **133** |
| 21 | dry adiabat | 0.71 | 316 | 27 |
| 22 | dry adiabat | 1.27 | 318 | 33 |
| 32 | dry adiabat | 0.39 | 314 | 31 |
| 47 | dry adiabat | 0.94 | 301 | 37 |
| *practice 73, for comparison* | one temperature | 3.0 | 320 | 74: error down +30.9 of 12 W m-2 |

**So part 1, "dry, down, largest", will very probably be missed in the judging, through columns 14 and 19, whatever the vapour does:** the CO2 part is frozen. The columns stay as drawn; no cure is sought in the CO2 part. Whether to judge with this known risk is decided by the owner before the opening.
In the judging part 1 is printed with the corner, without it, and for the corner alone, as the last time; the verdict rests on all columns as written.

### 10.24 The hot corner on seen columns (2026-12-24, midnight; asked by the coordinator for the owner's decision; nothing changed)
Tool `tools/lw_hot_co2.py`, all numbers `docs/plans/lw-hot-co2.txt`. Flux to the ground, scheme - line by line, W m-2; limit of "dry, down, largest": 12 at 0, 400, 1600 ppm. The bounds of the corner stay.

| seen dry column of the corner | CO2 at 1600 ppm | 0 ppm: round 5 / today | 400 ppm | 1600 ppm | 3200 ppm | 10 000 ppm |
|---|---|---|---|---|---|---|
| **practice 73**, one temperature, 3.0 bar, 320 K | 74 kg m-2 | +11.5 / +83.8 | +4.1 / +83.2 | **+30.8** / +104.3 | - | +63.1 / +114.5 |
| held 30, adiabat, 1.42 bar, 313 K | 76 | +1.3 / +49.1 | -4.2 / +73.3 | -4.2 / +75.2 | +2.5 / +73.0 | +26.3 / +63.1 |
| held 37, adiabat, 1.91 bar, 305 K | 69 | +1.9 / +41.6 | -2.3 / +65.4 | -3.6 / +65.2 | +0.7 / +62.2 | +20.3 / +52.0 |
| held 43, adiabat, 2.09 bar, 305 K | 26 | -0.2 / +14.6 | -2.6 / +42.7 | -5.6 / +37.1 | -6.5 / +31.3 | -0.4 / +16.0 |

No other seen dry column lies in the corner. Largest over all seen dry columns up to 1600 ppm: practice +30.8 (round 5; 1 of 60 beyond 12) against +104.3 (today; 53 of 60); `held` -6.3 (0 of 111) against +75.5 (95 of 111).

**Column 73 at 1600 ppm by interval: the error is the CO2 of the window.** 850-980 **+16.1**, 980-1080 **+11.2**, 1080-1250 **+8.1**, 200-350 +4.5, 1700-3000 +2.9; 500-580 -5.1, 760-850 -4.1, 1250-1450 -2.5; the others within 0.4.
- **The form does carry CO2 near 960 and 1060 cm-1:** one strength for each of the three intervals of 850-1250. One strength absorbs too evenly: 84.5 W m-2 from there against 49.1 line by line.
- **It carries none in 1250-1700 and above 1700 cm-1.** Line by line CO2 alone gives 2.5 and 8.9 there. Outside 500-850 in all: form 84.5, line by line 61.1.
- Part of the miss is not CO2: at 0 ppm N2-N2 alone gives +11.5 in this column (also one strength per interval).

**How far it reaches.** Beyond 12 on seen dry columns: column 73 at 1600 ppm, and nine columns at 10 000 ppm (155 to 684 kg m-2 of CO2, 265 to 320 K).
- *Air falling in temperature with height:* met up to 152 kg m-2 at 313 K (held 30, 3200 ppm, +2.5); beyond 12 from about 430 kg m-2 on. Nothing seen between.
- *Air of one temperature, warm up to the top:* at 320 K +7.1 at 47 kg m-2 (0.3 bar), +30.8 at 74 (3 bar), +36.1 at 155 (1 bar). At 295 to 304 K +7.3 at 60 and +6.7 at 87. At 280 K +6.4 at 74 and +9.1 at 155. So at 320 K the 12 is crossed between about 47 and 74 kg m-2, at 280 K only above 155. **For 310 K there is no seen column: too few to say where it is crossed there.**
- Of the unseen six, 14 and 19 (one temperature, 141 and 133 kg m-2, 310 K) lie between the 280 K columns (+9.1 at 155) and the 320 K ones (+36.1 at 155): a miss is likely, not certain; 21, 22, 32, 47 (adiabats, 27 to 37 kg m-2) of the kind that is met. A conclusion from inputs, not a computation.

### 10.25 Shares and classes from spectra (2026-12-25, 0:05; before any table and any practice number of the new form)
By the rules of 10.23; every cost in `docs/plans/lw-vapour-choice.txt`, the layout in `tools/lw_vapour_layout.json`. **Continuum: plain mean by class** (K at 54 terms 0.749 against 0.792 for `own`; also at 64).

| cm-1 | 54 terms: vapour classes, cuts from the strongest | 64 terms |
|---|---|---|
| 10-200 | 4: 1, 5, 20 % | the same |
| 200-350 | 4: 1, 5, 30 % | the same |
| 350-500 | 4: 0.5, 10, 40 % | the same |
| 500-580 | 2: 30 % | 4: 20, 40, 60 % |
| 580-630 | 1 | 2: 20 % |
| 630-700, 700-760 | 1 | 1 |
| 760-850 | 2: 20 % | 3: 10, 30 % |
| 850-980 | 2: 10 % | 3: 5, 20 % |
| 980-1080 | 2: 10 % | 2: 10 % |
| 1080-1250 | 3: 10, 40 % | 4: 5, 20, 50 % |
| 1250-1450 | 2: 50 % | 3: 20, 60 % |
| 1450-1700 | 2: 20 % | 4: 0.5, 5, 40 % |
| 1700-3000 | 2: 60 % | 3: 40, 70 % |

K falls from 9.08 (36 terms) to 0.749 (54) and 0.632 (64). More than half of what is left are the three intervals of 10-500 cm-1, which already have four classes: try 2 can gain little there. The two rows named in 10.23 for part 4 hang on them.
*How "cannot be judged" counts on practice* (written before try 1's numbers): as in the judging, where the reference's own error is larger than the limit a row counts neither way. Such rows are listed with value, limit and limit less spread, and marked if outside. Known: `earth` down at 10-20 kg m-2 (limit 1.28, error of the reference 1.5), dry down mean, and two bins of the 104.

### 10.26 Try 1: 54 terms
**The table** (`tools/lw_strengths_full54.json`, committed before any practice number; test `out/lwfix/table54.txt`): grid points equal the direct computation in all 14 intervals. Between grid points: pressure 1.3 % rms, largest -11 %; temperature 1.6 %, largest +14 %; vapour share 2.3 %, largest +7 %. Above 10 %: 6 of 1512, all inside 580-850 cm-1 or below 220 K.
**Practice, try 1: NOT MET. 5 rows missed, 4 near the line.** Every row, with today's scheme and round 5: `docs/plans/lw-practice-try1.txt`. By the rule try 2 (64 terms) follows; nothing else is changed.

| missed | columns | limit | today | round 5 | **54 terms** |
|---|---|---|---|---|---|
| addition E, moist tropical 1600 -> 3200 ppm, top | seen `earth` + `held` | 0.70 | -0.23 | +0.54 | **+0.711** |
| the same, top / tropopause | the 104 | 0.70 | +0.60 / +0.51 | +1.00 / +1.02 | **+1.04 / +1.09** |
| part 4, rms / 0-5 hPa mean, K/day | the 104 | 0.5 | 3.27 / -3.47 | 1.00 / -0.90 | **0.66 / -0.65** |

| near the line (met in the judging's sense): down, W m-2 | limit | asked | today | round 5 | **54 terms** |
|---|---|---|---|---|---|
| `earth` 20-40 / above 40 kg m-2 | 1.51 / 2.08 | 0.60 / 1.16 | +0.51 / +1.08 | +1.21 / +7.69 | **-1.30 / +1.52** |
| `warm` 20-40 / above 40 | 1.51 / 2.08 | 0.60 / 1.16 | +0.83 / +1.58 | +1.36 / +5.95 | **-0.95 / +1.28** |

The four rows missed in the judging of round 5: down rms 4.63 -> **1.61** (limit 2.70); 3-5: +5.21 -> **-0.92**; 5-10: +3.63 -> **-1.28**; above 40: +7.69 -> **+1.52**. `earth` 10-20 is -1.98 of 1.28, but the reference cannot judge it (its error 1.5). All of parts 1 to 3 that can be judged are met, part 4 on seen `earth` + `held` too (0.36 of 0.5).
*Worse than round 5:* OLR of moist air, too high by 2.0 to 3.8 W m-2 in the bins (round 5: -2.4 to +0.5; today -3.7 to -7.0); met.

**P3 criterion 2** (rms W m-2, OLR | down, limit 8):

| | against RRTMG (the criterion) | without the 12 | against line by line | without the 12 |
|---|---|---|---|---|
| today's scheme | 3.60 / 6.71 | 3.39 / 6.75 | 8.73 / 6.83 | 7.45 / 6.93 |
| round 5 | 8.97 / 4.15 | 6.17 / 4.20 | 2.22 / 6.77 | 2.18 / 6.82 |
| **54 terms** | **9.79** / 5.88 | **8.06** / 5.97 | **2.96 / 2.78** | 2.98 / 2.76 |
| 54 terms with CH4, N2O | **9.04** / 5.47 | 7.10 / 5.56 | - | - |
| **line by line itself** | **8.35** / 5.73 | 5.83 / 5.79 | 0 | 0 |

**The line-by-line code itself misses criterion 2 (8.35 of 8, OLR).** No form that agrees with line by line can be expected to pass it. The new form misses it also without the 12, by 0.06 without CH4 and N2O and not with them (RRTMG has both gases); so the case "missed only through the 12" is not clean and goes to the owner as it is.

**RRTMG in the hot, wet columns: the cause is shown** (`tools/lbl_columns2.py cause`; OLR, W m-2; same column with and without the vapour above 95.6 hPa):

| P3 column (310 K, 0.3 bar, 400 ppm) | that vapour lowers OLR: line by line / RRTMG | RRTMG - line by line with it | without it |
|---|---|---|---|
| 116 (humidity 75 %) | 91.5 / 52.2 | **+30.0** | -9.3 |
| 122 (humidity 100 %) | 102.2 / 54.7 | **+39.5** | -8.0 |

So the 34 W m-2 come from the vapour above 95.6 hPa, where RRTMG changes to its tables for the upper atmosphere: it sees little more than half of its effect. RRTMG is there outside what it was made for; it cannot judge these 12 columns.

**Fixed before any practice number of try 2** (coordinator's order, 2026-12-25, 0:36; the 64-term table is still being computed, I have seen no practice number of it):
> "If the owner should allow a judging although the practice limits are missed, the form judged is the smaller one (54 terms), unless 64 terms meets a counting practice row that 54 misses. No other ground for choosing."

This allows nothing yet. The rule "missed after two tries = no judging, the formula put aside, back to the owner" stands.
Also reported with try 2, for both forms: how safely the two rows near the line would hold (tool `lw_practice.py margin`: the draws of 10.23; the share of draws in which the row misses, the limit redrawn from today's scheme with it), and part 4 on seen `earth` + `held` by layer.

### 10.27 Try 2: 64 terms (2026-12-25, 1:05). NOT MET. The end by the rule: no freeze, no judging, back to the owner
Only the number of terms changed. Table `tools/lw_strengths_full64.json`, committed before any practice number (4cf34a9); its grid points equal the direct computation, between them 1.2 % (pressure), 1.5 % (temperature), 2.2 % (vapour share) rms, largest +14 %, 6 of 1792 above 10 %. Every row: `docs/plans/lw-practice-try2.txt`; margins: `lw-practice-margins.txt`.
**6 rows missed, 0 near the line** (54 terms: 5 missed, 4 near the line).

| row | columns | limit | today | round 5 | 54 terms | **64 terms** |
|---|---|---|---|---|---|---|
| **owner's part 2:** down, 20-40 kg m-2, W m-2 | seen `earth` | 1.515 (asked 0.602) | +0.51 | +1.21 | -1.30, near the line | **-1.77, missed** |
| the same bin | `warm` | 1.515 (asked 0.602) | +0.83 | +1.36 | -0.95, near the line | **-1.54, missed** |
| **owner's part 4:** rms, K/day | the 104 | 0.5 | 3.27 | 1.00 | 0.66, missed | **0.62, missed** |
| 0-5 hPa mean, K/day | the 104 | 0.5 | -3.47 | -0.90 | -0.65, missed | **-0.63, missed** |
| **addition E:** moist tropical 1600 -> 3200, top, W m-2 | the 104 (its 40) | 0.70 | +0.60 | +1.00 | +1.04, missed | **+1.00, missed** |
| the same, tropopause | the 104 (its 40) | 0.70 | +0.51 | +1.02 | +1.09, missed | **+1.04, missed** |
| the same, top | seen `earth` + `held` | 0.70 | -0.23 | +0.54 | +0.711, missed | +0.681, met |
| down, above 40 kg m-2 | seen `earth` | 2.083 (asked 54: 1.157, 64: 1.179) | +1.08 | +7.69 | +1.52, near the line | +0.61, met |
| the same bin | `warm` | 2.083 (the same) | +1.58 | +5.95 | +1.28, near the line | +0.35, met |

Outside its limit but not judgeable, both forms: seen `earth` down 10-20: -2.05 (54: -1.98) of 1.28, the reference's own error is 1.5; dry down largest on the 104: +30.85 of 12, column 73, no vapour.
Better than 54 terms: down rms 1.61 -> 1.46, 3-5 -0.92 -> +0.31, 5-10 -1.28 -> -0.61; OLR of moist air +1.4 to +3.2 too high (54: +2.0 to +3.8). Worse: the bins at 10-20 and 20-40.

**The rule of 10.26 on which form would be judged** picks **64 terms**: it meets one counting row that 54 misses (addition E, seen, top: 0.681 against 0.711, limit 0.70). The rule stands as written. What it does not look at: 64 terms misses the owner's row 20-40 outright, where 54 is within the judging's limit. The rule allows no judging.

**Margins against the judging's limit**, seen `earth`, 2000 draws: distance / spread, and share of draws that miss (limit redrawn / held).

| row | round 5 | 54 terms | 64 terms |
|---|---|---|---|
| down 20-40 | +0.34; 28.6 / 23.6 % | +0.44; 20.2 / 16.9 % | **-0.55; 59.4 / 92.9 %** |
| down above 40 | -6.42; 100 / 100 % | +0.61; 15.7 / 0.1 % | +1.63; 0 / 0 % |

**Part 4 on seen `earth` + `held`** (400 columns; K/day, rms | mean; limit rms 0.5 over all, mean 0.5 per layer):

| hPa | today | round 5 | 54 terms | 64 terms |
|---|---|---|---|---|
| 0-50 | 2.23 / -1.22 | 0.48 / -0.22 | 0.36 / -0.13 | 0.34 / -0.12 |
| 0-5 | 3.14 / -1.66 | 0.85 / -0.42 | 0.63 / -0.31 | 0.62 / -0.31 |
| 5-10 | 2.27 / -1.45 | 0.42 / -0.29 | 0.26 / -0.16 | 0.25 / -0.16 |
| 10-20 | 2.66 / -1.64 | 0.36 / -0.21 | 0.26 / -0.12 | 0.20 / -0.11 |
| 20-50 | 1.30 / -0.72 | 0.25 / -0.10 | 0.26 / -0.03 | 0.24 / -0.03 |

**P3 criterion 2** (rms, OLR / down, limit 8), 64 terms: against RRTMG **9.42** / 5.75, with CH4 and N2O **8.73** / 5.37: missed; without the 12: 7.58 / 5.84 and 6.66 / 5.46. Against line by line 2.42 / 2.17 (54: 2.96 / 2.78; round 5: 2.22 / 6.77; today 8.73 / 6.83). Line by line itself 8.35 / 5.73.

**The mended reference on the old columns** (promised in 10.23, 5; `docs/plans/lw-reference-shift.txt`). It changes 37 columns, all in `held`, `fit` and `limit`. Stored - mended, OLR: of the columns that are judged (from 0.3 bar) most in `fit` 33 +1.7, `fit` 32 +1.2, `held` 160 +1.2, `held` 220 +1.0; below 0.3 bar up to +2.6 (`held` 279). Ground at most 0.05 from 0.3 bar on. **This corrects the list of known shifts in 10.23, which was not complete.** `earth` has no such column, so part 2 on `earth` is untouched.
**It does not explain the miss of part 4.** With the mended reference in these columns the 104 give rms 0.69 (54) and 0.64 (64) instead of 0.66 and 0.62: slightly worse. Two hot, wet columns at 0.3 bar, `fit` 32 and 33, hold about 60 % of the sum of squares. Addition E could not be read this way: other CO2 amounts were not recomputed.
