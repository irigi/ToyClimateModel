# Hab 1's own columns through RRTMG, day half and night half (ordered 1 Jan 2027)
**State: read on 1 January 2027, both rows "a part"; see the last section, "The reading". The first part below is the stop before it, kept as it was written.**

**Information, never a target of tuning, no verdict on any row.** The order says: stop if RRTMG's tables do not reach the coldest air. They do not. No flux of either code was computed, so the three questions have no answer yet. Read: temperatures, vapour and ground of the saved state only, no wind.

## What was found [measured on the saved state, all 2048 columns]
RRTMG's longwave has two temperature tables (`rrtmg_lw_setcoef.f90`, climlab-rrtmg 4.85). Below their ends it goes on in a straight line from the last two entries.
- *How strongly a gas absorbs:* five temperatures, 30 K to each side of a middle that depends on pressure (294 K at 1054 hPa, 250 K at 388 hPa, 216 K at 117 hPa).
- *How much heat a layer gives off:* from 160 K upward.

| | day half | night half | globe |
|---|---|---|---|
| coldest air | 152.0 K | 152.2 K | 152.0 K, near 45 hPa |
| air below the absorption table, share of its mass | 0.23 | **0.38** | 0.30 |
| vapour below it, share of its mass | 0.04 | 0.22 | 0.07 |
| ground area whose lowest layer lies below it | 0.44 | **1.00** | 0.72 |
| air below 160 K, share of its mass | 0.008 | 0.005 | 0.007 |
| area with some air below 160 K | 0.39 | 0.24 | 0.31 |

**The three lowest layers are outside the table everywhere on the night half,** by up to 53 K (air of 210 K where the table ends at about 263 K). Those layers send most of the heat down to the ground, which is the main number asked for. The 160 K limit alone would matter little: a few kelvin, in under 1 % of the air.

How wrong RRTMG becomes there is not known; that is the reason to stop, not a proof that it is wrong. The same finding stands in `docs/progress.md` for Ben 1 (23 Dec 2026): "RRTMG is not valid on the night half near the ground". A line-by-line calculation was used there instead.

## What this does to earlier statements
- **"Our outgoing longwave is right on average there (−0.2 W/m²)"** in `red-star-warmth.md`, part 3, rests on RRTMG in Hab 1 columns, night ones among them. It has this weakness besides the ones already named. **It should not be used as evidence that the longwave is cleared for Hab 1's night half.**
- **The reading for the red star's planet of item 5 (+1.7 W/m²):** 8 % of its air and none of its vapour (0.00) lie below the table, the lowest layer on 4 % of the area; coldest air 155.9 K. This was not checked at the time. The effect on that sum is probably small [estimate, not computed]. Its control, the Sun's planet in year 1: 29 %, 3 % and 14 %; that column is weaker than it was presented.

## Proposed way on (needs an order; nothing of it begun)
**Heat with the line-by-line code, light with RRTMG.** `tools/lbl_moist.py` computes vapour, CO₂ and N₂–N₂ for any gravity; its tables run from 150 to 325 K, so 152 K is inside. The tables are on this machine and stay out of git.
- *Gases:* N₂ and 400 ppm CO₂, as the case says; no O₂, ozone, CH₄ or N₂O needed. The code takes N₂–N₂ for the whole air, which is right here.
- *To add:* the same clouds as in our model, as a gray absorption in the cloudy part, about 20 lines; code review.
- *Columns:* 4 per latitude row, a quarter turn apart, 128 in all, weighted by area and split at the terminator as in `tools/thai_hab1.py`. One saved state only, so no measure of chance in time; a second set of places gives the chance of the choice of places.
- *Checks first:* our radiation on all columns repeats the run's last row within 1.5 W/m²; line-by-line against RRTMG on warm day columns that lie inside its tables, within 2 W/m² at the top and 5 at the ground (its stated error from Ben 1).
- *Light:* only the day half has any. RRTMG's light tables have to be checked for reach in the same way before use.
- *Time:* one column has to be timed first.

**Proposed limits (to be confirmed before any number; error = ours less reference, plus = ours too warm):**

| | most | a part | not |
|---|---|---|---|
| night half, heat down at the ground, with clouds | 11 W/m² or more | 5 to 11 | below 5 |
| globe, heat the planet keeps at the top, light and heat | 6 or more | 2 to 6 | below 2 |

*Where they come from:* a ground at 230 K gives off 2.8 W/m² more per kelvin (4σT³), so 5.9 K are worth about 16 W/m²; two thirds of that is "most", and 5 is the reference's own error downward. The globe at 248.6 K loses about 2.9 W/m² more per kelvin (4σT³ times 0.83, the clear-sky share let out), so 3.0 K are worth about 9; two thirds is 6, and 2 is the reference's error at the top. **Both steps from W/m² to K are estimates: air, vapour, clouds and motion are held, which they would not be.**

**In plain words.** We wanted to test our heat radiation on this planet against a well-known finer program. That program was made for the Earth. The air above this planet's night side is far colder than anything in its tables, so on just the side we care about it would be guessing. We stopped before computing. A slower, exact program that covers such cold is already here and was used once before for a similar planet; with a small addition for clouds it can answer the question.

---
# Second part: line by line for heat, RRTMG for light (ordered 1 Jan 2027; written before any flux)
The limits above are confirmed for both rows. Tool `tools/hab1_columns.py`; code review before the checks, then checks, then one reading. *Known before:* everything above; the temperatures of this planet against its four models; for Ben 1, the dry sister planet, our heat radiation sends 33.6 W/m² too much to the night ground.

**Columns.** Two sets of 128 places from the run's one saved state. Set 1: 4 longitudes a quarter turn apart in each of the 32 rows, the first shifted from row to row. Set 2: half-way between them. Weight = area; a cell on the terminator counts half to each side. Each set has about 64 columns for the night. **The number given is the mean of both sets; "places" is the difference between them.** There is no measure of chance in time.

**Heat.** Line by line (`tools/lbl_moist.py`): N₂, 400 ppm CO₂, vapour, N₂–N₂, gravity 9.12, molar mass of N₂. Clouds as in our model: a clear part and one cloudy part with the same total cover and paths and the same gray absorption (liquid 0.0904, ice 0.0383 m²/g). So the error is the gases and the way of summing, not the clouds' own properties.
**Light.** RRTMG, bands weighted to the case's 2600 K spectrum, no O₂, ozone, CH₄, N₂O. Gases scaled to this planet's mass per layer. Left at Earth's: the air's scattering mass, 7 % too small, of little weight at this red star.

**Time.** One column takes 3 to 4 s; all 256 about 20 minutes. Nothing has to be cut.

**Checks; one miss stops the reading**

| | limit, W/m² |
|---|---|
| A. all 2048 columns with our own radiation against the run's last row: light arriving; light taken and heat lost, clear and cloudy; heat down | 0.5; 1.5 each |
| B. RRTMG's light: all bands' factors 1 = untouched; light arriving with this star | 0.01; 0.1 |
| C. **reach of RRTMG's light tables:** all air outside the table moved to its edge changes the day half's light at the top and at the ground by less than | 1.0 each |
| D. added cloud: without water = clear; black cloud in the lowest layer = that layer's full radiation | 0; 0.5 |
| E. line by line against RRTMG, mean size of the difference: heat lost; heat down, clear and with made-up clouds | 2; 5 |

*To E:* no column of Hab 1 lies wholly inside RRTMG's absorption table: the thin air at the top is outside everywhere. So 12 warm Earth columns (ground above 280 K) are taken from those the two codes were already compared on in December. They too are not wholly inside: more than 99 % of their air is.

**How it is read**

| W/m², ours less reference | most | a part | not | opposite sign: not the cause |
|---|---|---|---|---|
| night half, heat down at the ground, with clouds | 11 or more | 5 to 11 | −5 to 5 | below −5 |
| globe, heat kept at the top, light and heat | 6 or more | 2 to 6 | −2 to 2 | below −2 |

- If the number plus or minus "places" reaches over a limit, it is reported as **between** the two classes.
- The night row answers for the night half only, the globe row for the globe only. If they disagree, both are said.
- **This is an instant error with air, vapour, clouds and motion held. "Most" means large enough to explain the warmth, not shown to be its cause.**
- Printed without a limit: night half, heat down at the ground without clouds; night half, heat lost at the top.

**What the single terms would mean** (named, not judged)

| term | outcome | meaning |
|---|---|---|
| heat, clear, night ground | +5 or more | the dry-air error of Ben 1 also acts in this slightly moist air |
| | −5 to 5 | the vapour here is enough to hide it |
| heat, clear, top | night ground wrong, top right | the error moves heat between air and ground, it does not warm the planet as a whole |
| | top wrong too | the planet as a whole keeps too much or too little |
| heat, clouds, night ground | sign opposite to the clear term | clouds cover up part of the gas error, as expected: beneath a cloud the gas matters less |
| | same sign, above 3 | clouds make it worse; not expected |
| light, clear | within ±1.5 | red light in vapour is right here too, as in the older checks |
| light, clouds | above +3 | our clouds send back too little red light |
| day and night | errors of like size | they cannot explain why our night half is further off than our globe |
| | night larger by 5 or more | they can add to the too small contrast between day and night |

**After the code review, before any flux of this planet:** two faults mended. (1) In the line-by-line code the ground's heat beyond 2200 cm⁻¹ passed straight through clouds; now the cloud stops it (up to about 1 W/m² over warm, thickly covered ground). (2) Saved fluxes of an older code could have been mixed with new ones; now refused. Also check D now uses a middling cold night column. On a made-up column a black cloud gives exactly the full radiation of its layer, and a cloud without water changes nothing.

## Checks (1 Jan 2027, run once): one group missed, so there is no reading
**No flux of Hab 1 against a reference was printed or saved.** The limits stand.

| check | result | limit | |
|---|---|---|---|
| A. our radiation against the run's last row, six numbers | at most 0.14 | 0.5 / 1.5 | held |
| B. RRTMG's light: factors 1; light arriving | 0.000; 0.002 | 0.01; 0.1 | held |
| C. **reach of the light tables:** effect on the day half, top / ground | 0.007 / 0.015 | 1.0 | held |
| D. added cloud: without water; black | 0.000; 0.000 | 0; 0.5 | held |
| E. line by line against RRTMG, 12 warm Earth columns, heat lost, clear / clouds | **3.9 / 4.2** | 2 | **missed** |
| heat down, clear / clouds | **6.1** / 4.6 | 5 | **missed** / held |

**So the light of the day half can be read with RRTMG; the heat stops here.**

**Why it missed [from the December numbers of the same two codes, 80 Earth columns, saved].** The changed code still gives December's fluxes exactly in the columns tried, so the change did not cause it. The gap grows with the vapour:

| vapour, kg/m² | line by line less RRTMG, heat lost: mean size | heat down: mean size | share of the air inside RRTMG's table |
|---|---|---|---|
| below 0.5 | 0.5 | 1.8 | 0.55 |
| 0.5 to 1 | 0.7 | 2.4 | 0.61 |
| 1 to 2 | 0.9 | 2.5 | 0.57 |
| 2 to 5 | 1.0 | 2.7 | 0.80 |
| 5 to 10 | 1.5 | 2.2 | 0.98 |
| 10 to 20 | 2.1 | 3.8 | 1.00 |
| 20 to 40 | 3.3 | 6.7 | 1.00 |
| above 40 | 4.5 | 8.9 | 0.99 |

- The line-by-line code leaves out that vapour molecules broaden each other's lines. That weakens moist air's absorption in the direction seen. The entry of 23 December names it, untested; **the cause is still not proven.**
- **My plan was at fault:** this weakness was on record, and the errors I took from Ben 1 (2 and 5) are those of a *dry* planet. Warm Earth columns hold 9 to 67 kg/m².
- Hab 1's night half holds 0.4 to 7.0 kg/m², 2.8 on average; its day half 0.4 to 38, 10.9 on average, with 43 % of its area above 10.

**What could be done (needs a decision; nothing begun).** The December numbers above are known, so a new check on them is not blind; that would have to be said with any result.
1. *Night row only:* replace check E by Earth columns with the night half's vapour, 0.4 to 7 kg/m². By December's numbers they lie within 2 and 5. In the driest of them RRTMG itself is partly outside its table, so the class 5 to 10 is the cleanest evidence. The globe row is not read.
2. *Both rows:* first add the self-broadening of the vapour lines (the line files hold the numbers), compute new vapour tables, and repeat check E unchanged. If it holds, read both rows. This repairs the reference and leaves limits and check as they are.

---
# Third part: a better reference, and check E changed after its miss (ordered 1 Jan 2027; written before any new flux). LAST attempt
**Check E is changed after it was missed. That needs a reason, and this is it.** It compared two things that differ on purpose. Water vapour absorbs also between its lines, and the published numbers for that (the "continuum") were revised at the end of 2023. RRTMG carries an older one, our line-by-line code the newer one. The work on the radiation table measured the size in our own line by line (`longwave-table-stage-a.md`, branch `longwave-table-design`, "Why the moist rows fail"): the older sends **+1.3 / +3.4 / +5.8 W/m²** more to the ground at 10–20 / 20–40 / above 40 kg/m². So a miss downward says little about our code. The miss at the top (3.9) is not explained by that. Two candidates, untested here: vapour lines broadened by vapour (left out in the code used so far), and each layer taken at one temperature, which RRTMG does not do.

**Not blind.** Known before this was written: December's numbers and the table above; the missed check E; and that the better code below, with the older continuum, came within 0.7 (down) and about 1 (top) of RRTMG on 12 moist standard atmospheres (`lw-dry-repair.md`, 9.2). So I expect the new check to hold. No flux of Hab 1 against any reference has been seen.

**The reference: the one of the longwave repair**, `tools/lbl_ref.py` and `tools/lbl_columns.py` of branch `longwave-ozone`, taken over unchanged. *Checked in the code and in its files:* self-broadening of vapour and CO₂ is in; tables 130 to 350 K, 0.5 hPa to 13 bar, all 205 files there; both continua there (the files name themselves 4.1.1 and 4.3); N₂–N₂ follows the N₂ share, gravity is an argument. *Two things it lacks and a new file adds* (`tools/lbl_cloudy.py`): the molar mass of the dry air (it has Earth's built in) and our gray cloud. It reaches to 3000 instead of 2200 cm⁻¹.

**Checks.** A, B, C: code unchanged, they stand. D: again, with one more line. E: new.

| | limit, W/m² |
|---|---|
| D1. the new file without cloud, with Earth's air, against the code it was taken from, one Earth column, both continua, both ways of treating layers | 0.01 |
| D2. cloud without water = clear; black cloud in the lowest layer = that layer's full radiation (one temperature per layer) | 10⁻⁶; 0.5 |
| **E. line by line with the OLDER continuum against RRTMG,** the same 12 Earth columns and made-up clouds, mean size of the difference: heat lost, clear and with clouds | **2** (unchanged) |
| heat down, clear and with clouds | **5** (unchanged) |

- *Like against like* also for the layers: here the temperature varies inside a layer and the edges are those RRTMG is given. The same with one temperature per layer is printed beside it.
- **Each row hangs on its own part.** Heat down held, clear and clouds: the night row may be read. Heat lost held, clear and clouds: the globe row may be read. A part missed: that row stays unread for good. Both missed, or D missed: the question closes as "cannot be told with our tools".
- *For information beside it:* the same with the newer continuum; older less newer by class of vapour.
- *What E cannot show:* the 12 columns are warm and moist. The cold dry air of the night half is outside RRTMG and is tested by nobody here.

**Reading, once, with the NEWER continuum;** limits, columns and weights as in the second part. Each layer has one temperature, as in our model and as planned there. Printed beside it for both halves and the globe, and part of the rule:
1. older less newer continuum: the size of the reference's own doubt;
2. temperature varying inside the layers less one temperature per layer (lowest edge continued from the two lowest layers): the part of our error that comes from thick layers and not from gases.

**A row is "between"** if number ± "places", or the number against the older continuum, or the number against layers with varying temperature, falls into another class.

**Time.** One column is timed first. At most 8 hours in all on 1 thread. If it does not fit, places are left out before any flux: every second one of both sets, then every fourth, never under 32 for the night half.

## Checks of the third part (1 Jan 2027): all held, both rows may be read (written before the reading)
*Code review, medium, before the checks:* four findings, all mended: a missed check A to C no longer blocked the reading; the fingerprint did not cover all data files; a row not to be read would still have been written to a file; the figure could lose its legend. A first start of the checks stopped on a fault in that fingerprint; it was cut off before any number of E was printed, mended and started again. A to C were repeated for the new record: same numbers as before.

| | result | limit | |
|---|---|---|---|
| D. against the code it was taken from; empty cloud; black cloud | 0.000 each | 0.01; 10⁻⁶; 0.5 | held |
| **E. heat lost, clear / clouds** | **0.18 / 0.60** | 2 | **held** |
| **heat down, clear / clouds** | **0.63 / 0.22** | 5 | **held** |

**What made up the old miss** (mean difference to RRTMG, W/m²; information only):

| line by line with | lost, clear | lost, clouds | down, clear | down, clouds |
|---|---|---|---|---|
| older continuum, temperature varying in the layer (judged) | −0.08 | +0.52 | +0.63 | −0.07 |
| older continuum, one temperature per layer | +1.39 | +3.01 | +1.02 | −1.46 |
| newer continuum, temperature varying | +0.96 | +0.91 | −3.97 | −1.43 |
| newer continuum, one temperature per layer | +2.41 | +3.41 | −3.56 | −2.88 |
| the code missed before | +3.9 | not kept as a mean | −5.4 | not kept as a mean |

- **Both suspects count:** the revised continuum (down: 4.6; top: 1.0) and the way a layer is treated (top: 1.5, with clouds 2.5). With both alike the two codes agree within about 0.6 on average. What is left to the old code's other faults, among them the missing self-broadening, is about 1.5 at the top and 1.9 down.
- Older less newer continuum, clear, by vapour: 10–20 kg/m² (1 column) −0.17 at the top, +1.9 down; 20–40 (6) −0.8, +4.5; above 40 (5) −1.6, +5.2. The stage A table found +1.3 / +3.4 / +5.8 down on other columns.
- **Time:** 17 s for a column, about 75 minutes for all 256. Nothing is cut.

## The reading (1 Jan 2027, once, as written above)
*Before it:* the saved file holds all 256 columns, and its fingerprint matches the pushed code (61e69db). Nothing of it had been printed or looked at. Afterwards no limit, column or line of code was changed. 70 minutes on 1 thread.

| W/m², ours less reference | number | places | against the older continuum | against layers with varying temperature | class |
|---|---|---|---|---|---|
| **night half, heat down at the ground, with clouds** | **+6.5** | 0.2 | +6.7 | +7.0 | **a part** (5 to 11) |
| **globe, heat kept at the top, light and heat** | **+4.3** | 0.4 | +4.2 | +3.3 | **a part** (2 to 6) |
| no limit: night half, heat down, without clouds | +6.6 | 0.2 | +6.7 | +7.2 | |
| no limit: night half, heat lost at the top, with / without clouds (plus = ours loses more) | +0.05 / +0.05 | 0.04 / 0.03 | +0.12 / +0.12 | +0.49 / +0.44 | |

No way of computing the reference carries either row over a limit. **This is an instant error with air, vapour, clouds and motion held.**

### Question 1: by term (plus = ours too warm)

| | light, clear | light, clouds | heat, clear | heat, clouds | sum |
|---|---|---|---|---|---|
| **top**, globe | +0.2 | **+2.7** | **+2.1** | −0.7 | +4.3 |
| top, day half | +0.5 | +5.3 | +4.2 | −1.4 | +8.6 |
| top, night half | 0 | 0 | −0.05 | 0.00 | −0.05 |
| **ground**, globe | −2.8 | −0.3 | +5.5 | −1.1 | +1.3 |
| ground, day half | −5.6 | −0.7 | +4.5 | −2.1 | −3.9 |
| ground, night half | 0 | 0 | **+6.6** | −0.1 | +6.5 |

"Places" is at most 0.15 for the night half and the globe, except light, clouds at the top (0.4; day half 0.9).

![Ours less reference by term, day half, globe and night half](../figures/hab1_columns.png)

*The figure:* left the top, right the ground; points are our error by term, the bars the difference between the two sets of places. Left, the night half (blue) lies on zero in every line; the day half's points for light with clouds and for heat in clear air lie furthest to the right. Right, the night half stands at +6.6 in clear-sky heat alone, and the day half loses as much light as it gains heat or more.

### Question 2: the night half's ground
**Our air sends 6.5 W/m² too much heat down (139.7 instead of 133.2).** It is the same without clouds: there is hardly any cloud effect on that half (7 W/m² in both codes). At the top the same columns are right within 0.1, or 0.5 with the finer layers. So there the error moves heat from the air to the ground; it does not add heat to the night half as a whole. On Ben 1, the dry planet, the same number was 33.6: the sign is the same, the size a fifth.

### Question 3: what of our warmth can come from the longwave
*The steps from W/m² to K are estimates: a surface in balance, everything else held, 2.8 W/m² per K for the night ground and 2.9 for the globe, as in the limits.*

- **Can:** part of the night half's warmth. 6.5 W/m² is worth about 2.3 K of the 5.9 K.
- **Can, but small:** part of the globe's. Of the +4.3 at the top, heat is only **+1.4** (about 0.5 K of 3.0 K), and +0.4 if the reference has the finer layers. **The larger share, +2.9 (about 1 K), is light, nearly all of it light in clouds over the day half.** The limit belonged to the sum of light and heat; for heat alone none was set, so this is a number and not a class.
- **Cannot, as a direct effect:** the rest. On these numbers about 3.6 K on the night half and 1.5 K on the globe are not covered by instant radiation errors of either kind.
- **Cannot be told:** how the two halves pass the errors to each other, and whether vapour, clouds and motion would strengthen or weaken them. Only a run with repaired radiation could show that. Also not told: whether the four models' own radiation is right; here we are compared with a reference, there with them.

### The single terms against what was written beforehand
- Heat, clear, night ground above +5: **the dry-air error of Ben 1 acts here too.** Ground wrong and top right: it moves heat between air and ground.
- Heat, clouds, night ground: −0.06, so clouds neither hide nor worsen it. I had expected them to hide part.
- Light, clear: right at the top (day half +0.5), **not at the ground (−5.6, outside ±1.5): our air takes up about 6 W/m² too much light over the day half.** That warms the air and cools the ground.
- Light, clouds: below +3 on the globe, +5.3 on the day half: our clouds send back too little red light there.
- Day and night: the heat sent down errs by +2.4 on the day half and +6.5 on the night half. That is 4.1 apart, below the 5 written as "can add to the too small contrast", but not of like size either.

### What limits this
- One saved state, so no measure of chance in time.
- The reference was checked against a second code in warm moist Earth air only. In the night half's cold air nobody has checked it here.
- Light rests on RRTMG alone, with our own clouds' properties. Its error there is not known, and 2.9 of the 4.3 hang on it.
- The statement in `red-star-warmth.md` that our outgoing longwave is right on average on this planet (−0.2) came from RRTMG outside its tables. Line by line the globe loses 1.4 too little: +0.05 on the night half, and all of it on the day half.

**In plain words.** We compared our heat and light with exact programs on 256 columns of air of this planet. On the night side our air shines too much heat onto the ground, enough for roughly two of the six degrees by which we are too warm there. For the planet as a whole, our radiation keeps about 4 W/m² too much, enough for about half of the three degrees; most of that is not heat radiation but starlight that our day-side clouds fail to send back. So the longwave is one cause that is large enough to matter, not the whole story. These are sizes of errors, not a proof of what the temperature would do once they are mended.

---
# January's judged run, the same column reading (2 January 2027)
**Information, no verdict, no new limit.** Tools and settings as before, only the paths changed (program 73f657c9, last saved state, day 7320, of `planets_jan/i3_hab1`). New in that run are the drying rain and the energy-keeping smoothing; the radiation code is the same (compared line by line), and so are the cloud constants. All checks held again: A to C at most 0.07, D 0.000, E the same numbers. The machine was restarted after the fluxes were saved; the file is whole (256 columns, fingerprint accepted).

| W/m², ours less reference | old information run | **January's run** | places | older continuum | varying layers | class |
|---|---|---|---|---|---|---|
| **night half, heat down at the ground, with clouds** | +6.5 | **+6.0** | 0.2 | +6.2 | +6.4 | a part, as before |
| the same without clouds | +6.6 | +6.6 | 0.1 | +6.8 | +7.1 | |
| **globe, heat kept at the top** | +4.3 | **+5.3** | 0.2 | +5.3 | +4.1 | a part, as before |
| of it light / heat | +2.9 / +1.4 | +3.7 / +1.6 | | | | |
| night half, heat lost at the top, with clouds | +0.05 | −0.5 | 0.1 | −0.4 | +0.2 | |
| day half, light in clouds, at the top | +5.3 | +7.0 | 0.3 | | | |

![January's run, ours less reference by term](../figures/hab1_columns_jan.png)

*The figure:* as the old one. Left, the day half's point for light in clouds lies furthest right (+7.0); the night half is near zero. Right, the night half stands at +6.6 in clear-sky heat and the day half loses 5.2 in clear-sky light.

**The budget against the four THAI models** (`tools/red_star_warmth.py`, means over ten years): as before, only the clear-sky greenhouse lies above all four, 0.177 (old run 0.171; models 0.087 to 0.144), on both halves: day 0.274 (0.270), night +0.003 (−0.013; models −0.284 to −0.063). Clouds on light −33.4 and on heat +11.1 stay inside, as do column water 7.1 kg/m² and the light taken by the air.

**So the explanation has not changed: our longwave sends about 6 W/m² too much to the night ground.** One saved state each: the last state of this run has a warmer, cloudier night than the old one (152.8 against 139.7 W/m² down), which is weather. The errors hardly depend on it.

---
# Inside the night half, years 11 to 20 of January's run (written before the numbers, 2 January 2027)
**Information, no verdict, no limit, no fix proposed.** Tool `tools/hab1_night.py`, reviewed before it touches the data. Ours 230.8 K, the models 202 to 224 K (known). No wind is read.

- **Heat carried over by the air** = heat lost at the top − light taken up + heat given to the ground + heat stored in the air. Day plus night must be zero; that sum is the remainder. *Moisture's share* = latent heat of precipitation less evaporation; the rest is dry heat.
- **The ground** must give off what freezes: ice, snow lying down, ice taken away above the cap. The difference is the second remainder.
- **Saved as means over the ten years:** ground, air at 2 m and at 850 hPa, clouds, heat and light, rain and evaporation. **Not saved as means:** air of the lowest level and at 700 hPa, clear-sky heat down. They come from the ten saved year ends (the last two by interpolation and by our own radiation), so they are ten moments and not ten years. Snowfall is saved for the planet only; on the map it is all precipitation where the air is below 0 °C, and that rule is checked against the planet's number.
- **The models:** computed from their published mean files. The paper itself prints for the night half only the effect of clouds at the top (Sergeev et al. 2022, Table 4); surface temperatures, cloud water and ice-free sea are drawn as curves (Fig. 2). It prints no heat carried over, no heat down at the ground, no ice thickness.
- **Where the extra warmth sits,** exact sums, two views of the same number: *from the top* (more heat to lose, clear air, clouds) and *from below* (more heat down, more of the rest). The longwave's own part is the 6.0 W/m² of the column reading divided by 4σT³: an estimate.

## What was read (2 January 2027, once)
*Code review, medium, before the run was touched:* seven findings, all mended and tried on the old run only. The main ones: the ground's emission is now the saved one, and the models' lowest air is read at our height (their own lowest levels lie between 0 and 73 m).

**The budget closes.** Night ground: 0.01 W/m² between heat taken out and ice and snow formed. Air: day and night together −0.21 W/m². (Day ground 0.19, because the 0 °C rule gives 1.11 instead of 1.01 W/m² of snow for the planet.)

| night half, years 11 to 20 | ours | old run | ExoCAM | LMD-G | ROCKE-3D | UM |
|---|---|---|---|---|---|---|
| surface temperature, K (printed, Fig. 2: 224, 220, 224, 202) | 230.8 ± 0.6 | 230.0 | 224.2 | 219.6 | 224.2 | 202.4 |
| heat carried over by the air, W/m² | **157.1 ± 0.3** | 157.3 | at most 158.6 | at most 151.9 | at most 152.5 | at most 131.3 |
| of it dry / as moisture | 153.6 / 3.4 | 154.1 / 3.2 | – | – | – | – |
| air at the lowest level (about 50 m) less ground, K | 5.3 * | 5.2 * | 1.8 | 3.2 | 6.6 | 7.7 |
| air at 850 hPa less ground, K | **20.4** | 22.4 | 27.1 | 35.2 | 31.9 | 35.1 |
| air at 850 hPa itself, K | 251.2 ± 0.2 | 252.4 | 251.3 | 254.8 | 256.1 | 237.5 |
| air at 700 hPa less ground, K | 22.8 * | 24.5 * | 29.1 | 35.3 | 31.7 | 43.2 |
| cloud cover | 0.45 | 0.38 | 0.32 | 0.14 | 0.73 | 0.43 |
| cloud water, g/m² | 10.8 | 5.7 | 42.0 | 3.3 | 4.5 | 11.6 |
| clouds' effect at the top, W/m² (printed, Table 4: −0.3, −1.2, +0.3, −5.0) | +1.3 | +1.2 | −0.2 | −1.2 | +0.3 | −5.0 |
| **heat down at the ground, W/m²** | **152.0 ± 0.9** | 148.1 | 136.4 | 126.9 | 125.2 | 97.0 |
| of it under a clear sky / added by clouds | 141.6 / 12.3 * | 132.6 / 7.8 * | – | – | – | – |
| ground gives off less heat down, W/m² | 12.7 | 14.1 | 8.2 | 6.7 | 18.9 | 1.4 |
| ice thickness, m; cover | 11.8 ± 2.0; 1.00 | 11.8; 1.00 | –; 1.00 | 1.1; – | –; 1.00 | –; 1.00 |
| heat of growing ice and snow, W/m² | **4.3 ± 0.8** | 4.3 | – | – | – | – |

*Models:* computed here from their published mean files; "printed" says what the paper itself prints (Sergeev et al. 2022). "–" = neither in the files nor printed. Heat carried over is "at most" because the files don't say what their ice gives off. ExoCAM and UM save only the net heat at the ground, so their heat down is a little low. \* = from saved year ends, ten moments (old run: one); those ten have a ground 1.3 K warmer than the mean, so heat down by our own radiation is 154.0 there against 152.0.

**Day half:** ground 267.0 K (261 to 267), 850 hPa 5.3 K colder than the ground (3.6 colder to 0.3 warmer), cloud cover 0.71 (0.41 to 0.81), cloud water 71 g/m² (63 to 215), heat down 246 (214 to 249), ice 3.2 m thick on 0.53 of it, growing ice and snow 1.5 W/m². The air carries off 157.3, of it 3.5 as moisture.

**Where the night half's extra warmth sits** [K of the ground's emission temperature; exact sums except the two marked rows]

| ours less | ExoCAM | LMD-G | ROCKE-3D | UM |
|---|---|---|---|---|
| all | 7.5 | 11.9 | 7.6 | 28.1 |
| heat carried over by the air † | −0.5 | +1.9 | +1.7 | +9.6 |
| heat of growing ice † | +1.5 | +1.6 | +1.6 | +1.6 |
| clouds | +0.5 | +0.9 | +0.3 | +2.8 |
| clear air holds back more | **+5.9** | **+7.5** | **+4.1** | **+14.1** |
| *of it our longwave's own fault* † | 2.2 | 2.2 | 2.2 | 2.2 |
| *left: the state of our air and ground* † | 3.8 | 5.4 | 1.9 | 11.9 |

- "All" is 0.7 to 2.5 K more than the difference of the mean temperatures, because the ground's heat follows the fourth power and ours swings more.
- † **Estimates.** The models' ice is taken to give off nothing; where theirs grows, our ice term shrinks and the transport term grows by as much. The longwave's part is 6.0 W/m² divided by 4σT³ = 2.8 W/m² per K, everything else held.
- *Seen from below:* in all four the heat down is the larger part of the difference (+5.8, +9.6, +9.9, +23.3 K). Touch and ice add +1.7, +2.3, −2.3, +4.8.

**What is measured:** our air brings no more heat to the night side than ExoCAM's, and 5 W/m² more than LMD-G's and ROCKE-3D's at the least. Our air at 850 hPa is as warm as ExoCAM's and colder than the next two, yet our ground is 7 to 11 K warmer beneath it. Our cold layer is the weakest of the five up to 850 hPa. Clouds explain little.
**What is a guess:** the kelvins for the longwave and the split between ice and transport. **Not known:** why the rest of the clear air holds back more. Part of it may follow from the warm ground itself, since a warmer ground warms the air above it, which sends more down; saved means can't tell cause from effect.

**Against the old run** the picture is the same. The night has more cloud (0.45 for 0.38, twice the water) and gets 4 W/m² more heat down; heat carried over and heat of ice are unchanged.

*Disclosed:* comparing the two runs' settings files printed four numbers of wind from their health records (largest 139.8 m/s in this run, 159.2 in the old one; at the top 21.3 and 26.8). They were not looked for and not used.

**In plain words.** The night side gets almost all its heat from the air blown over from the day side, and our air brings about as much as the published models'. Yet our ground is warmer. The reason lies between air and ground: our clear air sends too much heat down, so the very cold layer that the other models have near the ground is weaker in ours. A known fault of our heat radiation is worth about 2 degrees, the growing ice about 1.5, clouds less than 1. Two to five degrees against the three warmer models stay without a proven cause.

---
# The night ground's budget in four lines (2 January 2027, no run)
Night half, W/m², + = warms the ground; ours years 11 to 20, the models from their published mean files.

| | ours | ExoCAM | LMD-G | ROCKE-3D | UM |
|---|---|---|---|---|---|
| longwave down | **+152.0 ± 0.9** | +136.4 | +126.9 | +125.2 | +97.0 |
| longwave up | −164.8 ± 1.6 | −144.6 | −133.6 | −144.2 | −98.4 |
| sensible heat from the air | +9.1 ± 0.2 | not saved | not saved | not saved | about +0.9 † |
| ice, snow and the rest | +3.6 | – | – | – | about +0.5 † |
| *the last two together* | *+12.7* | *+8.2* | *+6.7* | *+18.9* | *+1.4* |

Our last line is heat from growing ice and snow lying down, +3.8, less 0.2 of heat in frost and vapour. † The UM saves the warming of the air by its boundary layer per time step, 1107 J/m² lost on the night half. Its step is not in the file; with 20 minutes [assumed] that is 0.9 W/m².
**Read:** our ground gets 16 to 27 W/m² more longwave than in the three warmer models. Its other gain, 12.7, lies inside theirs (6.7 to 18.9). So the sum doesn't show that our air gives its heat to the ground too easily. It doesn't exclude it either: mixing also sets how warm the low air is, and that air sends the longwave down.

# Is mixing a part? (written 2 January 2027, before any run)
**INFORMATION ONLY: never a tuning, no default touched, the result never used to choose a value, no fix proposed.** A mend of the mixing would be Earth work and the owner's word.

**What the Earth work left** (branch `stable-column`, `docs/plans/stable-column.md`; 26 December). In the published test of a windy, weakly stable night (GABLS1) our mixing was far too strong: on fine layers 3.3 times the heat to the ground and a layer of 510 m instead of 177. The ground's own law was near the recommended one; the excess sat in the air above. The critical value 0.25 instead of 1 took away about 70 % of it; no rule tried came inside the published band. On our own coarse layers that test gives no verdict on the law.

**The change: `[boundary_layer] ri_crit` = 0.25 instead of 1, one value, nothing else.** It is the published value (Cuxart et al. 2006, pp. 296–297: one weather model went from 0.5 to 0.25), not chosen for this planet. The key exists in the frozen program (73f657c9), so the program is the same. The key for the depth alone (`ri_crit_depth`) is not in it.
- *What else it changes:* the mixed layer becomes shallower **by day too, over ground warmer than the air**, all over the planet. Above the layer there is no mixing, before or after. The ground's own law for stable air (Louis 1979) doesn't change.
- *Direction, not size:* one value shows which way things go. It doesn't say how wrong today's mixing is.
- *Known from elsewhere:* on the locked dry planet of item 1 the depth key alone at 0.25 cooled the dark pole's ground by 11 K, away from the paper. So I expect a colder night ground here too [guess].

**The run.** Five years (five pieces of 366 days) from the judged run's state at day 7320. Read: the last two, years 24 and 25, beside the same two years of the unchanged run, which is Hab 1's prolongation. Case `cases/bench/hab1_mixing/ric025_t21.toml`; it differs from the judged case in that one line and the description, which the driver checks. Driver `tools/hab1_mixing.sh`, reader `tools/hab1_mixing.py`. **It starts only on the coordinator's word, and is read only after the judged reading of Hab 1's 30 years**; driver and reader refuse before that.

**What counts.** Quantity: air at 850 hPa less ground, mean of the night half. Ours 20.4 K, the four models 27 to 35.

| change, two years less two years | word |
|---|---|
| grows by more than 0.86 K | **mixing is a part** |
| within ±0.86 K | **not shown** |
| shrinks by more than 0.86 K | **the wrong way** |

- *Where 0.86 comes from:* years 11 to 20 of the unchanged run. Single years spread by s = 0.24 K, with a correlation r = 0.68 from year to year. The difference of two independent two-year means then has the variance v(1 + r), v being s² made larger because ten correlated years show too little spread: v = s²(n − 1)/(n − f), f = 1 + 2Σ(1 − k/n)rᵏ. Limit = 2.26·√(v(1 + r)) (95 %, 9 degrees of freedom). The largest difference between two such means inside those ten years was 0.63 K. All other rows have their own limit by the same formula: `hab1-mixing-limits.json`.
- *Said with the word:* how much comes from a colder ground and how much from warmer air at 850 hPa.
- *Planet changed:* if the planet's ground moves by more than 1 K, or the day half's evaporation by more than 10 %, and both beyond their limit, that is said beside the word. The change is then not the night's mixing alone.
- *Also printed, without a word:* ground, 850 hPa, heat down and up, sensible heat, ice, clouds; the day half; depth of the mixed layer.

**What it can't show.** Two years against a planet that still cools by 0.09 K a year: both runs drift, and only their difference counts. An effect below 0.86 K can't be seen; the gap to the models is 7 to 15 K. It can't say how much of the gap is mixing, which rule would be right, or whether night mixing or the day side did it. Three years to adjust may be too few for the ice, which goes on growing for decades. And "a part" would not prove a fault: that is shown on Earth, not here.

**Code review** (medium, before any run): six findings, all mended. Among them: the reader could have opened the unchanged run's years before their judged reading; my first formula gave 1.25 K, too wide for the difference of two short means, so a real effect of 1 K would have been called "not shown"; I had already seen the spread and the largest difference (0.63 K) when I corrected it, but no number of either new run; the energy balance was printed and not tested.

**Trial days (2 January 2027, after the rule was pushed at 00989ff; 1 thread; no climate number read but the layer's depth).**
- Unchanged case, one day from day 6954: its row is byte for byte that of the judged run. So program, case and restart are the same in this folder.
- Changed case, the same day: the mixed layer is 586 m deep instead of 1044 (planet's mean on that day). The key acts.
- Changed case, one day from day 7320: starts, all numbers finite, energy −0.06 W/m² (limit 0.5), Courant number 0.53 (0.8).
- The water of the changed days is off by 0.002 and 0.0035 mm. The limit, 0.001 mm a day, is for a whole piece; the judged run itself jitters by 0.0024 mm from day to day and comes to under 0.00002 a day over a year. So the single days say nothing; the whole pieces are tested.
- Expected time: about 20 minutes a piece on 4 threads, 1.6 hours in all.
