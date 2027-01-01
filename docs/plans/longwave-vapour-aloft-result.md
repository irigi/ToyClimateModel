# Published vapour data above 99 hPa: result of the paper test

1 January 2027, question 456, for the hand-over. Rule: `longwave-vapour-aloft-rule.md`, written first. One reading, nothing repaired.

**Word by the rule: not usable as read.** 36 of 49 numbers met, 13 missed, none unclear. In plain words: in very thin air the published data (Chaverot et al. 2022) make water vapour absorb far too strongly, even at the data's own points. So the coarse grid, which we feared most, is not the main fault.

**Where it is wrong.** Heat sent out by an even layer, against our own line by line (mean over four vapour amounts, 1e-6 to 1e-2 kg/kg; the range is that over temperature):

| pressure | too high by |
|---|---|
| 0.01 hPa | 90 to 240 % |
| 0.1 hPa | 93 to 151 % |
| 1 hPa | 34 to 57 % |
| 3 hPa | 9 to 28 % |
| 10 hPa | 1 to 10 % |
| 32 and 100 hPa | within 2 % |

From about 10 hPa down the data look good. That is an observation, not a pass: a use from there down would need its own rule.

**The missed rows** (limits: rms 10 %; largest error 1 share; heating half of P3's limits)

| row | found | limit |
|---|---|---|
| A at the nodes, rms / largest | 118 % / 16.9 shares | 10 % / 1 |
| B halfway in T | 103 % / 16.2 | same |
| B halfway in p | 107 % / 11.7 | same |
| B halfway in both | 94 % / 12.7 | same |
| C drier than 1e-6, rms | 42 % | 10 % |
| D warm-aloft columns, heating below sigma 0.05, rms, ground / edge | 2.81 / 2.82 K/day | 2.58 |
| the same, largest | 17.2 / 17.3 K/day | 5.4 |

**What it would do to stage B.** In the 10 bands where stage B has no vapour aloft:

| invented columns | missing today, W/m2 | error left with the data, W/m2 |
|---|---|---|
| hot wet | 4.8 | 0.03 |
| warm aloft | 0.39 | 0.18 |
| cold; very dry | 0.09; 0.00 | 0.00; 0.00 |

Outgoing heat would profit. All columns but the warm-aloft ones met every row. Heating in the top 5 % of the air fails where it is warm aloft. At which height was not saved, and a second reading isn't allowed.

**Very dry air (Hab 1's kind).** Using the driest point's absorption per molecule adds no visible error of its own: 42 % there, 75 % at 1e-6 itself. The six very dry columns met all rows, because so little vapour does little (largest heating error 0.18 K/day).

**How sure.** The vapour axis is by volume, not by mass as the paper says: absorption grows 10.000 times over each step tried. Our own side was checked after the reading, without the file, against a fine grid in 13 bins at 0.01 to 1 hPa: 1 to 2.5 % low on average, with an uncertainty of 1 to 1.6 %. That can't explain the misses; only the warm-aloft rms (2.81 against 2.58) is close. Both sides rest on HITRAN.
**The cause was not searched.** Guess: lines aloft are so narrow that 20 terms in a bin can't follow them.

**Not answered:** whether vapour's terms can be merged onto the published table's terms (still the biggest risk); the continuum aloft; vapour beside CO2, where its effect is smaller than here.

**Next step, if wanted** (a new line; needs the owner's word and a new rule)
1. Compute vapour above 99 hPa with our own lines: about 1 worker day, 5 to 20 machine hours [survey's estimate]. First check, on our own lines alone, how many terms a bin needs up there: about an hour [guess].
2. Merge it and read once on invented air: 1 to 2 worker days, under 3 machine hours [survey's estimate].

**Note on our earlier judge** (the line by line used for the side piece of 31 December). Its tables begin at 0.5 hPa and hold absorption constant above. For one warm layer it is 11 % too high at 0.2 hPa, and within 1 % from 0.5 to 50 hPa. The side piece's largest miss, **58.9 K/day, lies above 0.5 hPa and should not be quoted without this note.** Inside the judge's range the largest miss is 32.5 K/day against a limit of 10.8, so that verdict stands.
