# Three Earth years with weaker smoothing: 12 h in place of 2.4 h (question 326)

Branch `earth-smoothing`, 2026-12-27. **Information only:** no repair, no pass rule, no "passed", no proposal for a default. Nothing here may be used to choose a setting; what it means for the tuning is the owner's.

## 1. Why
The model damps the smallest waves of vorticity, divergence and temperature with ∇⁸. At the smallest wave (l = 42) the damping time is **2.4 h** in all our cases, the Earth too. It is the default since M0 (SPEC.md §4.5, line 235; code d89c8b4, 2026-11-04). Kaspi and Showman (2015, arXiv version, p. 4) print 12 h for the same operator at T42.
The polar-air line found that this matters on their planets (`investigation-polar-air.md`, sections 9 and 10, branch `investigation-polar-air`). Before the owner's one tuning we want to know what it does to the Earth.

## 2. The run
- **Case:** `cases/bench/ladder/TEST_ONLY_gate_sea_smooth12h_t42.toml`: step 1 of the ladder with `[diffusion] tau = "12h"`; else only the length and the labels differ.
- **Program:** step 1's own frozen one (`toyclim_ladder_sea`, commit 2f0b206c6131, sha256 7762c585…). No build.
- **Start:** a labelled TEST_ONLY copy of the gate's restart (day 2191.5). In its settings record only the smoothing time is changed; the other 224 files are equal by checksum.
- **Years 7 to 9; 7 is dropped, 8 and 9 are read,** against years 8 and 9 of step 1. Once. Script: `cases/bench/ladder/TEST_ONLY_smoothing_run.sh`.
- **If the run stops or would need a shorter step, that is the result:** the tool then prints the reason and the watch rows and reads nothing else. No second value and no shorter step is tried.
- *Limits of what it can say:* year 7 is the only time to adjust; the sea surface is prescribed, so the ocean cannot answer; one resolution, one step (15 min).

## 3. What is read (written and pushed before the start; tool `tools/earth_smoothing.py`)
**(a) The rows and allowances of the plant years, unchanged** (`plant-resistance.md`, section 11; `plant-resistance-limits.json`): two years against two, allowance = two chance errors. Each is an error against observations and gets one of three words: **"better beyond the allowance", "worse beyond the allowance", "no change seen".**
Humidity on rainless days is a value, not an error: "higher", "lower" or "no change seen", width 0.024. Evaporation of land above the reference: allowance 1.8 W m⁻². Rows of section A missed and rows of P4 and P5 lost or gained are listed.
There is no word for the cause and no overall result. With about a dozen rows at two chance errors, one or two false words must be expected (estimate; the plant years' trial raised one false alarm in three).

**(b) Beside it: where smoothing should act first.** Values, not errors: "higher", "lower" or "no change seen". The allowance is made as in (a), 2σ, σ = the larger of the scatter of two pairs of equal years and of the gate's years 2–6. **For the eddy kinetic energy only the two pairs exist, so its σ is uncertain by about a factor 2.**

| row | step 1 | σ, pairs | σ, gate years | allowance |
|---|---|---|---|---|
| jet, north, Dec–Feb, 200 hPa, m/s; its latitude | 38.9; 37.7° | 2.32; 1.40 | 1.90; 2.50 | 4.6; 5.0° |
| jet, south, Jun–Aug, m/s; its latitude | 44.6; −34.9° | 0.22; 1.40 | 1.48; 1.53 | 3.0; 3.1° |
| eddy kinetic energy, mass mean, m² s⁻²: globe; 30–60° N; 30–60° S | 70.2; 102.6; 103.7 | 0.58; 1.63; 0.84 | – | 1.2; 3.3; 1.7 (pairs only) |
| kinetic energy lost by the smoothing, W m⁻² | 1.708 | 0.005 | 0.016 | 0.031 |
| rain of the globe, mm/day; latent heat, W m⁻² | 3.289; 94.8 | 0.010; 0.28 | 0.006; 0.17 | 0.020; 0.57 |
| convective share of the rain | 0.140 | 0.001 | 0.005 | 0.010 |
| cloud cover; low; middle; high | 0.560; 0.357; 0.191; 0.364 | 0.001; 0.002; 0.001; 0.003 | 0.002; 0.001; 0.001; 0.002 | 0.004; 0.004; 0.002; 0.005 |
| cloud water and ice, g m⁻² | 55.1 | 0.35 | 0.20 | 0.71 |
| outgoing longwave; absorbed sunlight, W m⁻² | 240.6; 244.0 | 0.14; 0.17 | 0.17; 0.30 | 0.34; 0.60 |

*Tried on the unchanged model.* **A mistake of mine, found by the code review before the start:** I first tried each pair on an allowance made from that same pair. Such a trial can never fail (2σ of two pairs is at least the larger difference), so it proves nothing. Now each pair is tried, one year against one, on the scatter of the *other* pair and the gate years:
step 1's pair: no row beyond; step 0's pair: **one of 18, cloud water** (0.71 against 0.57). No allowance was changed for it. Exact numbers: `earth-smoothing-limits.json`.
**The same weakness sits in the plant rows whose σ comes from the two pairs alone** (their note says "no proof", but not that the trial could not fail). Tried in the new way, step 0's pair exceeds the evaporation row by region and month (1.54 against 1.32) and evaporation of land (1.70 against 1.07); step 1's pair exceeds the sensible heat row (0.92 against 0.62) and the net flux at the top (0.56 against 0.43, though its σ has the gate years too). The wet tropics row takes its σ from single regions and was not tried this way. So for these four rows a change little beyond the allowance is weak evidence. The allowances stay as ordered.

**(c) Watch rows, stability.** Printed for step 1 and for the run, not judged:

| | step 1, years 7–8 | step 1, year 9 |
|---|---|---|
| largest Courant number | 0.732 | 0.708 |
| steps above 0.8; above the model's limit of 1 | 0; 0 | 0; 0 |
| skin, smallest and largest, every step | 188.0; 333.5 K | 188.1; 334.9 K |
| air, all levels, snapshots | 162.6; 316.3 K | 163.7; 317.0 K |

The model stops itself after 24 steps in a row above 1.
**Energy near the cut-off,** by rule (A) of `investigation-polar-air.md`, section 10.2: the last three waves against the power law fitted to l 14–28, and against the three waves before. "Energy piles up": above the power law or higher than the three before, beyond 2.8 se. "Cut hard": below a tenth of the power law, with 2.8 se. Else "neither".
- **A departure:** the rule there is read on at least three restarts. Here a run leaves one or two, so I read it on the winds at 200 and 850 hPa, one hour a day (00 UTC by the clock), as 24 monthly means. The last instant (mean over the mass, as there) is printed beside it without a word.
- Step 1: 200 hPa 0.21 of the power law, 850 hPa 0.13, both **"neither"**; last instants 0.11 and 0.13.
- The ratio 12 h to 2.4 h is printed by wavenumber.

**Expected** (written before the start): more energy in the last ten waves, less energy lost by the smoothing or the same loss from more energy, a higher Courant number. *Guess:* stronger rising motion and with it changes in cloud and rain; for those I expect no sign.

## 4. Before the start (2026-12-27)
- **Start test:** one day from the copy, 2 threads, 50 s: return code 0, program accepts the copy, largest Courant number 0.571 (stop at 0.8), energy closure of the air −0.06 W m⁻² over the one day, no warning.
- **Start script tried with stand-in programs:** second copy, second run, second start at once, another program, a spoiled copy, the program's own error, the time limit and a stop signal each end with their own code and the years are not started twice.
- **Code review (medium):** three findings in the reading tool, all mended: the trial above; the winds were taken 24 h apart from the first sample, so at different hours in the two years of step 1; a run that stops early would have ended in an error in place of its result.

## 5. What published models use (reading, 2026-12-27)
Pages are those of the PDF file unless "printed" is said. *Calculated* = by me, a⁴ / (K [l(l+1)]²) with a = 6371 km. Papers and manuals only, no source code.

| model | truncation | operator | time at the smallest wave | source |
|---|---|---|---|---|
| **ours** | T42 | ∇⁸ | **2.4 h** | SPEC.md lines 234–235 |
| Held and Suarez 1994, dry test | **run at T21, T30, T42 and T63; only T63 shown** | ∇⁸ on vorticity, divergence, temperature | **"always 0.1 days"** = 2.4 h | p. 1828 printed |
| Kaspi and Showman 2015 | T42 | ∇⁸ | 12 h | p. 4 |
| O'Gorman and Schneider 2008 | T42 | ∇⁸ | not printed | p. 3 (3817 printed) |
| Frierson et al. 2006 | T42 and finer | ∇⁴, 10¹⁶ m⁴ s⁻¹ | 14 h at T42 (*calculated*) | p. 5, 7 |
| Merlis and Schneider 2010 | T85 | filter on waves above 40 | 1 h | p. 2 |
| **NCAR CAM 3.0, full Earth model** | T42 | ∇⁴, 1.0 × 10¹⁶ m⁴ s⁻¹; ∇² in the top three levels | **14.0 h** (*calculated*) | p. 36, 37, 49; table C.1, p. 211 |
| the same | T31; T85 | ∇⁴, 2.0 × 10¹⁶; 1.0 × 10¹⁵ | 23 h; 8.6 h (*calculated*) | table C.1, p. 211 |
| **ECHAM4, full Earth model** | T42 | ∇¹⁰ below about 150 hPa, lower order above | **9 h** | AMIP model documentation, web page, no page number; the report itself not opened |
| **PlaSim** | T21 | (l − 15)² above l = 15 | divergence 0.2 d (4.8 h), vorticity 1.1 d (26 h), temperature 15.6 d, humidity 0.1 d | manual of 2011, p. 20 |
| **the same** | T42 | (l − 16)⁴ above l = 16 | divergence 0.06 d (1.4 h), vorticity 0.3 d (7.2 h), temperature 0.76 d (18 h), humidity 0.1 d | same page |
| PUMA, dry core | default, truncation not stated on the page | ∇⁸ | 0.25 sidereal days (6 h) | DKRZ report 16, p. 26 |
| SPEEDY | T30 | ∇⁸ | not printed | description of version 41, p. 1 |

**What it shows**
- **Our 2.4 h is the value of the Held–Suarez test,** a dry core without rain, and it was meant for T21 to T63 alike.
- **The full Earth models found here damp the winds at T42 more slowly at the smallest wave:** 7 h (PlaSim, vorticity), 9 h, 14 h. PlaSim's divergence is damped faster than ours.
- **One number does not compare them, the order matters too** (*calculated*). CAM's ∇⁴ is weaker than ours at l = 42 (14 h against 2.4 h) and stronger below about l = 27: at l = 21 214 h against 560 h for us and 2800 h for ∇⁸ with 12 h. So ∇⁸ with 12 h is weaker than CAM at every wave below about l = 39 and a little stronger only at the last few.

**Where our 2.4 h came from:** SPEC.md lines 234–235 and the default in `crates/toyclim-core/src/config/blocks.rs`, both in the first commit (d89c8b4, 2026-11-04, M0), without a source there. `docs/tuning.md` line 335 later names "HS94 practice". No test on the Earth was recorded in the places I read.

*(2026-12-28: ECHAM4 and ECHAM5 have since been read in their reports; section 7 is the newer table.)*

**Not found:** ECHAM5 (report 349) and the ECHAM3 and ECHAM4 reports (servers refused or timed out; no T21 or T42 table seen); the Reading model IGCM (the description of IGCM4 names the damping, no number); Isca (the paper's PDF gave no number); PUMA's truncation for the default. Not looked for: NCAR CCM2 and CCM3.

## 6. The years, read once by section 3 (2026-12-28)
**Information only: no overall result, no proposal for a setting.** Run 27 Dec 20:39 to 28 Dec 04:17 (7.6 h), return code 0.

**Checks.** The settings differ from step 1's only in the smoothing time (8640 → 43 200 s), the length and the description; same program (7762c585…, commit 2f0b206c6131); start copy equal by checksum but for that number. Read: years 8 and 9 against 8 and 9. Limit files unchanged since the start. Section A: all met; no row of P4 or P5 lost or gained.

### 6.1 The frozen rows (fixed beforehand)
Change ± its chance error (half the allowance). † = the four rows whose scatter had been tried on itself (section 3): a small change there would be weak evidence.

| row, an error against the observation | 2.4 h | 12 h | change | allowance | word | value: 2.4 h; 12 h; observed |
|---|---|---|---|---|---|---|
| evaporation by region and month, W m⁻² † | 30.2 | 30.3 | +0.1 ± 0.8 | 1.7 | no change seen | – |
| sensible heat by region, W m⁻² † | 32.0 | 31.5 | −0.5 ± 0.5 | 1.0 | no change seen | land 21.7; 21.1; 48.3 |
| evaporation of Amazon and Congo, W m⁻² | 0.6 | 1.7 | +1.2 ± 2.5 | 5.1 | no change seen | Amazon 94.3; 93.2; 94.9. Congo 93.3; 92.1; 93.9 |
| runoff share of land rain | 0.090 | 0.096 | +0.006 ± 0.006 | 0.012 | no change seen | 0.285; 0.279; 0.375 |
| 2 m temperature by region and month, K | 2.42 | 2.40 | −0.02 ± 0.27 | 0.54 | no change seen | – |
| too warm in local summer, all land, K | 0.31 | 0.32 | +0.01 ± 0.19 | 0.38 | no change seen | the row is the excess itself |
| rain, all land, \|ln\| | 0.324 | 0.333 | +0.009 ± 0.024 | 0.049 | no change seen | 1083; 1093; 784 mm/yr |
| rain, 13 regions, \|ln\| | 0.487 | 0.532 | +0.045 ± 0.061 | 0.123 | no change seen | – |
| **rain, driest class, \|ln\|** | 0.961 | 1.171 | **+0.210 ± 0.095** | 0.191 | **worse beyond the allowance** | 303; 375; 116 mm/yr |
| rain map, 1 − correlation | 0.196 | 0.194 | −0.001 ± 0.015 | 0.030 | no change seen | – |
| net balance at the top, W m⁻² † | 2.06 | 2.48 | +0.42 ± 0.28 | 0.56 | no change seen | 3.08; 3.50; 1.02 |
| humidity on rainless days, driest class (value) | 0.323 | 0.328 | +0.005 | 0.024 | no change seen | – |
| evaporation of land above the reference, W m⁻² † | 20.9 | 21.9 | +1.0 ± 0.9 | 1.8 | no change seen | 59.6; 60.6; 38.7 |

**None is "better", one of 13 is "worse", and that one only just** (1.1 times the allowance, 2.2 chance errors). Section 3 expected one or two false words by chance.
*Added afterwards on this row:* the gate's years 2–6 have 315 to 396 mm/yr in that class (from snapshots), so 375 is no unusual year for the 2.4 h model; step 1's two years (306, 301) are low. Much of the increase sits in a few cells of southern Arabia and the Gulf of Aden. I cannot tell it from weather.

**Beside it (values; fixed beforehand)**

| row | 2.4 h | 12 h | change | allowance | word | observed |
|---|---|---|---|---|---|---|
| jet north, m/s; latitude | 38.9; 37.7° | 40.5; 37.7° | +1.6; 0 | 4.6; 5.0 | no change seen | – |
| jet south, m/s; latitude | 44.6; −34.9° | 45.0; −32.1° | +0.4; +2.8 | 3.0; 3.1 | no change seen | – |
| eddy kinetic energy, globe; 30–60° N; 30–60° S, m² s⁻² (pairs only) | 70.2; 102.6; 103.7 | 70.6; 102.7; 104.6 | +0.4; +0.1; +1.0 | 1.2; 3.3; 1.7 | no change seen | – |
| **energy lost by the smoothing, W m⁻²** | 1.708 | 1.311 | −0.397 | 0.031 | **lower** | – |
| rain, mm/day; latent heat, W m⁻² | 3.289; 94.8 | 3.271; 94.3 | −0.017; −0.5 | 0.020; 0.57 | no change seen | – |
| convective share | 0.140 | 0.146 | +0.006 | 0.010 | no change seen | – |
| **cloud cover** | 0.560 | 0.572 | +0.011 | 0.004 | **higher** | 0.674 (CERES) |
| **low cloud** | 0.357 | 0.347 | −0.011 | 0.004 | **lower** | – |
| **middle cloud** | 0.191 | 0.183 | −0.008 | 0.002 | **lower** | – |
| **high cloud** | 0.364 | 0.385 | +0.021 | 0.005 | **higher** | – |
| **cloud water and ice, g m⁻²** | 55.1 | 53.5 | −1.6 | 0.7 | **lower** | – |
| outgoing longwave; absorbed sunlight, W m⁻² | 240.6; 244.0 | 240.4; 244.1 | −0.3; +0.1 | 0.34; 0.60 | no change seen | OLR 240.4 (CERES) |

Six of 18 rows change, by 2 to 13 allowances. Those are not chance.
My expectation "the same or less energy lost" held. "A higher Courant number" held weakly (6.2).

### 6.2 Stability
What the model does (`health.rs`): **0.8 is only a mark.** Steps above it are counted, and the log gives a warning. The project's rule reads it as the sign for a shorter step (SPEC.md §9.8). The limit is 1.0, and the model stops itself after 24 steps in a row above it. The vertical number is recorded the same way but never stops a run.

| | 12 h, years 7–9 | 2.4 h, step 1, years 7–9 |
|---|---|---|
| *fixed beforehand* | | |
| largest Courant number, wind there | 0.799, 133 m/s | 0.732, 122 m/s |
| steps above 0.8; above 1 | 0; 0 | 0; 0 |
| **largest vertical Courant number; steps above 0.8** | **0.861; 11** | 0.709; 0 |
| skin; air, K | 190.3–335.3; 162.8–316.4 | 188.0–334.9; 162.6–317.0 |
| *added afterwards* | | |
| days a year above 0.65; 0.7; 0.75 | 29; 9.3; 1.7 | 18; 3.7; 0 |
| median day | 0.571 | 0.546 and 0.553 |

- **Not alarming in the horizontal wind:** with 2.4 h the step 0 Earth reached **0.826 at 138 m/s** in one year 7 (`gate_view`) and 0.772 in the other, with 10 and 12 days a year above 0.7. So 0.799 lies within what the 2.4 h model does. The usual day is about 4 % higher.
- **Near the mark in three spells:** days above 0.75 are 2554; 2850 and 2854; 3068 and 3069.
- **New is the vertical number:** 11 steps above 0.8 within one day (3219), the largest at 9.8° N 146° E, σ 0.19, in strong rising air. In four years 7 to 9 with 2.4 h it never passed 0.71. No step was above 1.

### 6.3 Small-scale noise
**Fixed beforehand, spectra (rule A):**

| | 2.4 h: last three waves / power law; / three before | 12 h | word for 12 h |
|---|---|---|---|
| winds at 200 hPa | 0.21; 0.45 | 1.07; 0.78 | **"energy piles up"** (2.4 h: "neither") |
| winds at 850 hPa | 0.13; 0.44 | 0.65; 0.69 | "neither" (2.4 h: "neither") |
| last instant, whole air, no word | 0.11 and 0.13 | 1.01 | – |

Energy 12 h / 2.4 h at 200 hPa: l = 21 1.14; l = 30 1.8; l = 36 3.7; l = 42 11. Below l = 18 no clear change.
**How to read the word:** the spectrum still falls to the end (0.78 of the three waves before). It lies 7 % above the power law, and the word comes from the very small error of the monthly means (1 %). It is an almost straight spectrum with no hook at the end; with 2.4 h it is cut off. The grid-point storm index G is 1.44 (2.4 h: 1.44 and 1.61, limit 2.0; row of section A).

**Added afterwards** (`tools/earth_smoothing_after.py`; the plan has no rows for rain spots or mountains). Root mean square of a cell minus its eight neighbours:

| | 2.4 h | 12 h | chance error |
|---|---|---|---|
| two-year rain, low ground and sea, mm/day | 0.379 | 0.378 | 0.017 |
| two-year rain, sea near high ground (73 cells) | 0.433 | 0.358 | 0.074 |
| rain, share of variance in l 36–42, % | 0.62 | 0.63 | 0.02 |
| two-year vertical motion at σ 0.51, sea near high ground, hPa/day | 9.5 | **6.2** | 0.6 (one pair) |
| the same, share of variance in l 36–42, % | 1.44 | **0.76** | 0.03 (one pair) |
| two-year vertical motion at σ 0.87, open sea | 4.3 | **4.8** | 0.2 (one pair) |
| the same level, share of variance in l 36–42, % | 4.0 | **5.1** | 0.06 (one pair) |
| single moments: vertical motion at σ 0.51, open sea | 46.8 | **60.0** | 0.6 |
| single moments: temperature at σ 0.19, K | 0.464 | **0.568** | 0.002 |

- **Single moments are rougher by 20 to 30 %.** Whether that is noise or real small weather, these numbers cannot say.
- **The mean rain is not spottier.**
- **Fixed waves at mountains:** weaker in the middle of the air, slightly stronger near the ground. I had expected more ringing.

### 6.4 Energy made in the air (question 327; added afterwards, information)
Change of the air's energy and vapour minus what comes in at the top and the ground, W m⁻². **Minus = energy is lost.**

| | year 7 | year 8 | year 9 |
|---|---|---|---|
| 12 h | −0.0555 | −0.0557 | −0.0549 |
| 2.4 h, step 1 | −0.0156 | −0.0190 | −0.0195 |

Step 0, year 7: −0.0184 and −0.0162; the gate's years 2–6: −0.0144 to −0.0185. **So the loss is three times as large with 12 h, by 0.037 W m⁻², and steady.** It is a tenth of the limit (0.5). The heat of the smoothing is given back in both runs (`energy_fixer`). The cause is not looked for here.

### 6.5 What the clouds do (added afterwards)
Relative humidity rises by 3 to 4 points between σ 0.09 and 0.2 (6 at 40–90° latitude), and the stratosphere is up to 1.2 K colder. High cloud grows there; from σ 0.4 to 0.8 cloud shrinks by 1 to 3 points at 40–90° latitude. *Possible reason, not tested:* the smoothing acts on temperature but not on the vapour; weaker smoothing leaves cold spots colder, and they reach saturation sooner.
Longwave cloud effect 23.1 → 22.6 W m⁻² (CERES 25.8). Sensible heat over the open sea 5.1 → 5.7 W m⁻². No allowance of this plan covers either.

### 6.6 In plain words
Weaker smoothing hardly changes the climate of our Earth: temperature, rain, jets and storms stay within the weather's own spread. The clouds do change: more high cloud, less low and middle cloud, and a little less water in them. The smallest swirls are much stronger and no longer cut off, and single moments look rougher, but the mean rain is not spottier. The run was stable, with one short spell of very strong rising air above the model's warning mark. The air loses three times as much energy without a cause we know, still a small number.

*Limits:* two years against two, prescribed sea, one resolution and step, one other value.

### 6.7 Three numbers for the owner
- **Largest Courant number: 0.799. The mark is 0.8,** so it was not reached; SPEC.md §9.8 names only this horizontal number.
- **Largest vertical number: 0.861,** above 0.8 on 11 steps, all on one day of three years. §9.8 sets no mark for it (coordinator, 2026-12-28): a point to watch.
- **Rain on the driest land: 303 mm a year with 2.4 h, 375 with 12 h, 116 observed.** The rule says "worse", just over its allowance. The gate's own years 2 to 6, all with 2.4 h, range from **315 to 396** (from snapshots, so a little less exact). So 375 also occurs with 2.4 h.

## 7. Published smoothing values, for the owner's report (reading only, 2026-12-28)
Time = e-folding time at the smallest wave. Wind = vorticity and divergence; "same" = one time for wind and temperature. Pages are printed pages, the PDF file's page in brackets. *Calculated* = by me from the printed coefficient, for Earth's radius. Manuals, reports and papers only, no source code.

| model | grid | order | time, wind | time, temperature | source, page | read by me |
|---|---|---|---|---|---|---|
| **ours** | **all: T21, T42, T85** | **∇⁸** | **2.4 h** | **2.4 h** | SPEC.md lines 234–235; the case files | yes |
| Held and Suarez 1994, dry test (GFDL model) | T21, T30, T42, T63 | ∇⁸ | 0.1 days = 2.4 h, "always" | same | p. 1828 | yes |
| GFDL spectral core, notes | none named | ∇⁴ or ∇⁸, "typically" | none given | none given | p. 13 (13) | yes |
| CAM 3.0 | T31 | ∇⁴ | 23 h *(calculated)* | same | p. 199 (211), table C.1 | yes |
| | T42 | ∇⁴ | 14 h *(calculated)* | same | p. 24–25, 37 (36–37, 49) | yes |
| | T85 | ∇⁴ | 8.6 h *(calculated)* | same | p. 199 (211), table C.1 | yes |
| ECHAM4 | T21 | ∇²⁰ | 6 h | same | MPI report 253, p. 6 (10), table 1 | yes |
| | T30 | ∇¹⁰ | 12 h | same | the same | yes |
| | T42 | ∇¹⁰ | 9 h | same | the same; report 218, p. 6–7 (8–9) | yes |
| | T106 | ∇⁸ | 3 h | same | report 253, p. 6 (10) | yes |
| ECHAM5 | T21 | ∇²⁰ | 6 h | same | MPI report 349, p. 30 (36), table 4.1 | yes |
| | T31 | ∇¹⁰ | 12 h | same | the same | yes |
| | T42 | ∇¹⁰ | 9 h | same | the same | yes |
| | T63 | ∇⁸ | 7 h | same | the same | yes |
| | T85 | ∇⁸ | 5 h | same | the same | yes |
| | T106; T159 | ∇⁸; ∇⁶ | 3 h; 2 h | same | the same | yes |
| PlaSim | T21 | (l − 15)² above l = 15 | vorticity 26 h, divergence 4.8 h | 15.6 days | manual v16, p. 20 | yes |
| | T42 | (l − 16)⁴ above l = 16 | vorticity 7.2 h, divergence 1.4 h | 18 h | the same | yes |
| IFS (Cy43r1, Cy49r1) | linear grid, no truncation named | ∇⁴ | 6 time steps | same | part III, p. 15 (15), eq. 2.60 | yes |
| SPEEDY v41 | T30 | ∇⁸ | not printed | not printed | description, p. 1 (1) | yes |
| *papers of our planet tests* | | | | | | |
| Kaspi and Showman 2015 | T42 | ∇⁸ | 12 h | same | arXiv version, p. (4) | yes |
| Merlis and Schneider 2010 | T85 | exponential cut-off above l = 40 | 1 h | not said apart | arXiv version, p. (2) | yes; Smith et al. 2002, which defines the filter: no |
| Linsenmeier et al. 2015, tilted planets (PlaSim) | T21 | "∼ ∇⁸" on wind and temperature | not printed | not printed | arXiv v4, p. (5), (8) | yes |
| THAI (Turbet et al. 2022) | – | – | – | – | table of the dynamical cores | yes; **none of the four models has a spectral core** (finite volume or finite difference), so no value to compare |

In the ECHAM models the upper levels have a lower order with the same time; the table gives the order in the lower air. CAM uses ∇² in its top three levels.

**How to read it**
1. The times can be compared directly only at the same grid and the same order: a higher order acts almost only on the last waves, a lower order reaches far into the larger ones.
2. At T42, at two thirds of the largest wavenumber (l = 28), the times are 59 h for ours, 69 h for CAM, 290 h for ∇⁸ with 12 h, and 490 h for ECHAM (*calculated*); there ours is close to CAM and stronger than the others.
3. From T30 upward CAM and ECHAM shorten the time as the grid gets finer (ECHAM5: 12, 9, 7, 5, 3, 2 h); Held and Suarez and we keep one time for all grids.
4. At the smallest wave our 2.4 h is the Held–Suarez value and shorter than in every full Earth model listed at T21 and T42, except for the divergence in PlaSim at T42 (1.4 h).
5. At T85 it lies between Merlis and Schneider (1 h, another kind of filter) and ECHAM5 (5 h, same order as ours).

**Differences between sources:** Linsenmeier et al. write ∇⁸ for PlaSim, its manual gives the forms above; which one their runs used is not said.
**Not found:** times for SPEEDY; the IFS time in hours at any of our grids (its time step at these grids is not on that page); IFS documents older than Cy43r1.
