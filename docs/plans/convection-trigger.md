# The strength of convection's humidity trigger, as in its source (question 294)

Ordered 2026-12-25 (coordinator, for the advisor's decision of 09:08, item 2). **State: the repair is NOT built** (decided 2026-12-25 by the advisor in the owner's place): no form R1 to R3, no rule. Sections 1–6 are kept as the reason. Section 7 is a reading that followed; it proposes no switch either.
Ruling: one change, the strength of the trigger as in the source; the exit "no rain" and the mixing stay; no constant fitted on a column; off = bitwise as today; valid for any planet.

## 1. The source
**What was read:** Molteni & Kucharski, "Description of the ICTP AGCM (SPEEDY) Version 41", ICTP, 18 pages, the authors' technical note (`reference/raw/papers/speedy` of the main folder, not in git). Pages 2, 4–6 and 16; equations checked on the page images. No source code was opened.
**What could not be had:** the paper itself, Molteni 2003, Clim. Dyn. 20, 175, doi:10.1007/s00382-002-0268-2. The publisher refuses it and no free copy is listed (Unpaywall, OpenAlex, 2026-12-25). So "as in the source" below means the note of version 41. Whether the paper of 2003 differs (its model had 5 layers, the note's has 8) is not known.

| what | text of the note | page, eq. |
|---|---|---|
| Unstable | a level k exists with MSS_N > MSS_{k+h} (saturated moist static energy of the lowest layer above that of the half level) | 5, (6) |
| **Switch** | then active where MSE_{N−1} > MSS_{k+h} (the text calls it "the actual moist static energy at N−1"; the formula prints MSS_{N−1}), **or** where Q_N > RH_cnv Qsat_N **and** Q_{N−1} > RH_cnv Qsat_{N−1} | 5, (7), (8) |
| **Strength** | cloud-base mass flux F* such that the vapour tendency of the lowest layer is "a relaxation of humidity towards the threshold": ∂Q_N/∂t = −g F* (Qsat_N − Q_{N−h}) / Δp_N = −(Q_N − RH_cnv Qsat_N) / τ_cnv | 5, (12) |
| | F* = Δp_N / (g τ_cnv) · (Q_N − Q_thr) / (Qsat_N − Q_{N−h}) | 6, (13) |
| Rain | P = upward vapour flux into the top layer − F^m Qsat there; entrainment on the way | 6, (14)–(18) |
| Mixing without rain | extra vapour flux ε′ F* (0.7 Qsat_k − Q_k) to dry layers above | 6, (21) |
| Constants | RH_cnv 0.9; τ_cnv 6 hours; 0.7; ε′ 0.8. **The largest entrainment is not given** | 16 |
| Layers | N: σ 0.9–1; N−1: σ 0.77–0.9 | 1 |

## 2. What differs from ours
| | source | ours |
|---|---|---|
| Threshold | 0.9 | 0.85, the middle of the range 0.80–0.90 (P5 freeze) |
| Layers | N, N−1, one model layer each | the same σ ranges, 3 and 2 of our levels, layer means |
| Second way in, eq. (7) | yes, without any humidity condition | none |
| Strength at the threshold | **zero for the lowest layer**, grows with Q_N − Q_thr | full strength at once |
| What sets it | the vapour of the lowest layer alone, 6 h | the distance of the whole column from 70 % along the parcel, 2 h |
| Kind of scheme | mass flux: one number F* carries everything | Betts-Miller: every level relaxes by itself; there is no mass flux to scale |
| **Humidity of layer N−1** | **an on/off, in the source too: F* does not contain it** | on/off |

The last line matters, see section 3.

## 3. Which layer closes the trigger? (unchanged model, read now)
`which_layer_closes_the_trigger` in `scm/tests_convection_switch.rs` (test code, not run by default); 200 days, 15 and 7.5 min.

| column | dry steps in which only the lowest / only the upper layer is ≤ 0.85 | the other layer | drying of the lowest layer in a rain step, ours against eq. (12) with 0.85 [Qsat per day] |
|---|---|---|---|
| S5, no clouds | **all / none** | upper 0.89–0.91 | 1.72 against 0.001 |
| S2, clouds | **none / all** | lowest 0.91–0.93 | 2.5 against 0.30 |

Both step lengths give the same.
- **S5: the source's strength acts where the trigger closes.** It would go to zero at the threshold, and the convection could settle at the strength the column needs.
- **S2: it does not.** There the upper layer opens and closes it, and for that layer the source has a switch like ours. The strength would be smaller but not zero at the moment of closing.
- **The globe** (gate, years 2–6, 366 snapshots of the layers' humidity, every place, whether convection was possible or not): tropical sea, only the lowest layer too dry 30 %, only the upper 21 %, both 40 %, neither 10 %. Both layers close it there; how often each ends a shower is not saved.

**A first estimate for S2** [estimate, from these numbers, no run]: the column needs 1.6 mm/day of convective rain and rains 26 mm/day in one step of 16, a mean strength of 0.06. The source's strength with the threshold 0.85 would be about 0.12 of ours when the upper layer closes: twice what is needed. So the showers would become weaker and closer together, **but would probably not end**.
With the threshold 0.9 it would be about 0.04, less than needed; the column would grow moister until something else balances it.

## 4. What "strength as in the source" can mean inside a Betts-Miller scheme
The source gives one condition, eq. (12), for the lowest layer. A Betts-Miller scheme has a tendency at every level, so the condition has to be carried over. Possible readings, **not chosen**:

| | reading | rain at the lowest layer's threshold | for | against |
|---|---|---|---|---|
| **R1** | The whole adjustment (heating and drying, all levels) is multiplied by one factor a, so that the lowest layer dries as in eq. (12): a = [(Q_N − Q_thr)/τ_cnv] / [our drying of that layer] | fades to zero | nearest to the source: there too one number scales everything; energy and water stay closed, because all is scaled alike; the profile stays Frierson's | undefined where our scheme does not dry the lowest layer (needs a stated way out). At most about a sixth to a quarter of today's strength even near saturation [estimate] |
| **R2** | One factor again, but from the water of the column: rain = the vapour that eq. (12) takes out of the lowest layer, a = [Δp_N (Q_N − Q_thr)/(g τ_cnv)] / [our rain] | fades to zero | always defined, since our rain is positive there | in the source the rain is not equal to that vapour (18): the sinking air dries the layers between as well. The source's own rain cannot be computed, **the entrainment constant is not in the note** |
| **R3** | Only the lowest layer changes: there the drying is eq. (12); above, everything as today | stays large above, 2 h, 70 % | touches least | **does not fade**, so the switch stays abrupt; hardly "the strength of the trigger" |

A ramp from 0 at the threshold to 1 at saturation is simpler but is not in the source; not listed as a reading.

**With R1 or R2 four side questions stay, each with an answer in the source that differs from ours:**
1. **Threshold: 0.9 (source) or 0.85 (ours)?** "Strength as in the source" can keep 0.85 as Q_thr: one change. Taking 0.9 too is a second change, of a value from the P5 freeze.
2. **Upper layer:** the source keeps the on/off. A strength that fades for this layer as well would be **our invention**, although S2 seems to need just that.
3. **Second way in, eq. (7):** leaving it out keeps "one change". With it convection could go on with a dry upper layer; but eq. (13) gives a negative flux when Q_N is below the threshold, and the note does not say what happens then.
4. **τ_cnv 6 h beside our 2 h:** 6 h only enters the factor; 2 h then cancels in R1 and R2 for the total, it no longer sets the amount of rain, only the profile's shape stays. That is a larger change than "a softer start".

## 5. Are the constants tied to the Earth?
**Not in their form.** RH_cnv is a share of saturation, valid for any vapour that condenses. The layers are shares of the surface pressure; g and Δp cancel in R1 and stand in R2 as they should. No latitude, no pressure in hPa, no temperature.
**In their origin, yes:** 0.9 and 6 h are chosen for an Earth model, without a derivation in the note, just as our 2 h, 0.7 and 0.85 are. 6 h is a fixed time, not scaled with gravity or rotation. I read the stop condition ("tied to the Earth in a way that is not general") as not met, because this is the same kind of constant the scheme already has. **The advisor may see it otherwise.**

## 6. To be decided before the rule is written
**Closed: not built, so none of these was decided.**
1. Is the technical note enough as the source, since the paper is closed? (The order names "its appendix or technical note"; the paper could still be bought or asked for.)
2. R1, R2 or R3? 3. Threshold in Q_thr: 0.85 or 0.9?
4. **Is the form still wanted, although by section 3 it probably does not end the showers of S2?** After a miss no second form is allowed, so this should be settled now, not after the column test.

## 7. What the trigger stands in for, and what others do (reading, 2026-12-25)
Order: reading only. Column S2 (sea 290 K, clouds), unchanged model, existing keys; no 3-D run. No recommendation to switch anything.

### 7.1 What carries the −105 W/m² of sunlight in S2
`what_carries_the_lost_sunlight` in `scm/tests_convection_switch.rs` (not run by default). Last 200 of 300 days, four starts; half range of the starts ≤ 0.08 W/m². The table is for 15 min; at 7.5 min every flux is within 0.4 W/m².

| trigger off minus as is [W/m²] | sunlight absorbed | longwave out |
|---|---|---|
| clear sky (humidity, temperature) | −0.2 | +4.9 |
| cloud from humidity (large-scale) | **+26.3** | +21.0 |
| **convective cloud** | **−131.1** | **−52.3** |
| **sum** | **−105.0** | **−26.4** |
| the same pair run **without** convective cloud (`conv_coef = 0`) | **+8.8** | +0.9 |

| | as is | trigger off |
|---|---|---|
| steps with convection | 6 % | 100 % |
| convective rain [mm/day] | 1.62 | 2.29 |
| convective cover, mean over all steps | 0.032 (0.52, the cap, in one step of 16) | 0.22 in every step |
| cloud water, all / from humidity alone [g/m²] | 26.0 / 9.5 | 113.9 / 2.1 |
| humidity, σ 0.43–0.97 | 0.79–0.99 | 0.70–0.74 |

The lines of the first table are differences of the model's own radiation calls: clear, cloud without the convective part, all cloud. "From humidity alone" is the sum of the printed levels.

**Shown, in this column:**
- **The convective cloud carries all of the loss, and more.** Two ways agree: the split, and the pair without that cloud, where the loss is gone.
- **It is not humidity, and not the large-scale cloud.** With the trigger off the air is drier, the large-scale cloud at σ 0.43–0.51 is gone, and that alone *adds* sunlight.
- **The cover grows mainly because the rain is spread out, not because there is more of it.** The cover is a capped logarithm of one step's rain. The same 1.62 mm/day falling evenly would give 0.18 instead of 0.032; the extra rain brings it to 0.22 (arithmetic from the formula).

**So here the trigger stands in for a limit on convective cloud.** It cuts the rain into bursts, and bursts make little cloud on average. This is a side effect, not its purpose.

**Only fits, not shown:**
- That the cloud is too bright rather than too frequent. Convective cloud has the full water of every layer it passes, down to σ 0.97, while low large-scale cloud is thinned to 320 m. How much of the 131 W/m² comes from those low layers was not separated.
- That the globe does the same. **(Measured since, section 8.5: on the globe the convective cloud grows strongly too, but there the other clouds shrink by as much. The guess of "much smaller" in 7.1 and 7.5 was wrong for the convective cloud and right for the sum.)** What was on record when this was written:
  - Cloud from the 2 h mean rain instead of one step's rain: sunlight **−2.4**, net −1.7 W/m² on the globe (`docs/plans/time-step-convergence.md`, question 285, 3c), against −98 in S2, about 40 times less. Limit of that number: at one instant, with the trigger on and no feedback; it is not a run with the trigger off.
  - Over the tropical sea convection rains in 0.9 % of the steps (S2: 6 %), and in 69 % of the steps it is "no rain" that keeps it off, the trigger in 28 % (3a, 3d there). So "trigger off" need not mean rain in every step on the globe.
  - In the P5 sweep the trigger *raised* cover (0.558 → 0.591) and lowered the net balance (+11.0 → +9.9 W/m²), the opposite sign to S2; that was with other cloud constants.
- That less cloud would be right. The column has no observed counterpart.

### 7.2 Why the trigger was introduced, and what it cured on the globe
| when | why | result |
|---|---|---|
| 2026-11-26, P4 question 13 | winter air over the sea at 40–60° too dry (0.70 / 0.67; ICOADS 0.80 / 0.82); suspected: deep convection fires too often (53–61 % of samples) | **Not cured** (threshold 0.90: 0.709 / 0.662). Pattern correlation of rain 0.704 → 0.664. Hadley cells N / S 5.47 / 10.88 → 4.35 / 7.34 (NCEP 6.24 / 8.16; 10¹⁰ kg/s): the north further off, the south from too strong to slightly weak. At 0.80: 3.98 / 11.27. No variant met the bar; it stayed off |
| 2026-12-02/03, P5 | selection among 24 states with many cloud sets | On since then, with `deep_requires_pt`: **of the 3-D runs that met the hard limits, only the one with this pair (d7) passed the shape of the cloud by latitude**, at T21 and in both years at T42; the best run without the trigger (d4) failed it in all of these. The energy balance did not need the trigger: net +5.4 and +4.9 W/m² without (d4, d6), +7.1 with it. The runs also differ in their cloud constants, so this is not the trigger alone. Cost: zonal rain correlation 0.873 → 0.815 (sweep means) |

So it cured neither the Hadley strength nor the rain. It was kept for that one row, **and the cloud constants (P5, and again on 2026-12-18) were chosen with it on**. The collapse of the Hadley cell in the records belongs to the mixing without rain ("shallower"), not to the trigger. (`docs/progress/P4.md`, `P5.md`; `docs/tuning.md` 2026-11-26, 12-02, 12-03, 12-18.)

### 7.3 Relaxation schemes: what starts and stops them
| source | trigger, and what happens without rain | on frequent weak rain or blinking |
|---|---|---|
| Betts 1986, Q. J. R. Meteorol. Soc. 112, 677 | no humidity trigger. Deep or shallow by cloud top (about 780 mb), p. 687. Shallow gives no rain (13a). Deep "is suppressed if it ever gives PR < 0", p. 687 | none found on the pages read (686–689). Rain starts once the column passes a moisture threshold and goes on "for a while" after the forcing ends, pp. 687–688 |
| Betts & Miller 1986, same volume, 693 | τ 2 h (Table 1, p. 694) | none found on the pages read (694–695, 708). In their global model mixing without rain went with a *stronger* Hadley circulation (p. 708); ours became weaker |
| **Betts & Miller 1993**, Meteorol. Monogr. 24 (46), ch. 9 | where deep convection would give negative rain it is **swapped** to shallow mixing, p. 114, Fig. 9.9 | **yes, twice.** A lagged adjustment has "less of a tendency to 'blink' on and off at grid points in a physically unrealistic way", p. 113. And the boundary layer gets its **own, slower time**, from rain evaporating into downdraughts (9.26–9.31): "much smoother precipitation patterns … presumably because the convection scheme is less apt to be shut off by rapid changes of θe in the BL", p. 119 |
| Frierson 2007, J. Atmos. Sci. 64, 1959 | no humidity trigger. Mixing without rain made continuous at zero rain, sect. 2c, p. 1962; doing nothing there gives "a certain amount of discontinuity" | the circulation is sensitive to "the abruptness of the convective criterion", p. 1973. In the rain belt convection occurs "most of the time", p. 1971: steady rain is the scheme's normal state |
| O'Gorman & Schneider 2008, J. Climate 21, 3815 | as Frierson with "shallower"; when the drying is larger than the heating its time is lengthened, p. 3817 | nothing found. Its radiation knows no clouds (optical depth and sunlight are prescribed, p. 3817), so steady rain costs no sunlight there |
| Isca, documentation page of the scheme | CAPE > 0; deep and shallow as in Frierson | nothing |
| Janjić 1994, Mon. Weather Rev. 122, 927 | **not read** (publisher refuses, HTTP 403). A US weather service note (TA 96-06, p. 4) says only that its Eta model uses parts of it and calls convection about every 10 min | – |

**None of the relaxation schemes read has a humidity trigger like ours.** Ours comes from a mass-flux scheme (section 1). No published *continuous* humidity trigger for a relaxation scheme was found. What they do have is mixing without rain and, in 1993, the slower boundary layer.

### 7.4 Convective cloud from rain that comes and goes
The table in `docs/plans/convection-switch.md`, section 4, stays valid. Three ways exist:
1. **Average the rain, then the formula:** Slingo 1987, 3 h, p. 904, eq. 1. Our column has shown what that does here: sunlight −92 to −108 W/m² (question 289). It gives nearly the cloud of the trigger switched off, for the same reason as in 7.1.
2. **Average the cloud, not the rain:** NASA GEOS-1 (Takacs et al. 1994, NASA TM 104606 vol. 1, sect. 3.2.3, p. 15). Convection every 10 min; "the cloud fraction values are time-averaged over the period between Radiation calls (every 3 hours)". A second example besides Slingo, but its cover is not made from rain: 1.0 at the outflow level of deep towers, 0.5 for shallow ones, none between (sect. 3.1.2, p. 12).
3. **A cover linear in the strength of convection:** Met Office GA8 (Willett et al. 2026, doi:10.5194/gmd-19-1473-2026, sect. 3.5.12, eq. 10). Their reason is our finding: the logarithm of rain "is difficult to justify", and because it "does not scale linearly with mass flux the time-averaged CCA becomes dependent on the level of intermittency" (CCA = convective cloud amount).

GA8 also smooths convection's heating and drying over 45 min (sect. 3.5.1, eqs. 3–4). The authors call the time "not physically constrained" and the step "not intended to represent a real physical process". So it is not listed below.

### 7.5 Two candidates (no recommendation)
| | **C1. Cover linear in the strength of convection** | **C2. Slower boundary layer in convection** |
|---|---|---|
| Source | GA8, eq. 10: cover = mass flux / (air density × 1 m/s) | Betts & Miller 1993, sect. 9.4, eqs. 9.26–9.33 |
| Treats | the cloud: its mean no longer hangs on whether the rain comes in bursts | the showers: convection switches itself off less |
| Would change | only the convective cloud amount; rain and trigger stay | heating and drying of the lowest levels; it would stand in place of the trigger |
| Any planet? | the form yes. 1 m/s is an Earth observation; in weaker or stronger gravity it need not hold | the form yes. "Near 850 mb" and "three lowest levels" would have to become shares of surface pressure. The evaporated share (0.25) is from tropical Earth budgets |
| **Risk** | **Our scheme has no mass flux.** One would have to be derived from the heating, and that step is not in the source. GA8 retuned its scalings after the change; ours would ask for a new choice of cloud constants, frozen today | **By 7.1 steady rain with today's cloud formula costs S2 about 100 W/m².** So C2 alone would probably repeat that loss in the column; on the globe probably far less. In S2 the layer that closes the trigger is σ 0.77–0.9, partly above the layer C2 slows down. The effect on the Hadley cell is unknown |

**What ties them [inference]:** today two faults hide each other, showers that blink and a cloud formula that hangs on the blinking. Repairing the showers alone brings the cloud out, in this column by about 100 W/m². On the globe the only reading at hand is about 40 times smaller (sunlight −2.4 W/m², at one instant, trigger on; 7.1). A run with the trigger off and today's constants does not exist.

**Not read or not found:** Janjić 1994; Molteni 2003. Betts 1986, Betts & Miller 1986 and 1993 are scans without text, read as page images: pp. 686–689; 694–695 and 708; 111–120. GEOS-1: only sections 3.1.2 and 3.2.3. No source code was opened.

## 8. How large is it on the globe? (information only; written 2026-12-25 before any number of the new runs)
Decided by the advisor in the owner's place: no repair now, neither C1 nor C2. The pair "showers and convective cloud" goes to the owner with the tuning decision. This section only measures. No limits, no verdicts, no pass or fail.

### 8.1 The runs
Two runs of 60 days from the gate's restart (day 2191.5), 15 and 7.5 min, **one change: `bl_trigger_rh = 0`**. Cases `cases/bench/timestep/trigger_off_15.toml` and `trigger_off_7.toml`. Partners with the trigger: `twin_15` and `year_7` of question 285, with the same frozen binary, start and output. The 7.5 min case also ends earlier (day 2251.5 instead of 2586.75), because its partner is a year; the length does not enter the physics.

Read on days 2200–2250 (January, February; 10 blocks of 5 days), each run against its partner at the same step. Tool: `tools/trigger_globe.py`. Globe, tropical sea, tropical land.
- **The parts** come from the model's own radiation calls: clear sky; cloud from humidity (call without convective cloud minus clear sky); convective cloud (call minus call without it).
- **Convective cover** from the single step's rain, and what it adds to the total cover. From the 2 h mean rain only the second exists.
- **Hadley cells** at σ 0.7 from ten maps, by sign: in this season the winter cell reaches across the equator.

### 8.2 Chance, and what 60 days cannot settle
- **Error given:** twice the standard error over the ten blocks, for a difference of two runs. It treats the blocks as independent, so it is rather too small.
- **Another weather:** after about two weeks the two runs have different weather. The gate's years 2–6 on the same days of the year show how far two such means may differ by chance (95 %): **globe, net 1.9, sunlight 4.3, longwave 1.6 W/m²** (the last two from ten moments a year, so upper estimates); **Hadley 5.5 (N) and 3.2 (S) · 10¹⁰ kg/s**, with cells of about 17 and 2.
- **Not settled by 60 days:**
  - the northern Hadley cell, unless it changes by about a third (5.5); the southern, unless it changes by more than its own size (3.2);
  - on the globe: net below about 2, longwave below about 1.6, sunlight below about 4 W/m². For the tropical sea and land this scatter was not worked out; it is larger;
  - the slow part of the answer. The start is a state with the trigger, and reading begins after 8.5 days. The first and second half of the days are shown separately, so that a drift can be seen;
  - other seasons; and the climate's answer, because the sea temperature is prescribed.
- **Shower length** is steps with convection divided by showers begun. Where it rains across the edges of the 50 days this is too long. So the shares of the showers by length and the area that rains without a break are read beside it.
- **Step dependence:** with the trigger on, 7.5 minus 15 min is +1.6 ± 1.0 (longwave) and +1.2 ± 0.8 (sunlight) on these days. The change of such a difference has an error of about 1.5. So the radiation rows can hardly say whether the trigger is *all* of it; shower length, share of steps and convective rain can.

### 8.3 Prediction (guess, written before the runs; trigger off minus on, globe)
Basis: the runs of 2026-11-26 without a trigger (convection in 33 % of samples at 10° S–10° N, 0.5–0.6 in winter storm tracks) and the P5 sweep.

| row | sign and rough size |
|---|---|
| steps with convection | from 1 % to 30 % (globe), 25 % (tropical sea) |
| shower length | from 30 min to several hours, about the same in minutes at both steps |
| convective rain | +1.5 mm/day (0.5 → 2); all rain +0.1 |
| exits | trigger 0. Of the 28 % it blocked, about two thirds go to "ran", the rest to "no rain" |
| convective cover | from 0.6 % to 6–10 % |
| sunlight, convective cloud | **−8 W/m²** (−4 to −15): much more than the −2.4 of question 285, which kept today's rare rain |
| sunlight, cloud from humidity | +8 W/m² (drier air, less large-scale cloud) |
| sunlight, sum | sign not certain, within ±5. The P5 sweep and the runs of November say a little more sunlight, S2 says less |
| longwave out | +2 W/m² (drier air and less high cloud against more convective cloud) |
| net | within ±3, sign not certain |
| tropical sea / land | same signs, one and a half to two times the globe |
| Hadley N | a little stronger, below the scatter |
| step dependence | shower length and share of steps lose most of it. Radiation: smaller, not provable |

### 8.4 Controls before the runs (2026-12-25)
- **Cases:** 15 min differs from its partner in `convection.bl_trigger_rh` alone (not given, so 0.85 → 0.0); 7.5 min in that key and the length.
- **Tool:** last night's reading of the old pair comes again, 70 of 70 lines letter for letter. The new rows agree with the old tool's to 1e-13; the parts add up to the sums. The step differences of section 12 of `time-step-convergence.md` come again (+1.60 ± 1.04, +1.16 ± 0.80, −0.11 ± 0.04).
- **Dry run:** the old pair read against itself gives zeros.
- **Review** (`/code-review` medium, before the runs): four findings, all repaired: one scatter for each quantity instead of one for all, the southern cell's own limit, the caution on shower length, and a check that each run folder holds the run its name claims, from the settings the binary wrote down.

### 8.5 Result (read once, 2026-12-25)
Both runs ended with exit code 0 (20 and 40 min, 4 threads); largest Courant number of any step 0.67 and 0.33 (partner at 15 min: 0.70). Full table: `out/globe-step/trigger/reading.txt` (local). Below: trigger off minus on, days 2200–2250, ± 2 standard errors.

**1. Radiation at the top: two large changes that cancel.**

| [W/m²] | globe, 15 min | globe, 7.5 min | tropical sea, 15 / 7.5 | tropical land, 15 / 7.5 |
|---|---|---|---|---|
| **sunlight absorbed** | +1.6 ± 1.1 | −0.3 ± 1.0 | +4.2 ± 4.8 / −2.9 ± 2.7 | +8.0 ± 4.6 / +4.6 ± 3.8 |
| clear sky | −0.1 | −0.2 | −0.1 / −0.1 | −0.4 / −0.1 |
| cloud from humidity | **+16.0 ± 0.5** | **+14.4 ± 0.7** | +27.6 / +21.9 | +34.1 / +31.2 |
| convective cloud | **−14.3 ± 0.8** | **−14.6 ± 0.6** | −23.3 / −24.7 | −25.8 / −26.5 |
| **longwave out** | +2.5 ± 1.3 | +0.1 ± 0.7 | +6.2 ± 4.2 / +1.6 ± 2.7 | +4.2 ± 4.1 / +1.4 ± 4.2 |
| clear sky | +1.6 | +0.4 | +4.1 / +2.3 | +2.0 / +0.1 |
| cloud from humidity | +4.0 | +2.6 | +7.2 / +4.4 | +6.8 / +5.4 |
| convective cloud | −3.1 | −2.9 | −5.1 / −5.1 | −4.6 / −4.2 |
| **net** | **−0.9 ± 1.4** | **−0.5 ± 0.8** | −2.0 ± 2.0 / −4.5 ± 1.7 | +3.8 ± 1.8 / +3.2 ± 2.3 |

- The cloud parts are far outside chance at both steps. The convective part does not depend on the step within its error; **the part from humidity does**: smaller at 7.5 min, in sunlight by 1.6 ± 1.0 on the globe and 5.7 ± 1.8 over the tropical sea, in longwave by 1.4 ± 0.6 on the globe. **The sums for the globe are not outside chance:** net and sunlight lie within the scatter of another weather (1.9 and 4.3); longwave is above its 1.6 at one step only.
- Column S2 had −131 (convective) and +26 (humidity). **The globe has about a ninth of the first and more than half of the second**, so the column's loss of 105 W/m² does not appear there.
- With the shrinking of the other clouds goes drier air below σ 0.5. Relative humidity on the globe (ten maps), 15 / 7.5 min: −0.06 / −0.05 at σ 0.87, −0.05 / −0.04 at σ 0.79, −0.04 / −0.02 at σ 0.6. Higher up it is slightly moister, up to +0.02. Vapour 22.9 → 21.3 mm (15 min pair).
- Tropical sea and land move in opposite directions in the net. The scatter by another weather was not worked out for them, so the size is uncertain.

**2. Rain and showers**

| | globe, 15 min | globe, 7.5 min | tropical sea, 15 min | tropical sea, 7.5 min |
|---|---|---|---|---|
| steps with convection [%] | 1.3 → 20.9 | 1.1 → 20.5 | 0.9 → 22.0 | 0.6 → 23.1 |
| **shower length [min]** | 30 → **208** | 16 → **121** | 23 → 165 | 12 → 94 |
| the same in steps | 2.0 → 13.9 | 2.1 → 16.1 | 1.6 → 11.0 | 1.5 → 12.5 |
| showers that end after 1 or 2 steps [%] | 92 → 62 | 93 → 65 | 95 → 70 | 97 → 72 |
| convective rain [mm/day] | 0.50 → 2.08 | 0.38 → 2.02 | 0.55 → 2.90 | 0.38 → 3.03 |
| all rain [mm/day] | 3.28 → 3.32 | 3.37 → 3.33 | 3.86 → 3.82 | 3.99 → 4.04 |
| convective cover [%] | 0.5 → 6.8 | 0.5 → 6.7 | 0.4 → 8.5 | 0.3 → 9.0 |
| total cover [%] | 57.1 → 52.6 | 56.6 → 53.5 | 59.4 → 51.8 | 57.9 → 53.9 |
| of it added by convective cloud, one step's rain | 0.2 → 3.0 | 0.1 → 2.8 | 0.1 → 3.3 | 0.1 → 3.3 |
| the same from the 2 h mean rain | 0.4 → 3.7 | 0.3 → 3.5 | 0.2 → 4.0 | 0.2 → 4.1 |

Tropical land: steps 3.2 → 17.1 % and 2.7 → 16.7 %; length 28 → 114 and 14 → 74 min; convective rain 2.07 → 4.26 and 1.70 → 4.08 mm/day.
- The amount of rain stays; who makes it changes: convective share on the globe 15 → 63 % and 11 → 61 %.
- Rain without a break over a 5-day block covers 0.7 % of the globe at most, so the shower lengths are hardly inflated by it.

**3. What stops convection now** (share of the stops, 15 / 7.5 min). Tropical sea: "no rain" 82 / 84 % (before 1 / 1), "no warming" 13 / 12 %. Tropical land: "no warming" 63 / 69 %, "no rain" 29 / 27 %. Of all steps on the globe, the trigger's 28 % went to "ran" (+19.5), "no buoyancy" (+6) and "no warming" (+3).

**4. Hadley cells** N / S [10¹⁰ kg/s]: with the trigger 18.3 / 1.2 and 17.3 / 2.1, without it 14.6 / 3.7 and 17.2 / 3.0. All changes are within the scatter (5.5 / 3.2). **60 days do not show it.**

**5. Is the trigger the whole of the step dependence?** 7.5 minus 15 min, globe:

| | with the trigger | without it |
|---|---|---|
| steps with convection | −15 % of their number (−0.21 ± 0.08 points) | −2 % (−0.33 ± 0.59 points) |
| convective rain | −23 % (−0.11 ± 0.04 mm/day) | −3 % (−0.06 ± 0.06 mm/day) |
| **shower length** | −48 % | **−42 %** |
| sunlight [W/m²] | +1.2 ± 0.8 | −0.7 ± 1.1 |
| longwave out [W/m²] | +1.6 ± 1.0 | −0.8 ± 0.5 |
| net [W/m²] | −0.4 ± 1.0 | +0.0 ± 0.8 |

- **For how much convection there is: as a share, most of it goes; in amounts this is not shown.** There is 4 to 18 times as much convection, so the same difference is a much smaller share. The change of the difference itself is within its error (rain +0.06 ± 0.08 mm/day, steps −0.1 ± 0.6 points).
- **For the length of a shower, no.** It still halves nearly with the step, in the tropical sea too (165 → 94 min), and two thirds of the showers still last one or two steps. The other on/off tests take over the stopping. That they are the cause is likely, not shown.
- **For the radiation, not to be settled:** the difference changes its sign and is of the size of its error.

**6. The prediction (8.3) against this, row by row**

| row | outcome |
|---|---|
| steps with convection: 30 % globe, 25 % tropical sea | too high: 21 %, 22–23 % |
| shower length: hours, the same in minutes at both steps | **half wrong:** 2 to 3.5 hours, but not the same |
| convective rain +1.5, all rain +0.1 | right (+1.6; 0.0) |
| exits: two thirds to "ran", the rest to "no rain" | first right; **second wrong**: to "no buoyancy" and "no warming" |
| convective cover 6–10 % | right (6.8, 6.7) |
| sunlight, convective cloud −8 (−4 to −15) | −14 to −15: edge of the range, nearly twice the guess |
| sunlight, cloud from humidity +8 | **too small by half:** +14 to +16 |
| sunlight, sum within ±5 | right |
| longwave out +2 | right at 15 min (+2.5), not at 7.5 (+0.1) |
| net within ±3 | right |
| tropical sea and land: same signs, 1.5 to 2 times | about right for the two cloud parts (1.5 to 2.2 times); **wrong for the net** (sea down, land up) |
| Hadley N a little stronger, below the scatter | below the scatter; not stronger |
| step dependence: showers and steps lose most of it; radiation not provable | **wrong for shower length**; steps only as a share; radiation right |

**Not learnt:** the climate without the trigger (prescribed sea, 60 days, one season), and whether either state is nearer to nature. The cloud constants were chosen with the trigger on.
