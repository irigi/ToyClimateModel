# Our own longwave table: pass rule, stops and calendar. FROZEN 30 December 2026

Design: `longwave-table-design.md`. Owner's word of 30 Dec: it starts now, beside the tuning. **Verdict on 8 January 2027. Late or missed means out; the date doesn't move.**
Written before any number of stage B, C1 or later. Nothing below is changed afterwards; a deviation is named in the result.

**In plain words.** Before building we write down what the table must do, on which air, and by when. If it misses one counted row, it is out. No second look, no moved limit.

## 1. The rule
**Judge:** line by line (HITRAN lines, MT_CKD 4.3, vapour, CO2, N2), one temperature per layer in both. Ozone rows alone: RRTMG, for want of ozone lines in our line by line.
**Limits** are those of the closed attempt (`longwave-ozone.md`, section 6, branch `longwave-ozone`) and of `longwave-low-co2-limits.json`. None is new, none wider.

| row | what must hold | limit |
|---|---|---|
| **P1** | the owner's four parts and the additions, 110 rows, as `lw_judge.py` counts them | its own |
| **P2** | the judged columns redrawn 2000 times (`lw_redraw.py`, seed unchanged): any row of the four parts broken | in at most 15 % of draws |
| **P3** | the 42 rows (6 quantities, 7 groups) at each of 0, 10, 50, 100, 180, 280, 348 ppm, rms and largest error, **line by line**; RRTMG printed beside | `longwave-low-co2-limits.json` |
| **P4** | cooling at sigma 0.053 without CO2, group mean | within 3.5 (item 4), 2.8 K/day (item 6) |
| **P5** | 54 degree planet: outgoing, poles less equator; each region out and down | 2; 5 W/m2 |
| **P6** | Ben 1, and item 5's frozen planet: globe, out and down; every layer below 140 K | 5 W/m2; 0.1 K/day |
| **P7** | ozone's effect: outgoing; heating at 7, 20, 50 hPa; globe, tropics, both poles | 2 W/m2; 0.15 K/day |
| | no absorber: outgoing is sigma T^4, nothing comes down | 1e-9 W/m2 |
| | clouds, made-up layers, exact: cloud alone; cloud of no water changes nothing; thick cloud radiates as a black body in every group | 1e-9 W/m2, thick cloud 1e-6 of the flux |

- Every row counts. A number that is missing is a miss. A row whose limit lies below the reference's own error is "cannot be judged", as in the closed attempt; it is named and neither met nor missed.
- "Below 140 K": where a planet has no such layer, that part has nothing to say; its W/m2 still count.
- *The rule tried on today's scheme* (29 Dec, seen columns): P1 80 beyond; so P2 all draws; P3 36 to 16 beyond below 348 ppm; P4, P5, P6 (Ben 1: +22.8 / +35.1 on the one cell recorded) and P7 missed.

**Two times, in this order:**
1. **Practice,** the seen columns: the 400 of `held` + `earth`, the 170, tilt_lw's, Ben 1's, and item 5's frozen planet. *Every row must be met here first.* If not, the unseen ones stay closed and the table is out.
2. **Judging,** once, columns drawn and sealed in stage D: same recipes, same numbers of columns, new seeds, saved days no other set has used. Where a planet has only one saved day: other columns of it. Same limits.
   Groups `dry` and `adiabat` of P3: the same recipe at temperatures and pressures halfway between the old ones. The set is larger than the 150 columns of the design, because P1 and P2 need its bins full.
3. The older sealed set (`lwfix/unseen`) isn't used and stays closed.

**Training columns** are neither of the two. No observation and no benchmark result enters the table; saved air of planets is used as air only.

## 2. How the table is read
- **Main reading, the only one that counts:** the design's own method: edges held, emission of the true temperature, one temperature per layer, **one slant per band** by the published fit (`optimal_angle_fit` of the same data file).
- *Printed beside, never counted:* one slant for all (1.66); four slants. If only four slants met a row that the main reading misses, that is a miss.

## 3. Stops
| stage | stop if |
|---|---|
| **B** renewed continuum, 128 terms, seen columns, **read once** | the strengths can't be derived from Zenodo 10909710; the derivation fails its own test (written before it is made); **any of the 14 rows "2 moist air" of P1 is missed.** Row "nothing baked in" and P3 don't stop B: the first is cured only in C1, the second is read against line by line for the first time. Both are named |
| **C1** gases added singly, 128 terms | for any row of P1 to P7 that stage B met: the size of the error grows by more than half of (limit less size in stage B). Rows that B missed have no margin; they are named |
| **D** new columns, references, sealed | no stop of its own; above 2 machine hours I ask before starting |
| **C2** shrink to 32, then 48 terms | two rounds without all of P1 on training **and** practice columns |
| **E** practice, then judging | any counted row missed |
| **F** in the model, off by default | heating and fluxes of a single column don't close to rounding (1e-9 relative); a run with the key off differs by a bit; more than 2.3 times today's time per step (T42, idle machine, 4 threads) |

Further: a file asks for more than attribution; a rule would have to change. Then it goes to the coordinator, not on.

## 4. Calendar
| | done at the latest | |
|---|---|---|
| freeze, licence lines, notice draft | 30 Dec | |
| **B** | **1 Jan, 12:00** | checkpoint: moist rows yes or no |
| **C1** | 2 Jan, 12:00 | second report |
| **D** | 3 Jan, 20:00 | word needed first (over 2 machine hours) |
| **C2** | 5 Jan, 20:00 | if P1 isn't met on training and practice then: out |
| **E** | 6 Jan, 12:00 | the opening is announced to the coordinator first |
| **F** | 7 Jan, 24:00 | code may be written during C2; Ben 1 and one Earth year are started only after E, are information, and have no limit of their own beyond finishing and closing their energy |
| **verdict** | **8 Jan** | in: P1 to P7 met in the judging and none of F's stops. Everything else: out. Switching it on by default is the owner's |

At most 2 threads at nice 19 beside the tuning. If the tuning is slowed by more than about a tenth, this line waits, and the date still doesn't move.
**Nothing computed from the table or from the continuum's data is pushed until the coordinator says so.**
