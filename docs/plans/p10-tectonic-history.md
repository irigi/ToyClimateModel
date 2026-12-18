# Proposal: a tectonic history for the world generator (P10)

Date: 2026-12-13. Branch `p10-tectonic-history`. **Planning only: no code, no run.**
Status: accepted in the session of 2026-12-13 (answers in section 10). It revises the P10 stages that the owner accepted on 2026-12-07
(`docs/plans/explorer-worlds-vegetation.md`, section 3; SPEC.md P10). The SPEC.md edit on
this branch takes effect when the owner merges it.

## 1. What is proposed, in short

The accepted G1 builds a planet as **one snapshot**: plates are drawn, and mountain belts,
trenches and ridges are stamped where the plates meet now. This proposal replaces the
snapshot with a **simulated plate history** of about one billion years, and moves the
heightmap import to the front.

| Order | Stage | Content | Changes against the accepted plan |
|---|---|---|---|
| 1 | **G3a** | Import: any heightmap becomes a toyclim world | was part of G3; now first |
| 2 | **G1a** | Crust carried by moving plates; spreading, subduction, isostasy, sea level | replaces the snapshot G1 |
| 3 | **G1b** | Collision, suturing, rifting, hotspots, ageing of mountain belts | new |
| 4 | **G2** | Remap of any moment at fine resolution: erosion, lakes, rivers | as accepted; its input is now a moment of the history |
| 5 | **G3b** | Alternative Earth and painted worlds | as accepted; a painted world can also be aged |
| 6 | **G4** | Plate speeds from a force balance (optional) | replaces "short time-stepped simulation"; still only on the owner's request |

The labels G1–G3 keep their meaning, so "P10 (G1–G3) runs in parallel" in SPEC.md §9.1 and
§10 and in `CLAUDE.md` stays true.

## 2. Why

- **Mountains get an age.** A snapshot stamps every range as if it were new. With a history,
  old belts are worn low and young ones are high, sutures lie inside continents, and passive
  and active margins follow from what happened.
- **Sea floor is consistent.** Its age comes from when it was made, so depth, ridges and the
  absence of very old ocean floor follow without rules of thumb.
- **A world has a past.** Every saved moment can be remapped and run as a climate. The
  viewer can show the timeline.
- **It is what comparable tools do.** TropoPlate (a closed alpha by one developer, looked at
  on 2026-12-13) simulates plate history over geological time and then recomputes a detailed
  terrain of any moment in a step it calls a remap. Its climate is a simple parameterised
  scheme; ours is a GCM. See section 9 for what was and was not learnt from it.

## 3. What the climate model can see of it

This sets the level of ambition. Stated once, so the stages are not over-built:

- At T42 a cell is about 300 km (T21: 600 km). The model sees where the continents are, the
  height and extent of large ranges and plateaus, and which seaways are open. It does not
  see a single valley.
- Fine relief matters to the downscaled maps, the rivers and the lakes of P8, and to the
  viewer. That is the part of the generator's detail a user looks at.
- So the history must get the **large shapes and their ages** right, and the remap must get
  the **fine relief** right. Neither needs research-grade geodynamics.

G3a comes first for this reason: it lets the owner run an externally made world with a
tectonic history in toyclim before any tectonics is written, and see how much of it
survives at T21 and T42.

## 4. Scope decisions

In scope:

- rigid plates on a sphere, moving about Euler poles, for 0.5–1.5 Gyr from a synthetic start
  of old continental cores;
- spreading, subduction, arcs, collision, suturing, rifting, hotspot chains;
- crust thickness, age and rock type as carried fields; elevation from isostasy;
- sea level from a conserved ocean volume and the shape of the basins;
- saved moments, each of which can be remapped (G2) and run.

Out of scope, with the reason:

- **Mantle convection** (plates that emerge from a 3-D flow model). A research project of
  its own, days of computing per world, and hard to steer to a wanted world.
- **Billions of years from the planet's formation.** Little of a surface is older than
  about a billion years; early tectonics is poorly known even for Earth.
- **A carbon cycle.** Volcanic outgassing is recorded as a curve, nothing more. CO₂ needs a
  weathering sink as well, and SPEC.md §1 lists the carbon cycle as a non-goal.
- **Ice sheets changing sea level through deep time.** It would need a climate at every
  step.
- **Erosion by simulated rain during the history.** A decay of mountain height with the
  age of the belt stands in for it; the real erosion is in the remap (G2).

## 5. Design

### 5.1 Plates carry their own crust

Each plate has its own grid, fixed in the plate's frame, and a rotation. The crust fields
live on that grid. Moving a plate changes only its rotation, so rigid motion is exact:
ages, thicknesses and rock types are never interpolated and never smear. The alternative,
re-sampling all fields onto one fixed grid every step, blurs them over hundreds of steps
and cannot interpolate a rock type or a plate number at all.

The global picture is built only when needed (boundary detection, output): for each cell of
the world grid, look up which plate covers it.

- No plate covers a cell: a gap at a spreading boundary. New ocean crust of age 0 is made
  there and given to the nearer plate.
- Two plates cover a cell: convergence. Ocean crust goes under continental crust, older
  ocean crust under younger. The lower plate loses the cell. Two continents collide (5.3).

### 5.2 State

Per plate: rotation, Euler pole, angular speed, and a mask of the cells it owns.

Per crust cell:

| Field | Meaning |
|---|---|
| type | continental or oceanic |
| thickness | crust thickness [m] |
| age | time since the crust was made [Myr] |
| belt age | time since the last mountain building here [Myr], or none |
| rock | class: old shield, fold belt, sediment basin, arc volcanic, flood basalt, ocean basalt |
| elevation | from thickness and age by isostasy [m] |

World grid: an icosphere of about 160 k cells (60 km), as in the accepted plan.

### 5.3 One step

Time step: the largest for which the fastest plate moves at most half a cell (about
0.5 Myr at 60 km and 10 cm per year; so about 2000 steps per Gyr).

1. **Move** every plate by its rotation.
2. **Find boundaries** from gaps and overlaps (5.1).
3. **Diverging:** new ocean crust; a continent under tension thins into a rift, then splits.
4. **Converging, ocean under anything:** the lower plate loses crust; a trench forms; a
   volcanic arc rises on the upper plate at a set distance from the trench; island arcs and
   small blocks that arrive at a trench are added to the upper plate.
5. **Converging, continent against continent:** crust thickens over a belt, with its volume
   conserved; the belt age is set to 0; when the plates stop converging they are joined and
   the suture is recorded as a weak line.
6. **Rifting:** a continent splits when it is large enough and has been assembled long
   enough, along a path that prefers old sutures and hotspots.
7. **Hotspots:** points fixed in the mantle frame leave a chain of volcanoes on the plate
   above, oldest farthest away; islands sink as the sea floor under them ages.
8. **Ageing:** all ages advance; sea floor deepens with age; the excess thickness of a
   mountain belt decays with its belt age.
9. **Plate motion update (kinematic, G1):** poles and speeds persist for a drawn time, are
   redrawn at collisions and splits, and the plates together have no net rotation.

Every random draw comes from one seeded generator in a fixed order, so the result does not
depend on the thread count.

### 5.4 Elevation and sea level

- Elevation of a cell from its thickness and density (Airy isostasy), and for sea floor
  from its age (the depth–age law of the accepted plan).
- The ocean volume is a parameter of the world and is conserved. Sea level at any moment is
  the level at which the basins hold that volume. Young, shallow sea floor therefore floods
  continents, and old sea floor drains them, without a rule for it.
- The requested land fraction (acceptance row 2) applies to the **start** moment: the ocean
  volume is solved once so that the start has it, and kept (owner's ruling 1 of question 107,
  2026-12-17; until then the final moment). Later moments have the land fraction their own
  geography gives; the last one's is reported.

### 5.5 What a saved moment contains, and the remap

A saved moment holds the plates and all crust fields. G2 turns it into a world:

1. rasterise to the fine grid (0.25° by default);
2. add fine relief whose roughness depends on the setting (young belt, old belt, shield,
   basin, sea floor);
3. erode: stream-power incision, hillslope diffusion, depression filling with closed basins
   kept where asked (all as accepted);
4. write the world files of the accepted plan.

The rock class gives two things the accepted plan already asks for: the bare-soil albedo
hint (SPEC.md §9.4.6) and the erodibility used in step 3.

### 5.6 G4, optional: speeds from forces

In G1 the plate speeds are drawn. G4 would compute them each step from a balance of slab
pull, ridge push, drag under the plate and resistance at collisions. It is a small module
that only replaces step 9 of 5.3. It is built only if the owner finds the drawn motions
arbitrary, because what shows on a map depends mostly on the events (steps 3–7), which G1
and G4 share.

### 5.7 Parameters added to `[generator]`

```toml
[generator.history]
enabled = true            # false: the accepted snapshot G1 is not built; import and painted worlds only
length_myr = 1000
save_every_myr = 50       # moments kept for the timeline and the remap
cratons = 6               # old continental cores at the start
plate_speed_cm_yr = [1, 10]
rift_after_myr = 150      # a large continent may split after this time assembled
hotspots = 8
belt_decay_myr = 150      # e-folding of a mountain belt's excess thickness   [value to be sourced]
```

Every number above is a placeholder until its source is read (section 8).

## 6. Acceptance rows (proposed; the owner fixes them)

Rows 1–6 of SPEC.md P10 stay. Added:

7. **Import (G3a).** A heightmap given to the import yields, at the model resolution, the
   same land fraction and orography as `geography.rs` gives for that file directly (exact).
   The world TOML it writes runs.
8. **Rigid motion is exact.** A plate turned through a full circle in N steps, with no
   boundary event, returns every crust field unchanged to 1e-12.
9. **Cover.** At every step each world cell is owned by exactly one plate after the
   boundary rules; the areas of the plates sum to the sphere to round-off.
10. **Crust budget.** Continental crust volume changes only by the listed sources and sinks
    (arc growth, decay of belts); the budget closes to 1e-9 relative over 1 Gyr. Ocean
    volume is conserved to round-off.
11. **Spreading test.** One ridge opening at a constant speed gives a sea-floor age equal to
    distance over half-speed, to one cell, and the depth of the transcribed depth–age law.
12. **History determinism and restart.** Saved moments are identical on 1 and 8 threads; a
    history continued from a saved moment is identical to an uninterrupted one.
13. *Record:* sea-floor area against age, the oldest sea floor, plate sizes, the number of
    supercontinents in 1 Gyr, and belt height against belt age, each beside a published
    Earth value once that value is read; wall time of a 1 Gyr history and of one remap on
    the laptop.

14. **Time budget** (owner, 2026-12-13): the history of a world and the remap of one moment
    together finish within one night on the laptop, taken here as 10 hours at 8 threads.
    Minutes to hours are fine. It is separate from the climate's budget; climate runs keep
    priority on threads. The preview stays under a second.

Row 5 (ten seeds run at T21 for a year) stays the row that matters most to the model.

The budget of row 14 is far above the estimates of section 11. The room may be spent on a
finer world grid or a finer remap, which is a choice for G1a and G2 once their cost is
measured.

## 7. Stages, tests first

| Stage | Built | Checked by |
|---|---|---|
| G3a | import of a heightmap; world files and TOML | rows 6 (ETOPO part), 7 |
| G1a | plate grids, motion, gaps and overlaps, spreading, subduction, isostasy, sea level | rows 2, 8, 9, 11, 12 |
| G1b | collision, joining, rifting, hotspots, belt decay, rock classes | rows 3, 10, 13 |
| G2 | remap of a moment: fine relief, erosion, lakes, rivers | rows 1, 4, 5, 13 |
| G3b | alternative Earth, painted worlds, aged painted worlds | row 6 |
| G4 | force balance (only on request) | plate speeds within the transcribed Earth range |

Records after G3a, before G1a starts (owner rule 3 covers the building; the runs are short):

- one externally made world imported and run at T21 with a slab ocean to equilibrium, and
  for one year at T42 from that state;
- the same at T21 for the existing test world, as the comparison.

They show what a tectonic history changes in the climate at the model's resolution.

## 8. Papers to fetch before any of it is coded

None is fetched. Every item below is from memory, and the paper wins (SPEC.md P-3):

- sea-floor depth against age: Parsons & Sclater (1977); a later revision if one is standard;
- plate sizes and boundaries on Earth: Bird (2003);
- sea-floor age distribution on Earth: Müller et al. (2008 or later);
- plate driving forces (G4 only): Forsyth & Uyeda (1975);
- procedural plates with history: Cortial et al. (2019);
- erosion: Braun & Willett (2013); depression filling: Planchon & Darboux (2002);
- a source for the decay time of mountain belts, and one for the supercontinent period.

## 9. What was learnt from TropoPlate, and its limits

Read on 2026-12-13: the README, the licence texts, the third-party notices, the session log
and the example world's JSON files in the installed alpha (v0.1.2), and the project's
itch.io page and three devlogs. **Not done:** the program was not decompiled or otherwise
taken apart; its licence forbids that. Its website renders only with JavaScript and was not
read. Its Discord and videos were not read.

- Stated by the project: plates driven by slab pull, ridge push and mantle flow; rifting,
  subduction, collisions, mountain building, plumes, impacts; a history of billions of
  years that can be replayed; a high-resolution remap of any moment with erosion and
  rivers; a global climate with circulation, currents and Köppen classes.
- Seen in the files: a cube-sphere output of 6 × 1601² cells (about 5 km); lakes with a
  class, rivers, wetlands; a rock-type field; a remap that needs 12–16 GB of memory.
- Not published anywhere found: the plate method, the time step, isostasy, the erosion law.
  No paper is cited.
- Its licence forbids taking its code or data out of the program, and building a competing
  product with it. Maps a user exports are the user's. **So:** ideas at the level of this
  section only; no code, no data. An exported heightmap may be used for the record of
  section 7 on the owner's machine; it is not committed to this repository.

## 10. Questions for the owner

**Answers of 2026-12-13** (given in the session, all as recommended):

1. The revision is accepted, with the import built first.
2. Rows 7–13 are accepted as written; row 13 stays a record.
3. The default length of the history is 1 Gyr.
4. An exported TropoPlate heightmap may be used for the record of section 7. It stays on
   the owner's machine and is not committed.

The questions as asked:

1. **The revision itself:** history in place of the snapshot G1, with the order of section 1?
   (Recommended.) Merging this branch is the acceptance.
2. **Rows 7–13:** accept as written, or change?
3. **Length of the history:** 1 Gyr by default (recommended), or longer?
4. **The record of section 7 with an exported TropoPlate world:** is its licence (personal,
   non-commercial use) compatible with how the owner means to use the result? If not, the
   record uses a hand-made heightmap instead.

## 11. Measured, expected, not done

- **Measured:** nothing. No code was written and nothing was run.
- **Expected, not measured:** a 1 Gyr history in about a minute and a remap in minutes on
  the laptop (about 2000 steps over 160 k cells; an estimate from the operation count).
- **Not done:** no paper fetched (section 8); no check that the accepted G2 method works on
  a cube-sphere or icosphere rather than the equirectangular grid; the viewer's timeline for
  the history is not designed.
