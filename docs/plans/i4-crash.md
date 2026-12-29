# Why the 3000 K run of item 4 broke off (29 Dec 2026)
Diagnosis only: no default, limit or tuning changed, no verdict word, no wind read (question 389). The run (program aa0e175, T21, step 1200 s) went non-finite on day 137.7 of year 1.

## Written before each test
All tests: the same program, 1 thread, own folders in `out/info46_crash/`, one change each.
- **r0, the same run again** to day 136, to get a restart shortly before the end (the crashed run saved none).
- **r1, from r0 on**, nothing changed but output every 20 minutes. *Breaks off at the same step (9915):* the picture of its last hours is that of the lost run. *Doesn't:* r1 is no picture of it, and I say so.
- **b, step 600 s from day 0 to 150** (ordered). *Breaks off as well:* halving the step doesn't help. *Holds:* a shorter step may have helped, or the weather, which is another one after a few weeks, just missed the event. **Alone it proves neither.**
- **c:** chosen after r1, written here before it starts.
