# The screen tool of the Earth tuning: what has to be built (2026-12-29)

For `docs/plans/earth-tuning.md`, section 5, steps 2 to 6. **Building ordered on 29 Dec, 17:24;** code on branch `tuning-screen`. Read for it: the code of the December tools. *In plain words:* before any model run of the tuning, a small calculation tries about 1000 settings of the cloud constants on the saved air of the start run. The old calculation cannot vary the droplet size, does not know the new cloud water score, and still chooses by the old rule. This is the list of what it needs.

## 1. What is there, and what it lacks
| file | does | lacks |
|---|---|---|
| `crates/toyclim-core/src/physics/radiation/offline.rs` | the model's radiation on saved columns (`toyclim radiation`) | **droplet size is fixed at 10 µm in the code** (function `one`) |
| `tools/q53_screen.py` | the screen of December: clouds per set, rain estimate, H2, N1, choice | seven constants instead of five; December's named sets; maps' net; December's choice rule; no E4n |
| `tools/archive/p5_dense.py`, `p5_offline.py` | cloud functions, summary, E1 to E8, J | old E4 in J |
| `tools/cloud_water_limit.py` (**frozen, not edited**) | E4n of a finished run | only whole runs; its functions `nearest`, `areas`, `score` can be imported |
| `tools/p5_score.py`, `tools/energy_diag.py` | score and split of a finished run | capped term C, exact net |
| `tools/q56_years.py` | single years from one climatology, by 5-day snapshots | by its own text biased (J 22.2 against 17.8) |

Old tools stay as they are, because December's record rests on them. The new ones import from them.

## 2. To build
**(1) Droplet size in the offline radiation.** `offline.rs`: `Column` gets an optional `r_liquid` in µm; absent = 10.0. A value outside 4.2–16 is an error, not silently cut (the model's own code cuts). The model run does not use this file; there the key `[clouds] r_liquid` exists already.
*Limit to know:* droplet size acts on sunlight only. The clouds' heat coefficient (`k_lw_liquid`) is one constant in the model too, so the screen shows what the model would do.

**(2) `tools/tuning_screen.py`** (new):
- *Sets:* set 0 = the start run's own constants, read from its `meta.json` and the defaults of its program; 1024 sets by Latin hypercube in the **five** constants (`water_max` in log, `r_liquid` 8–14 even), seed fixed in the file before the start; the held three stay at today's values. Beside them 16 single-change sets: a tenth of the range up and down for all eight constants (the held ones too), for information; they are never candidates.
- *State:* start run, second year (the first one read), every second snapshot (37), every 8th longitude for the radiation.
- *Cloud water on the E4n areas:* the same cloud functions on **all** longitudes, without radiation. Liquid share as in the frozen tool. Region value of a set = the start run's own online value × (set / set 0). Then s for each of the five regions, C = root mean square of min(s, 2), E4n = largest s, and the brackets for rainy sea and ice.
- *Result per set:* J with C, J without C, E4n, the five s, cloud effects, cover by band, net (= start run's exact net + offline change), rain estimate, H2, N1, shape.
- *Choice (plan, step 4):* allowed = energy rows, 2.4 ≤ rain ≤ 3.4, H2, N1, shape. Two lowest J at least 0.05 apart in one scaled constant, then the set nearest today's with J below set 0. Fewer than three: the list stays short; **no filling up** as in December. Sets with J without C worse than set 0 are marked (letter D is judged on the runs).
- *Trap:* an older program silently ignores the new input `r_liquid`. The tool first asks the program for a refused value (17 µm) and stops if it is accepted.
- *Record:* checksum of program and tool, seed, state, all sets as JSON.

**(3) `tools/tuning_score.py`** (new), for finished runs: calls `p5_score.score`, the functions of `cloud_water_limit` and `energy_diag`; prints J with C, J without C, E4n uncapped, the split, H2, **exact net and maps' net**, N1, "+2.1, what a model without aerosol should fairly keep (estimate)", the named rows of section 1, each year alone, and the chance rule between two runs.

**(4) Single years.** Runs go in yearly pieces, each with its own climatology, as in the long smoothing test; then every year has a true score and `q56_years.py` is not needed. *Trap found:* `tools/join_climatology.py` links only the **last** piece's `fields`; the cloud water and winter cloud scores read snapshots of all years. The joined folder needs links to the snapshots of every piece. Built in `tuning_score.py`, the join tool is not changed.

**(5) Case files** `cases/bench/tuning/start_t42.toml` and one per candidate, made by a small script from the start case, so that only the five constants differ. Not needed for the screen's tests, but the screen needs its **output**: snapshots every 5 days of `ps ts t q rh omega cl cl_split cldwp land sic v snw precip`, the climatology maps of the ladder case, `clwvi` included, and `precip` (for the humidity row of 3a) and `clt_now` (for the screen's sunlight) every hour in the `weather` stream. **The thin output of the long smoothing test is not enough:** it leaves out `rh`, `omega` and `cl_split`.
Start state: `tools/earth_smoothing_long_start.py` (branch `earth-smoothing`) converts the restart to another step and smoothing; that branch must be in main or the file be brought over.

## 3. Tests (written with the limits, before the first use)
| | test | passes if |
|---|---|---|
| S1 | `offline.rs`: `r_liquid` absent, and 10.0 | same bits as the old program on 1000 saved columns with cloud |
| S2 | the same cloud at 8, 10, 14 µm | reflected sunlight falls each time; heat flux the same bits |
| S3 | `r_liquid` 4.0 and 17.0 | refused |
| S4 | offline against the model's own optics at 8 and 14 µm (`CloudOpticsParams::new`) | same bits |
| S5 | *(narrowed on 29 Dec, before its first use: the order allows no set but today's on an Earth state; so only the run's own set and today's constants, `x81`)* screen, 7 old sets with the old constants on December's state (`out/q53/t42_base_both`) | cloud effects, net, rain, cover, E1–E3 and E5 equal to `out/q53/screen.json` to 1e-6, with that screen's own program (`out/q53/toyclim`); `screen_new.json` will not do, it holds a correction for a changed gas table |
| S6 | set 0 against itself | every change exactly 0 |
| S7 | cloud water of set 0 on the E4n areas | ratio exactly 1; the offline value within 5 % of the snapshots' own `cldwp` in every region |
| S8 | C and E4n by hand | s = 1.05, 2.76, 1.98, 3.99, 1.54 gives C 1.755, E4n 3.99 |
| S9 | choice rule on made-up sets | right picks for: enough sets, too few, none allowed, two too close, none better than set 0 |
| S10 | `tuning_score.py` on 3a, years 8 and 9 | J without C 13.9, J with C 17.0, E4n 3.99, exact net +2.70, maps +3.02 |
| S11 | yearly pieces joined against one piece (step 1, years 8 and 9 as pieces) | snapshots of both years found; every map equal to the hand-made mean |

**S7 is recorded as MISSED as written** (29 Dec; its limit above is unchanged): four of the 15 areas are 5.3 to 8.0 % off, ice from 40° S to 40° N and the tropical rainy sea. **Decided (question 412, advisor in the owner's place):** the screen may be used for the five areas in J (clear of rain, −0.7 to +2.8 %). The ten others are printed with the mark "offline off by up to 8 %" and steer nothing. The screen only narrows the choice; every candidate is judged by a real run. (That it is not one fault with the sunlight below was tested by area.)

**The check against the start run** (`--check`, before any other set is computed): set 0 offline against the run's maps: albedo within 0.005, cloud effect on sunlight and on heat within 2 W/m² each (December: 0.003, −1.3 on sunlight). Missed: one repair, then stop. *Trial of this check beforehand:* on 3a, year 8, **with set 0 only.** No other set is computed on 3a, so that no candidate is seen before the start run.

**What the trial gave (29 Dec):** missed at first (albedo +0.0062, sunlight −2.18). Cause found in the tool: the day's mean sun on clouds always seen at 0 h UTC, while clouds are fewer by day. Mended with the run's own hourly cover; repeated: albedo +0.0024, sunlight −0.87, heat −0.35, **holds** (a first repeat, −1.13, had a wrong sun and is void). Limits unchanged. `docs/plans/earth-tuning-offset.md`, branch `tuning-screen-tool`.

**Recorded with question 411 (closed 29 Dec):** a good part of the sunlight offset is unexplained (−0.9 of −2.2 W/m² on 3a; "half" when the question was decided, before the sun in the mend was corrected), and the direct test on an old run was met only in part (its program had another radiation). The mend was confirmed on step 1: year 8 −1.77 to −0.54, year 9 −1.45 to −0.27, both checks hold. By band the offset stays up to 3 W/m² (tropics −1.5 to −3.1).
**Limits of the single changes (second code review, 29 Dec):** `conv_max` upward can't be computed, because the saved cover is already cut at the run's own `conv_max`; the tool prints "not computable". `conv_coef` downward comes out too strong in the 0.2–0.3 % of layer cells that were cut. So the rule "an effect above 0.5 is a question" can't be answered for `conv_max` upward. The candidates hold both constants and are not affected.
**Sound run:** the tool reads the made energy (±0.10); the smoothing's own share (≤ 0.01) is not in a run's output and must be read by hand.
**Round 2:** the screen gets the start run's score with `--start`; H2 and the choice are read against the start run.
**To be printed after the first candidates:** the screen's foretold change of E1 and E2 beside the real one (`tuning_score.py compare START RUN --screen SCREEN.json SET`).

## 4. Order and price
| step | work | machine |
|---|---|---|
| a. (1) with S1–S4, frozen program with checksum | small Rust change, build, `scripts/check` | about half an hour (*guess*) |
| b. (2) with S5–S9 | the largest part | minutes |
| c. (3), (4) with S10, S11 | medium | minutes |
| d. trial of the check on 3a, set 0 only | small | under a minute |
| e. code review and repairs | – | – |
| **the real screen, after the start run** | – | 39 million columns; 5000 a second and thread measured with cloud and sunlight: 2.2 h on one thread for the radiation alone, **about 1 h on 4 threads** with the rest (*estimate*) |

**Together half a day for one worker, with builds and review (*guess*);** my earlier "1 to 2 days" was a guess too and probably too high. No model run is needed for a to e. Disk: under 1 GB. 1 to 2 threads.
**Can begin before** the owner approves the plan and while the long test runs: a, b, c, d. **Must wait:** the real screen (start run), the case files (smoothing and step).
**Code goes** through a normal PR; (1) leaves every model run unchanged bit for bit, which `scripts/regress` shows.

## 5. To settle before b starts
- **Decided (question 410, 29 Dec):** December's extra candidate "smallest cloud error" stays out. The screen prints that set and its place in J (rank among all sets, and among the allowed ones if it is allowed), as information, never as a pick.
- The seed: proposed 20261230, written into the tool at step b.
