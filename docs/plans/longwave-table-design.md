# Design of our own longwave table

29 Dec 2026, ordered by the owner ("tune first, and design the table beside it"). **A design on paper. Nothing is built, fitted or switched on.**
Stage A, a reading of the published table as it stands, is done: `longwave-table-stage-a.md`. Marks: [m] measured or read at the source, [e] estimated, [g] guessed.

## In plain words
**It is not a table for all planets. It is a table for nitrogen air like ours and somewhat beyond:** 0.3 to 3 bar at the ground, CO2 from zero to 1 %,
dry to very moist, with or without ozone. That holds every planet of milestone P7 that uses our full longwave. Air of CO2, hydrogen or steam, and 3 to 10 bar, stay out.

- **Ben 1:** yes, its longwave would be cured. The table ends at 160 K, Ben 1 goes down to 137 K, but that air is so thin that holding the edge costs nothing we can see. Whether Ben 1 then passes is not known.
- **Planets without CO2:** yes. This is where today's scheme fails and the table is good.
- **Thick air:** good to 3 bar, useless at 10. But items 2 and 9, our thick planets, run on the simple gray scheme and wouldn't use the table at all.
- **Moist hot air, the place where the last attempt died: not yet.** The published table sends 4 to 9 W/m2 too much heat to the ground there.
  We know why: its makers have since found that vapour absorbs less between the lines than they had thought. That must be renewed first.

**Still needed before building:** the newer vapour numbers themselves; we may use them locally (407) but haven't found them printed. **And the owner's answer (403)** on what may be passed on.

## 1. What we build on
**RRTMGP longwave data v1.9.3**, github.com/earth-system-radiation/rrtmgp-data, tag v1.9.3, commit dd983b1 (sha256 in `tools/rrtmgp_table.py`) [m].

**For question 403 there are two sources, to be answered apart.**

**Source 1, the table: BSD 3-clause.** File `/LICENSE` of that repository at v1.9.3: "BSD 3-Clause License. Copyright (c) 2015-2018, Atmospheric and Environmental Research
and Regents of the University of Colorado. All rights reserved. Redistribution and use in source and binary forms, with or without modification, are permitted provided that"
three things hold: the notice stays with it, it is reproduced with binary forms, and the holders' names aren't used to promote products made from it.
- **It covers the data, not only code:** the repository holds almost only data; its README says "This directory contains data for use with the RRTMGP k-distribution"; `CITATION.cff` says `type: dataset`, `license: BSD-3-Clause`.
  The program lives in another repository (rte-rrtmgp) with a licence file of its own. *Against it:* the table files themselves name no licence, and Zenodo's entry for v1.7 says only "other-open".
- **It covers the published table, not AER's line files or continuum.** Those stay on this machine and are only used to judge.
- The paper (Pincus et al. 2019, doi:10.1029/2019MS001621) is CC BY-NC-ND; that is the text, not the data.

**Source 2, the change of the water continuum: Mlawer et al. 2024, AER's own work** (doi:10.1029/2024JD041366). The paper is **CC BY-NC 4.0**: use with the source named, not for commercial purposes. Our MIT licence allows commercial use, so the two don't fit without thought.
- **The supplement (looked for on 29 Dec, not opened).** The publisher's page and the preprint's page refuse automatic reading, and I didn't go round that. By the paper's own words it holds figures S1 to S11 and a text S2, on heating rates, brightness temperature and climate feedback;
  the paper mentions no table of continuum strengths in it. The paper itself shows the strengths as curves only (Figs. 2 to 4). So the supplement probably doesn't give us the numbers.
- **The paper's data, Zenodo 10909710 (59 MB), have terms of their own: CC BY 4.0,** free to use and pass on, commercially too, with the source named. I stopped there: **not downloaded.**
  By its description it holds the retrieval's inputs, the Python script that derives the strengths, and a sheet of other laboratories' measured values (self, foreign, temperature). It doesn't name the finished strengths. They might be derived again from it; that is work not priced here.
- *Open:* whether that file may be opened. Without numbers from somewhere, stage B can't start.

**None of us is a lawyer.** This is a reading of the texts. *Until the owner has answered 403, nothing computed from either source is pushed.* Stage A pushed errors of columns only.

| what the table holds [m] | |
|---|---|
| gases | vapour with its continuum, CO2, O3, CH4, N2O, CO, O2, N2-N2, some CFCs |
| range | 160-355 K in 15 K steps, 1 Pa to 1096.6 hPa, 10-3250 cm-1, 128 or 256 terms in 16 bands |
| made from | LBLRTM 12.8, AER lines 3.6 (mostly HITRAN 2012), **continuum MT_CKD 3.2** (Pincus et al. 2019) |
| pairs of gases | in each band the two strongest are tabulated by their mixing share, nine steps; the weaker ones are added at one pressure |
| zero CO2 | a node of its own: vapour alone. From 10 ppm down it fades out smoothly |
| reference mixture | the order of the terms was fixed with 355 ppm CO2 and Earth's vapour (at most 0.5 % by volume); without CO2 the terms are the same, only not in the best order |
| more vapour than that | no ceiling. The share goes to its last node; the continuum goes on growing rightly. Lines broadened by vapour itself aren't followed. Seen columns reach 87 g/kg and 506 kg/m2: no worse there than at 50 kg/m2 |
| with no absorber | keeps a small rest, up to 11 W/m2 down on the thickest columns; our own table must drop it |

## 2. Other sources, and why they don't replace it
| source | licence as written | why not alone |
|---|---|---|
| ExoMol: H2O (POKAZATEL), CO2 (UCL-4000) | its licence page: **CC BY-SA 4.0**; its copies on Zenodo (5722861, 5716786): **CC BY 4.0** | no ozone, no continuum, no line coupling, coarse widths; the Zenodo water copy has no line files |
| Chaverot et al. 2025, Zenodo 24169377, 5359158 | CC BY 4.0; to 1000 K and 100 bar | from HITRAN lines; for the water continuum it points to MT_CKD. **The way to thick air** |
| HITRAN 2024 lines; N2-N2, CO2-CO2 | asks for citation; no licence text found | not said whether it may be passed on: only judges |
| AER lines, MT_CKD 4.3 | research only, no products sold | clashes with our MIT licence: only judges |
| GEISA 2020 | none found on its legal page or FAQ | not said |
| BPS water continuum (doi:10.1029/2010JD015505) | no file or licence found | self part only from 800 cm-1 |
| ecRad's finished 32 terms | Apache 2.0 | decided: not read now (385); Earth's gases only |

**Fallback, if 403 is answered no.** Own spectra from ExoMol lines with our line-by-line tools: 15.3 GB of water and 1.1 GB of CO2 lines, packed [m], some 100 to 200 machine hours [g].
Ozone and the water continuum would still have no open source. So the table could not serve moist air, which is what we need it for. **My advice then: don't build.**

## 3. Which planets lie where
Lowest and highest layer of one saved day each [m, `out/` of the named runs]; CO2 as in the case.

| planet | ground, bar | coldest / hottest layer, K | vapour, most in a layer / column | CO2, ppm | against 160-355 K, 1.1 bar |
|---|---|---|---|---|---|
| 1, 2 (gray) | 1; item 2 to 1.7 | 171-212 / 322 | 74 g/kg / 240 kg/m2 | – | **doesn't use the table** |
| 3 Ben 1 | 1 | **137** (54 terms), 165 (today) / 308 | dry | 400 | **outside, cold:** 3.3 % of the air |
| 3 Hab 1 | 1 | **152** / 294 | 12 / 40 | 400 | **outside, cold:** under 1 % |
| 4, 3000 K star | 1 | 229 / **337** | 25 / 104 | 0 | inside, near the hot edge |
| 5, Sun, frozen | 1 | **142** / 242 | 0.2 / 0 | 400 | **outside, cold: 14 % of all its air** |
| 5, red star | 1 | **158** / 304 | 24 / 86 | 400 | at the edge |
| 6, 1200 W/m2 | 1 | 198 / **365** at the top | 13 / 43 | 0 | **outside, hot;** the heat up there is today's fault itself |
| 7, 0 and 23.5 degrees | 1 | **154** / 305 | 24 / 88 | 380 | at the edge |
| 7, 54 degrees | 1 | **145** / 314 | 40 / 174 | 380 | **outside, cold:** 1.3 % |
| 7, 60 and 90 degrees | 1 | **128** / 327 | 73 / 338 | 380 | **outside, cold,** and the wettest |
| 9 (gray) | 0.3, 1, 3 | 208 / 316 | 17 / 136 | – | **doesn't use the table;** two thirds of its air above 1.1 bar |

- **One gap:** item 5's frozen planet has a seventh of its air below 160 K. Holding the edge is shown harmless only for thin air. It gets a row of its own (section 6, P6).
- Items 4 and 5 are read from one planet each, item 4 from the coolest day available; other stars may lie elsewhere. The other planets of items 4 and 6 have not been run.

## 4. How the range is widened, and what happens outside it
| direction | how | judged against | price |
|---|---|---|---|
| cold, 160 to 130 K | hold the edge's absorption, true emission. If P6 misses: two more nodes, computed openly from Chaverot's tables (50 K up) | our line by line (130 K up) | none; else about 3 h of machine |
| 1.1 to 3 bar | hold the edge, as in stage A | the same (to 13 bar) | none |
| 3 to 10 bar | new nodes at 2, 4, 10 bar from Chaverot's tables | the same | 5 to 10 h of machine; **not planned, no P7 planet needs it** |
| CO2 above 1 % | not planned | – | – |
| 355 to 365 K | hold the edge | RRTMG | none |

**When a planet leaves the range, the model tells and goes on** (the rule of `docs/tested-range.md`): absorption stays at the edge, emission follows the true temperature,
straight lines are never carried on (they missed at 137 K). The run's health file gets the number of cells outside, their largest share of a column's air and the extremes.
**At the start** the model warns if the case has more than 3 bar, more than 1 % CO2, or a background gas other than nitrogen or air.

## 5. The method
1. **Renew the continuum first (stage B).** One factor per band for vapour against itself and one for vapour against air, on the table's own numbers. Not fitted to columns: taken from the published change
   (Mlawer et al. 2024, doi:10.1029/2024JD041366: self part in the window 10 to 30 % weaker, foreign part stronger). Paper under CC BY-NC, hence question 407.
2. **Groups of wavelengths that never mix:** 10-250, 250-500, 500-630, 630-820 (CO2), 820-980 with 1080-1180 (window), 980-1080 (ozone), 1180-1800, 1800-3250 cm-1.
   Emission and cloud absorption are then exact per group, and a cloud needs one number per group (after Hogan and Matricardi 2022, p. 2 and 10).
3. **Inside a group neighbours are merged,** in the order of the height where they cool most (the same paper, p. 6 to 9). Start: 32 terms; second and last size: 48.
4. **Each gas adds its own absorption:** vapour lines (p, T), vapour continuum (T, twice), CO2 (p, T), ozone, CH4, N2O, N2-N2. No table of mixtures. So a gas that is absent adds exactly nothing,
   and CO2 has terms that hold it nearly alone.
   *Risk:* RRTMGP tabulates pairs because simple adding is not exact. The first step of stage C measures that loss on the 128 terms, before any merging.
5. **A few strengths are then adjusted** on training columns against the full renewed table, at most two rounds, all planets with equal weight, moist hot air among them. No observation and no benchmark enters.
6. **One slant per band.** One slant for all (1.66) costs 2.4 W/m2 in the wettest air. RRTMGP publishes a slant per band by the column's passage (`optimal_angle_fit`); it costs no time. Not tried yet.
7. **Time per step:** 32 terms about 1.6 times today's, 48 about 2 [e, from 4.7 ms per term at T42 on 4 threads]. File: well under 1 MB [e].

## 6. Judging
**Columns.** 300 to train and 150 unseen, drawn by a script with a fixed seed from saved runs, by planet and by *different* days: Earth, items 3 to 7, made-up air from 0.3 to 3 bar.
The unseen ones are drawn, computed and sealed before the first merging. The 400, the 170 and the 104 are used up and only practise. The older sealed set stays closed.

**Judge and what is independent.** Table and judge come from the same family: HITRAN lines, and a water continuum by the same group. So:
- *The judging can show* that shrinking, adding gases, slants and edges are right, and that our tools read rightly.
- *It cannot show* that the lines or the continuum are true. An error common to both stays unseen.
- *Partly independent:* our line-by-line program is our own; its lines and its continuum are newer editions. Stage A found the continuum difference exactly this way.
- *Truly independent, to be added as information:* 5 clear columns with ExoMol's calculated water and CO2 lines; and the measured skies behind the newer continuum (Mlawer et al. 2024, two field sites).

**Pass rule: FROZEN on 30 Dec in `longwave-table-rule.md`, with stops and calendar; that text holds. Below the draft it came from.** Unseen columns, once, all rows counted. Limits are existing ones, none new and none wider.

| row | what | limit from | today's form, tried once on the seen columns [m] |
|---|---|---|---|
| P1 | the owner's four parts and the additions, 110 rows | closed attempt | 80 beyond, 7 without a number |
| P2 | unseen columns redrawn 2000 times: at most 15 % of draws break a row of the four parts | closed attempt | not computed |
| P3 | the 42 rows at 0, 10, 50, 100, 180, 280, 348 ppm | `longwave-low-co2.md` | 36, 28, 22, 19, 19, 16, 0 beyond |
| P4 | cooling at sigma 0.053 without CO2, within 3.5 (item 4) and 2.8 K/day (item 6) of line by line | the same | 8.6 and 6.1 off: beyond |
| P5 | 54 degree planet: poles less equator 2, each 5 W/m2 | closed attempt | -4.3; -10.3; -6.0: beyond |
| P6 | cold air: Ben 1 within 5 W/m2, layers below 140 K within 0.1 K/day; **item 5's frozen planet the same** | closed attempt | not computed |
| P7 | ozone 2 W/m2 and 0.15 K/day; no absorber, no heat; clouds: exact tests of made-up layers | closed attempt | has no such term |

*Hard to reach, said now:* P1's limits for heat to the ground in moist air (1.5 and 2.1 W/m2) are narrower than the change of the continuum itself (3.4 and 5.8). They are kept.
P3 is judged line by line (408), RRTMG printed beside. Today's numbers in the table, and the 8 to 12 rows the full table misses, are against RRTMG and have to be read again.

## 7. Price, order, stops
Stage A was priced at one worker day and under one machine hour; it took 9 minutes of machine and well under an hour of work. So I give working hours, not days [e]. Waiting for answers and reviews comes on top.

| stage | work, h | machine, h | **stop if** |
|---|---|---|---|
| **A. full table, seen columns** | done | 0.15 | – |
| *Gate: 407, numbers found* | | | no: stop. Without it the moist rows can't be met |
| **B. renew the continuum,** same columns, once | 1-2 | under 1 | moist rows of P1 still missed with the full table |
| *Gate: 403* | | | no: stop, see the fallback |
| **C1. gases added singly, 128 terms** | 1-2 | 1 | loses more than half of any limit's margin |
| **D. new columns and references,** sealed | 1-2 | 5-10 | – |
| **C2. shrink to 32, then 48** | 3-6 | 5-20 | two rounds without P1 on the training columns |
| **E. judging, once** | 1 | 1-2 | any counted row missed: no second look |
| **F. in the model,** off by default: single-column conservation, bit for bit when off, speed, Ben 1 and one Earth year | 4-8 | 10-20 | conservation fails; slower than 2.3 times today |

Together 11 to 21 hours of work and 25 to 55 machine hours [e], under 20 GB of disk. A new longwave means tuning Earth again (20 to 40 machine hours, earlier estimate), and that is the larger price.
**What can be checked first in a day:** B and C1. They decide most of it.

**Honest odds [g]:** stage B cures the moist rows of the full table: two in three. All of it passes the rule: **two in five.** Without the numbers: under one in ten.
Against it: narrow limits in moist air; a shrunk table is always worse than the full one; the last attempt died on exactly that margin.
For it: full table and today's scheme differ by 4 rows against 80, and CO2-free, dry, cold and high air are already right.

## 8. Questions
- **403, the owner's:** may a table shrunk from RRTMGP be passed on with its copyright notice and licence text? And may one whose vapour was corrected with AER's newer numbers (paper CC BY-NC)? Two sources, section 1. Needed before anything computed from it is pushed.
- **407 (was 348), decided 29 Dec, advisor in the owner's place:** the supplement may be opened. Numbers with their source named may be used **in local work only**; nothing derived from them is pushed before 403 is answered.
  Data under terms of its own: stop, name the terms, accept none. That is where it stands (section 1, source 2).
- **408 (was 347), decided the same way:** the 42 rows without or with little CO2 are judged **line by line, limits unchanged,** with RRTMG printed beside. Older results stand as recorded, against RRTMG.
