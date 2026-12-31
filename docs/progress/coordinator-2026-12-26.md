# Progress archive: The coordinator's rulings from 26 to 31 December: week of investigation, energy repair, tuning, radiation table, world generator

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 13133–14720); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-26 (investigation-week) — Owner's decision: a week of investigation into all four failed planet tests, the tuning held; plan written, NOT started (coordinator)

Passed on by the advisor at 09:26. The owner's decision: try to solve all four failed tests before the long tuning, so that no further error is locked in and one tuning, done properly, is enough. The plan waits for the owner's start.
- **Decided:** about one week, information only, all four failed tests; beside it the first stage of the showers work and the plant resistance; the tuning held until one decision with everything on the table; about 80 machine hours for the unsettled tilted planets approved.
- **Not decided:** question 264, showers alone or also the longwave before the tuning, question 168 b.
- **Plan (09:28):** [docs/plans/investigation-week.md](plans/investigation-week.md). Nothing of it is ordered or running; it waits for the owner's start in the coordinator's window.
- **Corrections to the advisor's letter, from the record:** Ben 1's two candidates were separated on 23 and 24 December; item 1 has a budget by layer (T21, older set-up), item 9 has none; a shared cause of items 1 and 9 at the ground is not supported; at 0° tilt the balance test may never pass.

### Started by the owner, 2026-12-26 19:00
The owner's start, with at most 12 threads. **Fixed end: 2027-01-02 19:00.** The machine is shared, so 12 threads is the limit for everything together:
tilted planets 4, items 1 and 9 up to 4, dry planet and later the stable column 2, showers column 1, plant resistance 1 (builds included).
Branches: `investigation-dry-planet` (from `lw-info-year`), `stable-column`, `investigation-polar-air`, `showers-design`, `plant-resistance` (from main). Question numbers: 296–299 dry planet, stable column, tilted planets; 300–304 polar air; 305–309 showers; 310–314 plant resistance.

### Plant resistance: questions 310, 311, 312 decided (2026-12-26, 19:14; the advisor in the owner's place)
Design note `docs/plans/plant-resistance.md`, branch `plant-resistance` (ebe8ec3). Checked by the coordinator in the opened papers: eq. (25), 67 s/m, the CLM5 unit conversion. Cover shares not recomputed.
- **310:** r_s in proportion to surface pressure, 67 s/m at 1013.25 hPa. The reference pressure is ours; Earth's covered land then has 62 s/m; both to be said wherever the number is quoted. Left out and stated: the gas the vapour moves through, the temperature.
- **311:** cover as in section 5, every covered class full, all year; no finer cover without its own fit; source and licence in the README.
- **312:** dew and frost not braked, a stated departure from the literal eq. (25).
- **Section 7 frozen as written.** Rows E and F are run first on today's model, key absent; a miss there is reported before building, the limit does not move.

### Plant resistance: question 313 decided (2026-12-26, 19:21; the advisor in the owner's place, as proposed by the coordinator)
Rows E and F on today's model, key absent (branch `plant-resistance`, bac0033; both rows repeated by the coordinator, identical). E met. **F (2 %) missed by today's model at 1 h: 7.2 % at a noon sun of 600 W m⁻²;** 15 against 7.5 min at most 0.2 %.
- F stays frozen and stands as "missed by today's model" at 1 h. Its part 7.5 against 15 min keeps 2 % and must be met with the key on.
- **F2, added after F's numbers on today's model and before any build:** with the key on, the spread over 7.5 min, 15 min and 1 h is no larger than today's in the same sun, for each of the same nine suns.
- The swing is question 315, a known fault, no repair now. The build may start.

### Polar air (items 1 and 9): plan accepted, runs started (coordinator, 2026-12-26, 19:25)
Branch `investigation-polar-air` (9e03a83), plan 701cb15 committed before any budget was read. Checked by the coordinator: the restarts of the old and of today's program after 5 days are byte-identical in all four cases. The rules of its sections 3 to 5 are accepted as written.
Item 9 at T42: about 6 h per run (estimate from 20 days), so inside 24 h; against T21 both the grid and the step (20 to 15 min) change. No answer yet.

### Dry planet and tilted planets: checkpoint accepted (coordinator, 2026-12-26, 19:30)
Branch `investigation-dry-planet` (579b8c6). Offline the 54-term form is right in Ben 1's dry air, in both states: within 1.0 W m⁻² outgoing and 1.2 downward of the line-by-line reference for globe, day and night (errors of the reference 2 and 5). Read by the coordinator in the output of the control's columns; not recomputed.
Prediction for the run committed before it started: 211.9 K, error guessed at 4 K. "Settled" there is the worker's own rule, disclosed. Both runs are going. Section c (stable column) starts now in a folder of its own, `tcm-wt-column`, branch `stable-column`, questions 316 to 319.

### Stable column: questions 316 and 317 decided (2026-12-26, 19:39; the advisor in the owner's place, as proposed by the coordinator)
Plan `docs/plans/stable-column.md`, branch `stable-column` (e7ad36b); no number of our own model known when this was decided. Checked by the coordinator in the opened papers: Cuxart et al. (2006) Table IV, start profile, wind, roughness.
- **316:** the driver alone, through `surface.t_ml` as in `examples/bomex.rs`; no key, no change of the model.
- **317:** section 6 frozen as written (LES mean ± 2σ; two of three for the class; own grid by heat flux and u* only). "Candidate" is the strongest word.
- To stand first in the report: the published boundary layer (177 m) is one and a quarter of our layers. And what the case cannot say: calm, strongly stable nights; the published case for those is named, nothing ordered. (By our own record the station nights are most in error when windy: +1.3 K against +0.5 calm.)

### Plant resistance: built, off; the column stage is NOT PASSED; question 314 decided (2026-12-26, 19:53; the advisor in the owner's place)
Branch `plant-resistance` (f1ed30a). **F2 missed in two of nine suns** at the 1 h step, repeated by the coordinator: 800 W m⁻² 2.21 against today's 2.16 %, 900 W m⁻² 2.43 against 1.17 %. All other finished rows met; A (regress) and H (3-D restart) still running. 7.5 against 15 min with plants: at most 0.22 %. The owner was told at once.
- **The status word is NOT PASSED** and stays on the option, through any Earth year and into the owner's report. F2 is not reworded, no constant changed.
- **Work goes on to checkpoint B under one condition, its limit fixed before the number:** with plants, 20 min against 7.5 min within 2 % in all nine suns; 30 min is information. If 20 min misses, the option stops.
- The option is stated as untested above 20 min. The Earth year stays a separate go.
- The advisor's view of F2, its own row: poorly made, because today's spread is erratic from sun to sun; the plants' spread is smooth and a real, modest dependence on a 1 h step.

### Showers design: questions 305, 306, 307 and the column rule decided (2026-12-26, 19:54; the advisor in the owner's place)
Design `docs/plans/showers-design.md`, branch `showers-design` (02e8de9). Nothing built. Checked by the coordinator: shower lengths in the raw table, the top search in `convection.rs`. **Candidate A** (the published scheme whole, no trigger, no free constant).
- **306, first and before any building: the Hadley cell** on the aquaplanet at T21 with prescribed sea, existing keys: today / A without its unbuilt parts / the same without the mixing. More than 26 % lost with the mixing and not without: A goes on without it, thin air stays an open fault. Both lose more: stop. Measure and days fixed before the run; timing first; heating by process and level and the two parts of rain are saved. Allowed by the advisor as the "short look on the globe" named in the note to the owner.
- **305:** the top search is mended only inside A, behind keys of its own; today's search is question 320, a known fault.
- **307:** BOMEX printed, not judged; rain there stands in the report's first lines.
- **Column rule (section 6) frozen, disclosed as not blind,** with: a column that passes row 1 by "above 12 h" must still meet row 3; a restart row (bit for bit, memory in the restart); row 5's number for today's model in every column before the build; A2 alone and A without the mixing printed. All four starts, all columns: **one miss ends the stage, no second form.**
- The Earth step of A belongs to the tuning decision, not to this week.

### Showers: the jump in the heating is printed, not judged (2026-12-26, 20:07; the advisor in the owner's place)
Found by the worker while reading: with design A the rain fades to zero at P_T = 0, the heating and drying of the levels stop at once, as in the published scheme. Row 7 stays as frozen (rain). The jump is printed in K/day per level beside it; no form of ours smooths it. Wording everywhere: "the rain has no jump, the heating still has one, as in the source". A row missed because of it ends the stage like any other miss.
Hadley test: four runs started at 20:00 (plan ea32126 committed before them), about 8 h.

### Stable column (GABLS1) read: our mixing under stable air is too strong in this case (accepted by the coordinator, 2026-12-26, 20:25)
Branch `stable-column` (44e30e0), limits frozen in 947f1bf before the first run. **Read first:** the published boundary layer (177 m) is one and a quarter of our layers, so the runs on our own layers are no verdict on the law; the case is a windy, weakly stable night and says nothing about calm ones.
- **Fine layers: "mixes too much"**, all three quantities high: depth 510 m against 177 ± 16, heat to the ground 3.3 times the reference, u* 0.41 against 0.287 ± 0.021; beyond the operational models of 2003 in all three. Our own layers: 2.5 (10 s) to 2.8 (30 min) times the heat, u* inside. The grid matters, the step does not.
- **Where:** the surface law alone is near the recommended one (u* within 2.5 %, heat 2 to 18 % more). The excess is in the air: K 8 to 13 m² s⁻¹ at 50 and 100 m against about 1.
- *Read by the coordinator in the code, not tested:* the brake for stable air uses only the Richardson number between the ground and the lowest level, for all heights; with the lowest level at 3 m it is near zero, so K = κ u* z without a brake. With ours at 58 m the brake is weak too. The stability higher up enters only through the depth (Ri_c = 1).
- **"Candidate" for Earth's warm windy nights, no more; the sign is wrong for item 1; nothing about item 9.** Checked by the coordinator: `score.txt`, the profile of F, the figure, the formula. No repair ordered.

### Stable column: a second step, question 318 decided (2026-12-26, 20:25; the advisor in the owner's place)
Yes, as information: one day, minutes of machine, no 3-D run, no repair, no default, changes in the driver or test code only. (a) Frierson et al. (2006) opened first: is our form the paper's as printed, and at which lowest-level height was it used; (b) Ri_c 0.25 and one published law with local stability, fixed from sources with their meaning written before the runs, each on fine layers and on ours at 30 min; (c) which part carries the excess, by the frozen classes; (d) where else this brake acts, and which judged cases have a stable layer over much of their surface. A repair would be a new item for the owner's one decision.

### Stable column, second step read: the depth of the layer carries most of the excess (question 318; accepted by the coordinator, 2026-12-26, 20:45)
Branch `stable-column` (22f38d1), rules and readings committed at 45e2fdb before the runs. Checked by the coordinator in `score_with_F1.txt` and the figure; the equation in the paper not re-read.
- **Our form is the paper's** (Frierson et al. 2006, eqs. 16–20, Ri_c = 1): a limit of a published scheme, made for a dry planet where it is the convection. One symbol is our reading (eq. 20 prints Ri without saying at which level), with a small effect.
- **Correction of my entry of 20:25:** the brake taken from the lowest level is not the main part. Taken from each height (B) it removes 9 to 26 % of the excess on fine layers and 1 % on ours. **The depth does:** Ri_c 0.25 in the depth alone removes about 70 % of the excess in depth and heat on fine layers, 55 % of the heat on ours; in depth and brake 70 % on both. Fine layers u*: only 17 to 23 %.
- **No rule tried is inside the published band.** Ri_c 0.25 gives h 273 m and 1.7 times the heat (today 510 m, 3.3 times). A law of local stability had no class: not converged with 10 s steps; with 1 s steps it lay inside, seen after the fact, a hint only.
- **Reach:** the only boundary layer of the world runs, on all surfaces. Downward heat flux in the mean over 62 % of item 1 fast, 57 % of Ben 1, 67 and 37 % of item 9 (none poleward of 60°). For item 1 less mixing has the wrong sign.
- **For the owner's one decision:** a new item, "mixing under stable air", not designed; it would touch items 1, 2, 3, 9, Ben 1 and the tuning. Nothing ordered. No constant is to be chosen on this one case.

### Plant resistance: checkpoint B accepted, question 321 decided (2026-12-26, 20:56; the advisor in the owner's place)
Branch `plant-resistance` (7d79217). **Column stage NOT PASSED** (F2); the condition of question 314 is met (20 min: at most 0.38 %, limit 2). Rows A (seven cases identical) and H (threads, restart, cover 0) met; read by the coordinator in the logs.
- **The Earth-year rule (section 11 of the note) is frozen, with two changes made before any run:** (1) evaporation of Amazon and Congo is a harm row of its own, same form as the others, disclosed as added with the offline number known (5 to 15 W m⁻² less where the model is right today); (2) **two judged years, 8 and 9,** with the allowances worked out for mean of two against mean of two.
- The run keeps its place this week and starts after the polar-air chain (about midday, 27 December), though NOT PASSED is likely: the owner needs the size of gain and harm. Before it: key off, three days, bit for bit step 1.

### Plant resistance: Earth years ready to start (accepted by the coordinator, 2026-12-26, 22:25)
Branch `plant-resistance` (3e509c7). Checked by the coordinator: 614 of 615 files of the three-day run with the key off equal step 1's, `meta.json` differs in the commit alone; the case differs from step 1 in the two keys, the length and the description; start script read.
- Allowance for Amazon and Congo 5.1 W m⁻² against an expected fall of 5 to 15. Limits otherwise as decided.
- **Known weakness, disclosed before the run:** two unchanged years against two gave a false harm in one of three trials (temperature by region and month 0.59 against 0.54 K; from coarser saved data). No limit was changed for it. A single harm just above its allowance is weak evidence; the report has to say so.
- Start by the coordinator's word after the polar-air chain; about 6.5 h, 4 threads, 11 GB.
- All runs stood still from 21:08:45 to 22:11:19 (frozen in memory, resumed); their wall times include this.

### Dry planet with the 54 terms: 215.2 K, by the frozen rules UNDECIDED (question 322; read once, checked by the coordinator, 2026-12-26, 23:40)
Branch `investigation-dry-planet` (7d43810). Return code 0, 1098 days.
- **The plan's answer: no row applies.** Not settled (trend -1.03 K over 366 days, limit 1.0) and outside the form's stated range (1.08 % of the air below 150 K, limit 1 %). "The longwave is the cause" may not be claimed from this run.
- **The numbers:** 215.18 K (accepted 209.5 to 223.5; last 366 days 214.68; predicted 211.9 +/- 4). Today's form 228.27. The change of -13.1 K lies on the night half (-25.0 K; day -1.2 K). Longwave down 55.4 against 86.1 W m⁻².
- **After the fact, changes nothing above:** the trend's own error is 0.43 K, so the limit lay near the noise; holding the cold air at 150 K changes the outgoing longwave by 0.05 W m⁻² offline (the reference stops at 150 K too).
- The scheme stays NOT PASSED and off. Dry air only: moist air, where it failed, is not touched. About 3 times the time of the judged run (loads differ).
- Tilted planets: 23.5°, years 21 to 30, NOT EQUILIBRATED (+0.087 K/yr, before +0.111; top less residual +0.469 W m⁻²). Next piece runs.

### Question 322 decided (2026-12-26, 23:38; the advisor in the owner's place)
- The week's report says "strongly supported, not established by the frozen rule", with both misses beside it; the plan's word stays "undecided".
- **Ben 1 with 54 terms goes on for 732 days, information only.** Fixed before the run: it cannot change "undecided" and gives no word of its own. Printed: mean and trend of the last 366 days, share of the air below 150 K. Reason: is 215 K where the planet stays, or a point on the way down?
- The longwave question stays with the owner's one decision at the end of the week.

### Polar air, items 1 and 9: step 3 read, "cause still unknown" for both (checkpoint 2; checked by the coordinator, 2026-12-27, 01:54)
Branch `investigation-polar-air` (8a1e86f), ring poleward of 80°, read once by the frozen plan. 20 blocks, rc 0, residual at most 9e-12 K/day.
- **Item 1, fast:** the winds bring 103.6 +/- 2.2 W m⁻², nearly all by passing eddies; the pole is about 9 K too cold, worth about 24 W m⁻². Numerics excluded (0.5 %). The boundary layer takes 29 W m⁻² from the layer that is too cold (34 % of the cooling, or 60 % if the winds count as one term: depends on the listing, said in the entry).
- **Item 9, 3 minus 1 bar:** rain excluded (-0.4 of 10.5). Eddies bring 48 W m⁻² more, 38 of them below σ 0.4: **the extra heat does reach the lower air,** against the picture so far. There 14.6 replace lost condensation heat, 10.5 go to the mean flow, 12.2 are left. Numerics count narrowly in one layer (12.5 %, 3.3 se; one hit in eight tests): weak.
- Equator minus pole 40.9 and 40.8 K: still no change with pressure. The old difference between the two poles was scatter.
- A budget shows where heat goes, not that a term is wrong. Open: question 323 (how to start the smoothing run; a run with shallower mixing). The T42 pair of item 9 runs, end about 14:00.

### Question 323 decided (2026-12-27, 01:55; the advisor in the owner's place)
1. **Smoothing run (ii) from labelled copies** of the two restarts with 12 h in the settings record. Originals and the program's check untouched; copies named so that nobody takes them for case restarts, not in the repository; written into plan and entry.
2. **A run with shallower mixing (Ri_c 0.25 in the depth only), information only,** items 1 and 9. It departs from the plan's "existing keys only", by this decision: the owner has to weigh a mixing repair, and its effect on the planets is a guess without it. Conditions: key on the branch only this week, off by default, bitwise neutral when off, column test first; written before the run what counts as "mixing carries a share" (K at the cold layer and at the ground against the run-to-run spread); no result makes 0.25 a repair or a setting; judged numbers printed as "not judged". Order if hours run short: item 1, item 9 at 3 bar, 1 bar.
- Division (coordinator): the stable-column worker builds and tests the key; the polar-air worker writes the readings and runs it. After the T42 pair and the plant years.

### Dry planet, continuation to day 1830: stays near 214 to 215 K (information only; checked by the coordinator, 2026-12-27, 02:25)
Branch `investigation-dry-planet` (15b26b5), rc 0. Days 1464 to 1830: mean 214.47 K (two years before 214.68), trend +1.14 +/- 0.68 K per 366 days (before -1.03 +/- 0.43), largest share of the air below 150 K 1.12 %.
- **No continued fall is seen.** Limit: seven rows a year show only a drift above about 1.4 K per 366 days; a slower one is not excluded.
- As fixed before the run, "undecided" stays, and the wording "strongly supported, not established by the frozen rule" too.

### Showers: the Hadley test is UNDECIDED, the mixing is out (question 306 read; choice open as question 324; checked by the coordinator, 2026-12-27, 03:13)
Branch `showers-design` (fd19727), read once by the frozen rule. Overturning in 10¹⁰ kg/s, years 2 to 4: today 19.9 +/- 0.8, control 15.1 +/- 2.0, A's parts with the mixing **5.1 +/- 1.4**, without it 14.9 +/- 1.7.
- **With the mixing: lost in every reading** (74 +/- 7 % against today). **Without it: 25 +/- 9 % against today, limit 26: undecided;** against the control 1 +/- 17 %. By the rule: report, do not choose.
- Why it is undecided: the humidity trigger makes today's cell a third stronger than the control's, and only 17 % of today's rain at 0 to 15° is convective (78 % without the trigger). More years would hardly settle it.
- **Today's model in the eleven columns misses the frozen rule in every one;** rows 7 to 10 it cannot be tried on, for reasons named.
- **Conflict:** without the mixing the existing parts have no convective rain in the two 0.3 bar columns (share 0.00, today's model too), and one miss ends the stage.
- **Correction to question 320:** the estimate "2 % / 0.2 % of the tropical sea" came from a tool with faults; the size on the globe is unknown.

### Question 324 decided: the showers scheme is built without the mixing, NOT PASSED expected (2026-12-27, 03:14; the advisor in the owner's place)
1. **Form A without the mixing (A5).** This is a decision, not the rule's answer: with the mixing "out", without it the Hadley word stays **"undecided"** in every later text; the odd baseline stands beside it as a fact, not as an excuse.
2. **The frozen column rule is not changed:** eleven columns, thin ones included, one miss ends the stage, no second form. Expected before the build: NOT PASSED on row 5 in both 0.3 bar columns. All eleven run in one set and all rows are read and printed, also after the first miss. If NOT PASSED: not to the globe, not into the tuning, unless the owner decides so knowingly (item C of their one decision).
3. Row 8's columns, named before the build: day50-c, dayland-c, sea285w8-c.
- Added, reading only, at most an hour: why the convective share is 0.00 at 0.3 bar.
- Threads (coordinator): the showers go before the plant years, which start when the item 9 T42 pair ends (about 13:00).

### Key for a shallower mixing built and tested; showers form A built (2026-12-27, 03:40; accepted by the coordinator)
- **`[boundary_layer] ri_crit_depth`** (branch `stable-column`, e098c22, no PR): experimental, off, bit for bit neutral when absent (regress against aa0e175, seven cases); at 0.25 it repeats rule H of GABLS1 to 11 digits; conservation met. **It also makes the layer shallower over ground warmer than the air,** so a planet's answer is not purely one of stable air. A restart does not refuse a changed physics key: the case files decide.
- **Showers, form A without the mixing** (branch `showers-design`, a4d49d6): built, off, experimental; the set of eleven columns runs. **Row 7 has two readings, both to be printed:** met on the states listed before the build; read strictly missed, since the rain still jumps where two layers hold equal buoyancy (15.2 to 11.9 mm/day). Not a stop: the gap was named before the freeze and given to the 295 K, 8 m/s column.

### Showers, form A without the mixing: NOT PASSED; the stage is ended (read once, checked by the coordinator, 2026-12-27, 05:20)
Branch `showers-design` (f4d7b49, no PR). Nine of eleven columns meet every row at 4 of 4 starts; both 0.3 bar columns miss row 5 with share 0.00 (needed 0.5), as written down before the build. One miss ends the stage: no second form, no globe run, not into the tuning unless the owner decides so knowingly (item C).
- **BOMEX: 0.24 mm/day of large-scale rain where the case has none;** today's model does the same, byte for byte.
- **What it cures:** the dependence on the time step, in the nine columns; today's model misses the same rule in all eleven. At 295 K, 8 m/s the top does not jump (0 switches in 200 days).
- **What it does not cure, or makes worse:** over the sea the showers are gone and it rains at every step (row 1 met only by "above 12 h"); only wet land has showers, 8.7 h long. With today's cloud constants the clouds are far too bright (sunlight absorbed 254 to 149 W/m2 in S2, 342 to 266 on wet land). Convection in thin air stays absent; there the scheme asks for no drying at 98 % of the steps. The only remedy tried (the mixing) breaks the Hadley cell.
- Row 7, both readings: met on the states listed before the build; read strictly missed, the rain still jumps where two layers hold equal buoyancy (15.2 to 11.9 mm/day). The Hadley word stays "undecided".
- Keys off: byte for byte main (six cases and today's Earth). `scripts/check` OK, 577 tests. The complete form has had no climate run on the globe.
- **The code stays on its branch this week** (coordinator); whether it goes to main as an option that is off comes with item C.

### Polar air: the key-off test of the mixing key passed; the plant years started earlier (coordinator, 2026-12-27, 05:14)
- Key-off (03:41): program `toyclim_ric` without the key repeats all three planets, 3 x 222 restart arrays bitwise equal; the cases differ only in the key, the description and, in one case, the length (checked by the coordinator).
- The plant resistance Earth years (question 321) started at 05:13:33 and not after the item 9 T42 pair: the showers' threads are free, all our runs use exactly 12. The smoothing and mixing runs still wait for the T42 pair and for a free place.
- Tilted planet 23.5 degrees: third piece also NOT EQUILIBRATED (trend +0.081 K/yr, limit 0.02; +0.411 W/m2, limit 0.3); the fourth and last piece runs.

### Plant resistance, Earth years: NOT PASSED, "Contributes" (question 321; judged once, checked by the coordinator, 2026-12-27, 12:50)
Branch `plant-resistance` (f7eaa50, no PR), run rc 0, whole, rule unchanged since the freeze. Off; the column stage stays NOT PASSED too.
- **Cause:** land evaporation 59.6 to 52.8 W/m2 (X-BASE 38.7), a fall of 6.8 +/- 0.9, a third of the excess of 20.9.
- **Two harms:** Amazon and Congo +14.2 (allowance 5.1; foreseen, strong: they were right and are now too dry), local summer too warm by 0.92 K instead of 0.31 (+0.61, allowance 0.38; not foreseen in size, weaker evidence).
- **Better beyond the allowance:** evaporation by region and month, sensible heat, runoff share, rain over all land. No change to be seen in the net balance at the top.
- **Limit:** land rain falls as much (6.5) as evaporation (6.8), so the run cannot separate the plants' brake from the effect of less rain.
- Two thirds of the excess stay, most of it in northern land, spring and winter. One resistance for all plants also brakes tropical forest; a resistance by kind of plant would be a new form and is not started. To the owner's one decision.

### Tilted planet 23.5 degrees: NOT EQUILIBRATED after all four pieces (2026-12-27, 12:50)
Pieces c2 to c5 (to model year 60): trends +0.087, +0.081, +0.075, +0.094 K/yr (limit 0.02), last imbalance +0.508 W/m2 (limit 0.3). It does not slow down. No fifth piece. The 54 degree case runs since 09:17.

### Work trees cleaned (owner's word, 2026-12-27)
Removed: 14 temporary trees of `scripts/regress` and `tcm-wt-merge` (clean, in main, not used by the merger session). No result touched.

### Item 9 on the finer grid (T42): the grid with its step is a cause, "supported", narrowly (read once, checked by the coordinator, 2026-12-27, 17:25)
Branch `investigation-polar-air` (24a882f). Change of equator minus pole, 3 bar minus 1 bar: T21 -0.06 +/- 0.43 K, **T42 -2.58 +/- 0.28 K**, Kaspi and Showman -5 (+/- 2). Repeated by the coordinator from the raw maps: -2.60 +/- 0.28.
- The frozen limit (-2.5 K) is passed by 0.08 K only, less than one standard error; that the change is not zero is firm (9 standard errors). Excess heat high up falls by 67 % (limit 50 %): "the grid places the heat", not narrow.
- **About half of the paper's change is there; the cause of the other half is still unknown.** Item 9 as judged (T21) still fails; no verdict, and which run is judged stays the owner's.
- Grid and step (20 to 15 min) changed together; 26 levels in both; no finer grid was run, so convergence is not shown.
- The last block's 4.8 h include a stop of the machine from about 12:47 to 17:12. No number is touched.
- Started: shallower mixing 17:13, smoothing 17:18 (12 threads with the tilted lane). Tilted 54 degrees: EQUILIBRATED at its first piece (+0.010 K/yr, +0.254 W/m2; limits 0.02 and 0.3); 0 degrees runs.

### Item 9 with weaker smoothing (T21, 12 h instead of 2.4 h): smoothing is "part of the cause" (question 323; read once, checked by the coordinator, 2026-12-27, 18:45)
Branch `investigation-polar-air` (dc5f6e8), all ten blocks rc 0, no stop rule broken. 3 bar minus 1 bar:
- Excess heat high up 9.03 to 4.11 K, a fall of 54 % (4.92 +/- 0.57; limit 2.26): not narrow, both hemispheres agree.
- Not judged: equator minus pole +0.06 to **-2.71 +/- 0.24 K** (paper -5 +/- 2). Repeated by the coordinator from the raw maps: +0.06 and -2.71.
- **Do not add this to the share of the grid.** At the size of T21's smallest wave the T42 run smooths about 230 times less and this run 5 times less; both end near the same place (-2.6 and -2.7). They may be one effect seen twice (a reading, not tested).
- The whole planet cools by 0.9 K at both pressures. Time step unchanged here (20 min). The other half of the paper's change still has no known cause.
- **No setting follows from this.** The smoothing may not be chosen on a planet benchmark. Follow-up asked as question 325.

### Question 325 decided: first the spectra, then one T42 pair with other smoothing (2026-12-27, 18:41; the advisor in the owner's place)
1. First the energy spectra near the cut-off of the runs that exist, then item 9 at 3 and 1 bar on T42 with changed smoothing. Information only; neither may be used to choose a setting.
2. The changed run takes the smoothing (order and time) printed in Kaspi and Showman 2015 or Frierson et al. 2006, if both are printed and existing keys can set them; otherwise the time times 5. Beside it: what our cases have today and where that came from.
3. Labelled copies of the restarts; limits committed before the start, with three words: "one effect", "more is hidden in the smoothing", "the finer grid needs less smoothing help". Judged number "not judged"; spectra of the new pair saved.
4. **For the owner in person, in the week's report, as a question:** judging item 9 at T42, or with another smoothing, changes the owner's criterion or a default.

### Question 325: the paper itself smooths over 12 h; the T42 pair with the paper's smoothing started 18:52 (2026-12-27; checked by the coordinator)
Branch `investigation-polar-air` (8d82dd2, plan section 10; limits committed 295099a, before any spectrum was looked at).
- **Kaspi and Showman 2015, p. 4:** del^8, "a damping time scale of 12 hrs at the smallest resolved scale" (read by the coordinator in the PDF too). **Ours, in items 1 and 9 at T21 and T42: del^8 and 2.4 h**, the code's default since M0, from Held and Suarez 1994; not tuned, and not from the papers of these items. SPEC.md 4.5 gives 2.4 h "at T42"; at T21 the same time smooths the same waves about 230 times more.
- **Spectra, by the rule written beforehand:** T21 with 2.4 h "smoothing too strong" at both pressures; T21 with 12 h "neither"; T42 with 2.4 h "neither" at 1 bar, "cut hard" at 3 bar. Energy piles up in no run. T42 is the yardstick, no truth; five or six instants per run.
- **The pair** (3 then 1 bar, T42, 12 h, about 6.4 h) runs with exactly the paper's setting. Four words: "one effect", "more is hidden in the smoothing", "the finer grid needs less smoothing help" (hardly reachable), "undecided". Only changes from about 1.0 K on can be significant.
- It is one run more than the plan of the week had for this line; allowed by the decision on question 325, inside the 12 threads.
- **Wider than item 9:** the Earth, item 1 and item 7 use the same 2.4 h. Asked as question 326: measure its effect on the Earth before the tuning.

### Question 326 decided: three Earth years with 12 h smoothing, information only (2026-12-27, 18:53; the advisor in the owner's place)
1. Step 1 of the ladder, years 7 to 9, 8 and 9 read; labelled copy of the restart; only the smoothing time changes (2.4 h to 12 h). Sheet and allowances as frozen for the plant years; per row "better beyond the allowance", "worse beyond the allowance" or "no change seen". No "passed", no pass rule.
2. Stability watch rows written before the start (Courant above 0.8 and above the limit, smallest and largest temperature, energy at the grid scale). If the run stops or needs a shorter step, that is a result; **no second value is tried this week.** 12 h is the one published value we hold for this operator at T42.
3. Beside it, reading only: what published Earth models use at T21 and T42, and where our 2.4 h was first written.
4. The default (SPEC.md 4.5) and item 9's criterion stay the owner's in person, as questions in the week's report.

### Question 326: the Earth years with 12 h smoothing are accepted for the start (checked by the coordinator, 2026-12-27, 19:15)
Branch `earth-smoothing` (fc18e2c, plan `docs/plans/earth-smoothing.md`). Case against step 1: only the smoothing time, the length and the labels; start copy: 224 files equal, settings differ in the smoothing time alone; step 1's own program. The run starts by itself when the mixing chain or the tilted lane ends (about 21:00), about 7 h.
- **Published Earth models at T42, time at the smallest wave:** CAM 3.0 14 h (del^4, calculated), ECHAM4 9 h (del^10, web documentation), PlaSim 7 h for the vorticity; ours 2.4 h, the value of the dry Held and Suarez test, in SPEC.md and the code since the first commit without a source there. The operators differ, so the times alone do not compare the models.
- **Four rows of the plant rule have a scatter that was tried on itself** (evaporation by region and month, evaporation of land, sensible heat by region, net at the top): a change just over those limits is weak evidence. The plant years' two harms are in other rows and their three gains there are 4 to 8 times the limits, so the verdict stands.

**Tilted planets, all pieces ended (27 Dec 20:39).** 54 degrees: EQUILIBRATED at its first piece (+0.0104 K/yr, +0.254 W/m2).
23.5 degrees: NOT EQUILIBRATED after four pieces. 0 degrees: NOT EQUILIBRATED after its one planned piece (model year 30: +0.0350 K/yr,
limit 0.02; imbalance -0.470 W/m2, limit 0.3; ice-cap flow +0.429 W/m2, information only, question 168 b stays the owner's).
No further piece is started. The worker of the dry-planet line reads all three. The Earth years with 12 h smoothing started at 20:39.

**Tilted planets extended: owner's decision, 27 Dec about 21:00, given AFTER the first results were seen.** The 23.5 degree planet goes on
for up to 40 more model years, then the 0 degree planet for up to 20, on the 4 threads that become free.
This replaces "No fifth piece" and "No further piece is started" above. **Stopping rule, written before the start:**
1. Each planet stops at the first 10-year piece that `tools/equilibrium.py` calls EQUILIBRATED, or at the stated number of years, whichever
   comes first: 23.5 degrees `_c6` to `_c9` (at most to model year 100), 0 degrees `_c3`, `_c4` (at most to model year 50). No further
   extension without asking the owner.
2. Limits unchanged: trend below 0.02 K/yr, imbalance minus residual within 0.3 W/m2, last 10 years. Same program and case files (checksums).
3. Beside the 23.5 degree run the worker reads from the existing output where the heat goes (ice, ocean, top of the atmosphere, residual).
   If it looks like a leak and not a slow adjustment, the run stops and the owner is told.
4. The runs take no threads from the T42 smoothing pair or the three Earth years with 12 h smoothing: they start when the mixing chain has
   ended, with 3 threads while a worker reads (1 thread), then 4. Results do not depend on the number of threads (SPEC.md, byte-identical test).
Runner: `tcm-wt-physfix/out/bench/item7_c2/lane2.sh`, log `lane2.log`.

**Heat budget of 23.5 degrees (condition 3 of the extension), 27 Dec 21:12: "cannot be told from the saved output"; no leak by the rule, slow
adjustment not shown; the runs go on.** Branch `investigation-dry-planet` 0b31045, rule fixed before in dfc7872. Model years 10 to 60, W/m2:
net at the top 0.322, ice above the cap 0.021, energy made by the model in the air 0.116 (steady, 0.110 to 0.120; process unknown), stores 0.458
(mixed layer 0.394, melted ice 0.038, air 0.026). Limits for a leak: above 0.3, at least half of the stores (it is 25 %), a change above 0.05, or
a surface that does not close: none holds. The net at the top does not fall while the planet warms by 3.2 K, so no end can be named. Shown by
the output: ice cover poleward of 60 degrees falls (south 0.87 to 0.32, north 0.58 to 0.03) and 78 % of the extra sunlight is taken up there.
Expected, not measured: the gap can close once the ice is gone. The coordinator recomputed the budget from `diagnostics.csv` (same to 0.003;
slope +0.025 +- 0.051 W/m2 per K). `_c6` runs since 21:10. The shallower-mixing chain ended well at 21:10; its reading has begun.

**Shallower near-ground mixing (`ri_crit_depth` 0.25, information only) read by the frozen section 7, 27 Dec 21:15.** Branch
`investigation-polar-air` 59c1ee1. Ring 80 to 90 degrees, one standard error in brackets. **Item 1 (T42): "the wrong way":** air at sigma
0.65 to 0.9 -6.56 (1.84) K, ground -10.99 (1.16) K, where +2 was the limit. **Item 9 (T21): "not shown":** X -0.96 (0.63) K (limit -2.26),
rise of the ground +0.05 (0.61) K (limit +1; a rise of 1 K could not have been seen). The layer did become shallower (planet mean -39 %,
-25 %, -26 %). Added after the numbers were seen, description only: in item 1 the winds bring 23.7 W/m2 less just where the layer takes 24.0
less. The coordinator recomputed the ground values from `mean_ts.npy`: item 1 -10.99 +- 1.16 K, planet +0.04 K, coldest point -11.4 +- 1.6 K;
item 9 pole +1.46 (3 bar) and +1.40 K (1 bar). Consequence for the owner's decision on "mixing under stable air": a shallower layer everywhere
helps the column test GABLS1 but moves item 1 further away. The cause of item 1 stays unknown. No default proposed.

**Advisor on both readings, 27 Dec 21:15.** (1) Energy made in the air, 0.116 W/m2 at 23.5 degrees: the worker answers, reading only, which
process, whether the Earth years have it and how large, and whether it scales with the smoothing; above the model's own conservation limit
anywhere it goes into the register of known faults at once. (2) Wording for the owner's item on mixing: "the wrong way" is a finding. With
the shallower layer the pole's ground is 11 K colder, so today's deeper mixing holds it that much warmer and may hide part of item 1's
shortfall (judged 9 K). A repair for GABLS1 is right for the column and moves a planet gate further away unless item 1's heat transport is
cured too. Coordinator's caution: one value of the key (0.25), applied by day as well; the 11 K is not the size of the error of today's mixing.

**Question 327, KNOWN FAULT, registered 27 Dec 21:20: the air's energy does not close where land is high.** Limit 0.5 W/m2 (SPEC.md P1 item 5,
P3 item 4, P4 item 5, P5). Generated world seed 1, T21, one year: 0.83 (17 Dec), 1.34 (17 Dec, land after step 8), 0.555 (18 Dec, newest value
found); the same world with land heights times 0.15: 0.110. It was seen on 17 Dec ("The closure error grows with land height"), no search was
ordered, and it was not carried on as a fault. The sign is not recorded (printed without one). Cause unknown. Coordinator's check over 620 saved
runs of 30 days or more: besides the moist Held-Suarez regression runs (-48, -44; probably because the prescribed heating is outside the sum, to
be confirmed) only one is above 0.5: KS15 rotation 4, T42, 30 days, 0.510 (3000 days: 0.379). Between 0.3 and 0.5: KS15 rotation 4 (T21 0.360,
T42 0.379) and rotation 2 (T21 0.326). Earth, worker's reading: T21 +0.05 to +0.11, T42 -0.010 to -0.025; gate B of P5 -0.300 with another form of
the temperature smoothing. Tilted planets 0.01 to 0.13. Weaker smoothing (12 h) lowers it at T21: 0.174 to 0.056 (1 bar), 0.216 to 0.111 (3 bar).
The tilted planets have no land, so high land cannot explain their 0.116. Next: reading of the code and a list of short tests, brought to the
advisor before any is run. Ruling: the leak rule of plan section F holds for 23.5 degrees only; at 0 degrees the terms are printed, no verdict.

**Tilted planets read, and question 327 traced to the temperature smoothing, 27 Dec 21:30.** Branch `investigation-dry-planet` 700a9d6, plan
sections G and H.
- *Tilts:* 54 degrees settled; 23.5 and 0 not. 0 degrees: trend over years 11 to 30 -0.002 +- 0.012 K/yr, not told apart from a swing; a drift as
  large as the limit is not excluded. Its imbalance stays near -0.45 W/m2 however long it runs, because ice above the 3 m cap carries 0.43 to
  0.49 W/m2 away: it can hardly pass the unchanged test (question 168 b, the owner's). The owner's order for 0 degrees stands (it can still
  narrow the trend); the owner is told before it starts. What the unsettled tilts need: "cannot be estimated". Sign change 44.2 degrees
  (paper's band 54 +- 6), information only; item 7 stays NOT MET.
- *Made energy:* the hyperdiffusion of temperature keeps the mean of T on each sigma level, not the mean of p_s T; the energy fixer returns only
  the wind's part. Undoing and repeating the last smoothing step from saved restarts gives (made / recorded, W/m2): Earth T42 gate B, sigma form
  -0.294 / -0.300; gate A, pressure form +0.008 / -0.022; 0 degrees +0.135 / +0.128; 23.5 degrees +0.100 / +0.117; 54 degrees +0.042 / +0.051;
  KS15 T21 +0.150 / +0.174 and +0.187 / +0.218. Poor fit in two land cases (+0.259 / +0.135; +0.105 / +0.016). **Shown for planets without land;
  for high land an estimate only** (+0.25 to +1.00 with full heights, about 0 with heights times 0.15; recorded 0.555 to 1.34 and 0.110).
- *Moist Held-Suarez:* its prescribed heating is outside the sum; -48 and -44 are not a leak.
- The coordinator read the tool and the argument; the two new tools have no code review yet. Any repair changes the core: the owner's decision.
- Asked of the advisor (DECISION): short T21 runs of world seed 1 that decide the high-land case.

**Question 327 DECIDED (owner's decision given through the advisor, 27 Dec 21:27): yes to all five short test runs,** information only, no repair,
on the one free thread, after the code review of `made_energy_restart.py`. **Register entry, cause:** "the temperature smoothing keeps the mean of
T, not of p_s T; the fixer returns only the wind's part"; shown on four cases, high land not yet; updated once after the runs. **Limits fixed
before the runs:** "the smoothing makes it over high land" if in run 1 the tool's mean over the 9 states lies within 0.10 W/m2 or two errors of
the recorded mean, and run 2 (heights x 0.15) stays below 0.15, and run 3 (sigma form) moves the record by more than -0.3 with the tool following
within 20 %; if one fails "part of it" with the numbers; "not it" if the tool explains less than a third in run 1. The height map is the copy of
18 December, so the recorded 0.555 cannot be checked with it. For the owner's item on a repair the worker reads what published models do, with
page numbers, no design. The repair is the owner's, with the week's results.

**Correction to question 327, 27 Dec 21:41: the high-land estimate of +0.25 to +1.00 W/m2 above is WITHDRAWN.** The code review (branch
`investigation-dry-planet` 9ff7ac7) found that the estimate forgot the smoothing of the heights. Corrected: +0.02 to +0.16, far below the
recorded 0.555 to 1.34. Mountains at rest explain only a small part; weather over them is not in the estimate. Whether the smoothing is the cause
over high land is open. The table for the planets without land was run again: no number changed. The five test runs started at 21:32:53, after the
limits (fc5d4f3) and the reading tool (9ff7ac7) were committed.

**Question 327, test runs read, 27 Dec 22:45. The height map is the copy of 18 December, so the recorded 0.555 W/m2 cannot be checked with it. By the
limits fixed before: "the smoothing makes it over high land".** Branch `investigation-dry-planet` 1ed303f, sections H2, H3, I; 30 pieces, rc 0.
Record / tool, W/m2: run 1 full heights +0.299 / +0.326 (difference 0.026 +- 0.016); run 2 heights x 0.15 +0.087 / +0.100; run 3 sigma form -0.709
/ -0.716, a change of -1.003 against run 1 on the same days, ratio 1.03; run 4 no mass fixer +0.292 / +0.344; run 5 step 10 min +0.329 / +0.364.
The coordinator read the records from `run_health.json`: the same. **Register entry, updated:** cause shown on planets without land and on one world
with high land; that it was the whole of the recorded 0.555 to 1.34 on the older maps is likely, not measured (this map made 0.30, inside the
limit). Mass fixer and time step do not explain the rest (about -0.03, three pieces each). Whether the badly fitting land cases come from
their single day of the year: 90 days cannot show it.
*Published models (documents only, not all pages read by the coordinator):* CAM 3 corrects partly to pressure surfaces and closes the whole energy budget every step by one
number added to T; GFDL's spectral core has such a fixer as an option; IFS and SPEEDY correct to pressure surfaces, no energy fixer mentioned;
ECHAM5 and PlaSim mention neither. **For the owner at the end of the week:** whether the model gets a repair, e.g. a fixer for the whole budget.
It would change the core for every planet and Earth's reference; nothing is proposed or built.

**Night of 28 Dec, 02:00.** 23.5 degrees `_c6` (years 60 to 70): NOT EQUILIBRATED, +0.0627 K/yr (limit 0.02), imbalance less residual +0.459 W/m2
(limit 0.3); the lowest trend so far, the imbalance unchanged. `_c7` runs since 01:54 with 4 threads. The T42 pair with 12 h smoothing ended well at
01:59 (10 blocks, rc 0); its reading by section 10 has begun.

**Question 325, the T42 pair with the paper's smoothing (12 h) read by the frozen section 10, 28 Dec 02:05.** Branch `investigation-polar-air` f4f3b66.
Equator minus pole, 3 minus 1 bar, K (paper -5 +- 2): T21 2.4 h +0.06 (0.53), T21 12 h -2.71 (0.24), T42 2.4 h -2.58 (0.28), **T42 12 h -3.56
(0.23)**. Frozen word: **"undecided"**, because the two readings differ (rows -0.99 +- 0.37 "one effect"; equal areas -0.92 +- 0.28 "undecided").
Excess heat high up X: 9.03, 4.11, 3.00, **1.13 (0.15)** K: "part of the cause at T42" (-62 %). Spectra with 12 h: "neither" at both pressures.
Item 9 is **not judged** by this: with the paper's own grid, order and time the model stands inside the paper's range (-3 to -7), but a judgment
with other smoothing is the owner's decision. Added after the numbers: grid or smoothing alone gives most of the change, both together about 1 K
more, not the sum. Energy made in the air at T42: +0.010 and +0.016 at 2.4 h, -0.044 and -0.047 W/m2 at 12 h; the smoothing still makes +0.02 to
+0.03 there, so a loss of 0.06 to 0.08 has another, unknown cause. It is far too small to explain the 0.9 K colder planet at T21.
The coordinator recomputed equator minus pole, T_s and the made energy from the saved blocks: the same.

**Question 326, three Earth years with 12 h smoothing read by the frozen plan, 28 Dec 04:25.** Branch `earth-smoothing` 9dd2364, plan section 6;
information only, no total verdict, no proposal of a default. Of 13 rows 12 "no change seen", one "worse beyond the allowance": rain of the driest
land class 303 to 375 mm/yr (observed 116; +0.210 +- 0.095, allowance 0.191), only just, and the gate's own years range from 315 to 396. Beside
it 6 of 18 rows change: smoothed energy 1.71 to 1.31 W/m2, clouds 0.560 to 0.572 (observed 0.674), high cloud 0.364 to 0.385, low 0.357 to
0.347, middle 0.191 to 0.183, cloud water 55.1 to 53.5 g/m2. Net at the top 3.08 to 3.50 W/m2 (CERES 1.02), within the allowance. Spectra: 200 hPa
"energy piles up" (1.07 of the power law, no hook), 850 hPa "neither". Mean rain not spottier (added afterwards).
*Stability:* largest Courant number 0.799 against 0.732 with 2.4 h; days above 0.7: 9.3 a year against 3.7. Vertical number 0.861, 11 steps above
0.8 on one day (3219), none above 1; 0.709 and none with 2.4 h. **Reading of SPEC.md 9.8:** its trigger for a shorter step names the horizontal
spectral number only, so it was not reached; the vertical number stays a point to watch if 12 h is ever proposed.
*Energy made (question 327):* -0.055 W/m2 against -0.016 to -0.020 with 2.4 h; a steady loss, cause unknown, a tenth of the limit.
The coordinator checked the stability numbers and the closure in `run_health.json`.

**Question 328 DECIDED (owner's decision given through the advisor, 28 Dec 04:25): two more information runs with 12 h smoothing, no further value.**
1. *Item 1, fast rotation, T42:* yes. Limits of the mixing run, unchanged: "a share" if the air at sigma 0.65 to 0.9 in the ring 80 to 90 degrees
   or its ground warms by +2 K and by more than its significance; "the wrong way" if it cools by more than its significance; else "not shown".
   Written beside the result: 12 h is not the paper's filter (Merlis & Schneider 2010, arXiv p. 2: wavenumbers above 40 only, 1 h, T85), so "not
   shown" says nothing about the paper's own filter.
2. *Ben 1, judged setting, today's longwave, same length and reading:* at the coordinator's judgment, if threads are free and the case has no
   smoothing of its own. "A share" if the judged mean moves by more than 2 K and by more than its significance toward the range (209.5 to 223.5 K).
Plan and tool committed before each start; stop rules as before; at most 12 threads. Beside it, reading only, for the owner's report: a table of
published smoothing values; costs and choices of a repair of the made energy, no design; one page per failed gate; the stability of the Earth
with 12 h in plain numbers; the driest-land row with the gate's own range; one sentence on the unknown small loss, no search this week.

**Question 328, both runs started; two pages for the owner's report ready, 28 Dec 04:40.** Item 1 (fast, T42, 12 h) runs since 04:31 (limits 20a8c25,
before the start). Ben 1 (12 h, today's longwave) runs since 04:33 (fe32b21); its first 61 days as judged were repeated bitwise.
*Costs of a repair of the made energy* (`investigation-dry-planet` section K): whole-budget fixer 2 to 4 h of work by an agent; better
pressure-surface correction 3 to 8 h; both need Earth's gates again (about 40 machine hours), all judged planet runs about 190; none makes a
failed test pass by itself. Estimates are the worker's.
*Published smoothing values* (`earth-smoothing` e7fa164, section 7): at the smallest wave ours (2.4 h, the Held-Suarez value) is shorter than in
every full Earth model listed at T21 and T42 but PlaSim's divergence at T42 (1.4 h). **But the order matters:** at T42 and wavenumber 28 it is 59 h for ours,
69 h for CAM 3, 290 h for del-8 with 12 h, 490 h for ECHAM (calculated; repeated by the coordinator). CAM and ECHAM shorten the time on
finer grids from about T30, ours does not change. None of the four THAI models has a spectral core.

**23.5 degrees EQUILIBRATED at model year 80, 28 Dec 05:01,** by the unchanged rule: piece `_c7` (years 70 to 80) +0.0144 K/yr (limit 0.02), imbalance less
residual +0.159 W/m2 (limit 0.3), T_s 293.2 K. It stopped at the second of up to four extra pieces, as the owner's stopping rule says; the runs were
extended after the first results were seen. Coordinator's sum from `diagnostics.csv`: net at the top 0.350 to 0.054 W/m2, stores 0.459 to 0.159,
made by the model 0.105 (two thirds of what is still stored). The 0 degrees piece `_c3` started by itself at 05:01, 4 threads.

**Question 328, Ben 1 with 12 h smoothing read by the frozen section J, 28 Dec 05:15: "not shown".** Branch `investigation-dry-planet` 7f2efce. Judged
mean 228.27, new 228.13 K, change -0.14 K (significant from 0.48, limit 2 K; range 209.5 to 223.5). Settled by section B. Day / night 262.3 / 194.0
K, as before. No air below 150 K. Made energy -0.066 W/m2 (loss, cause unknown; -0.046 at 2.4 h). Beside it the 54-term longwave: 215.18 K, not
settled at the judged length. So weaker smoothing is no substitute for a new longwave on this planet; it says nothing on whether the 54-term form
is ready, nor on other planets. The coordinator repeated both means from the
continuous mean `mean_ts.npy` (228.14 and 228.28 K; the tool has 228.13 and 228.27). (Correction: an earlier version of this entry said "from `diagnostics.csv`"; those 13 single
moments give 228.29 and 228.13 K, a change of +0.17 instead of -0.14, both within the significance of 0.48.) Item 3 stays as judged.

**23.5 degrees read as settled, item 7 updated, 28 Dec 05:25.** Branch `investigation-dry-planet` 833bb09, plan sections L and L2. T_s 293.2 K, no ice left.
Ice first (none in the year-end snapshots from year 67), then the warming flattens (from about year 73): the expectation written before is "borne
out", by a small margin; that the ice kept the gap open is consistent with this, not proven. "Settled by the rule, further drift not excluded"
(+0.0144 +- 0.0054 K/yr; it passed at the seventh piece tested, so chance is possible). Over all years no leak by the rule; in years 71 to 80
alone the made energy is 67 % of what is still stored. Final state about 0.14 K too warm from it (estimate, borrowed sensitivity).
**Item 7:** pole less equator -25.20 K at 23.5 degrees (was -34.1), +16.22 at 54. **Sign change 42.1 degrees** (before 45.7 and 44.2; paper's band
54 +- 6), now between two settled cases, so 0 degrees cannot change it. **Item 7 stays NOT MET, further from the band than before.** The signs are right
at every tilt that has a sign test (0 degrees unsettled). The extension and its stopping rule were the owner's, ordered after the first results.

**Question 328, item 1 (fast, T42) with 12 h smoothing read once by section 12, 28 Dec 06:55: "not shown", in the air and at the ground.** Branch
`investigation-polar-air` e77761c, limits and tool as committed before the start (20a8c25); no stop rule broken (largest Courant 0.511, closure
0.073 W/m2). Ring 80 to 90 degrees, changed less control: air (sigma 0.65 to 0.9) 230.12 against 229.35 K, **+0.77 +- 0.95**; ground 233.19 against
233.54 K, **-0.35 +- 0.99** (limit +2 K and significant). **"Not shown" does not mean "no share":** up to +3.4 K in the air and +2.4 K at the ground are
not excluded; a change as large as the missing 9 K is. 12 h is not the paper's filter, so this says nothing about that filter. Planet's mean T_s -0.30 K,
evaporation 0.0 %; none of the ring's heat terms that the tool reads changes significantly (the branch's words "no term in any layer" are too broad).
Air loses energy in both runs (-0.048 and -0.070 W/m2), not by the smoothing; cause unknown. Spectra "neither", at 12 h just on the line (1.02).
No verdict on item 1, no setting; its cause stays unknown. The coordinator repeated both rows with their errors from the saved mean fields, by an
own script. **All runs approved for question 328 are read.** Still running: 0 degrees of tilt.

**0 degrees of tilt: NOT SETTLED after 50 model years, 28 Dec 10:17; the owner's 20 extra years are used up, the run is not extended.** Branch
`investigation-dry-planet` 30c3e55, plan sections M (windows and rules, a13e340, before the maps were opened) and M2. Limits unchanged; extended after the
first results were seen, by the owner's order. Years 31 to 40: +0.0290 K/yr and -0.323 W/m2, both limits missed. Years 41 to 50: **+0.0516 K/yr missed**
(limit 0.02), balance -0.233 W/m2 met (limit 0.3). By the rule "drifts" over years 31 to 50 (+0.034 K/yr), "not told apart from wandering" over 11 to 50
(+0.012). The balance is met in larger part because the stores began to gain heat (+0.054 of +0.090 W/m2), the rest because less ice is thrown away
(0.377 to 0.342; less ice at the 3 m cap). **Correction: the coordinator had told the owner that this planet almost certainly could not meet the balance
limit; it did.** The warming is in the north: 30 to 60 N ice cover 0.102 to 0.053, +0.75 K from years 31-40 to 41-50, the south unchanged, although both halves
get the same sunlight. A swing or the start of an ice retreat as at 23.5 degrees: cannot be told from 50 years. Made energy +0.122 W/m2, as large as
the whole gain of the stores (0.108); arithmetic, no cause, no verdict of the leak rule. **Item 7, row for 0 degrees:** pole less equator -61.52 K, sign
right, unsettled. **Sign change stays 42.1 degrees, item 7 stays NOT MET.** The coordinator repeated trends, net at the top, ice flow, belts and the item 7
row from the saved output by an own script; the split of the balance, the ice at the cap and the chances are the worker's (`item7_icecap.py` has no
code review). **All runs approved for the investigation week are finished; nothing runs.**

**Question 329 (sent to the advisor 28 Dec 10:21, decided 10:22, see below): failed planet gates judged on runs that never took the settling test.** SPEC.md 9.5.2 lets gates
use equilibrated runs only (10 yearly means). Ben 1's judged run has 3.0 years and 19 rows, so the test cannot be applied, and no ruling exempts it; by a
weaker check over the last 366 days it is settled. All statuses stay as they are until the ruling; no run follows.
**Correction, item 7 (rule P-3):** "54 +- 6 degrees" is not a result of Linsenmeier et al. (2015), as entries of this week say ("paper 54 +- 6"). The 54 is
SPEC.md's (P7 item 7), the +- 6 is rule P-2. The paper ran 0, 60 and 90 degrees; its 55 degrees is where the yearly mean sunlight reverses between low
and high latitudes, and where the temperature is "most homogeneous" (p. 26). The criterion is unchanged and item 7 stays NOT MET.

**Question 329 DECIDED (owner's decision given through the advisor, 28 Dec 10:22).** (a) All statuses stay; nothing weakened, nothing re-judged. (b) Every P7 gate,
passed or failed, whose judged run did not take the test of 9.5.2 gets the line "9.5.2 not tested: run too short; settled by a weaker check (numbers)" or
"no check"; the list is made complete in one pass, reading only. (c) For the owner in person, in the end report: may short planet runs be judged by an own
settling check, or must they run to 9.5.2's length, with the machine hours per gate. No run now. (d) Item 7's criterion stays as written; the report says
where 54 and +-6 come from. If Ferreira et al. (2014) differs from SPEC.md's sentence, that goes to the owner as a question on the criterion.

**Set-up differences of items 1 and 9 against their papers, 28 Dec 10:25** (branch `investigation-polar-air` 5fdf0d8, section 13; reading only). Both judged pairs use
the papers' own grey longwave, so **a new longwave would touch neither gate**. **Fault found in item 9's judged case:** the paper's sunlight goes straight down
(eq. 10, exp(-0.08 sigma^2)), ours on the slanted path, so the air takes about 14 to 15 % of the sunlight instead of 7.7 %; freezing is on, in the paper there is
only vapour and liquid. Item 1 was corrected for both on 22/23 December with existing keys, item 9 was not; all runs of this week for item 9 carry
both. Checked by the coordinator in the paper, `gray.rs` and the saved settings. Effect on the gate unknown. Item 9 stays NOT MET. **Question 330 (OPEN, sent to the
advisor):** two pairs of information runs with the paper's sunlight (T21 one change; T42 with 12 h and both changes).

**Question 330 DECIDED (owner's decision given through the advisor, 28 Dec 10:25): both pairs, information only, no status, no re-judging.** R1: 1 and 3 bar at T21, sunlight
straight down only, 2.4 h. R2: 1 and 3 bar at T42, 12 h, sunlight straight down and no freezing. From labelled copies of day 3000, 1500 days in five
blocks. Settling rule, before the start: the first block is always left out; the second too if its value of the judged difference lies more than two errors of the last
three blocks from their mean; all five are printed. R2: a trend above 0.02 K/yr over the kept blocks = "not settled", no reading. No extension without
asking. Limits as for the T42 12 h pair, frozen and pushed before the start. Beside it, reading only: the same two settings looked up for every judged P7
run, passed ones too, in one list with question 329. Whether a corrected case replaces the judged one is the owner's, in the end report.

**All judged P7 runs looked through (questions 329 and 330), 28 Dec 10:30.** Branch `investigation-dry-planet` 221a696, sections N and O, reading only.
- **Item 2, recorded MET, has the same fault as item 9:** all seven judged runs with slanted sunlight, freezing and 2.4 h smoothing; Kaspi & Showman print
  straight down, vapour and liquid only, 12 h. The programs did not have the keys yet. Effect not measured. Status unchanged; question 331.
- **Settling:** no run failed 9.5.2 and stands as passed; only item 7 ever took the test. By a weaker check settled: item 1 (both), item 2 at T42 and at S0 600, item 9
  (both). "Not settled" by the trend only, from four single days: item 2 reference, g = 16, S0 1000 (balance met with wide margin). **Ben 1 "not settled"** over
  days 366 to 1098 (-1.02 K/yr, -0.68 W/m2); **this corrects "settled" in the entries above**, which used wider limits (1 K, 1 W/m2). The window holds the end of the
  cool-down; over the last 366 days the net at the top is about -0.05 W/m2 (coordinator, from the rows), less residual -0.20 (worker; inside the limit of 0.3). Item 3 stays NOT MET.
- Runs of 9.5.2's length for the whole list: about 170 machine hours new, 100 continued (estimate).
- **Item 7, source of "near 54":** Ferreira et al. (2014, doi 10.1016/j.icarus.2014.09.015) ran 54 degrees: temperature gradient "nearly vanishing, but the tropics
  are slightly warmer than the poles" (p. 24). So SPEC.md's sentence is supported by a paper, the turn lying somewhat above 54. Ours at 54: poles 16.2 K
  warmer. At our turn, 42.1 degrees, the poles still get 88.8 W/m2 less sunlight a year than the equator (it turns at 53.9). A fact, no cause.
- Never judged: items 4, 5, 6 and THAI Hab 1.
**Question 331 (OPEN, sent to the advisor):** item 2's status line, and whether the reading of item 7's heat budget by latitude may start.

**Question 331 DECIDED (owner's decision given through the advisor, 28 Dec 10:30).** Item 2 stays MET with the line "judged with sunlight, phases and smoothing that differ
from the paper; effect not measured"; no run now, corrected runs are the owner's question in the report. Item 7: no change of criterion. The reading of
item 7's yearly heat budget by latitude starts now, reading only, questions written first; this departs from the plan's "no search for a cause this week" (the
runs ended early, no machine time). The meaning of "year" in 9.5.2 for planets with a year of 1 or 6 days goes into the owner's question on
short runs. **Items 4, 5, 6 and Hab 1 were never judged: near the top of the end report,** each with what it asks, whether a case exists, its cost and what stands in the way.
SPEC.md lets at most two items fail, so "four failed" is not the whole count; whether unjudged counts as failed is the owner's question.

**Item 7, yearly heat budget by latitude read, 28 Dec 10:40** (branch `investigation-dry-planet` cb4c4d7, section P; plan ecb4c91 pushed before; settled, ice-free runs only). At 54 degrees:
the air carries heat AWAY from the poles (80 to 90 degrees -20 W/m2; about 0.4 PW), and poles and equator absorb nearly the same sunlight (230.7, 233.8). So
**yearly transport and yearly sunlight speak against being what makes the poles warmer; the longwave is consistent with it** (poles lose 209.7, equator 226.2 W/m2;
offline: cloud +28, humidity +12, estimates). Whether the clouds cause the warm poles or follow them: cannot be told (question 235). Against the papers' figures
(read by eye, +-5 and +-2 K): **equator too cold** at 54, 60 and 90 degrees (13 to 16 K, of which our planets' lower mean explains 7 to 12), **winter pole too warm** at
54 against Ferreira (300 against 291 K). Theirs has a full ocean, ours a 50 m slab without currents; in their own test at 90 degrees a slab makes the polar cap about 9 K
warmer in the yearly mean. The ocean does not explain Linsenmeier, who has a slab too and a contrast 11 to 13 K smaller than ours. No cause shown.
Named for the owner, not started: at 54 degrees the wind-driven ocean (11 to 15 h plus the ocean's cost, never run on this planet), and `low_cloud = "rh"` (7 to 15 h).
The coordinator repeated the budget rows and the item 7 contrasts from the saved maps and looked at Figs. 3, 11 and 14; the offline cloud and humidity terms are the
worker's. `tilt_budget.py` (changed) and `tilt_compare.py` have no code review.

**Items 4, 5, 6 and THAI Hab 1, 28 Dec 10:40** (branch `planet-items-unjudged` 92e98e2, reading only): none was ever judged. The owner ordered them on 18 Dec as acceptance runs one at a
time; on 20 Dec they were left to the coordinator to schedule, and that was not done. Item 4: 1 of 3 cases, rule for naming a regime missing. Item 5: no
case, no star spectrum. Item 6: 1 of 3 cases. Hab 1: a case on older settings. Hours at T21, estimates: 14 to 30, 9 to 20 (sign only), 14 to 30, 5 to 8; with slow
settling up to four times that. As SPEC.md is written item 3 counts once, so Hab 1 cannot change the count. Four items have failed where two may, so none of these
runs can by itself bring P7 to accepted. For the owner: does unjudged count as failed, one item 3 or two, T21 or T42, item 5's spectrum.

**Question 330, runs started 28 Dec 10:34** (faafd0b, section 14 pushed before): R1 now, R2 follows by itself; runner `tools/polar_air_sunlight.sh`, 8 threads, added to
the pause tool. No frozen water in the start states. The absorbed sunlight is 230.15 W/m2 (control 238.6; the paper's formula 230.1). R1 can only see changes from about 2 K.

**Question 330, pair R1 read once by section 14, 28 Dec 11:08: sunlight straight down, T21, "not shown"** (branch `investigation-polar-air` 04cbdc3; no stop rule broken). 3 less 1 bar, change by the
correct sunlight: equator less pole +0.52 +- 0.91 K (new +0.58, control +0.06; paper about -5), excess heat aloft X +0.07 +- 0.85 (9.03 to 9.10). Not excluded towards
the paper: 2.0 K and 2.3 K. So the wrong sunlight does not explain the 5 K at this grid and smoothing; a part is not excluded. Mean T_s falls by 0.81 K (1 bar) and
0.94 K (3 bar), polar air at sigma 0.2 to 0.4 by 2.3 and 2.8 K (significant). At 1 bar alone equator less pole changes by -1.8 +- 0.7 K, just not significant: this is
item 2's planet, but without its convection scheme, so it says nothing certain about item 2's trends. Energy closure 0.02 W/m2 larger than in the control,
cause not settled. The coordinator repeated the rows, their errors, the settling rule and mean T_s from the saved maps. Item 9 stays NOT MET. R2 runs.

**Question 330, pair R2 read once by section 14, 28 Dec 13:57: the paper's sunlight, no freezing, T42, 12 h: equator less pole -3.1 K, "at the edge of the paper's range"** (-5 +- 2; branch
`investigation-polar-air` 5f56497, section 14.6; ended 13:55, rc 0, no stop rule broken, settled by the frozen rule, second block kept). 3 less 1 bar:
- **Equator less pole:** rows -3.08 +- 0.18 K (control -3.56 +- 0.23), change +0.48 +- 0.29; equal areas -3.13 +- 0.11 (control -3.50 +- 0.15), change +0.37 +- 0.18: **"not shown"**.
  Not excluded: -0.3 to +1.3 K (rows), -0.1 to +0.9 K (equal areas). So this correction does not bring us nearer to the paper by more than about 0.3 K.
- **Excess heat aloft X:** 1.13 to 2.32 K, change +1.19 +- 0.24: **"the wrong way"**; still far below the 9 K of T21. The high polar air cools by 2.5 K at 1 bar and only 1.6 K at 3 bar; why was not looked for.
- **At each pressure the correction does act:** equator less pole -1.72 +- 0.24 K at 1 bar, -1.24 +- 0.16 K at 3 bar. Nearly alike at both, so little is left in the difference.
  The 1 bar number is significant here, unlike in R1; it still says nothing certain about item 2 (its convection scheme is missing here).
- Mean T_s -0.73 K (1 bar), -0.90 K (3 bar); energy closure -0.051 and -0.053 W/m2 (limit 0.3).
- **Limits:** sunlight and phases were changed together, so the parts can't be told apart, and R1 (sunlight only, T21, 2.4 h) can't separate them. Still not the paper's full set-up: 26 levels
  instead of 30, no weight of water vapour, our own sponge. The control's words by the same place rule: rows "at the edge", equal areas "inside", so "undecided"; "inside its range" said earlier of -3.6 K was by the older rule and in the wrong set-up.
- **Checked by the coordinator from the saved maps:** rows, equal areas, X by block, mean T_s, the settling rule, all equal. With the scatter of the difference itself instead of
  the four runs in quadrature the errors are 0.23 and 0.14 K; no word changes.
- **Item 9 stays NOT MET, nothing is re-judged.** Which case is the judged one is the owner's question for the end report. All runs of the week are finished; none is running.

**Item 7, offline check of the clear-sky longwave ordered, 28 Dec 14:02** (coordinator, on the advisor's suggestion; worker of `investigation-dry-planet`). Saved columns of the settled 54 degree
planet, pole and equator: today's form, the 54-term form, line by line. Question: does today's form hold back heat over the poles as on Ben 1? No climate run, information only, no
word on what the planet would do; limits are pushed before the calculation. It departs from the plan's "no search for a cause this week", as the reading of section P did.
The end report's second draft (`docs/plans/investigation-week-report.md`) waits for it.

**Item 7, offline clear-sky longwave at 54 degrees read, 28 Dec 14:12: "small, undecided", close to the limit** (`investigation-dry-planet` 94fd68d, section Q; plan 54b04c1 pushed before the calculation).
Outgoing longwave, form less line by line: today's form -10.3 W/m2 at the poles, -6.0 at the equator, **poles less equator -4.3** (estimated year -4.8; limit -5, error of the reference 1.4).
The sign favours warm poles. 54 terms: +3.1 and +3.6, no contrast. In size about a quarter of the 16.5 W/m2 by which our poles lose less than the equator, but not a part of it: that number is with clouds (cover about 0.8).
**Not Ben 1's fault:** that one lies in dry air (34 W/m2 too much to the ground, here 3 to 7). Limits: 128 saved columns, two spring equinoxes, clear sky, not a blind test (23 Dec: -5.9 with weaker means), `tilt_lw.py` without code review.
The coordinator repeated both contrasts and the errors of both forms from the saved columns with an own average (-4.25, -4.76). No status, no verdict; item 7 stays NOT MET, its cause unknown.
Going to the 54 terms would let out about 13 (poles) and 10 W/m2 (equator) more in clear sky, so a colder planet is expected; not tested.

**End report of the investigation week finished** (`docs/plans/investigation-week-report.md`), after the advisor's criticism of the first draft. The choices in its section 8 are the owner's.

**OWNER'S DECISIONS after the investigation week (28 Dec 16:17).**
1. Way B. One more attempt at the heat-radiation formula, with the ozone heating repaired alongside it and a pass rule fixed beforehand. End date: 25 January 2027. The other repairs are built and judged beside it; only the tuning waits. If the formula has not passed by that date, the tuning starts without it. The unseen columns may be opened once for the judging, only if all practice rows are met first.
2. Weaker smoothing (12 h) on the finer grid: yes in principle. It becomes the default only after a long Earth test has held, by a stop rule written before the run. An Earth test with it runs on the coarse grid too, and the result goes to the owner before anything is changed there.
3. The made energy is repaired before the tuning, by correcting the smoothing itself. Earth tests again afterwards.

While the machine is free, as information only, with limits written beforehand:
4. The low-cloud run for item 7 at 54 degrees.
5. The pass rules for items 4, 5 and 6 and Hab 1 are written now, and Hab 1 gets an information run. The judged runs come after the repairs.

The remaining questions of the report can wait; those not reserved to the owner go to the advisor. Anything that changes a default, a criterion, or cannot be undone goes to the owner.

**The investigation week is closed by this.** Kept from before: at most 12 threads for all our work (nothing newer was said), no single run over 24 h without the owner, no two repairs in one run, no tuning yet.

**Question 332 DECIDED (owner's decision given through the advisor, 28 Dec 16:20): order of 12 h smoothing and energy repair.** (a) now: T21 Earth pair 2.4 h / 12 h, today's code; a clear gain or harm goes to the
owner at once. (b) beside it: the energy repair, judged at 2.4 h by its own rule written before: made energy on Earth T42 and T21, the high-land world with full and flattened heights, one planet
without land; and the Earth sheet with the plant years' allowances, wanted word "no change seen"; bitwise neutral when off; the switch is the owner's. (c) after it: the long T42 test, 12 h against a
2.4 h control of equal length, both on the repaired code: ten judged years after two left out if each run stays under 24 h, else as many as fit into 20 h, at least six, said before the start. Stop
rule before the run: largest Courant number against the model's own limit (not the warning mark alone), any stopped step, spectrum rule at 200 hPa, smallest and largest temperature. Allowances scaled before the start.
**Advice on the longwave design (passed on to the worker):** cause of every missed row of both tries; entry rows no stricter than the judging; rows lost counted as well as rows gained; numbers of candidates and
adjustments and a cap on terms fixed beforehand; speed as a measured row; ozone rows offline (7, 20, 50 hPa) and in the Earth year (20, 50, 100 hPa); tables below 135 K; Ben 1, the 54 degree columns and
the hot dry CO2 corner inside the rule; P3 criterion 2 to the owner before the freeze; every date a written point where "stop, tune without it" is possible.

**Questions 350 and 351 DECIDED (owner's decision given through the advisor, 28 Dec 16:28): repair of the made energy.** Plan `docs/plans/energy-smoothing-repair.md`, branch `energy-smoothing-repair` 17eb2ad.
- **350, the form: a flux weighted with p_s** after Becker and Burkhardt (2007, doi 10.1175/MWR3348.1, eqs 36, 38, 50): laplace(G) = dT, extra term grad(ln p_s).grad(G), so p_s dT = div(p_s grad G). **Correction:** the coordinator's
  report had CAM's pressure-surface correction in mind; measured offline on saved states it does not keep the energy (high land 0.320 today, 0.598 with CAM's, -0.0001 with the flux form; Earth T42 0.016 and 0.028, 0.130 and
  0.200, 0.0000). It is within the owner's "by correcting the smoothing itself"; the owner was told on 28 Dec. Our own step, not the paper's: del-8 and the reference profile inside it.
- Conditions: identity as a test in the code; conservation tests before any 3-D run; stability rows for the high-land world; off and bitwise neutral; expected Earth closure (-0.03 to -0.05, two faults partly cancel today) written
  before the run. The smoothing's own share (at most 0.01 W/m2) decides; the total's limit is +-0.10, chosen with the offline numbers known.
- **351:** exactly one Earth row "worse" by at most 1.5 allowances = UNDECIDED, years 10 and 11 decide that row alone, once; more or larger = NOT PASSED; "better" counts for nothing.
- Beside it, reading only: does the smoothing of the vapour keep the mass of water?
- The coordinator checked eq. 38 in the paper, the identity with an own program (0.0067 to 6e-13) and four states with the worker's tool. Switching on is the owner's.

**THAI Hab 1, information run started 28 Dec 16:29** (branch `planet-item-rules`; rule and case 874f793 pushed 16:26, tool mended after review fcb0fd3; main aa0e175, T21, 4 threads, expected end about 22:00; checked 16:30). No verdict.
The rule is a proposal and was not written blind: its rows were tried once on the old scouting run. Reported by the worker, not yet checked by the coordinator: (366, the owner's) by 9.5.2 as written Hab 1 can't be judged, since sea ice keeps growing on the
dark side and 2 to 3 W/m2 leave at the top (0.3 allowed); the papers' planetary albedo is the mean of each lit point's albedo, so our earlier 0.197 compared two different quantities (same way 0.220, range 0.19 to 0.31); the
cloud-cover range 0.03 to 1.02 can't fail in practice. 367: star spectrum of the paper instead of a blackbody; 368: T21 or T42; 369: meaning of "year".

**Item 7 at 54 degrees with `low_cloud = "rh"`, information run started 28 Dec 16:29:59** (branch `tilt-low-cloud` 6febf1d; section R pushed 16:22 before it, two additions after the code review also before the start;
checked by the coordinator). One key changed, from a copy of the settled state; 2 to 4 pieces of 10 years, then the control once more with more output; expected end 29 Dec 01:30 to 13:00. "A share" = the contrast
falls by 4.05 K or more and significantly. **What it can't tell, known before the start:** the key does not take low cloud away here (the stable deck covers 0.007 of this planet), it mainly allows more, in sinking air and
at the ground; the clouds over the poles sit mostly higher (sigma 0.2 to 0.7) and are not touched. A null result does not clear the clouds. The coordinator's report to the owner had recommended this run "because the
clouds are the largest open point" without saying so. The control will measure the cloud term (+28 W/m2, an offline estimate so far) for the first time.

**Questions 365, 367, 368, 369, 371, 373, 374 DECIDED (owner's decision given through the advisor, 28 Dec 16:36): pass rules of items 4, 5, 6 and Hab 1.** Rules: `docs/plans/planet-item-rules.md`, branch `planet-item-rules` b08025b. No judged run before the repairs.
- 365 albedo of Hab 1 measured the paper's way. 367 the paper's star spectrum, not P-5's blackbody (P-3). 369 "year" = whole orbits nearest to 365 days. 371 item 4 with the coolest planet of each star.
- **368** judged at T21, every verdict names the grid; T42 only if undecided and with the owner's word. On which grid a planet gate is judged when its paper used a finer one goes to the owner once for all items; until then no T21 verdict of these four is final.
- **373** item 5: sign first, size runs only after a right sign, "met" only when the size is known. **374** the judged pair uses the paper's ice albedo (small key, not built yet); ours is printed beside it.
- **For the owner in person, facts being looked up:** 366 (one settling check for all planets with growing ice, together with 168 b and question 8 of the report), 370 (item 4: SPEC.md gives mid-latitude jets to the fast planets, the paper to the intermediate ones; advice: follow the paper), 372 (item 6:
  SPEC.md asks for rising cloud cover, the paper's text shows only rising albedo; advice: keep the row).
- **The count:** with items 1 and 7 failed, a miss on item 4 or an "undecided" on item 6 already closes the door to two failures. An old, unsettled run suggests a clear miss on item 4 (70 m/s where the paper has at most about 14).
- The coordinator checked the THAI ranges (Table 4, P-2), the thresholds of item 5 (92 and 73 %), the regimes of item 4 and the text of Yang et al. (2013) in the papers; the wind speeds read off the paper's figures are the worker's.

**Earth with 12 h smoothing on the coarse grid (T21), pair started 28 Dec 16:35:48** (branch `earth-smoothing`; plan, limits and tool adb8d47 pushed before; record ed300ca; checked by the coordinator). 12 years each from a cold start, prescribed sea,
today's defaults, 1 thread each, years 3 to 12 read; the 2.4 h run is read first and its allowances pushed, then the 12 h run once. Expected end about 09:30 on 29 Dec.
**Correction to question 332 (a):** the result goes to the owner in any case, as ordered (the result before anything is changed there); a clear gain or harm only decides how fast.
**Clarified in (c):** "repaired code" means with the energy repair switched on in both runs. If the repair does not pass, the long test does not start; what then goes to the owner. **Open (question 355, to the advisor):** the spectrum rule at 200 hPa is already missed by the three 12 h
years known (1.07); SPEC.md 9.8 asks for a shorter step above a Courant number of 0.8, and 12 h reached 0.799; no word yet on made energy at 12 h and on false alarms.

**Energy repair: row A0 of the frozen rule MISSED, work stopped, 28 Dec 16:40** (`energy-smoothing-repair` 8619fcd; rule frozen 10ef249 before the build). The identity on the model's grid gives 2.3e-8, limit 1e-9. Nothing adjusted; stage B not started.
Cause, measured: the sum over the model's grid is not exact for exp(ln p_s); on a grid twice as fine 2.1e-16 (high land 5.3e-7 to 2.9e-15). The coordinator's own program shows the same (7.1e-7, 5.7e-13). **Own share:** the coordinator's 6e-13 in questions 350 and 351 was
computed on the finer grid without saying so, and the limit was set without a trial on the model's grid. A1, A2 and A4 hold (energy per level 0.014 to 0.098 % of today's form, limit 1 %; resting air 0.553 m/s, limits 0.61 and 1.02); A3, A5, A6 open.
Reading beside it: Earth T42 and the high-land world do not smooth the vapour, so no water is made there; `moist_held_suarez*` do, 0.0005 and 0.0007 mm/day (limit 1e-3). **Question 353 (OPEN, to the advisor):** may A0 be judged on a grid twice as fine with the limit unchanged? The owner was told at once.

**Question 355 DECIDED (owner's decision given through the advisor, 28 Dec 16:41): rule of the long T42 test of 12 h.** (1) Stop only on a hook or growth from year to year beyond 2.8 errors; the old spectrum rule stays as a row of the reading, and
"energy piles up" counts as "worse" and goes to the owner as an open harm; same number for the control. (2) SPEC.md 9.8 holds: test and control with a shorter step from the start, the largest usual step for which 0.799 scaled stays below 0.75; if six judged years pass 24 h, fewer, at
least four, else the owner. **So 12 h on Earth at T42 would bring a shorter step with it, a second default with a cost in speed.** The step's own effect is read apart: new control against the repaired code's Earth years with today's step (coordinator's
change of the advisor's "existing years", which are without the repair and would mix two changes). (3) Made energy within +-0.10 W/m2, own share at most 0.01. (4) Rule of 351; deciding years past 24 h in sum need the owner. (5) If the energy repair does not pass, the test does not start and the owner is asked.

**Question 353 DECIDED (owner's decision given through the advisor, 28 Dec 16:42): the energy repair goes on.** A0 as written stays MISSED in the record; the test on the model's grid stays in the code as a printed number. New row A0b, frozen before the test is changed: the same identity
on a grid twice as fine, limit 1e-9 unchanged, labelled as added after the miss. **The final word can't be a bare "PASSED":** "all rows hold except A0 as first written; A0b holds"; the owner decides on switching it on with that sentence in view. Stage B also prints the remainder of A1 for
every world, limit 1 % as written. No criterion of the owner's is touched; the owner was told of the miss and is told of this ruling.

**Question 356 decided (coordinator, 28 Dec 16:43): the long T42 pair runs on the case of the energy repair's Earth years** (ladder step 1 with the sea roughness key, repair on), not on today's defaults. Else the comparison for the step's own effect would mix step and sea.
Limit to be said with the result: the sea roughness key is off by default. The shorter step is 10 min; probably four judged years after two, 20 to 23 h a run (estimate, `earth-smoothing` 0a239db). Above a Courant number of 0.8 at that step: "not held" (SPEC.md 9.8).
"Energy piles up" is not counted as the one false word of question 351, but the final word always carries it.

**Four questions put to the owner, 28 Dec 16:45** (facts: `planet-item-rules` 808875c, section "For the owner"; checked by the coordinator: quotes of items 4 and 6 in the papers, LMD-G's ice limit in its file).
1. **Settling (366, 168 b, question 8 of the report):** trend as in 9.5.2 with its error printed; balance after counting heat that goes into growing ice, snow and ice thrown away; a cap flow above 0.3 W/m2 is named in the verdict. The worker's first form (trend with its error under 0.02) was withdrawn AFTER its numbers were seen: it would have
   made 5 of 6 gates undecided. The ice part changes no verdict; items 2 and Ben 1 were too short for the test in any form (known, question 329). 0 degrees stays unsettled by its trend.
2. **Item 4 (370):** follow Haqq-Misra (fast planets: "very strong superrotation at all latitudes", p. 15), correct SPEC.md's sentence.
3. **Item 6 (372):** keep the cloud-cover row, sign only. **Correction:** the 2013 paper is silent on cover, but Yang and Abbot (2014), same planet, say more sunlight produces "more clouds" (no number for cover).
4. **Grid:** T42 for items 1, 2 and 9, T21 for 7 (as its paper); 3 to 6 at T21, T42 only if undecided. Cheap at T42: items 2 and 9, together about 28 h (estimate; up to 71 with a 5-minute step for item 2). Items 4 to 6 there 90 to 245 h each.
In THAI, two of four models let ice grow, LMD-G stops it at 1000 kg/m2, the UM only changes the albedo (inference). `tools/own_settling.py` has no code review; `thai_hab1.py` still has the withdrawn trend rule and must change before a judged run.
**To correct on `investigation-dry-planet`, section O1:** 0 degrees, years 41 to 50, misses 9.5.2 by the trend, not by the balance.

**The owner passed the four questions on to the advisor, 28 Dec 17:17**. The advisor's answers to these four count as the owner's, criteria included. Read by the coordinator for later: questions go to the advisor first;
switching anything on for good, starting the tuning, #65, deletions and whatever can't be undone are still shown to the owner before.

**Questions 366, 168 b, 370, 372 and the grid of the planet gates DECIDED (by the advisor in the owner's place, on the owner's word of 28 Dec; 17:19, recorded 17:19).**
1. **Settling, one rule for all planets:** trend below 0.02 K/yr as in 9.5.2, its error printed and judged for nothing; balance within 0.3 W/m2 after counting the heat that goes into growing ice, snow and ice removed above a cap; "year" = whole orbits nearest to 365 days, ten of them. Ice removed at more than 0.3 W/m2
   stands in the verdict's own line. Withdrawn first form: the trend with its error under 0.02; withdrawn after its numbers were seen (5 of 6 gates undecided), because ten years of ordinary weather leave an error larger than the limit. Statuses stay as in question 329. **Gates judged anew run to the full length; too short is not judged, no weaker check.** Hours are said before each run.
2. **Item 4:** Haqq-Misra's patterns; SPEC.md's sentence corrected. An old run suggests a miss under either sentence, so the correction does not help us.
3. **Item 6:** the cloud-cover row stays, sign only, second source Yang and Abbot (2014), p. 4.
4. **Grid:** T42 for 2 and 9, T21 for 7, items 3 to 6 at T21 and T42 only if undecided, item 1 at T42 with the paper's T85 named as a limit. **Said plainly: item 9's judged grid was changed after an information run on that grid had been seen at -3.1 K against an edge of -3.0.** It is judged by a new, longer run, error fixed beforehand, the paper's sunlight
   and phases, only the smoothing that is that grid's default on that day. **Item 2 is judged anew by the same rule at the same time and loses its pass if it misses.** Runs over 24 h need the owner's word. All after the repairs.
SPEC.md is changed in a docs PR (branch `spec-planet-gates`), opened when the advisor has seen the text and **not merged before 29 Dec 10:00**, so that the owner can stop it.

**PR #188 opened, 28 Dec 17:21** (head b710a392; SPEC.md and one progress entry with the three records; advisor read the text). **Merge order not before 29 Dec 10:00** and only if the owner has not objected and the checks are green. One reason in the grid sentence differs from the advisor's words: Ben 1 at T42 would take about 9 h, so "exceeds the limit" holds only
for the runs with an ocean; the papers' grids lie nearer to T21.

**Failed checks on GitHub, looked at on the owner's question, 28 Dec 17:25.** 37 of the last 200 runs since 26 Dec failed, all on five working branches; main is green (last four runs). `investigation-polar-air` (18): cases with the key `ri_crit_depth`, which that branch's code does not know. `planet-item-rules` (5): the Hab 1 case needs a star spectrum that is not in git.
`stable-column` (7): a style rule in `gabls1.rs`. `plant-resistance` (5): own time-step test, green since. `energy-smoothing-repair` (2): row A0 left failing on purpose, green since. The coordinator had not watched the branches' checks. Now in the workers' rules. Before anything of the first three goes to main it must be green.

**Design of the last longwave attempt received, 28 Dec 17:41** (`longwave-ozone` 416352f, `docs/plans/longwave-ozone.md`; nothing built, no unseen column opened, rule NOT frozen). Recommended: finer strengths only in 500-580 and 760-1250 cm-1, about 75 terms, two candidates at most, cuts from spectra alone; ozone in sunlight and longwave together, from the case.
Stops 4, 12, 22 January; chance about one in three (the worker's guess); 2.5 to 2.8 times today's time (estimate). Findings of the worker on seen columns, not repeated by the coordinator: the 54 terms owe part of their good dry rows to two errors that cancel; the missing ozone explains most of the 19 K cold at 20 hPa (rough).
Questions 340 (P3 criterion 2, missed by line by line itself), 341 (the 104 design columns without counting), 342, 343, 344 to the advisor. 345 is answered by the settling rule: Ben 1 needs ten "years". Meanwhile only: ozone lines, cuts from spectra, scripts into the repository.

**Questions 340 to 345 DECIDED for the last longwave attempt (by the advisor in the owner's place, 28 Dec 17:43, recorded 17:43).** Way B is the attempt; the rule is frozen by 30 December after the advisor's last look.
- **340:** for this attempt P3 criterion 2 is read against line by line on the same 378 columns, limit 8; RRTMG and the twelve hot wet columns printed. **The change of SPEC.md goes to the owner** (today's default would miss it at 8.73; advice: known fault, P3 not reopened); wanted by 12 January, nothing waits for it.
- **341:** the 104 design columns are no entry rows, but on every measure there the candidate may be no worse than today's scheme; the two misses without a known cause stand in the final word as a known weakness. **342:** counted: 100 hPa, and 20 and 50 hPa together (mean absolute error at most today's 8.0 K); set with the estimate known. **343:** at most 3.0 times
  today's step. **344:** ozone from the case, default none. **345:** Ben 1 for ten "years".
- **E2:** at most 15 % of the redraws may break an owner's row (proposed 25). Between 15 and 25 %: "stop, tune without it".
- **The opening of the unseen columns is asked of the owner again on 8 January,** since entry rows have changed since the owner's word. If the form fails, ozone alone stays off. Open road, whatever the outcome: Hogan and Matricardi (2022, doi 10.1029/2022MS003033).

**Missing inputs of cases, 28 Dec 19:14** (advisor's question; `planet-item-rules` 89c5911, GitHub green). `scripts/check` now names every case with a missing input file at its end (a notice, no failure; GitHub does not run `scripts/check`, so it is not shown there); a gate whose input is missing reads "not run". Ben 1's case needs `out/scout/thai_all_land.npy`: to be in place before its judged run.

**Longwave rule, text ready, NOT frozen, 28 Dec 19:21** (`longwave-ozone` db53af4, sections 6 to 8). Cuts of B1 (75 terms) and B2 (69) made from spectra alone at 17:48; by the worker's report no column read with them. Three open points to the advisor: K1 "or within the judging's own limit"; net at the top printed because ozone may add up to about +7 W/m2; one repetition of ten "years" if a run is not settled (then for all planets).
Changed by the worker's code review: three CO2 strengths alone now miss "down 20-40" (-1.526 of 1.515; before -1.494). Today's scheme against line by line repeated: 8.73 of 8 out, 6.83 down.

**Last look at the longwave rule, DECIDED by the advisor in the owner's place (28 Dec 19:22, recorded 19:22); the freeze follows when the text holds it.**
- **K1:** no worse than today's scheme, or within the judging's own limit; measures the reference cannot carry are printed, not counted. **Net at the top:** printed; outside 8 W/m2 the pair is not switched on before the tuning has brought it back; the Earth gate's row is unchanged. **Ben 1:** one repetition of ten "years", never a third, for this attempt only.
- **For the owner:** may every planet have that one repetition (9.5.2)? Own small PR after #188, merged only on the owner's word; until then no other planet uses it. The chance of a miss without any trend: 7 % at a yearly scatter of 0.1 K, 36 % at 0.2 K.

**RULE OF THE LAST LONGWAVE ATTEMPT FROZEN, 28 Dec 19:26: commit 6fdcb37 of `longwave-ozone`, `docs/plans/longwave-ozone.md` sections 6 to 8 and the list `docs/plans/longwave-ozone-k1.txt`.** The coordinator compared the text with the advisor's decisions of 17:43 and 19:22; no row is changed after this. Candidates B1 and B2 with the cuts of de83339; from now on they may be read on the seen columns, once each, in the order of the rule. The unseen columns stay closed.
- K1 counts 71 measures. Three are printed only because the judging marks them "not judged": the advisor had named one (down, vapour 5-10); the worker treated two more with the same mark alike (dry down mean; down, vapour 3-5). The advisor is told. The 54 terms miss K1 in 2 measures.
- Stops: 4 January (entry), 12 January (judging, after the owner's word asked on 8 January), 22 January (model). A counted row missed: "stop, tune without it". End 25 January.

**LAST LONGWAVE ATTEMPT MISSED AT THE ENTRY, 28 Dec 21:05. By the frozen rule: "stop, tune without it".** Both candidates miss counted rows (`longwave-ozone` 67daef6, `docs/plans/longwave-ozone-entry/`; read once each, tools committed before in 7457dc3; the coordinator read the outputs, did not repeat them). The unseen columns were not opened. Nothing is adjusted, no third candidate.

| row | limit | B1 (75 terms) | B2 (69) | 54 terms |
|---|---|---|---|---|
| E2, draws that break an owner's row | 15 % | **46.1 %** | **42.5 %** | 32.9 % |
| its main row | | down, vapour above 40: 43.9 % | down, vapour 20-40: 33.1 % | down, 20-40: 20.8 % |
| O2, longwave by ozone at 7 hPa, globe / tropics, K/day | 0.15 | **0.169 / 0.192** | **0.170 / 0.193** | - |

Met by both: every row of the judging on the seen columns (E1), K1 (0 of 71 missed), E4, E5, T; O1 met. E2 would also be missed at the 25 % first proposed. So the form is right on the known columns and has too little room in moist air to expect it on others. The form stays "NOT PASSED", off by default; ozone stays off (the rule: ozone alone is not switched on).
The start of the tuning is the owner's and waits for the energy repair (owner's decision 3).

**Closing report of the longwave attempt, 28 Dec 21:19** (f8a89fe, section 11; K1 list and rule unchanged after the freeze; GitHub green). The numbers agree with the table above. Beside the verdict, not against it: the ozone row at 7 hPa looks like a difference of RRTMG (one mean profile: form -0.065 K/day, ozone's own lines -0.069; tool not reviewed); details of E2 not in the frozen text were set before a candidate was read
(limits move with each draw, two rows the reference cannot carry left out). Known weakness for the register: thin, hot, very wet air above 50 hPa, 0.66 K/day rms, cause unknown. Open road: Hogan and Matricardi (2022).
**To the advisor: 375** confirm the stop; **376** the planet items, since Ben 1 stays failed beside items 1 and 7 (more than two block P8): which planet work is still worth its hours before the tuning; **377** order of work: energy repair, long 12 h test, then the tuning on the owner's word; what else first.

**Questions 375 to 377 DECIDED by the advisor in the owner's place (28 Dec 21:20, recorded 21:21).**
- **375:** stop confirmed; no third try, no re-reading of E2, unseen columns closed. Ozone off, its code kept on the branch; the branch is not deleted. To main go only the document, the readings and the reviewed tools, by PR.
- **376:** the two information runs are finished; no judged planet run before the tuning. **Other than the coordinator proposed, items 4, 5 and 6 are run once at T21 as INFORMATION on today's model before the tuning,** so that a fault is not found after it. Lowest priority; no new physics; at most about two worker days a case; each under 24 h; the pass rule's number beside the result, no verdict word. Whether P7 is judged at all, a new search for items 1 and 7, and choice D are the owner's.
- **377:** energy repair offline, its Earth run, then the long T42 12 h test on the repaired code; the tuning waits for that test and for the owner's word. The advisor wants ONE list for the owner by the time the energy repair's Earth run is read: energy repair; smoothing T42 and T21; rain form 3a; question 264; mixing; showers; plant resistance; 168 b and #65; P3 criterion 2 (new advice: leave the text, register 8.73 as a known fault);
  choice D's cost and speed from the paper; the tuning's plan, targets and frozen rule; the information results.

**Items 4, 5 and 6 as information (questions 378 to 380, ruled by the coordinator, 28 Dec 21:22).** Eight runs at T21 on today's model (binary of aa0e175), about 40 to 75 h on 4 threads one after another (worker's estimate), last in the queue.
- **378:** items 4 and 6 ten "years", last five read; drift and balance beside every number; restart files kept. A run whose drift could change what it says is named as such and offered for continuation, not read as settled.
- **379:** item 5 (Sun and AD Leo at 1122 W/m2) without the paper's ice albedo, read one way only, written down before the run: our cold snow is brighter under the Sun than the paper's, which helps the expected sign. A wrong sign points to a fault; a right sign says little; both frozen or both open: no sign, stop and ask.
- **380:** order: item 4 (3000 K), item 6 (1200, 2000, 1600 W/m2), item 4 (2600, 3700 K), item 5.

**Item 4, a second source for the winds, information only (advisor on the owner's question, 28 Dec 21:48, recorded 21:49).** The rule rests on one model (Haqq-Misra et al. 2018). Beside our winds are printed those of the four THAI Hab 1 models (Sergeev et al. 2022, doi 10.3847/PSJ/ac6cf2) and, if it can be had, Noda et al. (2017, doi 10.1016/j.icarus.2016.09.004); our Hab 1 run is read with the item 4 tool too. "Above 24 m/s but inside the spread of published models for a like planet" is reported as such, not as a fault shown. The pass rule (question 370) stays; if the sources disagree the rule goes to the owner.

**CORRECTION and choice D, 28 Dec 21:59** (`longwave-ozone` 8f5e734; record branch `longwave-ozone-record` 642641e, no PR).
- **Withdrawn:** that the missed ozone row at 7 hPa is probably a fault of RRTMG (entries above of 21:19 and 21:20). The check looked at other air and had the opposite sign. The cause is not known; the verdict does not hang on it.
- **Choice D from the papers** (`docs/plans/longwave-choice-d.md`): published 32-term table (Apache 2.0) ends at 1.1 bar and 32 g/kg; about 1.6 times today's step (estimate); way 1, that table: 2 to 3 worker days, Earth-like air only; way 2, our own table for all planets: 6 to 10 days, 50 to 150 machine hours (guess). Weak spot: heat to the ground, as here.
- **Licences:** the tables of strengths computed from AER's and HITRAN's data are not on main, but on six public branches and in #184. AER forbids "any modified version" in commercial software without consent; whether that covers computed strengths is open. Until decided: no new tables pushed, nothing deleted, nothing of it to main.
- Questions **385** (choice D: not before the tuning?), **386** (licences, the owner's), **387** (documents only to main) to the advisor.

**Questions 385 to 387 (advisor in the owner's place, 28 Dec 22:00, recorded 22:00).** **385 DECIDED:** no reading of the published 32-term table now; work goes on towards the tuning with today's scheme; our own table for all planets goes to the owner as a project of its own (advice: tune first).
**386 is the owner's** (sent tonight). Until then: nothing of the tables to main, no new ones pushed on any branch, #184 stays a draft, nothing deleted or rewritten, no contact with AER or HITRAN; a notice file (sources, AER's notice word for word, not under our MIT licence, research use) is added on the six branches. **387 DECIDED:** documents and readings only go to main; the tools stay on `longwave-ozone`. The advisor's line 375 (a) is struck.

**Item 4: the published models disagree, 28 Dec 22:04** (`planet-item-rules` d061c28; worker's reading of the published fields, tool not reviewed). Wind at 200 to 300 hPa, 60 S to 60 N: ExoCAM 43.8, LMD-G 42.8, ROCKE-3D 39.6, UM 35.1 m/s for THAI Hab 1, a like planet; Haqq-Misra et al. at most about 14; our old unsettled run 69.6. All four lie above the rule's 24 m/s, and three of four fail its second mark. Reading of the information run fixed before any new wind of ours was read:
24 to 44 m/s no fault shown, above 44 above all five models. SPEC.md's old sentence follows Noda et al. (2017), likely written from it.
**Question 388** to the advisor: take item 4's lines out of #188 before the merge? The rule itself goes to the owner. The queue of eight information runs (`tools/info46_queue.sh`) is ready; start when Hab 1 has ended.

**Question 388 DECIDED (advisor in the owner's place, 28 Dec 22:05, recorded 22:06).** Item 4's lines are out of #188 (new head aa91b3e; settling, item 6 and grid stay; merge order after 29 Dec 10:00 if the owner has not objected). The decision on 370 is suspended: **item 4 has no pass rule until the owner sets one.** SPEC.md's sentence stays. The 3000 K run may run but is NOT READ; the coordinator holds the other two of item 4 back as well, since their wind would tell the same;
so item 6 runs first (order of question 380 changed for that reason only). Hab 1's wind is not read either before the coordinator's word. The owner gets half a page: every rule tried on every published model, our old 69.6 and +2 named. No answer by 31 December: the advisor decides whether to wait longer.

**Item 4, options for the owner ready, 28 Dec 22:17** (`planet-item-rules` 1fb7705, `docs/plans/item4-options.md`; the tool behind the table reviewed without a finding, second calculation within 0.3 m/s). **Correction:** the four Hab 1 models do not prove the "14" wrong: their planet turns in 6.1 days and has the fast planet's star; carried over to 8.83 days about 27 to 34 m/s (estimate), still above 24.
Four rules, each tried on every published model; the worker and the coordinator recommend (d): eastward wind over the equator, wind growing from slow to fast, speed at most 59 m/s by P-2; mild, and our old 69.6 would fail it. Sent to the advisor for the owner. Winds of the three item 4 runs and of Hab 1 are locked in the tool; trials had printed days 3 to 7 before the lock (15 to 23 m/s, start-up only).

**Notices and the record of the longwave attempt, 28 Dec 22:25.** `LONGWAVE_TABLES_NOTICE.md` added on six branches (b98b566, e7fbeda, cc8cafd, 47d9b57, d515db3, 34487e4; only added files). AER has four notices; the strictest, of its CO2 line file, names no exception by consent. Without everything derived from AER no working few-band form is left; the ozone table is from HITRAN alone. Edition of the HITRAN water lines: not recorded.
**Merge order #189** (documents and readings only, head a8d53f4, question 387, advisor in the owner's place) given to the merger session for when the checks are green; one commit on main, so that no earlier version with strengths enters the history.

**#189 merged, 28 Dec, recorded 22:43** (fde052c, main's check green). The merger asked first about ozone's eight sunlight strengths in the readings: allowed by the coordinator, since they come from a published NASA table (Chou and Suarez 1999) and cited measurements, not from AER or HITRAN; the PR text says so.

**Question 386 DECIDED BY THE OWNER, 28 Dec 22:57:** recorded as proposed, with an entry in the roadmap to ask the owner again at the very end. The longwave tables stay on the six public branches with the notice; nothing of them to main; any new table uses openly licensed sources wherever possible; asked again after the last milestone (SPEC.md, after P11). PR #190, head ff07dab; merge order given for when the checks are green. #184 stays a draft.

**FOUR DECISIONS OF THE OWNER, 28 Dec about 23:00, passed on by the advisor, recorded 22:58.** Yes to all four as the advisor advised.
1. **Item 4: rule (d)** of `docs/plans/item4-options.md` (1fb7705). Judged: eastward wind over the equator on the intermediate and the fast planet; wind growing from the slow planet to the fast one; speed at most 59 m/s: published range 14 to 43.8, width 29.8, half of it 14.9 added by P-2, 58.7 rounded. Jets, gyres and overturning are drawn, not judged; no speed limit for the slow planet. Known to the owner: the rule is mild; our old unsettled 69.6 fails it.
   Set with that old number known and before any new run was read. The lock on the winds is lifted only when the exact layer and latitudes stand in writing.
2. **Tune first,** with today's longwave, after the repairs and the long smoothing test, and still only on the owner's word. Our own table for all planets is a project after the tuning, not ordered. The planet gate stays blocked meanwhile with three items failed.
3. **P3 criterion 2: SPEC.md's text stays** (against RRTMG), P3 not reopened. **Known fault, registered here:** today's longwave against line by line on the 378 columns 8.73 W/m2 rms out (limit 8), 6.83 down; 7.45 out without the twelve hot wet columns.
4. **One repetition of the settling test for every planet** (9.5.2): fixed beforehand, read alone, the range judged on the piece that settled, both pieces reported, never a third. Earlier verdicts stay.
Points 1 and 4 go into SPEC.md by one small PR after #188.

**#188: the owner has no objection, 28 Dec 23:03; it may be merged.** Order given to the merger at once (head aa91b3e). **Old branches on GitHub (owner's order to delete the obsolete ones):** of the 12 branches last touched on 24 Dec or before, only `coord-rulings-2026-12-24c` (513a782) is wholly in main; deleted on GitHub. The other 11 hold work that is not in main and stay.

**Energy repair, stages A and B: all rows hold except A0 as first written; A0b holds. 28 Dec 23:06** (`energy-smoothing-repair` e7fa964, sections 4 and 6c; the coordinator repeated the smoothing's own share and the records with the worker's tool from the run folders). Not a verdict on the repair: stage C, the Earth, is still to come. Off by default.

| world | made energy before, W/m2 | with the repair (limit 0.10) | smoothing's own share (limit 0.01) |
|---|---|---|---|
| high land | +0.299 | -0.027 | -0.0001 |
| heights x 0.15 | +0.087 | -0.022 | 0.0000 |
| no land | +0.121 | +0.005 | 0.0000 |
| Earth T21 | +0.110 | +0.006 | -0.0001 |

Time per step +4 % (T42). To be kept in sight: a small loss of 0.02 to 0.03 on the two land worlds, cause unknown; drift of the 30-day dry test -6.2e-5 to -7.3e-5; Held-Suarez reached Courant 0.814 (no limit on that row, today's model not compared); controls of the last two worlds ran on older programs.
**Stage C ordered by the coordinator:** T42, 3 years, 4 threads, first in the queue when Hab 1 has ended. If three days with the key off do not repeat the old control bit for bit, the control years are made anew on the same program (about 7 h more); decided before the check is run, no limit changes.

**Item 4, rule (d) written exactly, 28 Dec 23:12** (`planet-item-rules` 06babc1, before any new wind was read): eastward at 100 to 250 hPa, 10 S to 10 N; at most 59.0 m/s at 200 to 300 hPa, 60 S to 60 N; that speed grows from slow to intermediate to fast, both steps beyond their 95 % error. **Question 389** to the advisor: does the 59 bind the fast planet too? By the owner's words yes; but no upper number is published for it.
Until it is answered no wind is read, that of Hab 1 included.

**#190 (ad8dde0) and #188 (801b256) merged, main's check green after each; recorded 28 Dec 23:22.** Question 389 is the owner's: the advisor and the coordinator advise that the 59 m/s bind the intermediate planet only; asked tonight, no wind of ours is read before the answer.
**Merge order #191** (head f0b6c7d; SPEC.md 9.5.2, one repetition for every planet; the owner's decision of about 23:00, point 4) for when the checks are green. Item 4's text for SPEC.md follows after the answer to 389.

**Energy repair, stage C set up, 28 Dec 23:23** (`energy-smoothing-repair` e28eb67). Three days with the key off equal step 1's program in all 615 files, so step 1 stays the control. The runner waits for Hab 1, then years 7, 8 and 9 on 4 threads (7 to 8 h, estimate). Three readings where the frozen rows were silent, fixed before the run and accepted by the coordinator:
C2 humidity beyond its width counts as "worse" either way; C3 a row that cannot be measured counts as missed; C5 covers year 7 too. The two reading tools get a code review before the reading.

**Energy repair, stage C, 28 Dec 23:28:** the two tools reviewed before the reading (9b9f146). Reading tool: no finding; it now works out row B11 itself; the three known readings repeat. Start script: three faults, only after a crash; **a second start uses `bash tools/energy_smoothing_earth_again.sh test`** in `tcm-wt-physfix`, not the first script.

**#191 merged** (e0a44c4, main's check green; recorded 28 Dec 23:39): one repetition of the settling test for every planet is in SPEC.md 9.5.2. No merge order open.

**THAI Hab 1, information run read once, 29 Dec 00:20** (`planet-item-rules` a5683da; today's model, T21, 20 years, rc 0; NOT the gate). All five rows inside the accepted ranges; our planet is warmer than all four published models; not settled.

| row | ours, last ten "years" | accepted | the four models |
|---|---|---|---|
| T_s planet, K | 248.6 +- 0.4 | 224.6-252.6 | 231.6-245.6 |
| T_s day side | 267.1 | 257.6-270.0 | 260.7-266.9 |
| T_s night side | 230.1 | 191.6-235.1 | 202.4-224.2 |
| cloud cover | 0.528 | 0.028-1.017 (cannot fail) | 0.28-0.77 |
| planetary albedo | 0.231 | 0.19-0.31 | 0.22-0.28 |

Settling by the decided rule: **no**, trend -0.073 +- 0.051 K a year (limit 0.02); balance -0.02 W/m2 with the ice counted. Without the ice the loss is 2.83 W/m2: the heat of freezing. The warm night side is what the known fault of today's longwave would give; not shown by this run. No wind was read. Ten more years (3.8 h) are not run now: the judged run comes after the repairs and starts anew.
`tools/thai_hab1.py` needs a code review before the judged run.

**Low-cloud run at 54 degrees ended, 29 Dec 03:33** (`tilt-low-cloud`, information): rc 0, second continuation settled (trend -0.0036 K a year, balance -0.016 W/m2), the control repeats the earlier run byte for byte. Being read once by the limits written before the run.
**Queue of the information runs of items 4, 5 and 6 started, 29 Dec 03:35** (4 threads, order of question 380, item 4 at 3000 K first). The coordinator's hold on the three item 4 runs is lifted because rule (d) is written (06babc1); their winds and Hab 1's stay unread until question 389 is answered.

**Item 4 at 3000 K, information run: BROKE DOWN on day 137.7, 29 Dec 03:42** (rc 1, non-finite state; vertical Courant number 8963 at level 9, sigma 0.118, 8 S 202 E; 20-minute steps). Not a verdict on item 4. Cause not known. The run is kept with its crash state. The queue was started again at 03:44 without it (item 6 at 1200 W/m2 next); the planet worker looks for the cause. No setting is changed for the judged run by this.

**Item 7, low-cloud run at 54 degrees read once, 29 Dec 03:47** (`tilt-low-cloud` eb6c30b, section R1; information, limits written beforehand; the coordinator compared the report with the tool's saved output and the figure, no own calculation). Read on the second continuation, which is settled.

| | today's low cloud | `low_cloud = "rh"` | change |
|---|---|---|---|
| poles less equator, K | +16.22 | +14.09 | -2.13 +- 0.24 |
| whole planet, K | 293.32 | 289.65 | -3.68 +- 0.04 |

Word by the rule: **"less than a quarter (falls), on a planet 3.7 K colder"** (a share would need -4.05 K). The low-cloud rule is not the main cause of the miss of item 7: the poles stay 14 K warmer than the equator, Ferreira et al. have them about 5 K colder (read from a figure). More cloud shades the poles (-24.5 W/m2), and the air, which stops carrying heat away from there, makes up for +13.2.
Not shown: the clouds' own part of the 2.1 K, what less low cloud would do, or whether the middle and high polar clouds are at fault. No default changes; no further run is ordered. The way on for item 7 goes into the list for the owner.

**Item 4 at 3000 K: why it broke down, 29 Dec 05:37** (`planet-item-rules` 4a67c64, `docs/plans/i4-crash.md`). The implicit time step (gravity waves around air of 300 K, 20-minute steps) is not stable over a strong inversion high up: here the air at 40 to 70 hPa is 320 to 328 K over a ground of 282 K. Not rain and not first a Courant limit.

| test | result |
|---|---|
| 10-minute steps from day 0 | reached day 150 |
| reference 301 K from day 136 (control) | broke down at the same place |
| reference 400 K from day 136 | reached day 150 |

Shown on one event; a linear estimate agrees (its tool is not reviewed yet).
**Decided by the coordinator:** if item 4 is repeated, 10-minute steps for all three planets from the start, nothing else changed (about 22 h in all, estimate). The other two item 4 runs are held. **The repeat waits for a new question: is the hot upper air of the planets without CO2 real or a fault of our radiation formulas?** The planet worker looks, offline first. One single-point wind (116.5 m/s, 30 N, health record) was printed by accident and used for nothing.

**A fault of our longwave on planets without CO2, 29 Dec 06:15** (`planet-item-rules` b5f79d2, `docs/plans/hot-top-without-co2.md`; the coordinator checked the formula in `semigray.rs` and its numbers). It is in main's code since ee441d1 (15 Dec); before that the term had a worse fault.
The CO2 amount enters as a logarithm. At zero CO2 it takes 45 from the strong band's opacity at every height, where the vapour at 50 hPa gives only about 13; the sum is cut at zero. The vapour high up then takes up starlight and can hardly give off heat.

| temperature at sigma 0.053, one column | item 6 | item 4, 3000 K |
|---|---|---|
| our scheme | 309 K | 320 K |
| RRTMG | 185 K | 195 K |

Touched: items 4 and 6 (no CO2), every run so far. Not touched by it: Earth, items 2, 5, 7, 9 and Hab 1 (348 to 800 ppm). The new shortwave form adds to the heating there; how much the ground temperature moves is not known.
**Done by the coordinator:** the item 6 run at 1200 W/m2 stopped in year 7 (own run; the six finished years are kept, not read), all item 6 and item 4 runs held; the queue goes on with item 5. **Question 390** to the advisor: may the repair be designed and built, off by default, beside the energy repair?

**Question 390 decided by the advisor in the owner's place, 29 Dec 06:16: the longwave at low CO2 is repaired now, before the tuning, off by default.** Switching on is the owner's, with the list. Conditions: bit for bit today's model from 348 ppm up, shown by files; continuous and one-way in CO2 below; columns against RRTMG at 0, 10, 50, 100, 180, 280 and 348 ppm with limits written first and no looser than what today's form achieves at 348 to 800 ppm; RRTMG checked once line by line on two columns; the cap is a statement about physics, nothing fitted on items 4 or 6; then a short run of item 6 and the 3000 K planet again with 20-minute steps (if that holds, item 4 keeps them; this replaces the 10-minute decision above).
Every earlier number of items 4 and 6, the 69.6 m/s included, carries the note "run with the fault of the longwave at zero CO2". Items 4 and 6 stay held until the repair is judged. Planet worker, new branch `lw-low-co2`.

**Longwave at low CO2, design and pass rule written, 29 Dec 06:42** (`lw-low-co2` 47ea697, `docs/plans/longwave-low-co2.md`; read by the coordinator). A law, no fitted number: with half the gas at least half its opacity is left, so below 348 ppm the CO2 part is held at or above its share; the vapour's part is untouched; from 348 ppm up nothing changes. RRTMG checked line by line on two columns (10.6 against 9.7 and 7.5 against 7.0 K a day) and stays the judge. Today's form misses 36 of 42 rows at 0 ppm, 16 at 280, none at 348.
**Questions 391 to 393** to the advisor: rows where today's form misses too; outgoing longwave with rising CO2; the rows of the two runs. The build goes on, nothing of the new form is read before the answer.
Correction: the old 3000 K run already had the longwave fault; the new shortwave form made ours hot in addition.

**Questions 391 to 393 decided by the advisor in the owner's place, 29 Dec 06:42** (before the repaired form was read):
391: a row passes within its limit, or, where today's form misses it too, if no worse than today's; at 0 ppm the limit alone counts; the number of rows above the limit falls at every amount below 280 ppm and does not rise at 280; rows passed the second way are named as known faults. Final word: "repaired at zero CO2; between 10 and 280 ppm improved, with N rows still outside the limit". The wording of question 390 is loosened by this, after today's form was read.
392: outgoing longwave must not rise with CO2 in the 42 dry, adiabat and Earth columns (RRTMG itself rises in others); the opacity's one-way run everywhere.
393: both rows of the two runs as written; the distance itself and today's form are printed beside the 17 K.
**Known fault for the register:** today's longwave misses 16 of 42 rows at 280 ppm, pre-industrial Earth, by the measure of its own worst at 348 to 800 ppm.

**The repair of the longwave at low CO2 MISSED its pass rule, 29 Dec 07:14** (`lw-low-co2` 46e0ef0, scored once, nothing adjusted; off, not merged). Told to the owner at once.

| rows above the limit, of 42 | 0 ppm | 10 | 50 | 100 | 180 | 280 |
|---|---|---|---|---|---|---|
| today | 36 | 28 | 22 | 19 | 19 | 16 |
| repaired | 30 | 21 | 17 | 16 | 17 | 16 |
| of these failed | 30 | 16 | 14 | 13 | 12 | 9 |

The hot layer now cools too strongly in place of too weakly (item 4 columns 19.1 K a day, today 2.0, RRTMG 9.7); outgoing longwave of Earth columns at 0 ppm is 27.1 W/m2 rms off (today 7.2). From 348 ppm up bit for bit, as asked.
*Why (inference):* CO2 and vapour share the same gray bands, so the vapour's fitted opacity holds part of CO2's; today's negative term stands in for the gap that opens without CO2. No cap on it can cure this. The coordinator had read the design as sound and did not see it.
Items 4 and 6 stay held. **Question 394:** what follows (advised: known fault; CO2 in wavelengths of its own comes with the own table after the tuning). **Question 395:** the existing few-band form scored once on the same columns, as information.

**Questions 394 and 395 decided by the advisor in the owner's place, 29 Dec 07:16.**
394: today's longwave below 348 ppm is registered as a known fault, with the amount from which a case must not be trusted for each quantity. No further form, cap or fit now. The failed key stays on its branch; the documents go to main. Items 4 and 6 stay held, no reading; item 5 goes on.
395: the existing few-band form (54 terms, and attempt B1 as frozen) is read once on the same columns, as information; not an attempt; its tables are not pushed.
**The list for the owner before the tuning gets a line 13:** tune first, or our own longwave table first, now that the planet milestone needs it (items 3, 4 and 6); with the price of each order in days and machine hours and what blocks the own table today. The owner had decided "tune first" without knowing this.

**Question 395 read once, 29 Dec 07:25: the few-band longwave does not fail at zero CO2** (`lw-low-co2` 437b463, section 8; information, no verdict, not an attempt; tables not pushed).

| rows above the limit, of 42 | 0 ppm | 10 | 50 | 100 | 180 | 280 | 348 |
|---|---|---|---|---|---|---|---|
| today | 36 | 28 | 22 | 19 | 19 | 16 | 0 (by construction) |
| failed repair | 30 | 21 | 17 | 16 | 17 | 16 | 0 |
| few-band, 54 terms | 13 | 13 | 15 | 14 | 15 | 16 | 17 |
| few-band, B1 | 13 | 13 | 14 | 14 | 15 | 16 | 17 |

Cooling at sigma 0.053 without CO2: item 4 columns 8.85 K a day (RRTMG 9.74, line by line 10.6, today 2.0), item 6 columns 6.55 (7.02, 7.5, 1.4). So CO2 in wavelengths of its own is enough there. Not clean in general: 13 to 17 rows are above the limit at every amount, mostly in very moist or hot air; cause not looked for, part may be RRTMG. These 170 columns have been read once more.
For line 13 of the list: a table of this kind would open items 4 and 6.

**Energy repair, stage C: the three Earth years ended with return code 0, 29 Dec 07:42**; being read once against the frozen rows.
**Merge order #192, 29 Dec 07:51** (head 3484e7b, documents only, checks green, read by the coordinator; question 394): the known fault of the longwave below 348 ppm CO2 in `docs/radiation/calibration.md` and `docs/tested-range.md`. The model gives no warning when a case starts below 348 ppm; a warning would be code and is noted for later.

**#192 merged** (1adceb8, main's check green): known fault of the longwave below 348 ppm CO2.

**Energy repair, stage C (three Earth years at T42) read once, 29 Dec 08:02: all rows hold. Of the whole rule all rows hold except A0 as first written, which stays recorded as MISSED; A0b holds** (`energy-smoothing-repair` 384ac3b; made energy and Courant numbers repeated by the coordinator from the run folders). The key stays off; switching on is the owner's.

| row | limit | with the repair | control |
|---|---|---|---|
| made energy, years 8 and 9, W/m2 | 0.10 | -0.032, -0.033 | -0.018, -0.020 |
| the 13 Earth rows | none worse | 13 times "no change seen" | |
| largest Courant number | 0.8 | 0.799 | 0.732 |
| water, mm/day | 0.001 | 0.000006 | 0.000003 |

Two rows hold only just: Courant number (one jet of 133 m/s in year 7) and the runoff share of land rain (0.95 of its allowance). On Earth at T42 the repair brings no gain; the gain is on other worlds (high land 0.30 to -0.03). Not explained, information: heat into the sea at 40 to 50 N -0.6 against +4.5 W/m2, at 50 to 60 S 19.8 against 17.9; to be looked at in the next Earth control.
**What switching on would mean:** all runs with the full atmosphere change in their bits; earlier numbers stay valid as records with the key off; planets with high land or a slab sea are run again before they count. Proposal for the list: switch on once, together with the other repairs, just before the tuning.
**Ordered:** PR with the key off, after a review of the lines not yet reviewed.
*Mishap:* the worker wrote 2.8 GB of loose objects into the shared Git store by mistake and removed exactly those; the coordinator's `git fsck` is clean, all worktrees and stashes are whole.

**Energy repair, heat into the sea, 29 Dec 08:06** (saved years only, information). 40 to 50 N: -0.6 with the repair, +4.5 without; 1.5 chance errors, inside the range of single years (1 to 8.4): reads as weather. 50 to 60 S: 19.8 against 17.9; 1.6 chance errors by the monthly scatter, but outside all seven years of the near models (17.0 to 18.3): not settled. The 12 h run moves both the same way. None of the 13 rows sees it. They are the two that stood out most of 102 rows, picked after the reading.
**Question 396** to the advisor: continue both runs by years 10 and 11, with a rule that counts the new years only.

**Question 396 decided by the advisor in the owner's place, 29 Dec 08:07: yes.** Years 10 and 11 of the repaired run and of the control (about 5 h each). Rule, fixed before the start: only the new years count; the change of a band is "real" if it has the same sign as before and is at least 1.65 chance errors (50 to 60 S 2.0, 40 to 50 N 5.6 W/m2), otherwise "not seen again"; no third pair; the four-year mean as information, the 12 h run beside it. If the south is not seen again, one line stays in the register, because the test catches a change of that size only about every second time. The long smoothing test starts after this word.

**Merge order #193, 29 Dec 08:24** (head 8dfd08f, checks green, changes read by the coordinator): the energy repair with its key `[diffusion] conserve_energy` OFF; bit for bit today's model without it. Switching on is the owner's. Years 10 and 11 run since 08:09. Said beforehand by the worker: the rule of question 396 asks for slightly more than years 8 and 9 showed, so "real" would be a strong word and "not seen again" a weak one.

**#193 merged** (22512a3, main's check green; recorded 29 Dec 08:33): the energy repair is in main, key off. No merge order open.

**29 Dec 11:27, coarse-grid Earth, smoothing 12 h against 2.4 h, read once (branch `earth-smoothing`, 3ded5e5; information):** first line fixed beforehand: **CLEAR GAIN AND CLEAR HARM.** Gain: rain of 13 regions 0.589 to 0.481 (about two thirds of it India, a box of 3 cells). Harm: evaporation of land above the reference 18.8 to 21.5 W/m2; rain of all land 0.255 to 0.300 (just over the bar). 2 m temperature error 3.36 to 2.94 K. 2.4 h is "too strong" at T21 by the frozen word. P4/P5 22 of 25 in both. The coordinator repeated made energy (+0.083, +0.010) and both stability numbers (0.534/0.471; 0.553/0.561, no step above 0.8) from the run folders. The column `max_courant` of diagnostics.csv shows up to 1.31: that is the grid-point number near the poles, not the stability number (known, see this file). Nothing changes at T21 before the owner has decided.
**Item 5, information:** the planet of the Sun at 82.5 % froze over (five years in a row at 99 % ice, ended after year 13, 10:34); the planet of the red star runs.
**Question 397, the one list for the owner (advisor's answer 11:26):** split into "you decide" and "for information". The advisor's differing views: line 2, aim at 12 h on both grids, decided when the long T42 test is read, and asked again per grid if that test fails; line 12, P7 is not judged now, the wind-driven ocean run of item 7 as information when the machine is free, no new search for item 1 without a candidate; line 13, tune first AND a design of the own longwave table now, without building. All of these are advice; nothing of it is ordered.

**29 Dec 16:06, question 396 read once (branch `energy-smoothing-repair`, f96a9a5): both bands "not seen again".** Heat into the open sea, years 10 and 11, key on less control: 50 to 60 S -0.58 W/m2 (needed +2.0; the sign turned), 40 to 50 N -1.86 (needed -5.6). Four-year change +0.67 +- 0.8 and -3.48 +- 2.4. A weak word, as said beforehand: a true change of the first size would be found only about every second time. Register line kept: "outside seven earlier years in years 8 and 9, not seen again in 10 and 11". The two rows that held only just look easier in the new years: Courant number of the repaired run 0.680 and 0.739 (control 0.727, 0.727), runoff share's distance 0.100 against 0.099. Made energy -0.032 against -0.018. The repair stays off until the owner's word (letter A of the list).
**Follows from decisions 377 and 396:** the long T42 test of 12 h may now be prepared to its end and started, by its rule of 28 Dec, on the repaired program. Disk: a year writes 5.2 GB (3.4 of it `weather`); 61 GB are free, so the output is thinned first or fewer years kept, without losing a row of the reading.

**OWNER'S ANSWERS TO THE LIST (question 397), 29 Dec, recorded 16:15:**
- A: yes to both, once this afternoon's sea-heat check is in and does not call the difference real.
- B: yes.
- C: yes.
- D: yes, with the corrected comparison. If the tuning cannot reach it without harming other targets, it is recorded as a known fault and not forced.
- E: 3.
- F: agreed, all three.
- G: only the middle planet.

What each letter means, as it was put to the owner:
- **A:** the energy repair is switched on together with the other repairs, just before the tuning; the 30 h coupled run after the tuning is allowed. The condition is met: question 396 read "not seen again" in both bands at 16:06.
- **B:** 2.4 h stays for now; aim 12 h on both grids; decided after the long T42 test (12 h there also needs a 10 min step).
- **C:** the first rain form (step 3a) is switched on before the tuning.
- **D (question 264):** E4n replaces E4 in the tuning's score, with the owner's limit: not forced at the cost of other targets, then a known fault.
- **E:** tune first with today's longwave; beside it only the DESIGN of our own table for all planets, no build, almost no computing.
- **F:** P7 is not judged now; item 7 gets the wind-driven ocean run at 54 degrees as information when the machine is free (11 to 15 h plus the ocean's cost); no new search for item 1 without a candidate.
- **G (question 389):** the 59 m/s of item 4 binds only the intermediate (8.83-day) planet; the fast planet's wind is shown beside the published "over 40". The SPEC.md text goes into a PR. The readings of item 4 stay held by the longwave fault below 348 ppm CO2.
**The computer is restarted once this evening;** long runs start after it.

**Question 398, 29 Dec 16:16:** the sea roughness repair (ladder step 1) had been left out of the list by the coordinator. Advisor and coordinator advise: on, together with A and C, before the tuning, because A, B and C were all measured on top of it. **A default, so it waits for the owner's answer (line H).** The plan of the tuning names at its top every key that will then differ from main, with its pass rule's result, so that the owner approves the whole starting state once. A draft of that plan is being written (branch `tuning-plan`).

**Outline of the tuning's plan (branch `tuning-plan`, 3184c47; read by the coordinator 16:21, 29 Dec).** Measured on step 1 with rain form 3a: net at the top +3.02 W/m2 (observed +1.02). Split: clear sky reflects too little (+2.2) and sends out too little heat (+4.1), clouds reflect 4.4 too much. The clouds hide a clear-sky fault of 6.3 W/m2; clouds as observed would leave the net near +7. Cloud water at 15 to 40 S needs at least 2.6 times today's, about 1.6 looks reachable (estimate). **Questions 399 (clouds or balance first, and whether this changes "tune first"; the owner's), 400 (droplet size as a fifth constant), 401 (E4n in the score, with a cap), 402 (start state if line H is no)** sent to the advisor.

**Questions 399 to 402, the advisor's answer 29 Dec 16:22 (in the owner's place for 400 to 402).** **400 DECIDED yes:** droplet size as a fifth constant, one value for the whole planet, 8 to 14 um, screened offline first. **401 DECIDED yes:** E4n replaces E4 in the score J, with a cap of 2 allowances per region that is fixed from the start state before any candidate is read; the cap acts in J only, E4n is reported uncapped and judged by its own limit; the edit of docs/tuning.md is shown to the owner with the full plan. **402 DECIDED yes:** the start run of the whole state (1 + 2 years, constants untouched, after the long 12 h test) must keep every named row and is enough. **399 is the owner's; first an offline check** of how much of the clear sky's +4.1 W/m2 is the formula and how much the state of the air. Until it is read, "the own table would mend it" is an inference, not a measurement. Advisor's advice for 399: force neither, clouds no brighter than in the start state; the constants are the same on every planet, so hiding an Earth fault in them would be carried to all worlds. For letter E: still "tune first, design beside", said with the drawback that the first tuning is now a compromise by construction.

**Design of our own longwave table, outline (branch `longwave-table-design`, e279250; read by the coordinator 29 Dec 16:24).** The licence blocks, not the disk: no open source was found for the water continuum. One finished table holds it under BSD 3-clause: RRTMGP (AER and Univ. of Colorado; licence file opened by the coordinator). Proposed path: shrink it to 32 to 48 terms; 7 to 10 worker days, 25 to 60 machine hours, about one in two (guess). **Question 403, the owner's, with the finished design:** may a table shrunk from it be pushed with its notice? Until then nothing computed from it is pushed. **Question 404 (advisor):** the full table read offline on the seen columns now, as information?

**Question 404 DECIDED (advisor in the owner's place, 29 Dec 16:25): yes.** Stage A, the full RRTMGP table read offline on the seen columns and on named columns outside Earth-like air, as information: under one machine hour, rows and limits written first, no verdict, no shrinking, no fit. **403 stays the owner's,** with the finished design (advisor's advice: yes, with notice). The design must say in its first lines whether it is a table for all planets or for "Earth-like air and a little beyond".

**Question 405 DECIDED (advisor in the owner's place, 29 Dec 16:30): the long T42 test of 12 h may start after the restart** (branch `earth-smoothing`, 490c6f1, sections 5 and 7). Two runs side by side, seven model years, five judged, 10 min step, energy repair and sea repair on in both; timed at 22.3 h each. The four gaps filled by the worker are confirmed: growth over judged years only; temperatures against the control's extremes so far plus 5 K; a missed row of A or a lost P4/P5 row is "not passed"; "undecided" asks for years 14 and 15 and for the owner first. The step's own effect is read against years 8 to 11 (information). The test runs without rain form 3a: the tuning's start run is where they first meet. **If a run reaches 24 h unfinished it ends its model year, stops and the owner is asked** (the owner has been asked beforehand).

**Clear-sky check for question 399 read (branch `tuning-plan`, plan afa7162 before, result 483d147; 29 Dec 16:33).** The clear sky sends out 4.1 W/m2 too little heat. Formula against RRTMG with the same gases +3.7 ("mostly the formula"); the model has no longwave ozone, which holds back 6.7, other gases 0.4, so against the Earth's real gases -3.35 ("not the formula"; -0.7 after the line-by-line correction). State of the air +2.6 or +5.0 (two reanalyses: about 2 K too cold up to 400 hPa, 7 to 8 K at 150 to 200 hPa). Rest +4.9 or +2.5, not shown to be the model's fault. Error of the reference 2.6. Sunlight's +2.2: missing aerosol alone would explain 3.5 (Kinne 2019). **So the coordinator's sentence that most of the balance error sits in what the own table would replace was wrong; a table with ozone would widen this gap. The table is for the planets.** Third way for 399: a model without aerosol should keep about +2.1 W/m2 (estimate), not +1.0.

**Question 399, put to the owner as line I on 29 Dec 16:35.** Advisor and coordinator advise: force neither; net at the top inside -2 to +4 W/m2; clouds no brighter than in the start state; +2.1 (a model without aerosol, estimate) printed beside every candidate, not a target. A free ocean will then settle somewhat too warm; if the 30 h coupled run leaves its range, that is recorded with its reason and not mended by brighter clouds. The other way: aim at +1 with clouds knowingly too bright (advised against, because the constants are the same on every planet). Noted for after the tuning, not ordered: longwave ozone and aerosol as inputs of a planet, "none" by default.

**Full plan of the tuning (branch `tuning-plan`, e40b555, `docs/plans/earth-tuning.md`; read whole by the coordinator, 29 Dec 16:40; a draft, nothing starts before the owner's word).** Five constants, at most 3 + 2 candidates at T42, the start state is itself a candidate, years 4 to 6 choose nothing; about 4 to 4.5 days of machine time and the 30 h coupled run. **New for question 399 (estimates):** forcing neither leads a free ocean to about 292.8 to 293.5 K, where SPEC.md allows 284 to 292 K; aiming at +1 gives about 291.5 K with clouds 6.4 W/m2 too bright (4.4 now). At least +-1 K. The criterion is not loosened; a miss would be recorded as a miss. **Question 406 (advisor):** cloud water in J as the root mean square of the five capped regions.

**Question 406 DECIDED (advisor in the owner's place, 29 Dec 16:39): yes,** cloud water enters J as the root mean square of the five capped regions; E4n itself is reported uncapped and judged at 1. **399, advice confirmed:** neither forced, the coupled Earth's criterion (284 to 292 K) not loosened, a miss recorded as a miss. To be said to the owner: every way leaves the free ocean warm; aiming at +1 gains about 1.3 K (each +-1 K at least) at the price of clouds 2 W/m2 brighter on every planet. **Named by the advisor as the largest open point for one general model:** the tuning fits T42, the planets run at T21, where the same constants give clouds about 8 W/m2 brighter and a net of +0.5; goes into the plan's plain words, the known faults, and to the owner as a question after the tuning.

**Correction, 29 Dec (plan now 11c31ea):** the net of "+0.5" at T21 above is the distance from CERES, not the net. The net at T21 is +1.58 W/m2 with 2.4 h and +1.30 with 12 h by the exact sum over every step. *(I first wrote here that I had recomputed this from the maps before I had looked at my own result; that was wrong. The maps, sampled every 6 h, give +2.04 and +1.70.)* The +3.15 of T42 is from maps; its exact sum is +2.84. So like for like: T42 less T21 is 1.26 (exact) or 1.11 (maps), not 1.57. Observed +1.02. The clouds at T21 reflect about 8 W/m2 more, and the smoothing is not the reason (7.5 with 12 h). The coupled Earth of December is already outside 284 to 292 K (year 100: 292.64 K, estimated end 292.9 K), so "neither forced" breaks nothing that held. Real Earth 287.9 K (skin, NCEP/NCAR 1991 to 2020).

**Merge order #194, 29 Dec 16:42** (head bf98a07, checks green, diff read by the coordinator): SPEC.md, P7 item 4, the owner's wind rule (28 Dec, rule (d); 29 Dec, G: only the middle planet). Nothing else in SPEC.md. Items 4 and 6 stay held by the longwave fault.

**Tuning plan now ad66544 (29 Dec):** nets by the exact sum (3a +2.70, gate +2.84; maps +3.02, +3.15); N1 is read on the exact sum. Question 399 with these: neither forced 292.8 to 293.7 K, clouds at least 3.1 too bright; aim at +1 291.7 K, clouds 6.1 too bright; real Earth 287.9 K. Advice unchanged. The plan waits for the owner (398, 399, then the whole plan after the long 12 h test).

**#194 merged, 29 Dec: main = 440afa3.** Main's own check still running then. No merge order is open.

**Design of the own longwave table done, stage A read once (branch `longwave-table-design`, f921ae1; read by the coordinator 29 Dec 16:52, numbers checked against the raw output; no table in git).** Not a table for all planets but for nitrogen air like ours and somewhat beyond (0.3 to 3 bar, CO2 0 to 1 %, dry to very moist): that holds every P7 planet that uses the full longwave, Ben 1 included. The published RRTMGP table, 128 terms, as information: 4 of 110 counting rows beyond their limit (today's scheme 80), 9 of 42 at zero CO2 (today 36). **It misses moist air:** heat to the ground +4.4 W/m2 at 20 to 40 kg/m2 of vapour (limit 1.5), +9.0 above 40 (limit 2.1); about nine tenths fits its older water continuum, which would have to be renewed first. Price 11 to 21 h of work, 25 to 55 machine hours, and a new tuning; odds two in five (guess). **Questions: 403** (publishing, the owner's); **407** (numbers of the newer continuum from a paper; called 348 in the design); **408** (line by line as the judge of the low-CO2 rows; called 347 there). Nothing further is ordered.

**Questions 407 and 408 DECIDED (advisor in the owner's place, 29 Dec 16:50).** **407 yes:** the supplement of Mlawer et al. 2024 may be opened and its numbers used in local work with the citation; terms of its own: stop and ask; nothing derived is pushed before the owner has answered 403, which names the two sources apart (table under BSD 3-clause; continuum's change from a CC BY-NC paper on AER's own work). **408 yes:** the 42 low-CO2 rows are judged line by line, limits unchanged, RRTMG beside; older results stand as recorded. **Order:** nothing further on the table until the tuning's start run is read; then stages B and C1 and 403 go to the owner.

**Question 409 (advisor, no hurry):** the supplement of Mlawer et al. 2024 can't be read automatically and probably holds no table; the paper's data (Zenodo 10909710, CC BY 4.0) may hold the numbers. May they be opened when the table is taken up again? Without numbers stage B can't start. Design now 4b98143; the line of work rests.

**Question 409 DECIDED (advisor in the owner's place, 29 Dec 16:53): yes,** the Zenodo record 10909710 (CC BY 4.0) may be opened when the table is taken up again; its script is read, not run, until looked through; no retrieval of our own without the owner's word. **Main's check after #194 passed (440afa3).**

**Side line beside the physics, world generator P10 (owner's order to PLAN, passed on by the advisor 29 Dec 16:55; not yet an order to build).** The owner finds the worlds blocky and misses a view of how the plates evolve; the physics is not to be disturbed and keeps the attention; the advisor's plan is approved and handed to the coordinator. Limits: the physics has the machine and the first claim; at most 2 threads, no long run; checkpoints with screenshots; plan and prices to the owner before anything is built; a small SPEC.md addition is the owner's; TropoPlate is neither opened nor copied. A worker writes the plan with prices (branch `world-side-line-plan`).

**World side line: plan with prices ready (branch `world-side-line-plan`, ff164e8), put to the owner 29 Dec 17:09 as J (may pieces 0 to 4 start after the restart) and K (SPEC.md addition, G5 plate-history mode).** Blockiness: tiles of 235 km painted onto a 0.5 degree map; the fine relief exists (37 s) and is not joined up. Pieces 0 to 5: 12 to 17 h of agent work. Advisor agrees, and adds: only 5 % of the land lies below 500 m (Earth 53 %), which is also a boundary condition for the climate; record now, and price "the plate rules and the land's height" as a later piece after checkpoint C, not as closed. Limits are fixed by the coordinator before the first number; the new counts need a reviewed tool.

**OWNER'S ANSWERS, 29 Dec, recorded 17:18:**
World side line:
- 1 yes: pieces 0 to 4 after the restart, one worker, 2 threads; piece 5 after the first pictures; plains later.
- 2 yes, the SPEC.md addition as drafted.
- 3 is decided at checkpoint A; off until then.
- 4 only with --fine until the coasts are mended.
- 5 is recorded as a known limitation now, and "open the plate rules for the land's height" is priced as a later piece of its own after checkpoint C.
- 6 stays as recorded.
- 7 not now.

Physics:
- H yes, on with the other repairs before the tuning.
- I way A, neither forced. A free-ocean Earth that ends too warm is recorded as a miss with its cause and not mended by brighter clouds.
- The two runs of the long smoothing test may run to their end if load takes them past 24 hours.

- The world numbers are those of `docs/plans/world-side-line.md` (ff164e8), section 7: (3) finer coasts, (4) fine relief in `generate`, (5) high land, (6) old sea floor, (7) generator panel.
- **Question 398 DECIDED: yes** (sea roughness repair on, with the energy repair and rain form 3a, before the tuning). **Question 399 DECIDED: neither forced.** Switching on happens with the tuning's start state, after the whole plan has been approved.
- Long T42 test: the flag `owner_said_go_on` is set; it starts after the restart.

**Question 410 DECIDED (advisor in the owner's place, 29 Dec 17:23):** December's fourth kind of candidate, the set with the smallest cloud error, stays out of the tuning's rule; the screen prints it as information. The plan (4cf3618) has 398 and 399 closed. **The screen tool is being built** (list `docs/plans/earth-tuning-screen.md`; a small Rust change makes droplet size an input of the offline radiation, normal PR); no set but today's is computed on any Earth before the plan is approved and the start run is read.

**Item 7 at 54 degrees with the wind-driven ocean: prepared, not started (branch `tilt-wind-ocean`, 2b343f7; limits pushed in 4afe920 before any step with this ocean; accepted by the coordinator).** 30 years of spin-up and 10 read, 14 to 16 h on 4 threads (17 to 19 h if ten more are needed); 2 GB. Words: poles less equator (control +16.22 K) must fall by 4.05 K or more, significantly, to be "a share, toward the papers". Linsenmeier et al. have no ocean heat transport at all, so against them this only tests our model; Ferreira et al. have a full ocean. Disclosed: the preparation showed about 0.9 PW carried from the poles toward the equator in the yearly mean at 30 N, so the run is not quite blind; the guess is now a fall of 1 to 5 K. **Order of runs: after the restart the long T42 test first; this run when item 5 has ended and four threads are free.**

**Item 5, both information runs ended (29 Dec 17:57), by the rule written before.** At 82.5 % of 1360 W/m2 the planet of the Sun froze over (13 years), the planet of the red star AD Leo stayed open and settled (25 years: trend +0.016 K/yr, balance +0.25 W/m2, ice 6 %). That is the direction of the paper. **Information, not the gate:** with our own ice and snow albedo, not the paper's (question 374), and not yet read by the worker (planned after the restart). The queue has finished; four threads are free for the ocean run of item 7.

**Stopped for the restart of the computer, 29 Dec 17:59.** Cut: the bit-for-bit check (`scripts/regress --against 440afa3`) of the screen tool's Rust change (branch `tuning-screen`, 5d3d7fc); **to be repeated in full after the restart, no result of it counts.** Nothing else was running. What starts next and in which order stands in `tcm-mail/STATUS.md`.

**After the restart (29 Dec 18:07):** the long T42 test (2.4 h against 12 h, years 7 to 13) has started, 8 threads. The screen tool's worker goes on and repeats the cut check in full. The world side line has begun with piece 0 (one worker, 2 threads). The reading of item 5 and the ocean run of item 7 wait for free threads.

**World side line, checkpoint A (29 Dec 18:20; branch `world-side-line`, 1c3db6b; pictures opened by the coordinator).** Seeds 1 to 3 in the real viewer, before and after. The staircases go and the land gets texture, by the fine relief itself; the finer coasts add small capes and islets and some torn spots. Still ugly: even dimples on land and sea floor, shapes of tile size, mountains as plateaus, hardly any shelf. **Question L to the owner: finer coasts on for generated worlds? Worker's and coordinator's advice: off, decide again after piece 5.** The shelf is in no piece; to be priced at checkpoint C. Pieces 2 and 3 have been ordered; they do not depend on L.

**World side line, checkpoint B (29 Dec 19:27): pieces 2 and 3 done, accepted.** Merge order sent for **#195 (ac2017a), #196 (b744b81), #197 (8250677)**, stacked, in this order; decision: the owner's yes of 29 Dec to pieces 0 to 4 and to G5. No physics file, default or plate rule touched. G5: (a), (b), (e) met (60 frames a second on the built-in graphics), (d) met for the five layers, (c) belongs to piece 4, (f) waits for the owner's look. Ordered next: piece 4, then piece 1, to checkpoint C with prices for the shelf and the land's height.

**Screen tool of the tuning, first checkpoint (29 Dec 19:33).** Rust part is PR #198 (3dd256a): droplet size as an input of the offline radiation; the bit-for-bit check cut by the restart was repeated in full and passed. Tools written (branch `tuning-screen-tool`, 9770dbd). **Two checks of today's constants MISS their limits, which were pushed beforehand and stay:** sunlight of set 0 on 3a, year 8 (albedo +0.0062, limit 0.005; cloud effect on sunlight -2.18 W/m2, limit 2; heat -0.35, holds), and S7, offline cloud water (4 of 15 areas off by 5.3 to 8.0 %, limit 5; the five areas in J hold). Ruling: look for the cause first, at most half a day; no set but today's is computed. **Questions 411 (rule if no cause is found) and 412 (S7) are with the advisor.** The start run also needs hourly `precip`.

**Questions 411 and 412 DECIDED (advisor in the owner's place, 29 Dec 19:33).** 411: the limits stay; cause found: mended and the check repeated once; not found: back to the advisor; until then the screen compares no settings. To be tested: whether the areas with the cloud water error also carry the sunlight offset (then it is one fault). 412: S7 recorded as MISSED as written; the screen may be used for the five areas in J, the ten others are printed with "offline off by up to 8 %" and steer nothing; the screen only narrows the choice, every candidate is judged by a real run; if it is one fault, 412 is looked at again.

**Merge order for #198 (3dd256a) sent, after #197 (29 Dec 19:35):** droplet size as an input of the offline radiation; checks green, diff read, model runs bit for bit the same. #195 and #196 are merged.

**411: cause found, in the tool and not in the model (29 Dec 19:43; `tuning-screen-tool` 8b1ea93, `docs/plans/earth-tuning-offset.md`).** The screen put the day's mean sun on clouds always seen at 0 h UTC; in the model cover is 3.1 to 3.2 % lower while the sun shines. Mended from the run's own hourly cover, nothing fitted. Check repeated once on 3a, year 8, limits unchanged: albedo +0.0032 (0.005), sunlight -1.13 W/m2 (2), heat -0.35 (2): **HOLDS**; half of the offset stays unexplained. Area test read as two faults, so 412 should stand; confirmation asked. Ordered: the mended check once on step 1, years 8 and 9 (independent years), then code review. The start run needs hourly `clt_now` and `precip` (about 2.5 GB in all). #198 waits for #197, then takes main in (conflict only in docs/progress.md).

**412 stands, 411 closed (advisor, 29 Dec 19:44).** Said with it: half of the offset is unexplained, and the direct test on the old run was met only in part. The screen's radiation is trusted as a global mean only. E1 (seven bands) and E2 (tropics) of J read sunlight by area; the coordinator read the code: they are the run's own band values plus the offline difference to today's constants, so a constant offset cancels; an error proportional to the change does not. To be written into plan and tool; predicted against real change of E1 and E2 to be compared after the first candidates.

**CORRECTION to 411 (29 Dec 19:54; `tuning-screen-tool` 67b8ea5): the -1.13 W/m2 above is void.** The code review found that the mended screen had the sun 3 to 4 hours off for about a quarter of the year. Written down before computing again; mend and limits unchanged. Right numbers, clouds' effect on sunlight before and after (limit 2): 3a year 8 -2.18 to **-0.87**; step 1 year 8 -1.77 to **-0.54**; year 9 -1.45 to **-0.27**; albedo and heat hold in all three. The movement on the independent years lies in the range written beforehand: **mend confirmed.** 40 % of the offset on 3a is unexplained. By latitude band the offset reaches about 3 W/m2 and partly cancels in the mean. Ordered: main into #198 (#197 is merged, 3172cb3), second code review, then the tools' PR.

**Merge order for #198 at its new head 9992199 (29 Dec 20:13);** #195 to #197 are in main (3172cb3), checks passed. Second code review of the screen tools (`tuning-screen-tool` 30b6e64): three findings, mended, none moves a measured number; the three checks of today's constants repeat bit for bit. **Limit of the screen, to be shown to the owner with the tuning plan:** the effect of raising `conv_max` (a held constant) cannot be computed from saved air; the plan had promised it. No model run is ordered for it. The reading of item 5 has been ordered.

**World side line, checkpoint C (29 Dec 20:32): pieces 4 and 1 done.** Merge order sent for **#199 (f1cf30a), then #200 (a770e02)**; decision: the owner's yes to pieces 0 to 4. G5: (c) met on two-plate worlds (cells near the turning poles and near the dividing angle left out and said), (d) met; **(e) open again**: must be measured in a window on the display (1.5 minutes, announced beforehand); (f) the owner's look. Without `--fine` the files are byte-identical. Prices: shelf 1 to 2 h (sea level) and 3 to 7 h (shelf and slope); land's height 2 to 3 h (cause), then 8 to 16 h (rules). The worker rests; **piece 5 and the priced parts wait for the owner.**

**Item 5, information pair read (29 Dec 20:34; `planet-item-rules` 5c90e34; figure opened by the coordinator). No verdict.** Sun's planet frozen, red star's open and settled in year 25 (289.1 K, ice 6 %, trend still falling): the expected sign. **But the red star's planet is about 19 K warmer than the paper's (about 270 K, ice to 38 degrees), cause unknown;** our brighter ice cools and is not the reason. If the lead holds, the gap between the stars could exceed the accepted 25 points (guess). The Sun's planet would probably freeze with the paper's ice as well (estimate). The judged pair needs the ice and snow key (not built) and a queue of 49 years. **Question 381 (gaps in the rule: one planet undecided, 90 to 99 % ice, yearly look at the settling test) is with the advisor.**

**Item 7 ocean run at 54 degrees STARTED 20:33** (information only, limits of 4afe920, 4 threads, 14 to 16 h). With the long T42 test all 12 threads are in use; the world side line's further pieces wait for the owner's word and for threads. The advisor's order for them: piece 5 and the sea level first, the cause of the high land before piece 6 is finished, because a change of the plate rules would set piece 6 twice.

**Question 381 DECIDED (advisor in the owner's place, 29 Dec 20:34), item 5, before the judged run:** (a) one planet undecided after 49 years, (b) settled with 90 to 99 % ice: "undecided, no next pair, ask"; (c) the settling rule stays, the trends of all years are printed beside the pass. Known when deciding: the information pair, in which none of the three arose. Nothing is loosened. **The 19 K of the red star's planet:** a reading on saved files is ordered (information, no constant touched): the paper's CO2 against our registered longwave fault below 348 ppm, sunlight taken up by the air, clouds; Hab 1 beside it, which also circles a red star and was warmer than its four models.

**Merge order for #201 (9f659dc) sent, after #200 (29 Dec 20:42):** screen and score tools of the tuning, with S7 recorded as missed (412). #199 and #200 are merged. The tuning line rests until the long test is read; its plan is at `tuning-plan` 3a43abc.

**The 19 K of the red star's planet, read from saved files (29 Dec 20:51; `planet-item-rules` 3a74967, `docs/plans/red-star-warmth.md`): NOT settled.** The paper runs at 400 ppm CO2 without ozone, so outside our registered fault below 348 ppm. It prints no global budget, so the comparison is thin. Melting ice enlarges a smaller push: about 6 K of push, the rest ice (inference). Red light taken up by vapour: no support (Hab 1 inside its four models). Clouds: no shared sign, open for AD Leo (about 11 W/m2 too little light sent back, rough estimate). Longwave: in Earth-like air ours lets out about 4 to 6 W/m2 too little, a quarter of the about 20 needed (estimate). Open: about 14 W/m2. **Ruling: one more reading, 128 columns of this planet's last year through RRTMG with the star's light, clear and cloudy, 1 thread; information, never a tuning target; it starts when the pause is over.**

**Pause for another program, 29 Dec 20:46:05 to 21:46:05 at the latest;** all runs frozen in memory, nothing ended. #201 waits for its end.

**Resumed 29 Dec 21:10:52, after 25 minutes;** both long runs go on whole. Another program runs beside us (4 cores, nice 19, some hours), so our run times of this evening are not timing measurements. #201 released to the merger; the RRTMG columns of the red star's planet have been ordered.

**#201 is merged (main 0e78bc8, its check passed, 29 Dec).** No merge order is open.

**The 19 K are not our radiation (29 Dec 21:51; `planet-item-rules` cd12098; outcome scale pushed beforehand).** 128 columns, ten year ends, against RRTMG with AD Leo's light: ours keeps too much by +1.7 W/m2 at the top (Sun's planet +1.4), about 2 of the about 20 needed. **Corrects "a quarter explained, 14 open" above:** clear air +3.2 is nearly cancelled by clouds that hold back too little heat (-2.9); about 18 stay open. No fault that shows only at red stars. Pointer, found after the numbers: the paper's model (CAM4) may itself be too cold at red stars, because CAM3's radiation sends back 8 to 10 W/m2 more red light than line-by-line codes (Yang et al. 2016, clear air, read off figures); whether CAM4 has that radiation is being read, two hours, no computing. Still open: our clouds and the motion of the air. No criterion touched.

**Advisor on the red star's planet (29 Dec 21:51):** agrees; no criterion changed; the reading of CAM4's radiation is put beside the 73 % row of item 5 when the judged pair is read, and the advisor says then whether the owner is asked. Another reference value would be the owner's matter. Added: cloud cover and clouds' net effect by latitude from saved files.

**Red star's planet, last reading (29 Dec 22:06; `planet-item-rules` 75d69fb): closed until the judged pair of item 5.** The same model with other ice (Shields et al. 2019) has about 280 K at 82.5 % (read off between two runs), the 2013 paper 270 K, ours 289 K: about 10 of the 19 K hang on the paper's choice of ice. At equal ground temperature the rest lies in air and clouds, not in the ground (computed after the fact); the paper's radiation and our clouds cannot be told apart. CAM4's radiation is CAM3's by a printed second-hand source only (Kopparapu et al. 2017, p. 12). No published number with better radiation for this very case. Item 5: rule unchanged; the sign row is an easy test, the size row may come out too wide for reasons on either side; a fair comparison needs the paper's ice (374), both thresholds and budgets at equal ground temperature.

### 30 Dec 2026, about 08:55: the owner on the world generator
1. Yes, the finer coasts stay off for generated worlds until the coasts are repaired.
2. Yes, the world generator may continue this afternoon once the ocean run is finished, in the order a to e as listed. Step c (why the land is so high) reports its numbers before step d is finished. Changing the plate rules is not part of this yes; that decision goes to the owner with the numbers of step c.
3. The owner's display may be used for the measurement at a time still to be named, announced just before the start and at the end.
The machine stays on until this evening.

Also: the hexagons under the finer relief of the plate history are still clearly visible; this is to be checked, and the advisor asked how to get better results.

- a to e: coast specks; sea level that keeps the water; cause of the high land; plains and rough areas; shelf. **Point 3 came with the time not filled in: no measurement on the owner's display until a time is named.**
- **Checked: the owner is right.** `docs/figures/P10/hexagons_seed1_fine.png` (opened; seed 1, `--fine`, coasts off): coasts, plateau rims and single-tile lakes follow the 235 km tile edges; the base before texture is itself tiled. Known count: steep pixels on tile edges about 2.0 x chance (coasts off), limit 1.10, Earth 1.02. Question **413** to the advisor: method, order, pass rule.
- Another program gets an idle machine from 10:00 today for up to 30 minutes (both long runs frozen in memory).
- 08:26: long T42 test, year 10 done, stop rule silent; ocean run 29 of 40 years.

**413 answered by the advisor, 30 Dec 08:52 (verbatim; the pass rule stands before any number is computed):**
> I looked at hexagons_seed1_fine.png and read p10-g2-relief.md 8b to 8e. The owner is right, and I was wrong yesterday to put this below the dimples.
> 
> What the numbers already say. Earth's own tile means through the same steps give 1.23, the generated worlds 2.0. So half of the fault is not the remap at all: the history's tiles differ from their neighbours by whole steps, which real area means never do. The remap then treats each tile value as an exact area mean and with bound 0 has no choice but a flat hexagon with a cliff on the edge. A tile value of the plate run is a state of one piece of crust, not a measured mean of a smooth surface. That is the ground for loosening.
> 
> A. Method: your ways 1 and 2 together, in this form.
>  1. Base by interpolation, not by mean-keeping. Take the tile values as values at the tile centres and interpolate smoothly (any weights that are positive and sum to one, about one tile wide). Such a base can never leave the range of its neighbours, so bound 0 and its flat tops go (cause i) and the 10 km overshoot of the withdrawn smooth rule cannot come back: that overshoot came from forcing exact means onto a smooth surface, which is not done here.
>  2. Look-up positions shifted everywhere by a smooth noise field (wavelengths from about three tiles down to one, size about 0.4 tile), for height and for crust type alike. Fold-free by construction: keep the shift's steepness below one, then no cap by rays is needed. This moves every remaining step off the straight edge (causes ii and iii) and is the same shift piece (a) needs.
>  3. Means are then put back only over large areas: a smooth correction field with a length of about two tiles (470 km, the parent cells of level 4), not per tile. Globally the water volume and the sum of height stay exact as today.
>  4. Texture: no zero mean per tile any more (cause iv); its mean is held over the same large areas only. Refit its size afterwards, once, on Earth.
>  Steep things must stay steep. Do not smooth more than one tile: a margin or a mountain front should remain a sharp step, on a wandering line. If the first picture looks like soft blobs, narrow the weights; do not add blur to meet the count.
>  Way 4: have a worker read Cortial et al. 2019 for one hour beside this, for ideas only (the method, no code). It does not hold up the trial.
>  Way 3 (half-size tiles): not now. It is the owner's, changes every world, and gives smaller hexagons, not none.
>  First step, one to two hours, before anything is built properly: items 1 and 2 only, seed 1, behind a key, off by default; the same picture as hexagons_seed1_fine.png and the three edge counts. If the count does not fall well below 1.5 on that alone, stop and tell me before going on.
> 
>  Needs the owner's word: replacing the ruled rule of question 200 (exact tile means, bound 0) as the way fine relief is made. A trial behind a key that is off needs no word and can start. I ask the owner now for the principle ("the history decides the heights over areas of about 500 km, not tile by tile"); the switch-over itself they decide on the pictures.
> 
> B. Yes, first, joined with (a). (c), the cause of the high land, only reads: beside it, from the start. Then (b), (d), (e) on the new base. The owner asked for this, so the changed order is the owner's; I tell them.
> 
> C. Pass rule, written before the trial is computed:
>  - the edge count as it stands: all edges at most 1.10, land and sea, seeds 1 to 3. Unchanged.
>  - the spectrum at the tile wavelength d and d/2 within 0.08 decades of its fit (the second statistic the table already has, Earth's own value).
>  - against blur: land slope at 50 % and 90 % and the slope of the spectrum over 56 to 470 km not below today's values of the same seed by more than 10 %; the highest and lowest 1 % of heights not pulled in by more than 300 m.
>  - what the model sees: heights cut to T42 before and after, rms difference and land fraction printed; means over the 470 km areas within 1 m.
>  - Earth's tile means through the new steps against ETOPO: printed as a record, not a pass row. Reason, said openly: that rms rewards exact tile means, which are true for Earth and not for a generated world; question 201 withdrew it for the coasts on the same ground. If you think this is too easy on the method, say so before the trial.
>  - pictures at three fixed places per seed, old and new and Earth at the same scale, for the owner's look. Their look decides the switch-over.
> 
> D. Two rounds after the first trial. Then stop and record what is reached. A third only if the second is below 1.3 with a named cause for the rest.

- Coordinator: agreed, the pass rule as written. Added as printed information, no pass row: the edge count of the base alone (texture can dilute the count) and of Earth's tile means through the new steps.
- **Not decided:** replacing the rule of question 200 (exact tile means, bound 0). The advisor asks the owner for the principle; the switch-over is the owner's, on the pictures. The trial stays behind a key that is off.
- Start: when the ocean run has ended (the owner's condition), 2 threads. Order: trial with (a); (c) by reading beside it; then (b), (d), (e).

**Machine, 30 Dec about 08:55 (owner):** free for our runs during the day; from 20:00 only light work. If it is needed alone, a pause is agreed with its other users.
- So the measurement of G5 row (e) on the owner's display runs today in the idle window after 10:00; owner told before and after.

**30 Dec 10:07, G5 row (e) with edges and arrows: MET.** Owner's display, built-in Intel UHD, 1600 x 900, machine idle, seed 1 (201 moments), `--motion --history-fps --seconds=6`, viewer a770e02: 60 frames a second (the desktop's cap) in all twelve cases (globe and map, six layers), 99th percentile 16.8 to 17.9 ms, longest 23.9 ms, 20 moments a second; the world opens in 0.27 s. Output `tcm-wt-worldhist/out/worldhist/fps_edges.txt`. Of G5 only row (f), the owner's look, is open.
- Idle window: both long runs frozen 10:00:09 to 10:07:29, resumed whole.

**30 Dec 16:06: the ocean run of item 7 (54 degrees) has ended: 50 years, no year failed, NOT SETTLED** (years 41 to 50: T_s trend +0.0172 K a year, passes; TOA less residual +0.466 W/m2, limit 0.3; years 31 to 40: +0.707). Its script adds ten years once if the first ten are not settled; I had left that out of the time I gave the owner (12:30; it was 16:06). No further extension without the owner. Being read, once, marked not settled.
- World worker started 16:07 (2 threads): trial of 413 on seed 1, the cause of the high land by reading, Cortial et al. 2019 for ideas. Stops at the trial's picture and counts.
- Long T42 test: year 12 done 14:54, stop rule silent (fine detail +0.0 +- 0.8 % a year); year 13 runs, end about 18:00.

**30 Dec, item 7 at 54 degrees with the wind-driven ocean, READ ONCE, NOT SETTLED, information only** (`tilt-wind-ocean` 6285b74, investigation-dry-planet.md S6). Years 41 to 50 against the control: poles less equator -0.68 +- 0.24 K (a share needs -4.05), winter pole -0.66 +- 0.21 K (needs -2.25). Years 31 to 40: -0.55 and -0.48. Drift carried on: at the outside -1.4 and -1.8 K, so the missing settlement very unlikely turns it.
- The heat the sea takes from the polar caps (7.9 W/m2) is mostly given back by the air (3.3) and by the clouds' longwave effect (3.3). The contrast stays about +15.5 K against about -5 K in Ferreira et al.
- Not shown: currents apart from the model's fixed diffusion (0.24 of 0.43 PW at 44 degrees); a fuller ocean with strong transport across the equator (Ferreira et al. up to 7 PW in January, ours almost none; cause not looked for).
- With the low-cloud rule (2 K of about 21 K) two suspects are now tested and small; the main cause stays unknown. No new search (owner's F).

**30 Dec 16:25, trial of 413 on seed 1 read** (`world-tiles` faf8191, p10-g2-relief.md 8f; pictures opened by me). Edge count land / sea: today 1.99 / 2.03; advisor's form wide 0.93 / 1.08 but by blur, narrow 1.55 / 1.75; with the worker's twelve fold-free shifts 1.10 / 1.08, 90 % slope -5 %, best of six on one seed. Hexagons gone and fronts sharp, but the base looks crumpled, single tiles stay as blobs, highest 1 % lower by 580 m (limit 300); on the shifted outlines the count is still 1.74 / 1.95. Question **414** to the advisor: which form, a further pass row, next steps.
**Cause of the high land (world-side-line.md 9):** the land does not rise, the sea falls by 0.55 to 1.0 km in 250 Myr, because the sea floor grows old and sinks and the continents lose 10 to 21 % of their area. Land below 500 m at 500 Myr: 5, 19, 11 % (Earth 53). One cause undone: 10 to 36 %; both: 29 to 47 %. Price of changing both rules 9 to 16 h; the owner decides.

**414 answered by the advisor, 30 Dec 16:26 (verbatim):**
> I looked at tiles_trial_seed1.jpg and tiles_trial_variants_seed1.jpg. My eye agrees with yours: hexagons gone, fronts sharp, but the base is creased (spurs beside the ranges that no plate made), and single tiles stay as blobs. My own form as I wrote it did not do it: wide weights blur, narrow weights with one shift leave 1.55 / 1.75. Thank the worker for stopping there and for writing the blind spot down first.
> 
> 1. One trial of the distance form first (noise added to the distance that decides which centre owns a point; Cortial et al. 2019), seed 1, the same six numbers and the same two pictures, one to two hours, counted as part of the first trial. The twelve shifts are not accepted yet: they were the best of six on one seed and they crease. After it I choose between the two by picture and numbers; if neither is clearly better the distance form goes on, being the simpler rule with a paper behind it. Blend across the noisy outline narrowly, as in the narrow variant; give the noise wavelengths from about three tiles down, so that a single tile does not stay a round blob.
>    The misses stay misses: highest 1 % down by 580 m (limit 300), sea spectrum at d +0.11 (0.08). Neither limit moves. The one-pixel islands (220 against 168) belong to piece (a); print them, no limit here.
> 2. Yes, a further pass row, set now before the next number: the count on the outlines the method itself draws, interior part (both sides the same crust type), at most 1.10, land and sea, seeds 1 to 3. Margins are left out of it on purpose: a margin is a real step and should lie on its outline (Earth's own margins count 4.3). Known when setting it: the picked variant has 1.18 / 0.73. If this row and the rows against blur cannot both be met, that is a finding to record, not a reason to move either.
> 3. Agreed: after the choice items 3 and 4, code review, then round one on seeds 1 to 3. Two rounds as said.
> 4. My view for the owner: yes, open the plate rules, after the tiles, and not while the tuning's start run needs the machine. As you say. Two things to put into what you bring them. First, the ageing sea floor is the same cause as the recorded limitation "28 % of the sea floor older than 200 Myr": one repair would answer both, so say which rule lets old floor survive. Second, undoing both causes gives 29 to 47 % of land below 500 m against Earth's 53: closer, not there; say so, and say what the ten-seed acceptance costs in machine hours. The decision and its time are the owner's; I tell them now that it is coming.

- World worker started on the distance form at 16:28 (4 threads until 20:00); at most four variants, named beforehand; the new pass row is committed before the first number. It also reads which rule lets old sea floor survive and what the ten-seed acceptance costs.

**30 Dec 16:39, distance form on seed 1 read** (`world-tiles` 2c19eb0; picture opened by me): no creases, the most natural picture; but no variant reaches 1.10 on the straight edges (C 1.16 / 1.25), own outlines interior 1.11 / 0.66 (limit 1.10), highest 1 % -720 m (limit 300). Question **415** to the advisor: which form; one gentle long-wave shift added in round one; cause of the lost heights.
**High land, two answers:** the old sea floor is only partly the same cause, and its repair has no source (question 170, closed 22 Dec: observed trench speed too slow). With a source: more new sea floor (plate speeds and number, Bird 2003) and continents that keep their area (Clift et al. 2009). Acceptance on ten seeds: 1 to 1.75 thread-hours a pass; both changes about 8 passes, 4 to 6.5 h at 3 threads (guess). It has no row for the land's height; one would have to be written first.

**415 answered by the advisor, 30 Dec 16:39 (verbatim):**
> I looked at tiles_trial2_seed1.jpg. My eye is yours: C is the more natural, no creases, no blobs; the long front at the right is ragged but still on the tile line.
> 
> 1. The distance form (C) goes on. The twelve shifts are dropped.
> 2. Yes: round one may contain ONE gentle fold-free shift with long waves only (three tiles and longer), as part of the method. Conditions: one size, written down before it is computed (I suggest about 0.35 tile rms; the worker may choose another, once, with a reason, before the number); no picking among several sizes on seed 1; round one is judged on seeds 1 to 3 together. Reason in the record: noise on the distance leaves an outline on average where it was, a long shift carries the whole front off the line.
> 3. No, I do not think item 3 as written recovers 720 m. A correction that is smooth over 470 km lifts broad areas; it cannot give a one-tile range its top back. Your candidate cause is the likely one (the centre's value is reached only at the centre, and the noisy outlines cut tiles into slivers: 1.1 % of the area in pieces). The remedy belongs in round one, named now:
>    item 3 puts back, over the 470 km areas, not only the mean but also the spread: a smooth gain (never below 1) on the base's departure from the area mean, so that the spread of heights about that mean equals the spread of the tiles' values there. A gain has no edges, so it cannot bring the tiles back. Bound it so that no height leaves the world's own lowest and highest tile value. If the worker has a better-founded remedy (a flat core in each tile, say), they may take it instead, named and with its size before the number.
>    Print beside it the fate of one-tile things: lakes and islands of one tile in the history, how many survive.
>    The limit of 300 m stays. If the spread is right and the highest 1 % still misses, bring me that with the numbers.
> 4. Read, thank you; I had made the two causes one too quickly. It is the owner's. One point I back: a pass row for the land's height has to be written before the rules are touched, and that row is the owner's too.

- World worker started 16:42: method finished behind the key, sizes and picture places written first, code review, then round one on seeds 1 to 3. Coast specks not in this round.
- With the owner: open the plate rules after the tiles, with the two changes that have sources? A pass row for the land's height has to be written first and is the owner's too.

**30 Dec 17:05, tiles, ROUND ONE on seeds 1 to 3: NOT PASSED** (`world-tiles` 6121b85, p10-g2-relief.md 8f; pictures of seeds 1 and 3 opened by me). Hexagons gone (edge count land 1.04, 1.02, 0.98; sea 1.07, 1.06, 1.08; limit 1.10). Missed: land slope at 50 % on all three (-35 to -41 %, limit -10), highest 1 % on seeds 1 and 2 (-364, -359 m, limit 300), spectrum at d on land on seeds 2 and 3 (+0.10, +0.14, limit 0.08).
- **Item 3 (mean and spread put back over 470 km) makes false relief:** a straight step in open sea on seed 3; 4.5 to 5.5 % of the globe more than 100 m outside the range of the tiles nearby. The met rows are therefore information only.
- The slope row asks to keep today's roughness, itself a recorded fault (3 to 4 times Earth's); the texture fitted on Earth lowers it. Not changed; question **416** to the advisor (content of round two; that row; whether the owner's word is needed).

**416 answered by the advisor, 30 Dec 17:05 (verbatim):**
> I looked at tiles_round1_seed3.jpg; the straight step in open sea at place 1 is plain to see. The spread (gain) was my suggestion in 415 and it did harm; that is mine, not the worker's. Round one stands recorded as NOT PASSED, the met rows as information only.
> 
> 1. Round two, means: as the worker proposes. An offset on each tile's distance, adjusted until each tile owns its proper area again; only the small remainder goes into the heights. The gain is dropped altogether. The 1 m row stays (its purpose stands: the climate model sees the same land). Added, as you propose, a row against false relief: at most 0.5 % of the globe more than 100 m outside the range of the tiles within two rings, texture not counted; today's own value printed first, before round two is computed. If the two rows cannot both be met, that is a finding and comes to me; neither moves. Print also how large the remainder is that still goes into the heights (largest and rms), so that we see what the 1 m row costs.
>    This is round two of two. No owner's word needed.
> 2. Land slope at 50 %: you are right, and the fault is in the row, which I wrote: it asks to keep a recorded fault (no plains, question 132; today 3 to 4 times Earth's median). I will not change it quietly after the number either. I recommend (b) to the owner and ask them now: from round two on, the median land slope must be at least Earth's own value and no further from Earth than today's; the 90 % row stays the guard against blur; the old row is printed beside it for good, with round one's miss left standing. Until the owner has answered, round two prints both rows and the verdict on this row waits. This is the point that needs the owner's word.
> 3. Highest 1 %: agreed, wait for round two; the limit stays as written (against today's map). Print beside it the loss against the tiles' own values, as you did (100 and 230 m; today's raster overshoots them by about 220 m): if round two still misses by today's map but holds the tiles' own tops, bring me that pair of numbers and I take it to the owner with the picture.

- World worker started on round two at 17:07. **With the owner (asked by the advisor):** the row on the median land slope, from "at least 0.9 x today" to "at least Earth's own value and no further from Earth than today"; until then both are printed and the verdict waits.

**Owner's decisions on the world generator, 30 Dec, after 17:07:**
1. Yes to the new steepness rule from round two on: typical land at least as steep as Earth's and no further from Earth than today's; the rule for the steep places stays; round one stays recorded as missed and the old number is always shown beside the new one.
2. Yes, change the plate rules after the hexagon work, using the two changes that have published sources. Conditions: not while the tuning needs the machine; before any plate rule is touched, a pass rule for the land's height is written and shown to the owner; the owner is told the expected machine hours before the ten-world acceptance run starts.
3. On the advisor's question of this morning: yes to the principle that the plate history fixes the heights over areas of about 500 km and no longer tile by tile. The switch-over to the new method as the standard the owner decides later, on the pictures.
All three were passed on to the advisor.

**30 Dec, tiles, round two STOPPED before its maps** (`world-tiles` 634149e): on Earth's moment the fixed settings (noise 0.4 tile) tear 2.8 % of the area into pieces, the coordinator's stop limit is 1.1 %. No generated world was computed; round two is not used. With noise 0.3 and tilt limit 4 all stop conditions hold on Earth, and the 1 m row and the false-relief row are both met there. Question **417** to the advisor: that pair for round two, no other size after it.
- Correction: false relief of round one was 5.5, 6.2, 5.8 % of the globe (written above as 4.5 to 5.5); today's maps 0.0 %.

**417 answered by the advisor, 30 Dec about 17:46 (verbatim):**
> 1. Yes: round two uses noise 0.3 and tilt limit 4, written down before the seeds are computed. Ground as you give it: chosen on Earth's moment by the stop conditions, not by a seed or a pass row, and the smaller change. The stop before any map of seeds 1 to 3 does not use up round two; this is round two.
> 2. Agreed: no other size after it. If the edge count misses because of the smaller noise, that is round two's result and is recorded so.
> 3. Correction noted (false relief of round one 5.5, 6.2, 5.8 %; today 0.0 %); I tell the owner.
> One note for the record, no change: the remainder that still goes into the heights is 1664 m at its largest on Earth. Print where that largest value lies on each seed and show one of the three pictures there, so that the owner sees the worst place and not only the average.
- World worker goes on with round two.

**30 Dec 18:00, tiles, ROUND TWO on seeds 1 to 3: NOT PASSED** (`world-tiles` 5ee744d, 8f "Round two, measured"; pictures of seed 1 and the worst place of seed 2 opened by me). Edges land 1.14, 1.13, 1.09, sea 1.15, 1.18, 1.20 (limit 1.10); false relief 2.5, 2.4, 2.5 % (limit 0.5), largest remainder -3929, +3688, +3118 m; 90 % slope -13, -16, -13 %; highest 1 % -707, -816, -190 m. The owner's new slope row is met on all three, the old one (printed) missed. Cause: the long shift moves fronts between 5 km ranges and deep sea, the 1 m row forces the difference into the heights. Neither row moved. The method stays off. Question **418** to the advisor: a third round, and which wish gives way.
**30 Dec 18:00, the long T42 smoothing test has ended:** years 7 to 13 of both runs, no error, stop rule silent in every year (fine detail at the end -0.0 +- 0.5 % a year). Being read once by its worker since 18:02.

**418 answered by the advisor, 30 Dec about 18:02 (verbatim):**
> I looked at tiles_round2_seed1.jpg. My eye is yours: better than today, less good than round one.
>
> 1. Tonight: d. Round two is recorded as NOT PASSED, no more building. Agreed.
>
> 2. What I think the two rounds have shown, and it is a fault in my own rule of 413, not in the worker's work. Two wishes cannot both be had: fronts that leave the tile line, and area means over 470 km that stay within 1 m. Moving a 5 km front by a third of a tile changes the mean of a 470 km area by the better part of a kilometre; that is arithmetic, not a defect of the method. Every way of putting it back either pushes ground up and down (round one, 5.5 to 6.2 % false relief) or pulls the fronts back toward the tile line (round two). b and c are the same trade made by hand; I would not try them either.
>    So the wish that should give way is the 1 m row, which I wrote this morning without seeing this. It was meant to say "the climate model sees the same land", and it says far more than that.
>
> 3. A better way, I think: round one's sizes as they were (noise 0.4, shift 0.35), and NO putting back of area means at all. Only the world's own sums stay exact, as today (water volume, sum of height, continental area by the level). Then false relief is nothing by construction, and round one met every edge row with those sizes. What the climate model sees is then stated honestly instead of forced: heights cut to T42, rms difference and land share, old against new.
>    This would be the third and last round; your condition for one (below 1.3, cause named) holds. It is not started until the owner has spoken.
>    For the owner's decision one number is missing, and it should be on the table before the rule is written, said openly as such: for round one's base BEFORE its item 3, the T42 difference (rms and largest) and the land share against today's map, seeds 1 to 3. If the files exist, print it tomorrow; no new world, no new size.
>
> 4. What needs the owner: all of 3. They said today "heights fixed over areas of about 500 km"; this replaces it by "the world's sums stay exact, the tiles decide the shape, and the difference at T42 is printed". It is a criterion changed after a number, and the number that changed it is ours to show: both rounds as recorded. I bring it to them with the pictures of round one, round two and today side by side. Their choice: a third round in this form, or stop and take it up after the plate rules.
>    My advice to them will be the third round, and before the plate rules, not after: pieces (b), (d) and (e) all stand on this base and would otherwise wait for weeks; after the plate rules the check is simply run again on the new worlds.
>
> 5. Highest 1 %: the limit stays as written. Both numbers go on being printed (against today's map, and against the tiles' own tops). If it misses in a third round, it is recorded and shown; the owner's look decides the switch-over anyway.
>
> Good that the long T42 test ended without a stop. I wait for its reading.
- The world worker rests; nothing is built before the owner's word.

**30 Dec, the number asked for in 418, ESTIMATED** (`world-tiles` 155c62b, 8f "What the climate model would see"): round one's base before item 3 was not saved, so a stand-in was used (each pixel its tile's height; tested once, rms 6 % too high, largest a fifth too high). Against today's map at T42, seeds 1 / 2 / 3: rms 369 / 365 / 389 m (round one finished 188 / 172 / 184, round two 144 / 139 / 138), largest about 2.9 to 3.1 km in the stand-in; land share 0.283 to 0.277, 0.328 to 0.318, 0.316 to 0.308; 3.4 to 4.3 % of the globe changes between land and sea (round one 3.1 to 3.5). False relief 0 by construction. The largest single-place change is big; the coarse land and sea hardly change.
- To the owner with the picture `tcm-wt-worldtiles/docs/figures/P10/g2/tiles_rounds_side_by_side.jpg`: a third and last round without putting area means back, or stop until after the plate rules.

**30 Dec, the long T42 smoothing test, question 1 READ ONCE: 12 h HELD, with energy piling up at 200 hPa** (an open harm by the rule, for the owner; it does not turn the word). Years 9 to 13 of 12 h against 2.4 h: all 13 error rows "no change seen" (closest to its limit: evaporation by region and month +0.9 W/m2, limit 1.06); section A nothing missed; P4/P5 no row lost or gained; made energy -0.046 (2.4 h: -0.020), limit 0.10; largest Courant number 0.589, limit 1 (vertical) and 0.535, limit 0.8 (horizontal); no growth (-0.0 +- 0.5 % a year). Last three waves / power law at 200 hPa 1.09 against 0.22. The harm of the coarse grid (more evaporation and rain on land) is not seen here. Not with 3a: 12 h and 3a first meet in the tuning's start run. Gains and harms in detail follow.

**30 Dec 18:16, the long T42 smoothing test read in full** (`earth-smoothing` 3a9d735, earth-smoothing-t21.md section 9): 12 h against 2.4 h better in E3 (-0.09 +- 0.04), E6 (-0.21 +- 0.17) and J (-1.42 +- 1.34, only just beyond its error, old E4); worse in E2 (+0.09 +- 0.05), E5 (+0.17 +- 0.10) and the clouds' longwave effect (22.4 against 22.9, observed 25.8); polar air aloft 0.8 to 1.3 K warmer; the T21 harm on land not seen at T42. Unknown: 12 h with 3a. The 10 min step is a second change of default (rain of the globe 3.316 against 3.280 mm a day by itself). Question **419** to the advisor (per grid); then the owner decides, with the whole tuning plan.
- Eight derived maps (`koppen_earth_amip.npy`) were written by mistake into saved runs of `tcm-wt-physfix/out/energy_smoothing/earth` (six new) and `tcm-wt-maps/out/ladder/sea/{years,year9}` (two overwritten, 30 Dec 18:04). They are derived from the runs' saved output; left in place, nothing deleted.

**419, advice of the advisor, 30 Dec 18:17 (verbatim; the default is the owner's):**
> 1. T42: yes, as you say. 12 h and the 10 min step as the start state of the tuning, on trial; the start run with 3a decides by the rules already in the plan; else back to 2.4 h and 15 min. I will tell the owner in the same words that no strong gain is shown and that the reasons are: nothing lost in thirteen rows, 2.4 h takes far too much out at 200 hPa (0.22 of the power law; 12 h 1.09), and the choice must come before the tuning. On the "piling up": 1.09 is close to the power law itself; say that to the owner, so that "piling up" is not heard as worse than it is. It stays an open point with its number.
>
> 2. T21: I lean to 12 h there too, as one rule, not as a second choice: "the smallest wave kept is damped in 12 hours, at every grid". Reasons. (i) A rule of that kind is, as far as I remember, what the GFDL spectral core and Isca do (one time on the smallest wave, 0.1 day, whatever the truncation), while PlaSim sets other times per grid; I say this from memory, so have a worker check both in the documentation (facts and defaults only, no code copied) and give the two lines with their places. I know of no law that says how the time should go with the truncation at order 8; I would not invent one from two points. (ii) At T21 2.4 h leaves the storms 0.11 to 0.13 of T42's energy; that is a fault of the motion itself, and the planets run on that grid. The harm of 12 h at T21 (land evaporation 18.8 to 21.5, land rain error 0.255 to 0.300) is real, but it is of the kind the tuning and the land scheme answer, and it was measured before the constants are set anew. (iii) The owner's aim of 29 December was 12 h on both grids.
>    Against it, and the owner should hear it: the T21 harm is measured and the T21 gain in the thirteen rows is mixed. So two facts first: does 12 h at T21 lose any row of an accepted milestone that 2.4 h holds; and was the T21 pair of 29 December run with the repairs now in the start state (sea roughness, energy repair, 3a) or before them. If a row is lost: T21 stays at 2.4 h for now, as you say, and is taken up after the tuning when the planets are run again anyway. If none is lost: my advice to the owner is 12 h on both grids, on trial alike, the land harm at T21 recorded with its numbers.
>    Either way no planet of P7 is read on a changed T21 until the owner has said which value counts there.
>
> 3. The 10 min step is part of the same yes at T42, and it goes back to 15 min together with 2.4 h if the trial fails. Say to the owner what it costs: the time per model year at T42 with 10 min against 15, and whether the tuning's price of about 4 to 4.5 days already counts it. At T21 say which step goes with 12 h.
>
> The default itself, on either grid, is the owner's; this is advice.

**The two facts asked for:** (1) at T21 12 h loses no row of P4/P5 (22 of 25 pass in both, none lost, none gained; earth-smoothing-t21.md 6.1). (2) The T21 pair of 29 Dec ran BEFORE the repairs (old sea roughness, no energy repair, no 3a), step 20 min; the harm on land there is therefore not measured in the start state.
**Sources read by the coordinator (papers on disk): time on the smallest wave.**

| model | T21 | T31 | T42 | T85 | T106 |
|---|---|---|---|---|---|
| ECHAM4 (MPI report 253, table 1; report 218 says about 9 h at T42) | 20 h, order 6 | 10 h (T30), order 12 | 10 h, order 9 to 10 | – | 8 h |
| ECHAM5 (MPI report 349, table 4.1) | 6 h, order 20 | 12 h, order 10 | 9 h, order 10 | 5 h | 3 h |
| CAM3 (NCAR/TN-464, table C.1, order 4; hours computed from the coefficient) | – | 23.3 h | 14.0 h | 8.6 h | – |
| PlaSim (reference manual 3.2; another form, only above wave 15 or 16) | vorticity 1.1 d, divergence 0.2 d | – | 0.3 d, 0.06 d | – | – |

- So at T42 published values are 9 to 14 h (order 4 to 10); 12 h lies inside, 2.4 h far outside, PlaSim's divergence time (1.4 h) excepted. At T21 6 to 20 h (vorticity in PlaSim 26 h). Times on a coarser grid are mostly the same or longer; none of these models has one time for all grids. The advisor's memory of the GFDL core (0.1 day at every grid) could not be checked.
- **Coordinator's recommendation to the owner, changed by this:** 12 h on both grids, on trial; at T21 the start run with the repairs (already in the plan) reads the land harm again.

**30 Dec 18:30, the whole tuning plan goes to the owner** (`tuning-plan` 1ecb97a, docs/plans/earth-tuning.md; read in full by me, nothing loosened). **420, advisor: no objection.** Agreed: limit 1.14 for the last three waves at 200 hPa (mean of the two read years, set before the start run); start run from the end of the long test's own 12 h run; a 2.4 h twin of the T21 start state; T21 goes back to 2.4 h by the old frozen "clear harm" rule, unchanged (the advisor withdraws the looser wording of 419), and then the owner is asked with both facts.
- Sentence questioned by the advisor and checked in clear-sky-split.md: it stands. Against the SAME gases the formula sends out 3.7 W/m2 too little; against the gases the Earth really has (with ozone) 3.4 too much. The plan names formula and ozone separately, so "too little" is right there.
- Three questions to the owner: the plan as written with the three repairs; T42 12 h and a 10 min step on trial; T21 12 h on trial. Advice of both: yes to all. Computing 3.1 days, 3.6 with a second round; 4 to 5 days by the calendar. **Nothing starts before the owner's word.**

### 30 Dec 2026, evening: THE OWNER APPROVES THE EARTH TUNING
1. Yes, the Earth tuning may run as written in the plan, with the three repairs switched on.
2. Yes, the fine grid uses the weaker smoothing and the shorter time step on trial, by the limits in the plan.
3. Yes, the coarse grid uses the weaker smoothing on trial as well, by the frozen rule in the plan. No planet test counts with the new value until the owner has agreed.
4. Yes, the third and last hexagon round may start without the rule that keeps the average height over areas of about 500 km. The world's totals (water, total height, continental area) stay exact, and the difference the climate model sees is printed. Whether the new method becomes the standard the owner decides later, on the pictures.
The preparation may start now. The time of the first long run is still to be named: this evening or tomorrow morning.

- The plan approved is `docs/plans/earth-tuning.md`, branch `tuning-plan`, 1ecb97a. It is frozen with this yes.
- The time of the first long run was left open: the preparation starts now; the start run is started tomorrow morning unless the owner says earlier.
- Tiles, round three: round one's sizes (noise 0.4 tile, shift 0.35), no area means put back, 1 m row dropped, all other rows as they stand; the last round.

**30 Dec 19:32, tiles, ROUND THREE on seeds 1 to 3: NOT PASSED; no fourth round** (`world-tiles` 13b8a46, 8f "Round three, measured"; side-by-side picture opened by me). Met on all three: tile edges (land 1.05, 1.04, 0.99; sea 1.04, 1.04, 1.05), the world's totals exact, the owner's slope row, lowest 1 %, spectrum at sea and at d/2. Missed: own outlines interior on land 1.103, 1.21, 1.25 (1.10); false relief 1.28, 0.72, 1.09 % (0.5); highest 1 % on seeds 1 and 2 (-405, -581 m; 300); spectrum at d on land on seeds 2 and 3 (+0.096, +0.098; 0.08); 90 % slope on seed 2 (0.879; 0.9).
- Cause of the false relief: the blend gives 1.2 to 1.6 % less land, 4 to 5.5 % lower; the exact land volume then lifts all land by 6 to 7 %. The base itself has none. T42 heights against today 365, 361, 388 m rms; 3.4 to 3.8 % of the globe changes between land and sea.
- Two amendments after the code review and before any map (erosion holds the means of the map that enters it; a third Earth map for the texture fit): checked, both concern the working of the method, no limit.
- Pictures: hexagons gone at all places, no straight step any more; some coasts frayed into short teeth, saw-toothed flanks on seed 3, dimples on the plains stay. **The switch-over is the owner's, on the pictures.** Question **421** to the advisor: what to advise them.

**421, advice of the advisor, 30 Dec about 19:33 (verbatim; the owner decides):**
> I looked at tiles_round3_side_by_side.jpg. My eye: round three is better than today in every panel (no hexagon outlines, no straight step, ranges and coasts wander), and it is still far from Earth; what now stands out is the even dimples and, on seed 3, the saw-toothed flanks.
>
> My advice to the owner is your a: take round three as the way --fine is made, recorded as NOT PASSED with every miss named and no limit moved, no fourth round. Grounds: today's map fails the same rows far worse where they can be compared (edges 1.9 to 2.1 against 1.0 to 1.05), the misses that remain are of a milder kind (plateaus a little too high, not steps in the wrong place), --fine is not the default and the finer coasts stay off, and pieces b, d, e need one base. Then the coast specks, then the plains, as you lean.
>
> To say to the owner with it, in plain words: the one-tile lakes and islands lost (6, 2, 1 lakes; 4, 8, 8 islands); the highest land 400 to 580 m lower on two worlds; all land lifted by 6 to 7 % by keeping the land volume exact; the climate model's view differs from today's map by the printed T42 numbers of this round (give them the measured ones, not the stand-in of 418). And that the plate rules, which they have allowed, will change every world again, so this base is checked once more on the new worlds, by the same rows.
>
> One thing I would not do: tune away the 6 to 7 % lift now. It comes from holding the land volume exact; if it is to go, that is a choice between "exact volume" and "exact tops", and belongs with piece b (the sea level that keeps the water), decided there with numbers.

**30 Dec 19:37, the tuning's start run is prepared, NOT started** (branch `tuning-start` eed1f0d, #202; plan frozen, fc0ba45). Checked by me: the pull request only adds files (four cases, run script, limits, tools); both cases of each pair differ in the smoothing decision alone; the three repairs are on in all four. Trial: restarts accepted, every field there; T42 163 min a year, T21 1.1 h a year; limits tool HOLDS on the long test's years and catches 76 made-up breaches. Expected 8 to 10 h, 9 GB, 6 threads.
- Confirmed, before any number: "more steps above Courant number 1 than with 2.4 h" at T21 counts the left-out year too (the stricter reading); the count of the judged years alone is printed beside it.
- **Merge order: #202, head eed1f0d, merge commit, keep the branch** (cases and tools, no default; coordinator's decision under the owner's approval of the tuning).
- Start: 31 Dec 08:00 unless the owner says earlier. Command, in `tcm-wt-screen`: `setsid nohup bash cases/bench/tuning/run.sh start >> out/tuning/start/start.log 2>&1 < /dev/null &`; `status` and `stop` in place of `start`.

**30 Dec, #202 merged: main 3808998, its own check passed.** No merge order open.

### 30 Dec 2026, 22:41: the owner's decisions of the evening and the plan to 16 January, through the advisor (letter)
> Background. The owner asked for a plan to about 16 January that reliably does as much as possible in that time, read it and said: hand it over. The tuning approved tonight is NOT changed or delayed.
>
> The owner's decision: yes to all licences that only require attribution; all others follow the advisor's recommendation; the plan is handed over to the coordinator.
>
> What that settles, each as I had put it to the owner:
> 1. Licence, question 403, both parts: yes, as far as the licences only require attribution (RRTMGP data, BSD 3-clause; the continuum of Mlawer et al. 2024, CC BY 4.0, as your worker's design reports them). My two conditions, which the owner took with my recommendation: the worker quotes the exact licence lines from the files themselves before anything derived is committed, and a notice file with the credits (and "changed by us" for the continuum) goes into the repository with the table. If a file turns out to ask for more than attribution, that part comes back to the owner. The old AER/HITRAN tables are untouched by this: they stay on their branches, nothing to main.
> 2. The own radiation table starts now, beside the tuning, not after the start run: stages B and C1 (11 to 21 h of work, 25 to 55 machine hours as designed). Its pass rules are written before its numbers. Fixed date for the verdict: 8 January. Late or missed means out; the date does not move. Switching it on by default stays the owner's.
> 3. Tidally locked planet (item 1): letter F of 29 December is reopened in a bounded form. One worker, one day, saved files and reading first, a short list of causes each with its test. Plus the test of the new lead for items 1 and 7: the gentler smoothing at T21 (storms no longer at 0.11 to 0.13 of T42's energy). Information only; the owner's word that no planet test counts with the new T21 value until they agree stands.
> 4. Tiles, round three: yes, it becomes the way --fine is made, recorded as NOT PASSED with every miss named, no limit moved, no fourth round; then the coast specks, then the plains (your a, my 421). --fine stays off by default, finer coasts stay off.
> 5. Start of the first long tuning run: I gave the owner no recommendation beyond "a few hours make no difference"; if they have answered in your window, that holds. If not, start when the preparation is done.
>
> The calendar (new; today's plan had no end dates):
> - 31 Dec to 4 Jan: the tuning as approved. Beside it on workers' time and few threads: the table; the item 1 search; and a PRICE for a vegetation side line (what of PV can be built and tested against a fixed climate without the machine; what exists already). Only the price: the owner decides on starting it.
> - 5 to 7 Jan: all planet tests once on the tuned model at T21, as information, with the smoothing lead for items 1 and 7; the table finished and judged.
> - 8 Jan: table in or out; the owner sees the whole picture (which items still fail, and why).
> - 9 to 13 Jan: only if the table is in: the second tuning by the same frozen plan. If out: reserve, to react to what the tuning and the planet runs showed.
> - 14 to 15 Jan: the planet gate judged once by the frozen rules. Whether P7 is judged then is the owner's word (letter F said "not now"); bring them that question on 8 January.
> - to 16 Jan: hand-over document (state, known faults with cause or "unknown", rules for what follows, open decisions), and the licence reminder on the old tables.
> - Beside all of it, few threads: the world generator (specks, plains, then the plate rules under the owner's three conditions).
>
> Known risks, as told to the owner: the table's odds are about two in five; if it goes in, the second tuning ends in the last days of the plan; items 1 and 7 may stay unexplained; the shared machine slows the tuning a little. If the side work would slow the tuning by more than about a tenth, the tuning goes first: say so and I tell the owner.
>
> Unchanged: everything you still show the owner before it happens (switching on for good, #65, unsealing, deleting, runs over 24 h, outside contacts).

**Coordinator, 22:50, how it is carried out and what I told the advisor:**
- **Licence:** the yes covers RRTMGP's data (BSD 3-clause) and the data file Zenodo 10909710 (CC BY 4.0). It does NOT cover the paper Mlawer et al. 2024 itself, which is CC BY-NC: numbers read from the paper or its curves stay local as under 407. The strengths must therefore come from the data file; if they can't, stage B stops and it goes to the owner.
- **First push of anything computed from either source** only after the worker has quoted the licence lines, the notice file is there and I have checked both, and the owner has confirmed it in my window: a public push can't be taken back.
- "Stages B and C1" with 11 to 21 h is the price of ALL stages of the design (B to F); B and C1 alone are 2 to 4 h of work and under 2 machine hours. I take the letter as: all stages, with the design's gates and stops, verdict 8 January.
- **Lead for item 1:** at T42 the 12 h smoothing was read on 28 Dec (question 328): "not shown". So the lead concerns T21 only, and item 1 is judged at T42.
- **Tight spots of the calendar, to be priced by 3 January:** the free-ocean run (30 h) belongs to the tuning and may reach into 5 January; machine hours of all planet tests at T21 (5 to 7 Jan) and of the gate at its judged grids (14 to 15 Jan) aren't known yet.
- **Tiles:** round three becomes the way `--fine` is made, recorded as NOT PASSED. Then specks, plains.
- P7's judging: question to the owner on 8 January.

### 30 Dec 2026, 22:46: two owner's decisions through the advisor (letter)
> I put both to the owner as written below, and they agreed to both. On the paper: its licence concerns redistributing the paper, which is not done; results published in it may be used.
>
> 1. The paper (CC BY-NC) and the table.
>  - Methods, formulas and values published in the paper may be used for our table, with the citation. That is using a scientific result, not redistributing the paper, and it is what CLAUDE.md already asks for every published scheme (fetch the paper, transcribe its constants with the citation).
>  - No text and no figure of the paper is copied into the repository.
>  - Where the data file (Zenodo 10909710, CC BY 4.0) holds the same numbers, the file is the source, with its credit and "changed by us".
>  - If the table would need a large block of numbers that exists ONLY in the paper and not in the file, that one case comes back to the owner before it is committed.
>  So stage B does not stop merely because a strength has to be taken from the paper's formulas. Your one confirmation by the owner before the first public push stays as you planned it.
>  Unchanged: AER and HITRAN material; nobody contacts the authors.
>
> 2. The first long tuning run starts tonight, as soon as the preparation is done, not at 08:00. The machine stays on overnight.

- Carried out: this replaces my reading of 22:50 that no number of the paper may be used. Told to the table's worker. The owner's confirmation before the first public push stays.
- The start run starts by itself late in the evening, at 01:00 at the latest; until then only light work.

**Question 422 (30 Dec, 22:55), to the advisor on the owner's word:** may our own radiation table, made from RRTMGP's data and the newer continuum, be pushed to the public repository once licences are checked and credits are in place? Until answered: nothing computed from them is pushed. Needed by about 5 January.

**Question 423, stage B of the radiation table, 30 Dec:** derivation test 1 missed in the band 1080-1180 cm-1 (self 0.674, limit 0.68; foreign 3.2 times, limit 4 to 6), tests 2 and 3 met; the paper's own curve at 1150 has 0.66. No column was read. **Answer of the advisor (verbatim):**
> Yes: go on with the strengths unchanged; test 1 recorded as MISSED in 1080-1180 cm-1, its limits and its text left as written. Grounds as you give them: the test compares against the paper's rounded words, the paper's own curve at 1150 (0.66 and 2.7) is the better source and agrees with the strengths, tests 2 and 3 hold, nothing of P1 to P7 moves, and it was asked before a column was read.
> Two things into the record with it:
> - how each of the about 33 numbers was read off the curves (by what means, and the reading error per number as the worker estimates it), since they are read from figures and not from a table. If the reading error in the missed band is of the size of the miss (0.674 against a curve value of 0.66), say so in one line.
> - that the first step from the data gives 0.61 in that band, "further the same way": so the miss points away from the rounded words, not toward a misreading.
> No public push of any of it before the owner has answered 422.
>
> For 422 I tell the owner both added facts: the strengths are about 33 numbers read from the paper's figures 2d, 3 and 4 (values used with citation, which they allowed; no figure copied), and the authors' script inside the CC BY 4.0 record carries an AER ownership line, from which nothing was copied.

**30 Dec, 23:00, prices to 16 January read** (`prices-to-16-jan` d85a73d, estimates from measured speeds): planet round at T21 on 5 to 7 Jan 25 to 31 h, fits; the gate on 14 to 15 Jan 56 to 71 h of 48, **does not fit**; with the table in, not in any form. Item 2 at rotation x4 27 h (owner's word). 6 to 8 h of preparing work are missing (item 5's ice key, cases of 2 and 9, rule texts). Vegetation side line V1 to V5: 6 to 9 h of work, 1 to 2 thread-hours. **Question 424** to the advisor: items 1, 2, 9 judged early (untouched by tuning and table), the owner asked on 5 January. Vegetation: asked of the owner.

### 30 Dec 2026, about 22:55: the owner answers 422, publishing the radiation table: way a (letter of the advisor)
> The owner (30 Dec, late evening): way a, as recommended.
>
> Way a: once the licence texts are checked and the credits are in place, the table may be pushed to a branch of the public repository when it is built, and to main if it passes on 8 January.
>
> What the owner heard before answering: the facts of your 422; that the strengths are about 33 numbers read from the paper's figures 2d, 3 and 4, used with citation, no figure copied; that the authors' script inside the CC BY 4.0 record carries an AER ownership line and nothing was copied from it; that this is not legal advice.
>
> What the yes rests on, so these are conditions of every push: your four checks (licence lines quoted from the files, the notice file with the credits and "changed by us", the source of every strength recorded, no text or figure of the paper), and nothing from the script with the ownership line in what is pushed. If a check fails or a file asks for more than attribution, no push, and back to the owner.
> Unchanged: switching the table on by default is the owner's; the old AER/HITRAN tables stay on their branches, nothing to main; the merge to main goes through the merger as always.

**Question 424, the planet gate and the calendar: answer of the advisor, 30 Dec (verbatim):**
> Thank you for pricing it before the dates were leaned on. My advice:
>
> a. Agreed in principle: items 1, 2 and 9 are touched neither by the cloud constants nor by the table, so nothing is gained by waiting for either. Two cuts, though, before 44 to 55 hours are spent:
>    - Item 2 is MET today and is the largest part (27 to 41 h). Say first what has changed for it since it was met (the energy repair, the smoothing if the owner lets 12 h count, the step) and whether a full repeat is needed or a shorter run by a rule written before can show it unmoved. A met row repeated in full only because the calendar had room is the first thing I would drop.
>    - Item 1 failed with its cause unknown, and 12 h at T42 gave "not shown" on 28 December. Judge it anew only if the one-day search or the T21 round gives a named reason to expect another result; else its verdict of today stands and the hours go to item 9 and the reserve.
>    Item 9 (NOT MET today): yes, early.
> b. Agreed: the owner is asked on 5 January, not on the 8th. These are the owner's, all three: whether P7 is judged now (their letter F said "not now"), which smoothing counts for the planets (their word of 30 December: none with the new value until they agree), and a single run of 27 h. Bring them with the T21 round's first reading if it is there, and with what a perfect round can and cannot reach (your point 4), in plain words: no pass of P7 is possible in January whatever the runs show.
> c. Agreed, and it is the right way round: the date is not bought by shorter runs. If the table is in, items 3, 5 and 7 are judged after 16 January by the same frozen rules; the hand-over document names the rules, the cases and who reads them.
> d. Agreed: point 5 starts on 1 January with one worker; no number-dependent rule is written after the T21 round has been read. The ice-brightness key of item 5: off by default, and its value from the paper, not fitted.
> e. Agreed: if they collide, the tuning goes first.
>
> Vegetation side line V1 to V5 (6 to 9 h of work, 1 to 2 thread-hours, no coupled run): my advice to the owner is yes, as yours. One worker, one thread, nothing switched on, and its numbers on the untuned start state are marked as such.
>
> To the owner now I say: the gate as a whole cannot be judged by 16 January; three items can be judged early, three wait for the table's verdict, and two are held; and that you will ask them the three questions on 5 January.

**30 Dec 22:52, THE TUNING'S START RUN HAS STARTED** (three lanes, 6 threads; seen computing at 22:55; folder tcm-wt-screen, `out/tuning/start/start.log`). Expected end 31 Dec about 07:00 to 09:00.

### 30 Dec 2026, late evening: the owner allows the vegetation side line V1 to V5 (letter of the advisor)
> The owner said yes (30 Dec, late evening).
>
> What I had described to them, so the yes covers exactly this: V1 to V5 against a fixed climate, 6 to 9 hours of work, one worker, one thread, 1 to 2 thread-hours; nothing switched on; no coupled run; the switch that holds a given cover off by default; the missing cases for the later steps prepared. Steps 8 to 10 themselves stay paused until the tuned Earth is there. Numbers made on the untuned start state are marked as such. A new stopping rule for the map (V3), if one follows, is the owner's.
> The owner also heard the changed calendar of 424 and agreed with it; the three questions of 5 January stay theirs to answer then.

**30 Dec about 23:00, the notes.** The owner asks for a clean-up if one is needed: all necessary information kept, navigation made easier. Measured: this file has 15,629 lines and 1.7 million characters in 213 entries; nobody reads it in full any more, though CLAUDE.md asks for it. **Needed.** Done now: STATUS.md rewritten to one page, the old one kept unchanged beside it. Planned at a quiet point (after the start run is read): this branch into main by a documents-only PR, then one worker moves the closed entries unchanged into `docs/progress/` with an index of one line each and a page of what holds now; a script proves that no line is lost. The changed reading rule (CLAUDE.md) and archiving before a milestone closes (SPEC.md §10 item 10) are asked of the owner.

**30 Dec about 23:00, owner, on the two rules of the clean-up: yes to both.** So with the clean-up: CLAUDE.md asks for the front page, the index and the entries of one's own task instead of the whole progress file; SPEC.md §10 item 10 lets finished entries go to the archive at any time, unchanged.

**30 Dec, item 1, the one-day search read: OUR CASE CARRIES A CONSTANT TEN TIMES TOO LARGE** (`item1-search` 40761ed, docs/plans/investigation-item1.md). The gray formula's p1 was taken from the submitted manuscript (arXiv:1001.5117v1: 980 Pa); the PUBLISHED paper (JAMES 2, Art. 13, p. 3) prints 98 Pa. Both texts opened by the coordinator: true. So `tau_q` should be 0.1001, not 0.01001; vapour in our item 1 is ten times too transparent, in every fast and slow run, the slow one marked MET included. Both versions of the paper show the same runs, so one value is a misprint; a hand calculation of the slow night gives 246.2 K with 98 and 237.0 with 980 Pa (paper about 250); by its own limit (247 to 253) "does not decide". The whole night side is too cold (fast -12.8 K below 70 degrees), not only the pole. No run made. **Question 425** to the advisor: correct the case (ruling 6 of 22 Dec forbids further changes, CLAUDE.md says the paper wins), the marking of slow MET, the information run.

**Question 425, item 1's constant: answer of the advisor, 30 Dec (verbatim):**
> A good find, and exactly what the one day was for. Thank the worker, also for saying that their own hand test "does not decide" by the limit they had fixed.
>
> 3 first, because it is mine: yes. The information run as proposed (one change, 1000 days from day 4000, first 500 left out, limits of section 6.1 as written), T21 and T42, after the tuning's start run has ended and before the next tuning runs. As a SECOND case file beside the old one; the old case and its results are not touched by it. The hand test stays recorded as "does not decide".
> And yes: every other planet case is checked once against the PUBLISHED version of its paper, reading only, one worker, before 5 January: each constant with page and line, and which version our case was written from. Say also for each case whether a preprint exists that differs.
>
> 1 and 2 are the owner's, and I advise yes to both:
> 1. Correcting the judged case to 98 Pa. It undoes ruling 6 of 22 December and it changes a case on which a row was judged, so it reaches back; I will not do that in the owner's place. My advice to them: yes. CLAUDE.md says the paper wins, the published text is the paper, and this is a transcription from the wrong version, not a knob turned after a result. Old results stay beside the new, marked with the constant they were made with.
> 2. The slow case: marked "met with a wrong constant, to be judged again", not left as MET. My advice: yes. A row is met by the published case or it is not yet judged.
>    With the same question I put to the owner what the new judging would be: fast and slow from the start with everything the published version prints (slab 5 m, step, mixing ratio), about 15 to 17 h side by side, and the one kept difference (the 0.22 in the sunlight, with its reason) named as such. Whether and when that judging runs is part of the questions of 5 January; the information run comes first and tells whether the pole of the fast planet moves.
>
> Until the owner has answered, nothing in the judged case or in the record of MET / NOT MET is changed.

**30 Dec 23:05, vegetation side line, V1 to V3 read** (`vegetation-side-line` 9773ead, docs/plans/vegetation-fixed-climate.md; limits 0e9e09c pushed before the numbers; logs and figure opened by me; UNTUNED model, plants without effect on the climate):
- **V1 "they return":** with rain form 3a (two years) desert 10.9 % of the land (reference 11.7; without it 1.6), 74.8 % of the reference's desert found, map score 68.2 % (61.0). Partly for a wrong reason: Sahara too dry (35 mm a year, observed 54), desert too far south, none in inner Asia. With 13 % more rain still 71 %.
- **V2 "the rule can do it":** observed climate 74.1 %; the rain decides. The rule itself draws too much forest (61 % against 44).
- **V3 "weather alone":** two-year means of unchanged plants differ by 0.056, the coupled jumps moved by 0.049 to 0.056: ratio 1.07. "Largest change < 0.01" can't practically be met (about 65 years for the land mean alone, estimated).
- **Proposed only, the owner's:** a stopping rule on the mean of all years since the second jump (at least 8 years; last two years move the land mean by less than 0.015; halves differ by no more than weather), with a new key, off by default. Its numbers were chosen after the reading and must be fixed anew before the tuned run. Brought to the owner before the map run on the tuned Earth, not now. V4 and V5 go on.

**30 Dec 23:32, item 1: the information run with 98 Pa is prepared, not started** (`item1-search` e7820b2). Checked by me: against the old cases only `tau_q`, length, start of the means, output and texts differ. Starts when the tuning's start run has ended (6 threads; T21 0.7 h, T42 3.6 to 5.5 h).
- **Fixed before any number:** the limit "halves of the last 500 days within 0.3 K" fails by weather alone in 7 (T42) to 15 % (T21) of old windows. If ONLY this limit fails at T42, the run goes on once by 500 days and the last 500 are read, the same limits; if it fails again, "not read". T21 is not extended; it decides nothing.
- **All other planet cases against the published papers** (docs/papers/published-versions.md): **no other wrong constant**, item 2's MET not touched. Open remainders: item 7 only against the accepted manuscript; item 6's albedos at three sunlights stand only in the arXiv table; two errata of item 4's paper not read (our rule uses neither quantity).

**30 Dec 23:37, merge order: #203, head e10159f** (`world-tiles`: `generate --fine` in round three's form, NOT PASSED with every miss named; `--fine` and the finer coasts stay off; old form by `--fine-form cells`). Decision of the owner through the advisor, 22:41. Checked: green, mergeable, no line of progress.md removed, worlds without `--fine` byte-identical (worker's measurement and test). Merge commit, keep the branch.

**30 Dec 23:37, coast specks (piece a), form and limits approved by the coordinator** (`coast-specks` ddb9265, section 8g): counts per 1000 km of smoothed coast against Earth's; upper limits 1.25 times Earth's as in the plan of 29 December, lower ones half; texture near sea level gets the size measured on Earth away from steps (53 to 90 m instead of 159 to 215). **The limit for teeth stays at 1.25** though the base alone nearly fills it (2.32 of 2.382 on seed 3): a miss is then the base's and is recorded as such. No counts used for fitting, one form, one round on seeds 1 to 3.

**30 Dec 23:43, own radiation table, STAGE B READ ONCE: the moist rows are met, the stop is not reached** (tcm-wt-lwtable, local commit f4fd385, not pushed; raw output opened by me). All other parts met except P3: the same 3 of 42 rows at every CO2 amount, because the published table has no vapour in 11 of 16 bands above 99 hPa (cause looked for after the reading). **Question 426** to the advisor: may stage C1 carry the vapour absorption on upwards there, nothing fitted?

**Question 426: answer of the advisor, 30 Dec (verbatim):**
> Good news first, and I tell the owner so: the moist rows are met with the newer continuum (+0.01 and +1.36 where +4.4 and +9.0 stood), which was the reason the design gave for the whole table.
>
> Yes: C1 may carry the table's own vapour absorption from just below 99 hPa upward in the 11 bands that have none, lines falling with pressure, continuum with density. Nothing fitted; no row, limit or stop moves; method and tests written before computing; C1 read against its stop with it included. It is not a knob: the published table leaves it out because Earth's stratosphere is dry, and a general model cannot.
> Your two conditions hold, and I add two:
>  a. Earth's rows not worse beyond their limits, and the change on dry columns printed (expected: nothing).
>  b. Disclosed in the record as a cause found AFTER a reading of the seen columns; the sealed columns judge it for the first time. Unsealing them stays the owner's word, as always.
>  c. "Lines falling with pressure" is a rule of thumb for line wings, not for line centres, which get stronger per molecule as pressure falls. So write down, before computing, down to which pressure the carried absorption is meant to hold, and check it there against line by line on a column that was not used to find the cause (one moist upper-air profile between 99 and about 10 hPa will do, from the seen set if no other exists, named beforehand). If it holds only down to some pressure, that pressure becomes part of the table's stated range.
>  d. P3 stays recorded for stage B as MISSED in 3 of 42 rows, with the cause; C1's result is a new reading, not a correction of B's.
> The one row missed in P1 ("nothing baked in"): as designed, to be cured by adding gases singly; if it is still missed after that, bring it.

**Question 427 (radiation table, C1: more than 128 terms in between), 30 Dec, as asked by the coordinator:**
> The frozen rule says "C1, gases added singly, 128 terms". Asked before any seen column is read in C1; method and tests committed (longwave-table-stage-c1.md, local).
> Why: the published table sorts its terms anew for every mixture of two gases. Its own numbers, without any column, show that adding vapour and CO2 term by term gives up to 2 to 3 times too little absorption in weak terms (500-630, 700-820, 1180-1390 cm-1).
>  a. the design's words: 128 terms, simple adding;
>  b. every term of one gas paired with every term of the other inside a band (random overlap, a usual assumption): about 1100 pairs, which C2 then shrinks. Final sizes 32, then 48, rows, limits and stops unchanged.
> The choice would fall on 200 made-up training columns against the full renewed table; only the one taken is read on the seen columns, once.
> I recommend yes. The final table is what is judged, and its size does not grow. Conditions: the measure that decides between a and b is written down before the training columns are computed; the deviation from "128 terms" is named in the result; a's training numbers are printed beside b's; random overlap is itself an assumption, so its own error against the full table is printed per band; if b's pairs make C2 too slow for the calendar, the date holds, not the table.
> Correction to 426: vapour is missing above 99 hPa in 10 bands, not 11; the eleventh (2250-2390 cm-1) has none anywhere and stays as it is.

**Answer of the advisor (verbatim):**
> Yes, with your conditions, all of them: the deciding measure written before the 200 training columns are computed; the choice made on the training columns only; only the one taken read on the seen columns, once; the deviation from "128 terms" named in the result; a's training numbers printed beside b's; the error of the random-overlap assumption against the full table printed per band; and if the pairs make C2 too slow, the date of 8 January holds, not the table.
> Why I take it as mine and not the owner's: "128 terms" names the size of a stepping stone, not a pass row. What is judged (final sizes 32 then 48, rows, limits, stops) is untouched, and it is asked before any seen column is read.
> One addition: the training columns must span what the table claims to serve (CO2 from zero to 1 %, dry to very moist, 0.3 to 3 bar), since the choice between adding and pairing depends on which gas dominates a band. Say in one line how they were drawn.
> Correction to 426 noted: 10 bands, not 11; I tell the owner.

**30 Dec, #203 merged: main 3d342a4, its own check passed.** It also adds three TEXTURE rows to docs/tuning.md (relief texture fitted on Earth, one per round): part of the form, seen by me before the order. No merge order open.

**Question 428 (radiation table, C1 missed its test on training air; one repair?), 30 Dec, as asked by the coordinator:**
> No seen column read. Text committed before computing: "test 4, training air, rms of outgoing and downward heat against the full renewed table, 1.0 W/m2; if a test fails: stop and report". Result on 300 columns (CO2 0 to 1 %, 0.3 to 3 bar, dry to 316 kg/m2): form a (128 terms) 1.88 out / 4.47 down; form b (1140 pairs, taken by the measure written before) 1.21 / 2.08. MISSED. Tests 1, 2, 3, 5 met. Vapour above 99 hPa: each term's own slope taken (0.018 against 0.022 in transmission); how far up it holds is not checked yet.
> Causes, looked for on training air only:
>  1. shown: nitrogen at 250-500 cm-1 is paired with vapour as if independent; put into the vapour's own term: 1.12 / 1.52, on a second draw 1.13 / 1.71;
>  2. not established: above 1000 ppm CO2 the downward error is 2.55, below 0.68; mostly 820-1080 cm-1, where CO2 is a side gas; guess: taken at the wrong mixture point.
> The worker proposes: repair the method ONCE (nitrogen; CO2 at 820-1180 when its cause is shown on the two draws already used), committed first, then test 4 once on a FRESH draw (seed 20270101), limit still 1.0; met: go on; missed: stop.
> I recommend yes. It is work on training air, which is there for that; the limit stays; the fresh draw keeps the test honest; nothing judged is touched. Conditions I would set: the repair of CO2 has a cause shown, not a factor fitted; the first miss stays recorded; only this one repair, a second miss at test 4 ends the line and is brought to the owner with the date of 8 January; the few very moist columns (13 above 40 kg/m2) are raised to at least 40 in the fresh draw, since the moist rows are the table's reason.

**Answer of the advisor (verbatim):**
> Yes, with your conditions, all of them: the method repaired ONCE; the nitrogen repair as shown; the CO2 repair at 820-1180 only with its cause shown on the two draws already used, not a factor fitted, and left out if no cause is shown; the repair committed first; then test 4 once on the fresh draw (seed 20270101), limit still 1.0; the first miss stays recorded; the fresh draw with at least 40 very moist columns, written before it is drawn.
> Why it is in order: training air is there to work on, no seen column has been read, and a draw the method has never met keeps the test honest.
> On "a second miss ends the line": a second miss stops the work and comes to the owner with the date of 8 January, yes. But say then, beside the number, what the miss would mean for the rows that are actually judged: test 4 and its 1.0 are the worker's own yardstick on the stepping stone before the shrinking, not one of P1 to P7. The owner should decide the end of the line knowing that, not on the yardstick alone.
> Still owed from 426, before C1 is read on seen columns: down to which pressure the vapour carried upward is meant to hold, and its check there.

**31 Dec, early, coast specks, the one round: NOT PASSED** (`coast-specks` 5cf2ee4, section 8g "measured"; seeds miss 3, 5 and 4 rows, no limit moved; the base alone meets every coast row). Better: ponds -29 to -42 %, teeth 2.85 / 3.35 / 3.36 (limit 2.38; were 3.16 / 4.31 / 3.59). Not better: islets 0.82 / 0.99 / 1.09 (limit 0.56), since 59 to 70 % of them stand on ground deeper than 500 m, where the old texture table (560 to 880 m rms) still applies. Same cause as at sea level: steps mixed into the texture's size.
- **Coordinator's rulings:** (1) `--near-sea` stays off, a trial key, no pull request of its own; it goes into the plains piece. (2) The plains text may cover all heights: texture measured on Earth away from steps in place of the old table, also on the sea floor beside continents. A new form with its own text and limits, brought to me before building. (3) The count of one-pixel teeth stays as it is (same for Earth and ours; the limits rest on it); the words are made exact.

**31 Dec, early, radiation table: C1 MISSED ITS TEST 4 A SECOND TIME; stopped, goes to the owner (question 429)** (tcm-wt-lwtable, local commit 0a62ca0). Fresh draw: 1.17 outgoing, 1.66 W/m2 downward, limit 1.0; no seen column read. As information, announced beforehand: line by line the published table is off by 1.76 / 4.41 on the same columns, the new form by 1.83 / 4.15, so the yardstick is itself worse than the limit. Ways: A end the line; B record the miss, do the two owed checks, read the seen columns once, C1's frozen stop decides, any miss ends the line. Coordinator leans to B. Answer needed by the evening of 1 January.

**Question 429: advice of the advisor to the owner, 31 Dec (verbatim; the owner decides):**
> My advice is B, as yours, and I say why in the owner's terms: the test asked "is the combined form as good as the full table", and the answer is no by 0.17 and 0.66. But the numbers announced beforehand show the full table is itself off the exact calculation by 1.76 and 4.41 on the same columns, and form b by 1.83 and 4.15: against the truth, b is about as good as the table it was measured against. The judged rows are against the truth. So the yardstick answered a question that is not the one the rows ask, and one reading of the seen columns under C1's frozen stop answers the right one for an hour or two of work. No judged rule moves; test 4 stays recorded as missed twice; any miss of the stop ends the line.
> What I will also tell the owner, against B:
>  - a test written beforehand is set aside after two misses. That is only in order because it is not a judged row, because the reason is in numbers that were announced before the draw, and because what follows is stricter, not looser (the frozen stop on the seen columns, read once).
>  - b is NOT better than the table everywhere: at 20-40 kg/m2 the outgoing heat is 3.27 against the table's 1.27 (10 columns). That is the range where today's scheme and the earlier attempts failed, and it speaks for your worry about the two narrow rows.
>  - shrinking 826 terms to 48 adds its own error, and the odds are now below two in five; your one in four as a guess.
> Conditions for B, please: the check of how far up the carried vapour holds, and the code review, are finished BEFORE the reading; the reading is made once; nothing is changed between this message and the reading except what those two checks force, and such a change is named.
> If the owner chooses A, the hours go to the planet runs and the reserve, and items 3, 4 and 6 are recorded as waiting for a radiation scheme that does not exist yet.

**31 Dec, plains piece: text approved by the coordinator, one round may be built** (`coast-specks` ccafa4d, section 8h). Measured: Earth's land has calm and rough regions (rough over calm places 16.4, land flatter than 1 in 1000: 28 %); our maps today 2.6 to 2.8 and 1.4 to 2.4 %: the same bumps everywhere; the base alone is too contrasted (42 to 81; 51 to 64 %). Best teller of roughness on Earth: height differences to neighbour tiles of the same crust (58 % of the variance on continents). Form: texture adds only what the base lacks against a law fitted on Earth, in patches; land and sea, all heights; the old table, both factors and `--near-sea` drop out.
- Ruled: (1) the round starts although the owner's row for the median land slope is EXPECTED TO MISS on seeds 2 and 3 (about 0.0012, floor 0.0022: their plate history makes that land so flat). The rule is not changed; a miss is recorded, and the cause goes to the plate-rule piece. (2) Outline and spectrum rows stay. (3) Trial key, off. One round, no second.

**31 Dec 01:35, plains piece, the one round: NOT PASSED, but every new row for plains is met on all seeds** (`coast-specks` 4469abe, 8h "measured"; two pictures opened by me). Flat land 26 / 40 / 41 % (Earth 28, today 1.4 to 2.4); islets 0.31 / 0.43 / 0.54 met. Missed: teeth, notches (better than today), ponds 0.63 / 0.55 / 0.54 (limit 0.25; worse than today on seeds 1 and 3), winding on 2 and 3, median slope on 2 and 3 as expected, on seed 3 also the spectrum at tile width and the lowest 1 %. Key `--plains`, off. Cause of the ponds: the law knows height differences, not height. **Question 430** to the advisor: height in the law as a next piece, the owner asked about the switch-over after it, and new seeds beside the old three.

**Question 430: answer of the advisor, 31 Dec (verbatim):**
> Read: your message, section 8h, plains_new_seed2.jpg (looked at: the new panel has Earth's calm plain where today's has knobs everywhere; a handful of ponds remain on the low ground).
>
> a. Height in the law, text first, one round: AGREED. Four things the text should say before anything is built:
>    1. What "height" is measured from. It must work on a world with no sea or another sea level, so name the reference (the world's own sea level where there is one, else what?) and say so plainly. No Earth metre threshold.
>    2. The constants are fitted on Earth's map once, as in 8h, and logged in docs/tuning.md. Not adjusted on our seeds afterwards.
>    3. Expected numbers for ponds, teeth and notches written before the round, as in 8h. Ponds is the row this piece exists for: if ponds are not better than today on all three seeds, the piece is recorded as not having done its job, whatever else it met.
>    4. State what it is NOT expected to mend: the knobs without direction, and whether the smooth high plateaus should improve (higher ground rougher) or not. So that nobody reads them as surprises afterwards.
> b. Owner asked about the switch-over only after that round, with both pictures: AGREED. --fine is off by default, so nothing is lost by waiting a day. I will tell the owner today what the plains round showed, as information.
> c. Then sea level (piece b) with the 6 to 7 % lift, before the plate rules: AGREED. The owner's three conditions on the plate rules stand unchanged.
>
> New seeds: AGREED, and I would be stricter than "the rounds after this one":
>    - Name the new seeds now, in the plan, before the height round runs (three is enough; say which).
>    - From the height round on, print every row for the new seeds beside the old three.
>    - The judged rows stay on seeds 1, 2, 3 as written; the new seeds are information. If you want them to judge, that is a change of the pass rule and goes to the owner with my advice (I would say yes).
>    - If a row is met on the old three and missed on two of the new three, say so in the first line of the report, not in a table.
>    - The limits come from Earth and the law's constants from Earth, so the danger is not in the numbers but in the choice of forms; that is why the new seeds must not be looked at while a form is being chosen.
>
> Recorded as you wrote it: plains piece NOT PASSED; three rows met for the first time; ponds worse on seeds 1 and 3; seed 3 two new misses.

**31 Dec, vegetation side line V4 and V5 done** (`vegetation-side-line` 1239c13, CI green): switch `[vegetation] coupling = "fixed"`, off by default, everything bit-identical without it; runs of steps 8 to 10 prepared with the winner's settings, the stopping rule and the owner's yes left open. Water closure in 3-day windows up to 1.6e-3 mm/day (limit 1e-3 for longer runs), both signs, not explained. No number of V1 to V3 changed by the review. PR to be opened; the side line then rests. The same worker prepares the planet tests of January (424 d): text first, checkpoint.

**31 Dec 01:45, height in the law: text approved, one round** (`coast-specks` b8aad33, section 8i; answers the four points of 430). Height is taken from the world's own sea level, only as height over regional relief; constants fitted once on Earth's map. Expected and written before: ponds 0.30 / 0.24 / 0.27 (today 0.280 / 0.668 / 0.347, limit 0.253), so the deciding row is a toss-up on seed 1; teeth missed on all, median slope missed on 2 and 3. Right not to take the smaller L that would have fitted the ponds.
- Ruled: (1) a world without a sea gets the law without height: accepted, stated as a known limit of the method, not as physics. (2) The round starts although seed 1 is a toss-up; the rule for the ponds is not softened: not better on ONE seed means the piece has not done its job. (3) New seeds 401, 402, 403, printed, made after the freeze.

**Question 431, rules before the T21 round of planet tests, 31 Dec, as asked by the coordinator:**
> Text pushed before any code: tcm-wt-prices, branch planet-tests-january 45fbad1, docs/plans/planet-tests-january.md, section 6. Estimated 29 to 43 h of 72.
> A. Item 7 from labelled copies of its old end states (energy repair set in the record), though ruling 323 forbids benchmark runs from such copies. A new start costs 12.4 h a tilt and 23.5 degrees would not settle. I would allow it for this INFORMATION round, ten years left out in between, named in every table.
> B. The ends of these item 7 runs as spin-up of the judged ones, whatever the round shows, only if program, constants, smoothing and step stay the same and the table is out; said now, before the start. I would say yes: it is spin-up, chosen before a number is seen.
> C. Items 3 and 5 run here on their judged grid; if nothing changes, the judged runs would repeat the same bits (85 thread-hours). May this round count for them? To be said before it is read. I lean to yes ONLY under these conditions: the owner agrees on 5 January BEFORE the round is read that P7 is judged and which smoothing counts; else it stays information. If they do not answer before the reading, no.
> D. Ben 1's star: a blackbody in the judged case, BT-Settl in the protocol. Leave and name it? I would leave it here, and have the sign and size of the difference estimated by the column; if the judged row could turn on it, it goes to the owner.
> E. The error for items 2 and 9 was never written. Proposed: 95 % from the ten yearly means; a sign counts only beyond its error, else "undecided". Not looser than today's rows as I read it (it can turn a "met" into "undecided", never a miss into "met"): yes.
> G. Item 7 at 60 degrees: the case header judges five tilts, SPEC.md names four. Left out of this round (8.3 h on 4 threads), decided before the judged runs. Yes from me.
> Item 2 (your 424 a): changed since it was met: sunlight and freezing, energy repair, smoothing if 12 h counts, step, ten years instead of four. A short run can't renew the verdict. The worker advises to leave the MET with its note and spend no hours. That changes the ruling of 28 December ("judged anew at T42 and loses its pass if it misses"), so I would put it to the owner on 5 January. My own view: say it as it is, "met with an older set-up, not judged again", which is not the same as MET.

**Answer of the advisor (verbatim):**
> A. DECIDED, yes. Item 7 may start from labelled copies of its old end states in this INFORMATION round. Ruling 323 speaks of benchmark runs and stays as it is. Conditions: ten years left out in between as you write; the origin of the start state in every table and in the run record; the settling rule of SPEC 9.5.2 printed for the part that is read.
>
> B. THE OWNER'S, on 5 January, my advice yes with one condition. Using these ends as spin-up of the judged runs is in effect an exception to ruling 323 for judged runs, so I do not decide it. Write the intention down now, before the start, as you propose; that is what keeps it honest. My condition: at high tilt with ice there may be more than one settled state, and then the start state is not harmless. So the text should name one cheap guard, for example: the judged run must meet 9.5.2 on its own years, and for the one tilt where ice cover is largest the end state is compared with what the old fresh-start run gave (ice edge, global mean); if they differ beyond the yearly scatter, that tilt gets a fresh start. If you see a better guard, write yours.
>
> C. THE OWNER'S. My advice: yes under your conditions, plus two.
>    - Yours: the owner agrees on 5 January, before the round is read, that P7 is judged and which smoothing counts; no answer before the reading means information only.
>    - Mine 1: it can count only for what 424 allows. Item 3 hangs on heat radiation; if the table comes in on 8 January, this round's item 3 does not count, whatever it shows. Say that in the text now.
>    - Mine 2: the frozen rules apply unchanged (for item 5 ruling 381: "undecided, no next pair, ask"), and the runs must be the judged case files bit for bit, with the commit named before the start.
>    Nobody opens the item 3 and item 5 results before the owner's answer is in the mailbox.
>
> D. DECIDED for this round: leave the blackbody, name it in every table, have the column estimate sign and size. But the judged case differs from its own protocol, and the paper wins over the case (CLAUDE.md). So unless an earlier ruling chose the blackbody knowingly (name it if so), this goes on the list of the check of all cases against their published papers (425), and the correction of the judged case goes to the owner whether or not the row could turn on it.
>
> E. DECIDED, yes, with one correction to your reading. The rule can also turn a MISS into "undecided" (wrong sign inside its error). So write in: "undecided" is not met; in the count of the gate it stands with the not met until a longer run decides it. With that line it is nowhere looser than today. 95 % from ten yearly means: say how neighbouring years' likeness is handled (or that it is ignored and why that errs to the strict side or not).
>
> G. DECIDED for this round: 60 degrees left out. That the case header judges five tilts and SPEC.md four is for the owner before the judged runs; say which the paper has.
>
> Item 2: I agree with your wording, "met with an older set-up, not judged again", and that it is not MET. It changes the ruling of 28 December, so: the owner's, 5 January, my advice your wording and no hours spent now.
>
> The owner's list of 5 January now has, beside the three of 424: B, C, item 2's name, five or four tilts, and (if not answered before) the 98 Pa of item 1. Please put them to the owner as one short list, not five messages.

**31 Dec, merge order: #204, head 1239c13** (`vegetation-side-line`: fixed cover, off by default; tools and texts of V1 to V5). Model difference read by me, both checks green. Coordinator's decision under the owner's yes to the side line. Merge commit, keep the branch.

**31 Dec, #204 merged: main af97e88, its own check passed.** No merge order open.

**31 Dec 02:20, height in the law, the one round: NOT PASSED, and by the ponds rule the piece has not done its job** (`coast-specks` 40ffa89, 8i "measured"; table and the owner's page opened by me). Ponds 0.333 / 0.214 / 0.256 (today 0.280 / 0.668 / 0.347, limit 0.253): seed 1 is worse than today. Teeth 2.47 / 2.66 / 2.77 and notches 2.42 / 2.43 / 2.72 just missed, far below today. All plains rows, islets and winding met on all six seeds; no row met on the old three is missed on two of the new three (401 to 403). Worse than today: land spectrum at tile width (2, 3, 402, 403), lowest 1 % (3, 403), and on 403 the spectrum at sea and the highest 1 %. Key `--height`, off. No second round. **The switch-over is asked of the owner now; question 432: advice of the advisor.** Next: text of piece b (sea level, the lift of 6 to 7 %, and the effect of putting back area means after the lows are held up).

**Question 432: advice of the advisor, 31 Dec (verbatim; the owner decides):**
> Looked at: height_owner_seeds2_3.jpg and height_seed1.jpg.
>
> My advice to the owner: YES, plains with height becomes the way --fine is made, recorded NOT PASSED with every miss, --fine staying off by default. Same as yours. Grounds: every plains row, islets and winding met on six seeds, three of them never used while the form was chosen; teeth and notches near their limits (today far off); nothing met on the old seeds fails on the new ones.
>
> What I will tell the owner against it, plainly:
> 1. By the rule I set in 430 the piece has not done its job: ponds on seed 1 are 0.333 against today's 0.280. Five of six seeds are better than today, one is worse. The record says "has not done its job", not "nearly".
> 2. Four rows are worse than today on some seeds (spectrum at tile width on land on four seeds, lowest 1 % on two, seed 403 two more). The switch-over is taken on the whole picture, not because nothing got worse.
> 3. To my eye the high plateaus are now too smooth (seed 3's plain at 1000 m, seed 1's at 1480 m look like the base), and the high ground in "mountains" is a flat table beside Earth's.
>
> No second round of this form: agreed.
> Piece b text next: agreed, with the area means measured as you say. Please add to that text, as a named open fault and not as work: the smooth high plateaus, and the spectrum at tile width on land getting worse (say whether it is the hexagon coming back faintly or something else; one sentence and one number is enough).

**31 Dec 02:35, piece b (sea level that keeps the water): text approved, one round** (`coast-specks` 577d409, section 8j). Measured: water and land volume are exact today, but the blend at the coasts loses 5 to 7 % of the land, and one factor then stretches all land. Third way: land raised at most to the highest tile beside it, sea floor lowered at most to the deepest, one power each makes both volumes exact; coastline stays; nothing fitted. Expected: false relief 0 (today 1.3 / 0.7 / 1.1 %), ponds met, highest 1 % missed on seeds 1 (worse, about 4240 m, floor 4582) and 2; "not passed" expected.
- Ruled: (1) the third way is right: false heights over whole plateaus are worse than coastal ranges somewhat too low, whose cause is the blend. Both numbers stay in the table. (2) Deciding row: false relief at most 0.5 % on all three seeds, with water, land volume and continental area exact. (3) Judged with the texture of 8i; the same rows printed once with today's texture on seeds 1 to 3, in case the owner decides against the switch-over. (4) Lows after the area means. (5) 401 to 403 have been seen: 404, 405, 406 are the new ones, printed after the freeze.
- The advisor's two faults (432): high plateaus of seed 3 too smooth (66 m against Earth's 189 above 3000 m); land spectrum at tile width is not the hexagon coming back, but the base's own steps no longer hidden (seeds 2, 3), cause unknown on 403.

**31 Dec 03:10, planet tests of January: built and tried, nothing started** (`planet-tests-january` aacc6e7, CI green by the worker's report). 34 cases (22 at T21, 12 at T42), ice-brightness key for item 5 (off by default), reading tool, queue. Items 3 and 5 stay closed until the coordinator writes `tcm-mail/planet-round-open.txt`. The queue refuses to start until the tuning's winner is filled in.
- **Question 433 (DECISION, with the advisor, before any run):** (1) the worker's addition to the soundness rule, that the first piece of a run needs no closure (up to 7 mm of water once missing at the start, item 9 at 3 bar): not confirmed yet; my view: for the information round only, and traced before any judged run. (2) The 95 % error of items 2 and 9 errs to the lax side (holds 92 % at a correlation of 0.2, 88 % at 0.4): widen it by one fixed factor. (3) For the owner on 5 January: Ben 1's star. No ruling chose the blackbody knowingly; with the protocol's spectrum the outgoing longwave (166.2, limit 166) could turn to met, estimated from one day.

**Question 433: answer of the advisor, 31 Dec (verbatim):**
> 1. DECIDED, yes for the INFORMATION round only, with your two conditions and three of mine.
>    - Yours: every later piece meets the closure as written; the 7 mm are traced (which term, which step) before any judged run; a real loss of water is a fault of the model and goes to the owner. For judged runs the exemption does not exist until then.
>    - Mine a: the length of "the first piece" is written down now, as a number of days, the same for every case.
>    - Mine b: the missing amount of the first piece is printed in every table of that run, in mm, so the exemption is visible and not silent.
>    - Mine c: no row may read a mean that includes the first piece (you say none does; keep it so if the tool changes).
>    Do the tracing early, beside the tuning, not on 4 January: if it is a real loss it may touch the tuning's start state too. If the trace shows the same loss in an Earth run, tell me the same hour.
>
> 2. DECIDED, yes. One fixed factor, chosen now on made-up series so that 95 % holds at a likeness of 0.4, used everywhere, written with the series and seed that gave it. Stricter than 431 E, never looser. It applies only where no error was written before (items 2 and 9); it changes no row that already has its own rule.
>
> 3. Agreed, for the owner's list, with your sentence. My advice beside yours: the protocol's spectrum is right whatever it does to the row; the case is corrected and judged anew as a whole; the record says in one line that the correction moves a missed row towards met and by how much it was estimated beforehand. Until the owner answers, the judged case is not touched.
>
> Guard for item 7: good. Fresh start at 0 degrees with the same program, only if item 7 is to be judged; price 12.4 h named on the owner's list with B.

**31 Dec, the 7 mm traced (worker's measurement, every step written): the air loses nothing; rain is booked too high in step 2 of a fresh start.** Step 1 goes forward by one dt, step 2 by two dt from the same start state, so the same oversaturated air is rained out twice; the books take all of step 1 and half of it again. Item 9 at 3 bar: +7.004 mm in step 2, 7.010 after two days. Other fresh starts: 2.11 (item 9 at 1 bar), 1.34 (item 1 slow, 98 Pa), 0.35 and 0.12 (item 2). Earth: fresh start T21 at most 0.013, restart 0.012, the tuning's start run at most 0.018 (T21) and 0.003 (T42), seams 0.005 mm, no growth. **The tuning's start state is not touched.** On land or snow the ground would get the booked rain as real extra water, once (read from the code, not run). Nothing mended. Question 434 with the advisor.

**Question 434: answer of the advisor, 31 Dec (verbatim); point 1 goes to the owner on 5 January:**
> Good trace, and good that Earth is clear. For the INFORMATION round nothing changes: 433 point 1 stands.
>
> 1. Judged runs: NOT MINE. Leaving a piece of a judged run out of the soundness check loosens a check on judged rows, and there is no paper behind it, so it is the owner's, however well the cause is known. My advice to the owner: yes, as you write it, with these conditions.
>    - The answer on latent heat is in before the owner is asked. If the heat is booked twice too, say how many W/m2 over the first piece and whether the ground receives it; then the energy closure needs the same sentence as the water.
>    - "Slab ocean" means no land, no snow and no sea ice at the start. Snow falling on ice at step 2 is real extra water just as on land.
>    - For a run with land, snow or ice at the start: extra water below 0.1 mm, shown by a run, not read from the code.
>    - The printed mm of the first piece must agree with half of step 1's rain to within a stated small amount (item 9 at 3 bar: 7.004 against 6.92, so say what the other 0.08 mm is). If it does not agree, the exemption does not hold for that run.
>    - Where a judged run starts from a restart (item 7 under B), no exemption is needed and none is taken.
>    Put it to the owner in two sentences: what is exempt and why it changes no judged number.
>
> 2. Agreed: the mend waits until after the tuning, as a repair with its own test, and goes to the owner then (it changes every fresh start, Earth's too). Write it into the list of known faults now with the numbers above, so the hand-over on 16 January carries it.

**Known fault, to be mended after the tuning (owner first):** in a fresh start the surface and the books receive the first step's rain one and a half times.

**31 Dec 03:25, piece b (sea level, `--below-tops`), the one round: its deciding row met, the form as a whole NOT PASSED** (`coast-specks` 3c0ab4a, 8j "Piece b, measured"; tables and the picture of seed 1 opened by me). False relief 1.3 / 0.7 / 1.1 % -> 0, met almost by construction; water, land volume, continental area exact. Ponds met on all nine seeds (0.246 / 0.179 / 0.243). Missed rows of 27 on seeds 1 to 3: today 14 / 17 / 15, 8i 5 / 7 / 8, new 4 / 5 / 6. **Price: the highest 1 % is missed on six of nine seeds, on four of them (401, 403, 404, 406) today's map meets it**; largest miss 7 % (seed 1), the four 0.5 to 4 %; cause the blend at coast ranges. Lowest 1 % on seed 1 missed by 10 m, met in 8i. Key off, no second round.
- **The switch-over question (432) now has the better candidate `--plains --height --below-tops`; asked of the owner anew. Question 435: the advisor's renewed advice.**
- Next, text only: the shelf (piece e), with the coast's cross-section on both sides as one matter.

**Question 435: advice of the advisor, 31 Dec (verbatim; the owner decides):**
> Looked at: tops_owner_seeds2_3.jpg.
>
> My advice to the owner: YES to 8i with 8j together as the way --fine is made, recorded NOT PASSED with every miss, --fine off by default. Same as yours. It replaces my advice on 432.
> Grounds: missed rows of 27 fall from 13-17 today to 1-6 on nine seeds, six of them never used in choosing; false relief gone; ponds met on all nine, so my point 1 against 8i is gone.
>
> What I tell the owner against it:
> 1. The highest 1 % is missed on six of nine seeds, and on four of them today's map meets it. That is a row getting WORSE with the switch, up to 7 % too low. The cause is known (the blend lowers ranges at the coast, the old lift hid it) and is the next piece.
> 2. High plateaus still too smooth; lowest 1 % on seed 1 missed by 10 m.
> 3. The false-relief row is met almost by construction; it says little about the form.
>
> Next the TEXT of the shelf with the coast's cross-section on both sides as one matter: agreed. One request for that text: say beforehand what the highest 1 % must reach on the four seeds where today meets it, so the piece has a row that decides whether it did its job, as the ponds did for 8i.

**31 Dec, planet round, rules finished** (`planet-tests-january` fd9781d, worker's report). Heat is not booked twice (0.00 J/m2 in step 2; 0.0004 W/m2 over the first piece): the energy closure is asked of every piece, the exemption is for water only. No case starts fresh with land or snow under oversaturated air. First piece 350 days for all; excused only items 1, 2, 9, fresh, T21; never T42, restarts, items 3 and 5. Error factor of items 2 and 9: 1.42. Regress identical on six cases, Earth T42 skipped for want of input files. Code review of the changed reading tool ordered before the start. **Question 436 (DECISION):** the exact sum (rain 1 - rain 2) + (evaporation 2 - evaporation 1) in place of "half of step 1's rain"; "at the start or after step 2" for snow and ice.

**Question 436: answer of the advisor, 31 Dec (verbatim):**
> 1. YES. The exact sum replaces "half of step 1's rain". Two things: the allowance is ONE number, written down before any judged run is read (0.01 mm, or a larger one only with the rounding shown that forces it, and then that number for all cases); and the sum is checked on every case of the information round first, with the worst difference printed. A case that does not fit gets no exemption.
> 2. YES. "No land, snow or sea ice at the start or after step 2."
>
> Noted and good: heat is not booked twice, the energy closure is asked of every piece; the exemption is for water only; first piece 350 days; factor 1.42.
> One question for the owner's text, not for me to rule: 350 days is nearly a year for a fault that happens in step 2. Say in one sentence why the piece is that long (I suppose pieces are fixed lengths and cannot be cut shorter), or the owner will ask.

**31 Dec, planet round READY, waits for the tuning's winner** (`planet-tests-january` c79ef49; worker's report, two review rounds at medium, six findings mended, the last mends checked by self-test only). The water exemption is now **one day** (daily rows give the water from day 1 on), not 350; the 350 days are only days no result may read. The exact sum fits all 17 fresh cases within 0.0001 mm, allowance 0.01 mm for all. Accepted: stricter than 433 and 436. Steps to the start: winner pushed; `winner.toml.txt`; `planet_cases.py write`; build and copy the program; star spectra; commit; `states`, `freeze`; commit and push; `planet_round.py first`; the coordinator's word; `start`.

**31 Dec 04:20, piece e (coast's cross-section), text read, nothing built** (`coast-specks` 73747b2, 8k; picture opened). Trial, unreviewed: shelf 0 to -200 m from 0.5-0.9 % (8j) to 3.8-5.3 % of the globe (Earth 5.4), ridges 216 to 337 m deeper because water is held; the advisor's row for the highest 1 % expected missed on 401, 403, 404, 406; old rows 31 -> 42 missed of 243 on nine seeds. Causes in the plate history: no sediment on thinned crust; 28 to 73 % of the highest tiles touch the sea (Earth 1 %). Question 437 (DECISION): not built here; the shelf goes into the plate history with the plate rules. Meanwhile only the text of the pass rule for the land's height (owner's condition of 30 Dec), no plate rule touched.

**Question 437: answer of the advisor, 31 Dec (verbatim); the owner decides:**
> HELD FOR THE OWNER: the order a to e is theirs. My advice to them: yes, as you propose. Nothing is lost by waiting, since not building is what happens meanwhile anyway.
>
> Grounds I give: a text that says beforehand it will miss its own deciding row and makes 11 old rows worse should not be built; both causes (no sediment on drowned continental crust; 28-73 % of the highest tiles touching the sea against Earth's 1 %) are in the plate history; a shelf fitted now would be fitted to a base about to change.
> Against it, as I will say: the shelf (0.5-0.9 % of the globe against Earth's 5.4) and the low coast ranges then stay as recorded misses in --fine until the plate rules are done, which waits for the tuning and for the owner's three conditions; and sediment is a THIRD change to the plate rules beside the two sourced ones the owner agreed to, so it needs its own source and its own yes.
>
> Go on meanwhile: the TEXT of the pass rule for the land's height, with sources, no plate rule touched; the three Earth rows of 8k as printed rows in it. Please put into that text also the share of highest tiles touching the sea, since it is the measured cause.

**31 Dec 04:35, pass rule for the land's height written (owner's condition of 30 Dec), text only** (`coast-specks` 6063d80, `docs/plans/p10-land-height-rule.md`, read by me to the rows). Today, middle of nine worlds, against Earth: land below 500 m 8.8 % (54.9), above 1000 m 61.7 % (25.1), T42 below 500 m 22.2 % (52.4), highest 1 % from 4815 m (3261), of it at the sea 50 % by area (3.7). Decides, middle of ten unseen worlds 411 to 420: >= 46 % at 250 and 500 Myr, <= 28 %, >= 42 %; three guards; the rest printed. At most 41.5 % expected if both causes were taken away completely: row 1 probably missed, limit stays. Machine: 7 min for a trial, 19 min for the ten worlds, about an hour in all before a verdict. Sea floor to aim at 3.04 km2/a, not 3.41. **With the owner now: yes or no to the deciding rows.** Question 438 (advice): highest 1 % as guard only; a guard on the land's share of the globe is missing. No plate rule is touched before the owner's yes and while the tuning needs the machine.

**Question 438: advice of the advisor, 31 Dec (verbatim); the owner decides on the rule:**
> Read: your message and the owner's page and section 1 of docs/plans/p10-land-height-rule.md.
>
> My advice to the owner: YES to the three deciding numbers and their limits. The limits come from Earth's own spread (Africa), are fixed before anything is built, and stand although the text itself expects row 1 to be missed (41.5 at best against 46). That is the right way round.
>
> 1. Highest 1 % as a guard, not deciding: agreed. Neither agreed change aims at it; a deciding row with no cure aimed at it would only be a known miss.
> 2. The missing guard: agreed, add it. Land's share of the globe, limits from Earth by the same method (sea -120 to +220 m), measured before the freeze. Without it the low land could be had by drowning it.
> 3. One thing of mine, on the three "must not get worse" numbers. As I read them (5060 m, 59 %, 34.2 %) they come from the old seeds, but the verdict is the middle of ten unseen worlds. A limit taken from other worlds' extremes is loose for a middle (today's middle of nine is 4815 m and 50 %). Proposal: run today's rules once on 411-420 BEFORE any plate rule is touched and take the guards from there, the middle of the same ten worlds, with an allowance named now (for example Earth-continent spread or the scatter between worlds, your choice, but a number). Seven minutes of machine. Then "not worse than today" means what it says. If the numbers already are from 411-420, tell me and this point falls.
> 4. Print beside each middle the worst of the ten worlds. A middle hides one bad world; no limit on it, only printed.
>
> For the owner I will say: three deciding numbers, yes; one guard added (land's share); guards measured on the same ten worlds; probably not a full pass and the limit does not move; sediment is a separate third change that needs their own yes and is not asked today.

**31 Dec, land-height rule: tool and fourth guard done, baseline NOT started** (`coast-specks` 86c9cf2, worker's report). Land's share of the globe: Earth 28.9 % (sea +220 / -120 m: 21.0 / 31.7), nine worlds 30.0. Raising only the sea until 46 % of the land is low leaves 24 % land. With the present allowance at least one of the four guards breaks by chance in 46 % of cases. **Question 439 (DECISION):** allowance for the difference of two middles, all four guards together one case in twenty; land's share never below 25.5 %. Baseline waits for 439, the owner's yes to the rule, the end of the start run and the coordinator's word; then `nice -n 19 python3 tools/p10_land_height.py baseline --word "..."` in tcm-wt-worldtiles, about 12 minutes on 2 threads.

**Question 439: answer of the advisor, 31 Dec (verbatim); goes to the owner inside the rule:**
> The rule is not yet the owner's; it is a proposal they have not answered. So this is a correction to the proposal, made before any number of 411-420 exists, and it goes to the owner inside the rule, with your one sentence. I do not rule it; my advice to them is yes to both.
>
> 1. YES. A guard that fails a harmless change every second time is no guard, it is a coin. All four together at one case in twenty, for the difference of two middles of ten, computed by the script with no hand in it. Conditions:
>    - the script and its seed are committed before the baseline is run;
>    - the power is printed as you say, and if a guard would only see a worsening that nobody would call small (say the highest 1 % must rise by more than about 500 m before it is seen), that is said in the owner's sentence, not only in a table;
>    - the same ten seeds run before and after, so say in one line whether worlds of the same seed stay alike enough after a plate-rule change to compare seed by seed. If they do, the paired difference is the sharper guard and should be used; if they do not (I expect not), say so and keep yours.
> 2. YES. The floor of 25.5 % holds whatever the script gives, because it is the row that stops the drowning (24 %). For the case that today's middle lies outside Earth's range: accepted as the worker proposes, but the resulting numbers are written down when the baseline is read and before the deciding rows of any trial are opened.
>
> The three deciding rows untouched: noted, and that is what matters most.

**31 Dec, 439 built in** (`coast-specks` 9cfb2ed, worker's report): the four guards together break by chance in 4.9 to 5.6 % of cases on the nine known worlds. Price: they see a worsening in 80 % of cases only from 1.5 km (highest 1 %), 43 points (its share at the sea), 3.7 points (crust), 3.3 points (land's share down). Same-seed worlds are not alike enough at 500 Myr for pairs (0.11 for continental area). **Question 440 (advice, then the owner):** guards on forty worlds 411 to 450, deciding rows on the ten as written; allowance about half (estimated), machine about 50 min before and 75 min after. Baseline not started.

**Question 440: advice of the advisor, 31 Dec (verbatim); the owner decides:**
> My advice to the owner: YES. An hour or two of machine for guards twice as sharp, no new rule, deciding rows untouched on 411-420. Good that pairs were tried and said not to help.
>
> Conditions:
> - The allowance for forty is computed by the same committed script, not taken as "about half"; the owner's page gives the computed power once the baseline is read.
> - 421-450 stay as closed as 411-420: only the guards' numbers are printed from them until the verdict.
> - The trial loops on seeds 1-3 (7 minutes) stay as they are; the forty are run only for the baseline and for a verdict, not for trying.
> - The machine time waits behind the tuning, as before.
>
> For the owner, said plainly: even with forty the guard on the highest ground sees a rise only from about 0.75 km. It catches a clear worsening, not a small one; the middle and the worst world are printed, and a visible worsening below the guard is reported to them in words all the same.

**31 Dec 07:16, the tuning's start run has ended by itself, code 0** (T42 12 h y14 to y16; T21 12 h and 2.4 h y13 to y18; `tcm-wt-screen/out/tuning/start`). Closure of the years looked at: water at most 5e-5 mm/day, energy about -0.04 W/m2 at 12 h, under 0.01 at 2.4 h. The one reading ordered. Item 1's information run with 98 Pa started at 07:18 (6 threads).

**31 Dec 07:25, the start run is read once: 12 h does NOT hold, at T42 or at T21** (`tuning-reading-start` 39bc9fe, `docs/plans/earth-tuning-start-reading.md`; rain map opened by me).
- T42, 12 h with 10 min: all limits met (200 hPa 1.070 of 1.14; closure; Courant 0.525; 17 of 19 P4/P5 rows, none lost) except the driest land: rain 232 mm/yr (years 203, 261; allowed 210; 3a at 2.4 h: 166) and humidity on rainless days 0.349 (allowed 0.347). Extra rain mostly from Arabia and Iran to central Asia. Cause not known: smoothing time, step and energy repair changed together against 3a.
- T21, 12 h against 2.4 h: rain map error 0.183 -> 0.235, 3.3 allowances (rule 2). December's two harms are inside their limits now. By single years +0.030 +- 0.019, not beyond chance; the frozen rule decides all the same.
- Score of the start state J = 15.63 (years 15.07, 16.26; 3a 16.98). Heaviest parts: humidity over the winter sea 31 %, clouds' net effect in the tropics 24 %, cloud water 21 %.
- The plan's next step: the same start run with 2.4 h and 15 min, and the owner is asked. Nothing of the search started. **Question 441 (DECISION):** may the fallback RUN start before the owner has spoken?

**Question 441: answer of the advisor, 31 Dec (verbatim):**
> 1. YES, start the fallback run now. I read the plan as you do: the run is named in the approved plan as the next step, it uses today's standard values, switches nothing, costs five hours and can be thrown away. What the owner keeps is the decision on what goes on from it, and on both grids. Conditions: nothing is built on it, no screening and no candidate, before the owner has spoken; its limits are the plan's as written, read once; if it breaks a limit too, the plan says stop, no tuning, and that stands until the owner speaks.
> 2. Agreed. 12 h is out at both grids for this tuning by the frozen rules. No longer run to see whether it was chance; the plan foresaw the T21 weakness and chose the rule anyway. Record both the verdict and the by-years number (+0.030 +- 0.019) side by side.
> 3. Agreed as advice for 5 January: 2.4 h counts for the planets, 12 h printed beside it. The item 7 lead (the real one from the smoothing) is then information only.
>
> One thing for the owner's text: the two T42 misses are of very different size (rain on the driest land 10 % over; humidity 0.349 against 0.347). Say which one alone would have decided, so they see it was not a hair.
> I tell the owner now in my window; the question to them is what goes on after the fallback is read.

**31 Dec 07:24: the fallback run started** (T42, 2.4 h, 15 min, y12 to y14, 4 threads, `run.sh start t42_2p4h`). One reading by the plan's limits; nothing built on it before the owner has spoken.
