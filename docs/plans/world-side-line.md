# Side line of the world generator: less blocky worlds and a plate-history mode — plan with prices

2026-12-29. The plan the owner read and answered the same day (section 7), corrected by what checkpoint A showed (next
paragraph). Marks: **[m]** measured, **[e]** estimated, **[g]** guessed.

**Corrected after checkpoint A** (three worlds in the real viewer, `docs/figures/P10/side-line/viewer_*.jpg`):
- The gain on the coasts comes from the **fine relief itself**. The finer coasts (`--coasts`) add small capes and islets, and some torn
  spots; at the viewer's 0.5° the difference is small (`viewer_coasts_off_on.jpg`).
- What stands out most now is the **dimpled land** (piece 6) and the **missing shelf**, not the speckle. The shelf is step d of
  `p10-g2-relief.md` (hold the water; a shelf needs a source first). It was in no piece; it is priced at checkpoint C, beside the land's height.

## In plain words
- **Why your world looks blocky.** The plate simulation works with tiles about 235 km wide. `generate` paints each tile in one
  height and stops. The viewer draws that map faithfully; it does not draw the climate grid.
- **Most of the cure exists but is not joined up.** A separate command turns the same world into fine relief in 37 seconds. I
  ran it on fresh worlds: the staircases on the coasts go, and the land gets texture
  (`docs/figures/P10/side-line/globe_today_and_fine.png`, `closeup_today_and_fine.png`).
- **It is not finished.** Up close the fine land is evenly bumpy like orange peel, and it has almost no plains.
- **One cause of the missing plains is deeper than we had written down.** After 100 million years of plates nearly all land stands
  high: 5 % of it lies below 500 m, against 53 % on Earth. Fine relief alone cannot make lowlands out of that.
- **The plate history can be saved already,** but only as text files that no viewer opens, without the plates' motion.
- **What you could see first:** the fine world in the viewer after about 1 hour of work, a first playable plate history after
  4 to 6 more. The whole line without the plains is about 15 hours of agent work, most of it waiting for builds and tests.

## 1. Why it looks blocky
- **The owner's world is no longer on this disk.** I searched for `run30_plates_s1` by name: only its viewer picture is left
  (`docs/readme/generated_world.jpg`). It was seed 1 of the generator of 18 Dec, run 30 days at T21, in a work folder that is gone.
- The picture shows six-sided steps on every coast, single tiles as islands, and wide areas in one colour.
- **I made seed 1 again** with today's generator (1 thread, 114 s, `out/worldplan/worlds/plates_s1`, git-ignored). It is a *different*
  world, because the plate rules changed on 18 and 19 Dec: land 0.277 against 0.272 **[m]**.

| Stage | Grid | What happens |
|---|---|---|
| plate history | 10 242 tiles, 235 km | the only source of heights |
| `heightmap.npy` from `generate` | 0.5° (360 × 720) | each pixel takes its nearest tile's height: no new detail |
| viewer, Relief | 0.5° (`DISPLAY_W` 720), smoothed between pixels | reads the heightmap, **not** the T21 climate grid |
| `toyclim world remap --coasts` (exists) | 0.25° (720 × 1440) | writes `relief/relief.npy`; **nothing copies it to `heightmap.npy`** |

- So three joints are missing: `generate` does not call the remap; the remap does not replace the heightmap (by design, until its
  steps are finished); and the viewer would average a 0.25° map back to 0.5°.
- **A bridge without code exists:** `toyclim world import relief.npy` made a loadable world from it in 0.03 s **[m]**. It opens
  in the viewer (checkpoint A). The two figures named above are drawings in the viewer's colours; the `viewer_*.jpg` are screenshots.
- The remap does not yet keep the water: land went from 0.277 to 0.288 **[m]** (step d of the relief design, not built).

## 2. Plate history: what is saved
- **By default only the last moment:** `moment.csv` (0.5 MB) and `plates.json` (the full state, 4.9 MB on another world).
- `--snapshots 5,10,…` writes earlier moments as `moment_<t>.csv`. I wrote 99 of them: 54 MB of text, all in the 114 s **[m]**.
  Their share of that time was not separated; about 5 % **[e]**.

| Per moment | In the CSV | Missing |
|---|---|---|
| per tile | piece, plate, continental or not, thickness, height, age, time since mountain building | volcanic (hotspot) crust |
| per plate | – | **pole and speed**; only the last moment has them (`plates.json`) |
| edges | can be found where neighbours differ in plate | **kind** (needs the motion) and which side sinks |
| events | – | joins and splits with times: in the final `plates.json` only |
| world | – | sea level; hotspot places are in `plates.json` |

- **Size:** as plain `float32` arrays (the writer exists), rounded to the digits of `moment.csv` first so that acceptance (b) holds, about 0.33 MB a moment: **33 MB** at 5 Myr steps, 66 MB at 2.5 Myr **[e]**. Packed
  integers would take 0.13 MB, compressed 0.05 MB **[m]**; not worth a new format now.
- **Step:** the simulation steps by 1.25 Myr. The fastest plates cross about two tiles in 5 Myr and one in 2.5 Myr. Proposal: 2.5 Myr.
- **Time to write:** about 15 s more per world at 2.5 Myr **[e]**.

## 3. The mode in the viewer
- **An own mode beside Explorer and Expert** in the same program (`main.gd` already switches modes), not a page of the Explorer: the
  Explorer needs a climate run, and its times are months. This keeps the physics maps untouched.
- **Reused:** globe, flat map, camera, class colours, coast lines, hill shading, screenshots, start page.
- **New:** a file `history/` in the world folder; a reader in Rust (`toyclim-godot` gains a dependency on `toyclim-terrain`); one
  panel script. Rust makes the pictures and finds the edges; the script only shows them, as SPEC.md P9 asks.
- **Data path:** `generate --history 2.5` → `worlds/<name>/history/` (`history.json`: times, sea level, plates with pole and speed,
  joins, splits, hotspots; `.npy` fields `[moment][tile]`) → viewer. No exporter is needed. Older worlds are generated again.
- **It will look tiled too**, since the history has 235 km tiles. Heights are blended between tile centres on screen; plate and
  crust type stay sharp. The caption says so. Fine relief for every moment would cost 1–2 h per world, so no.
- **Edge kinds** come from the relative motion across each edge: apart, together, sideways. Sideways within ±20° of the edge (Bird 2003, p. 46).
  Colours follow the plate's number; a join or split shows as a marked event, since numbers change there.
- **Speed target:** 30 frames a second while playing at 1600 × 900 on the built-in Intel graphics; a world opens in 2 s; a moment is
  ready in 30 ms **[g]**. A plain Explorer frame took 1.8–2.3 ms there **[m, 17 Dec]**.
- **Tested without a person:** Rust tests on a made-up world of two plates with known edge kinds; a headless check that opens a
  world, steps through all moments and layers, and compares clicked values with the file; screenshots under a virtual display.

## 4. The open faults of the fine relief

| Fault | Known (measured) | Tried | Next step | Check and stop |
|---|---|---|---|---|
| **Tile grid at continental margins** | steep pixels sit on tile edges 1.31–1.37 × chance on land (limit 1.10, Earth 1.02); was 2.0. All of it from margins; narrow seas limit how far a coast may move | smooth tile means (withdrawn: fits Earth worse); coasts finer than tiles (large gain in this count, small gain to the eye); a wider weight (no gain) | measure again after the speckle repair; no new method known | seeds 1–3 and Earth, `g2_grid_test.py`. One round; if above 1.10, it stays NOT MET and is recorded |
| **Speckled coast** | where the coast shift folds, neighbours take heights from far apart (question 202). **New:** one-pixel islands 0 → 51 after the coast step → 214 after the *texture* step (Earth 115). So the fold is only part of it | nothing yet | (a) a shift that cannot fold, refitted once on Earth; (b) look at the texture step near sea level | no fold (exact test); one-pixel islands and lone peaks near coasts at most 1.25 × Earth's (now 1.8 × both). Two rounds, then stop |
| **No plains, too steep** | median land slope 0.0056 on Earth's own moment, 0.0087 on seed 1, Earth 0.0022; land flatter than 1 in 1000: 1 % on seed 1, Earth 28 %. Texture is spread evenly; real land is part flat, part rough | erosion strength (no help) | roughness drawn per region from Earth's real spread; only then deposition by rivers (both papers are here) | fit on Earth only: median slope within 1.5 ×, flat share at least half of Earth's. One round each, then report |
| **Land stands too high** (behind the third) | land below 500 m on seed 1: 43 % at 5 Myr, 10 % at 100, 3 % at 250, 5 % at 500; Earth 53 %. Continents shrink and the kept water sits in old, deep sea floor (diagnosed 18 Dec) | sourced start, stretched margins | **not in this line:** it would change the plate rules. Way round: choose an early moment | – |

Limits marked in the last column are proposals; the coordinator fixes them before the first number they judge. The new counts are from one
world at 0.25°, with a simple count of mine (`out/worldplan/look.py`), not a reviewed tool.

## 5. Pieces, order, prices
Hours are an agent's wall-clock hours with builds, tests and review at 2 threads **[e]**. "Machine" is computing at 1–2 threads, builds not
counted. Only generating (2 min) and the remap (0.6 min) are measured.

| # | Piece | Hours | Machine | The owner sees | Needs | Risk |
|---|---|---|---|---|---|---|
| 0 | Show: existing fine relief of seeds 1–3, imported, opened in the viewer | 1 | 10 min | **Checkpoint A:** 3 worlds, before and after | – | low |
| 1 | Join up: `generate --fine` in one step; viewer reads relief at 0.25° | 2–3 | 10 min | same worlds from one command | A | low |
| 2 | History file (`--history`), with tests | 1–2 | 10 min | – | SPEC addition | low |
| 3 | Mode, first version: globe and map, slider, play; relief, plates, crust type, crust age, sea-floor age | 3–4 | 5 min | **Checkpoint B:** 10 pictures and a short film | 2 | medium: looks tiled |
| 4 | Edges by kind, motion arrows, belts, hotspots, events, click | 3–4 | 5 min | **Checkpoint C** | 3 | medium: edge kinds flicker |
| 5 | Speckled coast, then the margin grid measured again | 2–3 | 30 min | **Checkpoint D:** coasts close up | A | medium |
| 6 | Plains 1: roughness by region | 3–4 | 40 min | **Checkpoint E:** land close up | 5 | high: may not look better |
| 7 | Plains 2: deposition by rivers | 4–6 | 60 min | as E | 6 | high |
| – | Generator panel in the viewer | 6–10 **[g]** | – | – | owner | not planned |

- **Sum:** pieces 0–5: 12–17 h; with the plains 19–27 h.
- **Order:** 0 first. Then 2, 3, 4 (one worker) beside 1, 5, 6, 7 (another). Alone: 0, 2, 3, 1, 4, 5, 6, 7.
- **First to show within a few hours:** piece 0 after about 1 h, piece 3 about 4–6 h later.
- **Load on the physics:** at most 2 threads a worker, 4 with both; about 3 h of computing in all, no run above 5 min. A new
  work folder needs its own build (about 5 min at 2 threads **[m, 18 Dec]**) and some GB of disk. The line stops whenever asked.
- The acceptance test of the plate rules (about 35 min) is not needed: no piece changes them. A test shows the heightmap is unchanged.

## 6. Draft for SPEC.md (P10, after G3; for the owner's approval)
> - **G5, plate-history mode:** `toyclim world generate --history <Myr>` keeps the history's moments in `worlds/<name>/history/`. A third
>   viewer mode shows them: time slider and play; layers relief, plates, crust type, crust age, sea-floor age; plate edges by kind, belts,
>   hotspots, plate motion; a clicked place's plate, crust thickness and age; globe and flat map. It reads no climate run and
>   changes no plate rule. Heights blended between cells are labelled as such.
>
> **Accept:** (a) `heightmap.npy` and `plates.json` are byte-identical with and without `--history`, and the history files on 1 and 8 threads;
> (b) the last moment in the file equals `moment.csv` to its printed digits; (c) on a two-plate test world every edge
> cell gets the known kind (spreading, sinking, sliding); (d) headless: every layer of every moment draws, and values at 20
> clicked places equal the file's; (e) at least 30 frames a second in play at 1600 × 900 on the owner's machine (built-in Intel graphics); (f) screenshots
> of every layer at start, middle and end in `docs/figures/P10/`, looked at and described; the owner checks the visuals.

Now in SPEC.md, P10.

## 7. What only the owner can decide
**Answered by the owner on 2026-12-29:** 1 yes: pieces 0 to 4, one worker, 2 threads; piece 5 after the first pictures; plains later.
2 yes, as drafted. 3 at checkpoint A; off until then. 4 only with `--fine` until the coasts are mended. 5 a known limitation now;
"open the plate rules for the land's height" is priced as a piece of its own after checkpoint C. 6 stays as recorded. 7 not now.
The questions as they were asked:
1. May the line start, and with which pieces? Proposal: 0–5, and the plains only after checkpoint D.
2. The SPEC.md addition above.
3. The finer coasts are off "until the owner has seen them". After checkpoint A: on for generated worlds?
4. Should `generate` make the fine world by default, or only with `--fine`? Proposal: with the flag until checkpoint D.
5. High land and few lowlands: record as a known limitation (proposal), or open the plate rules again later as their own work?
6. Does the old-sea-floor limitation stay as recorded? The advisor and I propose yes.
7. The generator panel: wanted at all, and when? Proposal: not now.

## 8. Prices asked for at checkpoint C (2026-12-29)
Hours as in section 5, all **[e]**. Nothing here is decided.

### Shelf and water (step d of `p10-g2-relief.md`)
| part | what | hours | machine | risk |
|---|---|---|---|---|
| d1 | Solve the fine map's sea level so that it holds the moment's water. Measured need: 29–31 m lower, land +0.1 to +0.2 points (seeds 1–3) | 1–2 | 5 min | low |
| d2 | A shelf and a slope along the continents' edges, inside the margin cells | 3–5 | 20 min | medium: a cell is 235 km wide, the shelf must not show the cells |

- **Need, measured:** the sea shallower than 200 m is 1.2–1.9 % of the sea on seeds 1–3.
- **Source for the widths:** Harris, Macmillan-Lawler, Rupp & Baker (2014), "Geomorphology of the oceans", Marine Geology 352, 4–24,
  read only through the authors' site (bluehabitats.org, pages 1660 and 1662), not the paper: shelf 88.2 km wide on passive margins, 31 km on active, 57 km in all;
  slope 46, 35.6 and 41.5 km. This fits the history, which knows which margins are active.
- **Missing:** the depth of the shelf's edge. The site gives only its range, 20–550 m ("commonly defined as 200 m"). Either the paper is found, or the depth is measured
  on ETOPO with a reviewed tool (+1–2 h).
- **To decide first:** whether a margin cell keeps its mean height (then the sea floor beside the shelf gets deeper) or the shelf may take water from the deep sea.

### Opening the plate rules for the land's height
| part | what | hours | machine | risk |
|---|---|---|---|---|
| h1 | Find the cause on the present rules: how much of the height comes from shrinking continents, from old deep sea floor, from the start | 2–3 | 15 min | low |
| h2 | One rule at a time, each with a source, tests and the acceptance on ten seeds (about 35 min a pass, above this line's 5-minute bound) | 8–16 | 2–4 h | high: may not reach Earth's share of low land |

- **Known so far** (`docs/progress.md`, 17 and 18 Dec): continents shrink while the water stays; the wearing-down took 1.2–1.6 times Clift's (2009) rate and the arcs
  gave 0.22–0.29 of it (before the rules of 18 Dec); plates open at 0.5–0.8 of Bird's speed, so the sea floor is old and deep.
- **Price beyond the hours:** every world of every seed changes; worlds made before can no longer be made again with the new program.
- **Proposal:** h1 alone first; the owner decides on h2 with its numbers.

## 9. Why the land is so high: h1 answered by reading (2026-12-30)
From the saved histories of seeds 1–3 (201 moments each; cells counted equally); no rule changed. Land below 500 m as a share of the land; Earth 0.53 (ETOPO5, by area).

| Myr | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| 0 / 50 / 100 | 0.52 / 0.27 / 0.10 | 0.50 / 0.24 / 0.17 | 0.38 / 0.18 / 0.17 |
| 250 / 500 | 0.03 / 0.05 | 0.19 / 0.19 | 0.15 / 0.11 |

**The land does not rise; the sea falls.** Against a fixed level the median height of the continents rises by only 17 to 153 m; the sea level drops by 0.55 to 1.0 km within 250 Myr:

| from 0 to 250 Myr | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| sea level [m] | +330 → −676 | −11 → −559 | +384 → −182 |
| median height of continental crust, fixed level [m] | 618 → 688 | 276 → 293 | 804 → 957 |
| mean depth of the sea floor, same level [m] | −4930 → −5494 | −4934 → −5323 | −4931 → −5262 |
| mean age of the sea floor [Myr] | 64 → 149 | 64 → 141 | 64 → 137 |
| continental share of the sphere (at 500 Myr) | 0.409 → 0.346 (0.322) | 0.410 → 0.386 (0.368) | 0.410 → 0.375 (0.363) |

**Two causes, by putting one thing back to the start's and solving the sea level again with the same water** (share below 500 m, mean over 200–300 Myr):

| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| as it is | 0.03 | 0.15 | 0.14 |
| with the start's sea-floor depths | 0.14 | 0.36 | 0.18 |
| with the start's continental area | 0.10 | 0.24 | 0.16 |
| with both | 0.47 | 0.41 | 0.29 |
| with the start's continental heights too (the start) | 0.52 | 0.50 | 0.38 |

1. **The sea floor grows old and sinks.** Floor younger than 10 Myr is made at 1.4–2.2 km²/a (what is left of it), 2.9–3.1 at the start, Earth 3.4 (Bird 2003). A third to a half of the floor is older than 150 Myr after 100 Myr, 5 % at the start.
   Rules behind it: plate speeds and number, and which floor goes under.
2. **The continents lose area**, 10 to 21 % in 500 Myr; the sea spreads over the freed area. On seed 1 the volume of continental crust falls by 18 % and its mean thickness rises by 4 %, so the loss is mostly crust worn away and not returned, and in the first
   100 Myr mostly thickening by collision (area −10 %, volume −4 %). Rules behind it: decay of belts, what returns to the margins, yield of the arcs.
3. Mountain building itself is a small part: the last step in the table, 0.05–0.09.

**What could be changed (nothing built; the owner decides).** Hours estimated, without the machine time (below).

| change | source | hours | what the reading says |
|---|---|---|---|
| more sea floor made: speeds, plate number (*not* old floor first under, see below) | Bird (2003), 3.41 km²/a; Müller et al. (2008) for the age, not read | 5–9 | alone 0.14 / 0.36 / 0.18. Earlier test: 7 or 8 plates in place of 5 made 15–46 % more floor, but also wore down more continent |
| continents that keep their area: less decay or more return, higher arc yield | Clift et al. (2009): 2.9 km³/a lost, 3.8 gross arc yield | 5–9 | alone 0.10 / 0.24 / 0.16 |
| both (needs both open; old floor first under has no source) | as above | 9–16 | 0.29–0.47, still below Earth's 0.53. **Neither alone is enough** |
| less water | – | – | would make it worse: the sea falls further |

### Which rule lets old sea floor survive, and is it the same repair?
**The rule:** sea floor that belongs to a continent's plate travels with it and can only sink at a trench that already is that plate's edge. A new trench starts in one case only: when a split is needed to keep the number of plates, and then
only on the largest plate, as a collapsing transform, whose path may not touch a continent (question 115; 0–9 times per 500 Myr). **No rule turns a quiet continental margin into a trench, and none lets a trench move into an old basin.** The old floor lies
where that says: in aprons along quiet margins, 0.75–0.93 of it nearest to a coast of its own plate (18 Dec).

**Partly the same as cause 1.** Same method as above, on the present floor:

| mean over | 200–300 Myr | | | 400–500 Myr | | |
|---|---|---|---|---|---|---|
| seed | 1 | 2 | 3 | 1 | 2 | 3 |
| share older than 200 Myr | 0.33 | 0.30 | 0.27 | 0.34 | 0.31 | 0.33 |
| made (what is left of the last 10 Myr) [km²/a]; Earth 3.41 | 1.48 | 1.64 | 1.79 | 2.20 | 2.20 | 2.30 |
| sea level higher with the start's floor by [m] | 545 | 398 | 343 | 350 | 311 | 296 |
| … without the floor older than 200 Myr | 287 | 304 | 284 | 390 | 309 | 354 |
| … with every age as if floor were made at 3.41 | 629 | 519 | 462 | 281 | 280 | 239 |
| land below 500 m: now | 0.03 | 0.15 | 0.14 | 0.05 | 0.16 | 0.13 |
| … without the floor older than 200 Myr | 0.06 | 0.31 | 0.17 | 0.07 | 0.28 | 0.18 |

- Around 250 Myr the old floor explains 0.5 to 0.8 of cause 1, and too little new floor explains all of it (the two overlap). Around 450 Myr the old floor explains all of it.
- So one repair of the old floor would remove the known limitation **and** most of cause 1, but **not cause 2**, and alone it brings the land below 500 m only to 0.06–0.31.
- **That repair has no source.** Question 170 was closed on 22 December for this: Baes et al. (2011), Chertova et al. (2014) and Duarte et al. (2013) support trenches entering old basins on narrow paths; the one observed speed (Gibraltar, 3–6 mm/a) is too slow, and a faster rule
  would be fitted to the wanted age. Unless a new source is found, only the sea floor made (speeds, plate number; Bird 2003) is open to change. By the table it would lift the sea level as much around 250 Myr and less later.

### Machine time of the acceptance
- One pass (`acceptance_ten_seeds`, seeds one after another, each on 1 and on 2 threads side by side): about 20 min at 3 threads as noted in the test, 35 min on a loaded machine: **1 to 1.75 thread-hours**. The record of 1 Gyr on three seeds: 15 min at 3 threads, 0.75 thread-hours.
  Three worlds with saved histories, to see the land: 3–5 min at 2 threads. All from earlier notes and the saved wall times (68–118 s a history), none measured today.
- Passes expected **[guess, from the rules of 17–19 December, which took one to three]**: three for one change.

| | passes | wall time at 3 threads | thread-hours |
|---|---|---|---|
| one change: 3 passes, 1 record, about 6 tries on three worlds | 3 | 1.6–2.5 h | 5–7 |
| both changes: 3 each, 2 together, 2 records, about 14 tries | 8 | 4–6.5 h | 11–18 |

The acceptance does not look at the land's height at all; a row for it would have to be written first.

The start itself has 0.38–0.52, below Earth: a second, smaller question (its thin margins).
