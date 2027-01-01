# The 30 h coupled run after the tuning: case and rule

2 January 2027, branch `tuning-rounds`. **Prepared, NOT STARTED.** Written before any model time of this run exists. It starts only on the coordinator's word, who tells the owner the day before (question 445).

**In plain words:** the Earth with a free ocean runs on for 30 hours of computing, about 26 years, from where it stopped in December. New are only the three repairs; the constants are today's. We look at two things: does it come to rest, and is its surface between 284 and 292 K? We expect it to stay slightly too warm, as in December. Whatever it shows, no constant is changed.

## 1. The run
| | |
|---|---|
| Case | `cases/bench/tuning/coupled_t42.toml`: T42, 26 levels, smoothing 2.4 h, step 15 min |
| Start state | end of December's year 100: `ToyClimateModel/out/q56/coupled/c5/restart`, day 36525, step 3 506 400 |
| What was changed in the state | one entry of its record: `conserve_energy = true`. Step (900 s), smoothing (8640 s) and sponge were right already. All 230 arrays are equal to December's by checksum |
| Program | `toyclim_0e78bc8`, the one of the whole tuning (sha256 ba2f9068…) |
| Pieces | one year each, from year 101; at most to year 140 |
| Length | **30 h of computing, then it ends**, in the middle of a year if need be; that year is lost (about 1 h). About 26 years, 22 to 30 (*estimate* from the trial day, section 7; the plan said 27, 23 to 36, from December) |
| Threads, disk | 8; 0.25 GB a year, 6 to 8 GB in all (90 GB are free) |

**Does the December state carry what the case needs? Yes.** It holds the free ocean's own arrays (layer height, both currents, deep temperature, wind stress, `grid_ocean_*`), sea ice, soil, snow, and the physics' memory. The smooth sea and the rain evaporation carry nothing from step to step, so they need no array. The program took the state with this case at length zero.

*Why year 100 and not 101:* December also ran one more year for the viewer (year 101, 292.59 K). Year 100 is the state the plan names and the end of the record of ten-year pieces; it was written by the same program as the years before it. The choice costs at most one year of computing.

## 2. Where each setting comes from
| setting | value | decision |
|---|---|---|
| smoothing, step | 2.4 h, 15 min | questions 441 and 457 |
| constants | seven, set x81: today's defaults | owner, 18 December (question 56) and 1 January (question 458) |
| repair 1, smooth sea for heat and vapour | `ocean_scalar_roughness = "smooth"` | plan, section 1, approved by the owner on 30 December |
| repair 2, evaporation of falling rain (3a) | `reevaporation = true` | the same |
| repair 3, smoothing that keeps the energy | `conserve_energy = true` | the same |
| sunlight: `star_bands`, `separate` | defaults | owner, 18 December (question 56) |
| vapour curve `ifs_mixed` | default | owner, question 30 |
| smoothing along pressure, sponge, humidity transport, energy fixer | as in every moist case | owner, question 32, ruling 6 |
| free ocean: layer 400 m, reduced gravity 0.03, drag 1e-5, friction by Stommel, 1.5 cells | defaults | questions 32, 34 and 38; the case of December and of the P6 gate |
| mixed layer 50 m | named in the case | P6 cases since 12 December (`docs/tuning.md`, "P6: 50 m") |
| sea ice, salt 0.98 | on; 0.98 | P2; owner, question 30, ruling 3 |
| CO2 400 ppm, the Sun (TSIS-1), orbit, ozone, relief, 150 mm bucket | as in the start run | unchanged, equal in both cases |

No setting is without a source.

## 3. Compared with the start run (`start_more`, year 17), key by key
Made by the program itself: both cases as the model filled them in (`tools/tuning_coupled.py compare`). **115 keys are equal.** All that differ:

| key | start run | coupled | why |
|---|---|---|---|
| `surface.fixed` | true | false | **the experiment:** the ocean is free |
| `surface.prescribed_sst`, `prescribed_sic` | OISST files | none | the same |
| `surface.prescribed_ice_snow` | 0.5 | not named | it acts on prescribed ice only; here the ice scheme has its own snow |
| `surface.mixed_layer_depth` | 20 | 50 | the default 20 is without effect where the sea is prescribed; 50 is P6's |
| `surface.wind_ocean.*` (7 keys) | not named | P6's values | the free ocean itself |
| `output_every`, `output_fields` | 5 days, 15 fields | 1 year, December's fields | output only; the ocean's fields are needed for the gyres |
| `climatology.maps` | 64 maps | these and 10 of the ocean | output only |
| `climatology.start`, `length` | year 17 | year 101 | dates |
| `stations`, `station_fields` | 44 stations | December's 12 | output only, comparable with December |
| `weather.*` (4 keys) | hourly stream | none | output only; 0.8 GB a year. **So the deserts' humidity on rainless days and the last waves can't be read from this run** |
| `description` | | | text |

Against December's case (c5) only these differ in effect: the three repairs. Seven constants, the vapour curve and the two sunlight keys are now named, with the values the defaults had then too. Also different, and not in the case: the program is newer. Its one change that acts on an Earth case without a new key is the longitude of the sun (#72; absorbed sunlight by up to 0.016 W/m² at the second step, question 291).

## 4. What is read, once, when the run has ended
Read are the **last ten whole years**; all before them are left out. With fewer than ten whole years nothing is judged (SPEC.md §9.5.2).

**Judged, each by a limit in force**

| row | limit | source |
|---|---|---|
| settled | trend of the ten annual means below 0.02 K/yr, and net heat at the top within ±0.3 W/m² of the closure residual; heat that only goes into ice counted | SPEC.md §9.5.2 |
| global surface temperature, mean of the ten years | **284 to 292 K** | SPEC.md P6b, criterion 2; plan, section 4 |
| energy closure, air and whole system | 0.5 W/m² | SPEC.md P6b ("closures as before"), P5 |
| water closure | 1e-3 mm/day | the same |
| storm index G | 2.0 | SPEC.md P6b |

- **If it isn't settled,** the word is "not settled", the temperature is given as that of a run still moving, and more hours are asked for (plan, section 8). Nothing is run on without the owner.
- **If the temperature is outside,** it is a miss with its cause, not mended by brighter clouds (owner, 29 December). No constant changes, whatever the run shows.

**Information, printed with SPEC.md's limit but without a verdict:** the ten other rows of P6b's list (gyres, boundary currents, circumpolar flow, east against west, cold tongue, error of the sea's temperature, sea ice, climate zones), beside the 15 December scorecard (11 of 15 met) and December's years 81 to 100 with today's constants (9 of 15, read on 2 January while the joining was tried: the error of the sea's temperature and the 292 K are missed too). Also: the real Earth's 287.9 K; December's years 91 to 100 (292.57 K, trend +0.016 K/yr, net +0.30 W/m²); heat into the deep sea; clouds' effect, rain, cloud cover beside the start run's; the annual temperatures of all years; Courant numbers.

**Tools:** `tools/tuning_coupled.py join` (the years in one folder, with the largest Courant numbers and the worst year's closures of all ten), then, unchanged, `tools/equilibrium.py` and `tools/scorecard.py --suite earth_coupled --record`. For the heat that goes into ice the thickness in the first and last restart of the ten years is compared by hand: `equilibrium.py` doesn't count it. In December's years 91 to 100 it was 0.005 W/m² (*worked out* from the restarts of years 90 and 100), plus 0.05 W/m² of snow and ice taken away above the thickness cap, which the tool does count; so the gap is small there.

**Known beforehand (estimates, no limits):** about 292.8 K, at least ±1 K: the start run's net of +2.71 on the plan's line of 0.68 K per W/m², from 292.9 K at +2.84. So **a miss of the 292 K is likely**. The plan expects "not settled" too; since the state was settled by December's test and the net changes little, it may also settle.

## 5. What stops it
After each year the run script checks it. It stops for good if
- the model ends itself (Courant number above 1 for 24 steps in a row) or ends with an error;
- any step has a Courant number above 1, horizontal or vertical (December's chain);
- a value is not finite (December's chain);
- the heat residual of the surface is above 1e-3 W/m² (SPEC.md P6a; December had 2e-10);
- step, smoothing, a repair, a constant or the last day isn't the one of this page.

It stops and can go on with the same command: below 10 GB of free disk (none starts below 12), at 30 h, by hand. **The temperature stops nothing;** December's stop at 292 K was lifted by the owner on 20 December.

Commands, **only on the coordinator's word:**

    export TUNING_SET=coupled TUNING_TOOL=tools/tuning_coupled.py TUNING_DAY=108000    # 108000 s = 30 h
    bash cases/bench/tuning/run.sh start        # also: status, stop

## 6. Decided, 2 January, before the start (advisor)
- **K1.** The run is a record beside P6b. Only section 4's first table is judged; P6b's status (closed on 15 December, four rows not met) isn't touched.
- **K2.** The Courant number: above 0.8 is named (SPEC.md §9.8, a warning), above 1 stops. The tuning's stricter 0.8 was written for a prescribed sea. December's coupled years 91 to 100 had 0.814.
- **K3.** "Made energy" (the tuning's ±0.10 W/m²) is printed, not judged.
- **K4.** The difference from December is printed with both runs' year-to-year spread, not judged.
- **The expected miss** of 292 K (about 292.8 K) stays on this page as expected. If it comes, it is recorded as **MISSED**, without rewording.

## 7. Done and not done
Case and state made; loaded by the program with length zero. **One model day tried on 2 January,** on 2 threads beside other work, health only: code 0, no warning, all values finite, Courant number 0.55 and 0.39 (vertical), all three repairs on in the run's own record. 40.6 s for the day.
- **New estimate for 30 h:** about 26 years, 22 to 30. Shared out without loss over 8 threads the day gives 29; December's ten-year pieces on 8 threads gave 23 to 36. Ten whole years are safe either way.
- **Disk, from the measured files:** 0.25 GB a year, 6 to 8 GB in all.
- The water closure over this single day was 0.95e-3 mm/day; the limit of 1e-3 is for the ten years read.
- Not tried: a whole year, and the change from one yearly piece to the next with this case.
