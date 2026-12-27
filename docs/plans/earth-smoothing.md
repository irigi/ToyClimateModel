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

**Not found:** ECHAM5 (report 349) and the ECHAM3 and ECHAM4 reports (servers refused or timed out; no T21 or T42 table seen); the Reading model IGCM (the description of IGCM4 names the damping, no number); Isca (the paper's PDF gave no number); PUMA's truncation for the default. Not looked for: NCAR CCM2 and CCM3.

