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

*Changed 2026-12-18 (owner's ruling "seed 310, option (b)").* The owner is the piece with the smallest ψ **among those
with crust within two rings of the cell**; only when none has, the smallest ψ, and the cell counts as shown without crust
(`filled`, which row 9's check requires to be 0). A piece whose edge passes a gap cell with no crust behind it has
nothing to show there: on seed 310 at 412.5 Myr piece 0 kept one cell with crust just above the inside line (ψ ≈ −0.001
edge, never inside) and so the lowest ψ in a gap of 0.04 edge, with no inside crust within two rings. Where the piece
lowest in ψ has crust, which was every cell of every run before, nothing changes.

*Row 9's cover, changed 2026-12-17 (owner's ruling on question 103, PR E1).* The check "the crust cells of all
pieces sum to 4π within 1 %" counted whole cells of each piece's own grid with ψ < 0. Edges often pass just
beside a node, more often just outside (seed 103 at 450 Myr: 138 own-grid cells 0–0.1 edge outside, 80 within
0–0.1 inside), so that count is too low where edges are long (seed 103 of the suture test: 0.9888 at 450 Myr).
It is replaced by three checks at every checked step: the area enclosed by the pieces' edge lines (ψ = 0
interpolated linearly in each grid triangle) is the sphere within 1 %; world cells with no piece cover less than
1 %; world cells with more than one piece cover less than 1 %, checked apart from the holes so that the two cannot
cancel. The rest of row 9 is unchanged (one owner; owned areas sum to 4π to 1e-12; gap and overlap ≤ 0.5 edge);
the whole-cell count is still printed, as information. Measured with rulings 1–3 (all plate tests, ten suture
seeds 101–110, wandering seeds 11–20): inside the lines 0.9978–1.0024, holes ≤ 0.0074, doubles ≤ 0.0084 (seed
101), whole cells ≥ 0.9888. Sutures are not recomputed to remove the bias (owner, option (b) not taken).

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

**Known limitation (owner, 2026-12-29): the land stands too high.** On seed 1 the share of land below 500 m falls from 43 % at
5 Myr to 10 % at 100 Myr, 3 % at 250 Myr and 5 % at 500 Myr; Earth has 53 % (tiles of one world, ETOPO by area). Continents
shrink while the world keeps its water, which lies in old, deep basins (diagnosis in `docs/progress.md`, "Step 4: diagnosis, high
land with Earth's water"). Fine relief cannot cure it, because it keeps the cells' means. Opening the plate rules for it is a
later piece of its own, priced after checkpoint C of `docs/plans/world-side-line.md` (branch `world-side-line-plan`).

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
   cells farther out (2 W_belt, then 4 W_belt). What does not fit within 4 W_belt becomes new continental margin: the
   ocean cells (thinner than h_ref / 2) nearest to the point turn continental at h_ref, and cells made as new margin or
   arc (0.742 h_ref, 5.5a) that the overflow reaches are filled to h_ref too (PR F1: left thinner inside the overflow
   they were pits 1.6 km deep; making the overflow itself 0.742 h_ref thick instead gave so many cells of one height
   that row 2 failed on seed 301); their own crust booked as `turned`;
   a full piece passes the rest to the other pieces of its plate, then to the nearest (owner's ruling 3, 2026-12-17).
   Continental cells left at most h_ref / 2 thick by an earlier overflow (its last cell takes only the rest) are filled
   before new ocean is turned: without this, generated worlds kept 13 % of their continental cells 7–20 km thick, specks
   of sea inside the continents (found in the worlds of PR E2, 2026-12-17).
   Nothing is piled above h_max (the only exception, no ocean cell left on the sphere, is counted). Never drop any volume.
3. Set `belt` (time of the last mountain building) to now on the receivers.
4. Add to the pair's `shortening` the step times the closing speed summed over the continental contact, divided by
   the number of cells of the pair's **whole converging edge** (owner's ruling 2, 2026-12-17: a contact of one cell
   does not weld two large plates).

**The stop.** Without one, a continent is swallowed whole (prototype: a third of two 20° continents, 25 Myr after contact).
When `shortening` exceeds S_join (500 km, **assumption, no source**; a setting), the two plates are joined (5.1) and the
group gets a new motion: the area-weighted mean of the two angular velocity vectors. *The half-edge rule (join when half
of the converging edge is continent on continent) was removed by the owner on 2026-12-17 (ruling 1): it joined 3–5 of 8
plates in the first 3.4 Myr of generated worlds (prototype of 2026-12-17, branch `fable-plates-rift`).*

*Tests.* (a) Two discs collide: total continental volume constant to 1e-9 relative at every step (row 10). (b) They join;
afterwards no volume moves. (c) Highest thickness lies within W_belt of the suture and never above h_max.
(d) Joining happens within one step of the S_join crossing, the shortening integrated in the test from each step's
contact by rule 2. Measured (level 5, discs closing at 0.02 rad/Myr): contact at 53 Myr, joined at 79 Myr (79 expected);
moved 0.39 of the volume, turned 0.09, eroded 0.11; thickest 45.9 km at 227 km from the suture; nothing above h_max.

### 5.3 Decay of belts

For continental cells thicker than their own rest thickness h_rest (owner's ruling 4 of 2026-12-17, 5.5a: the cell's
starting thickness, or the thickness it was made at; h_ref, the mean continental thickness of the world's start, when
unknown): h ← h_rest + (h − h_rest) exp(−dt/τ), τ = 100 Myr (owner, 2026-12-17). A share of the loss is laid down as new
margin (5.5a: a partial deposit not on an ocean cell enclosed by continent, so that it does not become a pit); the
rest is booked as `eroded`. The formula is exact, so it does not depend on dt. *Before ruling 4 every
cell decayed to the one h_ref, and old continents became one flat plateau (owner's prototype, 2026-12-17).*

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

Each **oceanic** cell that goes under a piece q at point x adds its area × y of magma to q, with y the thickness of magma
per area subducted (5.5a: 0.847 km). The magma arrives when the sunk crust is dropped, half an edge beyond the line
(`KEEP_EDGES`): a cell remembers the piece it went under (`PlateCrust::under`), and the mark is cleared if the edge
passes back over it, so an edge trembling about a cell feeds no arc (found while building: feeding at the crossing gave
1.17 × the net subducted area). Receiver: among q's cells inside within 1.5 d_arc of x, the one whose ψ is nearest to
−d_arc (d_arc = 150 km: Stern & Scholl 2010, p. 11, a mature arc lies "100–200 km from the trench"); ties, the lower
index; if none lies that near (cells of level 5 are 260 km wide), the nearest cell inside within 1.5 d_arc + 2 cell
widths; if none (the piece moved away while the crust was kept), the magma is not added. Magma above h_max, or with no
receiver, is not added and is counted (`arc_capped`; review of PR F1). An oceanic cell becomes continental when it reaches the thickness of new margin
(h_cont = `margin_thickness` × h_ref = 30.4 km, extended crust, 5.5a; it is also its rest thickness); its magma is then
booked as `arc` and its ocean crust (7.1 km) as `turned`. Magma on ocean cells is counted as made (`arc_made`) but is
continental only once its cell turns; if the cell goes under first, the magma goes with it. d_arc lies well inside the
band (3 edges).

*Tests* (`crust_tests::arc_of_a_straight_trench`, level 5, convergence 0.04 rad/Myr for 50 Myr, test yield 300 m).
(a) Arc volume = y × the swept lune within 5 %: measured 0.975 (the trench lags the lune by about a cell). (b) The crest is
at d_arc ± one cell: ψ −0.0203 rad against −0.0235 (one cell 0.0413). (c) `arc` equals the volume added to 1e-9.

*Since PR 2 of question 107:* the magma on sea floor that goes under is not all lost: 0.88 of it is accreted to the upper
piece as new margin (5.5a, "Accretion of sunk arcs").

### 5.5a The crust budget: arc yield, eroded crust at margins, new margin (PR F1, derivation before code)

Owner's rulings of 2026-12-17 (after PR E2): eroded crust is not simply lost, a share goes to the continental margins and
the rest is lost at trenches; the share and the arc yield come from published budgets (the prototype's 0.5 and 500 m were
test values, not to be chosen to reach 0.41); new margin is extended crust; each cell decays to its own rest thickness.
Papers read (in `out/papers`): Clift, Vannucchi & Morgan (2009), Earth-Sci. Rev. 97, 80–104,
doi:10.1016/j.earscirev.2009.10.003; Clift & Vannucchi (2004), Rev. Geophys. 42, RG2001, doi:10.1029/2003RG000127;
Stern & Scholl (2010), Int. Geol. Rev. 52, 1–31, doi:10.1080/00206810903332322; Christensen & Mooney (1995), JGR 100,
9761–9788.

*Arc yield y (magma thickness per area of ocean floor subducted).* The papers give a global arc rate or a rate per km of
trench; y = rate / area subducted. Area subducted = area made at ridges, 0.108 m²/s = 3.41 km²/a (Bird 2003); with
43 000 km of convergent margin (Stern & Scholl 2010, p. 15) the mean convergence is 79 km/Myr.

| source | arc rate | y |
|---|---|---|
| Clift et al. 2009, abstract and Table 8: arcs needed to keep the crust constant | 3.8 km³/a (94 km³/Myr/km) | 1.11 km (1.19 per km of trench) |
| Clift et al. 2009, abstract: lower bound if the crust is shrinking | 2.0 km³/a (50 km³/Myr/km) | 0.59 km |
| Clift & Vannucchi 2004, abstract and §13: required average | 90–91 km³/Myr/km | 1.14 km |
| Stern & Scholl 2010, after Scholl & von Huene 2009: juvenile crust at convergent margins | 2.7 km³/a | 0.79 km |
| Stern & Scholl 2010, Fig. 3: oceanic 1.5 + continental arcs 1.0 | 2.5 km³/a | 0.73 km |

They agree within a factor of 2 (0.59–1.19 km). **Owner's ruling of 2026-12-17 (after this table):** use Clift et al.
(2009) Table 1 directly. Its 32 trenches (40 225 km) subduct 2.889 million km²/Myr, make 3.779 million km³/Myr of arc
magma and erode 1.332 million km³/Myr of forearc (sums checked here). Gross yield 3.779 / 2.889 = **1.308 km** (0.692 at
the 2.0 km³/a low end). The paper's magmatic column is the global rate needed for a steady crust, spread over the
trenches in proportion to convergence (as in Clift & Vannucchi 2004, Table 1 note), not a measured rate per arc.

*Gross or net of forearc erosion.* The model has **no forearc erosion, no delamination and no subduction of passive
margins in collisions** (Clift's Table 8: 1.35, 1.1 and 0.43 km³/a; weathering, 0.4, is missing too), and no oceanic
plateaus (+1.1; hotspots come in 5.7). Its only sink is the decay (5.3) less what is laid down at margins. In Clift's
budget the gross arc rate balances all sinks; the forearc erosion is removed at the same trenches, per area subducted,
by the same subduction. Without it a gross yield would make every trench a net source that on Earth it is not. **The
model uses the yield net of forearc erosion: (3.779 − 1.332) / 2.889 = 0.847 km.** Delamination is taken as part of the
decay (it thins thickened crust, as the decay does), so it is not netted here. The gross 1.308 km is reported as a
sensitivity run.

*Share of eroded crust kept at margins, f_margin* (question 106, resolved by the owner's ruling: about a tenth, from
Clift et al. 2009). The papers below disagree by more than 2×; the owner took Clift's closed global budget:
**f_margin = 1 − 1.65 / 1.8 = 0.083** of what the decay removes.

| source | statement | f_margin of the export | of the decay (export + delamination) |
|---|---|---|---|
| Clift et al. 2009, abstract | export 1.8 km³/a, sediment subduction 1.65 km³/a | 0.08 | 0.05 |
| Clift et al. 2009, abstract | sediment accreted to active margins ≈ 0.3 km³/a | 0.17 | 0.10 |
| Clift & Vannucchi 2004, paragraph [39] | "only 7–37 % of the sediment reaching the trenches" is accreted; at accretionary margins "typically 83 %" subducted | 0.07–0.37 (0.17 typical) | — |
| Stern & Scholl 2010, p. 15 | accretionary bodies "sequester approximately 70 % of all sediments entering subduction zones" | ≈ 0.7 | — |

The laid-down crust goes to the piece's own ocean cells nearest to the cell that lost most in the step, as new margin
(`accrete_to`); what finds no ocean cell is lost. Booked: `eroded` (lost), `returned` (laid down or held).

*New margin thickness.* Christensen & Mooney (1995), Table 3 and abstract: extended crust 30.5 ± 5.3 km, the global mean
41.1 km; new margin = 30.5 / 41.1 = **0.742** of h_ref (owner's ruling 3). Arcs in the same table: 38.7 ± 9.6 km.

*Rest thickness (owner's ruling 4).* Each continental cell decays toward its own rest thickness (5.3): its starting
thickness, or the thickness it was made at (new margin of eroded crust and arc cells: 0.742 h_ref; collision overflow,
and margin or arc it reaches: h_ref). No cell is ever below its rest (whole cells, below). *Basins* (owner's ruling 2 of
question 112): the laid-down share is sediment and fills the piece's enclosed low cells first (`fill_basins`: continental,
every neighbour continental in the world, on this piece or the piece over it, as the pit check sees it, and thinner
than all of them), joined over the piece's land to the cell that lost most (never across the sea), nearest to it first, up to
the lowest of the neighbours' thickness or rest; that becomes the cell's rest (sediment turned crust: an *assumption*, so
that the decay does not take the fill away again); the rest of the share goes to the coast. Seed 303 of the acceptance
had 12 pits of 3459 (10 of them start band cells, 23–30 km, enclosed by collision crust at h_ref) against the check's
6.9. Tests (`crust_tests::decay_to_own_rest_thickness`): volume conserved to 1e-9; cells at rest bitwise unchanged but
the low cells filled (9 on the test's continent, whose thickness has a valley along the equator); cells 10 km above
their rest come back within 0.45 m of their own start after 10 τ; the laid-down share is 0.0830.

*Sea floor turned continental is a source* (`turned`: the ocean crust, up to 7.1 km, of every cell that becomes
continental; magma it carried counts as `arc`). Split by cause (`turned_by`): collision crust beyond the belt (5.2), eroded
crust laid down at margins, arcs. **Is it justified?** Not as it stands. Clift's budget has no source of this kind: the
nearest is the accretion of oceanic plateaus (≤ 1.1 km³/a), and collisions *destroy* passive-margin crust (0.43 km³/a),
while here a collision's overflow makes continental crust out of 7.1 km of ocean crust per cell. A sediment wedge laid on
sea floor also leaves oceanic crust beneath it, not continental. For arcs it is small and nearly right (Clift et al.
2009: oceanic arcs are rarely built on older ocean crust, so their whole thickness is magma). **Correction, adopted by the
owner (ruling 4 of question 107, PR 2):** a cell turned by collision overflow, by a margin or by an accreted arc keeps no
ocean crust as continental (`Plates::strip_ocean`): only the arc magma on it stays (booked as `arc`), and the deposit
fills it to its rest thickness. `turned` now comes only from arcs that build a cell up to the margin thickness (5.5);
the area turned by any cause is counted (`turned_area`). **Whole cells (owner's ruling 1 of question 113).** A cell is sea floor or continental, never in between: `accrete_to`
turns (or raises, or fills an unfinished cell of an old save) the cell nearest to the deposit's point only when the
volume for its full rest thickness is there. What is too little for the next cell is held on the piece at that coast
cell (a `Pending` entry, `pending.rs`). **Held crust is pooled per plate and per continuous coast** (owner's ruling 1
of 2026-12-18, "#89 merged"; an *assumption*: sediment moves along a coast, no published distance, and the rule has no
distance). An entry is held at one coast cell: the one reached first over the sea from the cell it was short for. The
entries on one coastline of a piece (sea-floor cells next to its land, of any thickness, joined to each other) form one
pool; when the pool holds a whole cell, the cell is made, `margin_thickness` h_ref thick, at the coast cell that takes
margin nearest to the coast cell that received the most since the last cell (the sum of the entries there; what was left
over from the last cell is not counted as received), and what is left is held next to it. The plate of the ruling is a
piece here (each piece has its own cells), recorded as a question for the owner. Once a step every entry is settled: one
whose cell is no longer a coast cell (its coast went under, collided, was cut off, or was built on), or whose coastline
has no cell that takes margin (sea floor thicker than h/2, as a plume's: no cell can be made there), moves to the coast
cell of a coastline with such a cell reached first over the sea (an *assumption* beyond the ruling: the crust stays on
its plate, and its own coast no longer exists or cannot be built on); when none is so reached (a pocket of sea floor
closed by land), it walks over the piece's land (an *assumption*: rivers carry it out). Then a pool that holds a whole
cell makes it. The closed pocket was found in world 5 at 500 Myr: one cell of 27 km plume sea floor closed by land held
46 cells' worth; turning such a cell instead would turn every ocean thicker than h for nothing
(`ocean_as_thick_as_h_ref_takes_no_margin`). A piece with no coast reached over the sea from the cell a deposit was short
for (no land of its own there, as an oceanic plate over a trench) pools the entries in the sea so reached, and makes its
first cell where the deposit fell short when they hold a whole cell (an *assumption*); from then on it has a coast. Pools
make cells `margin_thickness` h_ref thick, so what a collision leaves over (below one h_ref cell) becomes margin-thick
cells; the acceptance's row 2 passes with it. Before the pooling, held crust was taken only within 4 belt widths of a deposit: 2.2–3.5 % of the start's volume was
held at 500 Myr in 325–538 entries, most of it (in world 1, 121 of 130 cells) in entries whose coast was gone. The held volume is a row of the budget: row 10 counts the cells and the held volume
(`budget_error`). It goes with its half when its piece is cut, and to the piece over it when its piece is deleted. Half-made
cells came from `accrete_to` and from `deposit`'s last resort (a piece with no continental cell, when no piece takes
margin; now held too): arcs turn a cell when its magma reaches the margin thickness, stretching makes whole cells and
lowers a donor's rest with its thickness, the decay stops at the rest. This replaces the rules for the last,
partly filled cell (enclosed ocean cells turned only when filled, unfinished cells first): before it, unfinished cells
piled up on the coasts (140–230 per world at 500 Myr, 1.4–2.2 % of the sphere counted as continent at about −4 km; 93–118
after a first fix), and one such cell, 2.6–5.3 km thick at a plate's edge, held an overlap over another plate's interior
that failed row 9 (0.513 edge on `cover_wandering_plates` seed 15; 0.591 on acceptance seed 305 at 462.5 Myr). *Tests*
(`pending_tests`): 70 deposits of 0.1 cell drifting half a cell each along a coast leave no half-made cell after any
deposit and gain their volume, cells and held, to 1e-9 (7 cells turned, 0.31 cell held in one entry); held volume follows
a cut and a deleted piece; the decay's sediment fills an enclosed thin cell first. The acceptance checks that no
half-made cell exists at any step.

*Accretion of sunk arcs* (owner's ruling 5 of question 107, the advisor's prototype `4c140c9` reviewed): arc magma on sea
floor (above 7.1 km) that goes under a piece is accreted to that piece as new margin (`accrete_to`, margin thickness)
for the share `arc_accretion` = 0.88 (**source:** Clift et al. 2009, Fig. 6 caption, p. 88: 88 % of the arc crust in the
Taiwan collision reaches the Asian margin); the rest sinks (`arc_sunk`), and so does what no cell can take. Booked as
`arc` and `arc_accreted`. Only arc magma: plateau crust (5.7) sinks. *Test*
`activity_tests::accreted_arc_is_booked`: accreted + sunk = magma carried, accreted = 0.8800 of it, volume added = `arc`,
all to 1e-9.

### 5.6 Rifting

Every 10 Myr, for every plate with continental area above A_rift (a third of all continental crust **[choice]**) that
has been assembled longer than T_rift (150 Myr, *assumption*: no source read), draw from the seeded generator whether it splits (mean
waiting time 100 Myr, *assumption*). Path:

1. If a suture crosses the continent, part the plate there: all pieces on one side of the suture against the rest.
2. Otherwise cut the largest piece with a great circle through its centre of continental area, of the direction (of 18 tried)
   with the least continental crust thickness along it; add seeded noise of 2–4 cells with a correlation length of about 10 cells.
3. With g the signed distance to the path: ψ_a = max(ψ, g), ψ_b = max(ψ, −g); both halves keep `axes`; each crust cell goes to the
   half where it is inside. Shift g by 2e-3 edges where |g| is smaller than that, so that no cell falls between.

Then the halves move apart: opposite angular velocities about a pole 90° from the path's centre, on the path's great circle.

*Stretched margins* (owner's ruling 5 of question 107, the advisor's prototype `4c140c9` reviewed): a cell opened in a step
(new crust) that touches continental crust of its piece becomes continental at the margin thickness (0.742 h_ref, its
rest) if the continental cells within `stretch_km` of the coast can give that volume without any getting thinner than
that; each gives in proportion to its thickness above it, its rest lowered with it where needed. Volume is kept; the area
is booked as `stretched_area`, not as new sea floor. Bird (2003, Table 3): continental rift boundaries make 0.0115 m²/s
(0.36 km²/a) and continental convergence removes 0.0136 m²/s (0.43 km²/a); before this the model made none.
**Width:** `stretch_km` = 100 km, an *assumption* (owner's ruling 1 of question 110, 2026-12-18): the mean of half of
the continent–ocean transitions Clift et al. (2009, p. 88) take for rifted margins, 50 km (volcanic) and 150 km
(non-volcanic); a transition is not the width of the stretched crust. Papers on rifted-margin widths that would settle
it (not read): Brune et al. (2014), Nature Communications 5, 4014, doi:10.1038/ncomms5014 (widths of hyper-extended
margins and their conjugates); Péron-Pinvidic et al. (2013), Marine and Petroleum Geology 43, 21–47,
doi:10.1016/j.marpetgeo.2013.02.002 (the domains of archetypal Atlantic margins). **Review of the prototype:** it
measured the width from the centre of the opened cell, which lies offshore by half a cell; a margin's width is measured
from the coast, so here the cells beside the gap are donors at any width, and the others within `stretch_km` of them. At
level 5 (cells about 220 km apart) 100 km reaches only the cells beside the gap; any width below one spacing gives the
same world. The prototype's 300 km and 500 km were measured by the advisor, not chosen here.
**Bird's 0.36 km²/a is not the model's target:** it counts all continental rift boundaries, rifts inside continents
(East Africa, Baikal, the Rio Grande) included, which the model does not have; the model stretches only where a plate
opens at its coast, so it makes less (0.05–0.07 km²/a, entry 2026-12-18).
*Test* `activity_tests::stretching_keeps_volume_and_makes_area`: volume to 1e-9 at every step, area made, no continental
cell thinner than the margin thickness.

*Tests.* (a) Crust cells before = cells of both halves after, none twice, volume bitwise. (b) 20 Myr later row 11 holds on the new
ridge. (c) With a suture present the split follows it exactly.

### 5.6a What PR E2 built (2026-12-17), after the prototype `9d9725b`

The prototype (`fable-plates-rift`, Fable) cut **every** piece of a plate along one function, so the number of pieces grew with
each split of a plate of many pieces (seed 201: 57 pieces, overlap 0.522 of an edge); merging small continental pieces by
nearest-cell copying failed (a cell without crust, overlap 1.84). PR E2 (`plates/rift.rs`, `plates/motion.rs`) instead:

1. **Splits along a suture first** (item 1): a join records the ids of the pieces that came with the joined plate
   (`Join::pieces`); the plate parts into those and the rest. No piece is cut, no crust or ψ changes (test (c), bitwise).
   Only a join older than `rest_myr` is undone, the oldest first; each side keeps a tenth of the weight (*assumption*: the
   subducting side of a collision keeps little continent: 0.11 of the land in the two-disc case).
2. **Otherwise cuts only the largest piece** (items 2–3), as before through its centre of continental area, 18 directions,
   wander of 2 edges (*assumption*, now `RiftSettings::wander_edges`); the plate's other pieces go whole to the side of
   their centre; each side keeps a fifth of the weight. One piece is added per cut.
3. **The cut function is renewed as a distance** before it is applied (found in review: with the wander it changed by up
   to three edges per edge, so a node at the cap of ψ stood next to the line, out of the rule's reach and never renewed;
   the two halves then overlapped by 1.2–1.5 edges where they closed again). The existing edges of the piece are not
   renewed.
4. **Opening** about the pole c × n at `opening` = 0.0073 rad/Myr, both halves together (**source:** Bird 2003, Table 3,
   mean relative velocity at oceanic spreading ridges, 46.6 mm/a); the halves keep it for a newly drawn time (5.8).

The driver `Plates::evolve` (new motions where due, net rotation removed, `step`, a new time for joined plates, 5.6's
draw every 10 Myr, splits to keep `min_plates`) keeps all its state in the save (`Evolution`); restart and threads are
bitwise (`rift_tests::evolve_restart_and_threads`, and row 12 of the acceptance).

*Measured* (level 5, 1 Gyr, default settings): seed 201 at most 12 pieces (10 at the end), row 9 gap / overlap 0.204 /
0.166 of an edge; 26 joins, 25 splits, **all 25 to keep five plates** (20 along sutures, most at the step of a join);
5.6's own draw never fired: the largest plate joins about every 40 Myr and never rests 150 Myr. With the smallest
number off (`rule_alone`, seeds 301–303), 5.6's draw makes 1–3 splits per Gyr and the plates fall to 1–2 within
250–750 Myr: **5.6's own rule cannot take over** with these numbers (question 104).

**Known simplification (owner, question 104, 2026-12-17):** the splits that keep five plates are the main rifting of
the history. The moment of a split therefore follows joins elsewhere, not the age of the supercontinent. 5.6's own
draw stays in the code (it rarely fires: the largest plate joins about every 40 Myr). No new rule, no tuning.

**A cell at the ψ cap beside its own edge (question 105, owner's fix `a6ef86b`, 2026-12-17).** Acceptance seed 301
overlapped by 0.716 edges at 562.5 Myr: after a suture split a node of a piece stood at the cap (−3 edges) beside its
own zero line; the rule skipped it (at the cap) and the renewal kept it (beside the line). Now the rule skips a cell
only if its neighbours are at the same cap, and the renewal keeps no value larger than one cell edge in a triangle the
edge crosses (a corner of such a triangle is at most one edge from the line, so a consistent field is not touched).
A capped value is a lower bound of the depth, so a sum ψ_p + ψ_q < 0 with p at the cap is still a true overlap.
`rift_tests::stuck_cell_is_repaired`: −3 edges → −0.036 after one step (stays −3 without the fix).

### 5.6b Old sea floor sinks: the collapsing transform (question 115, option (b), owner 2026-12-18)

Before this, sea floor sank only where an edge converged by chance: at 500 Myr 23–32 % of the ocean was older than
200 Myr (Earth: 0.22 % older than 180 Myr, Müller et al. 2008 grid), in aprons on passive margins far from any boundary.
**Rule:** a split made to keep the number of plates (5.8) is first tried, once per call, as a collapsing transform.
The plate that splits (the largest) is cut through its largest piece (by area, as 5.6's cut), if that piece shows sea
floor older than `old_myr` = 200 Myr on the map (the owner's measure of old sea floor in question 115; Earth's oldest is
about 180–200 Myr; floor under another plate is already going under and does not count). Circles tried: through the
oldest cell and the 12 cells of the old floor's edge with the largest step in age to a neighbour, 18 directions each.
A circle may meet no continental crust of the piece within one cell edge (shown or not: the cut parts every cell), and
must leave on each side a fifth of the area the piece shows on the map (both halves on the map, so the transform adds a
plate). Its centre c is the middle of its band in the piece, and every part of the band must lie less than 90° from c
(beyond, the halves would open; so a piece is cut only across less than a half circle); the step in age across it is taken over the band with each cell weighted by its closing rate
(the cosine of its distance from c), so the older side is older where they meet.
The circle with the largest step is taken if the step is at least `min_step_myr` = 40 Myr (Hall et al. 2003 as cited
by Stern & Gerya §6.4: "a fracture zone with a 40 Myr age offset" became a self-sustaining subduction zone;
*assumption* that this one modelled case is the least offset). The plate's other pieces go whole to the side of their
centre. The halves converge about c × n at `closing` = 0.00978 rad/Myr (Bird 2003, Table 3: subduction zones, mean
62.3 mm/a); the pair's upper plate is the one with the younger crust where they first overlap (5.2), so the old side
goes under the young one and makes an arc on it (5.5). Without such a path the split is a suture split or a cut as
before; if the transform adds no plate on the map, no further split is made in that call.
**Sources:** Stern & Gerya (2018), doi:10.1016/j.tecto.2017.10.014: §5.1.3 lists transform/fracture-zone collapse
"due to a lateral thermal buoyancy contrast between adjacent oceanic plates of contrasting ages" among the spontaneous
modes; Fig. 8: "old, dense lithosphere sinks asymmetrically"; §6.2: the weakness "must be a few thousand km long"
(Izu–Bonin–Mariana 2500 km), the sequence takes 6–8 Ma and propagates "perhaps on the order of 100 mm/yr"; Hall et al.
(2003), cited there, made a fracture zone with a 40 Myr age offset self-sustaining after about 100 km of convergence.
Passive-margin collapse (the owner's first example, option (a)) is "not well supported by natural observations" there.
**Assumptions:** a great circle (a transform follows a small circle about the pole; no wander); the line is placed at
once, not propagated; the halves keep the closing motion for a newly drawn time (5.8), not until the slab is
self-sustaining. Trenches moving into the old basin (option (c)) are not built (owner: only after asking, if more than
5 % of the sea floor is still older than 200 Myr).
*Versions measured* (worlds 1–3, 500 Myr; share of the ocean older than 200 Myr, largest plate as a share of the
sphere, plates over 1 sr, largest share of the land on one plate; before: 0.33–0.38, 0.22–0.31, five or six,
0.25–0.49). The rule was not chosen by these numbers: each change below answered a review finding.
| version | transforms / 25 splits | old | largest plate | > 1 sr | land on one plate |
|---|---|---|---|---|---|
| cut the plate with the oldest floor, wherever (first) | 23 (world 1) | 0.18 | 0.82 | 2 | 0.90 |
| on the largest plate, any piece, mean step | 15–22 | 0.11–0.17 | 0.20–0.26 | 6 | 0.29–0.36 |
| largest piece, floor on the map, weighted step ≥ 40 Myr | 2–5 | 0.20–0.35 | 0.24–0.40 | 3–6 | 0.36–0.62 |
| the same, any piece of the plate | 8–12 | 0.21–0.29 | 0.27–0.34 | 4–5 | 0.30–0.51 |
| any piece, each half a fifth of the plate's area | 0–1 | 0.30–0.38 | 0.22–0.31 | 6 | 0.25–0.44 |
| as built (largest piece, path under 90° from c, hidden continent counts) | see entry | | | | |

The first version stopped parting the largest plate and the continents. Cutting any piece of the plate can split off
a small piece (review). The rule as built is the one with every review finding answered and the same piece as 5.6's
cut; it removes less old sea floor than the versions that ignored those findings.
*Tests* (`rift_tests`): `transform_follows_the_age_step`, `no_transform_below_old_age`,
`keep_number_collapses_a_transform`, `transform_meets_no_continent`, `transform_closes_along_its_whole_path`,
`transform_only_on_the_plate_that_splits`, `no_transform_without_an_age_step`.


### 5.7 Hotspots

N points fixed in the world frame, drawn at the start from a random stream of their own (so that the plates do not depend
on N). N = 10 is an *assumption*: a count of deep-rooted hotspots needs a source (e.g. Courtillot et al. 2003,
doi:10.1016/S0012-821X(02)01048-8, not read). The rates are sourced (owner's ruling 7 of question 107): Clift et al. (2009)
§7.1, oceanic plateaus 1.1 km³/a (152 × 10⁶ km³ over 140 Ma), and §7.2, continental flood basalts with their roots
0.12 km³/a. At each step the oceanic rate is shared among the hotspots under sea floor and the continental rate among
those under continents, so the totals are Clift's whenever a hotspot is under each; N changes only how the crust is
spread. The crust goes to the cell above, on whichever piece covers the point, up to h_max on a continent, and on sea
floor up to the thickness at which it stands as high as continental crust at h_max (`elevation::ocean_thickness_at`; the
highest a world allows); the rest is booked `plume_capped`. One hotspot feeds one cell, so an island's height depends on
the cell size and the plate's speed (review of PR 3: with the sourced rate a slow plate reaches the cap).

On a continent it is `plume` (row 10). On sea floor it is kept apart, `PlateCrust::plume`, as part of the cell's
thickness: the cell stands higher by Airy isostasy of its crust beyond 7.1 km, (h − 7.1 km)(ρ_m − ρ_o)/(ρ_m − ρ_w) above
the depth–age law (`elevation::ocean_elevation`; above the datum by (ρ_m − ρ_w)/ρ_m of that), and sinks with its age, so
chains sink by themselves. When the sea floor goes under, its plume crust **sinks** (`plume_sunk`): no paper read gives a
share of plateau crust that continents keep (Clift 2009 §7.1: how much would be preserved "we do not know"; seamount
chains are "mostly subducted", only slices < 1 km thick are offscraped), so none is accreted (ruling 7). Only arc magma
is accreted (5.5a). A plume-bearing cell that turns continental by an arc, a collision or a margin books its plume crust
as `plume`, the rest of its magma as `arc`.

*Tests* (`hotspot_tests.rs`). (a) Two plates turning together at a constant rate (nothing opens): the chain's cells keep
`made`, and the cell that took crust at time t lies, at the end T, where the plate carried the hotspot in T − t, within a
cell (measured 0.024 rad, spacing 0.035). (b) Crust made = the rates × T to 1e-9, all kept (on sea floor as
`PlateCrust::plume`, on continent as `plume`, row 10 to 1e-9). (c) Plume crust on a cell turned continental is booked as
`plume`, not `arc`; the same when an arc turns the cell (c′). (d) Sea floor 7.1 km thick stands at the depth–age law;
thicker stands higher. (e) Sea floor that goes under sinks its plume crust (`plume_sunk` = plume × sunk area to 1e-9),
and only the arc magma is carried to the arc. (f) With the sourced rate over a slow plate, no sea floor stands above
continental crust at h_max.

*Known limits* (review of PR 3). The air-loaded isostasy starts at the datum, not at the sea level solved later (an
island near the sea level is mis-sized by up to 30 % of its height above the datum). Plume crust on sea floor has no
ledger of its own: a merge or a resampling of an oceanic piece copies cells by nearest cell, so made = continental plume
+ on sea floor + sunk + capped holds only without them; row 10 stays exact, since the plume of a cell is booked when it
turns.

### 5.8 Plate motions

Each plate draws a pole (uniform on the sphere) and an angular speed that it keeps for a drawn time, then draws again.
*Speeds* (**source:** Bird 2003, doi:10.1029/2001GC000252, Table 1, Euler poles relative to the Pacific plate, the net
rotation removed approximately by me: the area-weighted mean of the Euler vectors, 0.0121 rad/Myr): mostly continental
plates (Africa, Antarctica, Eurasia, North America, South America, Somalia) 0.0025–0.0053 rad/Myr; the others (Sunda,
India, Arabia, Australia, Pacific, Nazca, Philippine Sea) 0.0074–0.0164 rad/Myr. A plate whose area is at least half
continental draws from the first range (*assumption*). *Durations* 50–100 Myr: **assumption**, no source found (owner's
rule 3 of 2026-12-17: the present numbers kept). A join keeps the area-weighted motion (5.2) and **the joined plate's
time** (owner's ruling 3 of question 107: a new time at every join, with about 60 joins and splits per Gyr among 5
plates, meant most times never ran out, plates hardly drew again and joins averaged their speeds away); a split gives
both halves the parent's ± half the opening and a new time, so that the rift opens. Before every step the net rotation is removed: Ω₀ solves Σ a (I − x xᵀ) Ω₀ =
Σ a (I − x xᵀ) Ω_plate over the cells inside all pieces (3 × 3), and is subtracted from every plate. If a plate is then
faster than the cap (0.0164 rad/Myr, the time step's speed), all plates are slowed by one factor, which keeps the net
rotation zero; such steps are counted (`Evolution::slowed`). If fewer than `min_plates` = 7 plates remain (**source:**
Bird 2003, Table 1: 7 plates larger than 1 sr, Pacific to South America, 10.18 sr, 81 % of the sphere; owner's ruling 2
of question 107; a setting of each world; 5 before), counted as the plates that own a world cell
(`Plates::visible_plates`: a one-cell remnant under another plate counted among the seven while the map showed six: seed 2
of PR 3, such plates from 635 and 672 Myr, the map at 750 Myr; it was not a failed split), the largest plate (by area)
is split at once, along a suture if one is old enough, else by a cut through the ocean (12 random points × 18 directions,
least continental crust).

*Tests.* (a) `net_rotation_removed`: 2.6e-3 → 4.4e-18 rad/Myr, relative motions unchanged to 8.7e-19. (a′)
`activity_tests::join_keeps_the_clock`: two discs join under `evolve`; the joined plate's time is unchanged. (b)
`evolve_tests::acceptance_ten_seeds`: ten seeds of the default length (500 Myr since ruling 4 of question 109; 1 Gyr
kept as the record `record_1_gyr_three_seeds`): never fewer than `min_plates` plates owning world cells after 100 Myr,
row 9 as ruled for question 103.

## 6. Elevation and sea level

Move `continental_elevation`, `sea_level` and the ocean volume of PR #45 to this module unchanged in value. One addition: ocean crust thicker
than 7.1 km (arcs, hotspots) stands higher by (h − 7.1 km) (ρ_m − ρ_o)/(ρ_m − ρ_w) while under water.

**The world's water** (owner's ruling 1 of question 107, 2026-12-17): `land_fraction` sets the ocean volume at the start
(`generate::set_water`, the nearest reachable land fraction, question 101), and it is constant afterwards; every moment,
the snapshots and the last one, has the sea level of that water. Row 2 is checked on the start (icosphere and its map,
0.01) and on the water (last moment's ocean volume = the start's to 1e-9); the last moment's land is reported. Until then
the water was solved for the last moment, which drained the ocean when continents covered little more than the target
(median land 3.6 km at 1 Gyr against 1.4–1.7 km with the water kept).

**The start** (owner's rulings 2–4 of question 109, 2026-12-18; `generate::start`): the cores' outer band, the share
`extended_share` = 0.09 of the continental area, is extended crust 30.5 ± 5.3 km thick (**source:** Christensen & Mooney
1995, p. 9765 and Table 3: 9 % of continental crust by area is extended crust, 30.5 ± 5.3 km; that it lies at the cores'
edges is the model's *assumption*); inside it the cores are 42.05 ± 4 km thick, the area-weighted mean of C&M's other
four types (shields and platforms 41.5, orogens 46.3, arcs 38.7, rifts 36.2), so the start's mean is their 41.0 km. The
sea floor has Earth's area–age distribution (**source:** Müller et al. 2008, doi:10.1029/2007GC001743, their 6-minute age
grid; `ocean_ages`, `tools/p10_ocean_ages.py`: mean 64.3 Myr, 0.22 % older than 180 Myr, the oldest 280 Myr), laid out by
the rank of a smooth random field (the pattern is not tied to the plates: young sea floor lies in patches, not along
ridges; a known limit). The history is 500 Myr by default; 1 Gyr is a setting.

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
