# Design note: a plate history for a painted world (P10 G3b, "aged painted worlds")

Date: 2026-12-18. Branch `p10-g3b-paint`. **Design only: no code, no run.** It needs the plates code
(`crates/toyclim-terrain/src/plates/`, Opus 4's), so building it is a decision for the owner and that
session. It answers `p10-tectonic-history.md` §1 table row 5, "a painted world can also be aged", and
§7 "G3b … aged painted worlds".

Marks: **[choice]** = a numerical choice, not physics; **[source]** = a number from memory that must be
replaced from a read paper before it is coded.

## 1. What is asked, and what is not

A user paints land and sea (and perhaps ridge strokes). Today `toyclim world paint` fills in relief
from Earth's statistics (`edit::paint`). That world has no history: no ocean ages, no sutures, no
rock classes, no belts of different age. An **aged** painted world would have them. There are two
readings of "aged", with different costs:

- **(A) Painted start, run forward.** The painting is the geography at time 0; the plate history
  runs for a chosen time; the user gets a world that *grew out of* their painting. The final coasts
  are not the painted ones.
- **(B) Painted end, history behind it.** The painting is the geography *today*; the generator
  invents a plausible history that ends there (ages, sutures, belts consistent with the painted
  coasts and strokes). The final coasts are the painted ones (acceptance row 6, painted part, still
  holds).

(B) is what most worldbuilders mean ("my map, but believable"); (A) is cheap with the existing code.
This note designs (A) fully and (B) as a decoration of the painting, not as an inverse problem.

## 2. (A) Painted start, run forward

The plates code already starts from any continuous field: `Plates::new(grid, motion, score, crust,
threads)` takes `score(p, x)` (the plate with the largest score owns the point) and `crust(p, x)` (its
crust). A painted start therefore needs no change in `plates/`, only a new caller beside
`generate::history_with`:

1. **Continents from the painting.** Sample the painted mask on the icosphere (nearest fine pixel, as
   `edit::paint` samples the image). A cell is continental where the mask is land, or within the
   shelf width of it (the continental margin is continental crust; ETOPO5's median shelf depth of
   about −180 m is reached at 37 km from the coast, `paint::EARTH_OCEAN_BY_DISTANCE`, so the margin
   is about one cell at 60 km) **[choice]**.
2. **Thickness.** Continental thickness from the painted height (sketch mode) or the filled relief
   (mask mode) by inverting the plates code's own isostasy, so that the start moment's elevation is
   the painted relief to within the isostasy's resolution. Ocean crust gets the standard thickness.
3. **Ocean ages at the start.** Ocean crust needs a `made` time. The painting has none. Proposal: an
   age that grows with the distance from the nearest painted mid-ocean point (the far ends of
   `coast_distance` over the sea), so that the first ridges sit where the painting's oceans are
   widest; capped at the oldest sea floor of the plates settings **[choice]**.
4. **Plates.** Plate boundaries do not come from the painting (a mask says nothing about them).
   Draw N plate centres as `generate` does, but bias the score so that a boundary does not cut a
   painted continent unless the user draws a **rift stroke** there; ridge strokes on land become
   continental **belts** (`PlateCrust::belt = Some(0)`) with the thickness of the stroke's height.
5. **Run** the history as `generate` does, for `length_myr` (default short, e.g. 50–100 Myr, so the
   painting is still recognisable) **[choice]**, and remap the last moment with G2 (Opus 7's erosion
   and drainage) like any generated world.

**Acceptance (proposed):** the start moment reproduces the painted land fraction within the icosphere
resolution; with `length_myr = 0` the world is the painted mask to within one icosphere cell at the
coast; all rows of the history (8–13 of `p10-tectonic-history.md` §6) hold unchanged.

**What it needs from the plates code:** nothing new in the API as it stands (`Plates::new` with
closures); a documented isostasy inverse (thickness from elevation) would avoid a copy of its
constants in `edit/`. That is a request to Opus 4, not a change I make.

## 3. (B) Painted end, a history behind it

A true inverse (find plate motions whose result is the painting) is out of reach and not asked for.
What makes a painted map *believable* is the set of fields a history leaves behind, and they can be
**drawn consistently with the painting** without running anything backwards:

| Field | From the painting | Rule |
|---|---|---|
| ocean age | painted sea | age grows with distance from a ridge line; the ridge line is the medial axis of each ocean basin (the far ends of `coast_distance`), or a ridge stroke drawn in the sea |
| sea-floor depth | ocean age | the depth–age law the plates code uses (Parsons & Sclater 1977 or Stein & Stein 1992 **[source]**), replacing the distance table of mask mode; passive margins get the shelf and slope of `EARTH_OCEAN_BY_DISTANCE` |
| belts and their age | ridge strokes | a stroke's brightness (or a per-stroke `age_myr`) gives the belt age; the height decays with belt age by the plates code's belt-decay rule, so an old stroke is a low, wide range |
| rock class | the above | shield far from belts, fold belt on strokes, sediment basin in low interiors, arc volcanic on strokes within a set distance of a deep trench |
| trench | a coast with a stroke along it | a strip of deep sea floor offshore of a coastal range (an active margin), else a passive margin |

This keeps the painted coast exactly (row 6) and gives the remap (G2) the inputs it takes from a
history moment (rock class for erodibility and the bare-soil albedo hint). It is a G3b extension of
`edit::paint`, not of `plates/`: it reads the depth–age and belt-decay laws from the plates code and
copies none of its state.

## 4. Recommendation and order

1. (B) first: it keeps the user's map, uses only `edit/`, and gives the fields G2 needs. It needs the
   depth–age and belt-decay laws as public functions of the plates code **[a request to Opus 4]**,
   and G2's remap to accept a "moment-like" set of fields from a painting **[a request to Opus 7]**.
2. (A) next, as `toyclim world paint --age <Myr>`: a new caller of `Plates::new`; no change in
   `plates/`.
3. Neither before the owner decides, as both touch other sessions' code paths.

## 5. Questions for the owner (to be numbered when filed)

- Which reading of "aged": (A) run forward from the painting, (B) a believable history behind it,
  or both?
- For (A), how long by default (the painting fades with time)?
- Should rift strokes and per-stroke ages be part of the painting format now (they cost nothing in
  `edit::paint`), before any of this is built?

## 6. Measured, expected, not done

- **Measured:** nothing for this note. The numbers quoted (shelf depth at 37 km) are from the ETOPO5
  tables measured for PR 3 (`edit::paint`, entry 2026-12-18 (6)).
- **Expected, not checked:** that `Plates::new` accepts an arbitrary continental field without
  change (read from its signature and doc comment only); that the isostasy can be inverted
  per cell.
- **Not done:** no code, no run, no change to `plates/` or to G2.
