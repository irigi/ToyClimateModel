# The planet round of January 2027: what was read

Rules, rows and limits: `planet-tests-january.md` and `planet-item-rules.md`. That page stays as it was before the first number (its rule 2), so the results stand here. Each run is read once, on the coordinator's word.

## Item 3, Hab 1 (judged): read once on 2 January 2027, 02:35

**Result by the rules: UNDECIDED at T21, because the run is not settled.** All five rows lie inside their limits with their whole error. By the gate's count "undecided" is not met.

Raw output: `out/planets_jan/i3_hab1/reading_2027-01-02.txt` (sha256 f4f940bd…323ba6a, not in git), command `tools/planet_round.py read 3` at commit ae8c45c. Checked before reading against `round.sha256` (freeze c6c210a): program 73f657c9…d521138b, case e40f69ad…14550593b, star spectrum b5b770b4…c07e1721278, all equal; `ready` passed. The reading tool was changed after the freeze in text lines and in the trace limit of items 4 and 6, and not since a number was seen; `thai_hab1.py` is the one of the freeze.

| row | this run | limit (P-2) | place | word | old information run, 29 December | the four THAI models |
|---|---|---|---|---|---|---|
| global T_s [K] | 248.9 ± 0.4 | 224.6 to 252.6 | inside, 3.7 from the warm edge | undecided (not settled) | 248.6 ± 0.4 | 231.6 to 245.6 |
| day-side T_s [K] | 267.0 ± 0.2 | 257.6 to 270.0 | inside, 3.0 from the warm edge | undecided (not settled) | 267.1 ± 0.1 | 260.7 to 266.9 |
| night-side T_s [K] | 230.8 ± 0.6 | 191.6 to 235.1 | inside, 4.3 from the warm edge | undecided (not settled) | 230.1 ± 0.6 | 202.4 to 224.2 |
| cloud cover | 0.579 ± 0.004 | 0.028 to 1.017 | inside (can't fail in practice) | undecided (not settled) | 0.528 ± 0.003 | 0.28 to 0.77 |
| planetary albedo | 0.240 ± 0.001 | 0.19 to 0.31 | inside | undecided (not settled) | 0.231 ± 0.001 | 0.22 to 0.28 |

The tool gives each row a place and the item one word; the word holds for every row. The last two columns are information. Against the models themselves our planet is 3.3 K warmer than the warmest in the global mean and 6.6 K on the night side; by day 0.1 K above it.

**Settled? No.**
- *Trend of T_s:* −0.091 ± 0.038 K/yr over the last ten "years"; the limit is 0.02. It still cools. (Old run −0.073 ± 0.051.)
- *Balance:* passes. Top flux less closure residual, with the heat of growing ice, snow on it and ice removed above the cap: −0.03 W/m², limit 0.3. Without the ice it would be −2.87: growing ice sets free 2.44, snow 0.32, the cap 0.08. The ice was 6.2 m thick on average at the start of the ten years and is 8.7 m at the end.
- *Why it did not stop earlier:* it has no such rule. Its length was fixed before the start at 7320 days, 20 pieces of 366 days; only item 5 ends by its own test. So using all 20 pieces says nothing by itself; the trend does.
- *What follows:* the rows are printed with "not settled" in front, no run of the round is prolonged (rule 5), and neither "met" nor "not met" may be said.

**Health.** Sound: largest closure error of a piece 0.013 W/m² (limit 0.5) and 1.1e-4 mm/day of water (limit 1e-3), no exception used. Missing water in the first 350 days −0.040 mm, of it −0.035 on day 1. Largest spectral Courant number 0.65 (limit 0.8).
**Repairs:** drying rain (2) and energy-keeping smoothing (3) on; smooth-sea roughness (1) off, because the protocol prints fixed roughness lengths. Smoothing 2.4 h, step 20 min, today's cloud constants.
**Read:** days 3660 to 7320, ten blocks of 366 days, 61 snapshots each.

**Not looked at:** winds, and every other run of the round.

**In plain words.** The planet's numbers all fall where the published models allow them. But it has not come to rest: after twenty years it still cools by about a tenth of a degree a year, while ice grows on its dark side. Our rule says that such a run can't be called passed or failed.

### Hab 1 prolonged, this one run only (written 2 January 2027, before the prolonged run was started)

**First reading after 20 years: UNDECIDED, not settled (trend −0.091 K/yr, limit 0.02). Plan rule 5 (no prolonging) was changed for this one run after the result had been seen, by the advisor; the owner is informed on 2 January.**

- **Why it is allowed** (the advisor): the rule is there so that no run is lengthened until a row happens to pass. Here no row is in doubt, and the cooling moves the planet away from the near limits. Only the settling is missing. No criterion and no default changes.
- **Length, fixed now:** 30 more pieces of 366 days, in one go from the end of piece 20, to day 18300. **Years read:** the last ten, days 14640 to 18300.
- **Same** program, case, rows, limits and settling rule. The numbers after 20 years stay in the table, beside the later ones.
- **If it is still not settled, "undecided" stands.** There is no second prolonging.
- **For Hab 1 only.** For every other run of the round rule 5 stands; an unsettled one is a question of its own, this is no precedent.
- It runs beside the queue in a folder of its own, `out/planets_jan_hab1_long` (`tools/hab1_long.sh`, `tools/hab1_long.py`); the 20 finished pieces and the frozen files stay untouched. Nothing of the new years is read before the coordinator's word, the line `hab1 long: open` in the same file as before.

## Item 3, Ben 1 (judged): read once on 2 January 2027

**Result by the rules: UNDECIDED at T21, because the run is not settled.** T_s lies outside its limits, the other two rows inside with their whole error. By the gate's count "undecided" is not met.

Raw output: `out/planets_jan/i3_ben1/reading_2027-01-02.txt` (sha256 643b4cb1…731a4df8c5, not in git), command `tools/planet_round.py read 3`, commit 16c9278. Case d0e42247…391feb950 and program equal to the freeze; the reading tool is the one that read Hab 1. The command prints both runs of item 3, so Hab 1's first 20 years were printed a second time; they are the same numbers.

| row | this run | limit (P-2) | place | word | old information run |
|---|---|---|---|---|---|
| global T_s [K] | 228.1 ± 0.2 | 209.5 to 223.5 | **outside, 4.6 above the warm edge** | undecided (not settled) | 228.3 |
| albedo | 0.266 ± 0.000 | 0.255 to 0.315 | inside, 0.011 from the lower edge | undecided (not settled) | 0.2635 |
| outgoing longwave [W/m²] | 165.2 ± 0.3 | 158 to 166 | inside, 0.8 from the upper edge | undecided (not settled) | 166.2 (outside) |

- **Settled? No.** Trend −0.036 ± 0.054 K/yr, limit 0.02. The decided rule takes the trend without its error. *Added the same day:* the trend comes from year 2 alone, which still shows the warm start. Yearly means of years 2 to 11: 228.72, 228.04, 227.99, 228.01, 227.97, 228.06, 228.04, 227.91, 228.05, 228.07 K; over years 3 to 11 the trend is +0.003 K/yr. So the planet is at rest. The balance passes: −0.14 W/m², limit 0.3.
- **The old run** had a blackbody star of 2600 K, this one the protocol's BT-Settl star. The longwave row moved from outside to inside, by 1.0 W/m²; about 0.5 was estimated beforehand.
- **Health.** Sound: largest closure error 0.060 W/m² (limit 0.5), no water. Largest spectral Courant number 0.52 (limit 0.8).
- **Read:** days 366 to 4026, ten blocks of 366 days.
- It went to the advisor as a question of its own (462); the answer is in the next section.

**In plain words.** The dry planet is about 5 degrees warmer than the warmest value allowed. It has come to rest, but the first of the ten years read still carries the warm start, and that alone breaks the rule for "at rest". So the word is "undecided" for now. *(Corrected the same day: an earlier text spoke of slow cooling; there is none after year 2.)*

### Ben 1, one more year (written 2 January 2027, before the year was run)

**First reading UNDECIDED (trend from year 2 alone). Plan rule 5 was changed for this run after the result had been seen, by the advisor; the owner is informed on 2 January.**

- **One more piece of 366 days,** the twelfth, to day 4392. **Years 3 to 12 (days 732 to 4392) are read once;** same program, case, rows, limits and settling rule.
- **Expected verdict, named before the year is run: NOT MET, for the temperature.**
- **Why it is allowed** (the advisor, question 462): the change can only go against us. The planet is at rest and 4.6 K outside; "undecided" would hide a miss.
- **Once.** If years 3 to 12 are not settled either, "undecided" stands.
- It runs in a folder of its own, `out/planets_jan_ben1_y12`, when threads are free; the 11 finished pieces stay untouched. It is read on the coordinator's word, the line `ben1 year 12: open`.

## Item 6 at 1200 W/m² (information, no verdict): read once on 2 January 2027

Raw output: `out/planets_jan/i6_s1200/reading_2027-01-02.txt` (not in git), command `tools/planet_round.py read 6`, commit 16c9278. Cases a8fcf253…ae5ae0dda8 (no CO₂) and 89531b46…2f326daca5 (355 ppm), both equal to the freeze. No limit applies to a single run; the item's rule needs 1600 and 2000 W/m², which have not run.

**Both runs are not settled,** and the tool's words stand in front of every number below: "NOT SETTLED", "DAY 1 EXCUSED" (the water gap of a fresh start, 433 and 436), and for the run without CO₂ also "LONGWAVE FAULT" (394).

| | no CO₂ | 355 ppm CO₂ | 355 ppm less none | paper: none; 355 ppm; step |
|---|---|---|---|---|
| albedo, reflected / incoming (row A) | 0.369 ± 0.001 | 0.403 ± 0.001 | +0.034 ± 0.001 | 0.45; 0.45; 0.00 |
| day-side cloud cover (row B) | 0.868 ± 0.005 | 0.806 ± 0.007 | −0.061 ± 0.008 | not given |
| global T_s [K] | 240.8 ± 0.5 | 246.3 ± 0.6 | +5.5 ± 0.8 | 230; 237.5; +7.5 |
| day-side cloud warming [W/m²] | 32.1 ± 0.4 | 40.9 ± 0.4 | – | about 47; not given |
| ice cover, day side | 0.523 ± 0.004 | 0.432 ± 0.005 | – | not given |
| trend of T_s [K/yr], limit 0.02 | −0.117 | −0.119 | | |
| balance [W/m²], limit 0.3 | −0.004 | −0.059 | | |
| largest closure error [W/m²; mm/day] | 0.014; 5.6e-5 | 0.010; 4.6e-5 | | |
| water missing in the first 350 days [mm] | +0.584 (excused) | +0.589 (excused) | | |
| largest spectral Courant number | 0.23 | 0.20 | | |

- **Old value: none.** The old run at 1200 W/m² was stopped in its seventh year and never read for these rows; with 355 ppm there was none.
- **Read:** the last 10 of 20 years of 360 days each.

**In plain words.** With CO₂ the planet is 5.5 degrees warmer than without, in the paper 7.5. Our planet is about 10 degrees warmer and reflects less light than the paper's. Both runs still cool by a tenth of a degree a year, so these are not final numbers.
