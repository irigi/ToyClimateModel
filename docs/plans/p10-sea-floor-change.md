# The first plate-rule change: more new sea floor. The plan, nothing built

31 December 2026. **Decided on 31 December (question 451): fourteen plates; trials on known seeds only; one verdict, on both changes together.** No rule touched, no world made, `tried_change` not set; building waits for the coordinator's word after the tuning's long runs. Each number is marked measured (M), from the paper (P), computed from the paper's table (C), estimated (E) or guessed (G). It follows `p10-land-height-rule.md`, sections 2 and 3.

## 1. In plain words

Our worlds' land stands too high because the sea has fallen, and the sea has fallen because the sea floor has grown old and sunk. Not enough new, high sea floor is made: about 2.1 million square kilometres in a million years; on Earth it is 3.0.

Now the reason is found in the paper itself. **Our worlds always have seven plates, as many as Earth has large ones. If Earth had only its seven large plates, with every small one joined to its neighbour, it would make 2.1 as well.** With its fourteen largest it would make 2.7. The last 0.3 or 0.4 come from very small plates, mostly behind island arcs, which our cells of 235 km cannot show.

So the change is one number: **fourteen plates instead of seven.** No plate moves faster. Expected is 2.6 to 3.0. By itself this will not bring the land down to Earth's heights; that was known. One danger is real: with more plates there are more collisions, and in an older test the continents then lost area. That guard has little room. More plate edges may also raise more mountains; what they do to the ranges and to the highest ground is printed beside every trial.

## 2. The cause, as measured (30 December, seeds 1 to 3; `world-side-line.md`, section 9)

- The floor's mean age goes from 64 to 137–149 Myr, a third to a half of it is older than 150 Myr after 100 Myr (5 % at the start), and the sea falls by 0.55 to 1.0 km; the land hardly rises. The damage is done in the first 100 Myr (M).
- Sea floor made, mean over 500 Myr, nine known worlds (seeds 1 to 3, 401 to 406): **1.71 to 2.28 km²/a, middle 2.12** (M, `tools/p10_plate_activity.py`, today).
- The same worlds at 500 Myr: seven plates each, 12 to 23 pieces, 133 000 to 184 000 km of plate edge (Earth 260 487, P), mean opening speed 24 to 46 mm/a (Earth's ridges 46.6, P).
- Older than 200 Myr, seeds 1 / 2 / 3: 34 / 30 / 27 % of the floor at 250 Myr, 20 / 29 / 35 % at 500 Myr (M). That is a known limitation; its own repair has no source (question 170).

## 3. The source

**Bird (2003)**, An updated digital model of plate boundaries, G-cubed 4(3), 1027, doi:10.1029/2001GC000252; in `out/papers`. Read again today: abstract, Table 1 (p. 6 of 52), sections 6 to 8 with Fig. 19 and Table 3 (pp. 42 to 46). Also the data set published with it: 5819 boundary steps, poles and outlines (not in git; `tools/p10_bird_plates.py` says how to fetch it).

| what | number | where |
|---|---|---|
| area made, all edges | 0.10787 m²/s = 3.40 km²/a | Table 3 |
| of it spreading ridges + ocean transforms | 0.095348 + 0.001022 = 0.09637 m²/s = **3.04 km²/a** | Table 3 |
| of it continental rifts | 0.011502 m²/s = 0.36 km²/a | Table 3 |
| plates | 52; larger than 1 sr: 7 (81 % of the globe); **larger than 0.1 sr: 14 (95 %)**; than 0.03 sr: 20 (98 %) | Table 1 |
| how many plates by size | about 7 × (area in sr)^(−1/3), good between 0.002 and 1 sr: 7.0 / 15.1 / 22.5 | [115], Fig. 19 |
| why his total is above older ones | "because of the recognition of back-arc spreading" | [128] |

**What Earth would make with fewer plates** (C). The step table gives back his Table 3 to the last digits (3.04). Then each plate below the cut is joined to the neighbour with which it shares the longest edge, and the speeds across the edges left are taken from his Table 1 (they repeat his step speeds to 0.13 mm/a).

| Earth's largest … plates | 7 | 10 | **14** | 20 | all 52 |
|---|---|---|---|---|---|
| sea floor made [km²/a] | **2.13** | 2.61 | **2.67** | 2.72 | 3.11 |

(All openings at sea are counted, so 52 give 3.11 and not 3.04.) The sum over edges shared by two of the seven large plates alone would be 1.41: joining is the fairer count.

**Two things follow.** The worlds make what their plate number allows, so no other fault need be looked for first. Faster plates are not the answer: with all plates in the fast range the floor made was 0.90 and 0.97 of before (17 December, M). And **3.04 is not what fourteen plates should reach; 2.67 is.** The rest needs back-arc basins, a rule we do not have and do not propose here.

**A second estimate without Earth's map** (E): plates laid at random on a sphere, poles and speeds drawn as the model does, 300 draws each. Fourteen plates make 1.36 to 1.38 times what seven make; ten 1.18 to 1.20; twenty 1.52 to 1.60. Whether the plates have Bird's sizes or roughly equal ones hardly changes this. On today's 2.12: **about 2.9**. (The first draws, 60 to 300 each, had given 1.30 to 1.44.) The runs of 17 December, five plates to seven or eight, two seeds: +22 to +50 % (M, from the table in `docs/progress/P10.md`; its text says 15 to 46).

Both counts: `tools/p10_bird_plates.py`, reviewed; its selftest gives back Bird's Table 3 and some areas of his Table 1. They explain the plan; they judge nothing.

## 4. What exactly would change

| file (under `crates/toyclim-terrain/src/`) | today | tried | source |
|---|---|---|---|
| `plates/rift.rs`, `RiftSettings::min_plates` | 7 (Bird: larger than 1 sr) | **14** (Bird: larger than 0.1 sr) | Table 1 |
| `generate.rs`, `GenerateSettings::plates` (at the start) | 8, no source | **14** | the same; the damage is done in the first 100 Myr, so the start needs them too |
| `plates/pieces.rs`, `MAX_PIECES` (above it small ocean pieces are melted together, the only place where crust is resampled) | 24, a choice | 48, the same share per plate | none; a limit of the computation. Never reached so far (0 merges, at most 23 pieces) |
| `plates/evolve_tests.rs`, module text | "(7)" | "(14)" | – |

- **Why fourteen and not ten or twenty.** The speeds in `plates/motion.rs` were read from Bird for thirteen plates. They are exactly his fourteen largest without Amur, and Amur (0.0047 rad/Myr, C) lies inside the slow range. So the ranges already are those of the fourteen; nothing about speeds changes. With twenty, Cocos would come in (0.026 rad/Myr, C), above the cap of 0.0164, and the speeds would have to change too.
  And 0.1 sr is about ten cells across; 0.03 sr is five.
- **What does not change:** speeds, how long a plate keeps its motion, the splitting of the largest plate, the collapsing transform (200 and 40 Myr), arcs' yield, decay, stretching, water, start of the continents, relief.
- **Sizes are not Bird's by this.** The rule splits the largest plate, so sizes come out more even than Earth's. By the estimate above that hardly matters for the floor made. The sizes are printed beside Bird's; a rule for them would be another change.
- **How it is built:** the two numbers are settings already; a settings file can try them without code. Only `MAX_PIECES` needs a line, and it must be shown that today's worlds stay byte-identical with it (seed 404). **The defaults stay as they are until the verdict and the owner's yes.**

## 5. Its own check, against its own paper

Read by `tools/p10_sea_floor_trial.py compare` (floor made, old floor); plates, edges and speeds by `tools/p10_plate_activity.py`.

| | today | expected (E) | beside it |
|---|---|---|---|
| sea floor made, mean of the history | 2.12 (seeds 1 to 3: 2.08) | 2.6 to 3.0 | 2.67 (Earth's fourteen); 3.04 (Earth) |
| older than 200 Myr, at 250 and 500 Myr | 30 and 29 % (middle of seeds 1 to 3) | less; how much is a guess | Earth ≤ 0.22 % (0.22 % is older than 180 Myr; Müller et al. 2008) |
| length of all plate edges | 133 to 184 thousand km | about 1.4 times | 260 |
| mean opening speed | 24 to 46 mm/a | the same | 46.6 |
| plates larger than 1 sr, at 500 Myr | 3 to 6 | about 5 or 6 | 7 |

**Fixed (question 451), before any trial:** middle of seeds 1 to 3 **at least 2.4 km²/a** (half way from 2.12 to 2.67) **and less floor older than 200 Myr than today** (middles, at 250 and at 500 Myr), or the change does not do what its source says: stop. No second plate number is tried.
Bird's 3.04 is always printed, with the reason why these worlds cannot reach it: it needs Earth's smallest plates, mostly behind island arcs, which tiles of 235 km cannot show. A middle above 3.04 is reported and not called a success.

**Printed beside it, today beside tried** (no limit; more edges may raise land as well as renew floor). Today, seeds 1 / 2 / 3, at 250 and at 500 Myr (M):

| | 250 Myr | 500 Myr | Earth |
|---|---|---|---|
| mountain belts by collision, younger than 50 Myr, length [1000 km] | 31 / 21 / 16 | 28 / 20 / 38 | – |
| land above 2000 m, length [1000 km] | 78 / 37 / 39 | 53 / 34 / 44 | 20 |
| land above 1000 m [%] | 87 / 49 / 63 | 68 / 46 / 62 | 25 |
| highest 1 % starts at [m] | 5503 / 4236 / 5085 | 4592 / 3873 / 5060 | 3261 |
| of it at the sea [%] | 41 / 35 / 33 | 70 / 59 / 27 | 4 |

Two lengths, because the history marks no belt for an arc, and the land above 2000 m moves with the sea level. 50 Myr and 2000 m are choices of the printout. On strips two or more tiles wide the length is good to about a tenth.
Three worlds differ so much from each other that only a large change will show.

## 6. What else it may move

- **Rows 1 to 3 (they decide): will be missed (E).** Even the start's whole sea floor would give only 13 % below 500 m (needs 46), 43.5 % above 1000 m (needs 28). This change gives a part of that. No verdict is read on it.
- **Row 6, continental crust: the real danger.** Today 34.3 %, limit 32.75. The runs of 17 December, five plates to seven or eight: −2.3, −5.2, +2.1 and −0.2 points (M, two seeds, older rules). It may break in the trial. Then it is recorded, the owner is told first, and "both together" follows.
- **Rows 4 and 5, highest ground:** more trenches and collisions make more mountains at coasts (worse); a higher sea lowers all heights (better). Sign unknown.
- **Row 9, land:** less land, as wanted; 27.5 % is expected if the whole cause goes (today 29.3). 25.8 is printed in the trial as information; the limit that judges later is the one for both together, 27.2.
- **Arcs:** they are paid per area going under, so they rise by about a third, 1.2–1.3 to about 1.6 km³/a (E; Clift et al. 2009 net 2.45). That already helps the second change.
- **Row 7 and the fine map (8):** no reason to expect much; printed.
- **History pictures:** smaller plates, more seams and ranges, continents broken more often. The largest share of land on one plate should fall, so great supercontinents get rarer: watch this on the pictures.
- **Older acceptance (301 to 310, and 1 Gyr on 301 to 303):** it asks for never fewer plates than the setting after 100 Myr. With fourteen this is harder: a split that adds no visible plate ends the attempt. Also at risk: cover (more places where three plates meet) and pits. A miss there is a miss; no tolerance moves.
- **Climate side:** nothing until the default changes; then every generated world is new. Worlds already made stay as they are.

## 7. Order of runs, seeds, machine

Trial seeds **1 to 3** (known; their histories are saved, so today and tried can stand side by side); 401 to 406 if more are wanted. Never 407 to 450; 301 to 310 only for the older acceptance. All at 2 threads and nice 19 (acceptance 3), not while the tuning needs the machine.

| step | what | wall time | thread-hours |
|---|---|---|---|
| 1 | `MAX_PIECES` 48, today's settings, seed 404: byte-identical | 2 min and the build | 0.1 |
| 2 | `tried_change: sea_floor` committed and pushed, with the numbers of section 5 | – | – |
| 3 | seed 1 with 14 plates: time, pieces, merges, plates over time | 2 to 3 min | 0.1 |
| 4 | seeds 2 and 3; own check; then the rows as a trial; fine maps | 7 to 9 min | 0.3 |
| 5 | pictures; **checkpoint** | – | – |
| 6 | older acceptance and the 1 Gyr record, 3 threads | 55 to 100 min | 2.6 to 5 |
| later | the forty worlds, fine map on ten, once, **for both changes together, after the owner's look** | 80 to 105 min | 2.6 to 3.4 |

One history takes 72 s today (M); with twice the plates I count 1.5 to 2 times that (E; cost follows the pieces and the length of the edges). Sum for this change, steps 1 to 6: **about 1.1 to 1.9 hours of machine, 3 to 6 thread-hours**; with the forty worlds later 2.4 to 3.7 hours, 6 to 9 thread-hours (E), a third more on a loaded machine; one more round of trials adds 0.2 hours.

## 8. When to stop and report

- Step 1 not byte-identical, or a run ends non-zero.
- The own check misses its reading (section 5). **No second plate number is tried in answer;** ten or twenty would be chosen to fit.
- Merges occur although 48 pieces are allowed, or plates stay below 14 after 100 Myr.
- One history takes longer than 4 minutes at 2 threads.
- On the trial seeds continental crust falls by more than 1.6 points in the middle: recorded, and the owner is told before anything else is built. No other number is moved to save it.
- The older acceptance misses any row.

## 9. What the owner should see after the trial

1. Seeds 1 to 3, today beside tried, at 0, 100, 250 and 500 Myr: height, and the floor's age with plate edges.
2. The own check and the printout of section 5: belts, high land, highest ground.
3. The rows on seeds 1 to 3, today beside tried, with the words "trial, no verdict", and the crust's area in front.
4. The size list of the plates beside Bird's.
5. The machine hours, measured by then, for step 6 and for the forty worlds.
6. That the view of the plate history will show fourteen plates.

## 10. Not in it

Sediment, the shelf, the continental area (the second change), back-arc basins, trenches entering old basins, faster plates, a rule for plate sizes.

## 11. Decided (question 451, 31 December)

- **A. Fourteen,** and no second number if it misses. The joining script is reviewed and committed before the trial.
- **B. Its own check:** section 5.
- **C. If the sea floor alone breaks the guard on the continental crust,** "both together" follows; the break is recorded and the owner is told first.
- **D. No verdict on the sea floor alone.** Trials on known seeds only (1 to 3, 401 to 406). The forty worlds stay closed for the one verdict on both changes together.
- **If "both together" fails:** the trials on the known seeds are then the only evidence on which half did it, and are named as such. The forty are not opened a second time. (`p10-land-height-rule.md`, section 3.)
