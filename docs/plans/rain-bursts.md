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
A list of results, no judgement. At the end.
