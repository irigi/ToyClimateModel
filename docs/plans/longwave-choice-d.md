# Choice D: the published method with few terms. Cost, promise, gaps

**From the papers and the published files alone, 28 December 2026. Nothing designed, nothing computed with our columns, no model run.**
H = Hogan & Matricardi 2022, doi:10.1029/2022MS003033 (journal page); K = the same authors 2020, doi:10.5194/gmd-13-6501-2020 (the data set behind it). *Estimate* and *guess* are mine.

**The question for the owner: tune now, or wait for this?** A new longwave after the tuning means tuning twice: 5 to 7 days and 20 to 40 machine hours more (`owner-decision-tuning.md`, on the coordinator's branch).
**Decided on 28 December 2026 (question 385, advisor in the owner's place): the half-day reading is not done now.** Way 1 ends at 1.1 bar, 32 g/kg and 2240 ppm, against the owner's one general model, so its reading would decide nothing. Way 2 is put to the owner as a project of its own; the advice is to tune first. The worker's proposal, as written before:

**Proposal: don't wait for the whole of it. Spend half a day first.** A finished table with 32 terms is published and free. Read it once on our seen columns, by rows fixed beforehand. If it misses, tune now, without regret. If it meets them, the owner decides about three more worker days (way 1). Way 2 is too long and too uncertain to wait for.

## What the papers show
The method sorts the whole infrared spectrum by strength of absorption instead of cutting it into intervals first, and then **adjusts the table's numbers until 300 training columns agree with line by line** (H p. 6-12).

| terms, 50 independent Earth columns, clear sky | 16 | 32 | 64 |
|---|---|---|---|
| heating, ground to 4 hPa, rms, K/day | 0.15 (H p. 12) | 0.11 (H p. 12) | about 0.11 * |
| heating, 4 to 0.02 hPa, rms, K/day | about 0.35 * | 0.17 (H p. 13) | about 0.15 * |
| outgoing at the top, rms (mean error), W/m² | about 0.7 (-0.5) * | 0.44 (-0.32) (H p. 13) | about 0.3 (-0.15) * |
| **down at the ground, rms (mean error), W/m²** | about 2.0 (+0.3) * | **1.38 (+0.26)** (H p. 13) | **about 1.4** (+0.2) * |

\* read by eye from Fig. 9, H p. 17 (18 mixtures of gases; the others: today's gases). For comparison, RRTMG with 140 terms: 0.1 K/day, mean errors around 0.4 W/m², on the sister set of 50 columns (K p. 6515).
- **More than about 32 terms gains little;** the authors call it the limit of the method (H p. 14).
- **The weak spot is ours too:** heat sent to the ground. Single columns are wrong by 3 to 4 W/m² (Fig. 5f), and on columns not trained on the error is three to four times that on training columns (Fig. 9b). Our rows E2 are exactly there, so passing is not assured.
- CO2 from 180 to 2240 ppm: forcing well captured (H p. 12-14). Clouds: at most 0.7 W/m² error with 32 terms (H p. 20). Ozone is a gas like the others, from the start.
- **Speed:** no timings in the paper, only that cost grows with the number of terms (H p. 1). *Estimate* from our 4.7 ms per term: 16 / 32 / 64 terms = **1.3 / 1.6 / 2.3 times today's step** (54 terms measured 2.2).

## What is published, and under what licence
| what | where | licence | use for us |
|---|---|---|---|
| **finished tables, longwave, 32 and 64 terms** (0.9 and 4.8 MB) | ecRad, github.com/ecmwf-ifs/ecrad, `data/` | Apache 2.0 for the package; no separate word on the tables | may be used and passed on with licence and notice. Whether the 32-term file is exactly the paper's model: not checked |
| the tool that makes them, ecCKD (C++) | github.com/ecmwf-ifs/ecckd | Apache 2.0, a few files shared with Reading University | allowed. Not GPL |
| the spectra it needs (CKDMIP) | password from the author | **no licence found** (project page closed to us) | about 700 GB (README; "around 1 TB", H p. 4). **We have 107 GB free. Not possible here,** and nobody was contacted |

## What it does not cover for us
| our need | the published table | consequence |
|---|---|---|
| 0.3 to 3 bar | ends at 1.1 bar (file; H p. 10) | **above 1.1 bar nothing** |
| cold air: Ben 1 137 K | coldest entry 148 K at 110 hPa, 138 K at 0.007 hPa; 100 K wide at each pressure (file) | edge value held; error unknown |
| hot wet air | up to 333 K at the ground, vapour to 32 g/kg (file; H p. 10) | wetter air lies outside; the thin, hot, wet columns (K2) too |
| CO2 to 3200 ppm and above | formula linear in CO2, trained to 2240 ppm (H p. 4, 12) | runs, but unproven: our doubling row is 1600 to 3200 |
| no ozone, no methane, no N2O | ozone linear, so zero is possible; methane trained from 350, N2O from 190 ppb (H p. 4, 12) | runs, but unproven: our planets have none |
| other air than N2 + O2 | fixed mixture; the authors say gases must be chosen anew for other planets (H p. 4) | CO2-rich air not possible |
| very dry air under cloud | "further work would be required" (H p. 19) | open |

It was also trained on another line-by-line program (LBLRTM 12.8, K p. 6507-6508), so part of any difference from our reference will be the reference.

## What it would cost (estimates; worker = one agent; this attempt, design to reading, took one day)
| step | worker | machine |
|---|---|---|
| **0. the published 32 terms read once on the seen columns,** rows and limits written first | half a day | under 1 h, one thread |
| **way 1: published table in our model:** Rust, tests, clouds per term, table edges, judging | 2 to 3 days | about 15 to 20 h (Earth years about 5 h, Ben 1 about 10 h) |
| **way 2: our own table for all our planets:** the method written anew or ecCKD fed with our own spectra; about 1000 spectra or more, hundreds of training columns; then way 1 | 6 to 10 days (**guess**) | 50 to 150 h (**guess**) + way 1. **Over 24 h: the owner's word first** |

The authors' own steps for the 32-term table ran within about four hours, the spectra being there already (time stamps in the file; adjusting "several tens of minutes" a step, H p. 12).

**Way 1 is a formula for air like the Earth's.** It would stand against the owner's wish for one general model, unless way 2 follows. *Guess:* step 0 has perhaps an even chance; way 2 passing everything, perhaps two in five.
