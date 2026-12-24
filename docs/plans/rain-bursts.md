# Rain in single-step bursts: which part of the code sets the period, and does it happen in 3-D? (question 278)

A reading. No repair, no constant and no default changed. Method and limits written on 2026-12-24, before the first number of this reading.

**Known beforehand** (`radiation-interval-build`, column over a 2 m deep sea, radiation at every step, days 51–100): rain comes in single steps of about 52 mm/day every 14 steps, at 15 min (3.5 h) and at 7.5 min (1.8 h) alike.
Mean rain 3.30 and 3.26 mm/day, outgoing longwave 242.4 and 240.3 W m⁻², cloud cover 0.293 and 0.322.

## 1. Read in the code first (no run)
- **Order in a step:** radiation, ground and boundary layer, dry adjustment, convection (simplified Betts–Miller), large-scale condensation, fall of rain, cloud diagnosis. Each sees what the one before it left.
- **Convection** relaxes with a fixed time τ = 2 h, never tied to the step. It acts only if four conditions hold: CAPE > 0, P_q > 0, P_T > 0 (`deep_requires_pt`), and the mean relative humidity above 0.85 both in the boundary layer (σ ≥ 0.9) and
  in the layer above (0.77–0.9) (`bl_trigger_rh`). There is no memory of having been on, and no lower threshold for switching off. While on it dries towards 70 %, i.e. away from the threshold.
- **Large-scale condensation** removes all supersaturation in one step (tied to the step). So does the dry adjustment.
- **Limits per step:** none in convection or condensation.
- **The column model steps plainly forward**, with one time level and no time filter. The bursts were found there, so the leapfrog cannot be needed for them. The 3-D model takes the physics from the level n − 1 and applies it over 2 Δt.

**Hypothesis, from this reading (not a finding).** A switch without memory: evaporation and cooling fill the column at a rate per second until the trigger is passed; one step of convection (removing an amount in proportion to Δt / τ) brings it below the trigger again. The rate while on does not depend on Δt.
Then each event lasts one step, and the period in steps = rate while on / mean rain. Predictions that can fail: (P1) event length 1 step and the same rate at every Δt; (P2) period in steps in proportion to 1 / τ: about 28, 14, 7, 3.5 for τ = 1, 2, 4, 8 h; (P3) without the humidity trigger the scaling with the step goes away.

**Literature.** Williamson (2013, QJRMS 139, 548, doi:10.1002/qj.1992): only the abstract could be opened. Convection with time scales of 1 h and 30 min leaves supersaturation at a 5 min step; the cloud-water scheme, "not constrained by a time-scale", removes it, and strong grid-scale storms form.
Gross et al. (2017, arXiv:1605.06480, opened) name the cause: "a sensitivity to the ratio of parameterization time scales which changes with time step". That is candidate E below. An on/off switch as in the hypothesis is not described in what I could read.

## 2. Column
Base: `cases/bench/p3_rce/rce_400.toml` with the diagnostic clouds and without the fixed albedo (as C6), 100 days, last 50 read, 8 starts 0.01 K apart. Every step is written: rain by scheme, CAPE, the convection's indicators, cloud, longwave, and T and q of all layers.

**An event** = consecutive steps with convective rain. Read: event length and mean spacing of starts (steps, hours), rate while on, share of rain in one-step events, share by scheme; autocorrelation of rain by lag; for every layer the sawtooth of q and T
between events (mean over events, range as a share of the layer's mean); the relative humidity of the two trigger layers around an event.

| test | what is changed, singly | candidate |
|---|---|---|
| S | step 30, 15, 7.5, 3.75, 1.875 min | base |
| all below at 15 and 7.5 min | | |
| A1 | `bl_trigger_rh` 0; 0.70; 0.80 | the switch |
| A2 | `deep_requires_pt` off | the switch's other condition |
| A3 | τ 1, 4, 8 h | period against the rate while on |
| B | dry adjustment left out (test code) | adjustment done in one step |
| E | large-scale condensation left out (test code) | condensation taking over |
| R | radiation held from the start (`interval`) | clouds and radiation in the loop |
| C | clouds left out | the same |
| T | sea fixed at 290, 295, 300, 305 K | |
| Q | sea fixed at 300 K, radiation held as computed for air starting at 290 and at 310 K | prescribed cooling |
| W | wind 2.5 and 10 m/s | rate of refilling |

Leapfrog (D): settled by the code reading, see above; a limiter per step: none found to switch off.

**Counted in steps?** r = spacing in hours at 7.5 min / at 15 min. r ≤ 0.6: with the step. r ≥ 0.9: in seconds. Between: partly. Convection on in ≥ 90 % of the steps: no bursts.
**A cause is named** if changing it alone turns "with the step" into "in seconds" or "no bursts", and no other single change does. More than one: all are named as needed together. None: "not found".

**Does the mean climate of the column depend on the step?** Each step against 1.875 min: d, with e = the larger of the standard error over the 8 starts and over five 10-day blocks. Yes: |d| − 2e > L; no: |d| + 2e ≤ L; else undecided.
L: rain 5 % [mine], column water 2 % [mine], cloud cover 0.01, outgoing longwave 1 W m⁻² (the last two from the radiation-interval plan).

## 3. 3-D
Gate Earth T42 (`cases/bench/q56/t42_gate_x81.toml`, without stations and climatology), binary of main, from the saved end of the gate run (read only). Four runs of 20 days, 3 threads: 15 min; 7.5 min; and each once more with the temperature changed by 1e-8 of itself.
The start for 7.5 min is made with the project's own `tools/restart_regrid.py` (T42 to T42: previous time level interpolated, calendar kept). Read: days 6–20, every step, single cells: all-sea points, 20° S–20° N. No area mean before the analysis.

- **Events**, for convective and for large-scale rain apart: steps with more than 1 mm/day. In the leapfrog a pair of steps sees nearly the same state, so **a short event = at most 2 steps**; the share in events of exactly one step is given too.
- S = share of the convective rain that falls in short events. W = mean time between event starts in hours, over all points; ratio r = W(7.5) / W(15).
- Autocorrelation of the rain of single points at lags of 1–64 steps, averaged over points with more than 1 mm/day in the mean; H = first lag (hours) with a value below 0.5 of that at lag 1 step.
- e of any difference: standard deviation of the 6 block differences (2 pairs × 3 blocks of 5 days) / √6.

| verdict | rule |
|---|---|
| **"it does it too"** | S ≥ 0.5 at both steps, and r + 2e ≤ 0.71 (nearer to 0.5 than to 1) |
| **"it does not"** | S ≤ 0.25 at 15 min, or r − 2e ≥ 0.71 |
| **undecided** | else |

**Does the 3-D rain depend on the step?** Mean over the same sea points, 7.5 against 15 min: rain (L 5 %), convective share of the rain (L 0.05 [mine]), cloud cover (0.01), outgoing longwave (1 W m⁻²); verdict as in section 2. "Yes" for the rain or its convective share = stop and report at once.
If 2e > L, 20 days cannot settle it: said so, with the length that would, and nothing longer is run. A halved step also changes the time filter's strength per hour and the dynamics, so a difference is not shown to come from convection.

## 4. What could rest on it
What is known to rest on convective rain, on its share of the rain, on clouds made by it, or on a comparison of runs with different steps. Not a statement that any of it is wrong.

*Compared across different steps (first in rank):*
- Merlis & Schneider at T42: the fast run at 10 min against the slow one at 15 min; Kaspi & Showman runs at 5, 10 and 20 min against each other;
- every T21 (20 min) against T42 (15 min) comparison with moist convection: test worlds, slab Earth, gate; the T21 state carried to T42;
- column of radiative–convective equilibrium (`cases/bench/p3_rce`, 30 min) beside 3-D runs at 15 or 20 min. It has fixed albedo and no clouds, where no step dependence was seen between 15 and 7.5 min; 30 min was not read without clouds;
- the plan "radiation less often" (C6): its reference had these bursts.

*One step throughout; differences between the runs stay valid, absolute values carry the condition "at this step":*
- convective share of the rain (sheet C, regional tables, the water budget by process of the driest class);
- both forms of rain evaporation (ladder steps 3a and 3b), non-linear in the rain rate; the earlier verdict "main cause" carries the same condition. Large-scale rain, which these forms act on most, does not come in bursts in 3-D;
- convective cloud cover, which is computed from the rain of the single step, and with it albedo and outgoing longwave of the frozen Earth; the cloud tuning was done with it;
- daily or 6-hourly samples of rain and of convective activity (time of day, wet days): a snapshot catches a burst or misses it; use means over every step;
- worlds with other pressure or gravity (0.3 bar: question 91; `release_cape`) and the locked planets, where convection carries more of the rain: not read here.

*Little touched:* the sea step of the ladder; dry and gray runs without this convection; column water and mean rain of the column between 15 and 1.9 min.

## 5. Result (2026-12-24)

**Column: the period is set by the convection's humidity trigger. No counter of steps exists in the code.**

| step [min] | period [steps] | period [h] | rate while on [mm/day] | mean rain [mm/day] | cloud cover | outgoing longwave [W m⁻²] |
|---|---|---|---|---|---|---|
| 30 | 16.6 | 8.31 | 42.8 | 2.68 | 0.647 | 215.8 |
| 15 | 13.9 | 3.47 | 45.2 | 3.30 | 0.293 | 242.4 |
| 7.5 | 14.1 | 1.76 | 45.4 | 3.26 | 0.322 | 240.3 |
| 3.75 | 14.2 | 0.89 | 45.5 | 3.25 | 0.335 | 239.4 |
| 1.875 | 14.3 | 0.45 | 45.5 | 3.24 | 0.342 | 238.9 |

(The "52 mm/day" known beforehand was the size of the strongest steps; the mean rate while on is 45.)

- 96–99 % of the rain is convective, and every event lasts exactly one step. Humidity of the two trigger layers climbs to 0.85, one step of convection takes about 1.4 points off it at 15 min (0.7 at 7.5 min), and the climb starts again. The sawtooth is largest at σ 0.93 for humidity (2.7 % of q) and at σ 0.31 for temperature (0.22 K); both halve with the step.
- **Trigger (A1): the only single change that ends the bursts.** Off, or at 0.70: convection at every step. With clouds the column then falls into a cold overcast state (286 K), so the test was repeated without clouds (*added after the first reading*): 301.2 K, steady rain, 3.921 and 3.923 mm/day at 15 and 7.5 min. At 0.80 the bursts stay.
- **Convection time τ (A3): sets the number of steps, not the scaling.** 32.5 / 27.8 steps at 1 h (15 / 7.5 min), 7.1 at 4 h, 3.7 at 8 h; predicted 28, 7, 3.5. That the period in steps equals rate while on / mean rain is arithmetic for one-step events, no evidence.
- **Not the cause; bursts and scaling stay (r 0.43–0.51):** P_T condition off, dry adjustment left out, large-scale condensation left out, radiation held, no clouds, wind 2.5 m/s, sea at 290 K, the cooling of 310 K air. Leapfrog: not needed, the column has none. Williamson's mechanism (condensation taking over) is not it: without condensation nothing changes.
- **No answer from six cases:** sea fixed at 295, 300 and 305 K, cooling of 290 K air and wind 10 m/s never convect (all rain large-scale), nor does the *added* reference humidity of 0.80 or 0.85. Why was not looked into. At 305 K their rain differs between the steps (2.07 and 3.41 mm/day).
- **Means against 1.875 min.** Rain and column water do not depend on the step at 15 min and below, by the limits. Cloud cover (−0.049 ± 0.029) and outgoing longwave (+3.5 ± 1.2 W m⁻²) do at 15 min, and at 7.5 min (−0.021 ± 0.009; +1.5 ± 0.3).
  At 30 min all four do: the column sits in another, cloudier state. Without clouds, longwave at 15 and 7.5 min agrees within 0.13 W m⁻², so the dependence goes through the clouds.

**3-D, tropical all-sea points (1160), days 6–20, two pairs: "it does it too", for the convective rain.**

| | 15 min | 7.5 min |
|---|---|---|
| convective rain in events of at most 2 steps (S) | 0.888 | 0.856 |
| … of exactly 1 step | 0.45, 0.48 | 0.48, 0.49 |
| time between event starts | 9.6, 8.6 h (38, 34 steps) | 4.7, 4.8 h (38, 38 steps) |
| median | 2.75, 2.5 h | 1.1, 1.1 h |
| all rain in events of at most 2 steps | 0.02 | 0.02 |
| lag at which the autocorrelation has halved, all rain | 12 h | more than 8 h |

r = 0.50 ± 0.04 (limit 0.71). The spectrum of the convective rain has the same shape in steps at both step lengths (*added after the first reading*); in hours it moves by the factor two. No single 14-step period: waiting times are spread, half of them below 12 steps.
**Convection makes only 11 % of the tropical sea rain in this model, the other 89 % is large-scale rain in long events (6 to 9 h on average). The rain as a whole does not come in bursts.**

| mean, 7.5 against 15 min | 15 min | difference | limit | depends on the step? |
|---|---|---|---|---|
| rain [mm/day] | 4.39 | −0.39 ± 0.35 | 0.22 | **undecided** |
| convective share | 0.112 | −0.013 ± 0.016 | 0.05 | no |
| cloud cover | 0.589 | −0.021 ± 0.019 | 0.010 | undecided |
| outgoing longwave [W m⁻²] | 267.1 | +1.3 ± 1.7 | 1.0 | undecided |

**20 days cannot settle the means.** The six rain differences run from −1.12 to +0.01 and the best estimate (−9 %) lies beyond the limit, so this is no all-clear. If it is that large, about 65 scored days per run would show it (two pairs, about 4 h on 3 threads); not started.

**Limits of this reading.** One season (January), prescribed sea, one resolution. The six block differences are treated as independent, which they are only roughly. That the trigger is also the cause in 3-D was not tested; only the column shows it. The start at 7.5 min has an interpolated previous time level; five days are dropped for it. A halved step also changes the time filter per hour and the dynamics.

## 6. The longer pair: method, fixed before it runs (2026-12-24)

**An extension after a result was seen.** Section 5 gave rain −0.39 ± 0.35 mm/day, undecided, and the coordinator then ordered a longer run. So it is judged on new days only, once and final: **undecided again stays undecided, no third run**; the limitation then carries the estimate with its error.

- The four runs of section 3 go on from their own saved ends (day 20), same binary, same cases, only fewer fields written: 65 more days, days 21–85, all scored, every step. Season: 21 January to 26 March (with the first part: January to March). No days dropped, since the runs are not restarted.
- Same 1160 points, same four rows, same limits (rain 5 % of the 15 min mean, convective share 0.05, cloud cover 0.01, outgoing longwave 1 W m⁻²), same words: yes if |d| − 2e > L, no if |d| + 2e ≤ L, else undecided. **The rain decides the headline.**
- d: 7.5 min minus 15 min, mean over the two pairs and all new days. e: with 65 days blocks of 5 days may no longer be independent, so e is **the larger** of two standard errors: over the 26 differences of 5-day blocks and over the 10 differences of 13-day blocks. This is the only change to the rule; it can only make e larger than the old rule would.
- Beside it, without a verdict: the same rows for all days 6–85; global rain; large-scale and convective rain apart; rain of tropical land (points with a land fraction above 0.5, 20° S–20° N); the events of section 3 on the new days.
- At most 3 threads, 8 h, all output of this reading below 12 GB, stop below 20 GB free (a guard stops the run by itself).

## 7. Result of the longer pair (2026-12-24, 13:21–19:14; method of section 6 unchanged)

**Rain: undecided again, and it stays so.** On the 65 new days the difference is +0.01 ± 0.37 mm/day (+0.4 ± 9.3 %). The 9 % less of the first 15 days did not come back. A dependence of up to about 9 % either way is not excluded.
**Outgoing longwave over the tropical sea does depend on the step:** 3.9 ± 1.8 W m⁻² more at 7.5 min, in both pairs.

| tropical all-sea points, 7.5 against 15 min | 15 min | **new days 21–85 (judged)** | pairs | limit | **depends on the step?** | all days 6–85 (information) |
|---|---|---|---|---|---|---|
| rain [mm/day] | 3.92 | **+0.01 ± 0.37** | +0.19, −0.17 | 0.20 | **undecided** | −0.06 ± 0.31 |
| convective share | 0.154 | −0.052 ± 0.021 | −0.057, −0.048 | 0.05 | undecided | −0.044 ± 0.022 |
| cloud cover | 0.589 | −0.009 ± 0.014 | −0.013, −0.006 | 0.010 | undecided | −0.012 ± 0.012 |
| outgoing longwave [W m⁻²] | 262.6 | **+3.9 ± 1.8** | +4.1, +3.8 | 1.0 | **yes** | +3.4 ± 1.6 |

Beside it, no verdict (new days, mm/day):

| | 15 min | difference |
|---|---|---|
| convective rain, tropical sea | 0.60 | **−0.21 ± 0.05** (a third less) |
| large-scale rain, tropical sea | 3.31 | +0.22 ± 0.39 |
| rain, tropical land (394 points) | 5.14 | +0.21 ± 0.28 |
| rain, globe | 3.28 | +0.10 ± 0.11 |
| convective / large-scale rain, globe | 0.51 / 2.76 | −0.11 ± 0.04 / +0.22 ± 0.15 |

- Bursts on the new days: 86 % of the convective rain in events of at most 2 steps at both step lengths; median time between events 2.75 h and 1.25 h. The mean time is 21.4 and 13.7 h, ratio 0.64, against 9.1 and 4.7 h, ratio 0.50, in the first 15 days.
  The mean waiting time depends on the length of the record, since long dry spells count only in a long one; the median is the better number for the showers' own rhythm.
- Convection makes 15 % of the tropical sea rain on the new days (11 % in the first part).
- **Seen, not explained:** the longwave difference comes with hardly any change of the cloud cover. Height or thickness of the clouds and water vapour were not saved, so the way is not known. The sea is prescribed and does not answer; the net balance at the top was not read (no shortwave saved).
- Halving the step also changes the dynamics and the time filter per hour. So "depends on the step" is a statement on the whole model, not on the trigger.
