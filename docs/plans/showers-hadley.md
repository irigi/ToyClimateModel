# Does the tropical overturning collapse with design A? Test of question 306

**Result (2026-12-27): undecided; section "Result" at the end.** Written 2026-12-26, before any of these runs. Design: `showers-design.md`. Existing keys only, no model code.

## In plain words
On 22 November one part of design A, the mixing of moist air without rain, cut the tropical overturning (the Hadley cell) to a third. The cause was never found. Before anything is built, the same world is run again with the parts of design A that exist already, with and without the mixing. If the overturning survives without the mixing but not with it, the design goes on without the mixing. Then convection in thin air stays an open fault.

## The four runs
World of 22 November: aquaplanet T21 L26, prescribed sea ("Control" of Neale & Hoskins 2000), gray radiation, **no clouds**, step 30 min. Cases `cases/bench/showers/hadley_*_t21.toml`; they differ only in `[convection]`:

| run | humidity trigger | P_T > 0 asked for | closure | mixing | what it is |
|---|---|---|---|---|---|
| `control` | off | no | shift | off | the control of 22 November, repeated |
| `today` | 0.85 | yes | shift | off | today's defaults, written out |
| `mix` | off | yes | lengthened (A2) | qref (A5) | A without its unbuilt parts |
| `nomix` | off | yes | lengthened (A2) | off | the same without the mixing |

- **Days:** 4 years of 365 days; the first is spin-up, as on 22 November; **years 2 to 4 are judged.** On 22 November it was year 2 alone.
- **Step:** 30 min as on 22 November, so that the numbers compare. The showers of `today` depend on the step (that is the fault), so this test speaks for 30 min only.
- Binary: `out/showers-design/tc`, sha256 43b8151a…, code of this branch (= main of 2026-12-26). One start each.

## The number judged
**H = largest |ψ| within 35° of the equator at the half level nearest σ 0.7, mean of the two hemispheres,** from the time mean of v and p_s. It is the definition of 22 November (`scorecard.hadley`). The tool gives the old values back from the old files: 15.61, 4.66, 5.46 · 10¹⁰ kg/s (then 15.6 / 4.7 / 5.5).

**Uncertainty u (95 %):** ψ at the two places read, daily, in blocks of 30 days (36 blocks); standard error of the mean, widened by the correlation of neighbouring blocks, times Student's t. Above a correlation of 0.7 the width is infinite, so the answer is "undecided". In the self-test it covers the truth in 96, 94 and 92 % of cases at correlations of 0, 0.5 and 0.8. The second reading below has its own width, from its own places. It does not contain the spread between starts; the three years are printed one by one for that.

**Loss = 1 − H(run) / H(today)**, half width from both runs. It is "more" if loss − u > 26 %, "less" if loss + u < 26 %, else **"undecided"**. 26 % is the loss in the paper with its own mixing (Frierson 2007, Table 1).

## The rule (from the coordinator, question 306)
| with the mixing | without | then |
|---|---|---|
| more | less | A goes on **without A5**; thin air stays an open fault, said plainly |
| more | more | **stop and report** |
| less | less | A goes on whole |
| anything else, or "undecided" | | report, do not choose |

**Two more readings must give the same answer, or it is "report, do not choose"** [mine]:
1. the loss against `control` instead of `today` (if the trigger itself changes the cell, the word "lost" is unclear);
2. the largest ψ at any level from σ 0.3 to 0.9, right sign only. A cell can move up or down instead of weakening; and the old definition can pick a cell that turns the wrong way (it did for "shallower": at 25°).

**The control must repeat:** year 2 within 10 % of 15.6 [mine; 3 years of an earlier binary gave 16.3]. If not: stop and find out why, no verdict.

## What else is kept, for a later search for the cause (not judged)
Heating by process, level and place (`heat_budget`), the same for vapour (`vapour_budget`), convective and large-scale rain by latitude, CAPE, share of deep / skipped / shallow columns, daily v and p_s. Printed: rain at the equator and its maximum, heating by convection between 15° S and 15° N, and how well the heat budget closes.

## Reading
`tools/showers_hadley.py out/hadley`. It gets a code review before the runs are read; nothing is read before all four are done, apart from the log (day, wind limit).

## Time
Timed on 4 days: 4.6 to 4.9 s per day on one thread, so 1.9 h per run and **about 8 h for the four** on one thread. About 0.5 GB each [estimated].

## Known before the runs
The result of 22 November itself, so a large loss with the mixing is expected. Not known: the lengthened closure on any globe, with or without the mixing. The 1-day and 4-day timing runs were read for time, file shapes and closure only.

## Changed after the runs were started, before anything was read (2026-12-26)
The code review found two faults in the reading tool, both mended: the uncertainty was too narrow for strongly correlated blocks, and the reading "any level" used the uncertainty of σ 0.7. Limits and rule are unchanged; "undecided" became easier to reach.

## Result (read once, 2026-12-27)
**UNDECIDED by the rule: report, do not choose.** The mixing breaks the overturning in every reading. Without the mixing the loss is 25 ± 9 %, on both sides of the limit of 26 %, and the readings disagree.

| run | H ± u (95 %) [10¹⁰ kg/s] | years 2, 3, 4 | any level | rain at the equator [mm/day] | convective share, 0–15° | CAPE [J/kg] |
|---|---|---|---|---|---|---|
| `control` | 15.1 ± 2.0 | 16.4, 13.8, 15.1 | 15.1 | 9.5 | 0.78 | 912 |
| `today` | **19.9 ± 0.8** | 20.3, 19.9, 19.4 | 20.7 | 11.3 | **0.17** | 1267 |
| `mix` | **5.1 ± 1.4** | 4.5, 6.2, 5.5 | 5.6 | 6.4 | 1.00 | 162 |
| `nomix` | 14.9 ± 1.7 | 13.3, 16.0, 15.6 | 14.9 | 9.4 | 0.78 | 937 |

| reading | loss with the mixing | loss without | pattern |
|---|---|---|---|
| **judged: against `today`** | 74 ± 7 % (more) | 25 ± 9 % (undecided) | undecided |
| against `control` | 66 ± 10 % (more) | 1 ± 17 % (less) | A without A5 |
| any level, against `today` | 73 ± 7 % (more) | 28 ± 8 % (undecided) | undecided |

- **The control repeats:** year 2 gives 16.4 against 15.6 (+5 %, limit 10 %). All cells turn the right way at the places read. The heat budget closes to 10⁻¹¹ K/day.
- **Why the readings differ:** the trigger itself makes the cell a third stronger (19.9 against 15.1). With it hardly any tropical convection runs (3 % of the time), and five sixths of the tropical rain fall as large-scale rain.
- **The new closure (A2) leaves the cell as it was without the trigger** (14.9 against 15.1, inside the scatter).
- **More years would hardly decide the row judged:** 25 lies 1 point from 26, and u shrinks with the square root of the years, so some hundred years would be needed [estimate].

**Figure** `docs/figures/showers/hadley.png`. *Left,* 30-day means of the overturning: `today` steady near 20; `control` and `nomix` swing between about −3 and 26 around 15; `mix` stays below 12 and is negative at times. *Middle,* rain by latitude: `control` and `nomix` have a peak at the equator (7 to 8 mm/day of convective rain) and two at 25°; `mix` is flat at 5 to 6.5 from 25° S to 25° N with no large-scale rain; in `today` the peak at the equator is large-scale rain (9.6). *Right,* heating by convection in the tropics: `control` and `nomix` lie on each other (3.9 K/day at σ 0.6); `mix` heats more and lower (4.8 at σ 0.7) and cools twice as much near the ground (−5.1 against −2.6 K/day); `today` reaches 1.

*For a later search for the cause [reading of the figure, not shown]:* the mixing gives every tropical column its heating, also the dry ones at 10° to 20°, so little contrast is left to drive the cell.

*Machine:* 6372 to 10166 s per run. All programs on the machine were stopped 21:08:45 to 22:11:19 and 00:17:57 to 00:41:26; that is in these times and touches no number.
