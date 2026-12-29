# Pass rules for planet items 4, 5, 6 and THAI Hab 1 (P7)

2026-12-28, owner's decision 5: the rules now, one information run of Hab 1, the judged runs after the repairs. **Decided 28 Dec: questions 365, 367, 368, 369, 371, 373, 374 (next section). Later the same day also 366, 370, 372 and the grid, as passed on by the coordinator (section "Decided later on 28 Dec").** Where an older paragraph differs, the two "Decided" sections hold. SPEC.md is changed by the coordinator in a separate pull request. SPEC.md is quoted, not changed. "Settled", "year" and "undecided" are used as defined in each section.

## Decided 28 Dec (before any judged run)
- **365, 367, 369, 371: as recommended.** Albedo of Hab 1 the paper's way; the paper's star spectrum; a "year" is the whole number of orbits nearest to 365 days; item 4 with the coolest planet of each star.
- **368. Judged at T21, and every verdict carries the grid:** "met at T21", "not met at T21", "undecided at T21". T42 only for an undecided item and with the owner's word (over 24 h). On which grid a planet gate is judged: decided later the same day, next section.
- **373. Item 5: the sign first.** The runs for the size start only if the sign came out right; a wrong sign ends the item as "not met at T21". "Met" only when the size is known too.
- **374, changed: the judged pair of item 5 uses the paper's albedo of ice and snow.** The pair with ours is printed beside it and judged for nothing. It needs a small key before the judged runs (below).

**What the key must do (not built):**
1. Two optional entries under `[surface]`, for example `ice_albedo = [0.67, 0.30]` and `snow_albedo = [0.80, 0.68]`: visible and near-infrared, bare ice and snow apart (Shields et al. 2013, p. 10; the same numbers in Wolf et al. 2022, p. 10). Today's `ice_snow_albedo` sets one pair for both and can't do it.
2. General: usable on every planet, not tied to a star or a case. Off by default, and bitwise neutral when off (`scripts/regress`).
3. It replaces only the cold values. The fall towards melting stays as in the model (ice 0.075 per K, snow 0.10 and 0.15 per K); the paper says only that its values "decrease modestly" there (p. 10), without numbers. How snow hides ice stays too.
4. Refused together with `ice_snow_albedo`, and for values outside 0 to 1.
5. The split between visible and near-infrared must be the one the star's spectrum gives, as for today's values.
6. Tests: off = today's bits; on with today's numbers = today's bits; one column with each star, energy closed.

## Decided later on 28 Dec (366, 370, 372, grid; before any judged run)
- **366 and 168 b, settled: one rule for all planets.** Over the last ten "years" (369):
  1. the trend of the yearly mean T_s is below 0.02 K/yr; its error is printed and judged for nothing;
  2. net flux at the top less the closure residual, plus the heat of growing sea ice, of snow piling up on it and of ice and snow removed above a cap, is within 0.3 W/m².
  - If the ice removed above a cap carries more than 0.3 W/m², that number stands **in the verdict's own line**.
  - **A run too short for ten "years" is not judged.** There is no weaker check.
  - *Withdrawn, kept on record:* my first form asked for the trend to be below the limit *with* its error. Ten years leave an error of 0.01 to 0.05 K/yr, more than the limit, so nearly nothing could ever be judged (5 of 6 gates would have read "undecided"). **It was withdrawn after its numbers had been seen.**
- **370, item 4: the patterns of Haqq-Misra et al. (2018).** *Replaced the same evening by the owner's rule, see item 4.*
- **372, item 6: the cloud-cover row stays, sign only.** Second source: Yang & Abbot 2014 (arXiv 1403.0905), p. 4, "producing more clouds and increasing their optical depth".
- **Grid:** items 1, 2 and 9 are judged at T42, item 7 at T21. Items 3, 4, 5 and 6 are judged at T21, with T42 only where undecided and with the owner's word above 24 h. **Item 2 is judged anew at T42 together with item 9, after the repairs.** Every verdict still names its grid.
- **Tool:** `tools/thai_hab1.py` prints the decided rule since 29 Dec, after the information run was read with the old line; the older two readings stand below it for the record. `tools/own_settling.py` prints the decided rule under that name and says "NOT JUDGED" for runs under ten "years".

## Hab 1 (second case of item 3)

**SPEC.md:** "Global-mean, day-side and night-side surface temperatures, cloud cover and planetary albedo within the multi-model range widened per P-2." One run.

### Rule
| row | four models (ExoCAM, LMD-G, ROCKE-3D, UM) | source | accepted (P-2) |
|---|---|---|---|
| global T_s [K] | 245.6, 242.2, 244.0, 231.6 | Sergeev et al. 2022, Table 4 (p. 9) | **224.6 to 252.6** |
| day-side T_s [K] | 266.9, 264.8, 263.7, 260.7 | the models' own files; Fig. 2b prints 268, 266, 264, 261 | **257.6 to 270.0** |
| night-side T_s [K] | 224.2, 219.6, 224.2, 202.4 | files; Fig. 2c prints 224, 220, 224, 202 | **191.6 to 235.1** |
| cloud cover, global | 0.50, 0.28, 0.77, 0.60 | files; the paper prints only 77 % | **0.028 to 1.017** |
| planetary albedo | 0.24, 0.22, 0.27, 0.28 | Table 4 | **0.19 to 0.31** |

- **The cloud row can't fail in practice:** the models differ so much that nearly any cover is allowed. That is P-2 as written; I add no tighter number.
- **The paper's albedo is not reflected over incoming light.** It is the mean of every lit point's own albedo (the authors' tool; repeated from their files: 0.242, 0.218, 0.274, 0.281). Reflected over incoming light the same files give 0.227, 0.193, 0.227, 0.291. We measure ours the paper's way and print the other beside it. The earlier "0.197, only 0.007 above the edge" compared two different things.
- **Day side** = longitudes within 90° of the point under the star, a cell on the border counted half; the same cut is applied to the four models' files. The paper's own cut gives up to 1.3 K more by day.
- **Measured** over the last 3660 days: ten blocks of 366 days (60 orbits), a snapshot every 6 days, area means. The error is 95 %, from the spread of the blocks.
- **Settled:** see below. An unsettled run gives "undecided".
- **Words:** *met* = settled and all five rows inside with their whole error; *not met* = settled and at least one row outside with its whole error; otherwise *undecided*. A temperature row is also undecided if it is inside only because of the heat of growing ice (at most that heat divided by 1 W/m²/K, a weak response; a guess).
- **Tool:** `tools/thai_hab1.py`; ranges from `tools/thai_hab1_reference.py`.

### Settling: the test of 9.5.2 can't be met by this case
In the scouting run the planet still lost 2.3 W/m² after 20 years. This is **the heat of sea ice still growing on the dark side**, not a fault in the balance: loss and stored heat agree within about 0.1 W/m². The loss fell from 7.7 (years 2 to 3) to 2.3, about as one over the square root of time. At that pace 0.3 W/m² takes over a thousand years [estimate]; at our cap of 50 m ice is thrown away and the loss goes on. How the four THAI models treat ice: section "For the owner".

*(Superseded: part (a) with its error was withdrawn, see "Decided later on 28 Dec".)* Proposed own check, printed beside 9.5.2 as written (written once for all planets, and part (a) reconsidered, in section "For the owner"): (a) the trend of T_s over the ten blocks is below 0.02 K/yr *with* its error; (b) the net flux at the top plus the heat of growing ice, of snow piling up on it, and of what is discarded above the caps is within 0.3 W/m². The protocol itself asks for ±1 W/m² or no visible trend over ten years (Fauchez et al. 2020, p. 713). The planet's weather swings over about ten orbits, so (a) may need more than 20 years to be shown.

### Set-up against the paper
| | paper | ours | difference |
|---|---|---|---|
| sunlight | 900 W/m², always over one point, no tilt, circular | same; global mean 224.8 instead of 225.0 | none that matters |
| path of light | not printed | slanted by the local sun angle, cut at a cosine of 0.05 | – |
| star | BT-Settl 2600 K, Fe/H 0 (gravity not printed) | the same spectrum, log g 5.0 (5.5 gives the same shares within 0.007) | **our shortwave was fitted for 3000 to 3400 K and the Sun** |
| air | 1 bar N₂, 400 ppm CO₂, 28 g/mol, no ozone | same, no ozone | heat absorbed by N₂ alone is missing |
| longwave | – | semi-gray, fitted at 260 to 300 K | **the dark side is far colder; in dry air (Ben 1) this formula made the planet about 13 K too warm** |
| phases | water, ice and snow; "freezing" | ice below 271.35 K, latent heat of ice only at the surface | sea ice insulates and can grow to 50 m |
| ocean | slab 100 m, 4·10⁶ J/m³/K, no transport | slab 1 m, same heat capacity per volume, no transport | as the UM; "does not affect the time averaged steady state" (p. 3) |
| albedo | 0.06 water, 0.25 ice or snow | same | – |
| roughness | 0.01 m, heat 0.001 m | same | – |
| start | 300 K everywhere, dry, at rest | 300 K, at rest, humidity of our standard start | gone after weeks |
| smoothing | each model's own | ∇⁸, 2.4 h at the smallest wave | open (owner's decision 2) |
| grid, top | 4° × 5° or finer, top 1 to 10 Pa | T21 (5.6°), 26 levels, top layer 0 to 5 hPa | coarser, no upper stratosphere |
| mountains' wave drag, CO₂ frost | off | none | – |

SPEC.md P-5 names "blackbody spectrum" for the star; the paper wins on the set-up of a benchmark (P-3), so the case uses the paper's. The spectrum is not in git (no licence stated): `tools/star_spectra.py` says where it comes from and converts it.

### The information run: what it is read for, written before its numbers
Case `cases/bench/thai/hab1_info_t21.toml`, today's defaults (main aa0e175), T21, 7320 days. **It gives no verdict**, whatever its rows say, and it does not count.
1. **Does it settle by the proposed check, and how long would the judged run have to be?**
2. **Does the loss at the top equal the heat of growing ice and snow** (within 0.3 W/m²)? If not, the explanation above is wrong.
3. **Where each row lies** (inside, outside, undecided) and how far from the nearest edge. Only to know which rows are at risk.
4. **Is 95 % error small enough** for the rows to be decided at all?

*Rows tried once on an older run* (q46, blackbody star, days 4392 to 7320), as the rules ask: T_s 248.5 / 267.1 / 229.8 K, cover 0.57, albedo 0.220 (other definition 0.205). All five inside. So these limits were **not** written blind; they follow from SPEC.md and the published numbers alone.
*Expected* [guess]: much the same, T_s 245 to 251 K, the night side nearest to its warm edge.

### The information run: what came out (read once, 29 Dec 2026)
**INFORMATION, today's model, not the gate; no verdict word.** `out/hab1/info`, rc 0, 7320 days, 7.6 h on 4 threads. Last ten "years" (days 3660 to 7320). Figure: `docs/figures/hab1_info.png`.

| row | our run | accepted (P-2) | place | four models themselves | against them |
|---|---|---|---|---|---|
| global T_s [K] | 248.6 ± 0.4 | 224.6 to 252.6 | inside, 4.0 from the warm edge | 231.6 to 245.6 | **3.0 warmer than the warmest** |
| day-side T_s [K] | 267.1 ± 0.1 | 257.6 to 270.0 | inside, 2.9 from the warm edge | 260.7 to 266.9 | 0.2 above the warmest |
| night-side T_s [K] | 230.1 ± 0.6 | 191.6 to 235.1 | inside, 5.0 from the warm edge | 202.4 to 224.2 | **5.9 warmer than the warmest** |
| cloud cover | 0.528 ± 0.003 | 0.028 to 1.017 | inside (can't fail in practice) | 0.28 to 0.77 | inside |
| planetary albedo | 0.231 ± 0.001 | 0.19 to 0.31 | inside | 0.22 to 0.28 | inside, low end |

The four readings written beforehand:
1. **Settled? No.** The temperature still falls by 0.073 ± 0.051 K/yr (limit 0.02). The balance passes: −0.02 W/m² with the ice counted (limit 0.3). By 9.5.2 without the ice it would fail by far (−2.83). Ten more "years" cost about 3.8 h. Whether they settle it can't be promised: the last five years read +0.026 ± 0.049, and the error of ten years is larger than the limit itself, so weather can decide.
2. **Is the loss the heat of freezing? Yes.** Lost 2.83 W/m²; set free by growing ice 2.42, snow 0.34, ice removed above the cap 0.05. They agree within 0.02. The ice is 8.7 m thick on average and still growing by 0.2 m a year.
3. **Rows at risk:** none is near an edge compared with its error. All three temperatures lie on the warm side.
4. **Is the error small enough? Yes** for every row.

**Beside it stand:** the star (2600 K) lies outside our shortwave fit; T21 only; made energy, 2.4 h smoothing and the dim low cloud deck not repaired; the dark side is far colder than the longwave fit (260 to 300 K), which made dry Ben 1 about 13 K too warm. That our dark side is the warmest of all fits this last point, but the run doesn't show the cause. Nearly the same as the older run with a blackbody star (248.5 / 267.1 / 229.8 K).

No row of this rule is a wind, and no mark of item 4 was read. The run's health record, which was printed to check the run, holds one peak wind of the first year and one of the top layer; neither is used.

### Questions
- **365. Which albedo?** *Recommended:* the paper's way, against Table 4 (narrower). Reflected over incoming light would be 0.143 to 0.340.
- **366. May Hab 1 be judged with the own settling check?** By 9.5.2 as written it can never be judged. *Recommended:* yes; the owner decides, since 9.5.2 is a criterion.
- **367. Star:** the paper's spectrum or a blackbody (P-5)? *Recommended:* the paper's.
- **368. T21 or T42** (all four items; P-5 calls T21 a preview)? *Recommended:* judge at T21, where all planet items but 1 and part of 2 were judged, and repeat at T42 only if a row is undecided. Hab 1 at T42 would take about 2 days [estimate], over the 24 h limit.
- **369. "Year"** in 9.5.2 for these planets? *Recommended:* 366 days (60 orbits) for Hab 1, and for the others the whole number of orbits nearest to 365 days. One orbit of 6 days would make "ten years" two months.

## Common to items 4, 5 and 6
*Words below such as "met" are always "met at T21" (368).*
- **Runs:** today's defaults of the day they are judged, T21 (question 368), one binary per item. No key is set for the sake of a result.
- **Years:** blocks of whole orbits, or of days for item 5, nearest to 365 days (question 369). Means are over the last ten blocks, errors are 95 % from their spread, widened for correlation, as in Hab 1.
- **Settled:** 9.5.2 as written is computed and printed first. Where sea ice grows on a side that never sees the star, the decided check (366) is printed beside it, and it is the one that counts. Old runs show the need: the Yang planet lost 5.9 W/m² and stored 6.2, the 3000 K planet lost 1.3 and stored 1.3.
- **Undecided** is a word of its own; it is neither a pass nor a failure. A run over 24 h needs the owner.
- **Not run:** a gate whose input file is missing reads "not run", never "met" or "undecided". `scripts/check` names such cases at its end. The two star spectra (BT-Settl 2600 K for Hab 1, AD Leo for item 5) are not in git: `tools/star_spectra.py` says where each comes from and turns the downloaded files into `reference/spectra/`.
- **Not blind:** every measure that saved output allows was tried once on old scouting runs. The values are given.

## Item 6: clouds under the star
**SPEC.md:** "for a slowly rotating synchronous planet the day-side cloud cover and the planetary albedo increase with instellation"; P-2: for a sweep, "sign and monotonicity".

### Rule
**Three runs: 1200, 1600 and 2000 W/m²** (paper: 1000 to 2600; our ceiling is 1.5 times Earth's, 2042).

| row | measured | met | not met |
|---|---|---|---|
| A, albedo | reflected over incoming light, whole planet | both steps up, each larger than its error | either step down by more than its error |
| B, day-side cloud cover | total cover within 90° of the point under the star | the same | the same |

Anything else is undecided. *Item met* = both rows met and all three runs settled; *not met* = settled and a row not met.

- **Paper, Table 1 (p. 7), CAM3:** albedo 0.45, 0.49, 0.51: steps of only 0.04 and 0.02. T_s 230, 246, 266 K. These are printed beside ours, not judged. The text (p. 3) gives 0.53 at 1600 where the table has 0.49.
- **Row B is not in this paper** (later papers by the same authors: section "For the owner"). It says that high clouds cover about 60 % and low ones 80 % of the day side (at 1400 W/m²), and explains the rising albedo by stronger convection. It nowhere says that the cover grows. SPEC.md attributes it to the paper (P-3 asks to report this). Question 372.
- **Row B is at its ceiling in our model:** 0.94 in the old run at 1600 [run with the fault of the longwave at zero CO2]. It will probably come out undecided [guess], and then item 6 can't pass.
- *Tried once* (q46, 1600 W/m², not settled) [run with the fault of the longwave at zero CO2]: albedo 0.400 (the other definition gives 0.397, so the choice hardly matters here), day-side cover 0.94, T_s 269 K.

### Set-up against the paper (pp. 2 and 7)
| | paper | ours | difference |
|---|---|---|---|
| planet | 2 Earth radii, 1.4 g, 60 days, no tilt, circular | same | the period stays 60 days at every sunlight, as in the paper |
| sunlight path, star | blackbody 3400 K; path not printed | same star; slanted by the sun angle | – |
| air | 1 bar N₂, no CO₂, no ozone | same | **no CO₂ lies outside our longwave fit; an extension is used** |
| longwave range | valid to 0.1 bar CO₂ | fitted at 260 to 300 K | dark side about 250 K, colder at 1200 W/m² |
| phases, ice | ice module on in the sweep, albedo not printed | sea ice, own albedo | ice grows on the dark side |
| ocean | 50 m, immobile | 50 m, immobile | – |
| smoothing, grid | 3.75°, 26 levels to about 30 km | ∇⁸, 2.4 h, 5.6°, 26 levels | coarser |
| droplets | 14 µm liquid [inferred: its tests are 3.5, 7 and 28, and "double" lowers the albedo by about 0.1] | 10 µm | ours should be brighter: 7 µm gives the paper +0.06 |

**Case to write:** `yang13_s1600_t21.toml` brought up to date, and copies at 1200 and 2000. The known dim cloud deck (`cloud-deck-diagnosis.md`) is not repaired; it lowers the albedo, not necessarily the trend.

## Item 4: wind patterns at three rotation periods
### The rule (owner, 28 Dec 2026: rule (d) of `item4-options.md`; row 2 changed by the owner on 29 Dec 2026)
**Changed on 29 Dec 2026 by the owner (question 389, in their words: "G only the middle planet."):** the 59 m/s of row 2 bind the intermediate planet only. Until then row 2 also held for the fast planet. The fast planet's speed is shown beside the published "over 40" (no upper number exists) and stays bound by rows 1 and 3. **When it was changed, no wind of a new run had been read,** and the fast planet had never been run. One exception, on the intermediate planet, whose limit didn't change: on 29 Dec I saw by accident the largest single wind (116.5 m/s) in the health record of a crash test at 3000 K; it is not a number of this rule.

Written with our old run's numbers known [run with the fault of the longwave at zero CO2] (speed 69.6, not settled; it fails row 2) and before any wind of a new run was read. It replaces the decision on question 370.

**Three planets** as in "Which runs": slow (44.33 days), intermediate (8.83), fast (4.51). All numbers are the eastward wind on pressure levels, averaged over time and over all longitudes, then over pressure in the layer, then over area in the belt.

| row | planet | measured | met | not met |
|---|---|---|---|---|
| **1. Eastward over the equator** | intermediate and fast | 100 to 250 hPa, 10° S to 10° N | above 0 by more than its error | below 0 by more than its error |
| **2. Speed** | **intermediate only** (29 Dec) | 200 to 300 hPa, 60° S to 60° N | at or below **59 m/s** by at least its error | above 59 m/s by more than its error |
| **3. Grows from slow to fast** | all three | the number of row 2 | both steps up (slow to intermediate, intermediate to fast), each larger than its error | either step down by more than its error |

- **59:** SPEC.md's spread rule P-2. Published range 14 (Haqq-Misra et al. 2018) to 43.8 (ExoCAM in Sergeev et al. 2022); 43.8 − 14 = 29.8; half of it 14.9; 43.8 + 14.9 = 58.7, rounded to 59. The lower end (−0.9) limits nothing.
- **Time and error:** the last ten "years", error 95 % from their spread, as in "Common". The information runs read their last five.
- **Weights:** pressure: straight lines between the saved levels (100, 150, 200, 250, 300 hPa). Area: the model's own latitude weights; a latitude row counts if its middle lies in the belt.
- *Item met* = all rows met and all three runs settled. *Not met* = settled and a row not met. Anything else is undecided.
- **The slow planet has no limit of its own**, only its place in row 3. **The fast planet has none for its speed**, only rows 1 and 3.
- **Drawn and described, not judged:** jets, gyres, overturning, the halves east and west of the star.
- **Weakness, known to the owner:** the rule is mild. It would not notice wrong jets, or a wind too weak on the intermediate planet.

**Filled in by me, where the options page left it open** (plainest reading, not chosen by the old run):
1. "Over the equator" = 10° S to 10° N, the belt behind the numbers of the options page. "Eastward" = above zero by more than the error.
2. "Grows" = all three in order, by any amount beyond the error, as in item 6. No size is asked.
3. Pressure levels, because the published range was computed on them. The old run had only model levels (sigma 0.2 to 0.3).
4. The limit is 59.0, the owner's number, not 58.7.
5. *Decided (question 389, 29 Dec): row 2 does not hold for the fast planet.* I had read it so, because the owner had exempted only the slow one, and had marked the doubt: the range 14 to 43.8 was put together for the intermediate planet.

*What follows down to "Set-up against the paper", except "Which runs", is the withdrawn proposal of question 370, kept on record. Its marks are drawn, not judged.*

**SPEC.md:** "three rotation periods spanning their slow, intermediate and fast regimes; the circulation pattern (day–night overturning vs. superrotation and stationary Rossby gyres vs. mid-latitude jets) matches the regime the paper assigns."

### Which runs
Kopparapu et al. (2017), Table 1 (p. 33), the coolest planet of each star:

| regime in the paper | star | sunlight / Earth's | period |
|---|---|---|---|
| slow | 3700 K | 1.102 | 44.33 days |
| intermediate ("Rhines") | 3000 K | 0.955 | 8.83 days |
| fast | 2600 K | 0.882 | 4.51 days |

### Naming the pattern from the winds
The paper names regimes with two lengths. One is nearly fixed by the period alone, so I don't use it. The three marks below come from its wind figures (Figs. 5 and 9, pp. 27 and 31; speeds read off a colour scale, ±2 m/s).

| mark | how measured | paper: slow | intermediate | fast |
|---|---|---|---|---|
| **1. Overturning spans day and night** | east–west mass flow averaged over latitude, its zonal mean removed; the cell on each side of the rising air keeps its sign for at least 90° of longitude at 600 hPa | yes | yes | **no**, cells shorter than half the planet |
| **2. Strong wind everywhere** | zonal-mean wind at 200 to 300 hPa, averaged from 60° S to 60° N, above 24 m/s | no (about 3) | no (at most about 14) | **yes** (over 40) |
| **3. Jets away from the equator** | zonal-mean wind at 300 to 400 hPa: mean of 45° to 75° is stronger than mean of 0° to 20° | no (about 1 and 5) | **yes** (about 10 and −3) | off the scale, not used |

- **Slow** = 1 yes, 2 no, 3 no. **Intermediate** = 1 yes, 2 no, 3 yes, and eastward wind at the equator at 100 to 250 hPa (superrotation). **Fast** = 1 no, 2 yes. Any other combination = "no pattern of the paper".
- The 24 m/s is the geometric middle between 14 and 40. A reversal weaker than 10 % of the cell's strength doesn't end a cell. Both are my choices.
- **Met** = all three planets get the paper's name. **Not met** = settled and at least one gets another name or none, with every mark that decides it clear of its limit by more than its error. Otherwise undecided.
- *Tried once* on the old 3000 K run (1800 days, not settled; mark 1 can't be computed from what was saved): wind of mark 2 **70 m/s**, mark 3 yes by a little (58.7 against 56.4), eastward at the equator (64). **So our intermediate planet blows about five times as hard as the paper's and would not get its name.** I leave the limit where the figures put it; no limit between 14 and 40 would change this.

**SPEC.md's words don't fit this paper.** It gives mid-latitude jets to the *intermediate* planets, and to the fast ones "very strong superrotation at all latitudes" (p. 15). SPEC.md's order (gyres, then mid-latitude jets) is that of Noda et al. (2017), types I, II and IV (looked up 28 Dec, see "Information runs"). The rule follows "the regime the paper assigns". Stationary gyres are drawn and described, not judged, since the paper gives no number for them (question 370).

### Set-up against the paper (Kopparapu §2, pp. 6 and 7)
| | paper | ours | difference |
|---|---|---|---|
| planet | Earth's size and gravity, no tilt, circular | same | – |
| star | BT-Settl spectra | to be made from the same source for 3700, 3000 and 2600 K | **2600 K and 3700 K lie outside our shortwave fit (3000 to 3400 K and the Sun)** |
| air | 1 bar N₂, no CO₂, no ozone | same | outside the longwave fit, as in item 6 |
| weight of water vapour | counted in the pressure | not counted | grows with warmth: a reason for the coolest planet of each star |
| phases, ice | ice model CICE; ice 0.67 / 0.30, snow 0.80 / 0.68 | ice 0.73 / 0.33, snow 0.96 / 0.68 | ours brighter in visible light, of which red stars have little |
| ocean | 50 m, albedo 0.07 / 0.06 | 50 m, 0.06 | "swamp" in the second paper, 50 m in the first |
| smoothing, grid | finite volume, 4° × 5°, 40 levels to about 1 hPa | ∇⁸, 2.4 h, 5.6°, 26 levels | **our smoothing was found too strong at T21 in item 9; its effect on these winds is not known** |

**Still to do before the runs:** two new cases, the third brought up to date, output of the wind on all levels (without it mark 1 can't be read), a reading tool with review.

## Item 5: star and ice
**SPEC.md:** "the instellation at which an aquaplanet freezes over is lower for an M-dwarf spectrum than for a G star (sign required; magnitude by the spread rule)."

### Rule
- **Frozen over** = sea ice covers at least 99 % of the planet as a yearly mean, five years in a row. It counts from then on; the run need not be settled, because a frozen planet takes very long. The paper calls it "ice covers the entire hemisphere, with a mean ice line latitude of 0°" (p. 20).
- **Open** = yearly ice cover below 90 % *and settled* by 9.5.2. A slowly freezing planet must not pass as open.
- Neither after 49 years (the 24 h limit) = undecided.
- **Sign, step 1** (with the paper's albedo of ice and snow, 374): the Sun's planet and the red star's planet, both at **82.5 %** of 1360 W/m² (1122 W/m²), the middle of the paper's two thresholds, from the same warm start.

| result | word for the sign |
|---|---|
| Sun's planet frozen, red star's open | **met** |
| the reverse | **not met** |
| both open, or both frozen | next pair 5 points lower, or higher; if a step jumps over both thresholds, halve it; at most three pairs, then undecided |

- One sunlight is enough because, from the same start, less light can only freeze a planet more easily. That is assumed, not tested.
- **Decided on 29 Dec (381), after the information pair at 82.5 % was read, so with that pair known; none of the three cases arose in it:**
  a) one planet frozen or open, the other undecided after 49 years: **undecided, no next pair, ask.**
  b) a planet settled with ice between 90 and 99 % is neither open nor frozen: undecided, the same as a).
  c) the settling test is looked at after every year and the first pass counts, as before; the ten-year trends of all years are printed beside the pass.
- **Size, only after the sign:** the paper's thresholds are 92 % (Sun) and 73 % (AD Leo), 19 points apart. One model with other physics: ±30 % (P-2), so **13 to 25 points**. Each threshold must be known to 2 points, about 8 more runs. **Until then item 5 reads "sign met at T21, size open", not "met"** (373). A wrong sign ends the item.
- *Tried once:* no old run has this set-up.

### Star spectrum
AD Leo's measured quiet spectrum, the file the paper names (p. 12; Segura et al. 2005, Astrobiology 5, 706): http://vpl.astro.washington.edu/spectra/stellar/adleo_dat.txt . Fetched and converted (`tools/star_spectra.py`). **No licence is stated**, only the request to cite the paper, so it stays out of git. Below 0.7 µm it carries 5 % of its light, a 3400 K blackbody 14 %. A blackbody would therefore make the ice too bright and work against the sign. The Sun is our TSIS-1 file; the paper used Chance & Kurucz (2010).

### Set-up against the paper (pp. 10, 11, 19, 20)
| | paper | ours | difference |
|---|---|---|---|
| orbit | tilt 23°, circular, day and night, 1360 W/m² = 100 % | same | – |
| air | Earth's CO₂ (400 ppm), CH₄, O₂, H₂O; **ozone set to zero** | N₂, O₂, CO₂ 400 ppm, no ozone | no CH₄ |
| start | 37 years at 100 %, then 40 at each step | warm start at the step's own sunlight | one start for both stars |
| phases, ice | CICE without drift; ice 0.67 / 0.30, snow 0.80 / 0.68 | ice 0.73 / 0.33, snow 0.96 / 0.68 | ours is brighter in visible light, which helps the sign and enlarges the size: **so the judged pair takes the paper's values (374)** |
| ice cap | none named | default 50 m, not the 3 m of item 7 | with 3 m, surplus ice is thrown away and heats the planet |
| ocean | 50 m, no heat transport | same | freezes at more light than with currents (their own remark) |
| longwave range | – | fitted at 260 to 300 K | **their frozen planet has 215 K**; matters less for the sign, since freezing starts from a warm planet |
| smoothing, grid | not printed on these pages | ∇⁸, 2.4 h, 5.6°, 26 levels | – |

`ice_snow_albedo` must stay unset (the new key is another one): one fixed value for both stars would remove the effect under test.

### Questions
- **370. Item 4:** follow the paper's patterns where SPEC.md's words differ, with gyres described but not judged? *Recommended:* yes; it reads a criterion, so the owner should see it.
- **371. Item 4:** the coolest planet of each star, or the warmer ones of the paper's wind figures (38.7, 7.65 and 4.25 days)? *Recommended:* the coolest. The warmer ones are close to losing their water, where our air limit of 0.1 kg/kg has stopped a run. The paper gives all planets of a star the same regime.
- **372. Item 6:** keep the cloud-cover row although the paper doesn't state it? *Recommended:* judge it as SPEC.md has it unless the owner changes SPEC.md. By my guess it decides the item.
- **373. Item 5:** sign first, size later? *Recommended:* yes, and no "met" before the size is known.
- **374. Item 5:** which albedo of ice and snow? Ours helps the expected sign. *Recommended:* judge with ours, and if the sign is met, repeat the deciding pair with the paper's values. That needs a small new key.

## Information runs of items 4, 5 and 6 (questions 376, 378 to 380; written 28 Dec before the first start)
**Label: "information, today's model, not the gate".** No verdict word. They are to find a fault before the tuning. All at T21, program aa0e175 (sha256 2ba95882…), cases `cases/bench/info46/`, queue `tools/info46_queue.sh`, reading `tools/planet_items.py`.

- **Order (380):** 4 (3000 K), 6 (1200, 2000, 1600 W/m²), 4 (2600 K, 3700 K), 5 (Sun, AD Leo).
- **Length (378):** items 4 and 6 ten "years" (355 to 366 days), the last five read. **Too short for the settling rule, so nothing here is settled.** Drift and balance stand beside every number. If five-year mean and mean plus ten more years of the same drift lie on different sides of a limit, the tool says "drift could change it" and gives the hours for ten more years. Item 5: until the rule's "frozen" or "open", at most 40 years.
- **Known beforehand:** the old 3000 K run (69.6 m/s) and the old 1600 W/m² run (albedo 0.40, day-side cover 0.94), both [run with the fault of the longwave at zero CO2]. So these are not blind.
- **For all:** the program is the one with the made energy, the 2.4 h smoothing and the dim cloud deck not repaired. A number here can't say which of them is behind it, and the gate runs may come out differently.

**What each result would and would not mean**

| run | result | would mean | would not mean |
|---|---|---|---|
| **4, 3000 K** | row 2 above 59 m/s | too fast by the rule; a fault to look for before the tuning, first in smoothing and friction | which cause it is; nor that the gate must fail after the repairs |
| | row 2 from 44 to 59 m/s | above all published models, but within the rule | a fault shown |
| | row 2 from 35 to 44 m/s | inside the spread of the four THAI models | that the wind is right |
| | row 2 from 14 to 35 m/s | between the two published answers | a fault shown |
| | row 2 below 14 m/s | weaker than all published models; the rule doesn't notice it, so it is said | a failure |
| | row 1 westward | against every source; a fault to look for | which cause it is |
| | row 1 eastward | as every source | much: it is the mildest row |
| **4, 2600 K** | row 1 | as for 3000 K | as for 3000 K |
| | row 2's speed, any value | counts only in row 3 (owner, 29 Dec); shown beside the published "over 40", which has no upper end; below 40 is said | a failure by itself |
| **4, 3700 K** | row 2's speed, any value | counts only in row 3; the published values are about 3 (Haqq-Misra), about 4 to 5 for the whole air (Noda) | a failure by itself |
| **4, all three** | both steps up, larger than their error | the wind answers to the period as in both papers with three planets | that its size is right |
| | a step down, larger than its error | our wind doesn't follow the period as published; a fault to look for | which planet is wrong |
| | a step within its error | nothing | "no change" |
| **4, marks and maps** | jets, gyres, overturning | described beside the sources, which differ among themselves | anything for the rule |
| **6, albedo** | both steps up and larger than their error | the cloud answer has the paper's sign | that its size or the clouds are right; the paper's steps are only 0.04 and 0.02 |
| | a step down and larger than its error | a fault in how clouds answer to sunlight; it would bear on warming in general | that the known dim deck is the cause |
| | a step within its error | nothing | "no change" |
| **6, cover** | anything, if cover is above 0.9 everywhere | **nothing: no room to rise** | agreement or disagreement with the paper |
| **5, pair** | see the sentence below | | |
| **a run that breaks off** (too much water vapour) | | the planet lies outside what the model can do today | a wrong regime or trend; it is reported, not worked around |

**Item 5 is read one way only (379), because our cold ice and snow are brighter in visible light than the paper's and so help the expected sign:**
- *AD Leo's planet frozen and the Sun's open:* the reverse of the paper despite that help. **A real fault to look for.**
- *The Sun's planet frozen and AD Leo's open:* the expected sign. **It says little**, and is not written down as support for the model.
- *Both frozen or both open, or neither after 40 years:* no sign. No further pair is started; I ask.
- The year in which a planet freezes is not compared between the two: a start from the same warm ocean says nothing on thresholds.
- **Read on 29 Dec (information, no verdict; nothing above changed):** the Sun's planet froze over (year 9; five years in a row by year 13), AD Leo's stayed open and settled (year 25). The expected sign, so by the line above it says little. Numbers, albedo, hours and unclear wording: `docs/progress.md`, "2026-12-29 (planet-item-rules)".

**The old 70 m/s and the new number.** Old [run with the fault of the longwave at zero CO2]: `climatology/zonal_u.npy` of the run `hm18_fix` (time and zonal mean on the model's own levels, days 900 to 1800), mass mean of the levels with sigma 0.2 to 0.3 (about 200 to 300 hPa), area mean from 60° S to 60° N: 69.6 m/s. The new tool repeats it (`planet_items.py old`: 69.6). The paper's quantity is the same kind, the zonal-mean wind of its Fig. 9 (p. 31), on pressure levels and also for the halves east and west of the star. The tool prints both ways for every planet. Two differences stay: the paper's "at most about 14" is read off a colour scale, and its figure shows the warmer planet of the star (7.65 days, 1575 W/m²), not ours (8.83 days, 1299 W/m²).

**Second source for the winds of the 3000 K planet (read 28 Dec before any wind of our Hab 1 run; the 24 m/s named here are the withdrawn limit).** The four THAI Hab 1 models, Sergeev et al. (2022, Planet. Sci. J. 3, 212, doi 10.3847/PSJ/ac6cf2), Fig. 10 (p. 18 of arXiv:2109.11459), a contour picture with lines every 10 m/s, so good to about 5 m/s. Their published fields give the same quantity directly (`tools/thai_hab1_winds.py`; at 250 hPa it repeats the picture's contours):

| m/s | mark 2 (200–300 hPa, 60° S–60° N) | east / west half | mark 3: 45–75° less 0–20° | over the equator, 100–250 hPa |
|---|---|---|---|---|
| ExoCAM | 43.8 | 34 / 53 | −22 | 43 |
| LMD-G | 42.8 | 30 / 56 | −27 | 43 |
| ROCKE-3D | 39.6 | 45 / 35 | +40 | 22 |
| UM | 35.1 | 31 / 40 | −15 | 32 |
| Haqq-Misra et al. (2018), one model | at most about 14 | – | about +13 | – |

- **All four lie above item 4's limit of 24 m/s**, and three of four fail mark 3. The limit rests on one model.
- **How far that goes:** Hab 1 turns in 6.1 days, between item 4's intermediate planet (8.83) and its fast one (4.51), and has the star of the fast one, for which Haqq-Misra has over 40 m/s. So the four models don't prove its "14" wrong. Noda's winds are about a quarter lower at 8.83 than at 6.1 days; the four models scaled that way would have about 27 to 34 m/s [estimate], still above 24.
- A like planet, not the same: Hab 1 has a 2600 K star, 6.1 days, 900 W/m², 400 ppm CO₂, 0.91 Earth radii, 9.12 m/s²; item 4's has 3000 K, 8.83 days, 1299 W/m², no CO₂, Earth's size and gravity.
- **Reading, fixed now that the spread is known:** 35 to 44 m/s is "inside the spread", no fault shown. 24 to 35 m/s lies between the two published answers, no fault shown either. Above 44 m/s is above all five models; the old 69.6 m/s [run with the fault of the longwave at zero CO2] is 1.6 times the highest. Since the owner's rule this is description only; the rule's limit is 59 m/s.

**Noda et al. (2017, Icarus 282, 1–18, doi 10.1016/j.icarus.2016.09.004).** Another quantity, so only for the size: wind over the equator at sigma 0.17 (Fig. 4c, p. 5, good to about 3 m/s; finer grids Fig. A.1, p. 16) and the mean of the whole air mass (Fig. 7, p. 9, about 1 m/s; finer grids Fig. A.2, p. 16). Ω* is Earth's day over the planet's; between its runs I drew a straight line.

| planet of item 4 | Ω* | Noda's type there | equator at sigma 0.17, T21 | whole air mass, T21 (T42, T85) | Haqq-Misra, mark 2 |
|---|---|---|---|---|---|
| 3700 K, 44.33 d | 0.023 | between I and II | about 8 | about 4 (T85 about 5) | about 3 |
| 3000 K, 8.83 d | 0.113 | II | about 40 (T42 at 0.1: about 34) | about 23 (about 17) | at most about 14 |
| 2600 K, 4.51 d | 0.22 | just past II's end (0.2) | about 59 | about 33 | over 40 |

- **Its types (pp. 5 to 11, section 6.1 p. 13):** I, day-night convection, very slow; II, broad westerly wind over the equator with a standing Rossby wave, Ω* 0.05 to 0.2 (20 to 5 days); III, the same with a slow north-south swing, up to 0.8; IV, a pair of jets in middle latitudes and easterly wind over the equator, from 0.7 (1.4 days; about 0.1 lower at T42). At 0.7 to 0.8 both III and IV occur.
- **For item 4:** none of our three planets is fast enough for its type IV. For 8.83 days it has the wind strongest over the equator, so mark 3 would be "no" where Haqq-Misra has "yes"; three of the four THAI models say "no" too (at 6.1 days).
- Its planet is simpler: 1380 W/m², a surface that holds no heat, no clouds, air that lets all sunlight through, only water vapour absorbing heat radiation.
- **The old sentence of SPEC.md** ("day–night overturning vs. superrotation and stationary Rossby gyres vs. mid-latitude jets") **follows this paper:** types I, II and IV in this order, type III left out. "Gyres" is not its word (it says stationary Rossby wave and cyclones). The words "slow, intermediate and fast" are not its division. That the sentence was written from this paper is likely, not proven.

**Set-up against the rule's tables:** as listed there. Stars of item 4: BT-Settl 3700, 3000 and 2600 K with log g 5.0 (the paper names none). Each case file lists what differs from the Hab 1 case.

## For the owner
**Answered on 28 Dec, see "Decided later on 28 Dec".** Kept as written before the answer.

Written 28 Dec on the coordinator's order. Look-ups and arithmetic on saved runs only: no new run, no verdict changed.

### The settling check, once for all planets (question 366, with 168 b)
*Definition, committed before any number of it was computed.* A planet run is settled if, over its last ten "years" (whole orbits nearest to 365 days; shorter if the saved rows don't reach back, but never before the end of the spin-up):
- **(a)** the trend of the yearly mean T_s is below 0.02 K/yr *with* its 95 % error (Student t, widened for correlation; with fewer than 12 rows a year: the line through the single rows);
- **(b)** what the planet gains or loses at the top, less the closure residual (the quantity of 9.5.2), is within 0.3 W/m² **after adding the heat that only goes into ice**: sea ice growing, snow piling up on it, and ice or snow thrown away above the caps. In other words: the air and the water themselves store less than 0.3 W/m².

The cap term counts for every cap, so the 3 m of item 7 at 0° and the 50 m default are treated alike (168 b). Without sea ice (b) is 9.5.2's own balance. Part (a) is stricter than 9.5.2, which ignores the error; both readings are printed. Tool: `tools/own_settling.py` (no code review; it gives no status).

*How the change of verdicts is counted, also fixed before:* a gate keeps its verdict only if every run the verdict needs is settled; otherwise it would read "undecided". Counted three times: by 9.5.2's arithmetic, by the own check, by the own check without the error in (a). Known before: the 9.5.2 numbers of all these runs (investigation report, section O).

**Result** (17 judged runs; tried first against the two older tools, which give the same numbers). None of the judged runs but 0° has growing ice, so part (b) with ice changes **no** answer. What changes answers is part (a).

| gate, verdict today | 9.5.2's arithmetic | own check | own check without the error in (a) |
|---|---|---|---|
| 1 fast, NOT MET | stays | **undecided** (-0.015 ± 0.033 K/yr) | stays |
| 1 slow, MET | stays | stays | stays |
| 2, MET | **undecided** (reference, g = 16, S0 1000: -0.025 to -0.029 K/yr from four single days) | **undecided** | **undecided** |
| 3 Ben 1, NOT MET | **undecided** (-1.02 K/yr, -0.68 W/m²) | **undecided** | **undecided** |
| 7, NOT MET | stays: the change of sign rests on 23.5° and 54°, both settled | **undecided** (0.015 ± 0.012; 0.011 ± 0.032) | stays |
| 9, NOT MET | stays | **undecided** (four single days, ± 0.11) | stays |
| **changed, of 6** | **2** | **5** | **2** |

- **So my check as first proposed is too strict in (a).** Ten years with ordinary weather leave an error of 0.01 to 0.05 K/yr, more than the limit itself. Hab 1 would almost surely stay "undecided" too [guess].
- **What two of six means:** items 2 and 3 were judged on runs too short for 9.5.2, as already recorded (question 329). That is not an effect of the ice term. No verdict is changed here.
- **0° (168 b), ten years each:**

| model years | trend, K/yr | top less residual | thrown away above 3 m | ice + snow growing | air and water themselves |
|---|---|---|---|---|---|
| 11 to 20 | -0.020 | **-0.670** | 0.487 | 0.052 | -0.132 |
| 21 to 30 | **+0.036** | **-0.470** | 0.429 | 0.064 | +0.023 |
| 31 to 40 | **+0.030** | **-0.323** | 0.377 | 0.029 | +0.083 |
| 41 to 50 | **+0.052** | -0.233 | 0.342 | 0.018 | +0.126 |

  Bold = misses 9.5.2. Counting the cap flow as known would have passed the balance in all four decades and the whole test in the first (-0.0199 against 0.02, by a hair). **It wouldn't settle 0° today: the planet still warms.** The table of question 329 names the balance as the reason for years 41 to 50; it is the trend.
- **A weakness of (b):** it accepts any cap flow. The ice thrown away leaves its heat behind, so a thin cap over a cold dark side is a heater. By conduction (2 W/m/K, 40 K across the ice) that is about 13 W/m² averaged over a planet with one dark half for a 3 m cap, 0.8 for 50 m [estimate].

*Recommended to the owner, changed after seeing these numbers:* (a) as 9.5.2 has it, with the error printed beside it; (b) with growing ice, snow and the cap flow; and if the cap flow exceeds 0.3 W/m², the verdict says "with a cap flow of … W/m²". Longer windows for the error only where a verdict hangs on it.

### Ice on the dark side in THAI (question 366)
| | what it does | source | grows? |
|---|---|---|---|
| protocol | albedo 0.25 for ice or snow, 0.06 for water; 100 m of water. No word on thickness, on freezing heat or on a cap | Fauchez et al. 2020, p. 710 (§3.2), Table 2 (p. 711) | not said |
| all four, as summarised | "constant bolometric albedo, 0.06 and 0.25, above and below freezing" | Sergeev et al. 2022, p. 3 | not said |
| ExoCAM | a real ice model (CICE); for this very case "sea ice [is] allowed to evolve naturally" | Wolf et al. 2022, pp. 2 and 9 | free to; no thickness printed. Its file loses 1.7 W/m² at the top, the direction of growing ice [inference] |
| ROCKE-3D | a real ice model: four layers, heat, snow turning to ice, drift | Way et al. 2017, pp. 22 and 23 (general, not this case) | free to; no thickness printed. Top balance -0.2 W/m² |
| LMD-G | ice stored on the surface; **2740 of 3384 cells hold exactly 1000 kg/m², none more** | its own file, `h2o_ice_surf` (measured) | **stopped at about 1 m**; the papers don't say so |
| UM | only the albedo changes, "a simple representation of the sea-ice albedo feedback" | Sergeev et al. 2022 b (arXiv 2207.12342), p. 4, same model and planet | no thickness is mentioned; the wording means no [inference] |

So "theirs doesn't grow" is true for one, limited for one, and probably false for two. **For the range of four, our growing ice is not foreign**, but it is a set-up difference to UM and LMD-G and is named as such.

Ways to do it:
- **Leave it growing and use the check above.** Nothing to build. The heat it frees is a few W/m² and falling. *Recommended.*
- **The protocol's words alone** (water cools below freezing, only the albedo changes): **we have no key for it.** `[surface.sea_ice] enabled = false` drops the ice but also the change of albedo. It would be a small key, off by default; then 9.5.2 could be met as written [guess].
- **A cap of about 1 m like LMD-G:** the key exists (`max_thickness`), but in our model it would heat the dark side by tens of W/m² [estimate, see above]. Not recommended.

### Clouds against sunlight (question 372)
**The 2013 paper:** nothing on cover against sunlight. Fig. 1 (p. 2) shows maps at 1400 W/m² only; Fig. 2 (p. 3) temperature, stratospheric water, albedo and greenhouse effect; Fig. 4 (p. 5) 1400 only; Table 1 (p. 7) albedo. The text names no supplement.

**Yes, in later papers of the same authors:**
- **Yang & Abbot 2014 (arXiv 1403.0905), the same planet, model and albedo values as Table 1:** Fig. 5d (p. 7), warming effect of day-side clouds: about 43, 47, 46, 48, 53, 58, 70, 77 W/m² at 1000 to 2400 in steps of 200 (read off, ± 1). At our 1200, 1600 and 2000: 47, 48, 58, rising. In words (p. 4): higher sunlight "drives stronger convection, producing more clouds and increasing their optical depth". **No number for cover.** Fig. 3a (p. 4): cloud ice by temperature at 1400 to 2000 does **not** simply rise (peak about 10.4, 10.6, 7.8, 8.5 g/m²).
- **Yang et al. 2014 (arXiv 1404.4992), another planet (Sun-like star, 128-day rotation, not locked):** maps of total cover at 1365 and 3000 W/m² (Fig. 2b and d, p. 3): clearly more at 3000. Text p. 5: a broader area of high cover and more cloud water. No number.
- Yang et al. 2019 compares models at fixed sunlight: nothing on this.

So SPEC.md's cover row has support in words and maps, **not a number to compare with**, and none for total day-side cover on this planet. *Recommended still:* keep the row (sign only, as SPEC.md has it). If the owner wants a row that can be decided although our cover is already 0.94: the day-side cloud warming, printed beside it and judged for nothing. Making it a judged row would change the criterion.

### Item 4: the two sentences side by side (question 370)
| | SPEC.md (section 9, P7 item 4, line 1640) | Haqq-Misra et al. 2018 (arXiv 1710.00435) |
|---|---|---|
| whole | "Haqq-Misra et al. (2018) **or** Noda et al. (2017): three rotation periods spanning their slow, intermediate and fast regimes; the circulation pattern (day–night overturning vs. superrotation and stationary Rossby gyres vs. mid-latitude jets) matches the regime the paper assigns" | – |
| slow | day–night overturning | "thermally-direct circulation with heating and rising air on the day side" (p. 11): **same** |
| intermediate | superrotation and stationary Rossby gyres | "strong upper-atmosphere superrotation as well as strong upwelling beneath the substellar point" and "**asymmetric zonal jets at midlatitudes**" (p. 12): superrotation same, jets instead of gyres |
| fast | mid-latitude jets | "weak convective motion beneath the substellar point" (p. 12), "**very strong superrotation at all latitudes** and in both hemispheres" (p. 15): **different** |

The paper leaves out periods of a day or less (p. 12). SPEC.md's bracket may describe Noda et al. [guess; not to be had, doi 10.1016/j.icarus.2016.09.004]. SPEC.md's own last words, "matches the regime the paper assigns", point to the paper. *Recommended:* the paper's patterns.

### On which grid is a planet gate judged? (one question for all items)
SPEC.md P-5 calls T21 "preview" and T42 "production"; P7 names no grid. Ocean items: 2.2 to 2.5 h per year at T42 on 4 threads (measured on Earth), 20 years per run unless stated; the hours are estimates and add up runs one after another.

| item | grid of the paper | ours | T42 for one set |
|---|---|---|---|
| 1 | T85, 30 levels (p. 2) | **T42** | done (14.6 and 16.9 h) |
| 2 | mostly T42, up to T170 for fast rotation; 30 levels (p. 3) | rotation **T42**; g and sunlight T21 | 3 runs, 3000 days: about 17 h at the speed of item 9's newest pair, about 60 h with the 5-minute step of the rotation runs |
| 3 Ben 1 | 4° × 5° (three models), 2.5° × 2° (UM); 40 to 51 levels (Turbet et al. 2022, Table 2, p. 3) | T21 | about 9 h for 1098 days [guess, 8 times T21] |
| 3 Hab 1 | the same (Sergeev, Table 2, p. 4) | T21 | about 2 days |
| 4 | 4° × 5°, 40 levels (Kopparapu, p. 6) | T21 | 3 runs, 130 to 150 h |
| 5 | not printed (CCSM4, p. 10) | T21 | 2 runs of 20 years 90 to 100 h for the first pair; up to 49 years each 215 to 245 h; the size about 8 runs more |
| 6 | 3.75°, 26 levels | T21 | 3 runs, 130 to 150 h |
| 7 | **T21, 10 levels** (p. 8); the authors compared with T42 | T21, as the paper | 5 runs, 20 years 220 to 250 h; with the 200 years they really took 440 to 500 h |
| 8 | not looked up (no rule yet) | – | 2 runs, about 90 to 100 h [guess] |
| 9 | T42 and finer, as item 2 | T21; T42 pairs as information | 2 runs, 3000 days: about 11 h (measured speed, 2060 s per 300 days) |

- T21 is 5.6°, T42 2.8°. The papers of items 3 Hab 1, 4 and 6 lie in between; item 7 used T21 itself. Only items 1, 2 and 9 used T42 or finer.
- **Cheap at T42:** items 2 and 9, together about 28 h. **Dear:** 4 to 7, 5 to 20 days each.
- *A suggestion:* judge each item on the grid nearest to its paper's that we have: T42 for 1, 2 and 9, T21 for 7. For 3, 4, 5 and 6 at T21, with T42 only where undecided. Item 9 has already failed at T21; judging it again on another grid after seeing the result is the owner's to allow.
