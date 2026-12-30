# Item 1, fast rotation: why is the pole too cold? A bounded search (2026-12-30)

One worker, one day, saved files first (owner, 30 Dec 2026). **Information only: no verdict, no changed setting, no new 3-D run.**
Sections 1 to 3 were written, committed and pushed **before any test of section 3 was run**. "Ring" = 80 to 90 degrees, both hemispheres.
Paper = Merlis & Schneider (2010), arXiv:1001.5117v1; OGS08 = O'Gorman & Schneider (2008). T42 judges item 1.

## 1. What was tried (from the record, branch `investigation-polar-air` and `docs/progress.md`)

| tried | grid | result (K unless said) | record |
|---|---|---|---|
| paper's roughness; then its longwave form | T21 | night minimum 225.6; 224.0 | 2026-12-18 |
| all small printed differences together (sunlight path, no ice, exact humidity, convection closure, no trigger) | T21 / T42 | night minimum 213.6 / **227.8** (needs 237); slow case 238.5, passes | 2026-12-23 (4) |
| more exchange with the ground (gustiness 6.3 m/s) | T21 | night side 0.59 [0.21, 0.97] and poleward of 80 degrees 0.14 [-0.56, 0.84] of what still air would give: undecided, small | 2026-12-24, R3 |
| heat budget of the ring | T42 | winds bring 103.6 +- 2.2 W/m2; numerics at most 0.5 % of a layer's warming; 9 K are worth 24 W/m2 (+23 %) | 2026-12-27 (2) |
| shallower stirred layer (Ri_c 0.25) | T42 | ground -11.0 +- 1.2, air -6.6 +- 1.8: the wrong way | 2026-12-27 (6) |
| smoothing 12 h instead of 2.4 h | T42 | ground -0.35 +- 0.99, air +0.77 +- 0.95: not shown (up to +2.4 / +3.4 not excluded) | 2026-12-28 (9) |

The statements in the order for this search were checked against these entries and hold. Two remarks. The word "numerics excluded" covers the numerical *terms in the ring's budget*, not what the grid does to the
storms. And "9 K" is the distance to the lower pass limit of 237 K; the ground of the whole ring has 233.5 K, its coldest point 227 to 228 K.

## 2. Set-up against the paper, and what the paper says about spread

The line-by-line table is in [merlis_schneider2010.md](../papers/merlis_schneider2010.md) (D1 to D10, A1); I read both set-up sections again and found it right. **Still different:** virtual temperature in the dynamics and in the
convection (D6), finite-volume transport of vapour (D7), cut-off filter instead of del-8 (D8), T85 with 30 levels (D10). Not printed: stability functions, gustiness formula, levels, sponge, gas constants.
**New in this reading:**
- **The start is not printed by the paper; ours is a mid-latitude jet state** (`jw06`, about 35 m/s of westerlies in both hemispheres). OGS08 (p. 3817) started from "an isothermal rest state". If this planet has more than one steady climate, the start can choose it.
- **The paper prints a circulation that nobody has compared with ours** (2026-12-23 says "the jets were not compared"). Fig. 6, fast, mean wind along latitude circles: on the equator *easterly* above sigma 0.45 (about -20 to -25 m/s at 0.28, about -8 at 0.43),
  a small westerly core of 5 to 10 m/s only near sigma 0.6 to 0.7; westerly jets poleward of 42 degrees, about 32 m/s at 65 degrees and sigma 0.28, 22 at 0.54, 5 to 10 at the ground (all +- 5, read by eye). Our record has +32.7 m/s on the equator at sigma 0.43 (T42)
  and +93.6 at sigma 0.10 (T21). It was counted as "superrotation: yes".
- **Air at the paper's pole** (Fig. 13a): 230 to 240 K at sigma 0.6 to 0.9, the 240 K line meets the edge of the figure at sigma 0.89 (south) and 0.97 (north). So the paper's polar air is not warm either; its ground lies between 240 and 250 K (Fig. 1).
- **Spread between models: the paper gives none for the fast case.** It says (p. 2) that "most features of the simulated flows are similar at T42 resolution or with different subgrid-scale filters", (p. 3) that the radiation constants affect "the precise surface temperatures obtained",
  and (p. 11) that the equatorial superrotation is "sensitive to horizontal resolution and the subgrid-scale filter. With higher resolution or weaker filtering, the superrotation generally extends higher into the troposphere and has a larger maximum value".

## 3. Six causes, each with its test (limits fixed here)

Known to me before writing: all numbers of section 1 and 2, the budget table of 2026-12-27, night-side means (240.3 K fast, 238.9 K slow) and outgoing longwave (207 and 212 W/m2 at T42, against 240 and 221 read from the paper's Fig. 10). Not known: our wind sections, jets, eddy energy, the place of our contours.
"Supported" never means "proved": saved files can show that two things go together, not which drives which.

| # | cause | why; sign and rough size expected | test on saved files | excluded if / supported if |
|---|---|---|---|---|
| C1 | **Another circulation**: the equator turns too fast westerly, the jets at 65 degrees are too weak or misplaced, so less heat reaches the pole | known +33 against about -8 m/s at sigma 0.43. Colder pole with more superrotation; size unknown (guess: several K) | (a) our mean zonal wind against Fig. 6 at the equator (rows within 10 degrees) and 65 degrees, sigma 0.28, 0.43, 0.54, lowest level; (b) S = largest equatorial wind, sigma 0.1 to 0.9, against the ring's T_s over the saved fast runs (T21 old and new, T42, shallower layer, 12 h) | (a) "another circulation" if two or more of the eight points differ by more than 15 m/s. (b) supported if both colder runs (T21 new; T42 shallower layer) have a larger S than T42's control, the latter beyond 2.8 se; excluded *as the common thread* if neither has |
| C2 | **Grid**: T42 instead of T85 | T21 to T42 warmed the night minimum by 14 K; one more doubling could give a few K more. Against it: the paper finds T42 "similar" | T21 against T42, same set-up: ring's T_s and the heat brought to it (outgoing longwave less absorbed sunlight) | excluded if T42's ring is not at least 2 K warmer than T21's; else "possible", size not measurable from two grids (the step differs too) |
| C3 | **Not the pole: the whole night side is too cold**, in both rotations, so the source is in the radiation or the day side | paper: night 240 to 250 K in both; ours 240 and 239 in the mean. Would explain 5 to 10 K everywhere | (a) the T_s contours of Fig. 1, read from the drawing's coordinates, against our T_s at the same points, by region; (b) the grey longwave worked out by hand for the paper's own night-side air of Fig. 9a: which ground temperature does it give? | (a) excluded if the night outside the polar caps (below 70 degrees) is less than 3 K too cold in the fast case; supported if at least 5 K in the fast case and the slow night is too cold by at least 5 K as well (Fig. 9a: just under 250 K, taken as 247 +- 3). (b) if the printed formulas give our ground within 2 K, the paper's warmer slow night does not follow from what it prints |
| C4 | **Weight of water vapour** (virtual temperature) missing | the moist day side is lighter: sharper contrast, stronger storms, warmer pole; guess +5 % heat (1 to 2 K) | column means from saved maps: contrast between 30-50 and 70-90 degrees of T_v (T plus 0.608 T q, q from the column water) over that of T, ratio r; heat brought taken as r^2 (range r to r^4) | excluded *as the only cause* if r^4 < 1.23 (the missing 23 %); "possible alone" if r^2 >= 1.23 |
| C5 | **The start**: two steady climates, ours reached from a jet | would show as another S; sign: warmer from rest; size unknown | the 4000 days of T_s of the ring (every 10 days) and the total angular momentum: a jump between two levels? | supported if two 500-day means of the ring differ by more than 5 K after day 1000, or the momentum jumps between two plateaus. **Cannot be excluded by saved files**, since all runs start alike |
| C6 | **Transport of vapour** (ours semi-Lagrangian with a fixer) brings too little water to the pole | condensation and convection give 12 of the ring's 125 W/m2 | needed: 24 W/m2 more, i.e. three times the rain in the ring; the most the air can carry = the ring's rain scaled by saturation at a 9 K warmer ring | excluded *as the only cause* if that scaling gives less than 24 W/m2 more |

Not on the list because they were tested or bounded before: exchange with the ground and gustiness (R3, small), depth of stirring (wrong way), smoothing (not shown), sunlight at the pole (same formula), the optical depth formula (checked to 1.7e-4).
Time on the machine: minutes, one thread. Each test is read once. Tool: `tools/item1_search.py`, written after this list.

## 4. Added after the tests of section 3 were read (30 Dec 2026, 23:00): the printed constant, and one more test by hand

The tests of section 3 (results in section 5) said: not the pole, the whole night is too cold, and the paper's own night air does not give the paper's ground by the formulas we use. So I looked for the **published** paper.
All our cases rest on the *submitted* version (arXiv:1001.5117v1, January 2010). The *final* version (J. Adv. Model. Earth Syst. 2, Art. 13, "in final form 14 June 2010"; Caltech repository, record vhdgr-khw60) prints on p. 3, below eq. 2.4:
**p1 = 98 Pa, "to keep tau0 order one for conditions typical of Earth"**. The submitted version prints 980 Pa. **Our water vapour is ten times too transparent** (`tau_q` = g/p1: 0.0100, should be 0.100 per kg/m2).

**Test (one more, by hand, limits fixed before its numbers):** the grey formulas with 98 Pa instead of 980 Pa for the paper's air over the slow night (Fig. 9a), our water column of 5.4 kg/m2.
Paper: ground 250 K at the edge of the dark side (Fig. 1), outgoing longwave between 220 and 230 W/m2 (final version, Fig. 1, no line on the night side between the 230 line and the dark).
- **"98 Pa fits the paper's figures, 980 does not"** if 98 Pa gives a ground of 247 to 253 K *and* 980 Pa gives one outside that range (it gave 237.0 K, known).
- Else: "does not decide". The outgoing longwave is printed beside it, without a limit. Doubling and halving the water is printed as the error.
- As information, for our own T42 state of the fast case with temperatures held: the extra downward longwave for the planet, the night side and the ring. No size in kelvin at the pole is read from it: how winds and temperature answer needs a run.
