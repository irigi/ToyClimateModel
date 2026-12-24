# Does shallower mixing cool the lowest air and warm the air above, 60–40° S? (plan)

A reading of saved T21 runs, ordered on 2026-12-24 after question 284. No run, no repair, no default. Written before any temperature of these runs was read. Tool: `tools/mixing_depth.py`.

**The question.** At T42 the air over the open sea 60–40° S is too warm below and too cold above, against ERA5 at equal pressure and counted from the sea surface: +1.45 K at about 60 m, +1.63 at 925 hPa, −0.94 at 850, −2.85 at 700. One candidate is mixing that reaches too high and stirs warmer air down. If so, less mixing must cool the lowest air and warm the air at 850 to 700 hPa.

**Known before (not blind).** `docs/progress/P4.md` gives for these runs: mixed layer 40–60° S in winter 2081 m with `ri_crit` 1 and 994 m with 0.25; relative humidity near the surface 0.673 and 0.761. Temperatures of these runs in this band were not looked at for this plan.

**What it cannot tell.**
- **Depth and strength of the mixing cannot be separated.** `ri_crit` sets both: the height where mixing ends and how fast it weakens in stable air. Every verdict is about the two together.
- The size in today's model: these runs have half the resolution, a 20-minute step, the clouds and convection of their time, and the old exchange over the sea.
- The sensible heat over the sea: only its global mean was saved.

## 1. Runs and pairs

T21, 2 years each, prescribed sea surface. Within a pair only `ri_crit` (and the list of saved fields) may differ, and the program must be the same; `pairs` checks the first from the saved configuration.

| group | `ri_crit` 1 | 0.25 | program |
|---|---|---|---|
| L26 | `q13bl/a_ref` | `q13bl/d_ric025` | `toyclim_q13bl`, one batch |
| L30 | `q13res/v2_l30` | `q13res/v3_l30ric025` | `toyclim_q13trig2`, one batch |
| L32 | `q13res/v4_l32` | `q13res/v5_l32ric025` | `toyclim_q13trig2`, one batch |
| P5 | eight: seven of `out/p5/B/r10_*` and `out/p5/A/a1` | the same eight `r025_*` | `toyclim_8e44376`; the pairs differ among each other in humidity reference, trigger and deep-convection condition |

- **The L26 run with 0.25 stays in.** It was made by a program from commit 71aa0a8 with uncommitted probes (committed as 819e9de), earlier than `s1_ref` and `v1`. But its own batch holds a reference, `a_ref`, made by the same program from a case file that differs in `ri_crit` only. So `a_ref` is its partner, not `s1_ref`. Besides, `a_ref` and `s1_ref` agree to the byte (all fields both saved; `pairs` checks it), so the change of program between them did nothing.
- `v1` (0.5) has no partner from its own program (`trig2`; `s1_ref` came from `trig`): read beside, without a verdict.
- `a1` stands for `r10_h07_t0_pf`: the sweep did not repeat its own starting point (`docs/progress/P5.md`, stage B). Same program, run the same night.
- L26 and P5 have the same levels; the four groups are not four independent models.

## 2. What is measured

Air temperature minus the sea surface, each 5-day snapshot interpolated in ln p by itself, at σ 0.99255 ("60 m"), 925, 850 and 700 hPa. Then monthly means, then the mean over open sea (no land in the cell, sea ice below 0.01) in 60–40° S, every month with the same weight. The scored year is year 2. The extra snapshot at the very end is left out.

- The sea surface is prescribed and equal in all runs, so a change is a change of the air.
- 2 m temperature exists only as monthly maps of year 2. It is read beside "60 m" and held against the noise of "60 m".
- ERA5: the monthly climatology used in question 284, at the centres of the T21 cells.
- Halves of the year: May–October and November–April.

## 3. Noise, from unchanged runs only

The eleven runs with `ri_crit` 1 (`a_ref`, `v2`, `v4`, eight of P5). For each: year 2 minus year 1, April to December of both (the first three months are start-up). With the sea surface repeating each year this is what two years differ by without any change.

- **N = 2.23 × the root mean square of the eleven differences**, per height; the same for each half-year from its months in April–December. 2.23 is the two-sided 95 % point of Student's t for 10 degrees of freedom. A drift between the years is in it and makes N larger, never smaller.
- N holds for one pair. For P5 it is used unchanged on the mean of eight pairs, which is on the safe side.

## 4. Order and rules

**Step 1, `unchanged`: reads runs with `ri_crit` 1 only.**
- *Is the pattern there at all?* Per group, model minus ERA5 (P5: mean of its eight):
  - "warm below" if 60 m and 925 hPa are both at least +0.5 K;
  - "cold above" if 700 hPa is at most −1.0 K and 850 hPa at least 1.0 K below 925 hPa.
  - About a third of the T42 values. Both: the group is usable. One: it is used for that half only. None: it is left out.
- *Trial of the rows:* each of the eleven year-to-year differences is put through the word rule below as if it were a change, with N from the other ten. A height where more than two of eleven give "yes" or "opposite" is not used.

**Step 2, `changed`: only after step 1 is saved, with its numbers.** Change = 0.25 minus 1, year 2. b = the group's difference from ERA5 in step 1. e = the change counted in the expected direction (cooling at 60 m and 925 hPa, warming at 850 and 700).

| word | condition |
|---|---|
| yes | e > N and e > 0.2 · abs(b); for P5 also at least 7 of 8 pairs with this sign |
| opposite | e < −N |
| no | e + N < 0.2 · abs(b) |
| undecided | everything else |

- A height whose word is "yes" becomes "undecided" if one half-year says "opposite" with its own N; so does 60 m if 2 m goes the other way by more than N.
- **Below** = the word at 60 m. 925 hPa is read beside.
- **Above** = "yes" if 850 or 700 says yes and neither says opposite; "no" if both say no; "opposite" if one says opposite and none yes; else "undecided".
- The share e / abs(b) is printed: from 0.5 "at least half of the error", from 0.2 "a part".
- *Did the setting act?* The saved mixed layer must be at least 20 % shallower with 0.25 in the band. It is partly so by definition. If not, the group is left out.

**Verdict over the groups.** A half is judged only if at least two groups are used for it. The first line that holds counts:
1. **these runs cannot judge:** no group shows either half of the pattern. Step 2 is then not read at all.
2. **speaks against:** below is "no" or "opposite" in every group used; if above is "yes" in every group used, that is added.
3. **supports the candidate:** below "yes" and above "yes" in every group used, and at least two groups are used for both halves.
4. **only below** or **only above:** that half is "yes" in every group used, the other was judged and is not.
5. **undecided:** everything else: groups disagree, a half could not be judged, or the two halves say yes in different groups.

"Supports" does not mean "is the cause", and it says nothing about switching `ri_crit`.

**Read beside, without a verdict:** 925 hPa's word; the rows of latitude; `ri_crit` 0.5 (P5 triples and `v1`: does it lie between?); humidity at 2 m, latent heat, mixed-layer height.

## 5. Limits set beforehand

- One threshold set for all heights; none is changed after step 1. If a mistake is found, both readings are shown.
- ERA5's mean years are 1990–2019, the runs repeat one climatological sea; the difference to ERA5 is needed only for size.
- The lowest full level is about 60 m in L26 and about 30 m in L30 and L32; the interpolation uses each run's own levels, so groups are compared within themselves only.
