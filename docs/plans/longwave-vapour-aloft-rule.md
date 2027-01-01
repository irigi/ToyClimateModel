# Paper test of published vapour data above 99 hPa: the rule, written before any comparison

1 January 2027. Question 456: one day on paper, for the hand-over only; nothing is built before 20 January. LOCAL branch, nothing pushed, the data file never committed.
**In plain words.** The published heat-radiation table lacks most vapour above 99 hPa. Other published data have it, but at few pressures and temperatures. Here we ask whether they are fine enough to fill the gap, by comparing them once with our own line by line. We write down first what counts as good.

**The main risk is the pressure grid: one point per factor of ten.** Halfway between two points lines are 3 times wider or narrower than at either. Second: 60 K between temperatures.

## 1. The data
Chaverot et al. 2022 (A&A 658, A40; doi:10.1051/0004-6361/202142286), file doi:10.5281/zenodo.5359158, 394 MB. Licence in the record: CC BY 4.0, open, no account, no terms. Checksum as given there.
Read so far: names, axes, units. **No absorption value was looked at.**
| | paper, record | file |
|---|---|---|
| pressure | 0.1 Pa to 1e7 Pa, one per decade | same, 9 points |
| temperature | 50 to 710 K in 60 K steps, and 5000 K | same, 13 points |
| vapour | 1e-6 to 1, one per decade, "mass mixing ratio" | same 7 points, axis named only `x` |
| terms in a bin | 21 (paper) | **20** |
| bins | R = 300, 0.1 to 30 000 cm-1 | 3784; used here: whole bins from 10 to 3000 cm-1 |
| lines | HITRAN 2016 with isotopes; cut at 25 cm-1, the value there taken off; no continuum | not written in the file |
| accuracy | "similar results to an exact calculation"; 3 W/m2 between two ways of reading; nothing on cold dry air or heating aloft | - |

**What `x` means is settled first, from the file alone** (`meaning`): at 0.1 Pa mean absorption follows the number of vapour molecules. From 0.1 to 1 it grows 10 times if `x` is by volume, 6.8 times if by mass. Neither within 3 %: stop and report.

## 2. Like against like
- **Ours:** HITRAN lines fetched on 24 December 2026 (edition not noted in our record), Voigt shape, cut at 25 cm-1 with the value there taken off, isotopes 1 to 4, air as the partner gas as in the paper. Vapour lines only on both sides: **no continuum, no CO2, no ozone.**
- **HITRAN 2016 against today's:** strengths and widths differ line by line, usually by a few percent [from memory, not checked]. That shows **at the nodes**, where nothing is read in between. So: nodes = data and version; between nodes less nodes = the coarse grid.
- **Our side is made anew.** The judge used so far begins at 0.5 hPa (held constant above) and has steps wider than the lines up there. Now: 600 wavenumbers in each of the file's bins, half near line centres, computed directly at each layer's own state.
  Two halves of the samples give the noise; tried on our lines alone: mostly below 1 %. A row whose noise exceeds a quarter of its limit "cannot be judged".

**One way of reading, fixed:** ln k straight in ln p, in T and in ln(vapour), term by term (the paper's own way, A.2.4). One slant, 1.66, on both sides.
**Drier than the driest node:** absorption *per molecule of vapour* as at the driest node. Widening by vapour itself changes the width there by some millionths only, so hardly any error is expected.

## 3. What is compared
**States, 432:** an even layer holding all the air above p, and the heat it sends out.
- p: nodes 0.01, 0.1, 1, 10, 100 hPa; halfway 0.032, 0.32, 3.2, 32 hPa.
- T: nodes 170, 230, 290 K; halfway 200, 260, 320 K; ends 160 and 330 K (counted as between).
- vapour, kg/kg: 5e-8, 3e-7, 1e-6, 3.2e-5, 3.2e-3, 1e-2.
- **"Nodes" in row A speaks of p and T only.** Two of the six vapour amounts, 3.2e-5 and 3.2e-3, lie halfway between the file's vapour nodes and are still counted there. It does little: absorption follows the amount of vapour almost exactly there, which a straight line in the logarithms reproduces; only the widening of lines by vapour itself departs from it, by about 1 % of the width at 3.2e-3 [estimated].

**Columns, 24:** upper air of the side piece's invented draw (seed 20270103), the layers above 99 hPa: 6 each hot wet (W), warm aloft (H), cold (K), and 6 cold ones with 5e-8 to 5e-7 kg/kg (D, as dry as Hab 1 aloft). Below 99 hPa stands a black surface, once as warm as the ground, once as the lowest layer used.
No saved run, no practice column, no sealed column.

| row | measure | limit | reason |
|---|---|---|---|
| **A** nodes | heat sent out, relative error, rms | 10 % | half of the 20 % used in C1 and the side piece; the other half is left for the merging |
| | largest error | 20 %, or 0.5 K/day for the air above p if that is more | C1's rule for the carried vapour |
| **B** between: in T, in p, in both | the same two, each kind by itself | same | same |
| **C** drier than 1e-6 | relative error, rms | 10 % | same |
| **D** columns, each group | effect on outgoing heat (surface as warm as the ground), rms | half of P3's limit for the like group; and 20 % of the effect | P3: `adiabat`, `i4`, `cool`, `hab1`. Half, because CO2, lower air and merging need the rest |
| | heating below sigma 0.05 and at 0.05 to 0.2, rms and largest, both surfaces | half of P3's limits | same |

49 numbers. **Named only:** errors by pressure and temperature; the same in the 10 bands where stage B has no vapour aloft; the judge used so far against the new samples at 0.2 to 50 hPa.

**Question 2, as far as it goes:** in those 10 bands the effect itself is what stage B lacks today; the error with the file is what would be left. Both are printed per group.
*Not answered by it:* vapour alone is stronger than beside CO2, so both are upper ends in CO2's bands. The continuum aloft isn't there. **Whether vapour's terms fit onto the table's terms (the merging) is not tested.**

## 4. Words for the outcome
| | word | meaning |
|---|---|---|
| all met | **fine enough** | the merging may be tried next. Not: it will work |
| A missed | **not usable as read** | wrong at its own points: data, version or meaning; cause not searched here |
| A met, B missed | **too coarse** | compute that region with our own lines instead |
| only C missed | **fine, but not for very dry air** | |
| D missed, A and B met | **fine point by point, not for heating and fluxes** | |
| anything else | **open** | some row needed for a word above can't be judged |

Every missed row is named, whatever the word. **One reading, no repair, no second way of reading;** the program refuses from the moment the first absorption value was read, and keeps what it had if it breaks off. Exception, named if used: a slip by an exact power of ten in units.

## 5. Known beforehand
- The side piece's largest miss, 58.9 K/day, lay above 0.5 hPa, **where our old judge held its absorption constant.** Between 0.5 and 1 hPa, inside its range, the largest was 32.5 (limit 10.8), so that miss stands; but the steps were coarse there too. The named comparison shows how much.
- Reading ln k at fixed order over a factor of ten in pressure: errors of 10 to 30 % halfway are possible [guess]. My guess for "fine enough": one in three.

**Time:** about 15 minutes of one thread [estimated from 1.1 s per state], nice 10, reader lock for each state. Program `tools/chaverot_aloft.py`, tried on made-up data only.
