# Standing owner rules

Verbatim, as given by the owner on 2026-12-12 (saved by ruling 9 of the decision on question 32).
Later owner decisions on single points are in `docs/progress.md`; a later ruling wins where it
differs (P6b beyond criterion 1 got its go-ahead on 2026-12-12, question 32, ruling 5).

```text
STANDING OWNER RULES (2026-12-12, valid until withdrawn)

1. A criterion that fails after one diagnostic round, with its cause measured and
   lying outside the milestone's own code, is reported with the proposal "record
   as not met and close". Work on the next independent item starts at once; only
   the closing waits for the owner.
2. A failure blocks only if later milestones would build on a wrong number: a
   conservation error, a failed column or analytic test, a run that is not
   bitwise reproducible, or an instability.
3. May be built without asking, if it needs no run longer than one hour and
   changes no default: column tests and code of PV, the tools of P8, the world
   generator P10, the analytic tests of P6b.
4. Needs the owner: any change of a default, of a criterion's status, of SPEC.md;
   any run longer than 24 hours; P6b beyond criterion 1; P11.
5. No physics is Earth-only. A case file sets a key only if it describes the
   planet or the experiment.
6. Problems found on non-Earth cases are recorded and ranked, not fixed, until
   the owner picks from the list. Nothing is tuned on them.
7. No further Earth tuning before the coupled Earth gate of P6b, unless a row
   blocks a milestone.
8. One session writes in one working folder. A second session uses its own git
   worktree and branch, and states which files it will touch.
9. Every report states what was measured, what was only expected, and what was
   not done.
```
