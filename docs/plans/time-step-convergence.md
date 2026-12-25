# Does the model's column converge as the time step shrinks, and what decides it? (question 285)

A reading. No repair, no default, no constant, no tuning. Written on 2026-12-24 before the first number of this series.
Ordered because outgoing longwave over the tropical sea changed by +3.9 ± 1.8 W m⁻² in 3-D when the step was halved (question 278, `docs/plans/rain-bursts.md`).

**Known beforehand, from question 278** (column S1 below, plain forward step, days 51–100): outgoing longwave 215.8, 242.4, 240.3, 239.4, 238.9 W m⁻² at 30, 15, 7.5, 3.75, 1.875 min; cloud cover 0.647, 0.293, 0.322, 0.335, 0.342; rain 2.68, 3.30, 3.26, 3.25, 3.24 mm/day.
So for this column the series is expected to shrink. That row is no blind test.

## 1. A point from the code that shapes the test
**The column and the globe do not mean the same by "15 min".** The column steps plainly forward: physics over Δt. The globe steps by leapfrog: physics is computed from the time level n − 1 and applied over **2 Δt**, in two interleaved chains that only the time filter ties together (`primitive/physics_step.rs`).
At 15 min the globe's physics therefore takes steps of 30 min. In question 278 the forward column at 30 min was in another, much cloudier state than at 15 min. So two ways of stepping are read:
- **F**, the column as it is;
- **L**, the globe's way in the column (test code): two levels, physics from n − 1 over 2 Δt, the globe's filter (ν 0.1, α 0.53 per step) on temperature, humidity and wind (after it the column's vapour mass is restored, as the globe restores its own); the ground takes fluxes × Δt, as in the globe.

L is the reference for all statements on the globe. It still has no dynamics: no transport, no waves, no semi-Lagrangian scheme, no diffusion, no fixers.

## 2. Columns
All L26, wind 5 m/s, sun constant, 300 days, **last 200 read**, 8 starts 0.01 K apart.

| | column | why |
|---|---|---|
| **S1** | `rce_400.toml`: sea, 2 m slab, S/4 at cos z 0.5, 400 ppm; diagnostic clouds, no fixed albedo | moist, convects; the column of question 278 |
| **S2** | S1 with the sea fixed at 290 K | moist, convected at 290 K in question 278, no feedback through the sea |
| **S3** | S1 without clouds | separates the clouds |
| **D** | S1's sun and radiation over dry land (one layer, 2·10⁵ J m⁻² K⁻¹, albedo 0.3), no water at all, dry convection | dry |
| **H** | strong-sun benchmark `ks15_s2000_p2_t21.toml` (gray, `sbm`, 1 m slab, albedo 0.35), taken at the equator: sun 2000/4 × (1 + 1.2/4) = 650 W m⁻² (`system/orbit.rs`; the first version of this plan had 600) | hot; no clouds in that benchmark. The 3 bar cases of the same benchmark have no convection, so they cannot serve here |

If a column does not convect in the noise runs (S1, S2, S3, H), it is named and replaced once: S2 by S1 with wind 2.5 m/s, H by the same benchmark at 1360 W m⁻².

## 3. What is read
Means over the last 200 days: outgoing longwave and absorbed sunlight, all-sky and clear-sky, net at the top; cloud cover, and by level; liquid and ice path; column vapour; rain, convective and large-scale; ground temperature; T, q and relative humidity by level; heating by convection, condensation, radiation and mixing by level;
showers: spacing (steps, hours), length, share of steps on.

**Limits L** ("matters"):

| | L | from |
|---|---|---|
| outgoing longwave, absorbed sunlight, net at the top, clear-sky both | 1 W m⁻² | a third of the tuning's own tolerance for the net balance, ± 3 (`docs/tuning.md`, N1); also the limit of question 278 |
| cloud cover | 0.01 | question 278; an eighth of the tuning's 0.08 (E3) |
| cloud liquid, ice | 5 % of the value, at least 1 g m⁻² | [mine] |
| column vapour | 2 % | question 278 |
| rain, total | 5 % | question 278 |
| convective share | 0.05 | question 278 |
| ground temperature | 0.2 K | [mine], about 1 W m⁻² at the top |
| any level: T, relative humidity, cloud cover | 0.5 K, 0.02, 0.02 | [mine]; the worst level counts, those above σ 0.05 are left out |

**Chance error e** of a difference: the larger of the standard error over the 8 starts and over ten 20-day blocks.

**Noise first.** Before any other step length runs: every column at 15 min, F and L, with starts 1–8 and again with starts 9–16. The two groups are equal but for the start. If their difference is beyond L or 2e > L, that quantity is marked "not judgeable" in that column, or the run is lengthened once to 900 days, for all steps alike.
The limits may be **loosened by nothing** after that; the freeze is committed before the series runs.

## 4. The series
F and L at 15, 7.5, 3.75, 1.875 min; F also at 30 min, beside it. d₁ = X(15) − X(7.5), d₂ = X(7.5) − X(3.75), d₃ = X(3.75) − X(1.875).
A scheme that is right in the limit and wrong in first order halves its difference with every halving: d₃ = d₁/4. Something done per step keeps d₃ = d₁ (or grows). The border is put at the middle in ratio, one half.

| verdict, per quantity | rule |
|---|---|
| **does not matter** | abs(d) + 2e ≤ L for all three |
| **converges** | abs(d₃) + 2e₃ ≤ ½ (abs(d₁) − 2e₁) |
| **does not converge** | abs(d₃) − 2e₃ ≥ ½ (abs(d₁) + 2e₁), and abs(d₃) − 2e₃ > 0 |
| **undecided** | else |

Beside "converges": the error left at 15 min, d₁ + d₂ + 2 d₃ (first-order rest). If it is beyond L, **15 min is too coarse for that quantity**. A jump into another state between two steps (cover changes by more than 0.2) is named as such; there the rule says little.

## 5. The cause, only for columns and quantities that matter
All in L at 15 min, one change at a time, test code only:
- **15/15** the reference; **7.5/7.5** the target; **15/7.5**: whole physics twice per step, each over half of 2 Δt, with leapfrog and filter at 15 min;
- **one scheme twice**, the others once: convection; condensation; boundary layer with the ground's exchange; dry adjustment. The clouds are a diagnosis from the state and from the convective rain of the last step: calling them twice changes nothing. In their place: clouds made from the mean convective rain of the step's two halves (with convection twice),
  and clouds made from the convective rain averaged over a fixed 2 h;
- **filter per second instead of per step:** 7.5 min with ν 0.05, and 15 min with ν 0.05.

Share s = (X(change) − X(15/15)) / (X(7.5/7.5) − X(15/15)). **Decides:** s − 2e ≥ 0.5. **Does not:** abs(s) + 2e ≤ 0.25. Else: takes part, or undecided. Shares need not add up to 1.

**Conservation before use.** Every test stepping passes a test of its own: column + ground energy residual ≤ 1e-6 W m⁻² and water residual ≤ 1e-9 kg m⁻² s⁻¹ in every step (the limits of the present column tests, `scm/tests.rs`), and with no change asked for, F is bit for bit the present column.
**If a scheme does not conserve when called twice: stop and report.**

## 6. What cannot be learnt here
The column has no dynamics: transport, waves, vertical motion, diffusion and fixers are absent. "Step of the dynamics" means here only the leapfrog with its filter. A column that converges does not prove that the globe does.

## 7. Then
List of what is written per step instead of per second, with file and line (section 9), and the design of the 3-D reading of the balance at the top (section 10). No 3-D run.

## 8. Before the first number was read
Code and tool were reviewed (`/code-review`, medium): eight findings, all right, all repaired; the noise runs made before that were not read and are made again. The main ones: the leapfrog's filter lost or made vapour; the sun of column H was wrong; for profiles every level must be judged, not only the one with the largest change; the error of a share counted the common runs twice.
Conservation: every way of stepping closes energy to 1e-8 W m⁻² and water to 1e-16 kg m⁻² s⁻¹ in every step. Over snow and ice "boundary layer twice" and "physics twice with leapfrog" are not used: there my handing of the two halves' mean flux to the ground does not close (0.16 W m⁻², melting snow), while the schemes themselves do when the halves follow each other. No column of this plan has snow or ice.

## 8a. Noise read, limits frozen (before any other step length ran)
256 cases at 15 min (the three added columns included), two equal groups of 8 starts each: **every quantity of every column is judgeable**, but for one level (S4 in F, cloud cover at σ 0.433: 2e 0.025 against 0.02); it is left out. No lengthening. The largest differences between equal groups are 0.28 W m⁻² (S1, absorbed sunlight) and 0.23 W m⁻² elsewhere; limits stay as in section 3.
But the time course showed that three columns do not serve as hoped:
- **S1 is not steady.** It warms (304 to 310 K), its cover climbs from 0.4 to 1.0, and near day 220 to 260 convection stops for good; the net balance then falls from +30 to −57 W m⁻². The mean over the window mixes two states, and the day of the change decides it. Question 278 read days 51 to 100, before that. S1 is run and shown, but **its verdicts are not counted**.
- **H does not convect**: all its rain is large-scale. Its replacement by the rule of section 2 (1360 W m⁻², 442 at the equator) does not either.
- S3 and H still warm by about 1 K per 20 days (balance +30 and +80 W m⁻²). All steps are read over the same days, so the comparison holds, but it is one of drifting columns.

A pilot at 15 min only (one start, F and L, 49 columns: sea fixed at 285 to 303 K with winds 2.5, 5, 8 m/s, with and without clouds; other suns; `out/timestep/pilot`) looked for steady columns that convect. **Three are added, none is taken out:**

| | column | at 15 min |
|---|---|---|
| **S4** | S1 with a sun of 280 instead of 340.25 W m⁻² | convects, near balance (−1 to −3 W m⁻²), 291 K |
| **S5** | S2 without clouds | convects, steady |
| **G** | H at 325 W m⁻² (S 1000 W m⁻²), so the gray benchmark physics, but no longer a strong sun | convects, near balance (+2 W m⁻²), 301 K |

This choice departs from the replacement rule of section 2 and was made after seeing F beside L at 15 min, so the size of that one difference was known; no series number was. The counted convecting columns are S2, S3, S4, S5, G. **No warm sea (295 K and more, fixed) convects in this column at any of the winds tried**; the warm tropical sea of the globe has no steady counterpart here.

## 8b. Result of the series
576 cases (72 per column; 30, 15, 7.5, 3.75, 1.875 min; `out/timestep/series.txt`), largest energy residual 6e-8 W m⁻².

**1. The showers belong to the step, not to the clock, in every column that convects.** Convection is on for one step (in L of S2 and S4 for two: one in each of the two chains) and comes back after a nearly fixed *number of steps*. Halving the step doubles the showers per day and halves the water of each:

| column, F | 30 min | 15 | 7.5 | 3.75 | 1.875 |
|---|---|---|---|---|---|
| S5: spacing in steps | 11.9 | 12.4 | 12.5 | 12.6 | 12.6 |
| S5: showers per day | 4.0 | 7.7 | 15.3 | 30.5 | 60.8 |
| S5: water per shower, mm | 0.488 | 0.243 | 0.121 | 0.061 | 0.030 |
| S3: showers per day | 2.8 | 5.5 | 11.0 | 21.8 | 43.5 |
| S4: showers per day | 3.0 | 6.8 | 13.5 | 26.9 | 53.6 |

There is no shower length or spacing to converge to. The share of steps with convection stays near 0.06 to 0.08, so the rain of a day hardly notices.

**2. The means, by the frozen rules** (d₁ = 15 min minus 7.5 min):

| column | verdict | sizes |
|---|---|---|
| D, dry | all does not matter | balance 0.03 W m⁻² |
| S5, clear, sea fixed | does not matter (10 of 11 in L); humidity at σ 0.085 converges, too coarse | longwave 0.4 W m⁻² in L |
| S3, clear, slab | radiation and rain do not matter; vapour, T_s, upper T and RH undecided in L (they shrink by 1.3 and 2.3, not clearly by 2 each time) | longwave +0.51, +0.55, +0.24 W m⁻² |
| H, hot, no convection | does not matter, but for humidity at σ 0.433: does not converge in L (0.002, −0.018, −0.010), undecided in F | |
| S4, clouds, slab | **L: longwave −4.7 ± 1.4, sunlight −2.8 ± 0.5, vapour, T_s, T converge, 15 min too coarse.** Net at the top +1.9 ± 1.1, undecided. Cover and high cloud do not converge, by small amounts (0.01, 0.02) | the largest effect 15 → 7.5 min of all counted columns |
| S2, clouds, sea fixed | does not matter from 15 to 7.5 min (longwave +0.23, sunlight +0.53, net +0.30 in L), but **sunlight, net, ice, liquid, cloud by level do not converge**: at the short end the changes grow (net +0.3, +1.0, +2.6) | |
| G, gray | same from 15 to 7.5 min (0.16 W m⁻²), then **convection dies**: in F at 3.75 min in 2 of 8 starts and at 1.875 min in all; in L at 1.875 min in 2 of 8. The dead state is about 15 K warmer at the ground | jump into another state |
| S1 | not counted | |

**3. Leapfrog at step Δt is the plain column at step 2 Δt.** Longwave of L(Δt) and F(2 Δt) agrees within 0.25 W m⁻² in the clear columns and D, H, G, and G dies at the same physics step. With clouds it is off by up to 2.7 (S4) and 2.1 (S2) W m⁻². So the globe's physics works with 30 min.

**In short:** without clouds, and while the column stays in one state, 15 min is good enough for radiation, rain and temperature. With clouds it is not proven: one of two counted columns changes its longwave by 4.7 W m⁻². Below 7.5 min some columns move into another state, and there a finer step does not lead to a settled answer.

**Weak points of this reading.**
- The 8 starts 0.01 K apart are not 8 independent runs: they follow nearly the same track (S4: longwave within 0.2 W m⁻²). The noise test in 8a therefore showed that the *starts* do not matter, not how far two states may wander. The error over 20-day blocks is the one that counts, and it is large where a column changes its state (S4 in L at 7.5 min jumps near day 180 from 210 to 217 W m⁻²).
- The size −4.7 of S4 holds part of such a jump. In the first 60 days read, before the jump, the difference is −3.1; in the last 20 days −2.5.
- The jump rule of section 4 looks at cloud cover only. It did not mark G, which has no clouds; it is marked here by hand.
- S4 resembles the 3-D number of question 278 (+3.9 ± 1.8 when halving; here +4.7 ± 1.4). That is one column of two, chosen for being steady, so it is an agreement in size and not a proof.

## 8c. Result of the cause runs (L, 15 min, one change at a time; `out/timestep/cause.txt`)
**How to read the shares.** They say something only where 15 to 7.5 min changes the quantity by more than its limit: S4 (longwave, sunlight, vapour, T_s, T aloft). S3 (vapour, T_s) is at its limit. In S2, G, H, S5 the change is far below the limit, so a share of 19 there means "this change does much more than the step does", not "it is the cause"; the table's word DECIDES is then wrong and is not used here.
"Condensation twice" and "dry adjustment twice" are bit for bit the reference in every column where they were run. Checked with a counter in S4: both are called twice, but the second call never changes a temperature, because each scheme does its whole adjustment in the first. **So this zero does not clear them of working per step**; the test cannot see it.

S4, 15 min, change against 15/15:

| change | longwave | sunlight | net | T_s | share of the longwave change |
|---|---|---|---|---|---|
| 7.5/7.5 (the target) | +4.7 | +2.8 | −1.9 | −0.72 | 1 |
| whole physics twice, leapfrog and filter at 15 min | +4.9 | +3.2 | −1.7 | −0.65 | **1.03 ± 0.03** |
| 7.5 min, filter strength per second (ν 0.05) | +4.3 | +2.5 | −1.8 | −0.61 | 0.91 ± 0.16 |
| 15 min, ν 0.05 | −1.0 | −0.7 | +0.3 | +0.11 | −0.20 ± 0.07 |
| boundary layer twice | +6.4 | +3.6 | −2.8 | −1.18 | 1.35 ± 0.30 |
| convection twice | −4.6 | −8.2 | −3.6 | −2.81 | −0.98 ± 0.72 |
| clouds from the convective rain averaged over 2 h | −44.6 | −47.2 | −2.6 | −12.7 | (another state, no convection) |

1. **It is the step of the physics, not of the leapfrog or its filter.** Physics twice at 15 min gives the 7.5 min result in S4 (all seven quantities) and in S3; the filter gives at most a fifth, with the opposite sign.
2. **No single scheme can be named.** The boundary layer called twice moves S4 the right way and too far; in S2 and S3 it does not reproduce the step. Convection called twice explains S3 (0.88 and 0.91) but moves the radiation of S4 the wrong way. The schemes react to each other within the step.
3. Part of S4's change is a change of state: at 15 min both chains rain in the same shower for the whole run (length 2 steps), at 7.5 min and with physics or boundary layer twice they fall out of step near day 200 (length 1). Before that the difference is already 3 W m⁻².
4. **The largest effect is one the series cannot show (question 287: open, reading only, no repair proposed).** The convective cloud is made from the rain of the single step, by a logarithm. It therefore exists only in the 6 to 8 % of steps in which convection is on, and that share does not depend on the step (8b). Made from the same rain averaged over 2 h it is there most of the time, and thinner. In S2 (sea fixed, convection goes on) this changes longwave by **−41** and sunlight by **−98 W m⁻²**; in S1 and S4 it cools the ground by 20 and 13 K, and in S4 convection ends.
   On the globe the effect should be smaller: there only 11 % of the rain over the tropical sea is convective (question 278). How much smaller is not known.
   So "the mean does not change with the step" does not mean "the mean is right": both 15 and 1.875 min have the same on-off pattern. The cloud numbers of the model were tuned with this pattern, so an averaged rain would need a new tuning. The 2 h are my test value, not a proposal.

## 9. Written per step instead of per second (list only, nothing repaired)
Paths under `crates/toyclim-core/src`. "Per step" = the result over a day depends on how many steps the day has.

| what | where | what follows |
|---|---|---|
| Convection is switched on and off anew each step: buoyancy, the drying sign, the heating sign, the humidity trigger; no memory | `physics/convection.rs` 410, 429, 444, 448 | showers one step long, a fixed number of steps apart (8b). The adjustment itself is per second (468, 469) |
| Convective cloud from the rain of this one step, through ln(1 + P) | `physics/clouds/mod.rs` 240–245, used at 375 | cloud blinks with the switch (8c, point 4) |
| Dry adjustment, complete in one step | `physics/convection.rs` 47–71 | no time scale |
| Large-scale condensation, all supersaturation in one step | `physics/condensation.rs` 307 | no time scale; usual in models of this kind |
| Melting of falling snow, limited by the layer's heat in one step | `physics/condensation.rs` 366 | no time scale of its own |
| Rain evaporation, bounded by the room to saturation in one step (off by default) | `physics/rain_evaporation.rs` 131; `physics/rain_evaporation_ifs.rs` 183, 215 | matters only when the bound is reached |
| Boundary layer: exchange from the start of the step, sea roughness from the friction velocity of the step before, then an implicit solve over the step | `physics/boundary_layer.rs` 211, 264 | first-order error, shrinks with the step; largest where the wind or stability changes fast |
| Snow melt bounded by the snow there is in one step | `surface/mod.rs` 465 | a limit, harmless |
| **Time filter: strength ν per step**, spectral fields and grid humidity | `time/leapfrog.rs` 27–32; `primitive/mod.rs` 498–531; default ν 0.1 in `config/blocks.rs` 176 | twice as much smoothing per day at half the step |
| Vapour mass restored after the filter, by one factor for the globe | `primitive/mod.rs` 538–545 | moves vapour between places, each step |
| Air mass, negative humidity, and humidity mass after transport: fixed every step | `primitive/mod.rs` 268, 566, 569; `primitive/sl_step.rs` 44, 77 | the size per step was not read here |
| Humidity transport interpolates between grid points every step, with a cap at the neighbours' values | `primitive/semi_lagrangian.rs` 149–188 | numerical smoothing grows with the number of steps; **the one item where a shorter step can be worse** |

Per second or implicit, so not on the list: horizontal diffusion (`spectral/ops.rs` 33–43), sponge (`physics/damping.rs` 54), the convection's time scale.
The last three rows cannot be tested in a column.

## 10. Design of the 3-D reading (ordered by the coordinator on 2026-12-24 as written; limits frozen then)
**Question.** Does the globe's balance at the top change between 15 and 7.5 min by an amount that matters for the tuning?

**Run.** One, T42, the case of the gate (`cases/bench/q56/t42_earth_default.toml`) with `dt = "7.5min"`, nothing else changed; start from the restart of `out/q56/t42_gate_x81` (read only), converted by `tools/restart_regrid.py --dt-src 15min --dt-dst 7.5min` (keeps the calendar). 30 days thrown away, then 365 read, against years 2–6 of the gate at 15 min.
First a control: the frozen binary at 15 min must repeat the first 2 days from that restart bit for bit.

**Why a year and not 90 days in two seasons.** For whole years the scatter is known (`earth-ladder-ranges.json`); for seasons it is not, and the only restart is at one date.

**Read.** Net at the top (every step, `diagnostics.csv`); outgoing longwave, absorbed sunlight, both clear-sky, both cloud effects, cover, cloud water, vapour, rain in its two parts (6-hourly maps, as in the gate); by latitude band and for sea between 20° S and 20° N; cloud, T and RH by level; the corrections of the fixers per day.
The gate has no cloud by level. For that and for the fixers a 15 min twin of 60 days with the same output is needed.

**Error.** The five gate years give net 2.92, 2.98, 2.90, 2.81, 2.59: mean 2.84, standard deviation 0.15. One new year against their mean: ± 0.46 (95 %, t with 4 degrees of freedom). Longwave has nearly the same range (0.40), absorbed sunlight about twice (0.73).

**Limits**, d = net(7.5 min) − 2.84:

| | rule | from |
|---|---|---|
| does not matter | abs(d) + 0.46 ≤ 1 W m⁻² | a third of the tuning's tolerance, as in section 3 |
| **matters: leaves the tuning's window** | d − 0.46 ≥ +1.18, or d + 0.46 ≤ −4.82 | N1 in `docs/tuning.md`: −1.98 to +4.02 W m⁻². The gate sits near the upper edge, so the room upwards is small |
| noticeable | between | tuning needs the step fixed and written beside it |

Longwave and sunlight are judged apart with the 1 W m⁻² rule too: in S4 they changed by 4.7 and 2.8 and cancelled in part.

**Cost** (3 threads, from the runs of question 278 at 7.5 min: 20 days 21 min, 65 days 53 min; crowded machine 65 days 3 h 40): 395 days at 7.5 min = **5.5 to 7 h, on a crowded machine up to 22 h**; twin of 60 days about 0.5 h, control minutes.

**Known gap.** Two steps show a difference, not convergence. A third, 3.75 min, would cost 11 to 14 h; to be decided after the first. And 7.5 min has the same blinking clouds (8c, point 4), so a "does not matter" would not say that the clouds are right.

## 11. The ordered run: additions, and how they are read (written before any number)
Ordered additions: output only, the state must stay the same bit for bit. Three new keys, all off by default, for any planet:
- `[climatology] step_stats`: from **every step**, in blocks of 5 days, per cell: share of steps with convective rain, share with convective cloud, showers begun, showers ended by length (1, 2, 3–4, 5–8, 9 or more steps), and plain means of chosen fields.
- `[clouds] conv_probe = "2h"`: the cloud scheme diagnoses each column twice more, without convective cloud and with the convective cloud made from a running mean of the convective rain (memory 2 h, last known top), and the radiation is solved once more for each. Nothing goes back into the model.
  The older `cre_split` already gives a call without the convective cloud, but with the cloud water of the full cloud in low layers; the new call is exact there. Both are written.
- `[convection] exit_probe`: which test stopped the convection, in the order of the code: no buoyancy; P_q ≤ 0 (no rain); P_T ≤ 0 (no warming); humidity trigger; or it ran.

Cases `cases/bench/timestep/year_7.toml` and `twin_15.toml`, made from the gate's case; tool `tools/globe_step_year.py`. Start: the gate's restart (day 2191.5), for 7.5 min converted as in question 278.

| read | from | says | does not say |
|---|---|---|---|
| **1. Net at the top**, 7.5 min, days 2221.5–2586.75, against gate years 2–6 | every step | the verdict of section 10 | which part of the model does it; whether a still shorter step would change it again |
| **2. Fields**: longwave, sunlight, clear-sky, cloud effects by band, with the 1 W m⁻² rule; cover, water, vapour, rain, levels as information | 6-hourly maps, 5-day snapshots by level | where the change sits | errors come from five years only, each from 73 snapshots, so they are upper estimates; net on the globe is judged by read 1 alone; in single regions the error of sunlight comes from its share of the clear-sky sunlight, because the snapshots, all at 00 UTC, see the sunlit half drift over the years; with about 50 values some pass a limit by chance |
| **a. Showers** at 15 and 7.5 min, days 2200–2250, and the whole year at 7.5 | every step | whether the globe's showers too belong to the step; how often convective cloud exists | nothing on the radiation |
| **b. Convective cloud's part** of longwave, sunlight and net: the model's call minus the call without that cloud; same days, both steps; the year at 7.5 | every step | how much of the balance hangs on the blinking cloud, and whether that part changes with the step | not what the model would do without that cloud: temperature, vapour and rain would answer |
| **c. The same cloud from the 2 h mean rain**, minus the model's call | every step | the first push on the balance if the cloud followed the mean rain | **no climate and no proposal.** Convection does not feel the changed clouds here; in the column it answered strongly, and in one column stopped. 2 h is a test value, and the cloud numbers were tuned with the present cloud |
| **d. Which test stops the convection**: share of all steps, and of the stops | every step | see below | only the first test that fails is counted: a column stopped by "no rain" may fail the trigger too. Not what would happen without a test |

b and c are differences between calls on the same air in the same step, so weather does not blur them; the error is twice the standard error over the 5-day blocks (10 for the pair). They have no pass or fail; more than 1 W m⁻² on the globe is called "as large as the limit of section 3".
The pair's two runs drift apart within days, so for a to d 50 days show the size, not small differences; the seasons outside December to February are covered at 7.5 min only.

**Reading of d.** A *stop* is a step without convection whose own leapfrog chain had it two steps before. The step right after a shower does not serve: its physics starts from the level before the rain and has not seen it. "Mostly" = more than half of the stops over the tropical sea, at both step lengths; otherwise "mixed".

| the stops are mostly by | question 278 (showers of one step) | question 287 (cloud from one step's rain) | question 289 (two switches) |
|---|---|---|---|
| **humidity trigger** | the column's cause is at work on the globe too | the cloud blinks because of the trigger; a mean over the rain would treat the result, not the cause | switch A stops the showers; mixing without rain at P_q ≤ 0 would not act in these pauses |
| **no rain (P_q ≤ 0)** | the globe's showers end otherwise than the column's: the drying used up the rain | the cloud ends with the rain as the scheme is built | switch B stops them; Frierson's mixing without rain would act just here |
| **no buoyancy** | the shower used up its own instability, as the published scheme also would | as before | neither switch |
| **no warming (P_T ≤ 0)** | the frozen criterion `deep_requires_pt` stops them | as before | neither A nor B; Frierson's own criterion |
| **mixed** | no single cause on the globe | – | the two switches must be judged region by region |

The share over **all** steps answers another thing: what keeps convection off where it is off. Much "no buoyancy" there is normal (cold and dry regions) and says nothing about the showers. Much "no rain" over the subtropical sea would fit the missing cumulus clouds (switch B), but would not prove it.
No result of d is a reason to change a default.

Small departures from section 10: the window is 365.25 days, a model year like the gate's, not 365; the showers and clouds need no 15 min year.

**Controls before the year, done 2026-12-24** (`out/globe-step`, `tools/globe_step_year.py same`; the controls ran with the binary of 5eef70d):

| control | compared | result |
|---|---|---|
| new keys on against off, 15 min, 2 days from the gate's restart | 1951 arrays (every step, restart), 192 rows of the table; the first four blocks of the physics memory apart | **the same bit for bit** |
| new keys on against the run of question 278 (older frozen binary) | 1728 arrays of 9 output fields, 192 rows | **the same** |
| all keys off, gate's case from its cold start, 5 days, against main's frozen binary of question 278 | 278 arrays with restart | **the same** |
| the same against **the gate's own saved day 5** | 54 arrays | **different** (T by up to 2 K) |
| the gate's **own old binary** (2026-12-17) against the gate's saved day 5 | 54 arrays | the same |

- **So today's main no longer repeats the gate bit for bit.** Not an effect of this branch. Saved at every step, old and new binary agree after step 1; after step 2 they differ in the last digit of the saved single-precision numbers (1·10⁻⁷), then convection's switches make it grow. That is the size of round-off, not of a changed formula; which change did it was not looked for.
  The ladder's tool knew it already ("made after a rebuild, so another course of the weather"). For the reading it means: the year is another course of the weather, which the error from the gate's five years covers. The twin at 15 min runs with the new binary.
  The coordinator, 2026-12-24: the run goes on; the vegetation folder's worker traces the change. **For the trace** (P = `/home/blue-whale/Projects`):

  | binary | commit | sha256 | threads | day 5 against the gate |
  |---|---|---|---|---|
  | `P/ToyClimateModel/out/q56/toyclim_new` | 6e2bdde511f5-dirty | 4f712c5e6a12 | gate 8, repeat 3 | the same |
  | `P/ToyClimateModel/out/q56/toyclim_defaults` | e1153d64ab0a | a8949e9b930e | 3 | not run for 5 days; the reference of the 3 h below; `toyclim_view` (e1153d64ab0a-dirty) equals it there |
  | `P/tcm-wt-physfix3/out/bursts/toyclim_main` | 847eb37dba95 | 5cb135557f3f | 3 | different |
  | `P/tcm-wt-physfix3/out/globe-step/toyclim_control` | 5eef70d4ebe9 | 2ceeb5bee156 | 3 | different, equal to `toyclim_main` |

  So the change lies between e1153d64ab0a and 847eb37dba95. Commands, from `P/tcm-wt-physfix3/out/globe-step/cwd` (links to `reference` of the main folder and to the cases of this branch) with `RAYON_NUM_THREADS=3 RUST_LOG=warn OPENBLAS_NUM_THREADS=1`:
  `BINARY run --config cases/bench/q56/t42_earth_default.toml --out OUT --length 5day` (`toyclim_new`: `cases/bench/q56/t42_gate_x81.toml`, the same numbers written out), then `python3 tools/globe_step_year.py same P/ToyClimateModel/out/q56/t42_gate_x81 OUT`.
  Step by step: `BINARY run --config ../early.toml --out ../early_NAME --length 3h` (the default case with output of 11 fields at every step); compare `fields/*_000001.npy` (equal) and `*_000002.npy` (first difference, T 1·10⁻⁷ of the largest value).
- **Review (medium): three findings.** Two on `same` (restarts of different steps compared; missing files passed over in silence): right, repaired. The third (error of longwave and sunlight taken from snapshots, too large): right in the matter, said beside the number now; its figures were not (0.40 and 0.73 in section 10 are the ranges of the five years, not ± errors).
- Found while testing the tool on the gate itself: the drift of the sunlit half named in the table above.

**Rules of the run**: at most 4 threads, up to 8 if the machine is otherwise idle; at most 23 h; stop below 10 GB free disk; end marker with the exit code. If it is cut or ends non-zero: stop and report. No second run after the result.

**Started 2026-12-24 21:25:12**, after the controls and the review. Binary of 5eef70d, sha256 2ceeb5be…1caab5; case `year_7.toml` (sha256 f199b899…689d74), then the twin `twin_15.toml` (96211673…7e24f82). 6 threads; its own process is held to 4 processors while the machine's load is above 16. All in `out/globe-step` (`run.sh`, `run.log`, `year_7.done`, `twin_15.done`).

## 12. Result of the year at 7.5 min (read once, 2026-12-25)
**Exit code 0** for both runs: the year 21:25 to 03:23 (75,888 steps), the twin 03:23 to 03:40. Largest Courant number 0.43 and 0.70. Full output of the tool: `out/globe-step/reading.txt` (local).
**The year and the gate are different courses of the weather** (section 11, controls). Only differences beyond the year-to-year error count.

**1. Net at the top [W m⁻²]: 2.49 at 7.5 min, 2.84 at 15 min; d = −0.35 ± 0.46. Verdict by the frozen limit: does not matter** (0.81 ≤ 1). The room of the tuning window is −4.82 to +1.18.

**2. The parts: undecided, and not nothing.** Globe, change ± year-to-year error:

| | 15 min | 7.5 min | change | verdict (1 W m⁻²) |
|---|---|---|---|---|
| outgoing longwave | 240.4 | 241.6 | **+1.27 ± 0.54** | undecided |
| absorbed sunlight | 243.5 | 244.5 | +0.95 ± 0.93 | undecided |
| clear-sky longwave | 263.8 | 264.5 | +0.70 ± 0.44 | undecided |
| clear-sky sunlight | 289.2 | 289.4 | +0.12 ± 0.38 | does not matter |
| clouds on longwave | 23.4 | 22.9 | −0.57 ± 0.22 | does not matter |
| clouds on sunlight | −45.7 | −44.9 | +0.82 ± 0.83 | undecided |

- The longwave change is larger than its error; only whether it reaches 1 W m⁻² is open. **Part of the good net is two changes that cancel**, as in the column (S4).
- **20° S to 20° N: outgoing longwave +3.0 ± 0.9 and clear-sky longwave +1.5 ± 0.3: "changes".** Sunlight +2.7 ± 1.9, undecided. Over the tropical sea alone both change: +2.8 ± 1.3 and +4.1 ± 1.8. Outside the tropics one value of the bands passes, sunlight north of 60° N (+2.1 ± 0.9); with so many values one may be chance.
- Information, no verdict: relative humidity 0.01 lower between σ 0.27 and 0.6 (globe, −0.014 ± 0.003 at σ 0.37), 0.02 to 0.03 over the tropical sea, and cloud there 0.01 less. Cloud water −2.4 % (globe), −8 % (tropical sea). All rain +1.9 %; **convective rain −20 %** (0.51 to 0.41 mm/day), the rest is taken over by rain at the grid scale.
- Moved by the fixers: 0.033 mm/day against 0.029 to 0.031, slightly more.
- **Added after the reading, information only:** the twin and the year over the same 50 days, same binary: longwave +1.6 ± 1.0, sunlight +1.2 ± 0.8, convective rain −0.11 ± 0.04 mm/day. Same signs and sizes, so not an effect of the older gate binary.

**3. a. Showers on the globe belong to the step too.**

| tropical sea, days 2200–2250 | 15 min | 7.5 min |
|---|---|---|
| steps with convection = steps with convective cloud | 0.90 % | 0.64 % |
| mean length | 1.55 steps = 0.39 h | 1.54 steps = 0.19 h |
| showers of 1 or 2 steps | 94 % | 97 % |
| showers per day | 0.55 | 0.80 |
| water of each | 0.99 mm | 0.48 mm |

  Globe: 2.0 and 2.1 steps, 0.78 and 0.37 mm. Length in steps stays, in hours it halves; there are not twice as many, so less convective rain falls.

**b. Convective cloud's part** (call minus call without it, globe): net −0.49 ± 0.03 at 15 min, −0.33 ± 0.04 at 7.5 min on the same days, −0.40 over the year. Below 1 W m⁻². It changes with the step by +0.16 ± 0.05 (longwave −0.06, sunlight +0.23). **So the blinking cloud explains directly only a small part of the changes in 2.** Largest over tropical land: −2.3 and −1.5.

**c. The same cloud from the 2 h mean rain**, minus the present one, instantaneous (globe): longwave +0.65, sunlight −2.38, **net −1.73 ± 0.10** at 15 min; −1.63 ± 0.12 at 7.5 min. As large as the limit of section 3; over tropical land −6.5. Hardly dependent on the step, as an average should be. **A first push, no climate and no proposal** (section 11).

**d. Which test stops the convection** [%]:

| | stops, tropical sea, 15 / 7.5 min | stops, globe | all steps, tropical sea |
|---|---|---|---|
| **humidity trigger** | **98.7 / 98.2** | 79 / 83 | 28 / 29 |
| no rain (P_q ≤ 0) | 1.1 / 1.5 | 0.4 / 0.4 | **69 / 68** |
| no warming (P_T ≤ 0) | 0.2 / 0.3 | 9 / 10 | 0.3 / 0.4 |
| no buoyancy | 0.0 / 0.0 | 11 / 7 | 1.4 / 1.7 |
| it ran | – | – | 0.9 / 0.6 |

By the table fixed before (section 11), the first row applies:
- **278:** the column's cause, the trigger, is at work on the globe too. **287:** the cloud blinks because of the trigger; a mean over the rain would treat the result. **289:** switch A ends the showers; a mixing without rain (switch B) would not act in these pauses.
- Over **all** steps the picture is the other one: over the tropical sea convection is off two thirds of the time because the adjustment would give no rain. That fits the missing cumulus clouds (switch B), and does not prove it.
- Only the first failing test is counted, and it does not say what would happen without the test.

**What the result does not say.** Two steps show a difference, not convergence. 7.5 min has the same blinking clouds, so "does not matter" for the net does not say that the clouds are right. One year; sea temperatures are prescribed, so the sea cannot answer the changed parts.
