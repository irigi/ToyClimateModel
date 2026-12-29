# The "missing" substellar cloud deck: diagnosis (2026-12-16)

Diagnosis and proposal only: no model code, default, criterion or 3-D run. Tools: `tools/cloud_deck_state.py`,
`cloud_deck_offline.py`, `cloud_deck_rain.py`. Runs read: `out/q46/runs/{yang_both,yang_off,hab1_both,t21_both}`.

## Answer

1. **With both shortwave keys the deck is there.** Within 45° of the substellar point the Yang run has cover 1.00, about
   0.35 kg m⁻² of cloud water (4 × the sunlit Earth run's 0.09) and albedo 0.44. The earlier finding "missing deck" was made
   on the key-off run, 25 K warmer.
2. **The comparison value was wrong.** Yang et al. (2013) Table 1 gives **0.48 (CAM3), 0.49 (CAM4, CAM5)** at 1600 W m⁻²; 0.53 is the
   2200 W m⁻² row. (§3 also says 0.53 at 1600, against its own table.) The gap is 0.40 → 0.48–0.49, about **0.09**, not 0.13.
3. **What is left** is thin cloud on the outer day side and a warmer, moister state, not cover and not the convection trigger.
4. **No sound remedy is ready.** Record it as a limitation. The published way forward is prognostic cloud water, a milestone
   of its own that replaces two of the Earth cloud knobs. The Earth retuning goes on; the coupled run need not wait.

*Note 29 Dec 2026: run with the fault of the longwave at zero CO2 (`docs/plans/hot-top-without-co2.md`). All Yang numbers in this file.*

## 1. The day side, Yang, both keys (days 900–1800; T_s steady, net TOA −6.4 W m⁻²: not in equilibrium)

| Degrees from substellar point | albedo | SW cloud effect | cover total / high / mid / low | cloud water g m⁻² | rain (convective) mm d⁻¹ | deep convection active |
|---|---|---|---|---|---|---|
| 0–15 | 0.446 | −637 | 1.00 / 0.97 / 0.87 / 0.61 | 414 | 9.7 (4.0) | 0.030 |
| 15–30 | 0.453 | −601 | 1.00 / 0.97 / 0.84 / 0.71 | 406 | 9.3 (4.0) | 0.029 |
| 30–45 | 0.436 | −496 | 1.00 / 0.89 / 0.51 / 0.82 | 295 | 5.1 (0.9) | 0.006 |
| 45–60 | 0.339 | −283 | 0.98 / 0.65 / 0.09 / 0.79 | 97 | 3.2 (0.0) | 0.000 |
| 60–75 | 0.368 | −189 | 0.98 / 0.58 / 0.03 / 0.91 | 60 | 1.5 | 0.001 |
| 75–90 | 0.396 | −59 | 0.81 / 0.63 / 0.01 / 0.47 | 33 | 0.5 | 0.002 |
| day side | 0.400 | −288 | 0.95 / 0.71 / 0.23 / 0.74 | 148 | 3.3 (0.7) | 0.006 |

High / mid / low: largest layer cover in σ 0.05–0.44 / 0.44–0.68 / 0.68–1. The paper's day-side high and low cover is about
60 % / 80 %: **ours is the same within the definitions.** Its cloud water is "several times Earth's"; so is ours in the core.
The core is saturated (RH 0.96–1.02 from σ 0.1 to 0.6), so there is strong ascent; ω itself was not saved. In-cloud water sits at
the cap `water_max` (117 mg kg⁻¹) wherever T > 263 K. Hab 1, both keys: albedo 0.205, core water 140–234 g m⁻², inside the THAI
cloud-effect range (−29.9 against −21.8 to −48.1).

**Offline, same columns, model radiation with both keys** (incident-weighted albedo; 0–45° receives 44 % of the light):

| Change | Yang | 0–45° | 45–87° | Hab 1 |
|---|---|---|---|---|
| as saved | 0.391 | 0.433 | 0.357 | 0.185 |
| clear sky | 0.047 | 0.042 | 0.051 | 0.040 |
| cover 1 wherever there is cloud | 0.426 | 0.458 | 0.402 | 0.229 |
| no 320 m cap on low decks | 0.424 | 0.440 | 0.412 | 0.233 |
| in-cloud water × 2 / × 4 / × 8 | 0.439 / 0.474 / 0.497 | 0.467 / 0.488 / 0.501 | 0.416 / 0.463 / 0.494 | 0.221 / 0.255 / 0.282 |
| core cloud over the whole day side | 0.462 | 0.433 | 0.484 | 0.311 |
| vapour × 0.5 / none | 0.409 / 0.471 | 0.453 / 0.514 | 0.375 / 0.438 | 0.194 / 0.224 |
| in-cloud water × 0.7 | 0.361 | 0.409 | 0.323 | 0.166 |

Changes do not add up. RRTMG gives the same order (2 snapshots: water × 2 / × 4 / × 8 0.448 / 0.493 / 0.524; core cloud everywhere
0.487). So for the gap of about 0.09: **water** can supply it only at about × 4–8, **width** of the thick deck about 0.07,
**cover** at most 0.035, **surface** nothing (clear sky 0.047 against the paper's 0.04), **vapour** (colder climate) 0.02–0.03.
Optics: after the repair, RRTMG differs by 0.01–0.03 for equal cloud. The ceiling of any cloud in this moist state is about 0.50–0.52.

Two reasons not to expect 0.49 exactly: the native CAM shortwave "significantly underestimates" vapour absorption (Yang et al. 2016
as cited by Kopparapu et al. 2017, arXiv:1705.10362, §2), so the paper's albedo is probably biased high; and its Group 1 runs
switch the sea ice off, ours does not. Of the 23 K difference in T_s, about 10 K is albedo and the rest greenhouse (emission
temperature 256.6 K here, about 246 K in the paper).

## 2. Which mechanism

| Explanation | Test | Verdict |
|---|---|---|
| Convective cover too small (`conv_coef`, `conv_max`) | total cover in the core is already 1.00; overcast everywhere gives +0.035 | refuted as main cause |
| Convection trigger too strict (`conv_active` 0.005) | where it matters, resolved ascent saturates the column without it | refuted |
| Convection dries the column | core RH 0.96–1.02 | refuted |
| In-cloud water fixed by q_sat and a cap, blind to how fast water condenses | water × 4 gives +0.083 | **supported, not proven** (below) |
| No memory: condensate cannot flow out of the deck and persist | core cloud everywhere gives +0.071, all of it in the outer ring | **supported, size unknown** |
| 320 m cap on low decks | +0.033, in the outer ring | contributes; a published Earth field-study thickness, so a known Earth-bound element |

**Attempt to refute the favourite.** If fixed in-cloud water were the fault, tying it to condensation should help every planet. I set
it to the balance of condensation and rain release (Sundqvist form, l_r 3e-4, c₀ 1–3e-4 s⁻¹, constants **from memory**; condensation
guessed from the column's rain). Yang rises to 0.44–0.46 and Hab 1 to 0.28–0.29, but **the sunlit Earth columns rise from 0.35 to
0.51–0.54**, with 360–670 g m⁻² of water: far too bright. At equal rain the present scheme holds as much water over Yang (5–10 mm/day:
373 g m⁻²; 10–20: 491) as over Earth's tropics or more (115; 326). So the simple remedy is excluded by Earth, and the fault is not
that the deck is short of water *for its rain*. Confidence: high that cover and the trigger are not the cause; moderate that
the rest is water and outflow; low on how the two share it.

## 3. The remedy, if one is wanted

**Prognostic cloud condensate** (advected liquid + ice; sources from resolved condensation and convective detrainment; sinks
autoconversion, collection, evaporation), replacing `water_ratio` and `water_max` on every planet.
- **Source:** the open CAM 3.0 note (NCAR/TN-464+STR §4.5, eqs. 4.148–4.159: read in part), after Rasch & Kristjánsson (1998),
  J. Climate 11, 1587 (not read); alternative Sundqvist et al. (1989), MWR 117, 1641 (not read). It is the class of scheme the paper
  used. The note's constants include Earth-only ones (droplet number by distance from land); one ocean value would be needed everywhere.
- **Tests first:** water and energy closure to the P1 tolerances with condensate carried; no condensation and no cloud gives zero
  decay to vapour only; steady ascent reaches the analytic source–sink balance; doubling the ascent raises the water by the
  scheme's law; advection conserves condensate; key off bitwise.
- **Expected, not measured:** Yang +0.03 to +0.08 at fixed climate. On Earth unknown in sign for the mean: the crude balance
  overshoots by 0.16–0.20, so a full retuning of Earth would be certain.
- **Rejected:** raising `water_max` or `conv_max` for locked planets (fitted to an exoplanet); a planet-dependent cap (no source);
  removing the 320 m cap (Earth 0.35 → 0.45); the diagnostic balance above (fails Earth); CCM3's water profile (an Earth fit).

## 4. What to do now

- **Earth retuning: go on as planned.** Nothing here changes its knobs, ranges or rule. Be aware that it must darken Earth's
  cloud, and that costs Yang: water × 0.7 lowers it by 0.03 (Earth's sunlit columns also by 0.03). That must not influence the choice.
- **Coupled Earth run: need not wait for a cloud change**, since none is ready. If prognostic condensate is approved later, the
  retuning and the coupled run have to be repeated; that is its price.
- **SPEC.md P7 item 6 asks for a trend, not for 0.49**: cover and albedo must rise with instellation. One more Yang point (1200 W m⁻²;
  paper 0.45) with the final Earth settings decides it.
- **What would change this answer:** albedo *falling* from 1200 to 1600 W m⁻² (then item 6 fails on the mechanism and the new scheme
  is worth its price before the coupled run), or the retuned set pushing Hab 1 below the THAI range.

## Limits of this diagnosis

Few snapshots (3–4 Yang, 8–12 Hab 1); the Yang run is not in equilibrium; ω and condensation per layer not saved; offline gas
columns use Earth's gravity (as the earlier sizing tools do), which overstates vapour on Yang by 1.4 (offline albedo 0.391, run 0.40);
clouds changed at fixed climate, without feedback. Figure: none. Kopparapu et al. (2017) read in part.
