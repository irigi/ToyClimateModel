# P10: plates with sub-cell edges, and the rules for G1b

Date: 2026-12-16. Branch `fable-plates-design`. Design plus a tested prototype of sections 2–4
(`crates/toyclim-terrain/src/plates/`). Sections 5–7 (G1b) are **design only: no code, no run**.

Scope is that of `p10-tectonic-history.md` (accepted 2026-12-13). Section 9 lists where the method differs
from that plan's text; it needs the owner. Marks: **[source]** = a number from memory that must be
replaced from a read paper before it is coded; **[choice]** = a numerical choice, not physics.

## 1. Why rows 9 and 11 could not both be met by G1a

In `history`, a plate's extent is a set of whole grid cells. Two things follow.

1. **The ridge has no position.** In row 11 a plate moves 0.005 rad per step at the equator, and cells are up to
   0.037 rad apart (level 5), so most steps open a strip far narrower than a cell. The rules see it only when the centre
   of a world cell happens to lie in no owned plate cell. Where the ridge was between two such events is
   lost, so it wanders, and crust is dated by the moment a hole was noticed.
2. **Rotated copies of a grid do not match cell for cell.** One plate cell can be nearest to two world
   cells and another to none. "Who owns this world cell" and "which plate cells exist" are therefore two
   different questions with one answer stored.

Each fix of question 52 moved the error between the rows: claiming plate cells early keeps the ridge in
place (row 11 from 42 to 26 cells) but the claims of two plates are then not complementary, and the gap and
overlap rounds chase each other (row 9: 6 ownerless cells). More rules on whole cells will not end this.

## 2. The method

**State.** Each plate keeps, on its own rotating copy of the grid:

| Field | Meaning |
|---|---|
| `axes` | the rotation (images of the three axes) |
| `psi[k]` | signed distance [rad] from cell k to the plate's own edge; negative inside; capped at ±3 edges |
| `crust[k]` | continental or oceanic, thickness, `made` = the time it was made (not an age, so nothing drifts) |

and the history keeps, for each pair of plates that converges, which one is on top (`upper`).

**One step.** All of 2–5 read only the state before them, so threads cannot change the result.

1. Rotate every plate. Nothing on its grid changes: rigid motion is exact.
2. For every plate cell within the band, read the other plates' ψ there (linear in a grid triangle).
3. Decide or keep the upper plate of each converging pair (below).
4. New edge function F_p(k) = the largest over the other plates q of
   - ψ_p + ψ_q > 0 (a gap of that width): (ψ_p − ψ_q)/2. The edge goes to the middle of the opening.
   - ψ_p + ψ_q < 0 (an overlap): ψ_p if p is on top, −ψ_q if it is below.
   - |ψ_p + ψ_q| < 1e-10 rad: ψ_p. Plates that move together keep their edge bit for bit.
5. Renew the distances: cells of triangles crossed by F = 0 keep F, so an edge that did not move is not
   touched; other cells in the band get their distance to the line F = 0; the rest get the cap.
6. Cells whose ψ went from + to − were passed by a spreading edge: new ocean crust, `made` = the moment of
   the crossing, linear within the step. Cells whose ψ went from − to + went under: booked.

F_p = −F_q for a pair, so one edge serves both plates and neither gap nor overlap is left beyond the interpolation error.

**Owner of a world cell** = the plate with the smallest ψ there. There is always exactly one. Because that
alone would make row 9 empty, the test also limits the disagreement of the two plates about their
edge to half a cell.

**The upper plate.** Continental crust is above oceanic, cell by cell. Otherwise one answer holds for the whole
pair: the plate whose crust is younger on average where they first overlap, until they no longer
converge anywhere. *Found in the prototype:* deciding cell by cell from the age makes plates grow through
each other like fingers where old and young crust alternate along the edge (overlap of 1.5 cells after 110 Myr).

## 3. What the prototype measured

Tolerances of the rows are those of `history::tests`, unchanged. The largest age error is given as a fraction of the allowed one.

| Row | Set-up | Result |
|---|---|---|
| 8 | one plate, full circle in 360 steps | ψ and crust bitwise unchanged, centres within 1e-12: **pass** |
| 11 | the original test (level 5, 665 cells) | 0 cells over, worst 0.65; 0.77 if the first edge is drawn from whole cells: **pass** (before: 42 over, worst 2.06) |
| 11 | ridge oblique to the motion, levels 4 / 5 | 0 over, worst 0.86 / 0.78 |
| 11 | one plate at rest, so the ridge moves | 0 over, worst 0.61 / 0.58 |
| 11 | two unrelated poles | 0 over, worst 0.62 / 0.68 |
| 11 | three plates, triple junction | 0 over, worst 0.63 / 0.57; edge within 0.17 of a cell of the exact place |
| 9 | at every step of all runs above and below (wandering: every 10th) | one owner per cell, areas to 1e-12, crust cells within 1 % of the sphere: **pass** |
| 9 | the original three plates, 400 Myr | widest gap 0.06, overlap 0.07 of a cell edge (limit 0.5) |
| 9 | eight wandering plates with continents, ten seeds, 400 Myr, level 4 | widest gap 0.24, overlap 0.19 |
| 9 | the same, seed 11, 1000 Myr, level 5 | widest gap 0.16, overlap 0.38 |
| – | closing ocean, before contact | consumed 0.976 and made 1.026 of the exact areas; continental volume bitwise unchanged |
| 12 | restart after 50 of 100 steps; 1 and 8 threads | bitwise: **pass** |

Rows 9 and 11 are checked in the same runs with the same constants; nothing was adjusted per geometry. Two faults were found by the tests and corrected on the
way: round-off at a cell centre lying exactly on an edge (`REST`, `INSIDE_EDGES`), and the choice of the upper plate per cell (section 2).

**Cost** (one core, machine shared with climate runs, with a check every tenth step): level 5 (10 242 cells) 0.07 s per step; level 7
(163 842 cells, 8 plates) 0.44 s per step. At level 7 and 0.25 Myr per step, 1 Gyr is 4000 steps, so **about half an hour (estimated, not run)**,
against row 14's ten hours. Only 10 Myr were run at level 7.

**Not tested:** collisions beyond removing and booking the lower crust; plates splitting or joining; 1 Gyr at level 7; more than 8 plates; ages at ridges after the motion has changed.

## 4. Limits of the method

- A plate or a strait narrower than about one cell (60–70 km at level 7) disappears. Its area goes to its neighbours.
- Each renewal of a *moving* edge straightens it by about h²κ/8 (h the cell edge, κ the edge's curvature).
  Estimated, not measured: at level 7 about 0.07 km per step for a curve of 1 rad radius, so of the order of
  100 km per Gyr. Edges fixed to the upper plate are not renewed and do not straighten.
- Steps must not exceed `longest_step()` (half a cell for the fastest plate).
- A pair has one polarity. Two separate trenches of the same pair cannot dip in opposite directions, unless a
  continent decides one of them.
- Where three edges meet within a cell, the position is only known to about a fifth of a cell (0.17 measured).

## 5. G1b: the events

Build in this order, one PR each, tests first. All tests run at level 4 or 5 with dt chosen by `longest_step()`.

### 5.1 Pieces and plates (first, everything else uses it)

Call what section 2 describes a **piece**. A **plate** is a group of pieces with the same pole and speed.

- *Joining* = give two pieces the same motion. No crust is resampled. Their common edge **is** the recorded suture.
  It is held by the **first** piece (the lower id, which never changes); the later piece takes its complement,
  −ψ of the first (owner, question 102, 2026-12-17). The two pieces read the edge through different grids; were both
  to move it, the two readings would drift apart (built first that way: an overlap of 0.505 of an edge after 360
  Myr). Only a gap wider than half a cell edge (new sea floor at the end of a suture, a gap from before the join) is
  shared as at a ridge. Measured on ten seeds not used while writing the rule (101–110, eight plates, level 4,
  1 Gyr): row 9 at most 0.211 / 0.273 of an edge; 5 cells change side in 3.0 million suture cells × steps. A
  continental cell of the later piece that changes side is booked as a collision deposit on the first piece.
  0–3 oceanic cells per world end up enclosed by continent at a suture; they are counted
  (`enclosed_ocean_cells`), not filled, which would make crust.
- *Splitting* = cut a piece in two, or let two pieces of a plate part along their suture.
- A piece with no cell inside is deleted; ids are never reused.
- If the number of pieces passes a limit (24 **[choice]**), merge the smallest oceanic piece into its plate-mate by
  nearest-cell copying. This is the only resampling; count it and book the volume difference.

*Tests.* (a) Two pieces of one plate for 1000 steps on a wandering pole: crust, edge and budget unchanged. (b) Joining at step 50
then splitting at step 100 along the suture gives back the same two sets of cells.

### 5.2 Collision and mountain belts

When step 6 removes a **continental** cell of piece b under continental piece a, do not book its volume as lost:

1. V = area × thickness. Receivers: continental cells of a within W_belt of the point (150 km, **assumption, no
   source**; a setting),
   weighted by (1 − d/W_belt); if none, the nearest continental cell of a.
2. Raise their thickness by share × V / their area. If a cell would pass h_max (72 km, the thickest crust from
   seismic refraction, Tibetan Plateau: Christensen & Mooney 1995, p. 9763), the rest goes to
   cells farther out (double W_belt, repeat). Never drop any volume.
3. Set `belt` (time of the last mountain building) to now on the receivers.
4. Add the removed width to the pair's `shortening`.

**The stop.** Without one, a continent is swallowed whole (prototype: a third of two 20° continents, 25 Myr after contact).
When `shortening` along the contact exceeds S_join (500 km, **assumption, no source**; a setting), or at least half of the pair's
converging edge is continental on both sides, the two plates are joined (5.1) and the group gets a new motion: the
area-weighted mean of the two angular velocity vectors.

*Tests.* (a) Two discs collide: total continental volume constant to 1e-9 relative at every step (row 10). (b) They join;
afterwards no volume moves. (c) Highest thickness lies within W_belt of the suture and never above h_max.
(d) Joining happens within one step of the S_join crossing, computed from the closing speed.

### 5.3 Decay of belts

For continental cells with h > h_ref (the mean continental thickness of the world's start):
h ← h_ref + (h − h_ref) exp(−dt/τ), τ = 100 Myr (owner, 2026-12-17). Book the loss as `eroded`. The formula is exact,
so it does not depend on dt.

Source, **second-hand**: Baldwin, Whipple & Tucker (2003, J. Geophys. Res. 108(B3), 2158, doi:10.1029/2001JB000550,
p. ETG 7-2, para. 3) quote Pazzaglia & Brandon (1996): a global average decay timescale of 69 Myr, including isostatic
compensation, "effectively a topographic half-life" of an exponential decline of mean elevation. As a half-life, τ =
69 / ln 2 = 99.5 Myr, rounded to 100. Were 69 Myr an e-folding time, τ would be 69 Myr; Pazzaglia & Brandon (1996)
was not read. The value is for Earth's climate: τ stays a setting of each world (`belt_decay_myr`), and a dry planet
would need a longer time (para. 4 of the same paper cites longer timescales in arid regions).

*Tests.* (a) After one τ the excess is 1/e to 1e-12, with dt = 1 and dt = 5 Myr alike, for the default τ and 150 Myr. (b) volume + eroded constant to 1e-9.

### 5.4 Small blocks and islands

A small continental block on a plate that goes under an oceanic one would, by the ranking, act as the upper plate at that spot
and make a finger. So: every 10 steps label the connected continental areas of each piece; an area below A_block
(0.3 million km² **[source]**) is **cargo**. Cargo does not count as continental in the ranking. When its cells go under, 5.2 applies with
receivers the nearest cells of the upper piece within W_belt, of any type; an oceanic receiver becomes continental
when its thickness passes h_cont (5.5). The shortening of cargo does not count towards joining.

*Tests.* (a) A 5°-disc on a subducting plate: its volume is afterwards on the upper plate to 1e-9. (b) The widest overlap
stays under half a cell throughout (the finger test).

### 5.5 Volcanic arcs

Each **oceanic** cell that goes under at point x adds V_arc = its area × y to the upper piece, with y the thickness of
magma per area subducted (about 0.5 km **[source]**: derive it from a published arc growth rate per trench length and the convergence rate).
Receiver: among the upper piece's cells within 1.5 d_arc of x, the one whose ψ is nearest to −d_arc (d_arc = 170 km **[source]**);
ties, the lower index. An oceanic cell becomes continental when its thickness passes h_cont (20 km **[source]**). Book as `arc`.
d_arc must be inside the band: check it when the history is built (3 edges is about 200 km at level 7; at level 5 raise the cap or use 2 edges).

*Tests.* (a) Straight trench, constant convergence v for time T: arc volume = v T L y within 5 %. (b) The crest is at d_arc ± one
cell. (c) `arc` in the budget equals the volume added to 1e-9.

### 5.6 Rifting

Every 10 Myr, for every plate with continental area above A_rift (a third of all continental crust **[choice]**) that
has been assembled longer than T_rift (150 Myr **[source]**), draw from the seeded generator whether it splits (mean waiting time
100 Myr **[source]**). Path:

1. If a suture crosses the continent, part the plate there: all pieces on one side of the suture against the rest.
2. Otherwise cut the largest piece with a great circle through its centre of continental area, of the direction (of 18 tried)
   with the least continental crust thickness along it; add seeded noise of 2–4 cells with a correlation length of about 10 cells.
3. With g the signed distance to the path: ψ_a = max(ψ, g), ψ_b = max(ψ, −g); both halves keep `axes`; each crust cell goes to the
   half where it is inside. Shift g by 2e-3 edges where |g| is smaller than that, so that no cell falls between.

Then the halves move apart: opposite angular velocities about a pole 90° from the path's centre, on the path's great circle.
Rifted margins are not thinned in G1b; G2 draws the shelf. *Likely wish later:* stretched margins.

*Tests.* (a) Crust cells before = cells of both halves after, none twice, volume bitwise. (b) 20 Myr later row 11 holds on the new
ridge. (c) With a suture present the split follows it exactly.

### 5.6a What a prototype of 5.6 and 5.8 showed (Fable, 2026-12-17, branch `fable-plates-rift`)

`plates/rift.rs` and the ignored test `worlds_with_rifts`. **Prototype, not accepted code.** Three rules of this design were wrong:

1. **The half-edge rule of 5.2 welds plates at once.** In the first three generated worlds 3–5 of 8 plates were joined within 3.4 Myr, after 2–92 km of
   shortening. Rule removed.
2. **Shortening must be averaged over the whole converging edge of the pair** (closing speed summed over the continental contact, divided by *all* cells of the
   edge). Averaged over the contact only, a contact of one cell welds two large plates, and they must be split again: 20–28 joins per Gyr, now 11–22.
3. **Overflow past h_max.** Doubling W without end either fills the whole continent or, on a small scrap, piles crust up to 80 km high. Beyond
   4 W_belt the rest becomes new margin: the ocean cells nearest to the point turn continental at the reference thickness (booked as `turned`); if the piece is
   full, the margins of the plate's other pieces, then of the nearest.

Splitting: all pieces of the plate are cut by one function g, so a plate of many pieces needs no special case. To keep five plates, 12 random points × 18
directions are tried and the path with the least continental crust is taken.

Level 5, 1 Gyr, 8 plates, continental area 0.41 at the start, seeds 2 / 3 / 201, final rules:

| | 2 | 3 | 201 |
|---|---|---|---|
| Widest gap / overlap (limit 0.5) | 0.18 / 0.19 | 0.22 / 0.25 | 0.24 / **0.52** |
| Cover off by (limit 0.01) | 0.006 | 0.008 | 0.006 |
| Fewest plates / most pieces | 4 / 29 | 3 / 38 | 4 / 57 |
| Joins / splits | 14 / 12 | 21 / 20 | 22 / 21 |
| Mean age of sea floor at the end, Myr | 200 | 187 | 174 |
| Highest land at the end, km | 5.6 | 5.1 | 7.5 |
| Wall time, 3 threads | 64 s | 78 s | 118 s |

Open:

- Seed 201 misses row 9 by a little, with 57 pieces. The number of pieces grows with every split of a plate of many pieces. Merging small
  *continental* pieces by nearest-cell copying was tried and **fails** (a cell without crust, overlap 1.84, cover off by 0.02): do not repeat it as is.
- Nearly all splits are made to keep the number of plates, at once after a join. 5.6's own draw is rare. Splits along sutures (5.6, item 1) are not built.
- Continental area falls from 0.41 to 0.32–0.35 in 1 Gyr, because nothing makes new continent before 5.5 (arcs). When it comes near the land target, the sea
  level falls below all continents and the whole land stands high (seed 201). The target needs a margin of continental area, about as on Earth (0.40 against 0.29, from memory).
- Sea floor is too old (Earth's mean is about 64 Myr, Seton et al. 2020, from memory): speeds and plate number to be set from the sources.
- `two_discs_collide` and `closing_ocean` fail only because their volume sum leaves out `turned`; the time of the join also follows rule 2.
- Net rotation (5.8) is not removed.

### 5.7 Hotspots

N points fixed in the world frame. Each step adds volume r·dt (r **[source]**) to the crust cell above, on whichever plate it is. An island's height
comes from isostasy of its extra thickness on sea floor that sinks with age, so chains sink by themselves. Book as `plume`.

*Tests.* (a) One plate at constant speed: the chain's cells have `made` unchanged, and the distance of each volcano from the point = speed × time since
it formed, within a cell. (b) `plume` = N r T to 1e-9.

### 5.8 Plate motions

Each plate draws a pole and a speed (1–10 cm per year **[source]**, continental plates slower **[source]**) that it keeps for a drawn time (50–100 Myr **[source]**),
redrawn at a join or a split. Then remove the net rotation: with A = Σ area, solve for Ω₀ such that Σ_w area (x × ((Ω_owner − Ω₀) × x)) = 0
(a 3 × 3 system), and subtract Ω₀ from all plates. If fewer than 5 plates remain, split the largest oceanic one as in 5.6
(so the planet does not seize up).

*Tests.* (a) Net rotation after the correction < 1e-12 rad/Myr. (b) Ten seeds, 1 Gyr: never fewer than 4 plates, cover as in row 9.

## 6. Elevation and sea level

Move `continental_elevation`, `sea_level` and the ocean volume of PR #45 to this module unchanged in value. One addition: ocean crust thicker
than 7.1 km (arcs, hotspots) stands higher by (h − 7.1 km) (ρ_m − ρ_o)/(ρ_m − ρ_w) while under water.

## 7. Crust budget (row 10)

At every step: continental volume = start + `arc` (cells turned continental bring their whole thickness) + `plume` on continents − `eroded`,
to 1e-9 relative over 1 Gyr. Sum in cell order on one thread. Build this check first; run it in every test of section 5.

The state of the random generator must go into the save, or a restarted history draws different events (row 12).

## 8. Order of work for Opus

| PR | Content | Done when |
|---|---|---|
| A | Prototype reviewed; isostasy and sea level moved onto it; rows 2, 8, 9, 11, 12 in one suite; `history` removed | all five rows pass, tolerances unchanged |
| B | 5.1, and the budget check of section 7 | tests of 5.1 |
| C | 5.2, 5.3 | rows 10 and the tests |
| D | 5.4, 5.5 | tests |
| E | 5.6, 5.8 | tests; 1 Gyr for ten seeds |
| F | 5.7; records of row 13, with figures | figures opened and described |
| G | `toyclim world generate`: a moment written as a world through the G3a import path | a generated world runs at T21 for one year |

PR G can come directly after C with simple worlds, to see a first climate early.

### If something fails

| Symptom | Likely cause | What to do |
|---|---|---|
| Overlap over half a cell, growing | the two plates choose different upper plates | print `above` from both sides at the spot; every input must come from the world cell, not from the asking cell |
| Young crust strips along a transform or trench | an edge trembling across cell centres | check that the opening per step is real; raise `KEEP_EDGES` before anything else; do not raise the age tolerance |
| Continental volume jumps | a cell revived or cut in the dead zone near the edge | compare `inside()` in the budget and in the event; both must use the same line |
| Edge drifts though both plates move together | motions differ by round-off | pieces of a plate must use the same `pole` and `omega` values, set once |
| A continent is swallowed | joining too late | look at `shortening`; do not delete volume |
| History depends on threads | a sum over a thread's own cells | sum in cell order after the parallel part |
| Too slow | reading ψ far from edges | keep a list of band cells instead of scanning all cells |

**Stop and report** if a row can only be met by a changed tolerance, or if two rounds of fixes on one symptom fail.

## 9. For the owner

1. **Adopt this method in place of the whole-cell rules of plan §5.1?** Same scope and the same rows. The text "new ocean crust … given to the nearer plate" becomes
   "half to each side".
2. **The upper plate is chosen per pair,** not per cell ("older ocean crust under younger", §5.1), for the reason in section 2.
3. SPEC.md P10 needs no change of rows. *Proposal:* add to G1a "plate extents as signed distance to the edge".

## 10. Sources

Read for G1a: Parsons & Sclater (1977) (`docs/papers/g1a.md`). Read for G1b: Christensen & Mooney (1995) (h_max, 5.2);
Baldwin, Whipple & Tucker (2003) para. 3–4 (τ, 5.3, quoting Pazzaglia & Brandon 1996 second-hand). **No other paper was
read for this design.** The edge function is an implicit-surface (level-set)
technique in general use; no source was consulted. To read before coding the **[source]** values:
collision shortening and belt width; largest crust thickness (Christensen & Mooney 1995 is in `out/papers`); decay time of belts; arc–trench distance and
arc growth rate; hotspot volume rate; plate speeds and their duration (Bird 2003; Müller et al. 2008); supercontinent period; Cortial et al. (2019) for comparison.
