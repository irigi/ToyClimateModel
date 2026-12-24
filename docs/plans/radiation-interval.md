# Radiation less often than every step: what the model can do, and a test fixed beforehand (question 243b)

**Section 7 (rulings after the advisor's review) holds where it differs from sections 3–5.**
Stage 1, plan only. Written 2026-12-24 on branch `radiation-interval`, **before anything was built, changed or run**. No default, criterion,
SPEC.md or `docs/tuning.md` change is asked for. The line is on **today's** radiation scheme; it does not touch the longwave repair.
Marks: **[read]** in the code or a source, **[computed]** from saved output or by hand arithmetic, **[estimate]** not measured, **[ours]** my choice.

## 1. What the key does today (`[radiation] interval`, `physics/radiation/held.rs`) [read]

| question | answer |
|---|---|
| When is the radiation computed? | In the first physics step after ⌊t / interval⌋ changes, for all columns at once. Else held numbers are used. Only `semigray` (two-stream) knows the key; the gray scheme refuses it. |
| What is held, longwave | Flux difference across each layer (W m⁻², so energy closes when the layer's mass changes), downward flux at the ground, outgoing flux, the emission the call saw. |
| What is held, shortwave | The same **per unit of incoming sunlight**, times the present incoming sunlight at every step. |
| Sun's angle | The **amount** of light follows the sun at every step. The **slant** of the beam stays that of the moment of the call, not below cos z = 0.05. |
| Ground's own emission | **Already follows the present ground temperature at every step**, also in the implicit surface solve. But the extra emission goes straight to space: the air never feels it, and the downward flux does not answer. |
| Reflectivity of the ground | Present value; the difference goes to space. |
| Clouds | Those of the step before the call, frozen until the next call. |
| Energy | Closes by construction in every step; unit test to 1e-6 W m⁻² (3 h, 1 h interval). The held block is in the restart. |

**So the usual worry (nights lag because the ground's emission is frozen) does not apply to our key.** Hogan & Bozzo (2015) tested exactly our form as their
"simple longwave" (Met Office at the time): better than holding everything, but clearly worse than their full form (their Figs. 7 and 8).

**Use so far.** One archived case (`t21_check_rad1h.toml`), never run; no active case. "Untested in 3-D" (P5.md, step 2). Only the unit test exists.

### What is missing or wrong
1. **The slant of the beam is taken at the start of the interval.** Morning light is treated as too slanted, afternoon light as too steep. Beam only, equator, equinox, no
   scattering, 15-minute steps, all longitudes [computed]:

   | calls every | optical depth | slant at the call: worst local hour / morning / afternoon / day | slant averaged over the sunlit steps ahead |
   |---|---|---|---|
   | 4 steps (15° of sun travel) | 0.05 | −31 / −6.5 / +3.2 / −1.7 W m⁻² | −2.3 / −0.4 / −0.4 / −0.4 |
   | 4 steps | 0.3 | **−56** / −13.7 / +9.4 / −2.1 | −4.4 / −1.0 / −1.0 / −1.0 |
   | 4 steps | 1.0 | −36 / −10.2 / +8.4 / −0.9 | −2.7 / −0.7 / −0.7 / −0.7 |
   | 2 steps (7.5°) | 0.3 | −16 / −4.2 / +3.6 / −0.3 | −0.9 / −0.2 / −0.2 / −0.2 |

   An upper bound: scattered light softens it. What misses the ground is partly absorbed too high up: Hogan & Hirahara (2016) found 3.4 K too warm at 10 hPa with 3 h.
2. **Air above a fast-changing ground** neither absorbs its extra emission nor sends more back. On the gate Earth (saved hourly year 7) the emission changes by 10 W m⁻² in one hour
   on average in the Sahara (99 %: 32), 20 in two hours, 29 in three; the downward flux by 2 to 7 [computed].
3. **Clouds are a sample, not a mean.** Tropical land: convective rain 1.7 mm/day, mean change from one hour to the next 3.1 mm/day [computed]: the clouds that go with it flicker, and the
   radiation holds one moment's clouds. The time lag can also drive false oscillations (section 2).
4. **The interval is in Earth hours** and knows nothing of the planet's day or the model step. "1h" is 15° of sun on Earth, 60° on a planet with a 6 h day. SPEC.md §9.4.1 describes
   `every = N` steps instead; code and SPEC.md differ.
5. **Night is not skipped.** A call solves the shortwave with a unit beam in every column, also in the dark, where the normal path skips it. With today's costly shortwave this eats
   much of the gain (section 5).
6. **Small coding error, single-column model only** (reported, not repaired): `is_call` takes "one step ago" as `time − dt/2`, right for the 3-D leapfrog and wrong in the
   column model, whose `dt` is the whole step. If the interval is not a multiple of the step, calls are missed (step 900 s, interval 1000 s: none at 1800 s). No case is affected.
   It is repaired with the build, with a test that fails before the repair (coordinator, 2026-12-24).
7. Its comment cites ECMWF Memo 9930 as Hogan & Bozzo; that file is Hogan & Hirahara. The comment names an older IFS version.

**By situation.** Hot days: ground emission right, air above lags, morning/afternoon light skewed. Nights: ground right, downward flux from the air frozen. Terminator of a locked planet: the sun
stands still, so slant and amount are exact; only clouds and air lag. Fast rotators: wrong by any amount, because nothing ties the interval to the day.

## 2. Sources

**Opened and read.**
- **IFS Documentation Cy49r1, Part IV, sections 2.4 and 2.6.** Radiation hourly by default. Shortwave per unit light × present light; the slant is the mean over the sunlit part of the radiation
  interval; a further correction of the direct beam (Manners et al. 2009). Longwave: ground emission from the present skin temperature, its effect in the air by the held profile ∂F↑/∂F↑(ground); downward change = 0.2 × upward change.
- **Hogan & Bozzo (2015)**, doi:10.1002/2015MS000455. With 3 h, net longwave at a desert ground was off by up to nearly 100 W m⁻², with their update "typically no more than 10"; skin 1–2 K too cold at night before. The factor 0.2 is
  **fitted** to their Earth forecasts (0 and 0.4 were worse, but better than none). The update costs 2 % of the radiation.
- **Hogan & Hirahara (2016)**, doi:10.1002/2015GL066868. 3 h: stratosphere 3–5 K too warm, false pattern with 8 waves around the tropics of 1.6 W m⁻² at the top. "This problem disappears if the radiation scheme is called every
  1 h or shorter", or largely with the sunlit mean (left: < 0.5 K in much of the stratosphere, 0.7 W m⁻² absorption).
- **Pauluis & Emanuel (2004)**, Mon. Wea. Rev. 132, 673. The delay can drive a false oscillation. Damped system: unstable at intervals above 2 / b (b: radiative damping rate) or about half a natural
  period. With wind: interval < Δx / U. Their column was stable up to 4 h, but their 2-D model showed a false rain oscillation already at 30 min, about 20 % of the mean rain at 2 h. "While single-column tests can be indicative, they do not ensure the stability of a GCM." They warn against averaging the clouds: it adds delay.
- **CAM source code** (`radiation.F90`, ESCOMP/CAM, Apache 2.0; the parts on calls): `iradsw`, `iradlw` count steps (or hours); heating is held as Q·Δp for energy; option to average the sun's angle over the interval.
- **THAI, Turbet et al. (2022)**, Table 3: locked planet TRAPPIST-1e: three models call radiation every 1 h, one every 15 / 7.5 min. No test of the interval is reported there. **Amundsen et al. (2016)**: hot Jupiter, every 5th step (150 s) after trying 1 to 10.

**Not opened:** the CAM5 technical note (server gives a web page), Manners et al. (2009, doi:10.1002/qj.385) and Morcrette (2000); used only as quoted above. I found no published test of the
interval for terminator clouds. No GPL code was opened.

## 3. Proposal: extend, in one key, general for any planet

The key as it is should not be used for climate runs: fault 1 alone skews mornings and afternoons at 15°. Proposed (names open, question 270), off by default, off = bitwise as today:

```toml
[radiation]
every = 4              # physics steps between full calls; 1 = as today (the form SPEC.md already has)
max_sun_angle = 15.0   # the sun may move at most this many degrees between calls; shortens `every` where needed
```

**Interval.** N = max(1, min(`every`, ⌊`max_sun_angle` · solar day / 360° / Δt⌋)) steps, printed at the start. No Earth hour in it.
- 15° is where the published problem disappears (1 h on Earth). Earth T42 (15 min): N ≤ 4. A 6 h day at 15 min: N = 1, so the key does nothing there, which is right.
- No day (locked planet) or daily-mean sun: only `every` counts. Why steps suit it: Pauluis & Emanuel's Δx/U and the model's own step limit are the same thing. With Δx = πa/M, N < π / C, C the
  spectral Courant number of the wind that carries the clouds. At C = 0.76 (coupled Earth, jet at the top) N < 4.1; with their safety factor 2, N ≤ 2. So **N = 4 lies inside the limit without the safety factor, and N = 2 with it.** Larger N is not proposed.
- Guard: a warning when N·Δt exceeds 1 / b_k in any layer (half of 2 / b), b_k = the layer's emission change per kelvin / its heat capacity. This concerns thin or hot air.

**Three additions to the physics**
1. *Slant:* the call uses the mean cos z over the **sunlit** steps ahead of it, from the orbit itself (any orbit). All dark: no shortwave solve (repairs fault 5).
2. *Longwave, ground:* the call also stores which share of the ground's emission reaches each level (from the solver's own transmissions, clouds included). Extra emission then heats the layers that absorb it; the rest goes to space.
3. *Longwave, air:* instead of ECMWF's fitted 0.2, the call stores for each layer how much its emission to the **ground** and to **space** changes per kelvin. Each step uses the layer's real temperature change since the call: ground and space get it, the layer
   pays for it. No fitted number; in thin dry air it becomes small by itself. Exchange between layers stays held.

Energy closes exactly in all three. *Check by hand:* extra emission E, share D₀ to space; layer change ΔT_k with J_k to the ground, K_k to space: air gains (1−D₀)E − Σ(J+K)ΔT, ground ΣJΔT − E, top −D₀E − ΣKΔT; the first two add up to the third.

**Not repaired:** clouds and vapour stay frozen between calls; exchange between layers; the direct-beam correction of Manners et al. The present flux of the ground-reflectivity change stays as it is.
**Size** [estimate]: about 165 lines (solver 35, held block 90, sun and step count 40) and 150 lines of tests; memory +4 numbers per layer and column.
**Numbers from Earth data in it:** none. 15° and N are numerical choices from the sources above.

## 4. The test, limits fixed beforehand

**Judged:** two settings, N at 15° and N at 7.5° (on Earth at 15-minute steps N = 4 and 2). **Reference: the same build with N = 1.** Today's key as it is (`interval = "1h"`) runs along in the columns only, as information.
**Which one is offered:** the largest N that passes. Never the one with the nicer climate; no comparison with observations is made.
**What was known when the limits were set:** all numbers of sections 1 and 5 and table 4.2. Nothing of the extended key exists.

### 4.1 Verdict for each row
- d = difference to the reference, e = its chance error, L = limit. **Pass:** |d| + 2e ≤ L. **Fail:** |d| − 2e > L. **Undecided:** else.
- Columns have no chance error; there e is the reference's own time-step error: half the difference between the reference at Δt and at Δt/2 (in the reference N = 1 in both). Where 2e > L the row "cannot be judged" and counts neither way.
- 3-D: e from blocks: the standard deviation of the block differences / √blocks. **A twin** of the reference (start changed by 1e-6 K) is read by the same rule. A row in which the twin fails is "cannot be judged".
- **Whole:** *pass* = every core row passes or cannot be judged, and at most a quarter of the core rows of each world cannot be judged. *Fail* = any core row fails. *Undecided* = else.
- Undecided 3-D rows: the same runs are continued **once** to twice the length; then final. "Undecided" is not a pass; the owner decides. A failed N is not repaired and retried; the smaller N is what is left.
- With 2e about one row in twenty misleads by chance. A single 3-D failure with |d| − 2e < 0.2 L is called "narrow" and also continued once.

### 4.2 Chance error known from saved runs (gate Earth T42, years 2–6; prescribed sea) [computed]
Standard deviation between single years: absorbed sunlight 0.31, outgoing longwave 0.18, sunlight at the ground 0.26, longwave at the ground down / up 0.25 / 0.26, latent 0.25, sensible 0.19 W m⁻²; clouds 0.002.
Mean daily maximum / minimum at single stations: Sahara 0.55 / 0.58 K, Prague 0.47 / 0.52, Delhi 0.97 / 0.46. **Single places are useless as rows** within a few years; hence area means. First harmonic of convective rain over tropical land: 0.37 mm/day, peak at 4.5 h local (one year; chance error 0.045); of all rain over
tropical sea 0.36 (0.021). Waves around the tropics (15° S–15° N, one year), number 24: sunlight at the ground 0.65, absorbed sunlight 0.14, outgoing longwave 0.31 W m⁻².

### 4.3 Columns (seconds each; first, in this order; a failure here stops that N)
Each 30 days, last 10 judged; day lengths 24, 6 and 3 h with steps chosen so that N = 4 is 15° and N = 2 is 7.5°.

| | column | why |
|---|---|---|
| C1 | dry land, clear, 20° N (`dry_land_diurnal`, but two-stream radiation), 24 h day | hot day, cold night |
| C2 | the same with vapour and the diagnostic clouds, wet soil | damp air sends more back |
| C3 | C1 with a 6 h day; with a 3 h day | is the sun's angle the right measure? |
| C4 | locked, fixed cos z = 0.02, 0.05, 0.1, 0.3; dry N₂ + CO₂ at 1 and at 0.1 bar | terminator; thin air |
| C5 | night ground under a cloud that comes and goes: 3, 6, 12 h periods and at random (seed fixed) with mean life 1 and 3 h; the same at cos z = 0.1 | moving clouds; prescribed clouds need test code (about 80 lines), no change to the model |
| C6 | radiative–convective column over sea, 100 days, 8 slightly different starts | false oscillation |
| C7 | C1 with ground reflectivity changing (snow melt) and the unit test extended | energy |

| row | limit | reason |
|---|---|---|
| energy, each step | 1e-6 W m⁻² (radiation alone); whole column no worse than the reference | SPEC.md §9.4.1, test 1 |
| daily maximum and minimum, ground and lowest layer (C1–C3) | 0.5 K | half the smaller error (1–2 K) that the published update was made to cure |
| net longwave at the ground, mean of each 1/24 of the day (C1–C3) | 10 W m⁻² | Hogan & Bozzo: "typically no more than 10" |
| net sunlight at the ground, the same | 10 W m⁻² | the same figure [ours]; section 1 gives −4 for the beam, −56 without the repair |
| daily mean net sunlight at the ground | 1.5 W m⁻² | their tropical bias at 3 h with the sunlit mean, 1.49 |
| temperature of any layer, mean (C1–C4) | 0.5 K | Hogan & Hirahara, what they accept |
| C4, C5: mean ground temperature; mean net longwave | 0.5 K; 1 W m⁻² | as above; C5 random clouds: chance error from 8 seeds |
| C6: standard deviation of 3-hourly rain, ratio to the reference | 0.8–1.25 | false rain oscillations were 20 % at 2 h; must stay below. Chance error from the 8 starts |
| C6: no growth: last 50 days against the 50 before, the same ratio | 0.8–1.25 | the same |

C4 at 0.1 bar also tests the guard: it must warn before the column oscillates.

### 4.4 3-D runs (only for N that pass the columns; one after the other)
Two things are easy to get wrong: (1) **our climatologies sample every 6 h, always on a call step**, where the held radiation is exact. All means here are taken **at every step** (`every` = Δt), the hourly rows from every step as well. (2) with even N the calls fall always on the same half of the leapfrog; row 9 looks for that.

| world | case | runs | length each | threads | hours each [estimate] |
|---|---|---|---|---|---|
| E21 Earth | T21 gate (`t21_gate_a_both` with the frozen cloud numbers), Δt 15 min | reference, twin, N = 4, N = 2 | 1 month + 5 years | 4 | 3.5, 3.5, 2.5, 3 |
| L locked | THAI Hab 1 (`q46/hab1_keys_both`), from its saved end | reference, twin, N = 4, N = 2 | 1464 days (first 244 dropped, 20 blocks of 61) | 4 | 1, 1, 0.7, 0.8 |
| F fast | T21, 6 h day, land and sea of `testworld`, two-stream, clouds; Δt 5 min: 15° = 3 steps, 7.5° = 1 step, so only N = 3 | reference, twin, N = 3 | 60 + 300 days | 4 | 2, 2, 1.5 |
| E42 Earth | T42 gate, from its saved restart, `cre_split` off in all | reference and the chosen N | 1 month + 2 years | 4 | 4.5, 3 |

**Total about 30 h of machine time at 4 threads; the longest run about 4.5 h.** If the 15° setting fails early, about 5 h less. Based on 30 min per T21 year and 2 h per T42 year at 4 threads on the shared machine, from older records; the first run of each world corrects them.
Blocks: E21 the 5 years for global rows, 60 months for the daily-cycle rows (difference month against month); E42 the 24 months; F 10 × 30 days.

| | core row | worlds | limit | reason |
|---|---|---|---|---|
| 1 | energy of the air; heat residual of the system | all | 0.5 W m⁻² (P5); difference to the reference 0.1 | existing criterion; 0.1 [ours] |
| 2 | global absorbed sunlight, outgoing longwave, net sunlight and net longwave at the ground | all | 1 W m⁻² | published biases at 3 h, 0.4–1.1; more would be a bad scheme |
| 3 | land mean (E: 60° S–60° N; F: all) of the daily maximum and minimum of the 2 m and ground temperature | E, F | 0.5 K | as in 4.3 |
| 4 | the same land, by local hour (24 bins): net sunlight, net longwave, latent + sensible heat | E, F | 10 W m⁻² in every bin | as in 4.3 |
| 5 | first harmonic of convective rain over tropical land, and of all rain over tropical sea (20° S–20° N): length of the difference vector | E, F | 26 % of the reference's amplitude | = a shift of one hour in 24, the interval itself |
| 6 | shortwave and longwave cloud effect; cloud cover | all | 1 W m⁻²; 0.01 | as row 2; 0.01 [ours], about 5 times the year-to-year spread |
| 7 | false waves, 15° S–15° N: amplitude at the wave number of the calls (360° / angle; folded onto the grid where it is too fine), sunlight absorbed and at the ground | E, F | 0.5 W m⁻² | a third of the published 1.6 |
| 8 | temperature of the zonal mean, each level, 30° bands | all | 0.5 K; from 50 hPa (or σ 0.05) up and below | as in 4.3 |
| 9 | false oscillation: tropical (L: within 40° of the substellar point) standard deviation of 3-hourly rain; root mean square of the step-to-step zigzag of the lowest layer's temperature; ratios | all | 0.8–1.25 | as in 4.3 |
| 10 | terminator belt (sun within 15° of the horizon, both sides apart): ground temperature, net longwave at the ground, cloud cover | L | 1 K; 2 W m⁻²; 0.02 | [ours]: twice the global limits; the four THAI models differ by many kelvin |
| 11 | day side and night side: ground temperature | L | 1 K | [ours] |

Information only: single stations, rain maps, jets, global temperature, ice, heat into the sea, and the climate change per CO₂ doubling, which is **not** tested here though Morcrette (2000) saw it change (as quoted by Hogan & Bozzo).
E42 is judged by rows 1–4, 6–9 with the chance error from 24 months; it has no twin, the saved year-to-year numbers of 4.2 stand in for it.

**What each result would mean.** *Pass:* the option may be offered with that N and angle, off by default, for long runs; the owner decides where. It says nothing about the new longwave form: with that form the columns C1–C6 are repeated.
*Fail at both:* radiation stays at every step and coupled centuries need another way. *Undecided:* owner.

## 5. Cost: today's numbers, and a clean measurement

**The factor 2.7 of the longwave plan starts from an old step.** It uses 49.3 ms, measured on 10–11 December with the cheap shortwave. Since 18 December the default has the costly shortwave (22 bands). Idle, 8 threads, T42, 16 December: **97 ms**, radiation 79 % of the physics; afterwards the
shortwave was made about 31 % faster, never measured idle in the model. The column timing gives about 1 µs per longwave term, and 44 µs (before the speed-up) for the shortwave of a cloudy day column.

| [estimate], ms per T42 step, 8 threads | every step | N = 2 | N = 4 |
|---|---|---|---|
| today | 78 | 57 | 46 |
| with 22 longwave terms at 2.3 ms each (column timing, scaled) | 122 (× 1.6) | 79 | 57 |
| the same at 4.5 ms each (that plan's upper figure) | 164 (× 2.1) | 100 | 68 |
| night not skipped, as the key is now: today | – | 78 | 57 |

So the longwave repair would cost about × 1.6–2.1 of **today's** step, not × 2.7, and N = 4 would bring it below today's. With the key as it is, N = 2 would save nothing.
**Also:** the gate and coupled cases carry `cre_split = true`, a diagnostic that solves the cloudy radiation a second time at every step. Turning it off changes no climate. It is only noted as a way
to save time in long coupled runs; nothing is decided (coordinator, 2026-12-24, question 273). From the code: the total shortwave and longwave cloud effects (`olr_cs`, `asr_cs`) are written without it; only the split into
convective and layer cloud (`olr_nc`, `asr_nc`) would be lost.

**Measurement (quiet machine, about 50 minutes).** No code change: `toyclim bench` prints ms per step and the share per scheme.
1. Rules of question 29: no other process above 30 % of a core, 1-minute load below 1.0 twice, 30 s apart, before each try; 3 valid tries of 20 days at 8 threads, 2 of 1 day at 1 thread; T42 and T21; one frozen release binary; median and range.
2. *Rest without radiation* = total − radiation share. *Shortwave* = T42 case minus the same case with `instellation = 0` and `allow_inconsistent = true` (the solver then
   skips the shortwave; the runs are short, so the climate has little time to change; the shortwave's gas optics are still computed and stay in the rest). *Longwave per term* = case with the optional `lw_co2_strat` minus without, / number of added terms.
   *`cre_split`* = on minus off.
3. *Per call:* N = 1, 2, 4 fitted as step = rest + call / N; the update between calls = what is left over (expected a few per cent of a call).
4. Check: rest + shortwave + longwave must give the total within 5 %; otherwise a timer around each half is put in (output only) and the parts are measured directly.
5. Result: a table for today's and later the new longwave form; these are the numbers for the option's line in SPEC.md.

## 6. Open, and what I am least sure of
- Whether frozen clouds alone break rows 5, 6 or 9. Nothing in the proposal cures that; Pauluis & Emanuel saw trouble at 30 min in their model.
- Row 5 over land may stay undecided even with 5 years.
- The run hours: old records, shared machine. The fast world has never run with clouds and land at a 6 h day.
- The costs: scaled from column timings.

## 7. Amendment after the advisor's review and the coordinator's rulings (2026-12-24), written before any code
**Where it differs from sections 3–5, this section holds.** Go for the build and the columns; the 3-D cases are prepared, not started.

### 7.1 The form
- **Keys.** `every` (whole number ≥ 1) and `max_sun_angle` (degrees, 15 if only `every` is given), as in section 3. The old `interval` **stays with its meaning and its own code path**, so the archived case still says
  what it means; giving both is refused. Only its fault in the column model is repaired (`is_call`), with a test that fails before.
- **Absent keys and N = 1 take today's path**, so they are bitwise as today; both are tests. In a call step the corrections are exactly zero, because emission and temperatures are compared with themselves; also a test.
- **Ground, per absorption term.** The call stores for each longwave term the share of the ground's emission that reaches each level, and the term's emission at the call. In every step the present emission of each term is computed from the
  present ground temperatures (all tiles) with the exact Planck function; share × difference is what each layer absorbs and what reaches space. Not linear, so exact for frozen air, however far the ground has warmed. Any number of terms.
- **Layers, linear.** Per layer, summed over the terms, the change per kelvin of its emission to the ground (J) and to space (K), with the slope of each term's Planck function at the call. Neglected: the curvature, about 1.5 ΔT / T of the correction for σT⁴:
  1 % at 2 K, 5 % at 10 K near 300 K; more in the window, where emission grows faster than T⁴. Nothing neglected breaks the energy balance: giver and taker get the same number.
- **Which temperature.** ΔT = the layer's temperature at the **start of the present step** (before any scheme) minus the same at the call. The implicit solve of ground and boundary layer changes the lowest layers later in the same step; the radiation sees that one step
  later, as today with radiation at every step. The solve's own change of the ground's emission goes to space within the step, also as today.
- **Guard.** b_k = 2 × (change per kelvin of the layer's own one-sided emission) / its heat capacity, which contains J and K. Warning, once per run with place and value, when N Δt b_k > 1. The new terms also act explicitly at every step; since they are part of b_k and N ≥ 2, the
  guard covers them with the leapfrog's 2 Δt too.
- **Clear sky and `cre_split`** get their own shares, so that the cloud effects compare like with like.
- **Output only:** `[radiation] heating_below_sigma = 0.8` adds the field `rad_low`, the mean radiative heating (K/day) of the layers below that level. Absent = no field. Needed by the new row, also in the reference.
- **What stays wrong, to be named in the option's text:** exchange of heat radiation between layers is held; clouds and vapour, and with them all shares, are those of the call; the beam's slant is one mean per interval. At a locked planet's terminator the first two are the whole error.

### 7.2 Columns, exact
Step Δt = day / 96 (900, 225, 112.5 s), so N = 4 is 15° and N = 2 is 7.5°; locked and sea columns 900 s. L26 levels. Reference N = 1; its own error R = |N = 1 at Δt − N = 1 at Δt/2| / 2. Today's `interval` = 4 Δt and 2 Δt runs along, not judged.
- **C1** `dry_land_diurnal.toml` with `scheme = "semigray"` (defaults); 24 h; 30 days, last 10. **C3a, C3b** the same with a 6 h and a 3 h solar day; 120 and 240 of its days, last 40 and 80 (30 and 10 Earth days).
- **C2** C1 with water vapour, `sbm`, diagnostic clouds, wetness 0.5; 8 starts 0.01 K apart.
- **C4** land of C1, dry N₂ + 400 ppm CO₂, no turning sun: cos z 0.02, 0.05, 0.1, 0.3 at 1 and 0.1 bar; 30 days, last 10. The sunlight is 1361 W m⁻² × cos z.
- **C5** C1's land at night, and at cos z 0.1; vapour on, convection and condensation off, one prescribed cloud deck (σ 0.75–0.85, cover 1, 50 g m⁻² of liquid) on and off: period 12, 24, 48 steps with equal halves, every phase against the calls, **the worst phase counts**;
  at random with mean life 4 and 12 steps, 8 seeds. 30 days, last 20.
- **C6** `rce_400.toml` with diagnostic clouds, no fixed albedo, 900 s; 100 days, 8 starts 0.01 K apart.
- **C7** C1 with 20 kg m⁻² of snow, 10 days: energy only.

Chance error e = the larger of R and, where there are 8 starts or seeds, the standard error of the mean difference. |d| + 2e ≤ L etc. as in 4.1. Rows and limits as in 4.3; column energy: largest residual ≤ 1e-6 W m⁻² (the existing column tolerance).

### 7.3 New row: power at the call periods
Series at **every step** of rain, cloud cover and `rad_low`. Linear trend off, Hann window, power summed over the frequencies within ± 10 % of 1 / (N Δt) and of 1 / (2 N Δt); the same bands in the reference. **Ratio to the reference ≤ 1.5**, judged one-sided on its logarithm.
Columns: C6, last 50 days, e from the 8 starts. 3-D: every grid point 20° S–20° N (locked: within 40° of the substellar point), last 90 days, segments of 10 days, powers averaged; e from the segments, and the twin by the same rule.
If in both runs the oscillation (root of the power) is below 1 % of the mean rain, 0.001 of cover or 0.01 K/day, the row passes: nothing is there to compare [ours]. The rows C6 and 9 with the 3-hourly rain stay beside it; the same floor of 1 % of the mean rain holds for them.

### 7.4 Which rows must be judgeable
Energy (1), global fluxes (2), land daily maximum and minimum (3), both false-oscillation rows (9 and the new one), on the locked world also the terminator belt (10) and the day and night side (11); in the columns energy, daily maximum and minimum, C6 and the new row.
**If one of these cannot be judged after the one allowed continuation, the whole is "undecided".** For the other rows a quarter per world stays allowed. Where the twin breaks a row, the first answer is the continuation, not the waiver.

### 7.5 What is repeated with the new longwave, if it comes
All columns, the locked world and one Earth (E21), with the same rows and limits. **A pass on today's scheme says nothing about the new form**, and the option may not be offered with it on the strength of this test.

### 7.6 Order
Build, tests, columns, code review; the timing of section 5 as soon as the machine is quiet (coordinator's word); 3-D only after a second go. `cre_split` stays on in every step of the ladder. At most 3 threads until the sea year is over.

### 7.7 How the columns are read (fixed before the first column ran)
- Every column writes every step. **The run with Δt/2 is read at the sun positions of the run with Δt** (every second sample), so that R is the model's own time-step error and not a shift of the bins. Net sunlight at the ground = `rsds` × (1 − 0.3), C1's ground reflectivity;
  net longwave = `rlds` − `rlus`, with the implicit change of the same step.
- C1–C3: each day (its real length) gives its maximum and minimum; the mean over the judged days is compared. The 24 bins are 1/24 of the day each; the row takes the verdict of its worst bin. "Temperature of any layer": the worst layer.
- A row's verdict is the worst of its parts in the order fail, undecided, cannot be judged (2e > L), pass.
- C6 is read on logarithms: d = mean over the 8 starts of ln(N / reference), limit ln 1.25 or ln 1.5. "No growth": the standard deviation of the last 50 days over that of the first 50, in the N run divided by the same in the reference (the start itself changes much, in both). Rain = convective + large-scale.
- C5: the deck's state is given for each step; the runs with Δt/2 get the same times. Phases shift the deck by 0 … 3 steps against the calls. The random decks have fixed seeds, the same in every run.
- C2, C6: e is the larger of R (from the mean of the 8 starts) and the standard error of the 8 differences.

### 7.8 Result (2026-12-24)
**N = 4 fails** (columns C2, C5, C6): closed, not repaired, not retried. **N = 2 is undecided:** no row fails, but C6 cannot be judged. Beside it, without weight: the sea column is 0.20 K colder at the ground and up to 0.50 K in some layers.
No 3-D run. It waits for the quiet-machine timing and the advisor, then the owner (question 277). Why C6 cannot be judged: question 278, `docs/plans/rain-bursts.md`. Numbers: `docs/progress.md`, entry "radiation-interval-build".

### 7.9 The quiet-machine timing, prepared 2026-12-24 (not started; the coordinator gives the word)
`tools/radiation_timing.py`, frozen binary of 2623ab6. It carries out section 5 for N = 2; what is more exact than there:
- **36 tries in four blocks**, each block three rounds, every second round backwards, so that a slow drift (heat) hits all variants alike; each block that needs it measures "every step" anew. (1) T42 every step and N = 2, the main answer; (2) T42 with no sun, with 3 more longwave terms, without `cre_split`, N = 2 without it,
  and N = 4, only to check that the step is rest + call / N; (3) T21; (4) T42 on 1 thread. 20 model days at 8 threads, 1 day at 1 thread.
- **Quiet before a try:** the rule of question 29: no other process above 30 % of a core and a 1-minute load below 1.0, twice, 30 s apart. Our own last run must fade from the load too: about 2.5 minutes between tries, which also lets the processor cool. No quiet for an hour: the script stops.
- **Noticed if it was not quiet:** during every try the processor time of the whole machine minus our own, over the whole try and every 5 s. More than 0.3 cores in the mean or 1.0 in any 5 s, or not on mains: the try **does not count**, stays in the record and is repeated, at most 3 more rounds.
  Temperature, throttling count and power settings are written beside each try and judged by nobody: at 8 threads this laptop probably throttles in every try.
- **Reading:** median and range of three tries that count. A range above 5 % of the median: "not clean", said beside the number. Main number: step time at N = 2 as a share of today's. With the new longwave form only an [estimate] is possible: 22 terms at the measured cost per term.
- **Not in it:** cost of a run with output; the climate of the 20 days differs a little between the variants.
- **Review (medium), four findings, all right, all repaired:** a repeated try now runs beside its block's reference, and each ratio uses the reference nearest in time; every derived number carries "not clean" where its tries do; the check of section 5, point 4 (parts against the total, 5 %) is printed; after an hour without quiet
  the same command goes on with what is missing. Tested with made-up times, with disturbed tries and a stop in the middle.
- Expected: about 2 h 45 min, not the 50 minutes of section 5, because of the wait between tries. Block 1 alone, the main answer, about 30 minutes. A rehearsal on 1 thread on the busy machine tested the script; its numbers are no measurement.

### 7.10 Timing begun and postponed, 2026-12-24: **not complete, no verdict**
Started 20:09, stopped at 21:05 between two tries on the coordinator's order: the machine was busy, and speed waits until the owner is content with the accuracy of the model. Postponed, not cancelled. The four tries that count (8 threads, T42, 20 model days each):

| try | variant | ms per step | other work, mean (peak) in cores | counts |
|---|---|---|---|---|
| 0 | radiation at every step | 84.40 | 0.20 (0.45) | yes |
| 1 | N = 2 | 64.23 | 0.20 (0.60) | yes |
| 2 | N = 2 | 64.57 | 0.27 (1.13) | no, peak |
| 3 | every step | 83.17 | 0.10 (0.26) | yes |
| 4 | every step | 83.10 | 0.11 (0.23) | yes |
| 5 | N = 2 | 74.25 | 2.05 (2.46) | no |

- Every step: median 83.17, range 1.6 %, clean. **N = 2: one try instead of three.** The share 0.76 (64.23 / 83.17 = 0.77 by the medians, 0.761 against the nearest reference) is a first sight, not a result. T21, one thread and the cost per longwave term have no try at all, so there is no estimate for the new longwave form either.
- The record is in `out/radint/timing/measured` (`tries.jsonl`, logs), local only. **To go on:** `python3 tools/radiation_timing.py run out/radint/timing/toyclim_timing out/radint/timing/cwd out/radint/timing/measured` does what is missing. If weeks lie between, start block 1 anew in a new folder: another state of the machine is not the same measurement.
