# P10: the pass rule for the land's height, written before any plate rule is touched (2026-12-31)

**Decided by the owner on 31 December 2026, 10:29 (questions 438, 439 and 440): yes to the rule as written here.** The three deciding numbers are read on the ten unseen worlds 411 to 420, the guards on forty, 411 to 450.
No plate rule is changed yet. Today's rules were measured once on the forty worlds on 31 December, 18:18 to 19:11 (section 3, "The baseline"); their folder is closed. The owner asked for this text on 30 December as a condition for changing the plate rules.

## For the owner: one page in plain words

**What is wrong.** Our generated worlds have their continents too high. On Earth, a bit more than half of the land lies below 500 metres. In our worlds it is about a tenth. On Earth a quarter of the land lies above 1000 metres; with us it is well over half.
The worlds do not start that way. In the first 100 million years the sea falls, because the sea floor grows old and sinks and because the continents lose area. The land is left standing high.

**What may be changed.** You agreed to two changes, each with a published source:
1. more new sea floor, at the rate measured on Earth;
2. continents that lose less of their crust, or get more of it back, as in the published accounts for Earth.

**How we will judge it.** Three numbers decide:
- at least 46 % of the land lies below 500 metres (Earth 55, our worlds today 9);
- at most 28 % of the land lies above 1000 metres (Earth 25, today 62);
- the coarse map that the climate model reads also shows at least 42 % of the land below 500 metres (Earth 52, today 22).

The limits are looser than Earth's own numbers on purpose. Africa is a normal continent and has only 46 % low land. A generated world may be as different from Earth as Earth's own continents are from each other, but not more.
Four more numbers must not get worse than today: the height of the highest ground, how much of it stands directly at the sea, the area of the continents, and how much of the globe is land. The last one stops a false success: if the sea simply drowned the land, what is left would also be low. The first change is meant to raise the sea a little, so for the land's share we count from what the change should bring, and never let it fall below 25.5 % of the globe (today 30, a drowned world 24).
The three deciding numbers are read on ten new worlds. For the four guards ten are too few, because worlds differ so much from each other by chance; they are read on forty, the same ten and thirty more. "Today" is measured on these forty worlds, once, before anything is changed. Beside every middle number we show the worst of the worlds. Two numbers are only shown.
**Today, measured on the forty worlds** (31 December; middle and worst):

| must not get worse | Earth | today | worst world | limit |
|---|---|---|---|---|
| highest 1 % of the globe starts at | 3260 m | 5120 m | 5810 m | at most 5840 m |
| of that ground, directly at the sea | 4 % | 44 % | 78 % | at most 54 % |
| continents, share of the globe | 38 % | 34.3 % | 31.7 % | at least 32.8 % |
| land, share of the globe | 29 % | 29.3 % | 26.2 and 33.8 % | at most 31.0 %, at least 27.2 % |

**The guards are still coarse.** The highest ground must rise by about 900 metres, or the continents lose a sixteenth of their area, before the rule surely sees it. The land must shrink from 29.3 to about 26.6 % of the globe.
A smaller worsening passes the rule. If it can be seen in the printed numbers, it is told to you in words all the same.

**One verdict, on both changes together** (question 451, 31 December). The forty worlds are opened once. Each change alone is first tried on worlds we already know (seeds 1 to 3 and 401 to 406). That tells us what it does, but it is no verdict.
If both together do not pass, the forty are not opened a second time. What we then know about which half is to blame comes only from the trials on the known worlds, and we say so.

**What I expect.** Much better, but probably not a full pass. If both causes were removed completely, the low land would come to about 41 %, and the limit is 46. The real changes will remove less than everything. I say so now so that nobody moves the limit later.
Two faults will stay whatever we do here: the highest ground is too high, and too much of it stands at the coast. Neither of the two changes is aimed at that.

**What it costs in machine time.** Trying a change on three worlds takes about 7 minutes on two threads. The forty new worlds for the verdict take about 55 minutes on two threads. The older technical test of the plate history must be run again beside it, about half an hour on three threads, and its long version, a quarter of an hour.
Together about an hour and a half before a verdict. Before all that, today's rules run once on the forty worlds: about 50 minutes on two threads. On a loaded machine a third more. The programming takes longer than the runs.

**A third change, which is not allowed by your yes.** On Earth, rivers fill the sunken edges of the continents with mud and sand; that makes the shallow seas along the coasts. Our plate history does not do this. Doing it would give the shallow seas by itself, but it would not cure the high land: the sea would rise by only 10 to 50 metres.
It is a separate matter, it is not part of your yes of 30 December nor of that of 31 December, and nothing in this rule depends on it.

## 1. What is wrong today (measured)

From saved histories, 500 million years, nine worlds (seeds 1 to 3 and 401 to 406); by area. "Tiles": the plate history's own cells of about 235 km; Earth's column is ETOPO averaged on the same tiles (ice surface, not bedrock). "T42": tiles cut to the climate model's resolution, heights of the pixels that are land on the tiles.

| | Earth | today, middle of nine | lowest to highest |
|---|---|---|---|
| **Tiles:** land, share of the globe | 28.9 % | 30.0 % | 27.7 to 33.8 |
| land below 500 m | **54.9 %** | **8.8 %** | 4.3 to 18.8 |
| land above 1000 m | **25.1 %** | **61.7 %** | 45.6 to 81.1 |
| land above 2000 m | 10.1 % | 14.7 % | 8.8 to 29.6 |
| middle height of the land | 436 m | 1194 m | 922 to 1474 |
| highest 1 % of the globe starts at | 3261 m | 4815 m | 3656 to 5635 |
| of that ground, touching the sea | 3.7 % | 50 % | 24 to 70 |
| of the highest tenth of the land, touching the sea | 6.4 % | 42 % | 33 to 57 |
| middle height within 300 km of the sea / beyond 600 km | 228 / 556 m | 1007 / 1314 m | 882 to 1301 / 869 to 1774 |
| width of the highest tenth (2 × area / outline) | 491 km; without Antarctica and Greenland 328 | 277 km | 236 to 307 |
| **T42:** land below 500 m | **52.4 %** | **22.2 %** | 18.5 to 30.6 |

(Counted by tiles instead of by area, the share of the highest 1 % at the sea is 28 to 73 % and Earth 1 %, as reported before. The two counts differ by the tiles' sizes and by where the 1 % is cut.)

**Over the history** (land below 500 m, tiles):

| Myr | 0 | 50 | 100 | 250 | 400 | 500 |
|---|---|---|---|---|---|---|
| seed 1 | 52 % | 27 | 10 | 3 | 5 | 6 |
| seed 2 | 49 % | 24 | 16 | 18 | 12 | 19 |
| seed 3 | 38 % | 18 | 16 | 15 | 14 | 10 |
| highest 1 % starts at, seeds 1 / 2 / 3 [m] | 1207 / 1437 / 1294 | 5062 / 4430 / 4715 | 5155 / 3360 / 3655 | 5503 / 4236 / 5085 | 5001 / 3834 / 2655 | 4592 / 3873 / 5060 |
| of it at the sea, seeds 1 / 2 / 3 [%] | 9 / 7 / 8 | 41 / 14 / 22 | 18 / 18 / 60 | 41 / 35 / 33 | 70 / 51 / 75 | 70 / 59 / 27 |

**What this says.**
- The damage is done in the first 100 Myr and does not heal.
- The whole land is lifted, not only the ranges: even land close to the sea has its middle at about 1000 m. Cause as found on 30 December (`world-side-line.md`, section 9): the sea falls by 0.55 to 1.0 km; the land itself hardly rises.
- **The ranges are not clearly too narrow.** 277 km against 328 km for Earth without its ice sheets, and Earth's ice-free continents reach from 215 to 414 km. At this tile size no fault can be shown.
- The high ground by the sea is a second fault with another cause: it grows during the history, so it comes from where collisions and arcs put their crust. That is my reading, not tested.

## 2. The two agreed changes and what they should do

| | 1: more new sea floor | 2: continents that keep their area |
|---|---|---|
| source | **Bird (2003)**, G3 4, 1027, doi:10.1029/2001GC000252. In `out/papers`; abstract and Table 3 read today, Table 1 (speeds, large plates) as copied out in `p10-plates-design.md` | **Clift, Vannucchi & Morgan (2009)**, Earth-Sci. Rev. 97, 80, doi:10.1016/j.earscirev.2009.10.003. In `out/papers`; abstract, sections 5.1 and 5.2, Tables 2 and 8 read today, Table 1 as copied out in `p10-plates-design.md` |
| what the source gives | area made on all boundaries 0.10787 m²/s = 3.40 km²/a; of it ocean ridges and ocean transforms 0.0964 = **3.04**, continental rifts 0.0115 = 0.36 | lost: 1.65 (sediment going under) + 1.35 (trench erosion) + 1.1 (delamination) + 0.43 (margins in collisions) + 0.4 (weathering) = 4.93 km³/a; arcs give back **3.8**, plateaus 1.1 |
| the worlds today (recorded, ten worlds, December) | 2.06 to 2.13 km²/a made | decay removes 4.1 to 4.2 km³/a, which stands for 2.9 of Clift's; arcs give 1.2 to 1.3 against 2.45 net |
| what it should do | younger, higher sea floor; the sea rises | the continents keep more than the 80 to 90 % of their area they keep now; the sea has less room and rises |

**Two notes for whoever builds it.**
- For change 1 Bird's number is **3.04 km²/a, not 3.41**: the larger one contains the continental rifts. Earlier texts of mine used 3.41 for the sea floor alone. 3.04 needs Earth's smallest plates, which tiles of 235 km cannot show; with Earth's fourteen largest it is 2.67 (`p10-sea-floor-change.md`, section 3).
- Plate speeds and the number of large plates (seven) are already Bird's. What the model lacks is the rest of Bird's 52 plates, and his total is above older ones "because of the incorporation of back-arc spreading". So change 1 means more and smaller plates, not faster ones.
  And the arcs' yield is per area of floor subducted, so change 1 also raises the arcs and helps change 2.

**What the numbers could become (estimated).** One cause at a time taken back to the start of the history, everything else as it is at 500 Myr, the sea level solved again with the same water. Middle of nine worlds:

| | today | sea floor as at the start | continental area as at the start | both |
|---|---|---|---|---|
| land below 500 m | 8.8 % | 13.0 | 16.6 | **41.5** (28.9 to 53.2) |
| land above 1000 m | 61.7 % | 43.5 | 44.2 | **27.5** (20.7 to 45.6) |
| highest 1 % starts at | 4815 m | 4418 | 4459 | **4219** (3039 to 4742) |
| land, share of the globe | 30.0 % | 28.4 | 32.5 | 29.4 |

This is the most the two could give: no real rule takes a cause away completely. Neither alone is enough. For seeds 401 to 406 the start's sea floor is that of seeds 1 to 3 together; their own start was not saved.

## 3. The rule

**How far Earth's own numbers move.** The limits are Earth's worst reading among: the whole planet, the planet without Antarctica and Greenland, each ice-free continent alone, and the planet with its sea 220 m higher or 120 m lower.

| tiles | land below 500 m | above 1000 m | highest 1 % starts at* |
|---|---|---|---|
| Earth today | 54.9 % | 25.1 % | 3261 m |
| without Antarctica and Greenland | 59.6 | 19.4 | 2463 |
| Eurasia / Africa / North America / South America / Australia | 58.1 / **46.2** / 60.6 / 69.3 / 93.2 | 22.3 / 21.9 / 21.8 / 12.3 / 0 | **4090** / 1446 / 1936 / 3158 / 552 |
| sea +100 / +156 / +220 / −120 m | 54.5 / 53.7 / 52.9 / 49.9 | 26.1 / 26.8 / **27.5** / 26.0 | 3161 / 3105 / 3041 / 3381 |
| T42, below 500 m: Earth / no ice sheets / the five | 52.4 / 56.8 / 57.1, **42.4**, 60.2, 64.8, 79.2 | | |

\* for one continent: the highest 3.46 % of its land, the same share as 1 % of the globe is of Earth's land.
- Sources for the sea levels: up to 220 m above today in the Phanerozoic, van der Meer et al. (2022), Gondwana Res. 111, 103 (read: the start of section 3); 120 m lower at the last glacial maximum (same paper). 156 m is the change of the continents' mean height above the sea in only 65 Myr, Whitehead & Clift (2009), J. Geophys. Res. 114, B05410, doi:10.1029/2008JB006176 (read: abstract, sections 1, 4 and 5 without the tables).
- Antarctica (13 % below 500 m) and Greenland (32 %) alone are left out: their height is ice, and the generator makes rock. The continents are cut out with rough boxes of mine.
- My sea-level rows shift the sea on today's Earth. They do not show an Earth without Tibet: by Whitehead & Clift today's Earth is "significantly more mountainous" than 65 Myr ago, so these limits lean to the high side.

**The rows** (nine since question 438; at 500 Myr, tiles, unless said otherwise). **Rows 1 to 3 and the printed ones: middle of the ten unseen worlds 411 to 420. Rows 4, 5, 6 and 9: middle of the forty unseen worlds 411 to 450** (question 440):

| | row | limit | Earth | today | kind |
|---|---|---|---|---|---|
| 1 | land below 500 m, at 250 **and** at 500 Myr | ≥ 46 % (Africa) | 54.9 | 8.8 (at 250 Myr 3 / 18 / 15) | **decides** |
| 2 | land above 1000 m | ≤ 28 % (Earth, sea +220 m) | 25.1 | 61.7 | **decides** |
| 3 | T42: land below 500 m | ≥ 42 % (Africa) | 52.4 | 22.2 | **decides** |
| 4 | highest 1 % of the globe starts at | ≤ today's on seeds 411 to 450 plus the allowance (on the nine known worlds: 4815 + 534 = 5349 m); beside it Earth's 4090 | 3261 | 4815 | must not get worse |
| 5 | of the highest 1 %, touching the sea | ≤ the same (50 + 23 = 73 %) | 3.7 | 50 | must not get worse |
| 6 | continental crust, share of the globe | ≥ today's less the allowance (34.8 − 1.7 = 33.1 %) | 38.2 | 34.8 | must not get worse |
| 9 | land, share of the globe | below: the smaller of today's middle and the one expected from the tried change, less the allowance (1.25), **never below 25.5 %** (question 446); above: today's plus the allowance, never above Earth's 31.7 % (on the nine 27.2 / 28.75 / 28.1 to 31.3 for sea floor / area / both) | 28.9 | 30.0 | must not get worse |
| 7 | width of the highest tenth of the land | – | 328 (no ice sheets) | 277 km | printed |
| 8 | fine map with `--fine`: sea of 0 to −200 m; middle distance to −200 m; drop across the coast, middle and 90 % | – (2.7 to 10.8 %; ≥ 38 km; ≤ 174 and ≤ 1250 m) | 5.4 %; 77 km; 87 and 625 m | 0.5 to 0.9 %; 0 km; 819 to 1011 and 2931 to 3627 m (as `--fine` is made since 31 December; `--fine-form centres`: 0.9 to 1.4 %, 0 to 19 km, 425 to 654 and 2160 to 3149 m) | printed |

- **Passed:** rows 1 to 3 met and rows 4 to 6 and 9 not worse. **"Better, not passed":** rows 4 to 6 and 9 hold and rows 1 to 3 are met or missed but nearer to Earth than today (row 1 at 250 Myr: than 14.8 %, the middle of seeds 1 to 3, the only ones with a history). It is then recorded as missed, with its cause, and the owner decides whether the change stays. No limit moves.
- **Limits of rows 4 to 6 and 9** (questions 438, 439) come from **today's rules on the guards' own seeds, 411 to 450**, run once before any plate rule is touched: their middle plus an allowance for the **difference of two middles of forty**.
  The allowance is computed by the committed tool, no hand in it: two sets of forty whole worlds are drawn with repeats from those forty, 200 000 times (random seed 1), and the four guards (five sides) share one rank, so that **all of them together** break by chance in about one case in twenty.
  The numbers in brackets are the same method on the nine known worlds, so that the size is known; they are not limits.
- **The allowance was changed twice on 31 December, both times before any world of 411 to 450 existed.** The first one covered the scatter of one middle only, and by chance at least one guard would have broken in 46 % of the cases (question 439). Then ten worlds became forty, which halves it (question 440).
- **One number in it was set by trying.** Worlds drawn from a set scatter less than new ones will, so the draw is asked for a rarer break than the wanted one in twenty (`drawn_one_in_for`). Tried with forty worlds, on the nine known ones: asked for one in 20 / 25 / 30 / 40, a harmless change breaks a guard in 8.5 / 7.5 / 6.7 / **5.6 %** of the cases when whole known worlds are drawn, and in 6.9 / 5.5 / 5.0 / **4.0 %** when they are drawn from a smooth spread like theirs (1500 cases each, so ±0.6; the fixed limits included).
  Taken: **one in 40**, the first at which neither is above the 5.6 % accepted in question 439 (that bound was set after the trials with 20 and 25, before those with 30 and 40). With ten worlds the number was 100. Another chance or number of worlds needs its own trial; without it the tool refuses.
- **The land's share has a floor of 25.5 %,** whatever the draw gives: above the 24 % that drowning leaves, below the 28.4 % that the wanted change may bring (question 439).
- **If today's middle land share itself lies outside 25.5 to 31.7 %,** today's limits fall away for row 9, and the share must come to lie between Earth's own 28.9 % and the fixed limit on that side. The baseline writes the limits that then hold into the file (`limits_now`), and that file is committed before the deciding rows of any trial are opened.
- **Beside every middle the worst of the worlds,** without a limit.
- **Beside the rule:** And for each change its own check against its own paper: sea floor made with the share older than 200 Myr (at least 2.4 km²/a in the middle of seeds 1 to 3 and less old floor than today; Bird's 3.04 always printed, see `p10-sea-floor-change.md`, section 5); crust lost and given back.
- **No tuning on these rows.** The size of a change comes from its paper. It is not chosen so that a row is met.
- **The older acceptance stays as it is** (seeds 301 to 310: cover, budget, water, restart, pits; plus the record over 1 Gyr). It must pass too.
- **The baseline** (today's rules, forty worlds 411 to 450, run once on 31 December 2026 at the coordinator's word; 40 of 40 worlds made; beside it what the nine known worlds had let expect). The numbers in the table above in brackets were that estimate; **these count:**

| row | today's middle (nine) | worst | allowance (nine) | **limit** (nine) | seen in 80 % of cases from (nine) |
|---|---|---|---|---|---|
| 4 highest 1 % starts at [m] | 5121 (4815) | 5805 | 720 (534) | **≤ 5841** (5349) | +908 (722) |
| 5 of it at the sea [%] | 44.2 (50.1) | 77.7 | 9.8 (22.5) | **≤ 54.0** (72.6) | +13.6 (30.9) |
| 6 continental crust [%] | 34.3 (34.8) | 31.7 | 1.6 (1.7) | **≥ 32.75** (33.10) | −2.1 (2.3) |
| 9 land [%], above | 29.3 (30.0) | 33.8 | 1.7 (1.25) | **≤ 31.0** (31.3) | +2.3 (1.8) |
| 9 below, sea floor tried | expected 27.5 (28.4) | 26.2 | 1.7 (1.25) | **≥ 25.8** (27.2) | −4.1 (3.4) |
| 9 below, both tried | expected 28.9 (29.4) | 26.2 | 1.7 (1.25) | **≥ 27.2** (28.1) | −2.7 (2.4) |
| 9 below, area (information) | expected 31.6 (32.5) | 26.2 | 1.7 (1.25) | ≥ 27.6 (28.75) | −2.3 (1.8) |

  The land's middle lies inside 25.5 to 31.7 %, so the special case does not apply. The drowned world of the nine (24 %) fails in every case, for the sea floor alone by 1.8 points (3.2 on the nine). The guard on the ground at the sea is more than twice as sharp as expected, the others are somewhat coarser.
- **For which worlds:** Earth's size, the default water (land 30 % at the start) and 500 Myr. On other worlds these numbers are printed and not judged; a world with less water shall be allowed to have high land.

**Why row 9 is needed, and why Earth's limits alone would not do.** If on today's nine worlds the sea alone is raised until 46 % of the land that is left lies below 500 m, 24 % of the globe stays land (middle; 13 to 26, by 575 to 1625 m of water). Eight of the nine then also meet the 28 % of row 2, some with a little more water. So drowning would pass rows 1 and 2, and it would pass Earth's limit too: Earth with its sea 220 m higher has 21 % land. The floor of 25.5 % stops it for the middle; single worlds came as high as 26 %.

**What the guards can see** (`tools/p10_land_height.py chance`, the nine known worlds as if they were the baseline; **an estimate made before the baseline**; the real numbers are in "The baseline" above):

| | allowance, forty worlds (ten) | seen in 80 % of cases only when it gets worse by (ten) | the same, forty worlds from a smooth spread like the nine's |
|---|---|---|---|
| highest 1 % starts at | 534 m (1159) | **0.7 km** (1.5) | 0.6 km |
| of it at the sea | 23 points (31) | 31 points (43) | 16 points |
| continental crust | 1.7 points (2.8) | 2.3 points (3.7) | 1.7 points |
| land's share, down / up | 1.25 / 1.25 points (2.6 / 1.7 to Earth's limit) | 1.8 / 1.8 points (3.3 / 2.4); down 3.4 when the sea floor is tried, 2.4 for both | 1.7 / 1.7 points |

Half as coarse as with ten, as expected, but a small worsening still passes. The middle and the worst world are always printed, and a visible worsening below the guard is reported in words (question 440).

**The lower limit of the land's share looks at the change that is tried** (decided by the owner on 31 December, 11:16, question 446, before any world of 411 to 450 existed). The first agreed change is meant to raise the sea, so somewhat less land is what it should bring. With forty worlds the limit from today alone would have come to about 28.75 %, above the 28.4 % expected from it: the guard would have failed the change it was written to let through.
- **Lower limit = the smaller of today's middle and the middle expected from the change that is tried, less the same allowance, never below 25.5 %.** The upper side is unchanged. The case of a middle outside 25.5 to 31.7 % (above) stays as it was.
- **Expected** is computed by the committed tool in the way of section 2, on **all forty baseline worlds, each from its own start** (`--history 500` keeps the start and the end): the sea floor as at the start; or the continental area as at the start; or both; everything else as at the end, the sea level solved again for the same water. All three middles go into the limits file with the baseline, before any trial.
- **Which change is tried** is written into the limits file (`tried_change`: `sea_floor`, `continental_area` or `both`) and committed before its worlds are made. Once the baseline exists, the tool refuses a trial and a verdict without a committed name, and on worlds whose history began before that commit (by file times: a tripwire, not a proof; copied worlds look new). It never picks the lowest.
- **On the nine known worlds** (estimate; 401 to 406 have no start saved and take those of seeds 1 to 3; with their own start seeds 1 to 3 differ from that by at most 0.05 points):

| tried change | expected middle | row 9 would be |
|---|---|---|
| sea floor | 28.4 % | 27.2 to 31.3 % |
| continental area | 32.5 % | 28.75 to 31.3 % |
| both | 29.4 % | 28.1 to 31.3 % |

- The drowned world (24 %) fails in all three. A change that brings the expected land falls below the lower limit in 0 to 0.3 % of the cases.
- **Chance of a false break,** all guards together, by a harmless change: 3.7 to 4.5 % when the sea floor or both are named, 4.6 to 5.6 % for the continental area (as before).
- **The upper side stays, and the continental area alone gets no verdict** (decided, question 448, 31 December, before the baseline). Given back completely, the area alone would bring 32.5 % land, above the guard's upper limit and above the fixed 31.7 %. So a run with that change alone is information only; the tool refuses a verdict on it.
- **One verdict, on both together** (question 451, 31 December; it replaces the order "first the sea floor, then both" of question 448). The sea floor alone, like the area alone, gets trials on known seeds only (1 to 3, 401 to 406) and no verdict; the tool refuses one, and it refuses a second verdict on the forty.
  So the lower limit that judges is the one for both together: expected 28.9 %, **limit 27.2 %**. The 25.8 % for the sea floor alone is printed in its trials as information.
- **If the sea floor alone breaks the guard on the continental crust** in its trial: that is recorded, the owner is told first, and "both together" follows, since the second change is meant to mend just that.
- **If "both together" fails:** it is recorded as missed, with its cause. The trials on the known seeds are then **the only evidence on which half did it, and are named as such**: seen seeds, few worlds, no limits of their own. The forty are not opened a second time, neither for one half nor for a mended form; another try needs new unseen seeds and the coordinator's word, as before.
- **The upper limit:** if "both together" comes out above the upper limit after all, the guard decides as written and that goes to the owner; nothing is adjusted then.

**Why worlds of the same seed are not compared one by one.** At 500 Myr they are no longer the same world. In the code one row of random numbers serves all events, and what is drawn depends on what happened before (`motion.rs`, `rift.rs`); after the first changed event every later draw is another one.
- Saved trials of 17 December (twelve variants of the plate rules, seeds 1, 3 and 303) show it. The likeness of worlds of one seed (0 none, 1 the same) falls for the continental area from 0.67 at 250 Myr to **0.11 at 500 Myr**; for the land's share it is 0.55 and for the middle land height 0.45. Three seeds only, so these are rough.
- The pictures of world 2 before and after the rule of 19 December (`p10_start_s2_history.png` in 0b7d3ef and 5e78310, opened): alike to 250 Myr, at 500 Myr other plates and other coasts, though some continents can still be recognised.
- For rows 4 and 5 no pairs were saved. So the unpaired difference stays. The likeness of the land's share would narrow only a guard whose lower side has the fixed floor beside it.

**What I expect, said beforehand.** Row 1 missed at 500 Myr, since even both causes gone completely give 41.5 %; at 250 Myr the same reading of 30 December gave 47, 41 and 29 % on seeds 1 to 3. Row 2 on the edge (27.5 against 28), in reality rather missed. Row 3 not estimated. Row 4 not worse, but still above Earth's 4090. Row 5 not better.
Seed 3 starts with 38 % below 500 m, so on some worlds the start itself is too high; that is a question of its own and not one of the two changes.

Row 4 stays a guard (advisor, question 438): neither agreed change aims at the highest ground, and with 4090 m it would only be a known miss (estimate 4219).

## 4. Seeds and machine time

- **To try:** seeds 1 to 3, and 401 to 406 if more are wanted. They are known, so they give no verdict; the tool takes no others in a trial.
- **For the verdict:** ten unseen seeds for rows 1 to 3, **411 to 420**, and thirty more for the guards, **421 to 450**. No plan, tool or test names them. 407 to 409 stay reserved for section 8k of `p10-g2-relief.md`; 401 to 406 are seen; 301 to 310 are known from the older acceptance.
- **All forty stay closed until the verdict,** 421 to 450 as strictly as 411 to 420. The baseline prints and stores only the middles and worst worlds of rows 4, 5, 6 and 9, their limits and the three expected middles of the land's share; rows 1 to 3, the maps and the program's own words go into a folder that is shut. The tool refuses these seeds in a trial, and refuses a verdict on any other set. In a verdict rows 1 to 3 are read on 411 to 420 only, though all forty are given.
- One verdict, on both changes together (question 451). A second try after a miss needs new seeds and the coordinator's word.

| | from | wall time | thread-hours |
|---|---|---|---|
| one history, 500 Myr, 2 threads | saved times of nine worlds: 118, 68, 80, 67, 57, 75, 58, 48, 82 s | 72 s on average | 0.04 |
| its fine map (row 8), 2 threads | saved file times of six worlds: 34 to 42 s | 39 s | 0.02 |
| **(a) a change on 3 seeds** | sum | **about 7 min** | **0.2** |
| **(b) forty unseen worlds,** the fine map on ten of them | sum | **about 55 min** | **1.8** |
| the baseline: today's rules on the forty seeds, once, 2 threads, only start and end kept, no fine map | sum | about 48 min (and the build, 1 min) | 1.6 |
| the older acceptance, seeds 301 to 310, 3 threads | **not measured:** no log is saved. The test's own note says 20 min, 35 on a loaded machine. It runs each history on one thread, and one such history was measured at 114 s, which fits | 20 to 35 min | 1 to 1.75 |
| the record over 1 Gyr, 3 threads | the test's note, not measured | 15 min | 0.75 |
| **all before one verdict** | (b) and the last two | **90 to 105 min** | **3.5 to 4.3** |

On the loaded machine the same history of seed 1 once took 154 s in place of 118: count a third more (four histories of seed 404 on 31 December: 57 to 82 s, load 7 to 19). Not while the tuning needs the machine.

**The tool:** `tools/p10_land_height.py` reads rows 1 to 7 and 9. All limits, seeds and their status stand in `docs/plans/p10-land-height-limits.json`, so the owner's answer changed that file; the code changed only for the second set of seeds.
- `selftest`: made-up worlds with known answers, the verdict's cases, the baseline with a stand-in for the program; Earth and the nine known worlds against the numbers of section 1. All repeat.
- `table`: known seeds for trying; with `--verdict` the forty, once, with `tried_change` `both`; it writes into the limits' file that they are opened, before the first is read, and refuses a second time.
- `tools/p10_sea_floor_trial.py compare`: today beside tried on known seeds, with the sea floor's own check.
- `baseline --word TEXT`: **not to be started** before the tuning's fallback run has ended and the coordinator has given the word (kept in the record); the owner's yes is there. It refuses while a judging row is not marked `decided` in the limits' file, or if a plate rule differs from today's, and it runs once. A verdict has the same first condition, and it reads nothing unless the ten worlds 411 to 420 have their moment at 250 Myr and all forty the rule's size and water.
- Row 8 is read by the scripts of section 8k (not in git yet); a verdict prints it apart.

## 5. A third change, apart: sediment on thinned continental crust. NOT ALLOWED YET, needs the owner's own yes

**Decided (owner, 31 December): it is a third change of the plate rules and not allowed by the yes to this rule.** The shelf of section 8k in `p10-g2-relief.md` comes with the plate rules.

It is not one of the two agreed changes. The rule and the hours above do not contain it and do not wait for it.

Continental crust that was stretched sinks and is filled with sediment. **White & McKenzie (1988)**, Geology 16, 250 (read in full), load such basins with sediment of density 2.0 under local balance (Airy), and 2 km of fill then stands for about 600 m of sinking without load. The history leaves this crust empty: 4 to 7 % of the globe, at middle depths of 255 to 783 m.
**Would height and sea level follow by themselves? Yes, nearly.** The history already computes each tile's height from its crust by the same balance and solves the sea level for a fixed amount of water. The fill would only have to be a layer of its own, because its density is not the crust's.
**Estimated on the nine worlds,** filled to 100 m below the sea: the shallow sea (0 to −200 m) on tiles goes from 0.4 to 1.6 % of the globe to **4.4 to 7.5 %** (Earth's tiles 3.5 %), the sea rises by only **11 to 50 m**, and the land below 500 m changes by −0.3 to +1.9 points. So it answers the shelf, not the high land.
The sediment is there: 7 to 32 million km³ are needed (density 2.0; 9 to 41 at 2.3), and the decay removes about 2100 million km³ in 500 Myr. But today 8.3 % of that goes to the margins, from Clift's account of trenches, and all of it becomes new crust. How much a quiet margin keeps has no number in what I read: Clift et al. (2009, section 5.2) say only that there "there may be some delay in the recycling".
Not read, because I could not get them: McKenzie (1978), Steckler & Watts (1978), Straume et al. (2019). A source for the kept share would have to be found before building.

## Sources not in git
`whitehead2009.pdf`, `vandermeer2022.pdf` and `white_mckenzie1988.pdf` lie in `out/papers` of the main folder. Harrison et al. (1983), the published heights of each continent, and Marcilly et al. (2022), flooded land through time, were refused to the program: Marcilly **abstract only** (sea up to about 280 m higher at 80 Ma, above the 220 m used here), Harrison not read. The continents' numbers here are my own count on ETOPO.
