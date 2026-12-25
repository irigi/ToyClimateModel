# The one decision after the repairs: what goes into the tuning (draft, 2026-12-26)

For the owner, prepared by the coordinator. Nothing here is ordered. Every time is an **estimate** from what similar work took on this laptop; "calendar" includes reviews and waiting for runs.
Basis: one T42 year takes about 2 h at 4 threads; the last tuning ran from 16 to 21 December.

## 1. Where the Earth stands
| | model (ladder step 1) | observed |
|---|---|---|
| heat balance at the top, W/m² | +3.4 | about +1 |
| rain, globe, mm/day | 3.28 | 2.69 |
| rain in the driest land, mm/yr | 303 | 116 |
| heat used by evaporation over land, W/m² | about 60 | 39 |
| share of rain from showers | about 15 % (globe) | about 60 % (20° S–20° N; TRMM radar 1998–2000, Schumacher & Houze 2003) |

The two shower shares cover different areas, and radar sorts rain by its echo, not by a model's scheme. The gap is too large for that to explain it all.

## 2. What each item costs
| item | what it gives | calendar | machine hours | speed of the model | risk |
|---|---|---|---|---|---|
| **A. Tuning** (needed in any case) | clouds and heat balance fitted to the observed Earth once more | 5 to 7 days | 35 to 60, without the long coupled runs | none | could hide faults that are still inside |
| **B. First rain form (3a)** | driest land 303 → 166 mm/yr; passed its rule | none, it is built | none of its own, runs inside the tuning | not measured, looks small | judged with today's showers; to be judged again if they change |
| **C. Showers and convective cloud** | cures the blinking showers; share of shower rain nearer to nature | 1 to 2 weeks, uncertain | 15 to 30 | not known, probably small | highest: no published ready-made answer; needs new cloud constants, so it cannot come after the tuning without repeating it |
| **D. Plant resistance** | land evaporation down by 5 to 14 of 24 W/m² too much (offline) | 2 to 3 days | 5 to 10 | none | "undecided" by its rule; one constant from Earth's rivers |
| **E. New longwave attempt** | better for other planets; high air | 1 to 2 weeks, uncertain | few for the columns; every Earth run after it takes 2.2 times as long | **2.2 times slower** | would need the ozone heating repaired with it |

## 3. What the longwave year says about E
- **The weather hardly changes:** rain +0.002 mm/day, 2 m temperature −0.13 K, with the sea temperature held.
- **The balance at the top falls from +3.4 to +0.8 W/m².** That is nearer to the observed value, but the tuning is there for that too, at no cost in speed.
- **The high air gets worse:** at about 26 km (20 hPa) from 12 K too warm to 19 K too cold. Probably today's weak cooling hides ozone heating that is too weak. Not proven.
- So a better longwave is no cure for the Earth's known faults. Its worth lies in other planets.

## 4. Three ways
| | order | calendar | good | bad |
|---|---|---|---|---|
| **1. Tune now** | A with B | about 1 week | soonest | the shower fault stays; the tuning is repeated if it is mended later |
| **2. Bounded attempt first** | C with a fixed end (2 weeks), D beside it; then B judged again; then A | 3 to 4 weeks | most likely only one tuning | C may fail; then way 1 follows, two weeks later |
| **3. Everything first** | C, D, E with ozone, then A | 5 to 8 weeks | most complete | two uncertain items, slower model |

**The coordinator's proposal: way 2.** E stays open for the time when other planets need it. Two reasons: the cloud constants of today were chosen with the shower fault inside, and the rain form was judged with it. Tuning first would fix both on ground that is known to move.

*Known and not in this list:* cloud water (#65), Southern Ocean air, smooth snow (not passed, off), the questions 248, 249, 253, 264, 265 and 287.
