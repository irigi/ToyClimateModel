# Longwave below 348 ppm CO2: design and pass rule (question 390)
29 Dec 2026, branch `lw-low-co2`. Design and rule written before any number of the repaired form was read; **the rule is frozen** as decided in questions 391 to 393 (section 5). No default changed. The fault: `docs/plans/hot-top-without-co2.md` (branch `planet-item-rules`).
*Not blind in one respect:* the diagnosis read a test with the CO2 term switched off (the opacity of 360 ppm) at 0 ppm. It isn't the form below, but close to it for moist air high up.

**Result, 29 Dec 2026: the repair FAILS its rule (section 7). It stays off; the runs of section 6 are not started.**

## 1. What the term means
Opacity of a band per unit of p/p0 (`semigray.rs`, `layer_optics`; fit of `tools/calibrate_radiation.py` to RRTMG, 17 Nov 2026, columns from 100 ppm up, `docs/radiation/calibration.md`; form after Geen et al. 2016):

    strong = P (7.835 + 30.93 ln(1 + 19262 q)) + 3.836 F        P = (p / 1 bar)^0.453
    window = P 346.4 q + 0.0659 F + 2047 q^2 p / 1 bar
    F = L + 0.224 L^2,  L = ln(CO2 / 360 ppm);  below 100 ppm its tangent

- **ln(1 + c q) is the vapour.** It is 0 in dry air.
- **7.835 P is all that dry air has at 360 ppm.** The fit had CO2, CH4, N2O and O2 in it and gave them this one number. We take all of it as **the CO2 part at 360 ppm**, and 3.836 F as its change with the amount:

      D(CO2, p) = 7.835 P + 3.836 F

  *What that costs:* a planet with CH4 but no CO2 loses that little opacity too. The scheme has no input for CH4, today either.
- **The fault:** F has no lower end. D becomes negative and is paid for with the vapour's opacity: at 50 hPa from about 195 ppm down, at 1 bar from about 7 ppm down; -43 to -45 at 0 ppm.

## 2. The repair: a law, not a number
Take a well-mixed gas in a band, its effective optical depth being minus the logarithm of the mean transmission. **It is concave in the amount and zero without the gas** (minus the logarithm of a mean of exponentials exp(-k u); Hoelder's inequality; no approximation). A concave function through zero lies above its chord. So for every amount below a known one, c < c0:

      D(c) >= D(c0) c / c0

In words: with half the gas at least half its opacity is left. Below c0 the form becomes

      D_new(c, p) = max( D(c, p), D(c0, p) c / c0 )       where D(c0, p) > 0
      D_new(c, p) = max( D(c, p), D(c0, p) )              where D(c0, p) <= 0

- **c0 = 348 ppm** is the ruled border (390, point 1: the lowest amount of our Earth cases), not a fitted number. **No constant is fitted, on these planets or anywhere.**
- The second line is for the window band (D = 0.0659 F, -0.002 at 348 ppm) and for the strong band above 0.12 hPa. It keeps D from rising as CO2 falls. What it still takes from the vapour is that 0.002.
- The vapour's own part is never touched. The weak band has no CO2 term.
- **Code:** what D_new adds to today's D is added to today's sum, so nothing is added from 348 ppm up and the old arithmetic stays bit for bit. Key `[radiation] lw_low_co2 = "chord"`, absent = today's form.

**Where it first acts:** just below 348 ppm at all heights above 216 hPa; at 300 hPa from 174, at 500 hPa from 37, at 700 hPa from 18, at 1 bar from 8 ppm down (in the strong band; in the window band everywhere just below 348). **Never at 348 ppm or above.**

| D today / repaired, by arithmetic | 280 ppm | 180 | 100 | 50 | 10 | 0 |
|---|---|---|---|---|---|---|
| 10 hPa (0.84 at 348) | 0.1 / 0.7 | -1.3 / 0.4 | -2.5 / 0.2 | -3.7 / 0.1 | -6.3 / 0.02 | -44 / 0 |
| 50 hPa (1.89) | 1.1 / 1.5 | -0.2 / 1.0 | -1.5 / 0.5 | -2.6 / 0.3 | -5.3 / 0.05 | -43 / 0 |
| 200 hPa (3.65) | 2.9 / 2.9 | 1.5 / 1.9 | 0.3 / 1.1 | -0.9 / 0.5 | -3.5 / 0.1 | -41 / 0 |
| 1 bar (7.71) | 6.9 / 6.9 | 5.6 / 5.6 | 4.3 / 4.3 | 3.2 / 3.2 | 0.6 / 0.6 | -37 / 0 |

**Kinks:** the slope against ln(CO2) changes at 348 ppm by at most 3.8 (at the very top; 1.9 at 50 hPa). Today's cut at zero has the same size, 3.836 times the slope of F. So no kink is larger than today's.
**Seen on the way, not repaired:** today's fit breaks the same law *above* 348 ppm too. High up its CO2 part grows faster than in proportion to CO2 (above about 180 hPa at 400 ppm). The border forbids touching that.
**Considered and dropped:** cutting D at zero (no CO2 opacity left at 10 hPa from about 275 ppm down, where real CO2 still absorbs); a join where D and its slope fit smoothly (would act above 348 ppm).

## 3. Columns and limits
Tool `tools/lw_low_co2.py`. Clear sky, vapour and CO2 only, on both sides. RRTMG through climlab, vapour and CO2 mass scaled to each planet's gravity.

| group | columns |
|---|---|
| dry | 6 adiabats at 1 % humidity, 230 / 260 / 290 K, 0.3 and 1 bar |
| adiabat | 12 at 75 %, 230 to 310 K, 0.3 and 1 bar |
| earth | 24 of the gate Earth's last saved day, all latitudes |
| hab1 | 32 of Hab 1 (cold, dry aloft) |
| i4, i6 | 32 each of items 4 and 6, hot aloft, from runs with the fault |
| cool | the i6 columns with RRTMG's own balance above sigma 0.2 |

Rows per group: outgoing longwave, down at the ground (W/m2), heating in sigma < 0.05, 0.05-0.2, 0.2-0.5, > 0.5 (K/day); each rms **and** largest error. Amounts 0, 10, 50, 100, 180, 280 and 348 ppm: 42 rows x 7 amounts.
**Limit of a row:** the largest value today's form has in it at 348, 400, 560 and 800 ppm in the same columns. Frozen in `docs/plans/longwave-low-co2-limits.json`.

**Today's form, scored first** (`longwave-low-co2-today.txt`), rows above the limit of 42:

| 0 ppm | 10 | 50 | 100 | 180 | 280 | 348 |
|---|---|---|---|---|---|---|
| 36 | 28 | 22 | 19 | 19 | 16 | 0 |

Outgoing longwave rms at 0 ppm, today / limit: dry 10.6 / 9.1, adiabat 10.6 / 5.5, earth 7.2 / 6.6, hab1 11.7 / 7.2, **i4 42.8 / 2.8, i6 33.5 / 16.7**, cool 16.0 / 6.8 W/m2.

**These limits are wide in hot air.** Today's form cools hot moist air too strongly already at 400 ppm (sigma 0.053, i4: 21.0 against RRTMG's 16.1 K/day). So a pass there says "no worse than at 400 ppm", not "right".

## 4. The reference itself, line by line
`lbl_ref.py` of branch `lw-dry-repair` (66db216, unchanged, its tables only read), mean columns, same edges as RRTMG:

| | cooling at sigma 0.053, line by line / RRTMG | outgoing | down |
|---|---|---|---|
| i4, 0 ppm | 10.6 / 9.7 K/day | 323.4 / 322.0 | 261.0 / 263.8 |
| i6, 0 ppm | 7.5 / 7.0 | 249.3 / 248.9 | 133.6 / 132.7 |
| i4, 348 ppm | 17.6 / 15.9 | 344.7 / 341.2 | 271.2 / 273.0 |
| i6, 348 ppm | 12.8 / 11.8 | 286.6 / 285.2 | 156.3 / 155.3 |
| i6 cooled, 0 ppm | 0.87 / 0.81 | 196.5 / 194.8 | 133.2 / 132.2 |

At 0 ppm they differ by 1.0 (i4) and 0.5 K/day (i6); the limits there are 3.5 and 2.8. **So RRTMG is the judge.** Line by line cools a little more, so RRTMG doesn't flatter a strongly cooling form.

## 5. The pass rule
1. **348 ppm and above, bit for bit.** All columns at 348, 400, 560 and 800 ppm, key on and off, program before and after; and short 3-D runs, every output file: today's Earth, one case each of items 2 and 9, Hab 1.
2. **Below, by test:** D_new continuous; no band's opacity rises as CO2 falls, at any height, 0 to 348 ppm in fine steps; the vapour's part is untouched.
3. **Outgoing longwave does not rise with CO2** in the 42 dry, adiabat and earth columns, in any step from 0 to 348 ppm (392). Printed for the other groups: where the air aloft is warmer than below, more CO2 radiates more, and RRTMG rises too (all i4 and i6 columns, 16 of 32 cool, 4 of 32 hab1; none of the 42).
4. **Rows** (391), each amount below 348 ppm, 42 rows, two numbers per row (rms and largest):
   - *way 1:* both numbers within the limit;
   - *way 2, only from 10 ppm up:* a number above its limit where **today's form is above it too**, and no worse than today's (0.05 W/m2 or 0.01 K/day of rounding allowed). At **0 ppm only the limit counts**;
   - the number of rows above the limit **falls at every amount below 280 ppm and does not rise at 280**: below 36, 28, 22, 19, 19 at 0, 10, 50, 100, 180 ppm; at most 16 at 280;
   - rows passed by way 2 are **known faults, by name, not "passed"**.
5. No row is dropped or moved, no constant tried. Scored once. If it fails, it is reported; no second form without a word.

**The final word is never a bare "passed"**, but: "repaired at zero CO2; between 10 and 280 ppm improved, with N rows still outside the limit", N for each amount.

**Said openly:**
- **The rule was loosened here** (391, 392) after today's form was read and before the repaired one. The first wording (390) asked for every row within its limit and for falling outgoing longwave in every column. The first can hardly be met by a form that leaves 348 ppm alone, because today's form is above its limit in 16 rows at 280 ppm already; the second is false in RRTMG.
- **My reading of point 3, written before the score:** today's form rises in earth columns at 180 to 280 ppm (1 column, 0.13 W/m2) and 280 to 348 (6 columns, up to 0.49). The answer to 392 asks to name it if the repaired form still does it there. So a rise in the same column and step, no larger than today's (0.05 W/m2), is **named as a known fault**; any new or larger rise **fails** the point. Above 348 ppm (up to 4 columns per step, up to 1.08) nothing changes by order, so those rises are a known fault of today's form whatever the repair does.
- 348 ppm sits on the border exactly. The repair acts from the first ppm below it; at 340 ppm the change at 50 hPa is 0.04 of 1.8.
- **Items 2 and 9 use the gray scheme**, which has no CO2 term and does not know the key. Their proof is old program against new; key on and off is shown on Earth and Hab 1.

## 6. The two runs afterwards (step C), rows fixed now
- **Item 6, 1200 W/m2, 150 days** from the saved day 1800, key on. *Row:* the global-mean temperature at sigma 0.053, mean of days 120 to 150, lies within **17 K** of the balance RRTMG gives in the one-column calculation with the run's own mean vapour and lower air (`hot_top_columns.py --equilibrium`). **Where 17 comes from:** today's form against RRTMG at 400 ppm in the same calculation (199 against 182 K). With the vapour of day 1800 that balance is 185 K at 0 ppm. Printed beside it: the drift over the last 30 days. If it still moves by more than 5 K in 30 days, the row reads "not settled", not "failed". **Printed beside the 17 K (393):** the distance itself, and what today's form has in the same run (saved year 5 and its own one-column balance). *Not blind:* the diagnosis had 199 K for the form without CO2 term.
- **3000 K planet, 1200 s, from day 0 to day 300**, key on. *Holds:* finite to day 300 and, by `semi_implicit_stability.py`, no column above 1.01 on days 150 and 300: item 4 keeps 1200 s. *Breaks off, or columns above 1.01:* 600 s.
- Neither run is a judgement of item 4 or 6.

## 7. Result: not met
Program 4c60fee (sha256 383bdf70...), scored once; all numbers in `longwave-low-co2-chord.txt`.

| rows above the limit, of 42 | 0 ppm | 10 | 50 | 100 | 180 | 280 |
|---|---|---|---|---|---|---|
| today | 36 | 28 | 22 | 19 | 19 | 16 |
| repaired | 30 | 21 | 17 | 16 | 17 | 16 |
| of these worse than today's (at 0 ppm: every one counts) | **30** | **16** | **14** | **13** | **12** | **9** |

- **Point 4 fails in 94 rows.** The count of rows falls as asked, but outgoing longwave and longwave at the ground get worse in moist air at every amount: Earth columns, outgoing, rms at 0 ppm **27.1 W/m2 (today 7.2, limit 6.6)**, at 280 ppm 6.63 (6.37).
- **The layer that started all this is not cured, it errs the other way:** cooling at sigma 0.053, 0 ppm: item 4 columns 19.1 K/day (today 2.0, RRTMG 9.7), item 6 columns 14.2 (today 1.4, RRTMG 7.0).
- *Better:* outgoing longwave of the hot columns (i4 42.8 to 17.3, i6 33.5 to 22.7, limits 2.8 and 16.7) and most heating rows.
- **Met:** point 1 (bit for bit from 348 ppm: 170 columns at four amounts; Earth 498 files, Hab 1 323, items 2 and 9 292 and 282); point 2 (tests `chord_below_348_ppm`, `chord_term_at_all_heights`); point 3 (one rise left, earth column 23, 280 to 348 ppm, 0.016 W/m2, today 0.493: known fault).

**Why** [measured; the reading of it is an inference]. Mean change when CO2 goes from 0 to 348 ppm, W/m2:

| | outgoing: RRTMG | today | repaired | at the ground: RRTMG | today | repaired |
|---|---|---|---|---|---|---|
| dry | -21.7 | -30.6 | -16.2 | 37.7 | 66.9 | 16.0 |
| adiabat | -17.6 | -29.4 | -2.4 | 14.0 | 17.4 | 0.4 |
| earth | -24.1 | -33.1 | -4.3 | 20.8 | 15.7 | 0.0 |
| hab1 | -17.6 | -25.9 | -10.8 | 22.2 | 16.1 | -0.5 |

With the vapour left whole, CO2 hardly matters any more in moist air. The scheme puts CO2 and vapour into the same gray bands, so vapour covers CO2 at every wavelength. In nature CO2 absorbs around 15 um, where vapour is weak, and without CO2 that part of the spectrum opens. So the vapour's coefficients, fitted with CO2 present, hold opacity that belongs to CO2's wavelengths, and **today's negative term stands in for the opening of that gap**: roughly right for Earth-like columns, far off for hot air aloft. The law of section 2 is right for one gas; the split of the fit into "vapour" and "CO2" isn't.

**What follows:** no cap on this term can cure it. It needs CO2 in wavelengths of its own (the scheme has an optional CO2 band, `lw_co2_band`, off; not tried here), which would touch 348 ppm and above or need a fit. That is a new design and a new decision.

## 8. INFORMATION reading of the few-band longwave (question 395), written before the scores
Questions 394 and 395, 29 Dec 2026: the fault of today's form is left as a known fault, no further form. One reading follows, **as information: no verdict, no attempt, nothing changed.** Tool `tools/lw_low_co2_few_band.py`.

**What is read, each form once:**
- **the 54 terms as they stand** (`lw_strengths_full54.json`; the program's own `lw_form = "few_band"` beside it as a check that both are the same form; program of the information year, a673e03). *They are not on main:* PR #184 is open; they are taken from branch `longwave-ozone` (d515db3);
- **B1 as frozen, 75 terms** (`lw_strengths_fullB1.json`, commit 7457dc3).
- The files are checked by sha256, read only, and stay on this machine. Air of vapour, CO2 and nitrogen; no methane, nitrous oxide, ozone.
- The same 170 columns, 42 rows, limits and seven amounts as section 3, and the layer at sigma 0.053. No other column; `unseen` stays closed.

**Known before:** the form's own tests run at 0 ppm, so it can take a planet without CO2 by construction (CO2 is a factor of its own strength, never a negative term). It was made from line-by-line data and compared with RRTMG on other columns at 0, 100, 400 and 1600 ppm. Its tables end at 320 K: 102 layers of the i4 and 144 of the i6 columns are hotter and take the edge value.

**What each outcome means** (the borders are mine). Each form is read by itself; if the two differ, both are said. Only rows above the limit **at 0 ppm and not at 348 ppm** speak about CO2: this form, unlike today's, can be above a limit at 348 ppm too, and such a row is another fault.

| rows above the limit at 0 ppm and not at 348 | it says |
|---|---|
| 4 or fewer, and cooling at sigma 0.053 within the row limits of RRTMG (3.5 K/day i4, 2.8 i6) | CO2 in wavelengths of its own is enough at zero CO2; a table of our own built that way has no such fault |
| 4 or fewer, but the cooling at sigma 0.053 outside | the rows hold, the hot layer doesn't: not enough for planets like items 4 and 6; line by line decides whether the form or RRTMG is off there |
| 5 to 29 | better than the failed repair, not clean; the rows are named |
| 30 or more | **it fails at zero CO2 too**; an own table needs more than CO2 in terms of its own |

The number of all rows above the limit is given at every amount as well, beside today's form and the failed repair. The limits come from today's form, so they are wide in hot air (section 3): few rows above them doesn't mean "right".

*A first call broke off before any score was shown or saved:* the program named in the tool (built from 560a695) doesn't know `lw_form`. Only the program was exchanged.

### Result (information, no verdict; read once, 29 Dec 2026)
**These 170 columns have now been read once more**, by two forms; they are no longer fresh for a later judgement of either.

| rows above the limit, of 42 | 0 ppm | 10 | 50 | 100 | 180 | 280 | 348 |
|---|---|---|---|---|---|---|---|
| today | 36 | 28 | 22 | 19 | 19 | 16 | 0 (by construction) |
| failed repair | 30 | 21 | 17 | 16 | 17 | 16 | 0 (by construction) |
| **54 terms** | **13** | 13 | 15 | 14 | 15 | 16 | **17** |
| **B1, 75 terms** | **13** | 13 | 14 | 14 | 15 | 16 | **17** |

| cooling at sigma 0.053, K/day | today | failed repair | 54 terms | B1 | RRTMG | line by line |
|---|---|---|---|---|---|---|
| i4, 0 ppm | 2.0 | 19.1 | **8.85** | **8.85** | 9.74 | 10.6 |
| i6, 0 ppm | 1.4 | 14.2 | **6.55** | **6.55** | 7.02 | 7.5 |
| i4, 348 ppm | 20.6 | 20.6 | 16.20 | 16.17 | 15.95 | 17.6 |
| i6, 348 ppm | 15.6 | 15.6 | 12.25 | 12.22 | 11.85 | 12.8 |

- **Zero CO2 is no special case for either form.** Of the 13 rows above the limit at 0 ppm, 12 are above it at 348 ppm too; only one speaks about CO2 (dry, heating sigma 0.2 to 0.5, largest 0.86 against 0.72 K/day). By the table above: first line, **CO2 in wavelengths of its own is enough at zero CO2.** From 0 to 348 ppm outgoing longwave of the Earth columns falls by 25.1 (54 terms) and 25.0 W/m2 (B1); RRTMG 24.1, today 33.1, failed repair 4.3.
- **Both forms are not clean in general:** 17 of 42 rows are above the limit at 348 ppm, where today's form has none by construction. Largest: outgoing longwave of the moist adiabats (9.9 W/m2 rms, limit 5.5; at 310 K at worst 28 against 11.4) and of the i4 columns (7.0 against 2.8), heat at the ground of Earth columns (6.5 and 6.3 against 5.7). These are very moist or hot; cause not looked for. Part may be the reference: line by line lies 3.5 W/m2 above RRTMG in the i4 mean column (section 4).
- *Better than today at 348 ppm:* the rms of all 14 heating rows above sigma 0.2 (Earth columns, top layers, 0.28 against 1.54 K/day); in two of them the largest single error is worse.
- B1's extra terms change nothing here.
- **The program's own 54 terms are the same form:** largest difference of a net flux 0.0065 W/m2.
- *Limits:* clear sky, one gas besides vapour, no 3-D run; hot layers above 320 K use the table's edge.

The full score stays on this machine (`out/lowco2/few_band.txt`).
