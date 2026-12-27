# Investigation week: why four planet tests fail (plan, 2026-12-26)

**Status: STARTED by the owner 2026-12-26 19:00; fixed end 2027-01-02 19:00; at most 12 threads in all.** Information only: no verdict, no repair, no changed default, nothing tuned on a planet.
Owner's decision, passed on by the advisor on 2026-12-26: about one week, all four failed tests; beside it the first stage of the showers work and the plant resistance; the tuning is held; then one decision and one tuning.
The run of the unsettled tilted planets, about 80 machine hours, is approved.

Machine times are scaled from earlier runs. Working times are guesses.

## 0. What was already measured (corrects the advisor's letter, which goes by the state of 20 December)
| the letter says | the record says |
|---|---|
| Ben 1: two candidates still to be separated | Separated on 23–24 December. Today's formula holds back too much heat in dry air; with that corrected the planet went from 228.3 to 212.9 K. Open: does the **54-term form** do the same? |
| Items 1 and 9: heating of each layer by process not yet measured | Done for item 1 on 22 December, but at T21 with the older set-up. Not done for the T42 run that is judged, and not for item 9 |
| Items 1 and 9 may share a cause near the ground | **Not supported** (23 December). Item 9's pole has no stable layer at all. At item 1's pole the larger part is that the air itself is too cold |
| GABLS | Declined by the coordinator on 23 December because it needs a new test key. The owner's decision now overrides that; in the end no key was needed (question 316) |
| Tilted planets: run them to the end | At 0° the test of balance **may never pass**: thick sea ice carries out 0.48 W/m², the limit is 0.3 (question 168 b) |

## a. Dry planet (THAI Ben 1)
- **Offline first:** the 54-term form against the line-by-line reference, on the saved columns of the control and of the colder run R2. The sealed columns stay closed.
- **Then one run** with the 54-term form, everything else as in the judged run. About 2.5 h at 2 threads. Cells below 150 K, where the form is held, are counted.

| result | points to |
|---|---|
| 209.5–223.5 K and settled | the longwave is the cause, and the new form would cure it. Longwave goes back to the owner before any tuning |
| warmer than 223.5 K | the form does not cure it; the offline table shows whether its error in dry air is the reason |
| colder than 209.5 K | a second error of the other sign, for example in the heat carried to the night side |

## b. One side always lit (item 1) and air pressure (item 9)
The question is no longer the ground. **Item 1: why is the air over the pole too cold? Item 9: why does the extra heat stay high up (σ 0.2–0.4)?**
- **Step 1, budgets by layer and process,** continuing saved runs: item 1 at T42, fast and slow, 500 days (about 2 h each); item 9 at 1 and 3 bar, 1500 days (about 0.6 h each). First check: today's program must read the old restarts and repeat the old means.
  The heating by the winds is split into mean flow and eddies by level where the output allows it. The papers' vertical levels are set beside ours as a fact, no run.
- **Step 2, few runs with one thing changed,** existing keys only (one exception decided 2026-12-27, question 323: shallower mixing). The exact limits are committed before step 1 is read.
  - *Item 9, whatever step 1 shows:* 1 and 3 bar at **T42**. The paper used T42; ours were judged at T21, and item 1 moved by 14 K between the two. Rough cost 7 to 20 h per run at 4 threads, so a timing comes first; a run estimated over 24 h goes to the owner. The result is information; which run is judged is the owner's.
  - *Others:* by this table, about 3 h each, at most two.

| step 1 shows, in the polar air | then step 2 changes | points to |
|---|---|---|
| numerical terms are a large part of the balance | the strength of the numerical smoothing | resolution or numerics |
| the extra heat of item 9 is released high up as rain forms | nothing more: item 9 has **no shower scheme**, as in the paper, so rain forms on the grid itself; the T42 pair tests this | resolution |
| it arrives high up by the winds | nothing: no cheap run settles it | dynamics; virtual temperature or finer grid (P11) |
| longwave cooling differs from the paper's formula | nothing: the formula was checked on 23 December | an error to be looked for |

**The humidity trigger of the showers is no lever here** (the advisor proposed it): item 1 was judged with it off, and item 9 has no shower scheme. The tilted planets (item 7) do run with it, by default; that is noted for the later search, no run this week.

Limit of the method: neither paper prints such a budget. Step 1 shows where the heat goes in our model; only step 2 can support a cause. **"Cause still unknown" is a likely result for at least one of the two.**

## c. Mixing near the ground under stable air, by itself
- The worker fetches Beare et al. (2006), and the companion comparison of single-column models if there is one, checks that this is the right case and transcribes its constants. If the full paper cannot be had, the worker stops and reports.
- No key: a driver outside the model sets the falling ground temperature (changed 2026-12-26, question 316). Machine time: minutes.
- The limits come from the published spread and are committed before the first number.

| result | points to |
|---|---|
| inside the published spread | the scheme is sound for this case; look elsewhere for the Earth's warm nights |
| mixes too much | a candidate for the Earth's warm nights; the sign is wrong for item 1 |
| mixes too little | a small part of item 1 at most; the wrong way for the Earth's nights |

It says nothing about item 9. The link to the South Pole and the Southern Ocean stays a question.

## d. Tilted planets (item 7)
- Same program and settings as before, in pieces of 10 model years (4.1–4.3 h each at 4 threads), one lane of 4 threads at low priority, tested after each piece by the standing rule.
- **Order: 23.5° and 54°, up to 40 more years each** (about 34 h); then 0°, 10 years (4.3 h). The rest of the 80 h is a reserve. A case stops when it is settled.
- At 0° the ice flow is printed beside the balance. Whether it may be counted as known is the owner's question 168 b and is not assumed.
- **Expected:** the test stays failed even when settled. The 54° planet has poles 16 K warmer than its equator, and the sign change stayed at 45.7° through ten more years. What we gain is a firm number to start the search from. No search for a cause this week.

## Beside it
- **Showers and convective cloud, first stage, 3–4 days:** design from the sources, advisor consulted, rule frozen, column tests. If the column fails, it ends there.
- **Plant resistance, 2–3 days:** built switched off, column tests, pass rule frozen. Its Earth year (3–6 h) runs only when b's runs are done.

## Who and when
| worker (folder) | day 1–2 | day 3–4 | day 5–7 |
|---|---|---|---|
| physfix | a; starts d's lane | c: sources and driver | c: test and report |
| physfix3 | b: plan, step 1 | b: step 2 | b: report |
| maps | showers: sources, design | column tests | report |
| veg | plant resistance: build | column tests | Earth year |

Threads: at most **12** in all (owner): d 4, b up to 4, a and c 2, showers 1, plants 1. Machine time without d: about 30 to 60 h, most of it the T42 pair of b.

## Fixed end
Seven days after the owner's start, finished or not. The report gives for each test: cause found, cause supported but not proven, or **cause still unknown**; what a repair would cost; its effect on speed. Then the owner decides once.
Told at once: a program that ends with an error, or anything that would need a changed default, criterion or SPEC.md.

## The date of the tuned Earth
Counted from the start: 1 week here, then 1–2 weeks for the showers if the column passes, then 5–7 days of tuning: **3 to 5 weeks. With a new longwave attempt 6 to 9.** The advisor's "4 to 6" lies between. A repair for a cause found this week is in neither figure.

## Not decided
How cloud water is scored in the tuning (question 264); showers alone or also the longwave before the tuning; question 168 b.
