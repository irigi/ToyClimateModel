# Earth tuning: what is ready after the start run with 2.4 h (2026-12-31)

**Not used: the fallback run broke two limits on 31 December (`earth-tuning-start-reading.md`, second part). By the plan: stop, no tuning.** Only with the owner's decision C would steps 2 to 4 be used, with `earth-tuning-amendment-c.md`; its commands then replace those of steps 3 and 4 here.

Plan: `docs/plans/earth-tuning.md` on branch `tuning-plan`, unchanged. Decision (question 441): 2.4 h smoothing on both grids, provided the fallback run holds its limits. **If a limit breaks: stop, no tuning; nothing below is used.** Written before any result of that run was opened. Nothing here has been started.

`P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python`; steps 1 and 2 in the folder `tcm-wt-screen`, `S=out/tuning/start`; steps 3 to 5 in `tcm-wt-tuning`.

**1. The one reading** (1 thread, minutes; year 12 left out)

    $P -I tools/tuning_score.py score start_2p4h $S/t42_2p4h/y13 $S/t42_2p4h/y14 --joined $S/joined_2p4h --json $S/start_2p4h.json
    $P tools/tuning_limits.py t42 $S/t42_2p4h/y12 $S/t42_2p4h/y13 $S/t42_2p4h/y14 --score $S/start_2p4h.json | tee $S/limits_2p4h.txt

**2. Check of today's constants, then the screen** (9 workers of 1 thread)

    $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --check --workers 9
    $P -I tools/tuning_screen.py $S/joined_2p4h --score $S/start_2p4h.json --exe out/tuning/toyclim_screen --json out/tuning/screen_r1.json --workers 9

1024 sets in five constants (seed 20261230) and 16 single changes, 37 snapshots, every 8th longitude: fixed in the tool. Check missed (albedo beyond 0.005, a cloud effect beyond 2 W/m², or cloud water of one of the five scored sea areas beyond 5 %): one repair, then stop.

**3. Round 1** (at most 3 candidates, years 15 left out, 16 and 17 read; from the end of the start run, year 14; 3 × 3 threads, or 4 each if there are fewer)

    $P tools/tuning_rounds.py plan r1 ../tcm-wt-screen/out/tuning/screen_r1.json
    TUNING_SET=r1 nohup bash cases/bench/tuning/run.sh start > out/tuning/r1/start.log 2>&1 &

`plan` asks the limits tool once more whether the start run holds, and refuses without that. Read like step 1, each candidate with the same limits. Round 2 only if needed: the screen on the nearest candidate's joined years with `--start` (the score of the start run), then `plan r2`.
**Sets that round 1 already ran are left out of round 2** (question 445): both rounds draw the same 1024 sets (one seed) and start from the same restart, so the run would only be repeated. No other set takes the place. `plan r2` prints which were left out; the report of the round names them and says that their result of round 1 stands.

**4. Winner and start, three more years each, and the winner's T21 Earth** (4 + 4 + 1 threads)

    $P tools/tuning_rounds.py plan more LANE        # or `start`, if today's constants stay
    TUNING_SET=more nohup bash cases/bench/tuning/run.sh start > out/tuning/more/start.log 2>&1 &

**The T21 state with 2.4 h is there; nothing has to be computed for the start.** It is the run `t21_2p4h` of the start runs (years 13 to 18, ended on 31 December at 06:52, year 13 left out). It began from the end of year 12 of the T21 pair (`tcm-wt-veg/out/smooth-t21/2p4h/y12/restart`), with the energy repair set in its record. The winner's T21 Earth starts from the same state and is compared with the same years.

**5. Not prepared, because it needs the winner:** the coupled run (its December state has the 2.4 h and 15 min already, only the energy repair must be set in its record), the short planet runs, the 400/800 ppm pair.

## Threads, hours, end

| step | threads | hours |
|---|---|---|
| reading of the start run | 1 | 0.3 |
| check and screen | 9 | 0.3 to 0.6 (*estimated:* 22 s for 85 sets of one snapshot on the busy machine; the plan says 1 to 2) |
| round 1 | 9 | 6.5 to 8 (*estimated:* 1.8 h a year measured with 4 threads, about 2.2 to 2.6 with 3) |
| round 2, if needed | 9, then 8 | 6 to 7.5 |
| winner and start, winner at T21 | 9 | 7 to 8 (the T21 Earth is the longest, 1.1 to 1.9 h a year measured) |
| coupled run | 8 | 30 |
| 400/800 ppm pair | 8 | 14 |

About 60 h without round 2 and the planet runs. With the start run's end at about 12:50 on 31 December and no waiting: screen by about 14:00, round 1 done between 20:30 and 22:00, winner and start on 1 January in the morning, all of it on 3 January at the earliest; with the readings and the waiting between the steps more likely 4 January.
**The short planet runs go beside the coupled run** (question 445): 8 + 4 = 12 threads, nothing is left for the other lines. The coordinator is told a day before the coupled run starts.

## Tried
- `tools/tuning_rounds.py` and the run script with a stand-in for the model, in a copy of the folder: plan, refusals (start run did not hold, another screen, no plan), stop and go on, a changed constant, a changed checksum, all three sets. A candidate's case differs from the start run's in the five constants and the dates alone; the tool refuses anything else.
- The check of step 2 on the 12 h start run's joined years, as a rehearsal: passed (albedo −0.0005, clouds' sunlight −0.43, heat −0.51 W/m²; 19 s with one worker). It says nothing about the 2.4 h run.
- `/code-review` medium: five findings, all mended and tried again with the stand-in, not reviewed again: the start run's "holds" is now asked of the limits tool itself; only years marked as whole are gone on from; a failed `plan` leaves nothing behind; round 2 knows its screened candidate by the years it is made of; no set is run twice.
- *Not tried:* a candidate's case in the real program. By its source it checks step, smoothing, energy fixer, transport and sponge of a restart, not the cloud constants, and `r_liquid` is a key it knows.
