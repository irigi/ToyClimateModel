# P10 plates — question 170: old sea floor beside continents. Design note, nothing built

Owner's ruling of 2026-12-19 on question 170: "Not (a) yet, not (d). A design note first, no code."
This note answers its four points. Nothing in the model changes until the owner answers.

## 1. What was read

- **Stern (2004)**, "Subduction initiation: spontaneous and induced", EPSL 226, 275–292,
  doi:10.1016/j.epsl.2004.08.007. The ruling's doi, 10.1016/S0012-821X(04)00498-4, is the same
  paper: doi.org redirects one to the other. Read in full from the author's copy,
  personal.utdallas.edu/~rjstern/pdfs/SternEPSL04.pdf. It is kept out of git, in the session
  scratchpad; it did not need fetching by the owner.
- **Stern & Gerya (2018)**, doi:10.1016/j.tecto.2017.10.014, read again: §5.1, §6.2, §6.4 and Fig. 4.
- **Not read**: the papers both cite for a trench moving into an ocean (Baes et al. 2011, Duarte et
  al. 2013, Chertova et al. 2014), Cloetingh et al. (1989) and Nikolaeva et al. (2010). They are
  quoted here only as the two reviews report them.

## 2. The two candidate rules and what the papers give

### (c) A trench that reaches a continent moves on into the old basin

**What it does.** A converging boundary whose end meets a continent goes on into the old ocean
basin beyond it. It tears the basin's plate along a STEP fault and consumes the basin from its edge.

**Sources:**
- Stern & Gerya 2018 §6.4: "an alternative mechanism of passive margin rejuvenation by STEP
  (subduction tear edge propagator) fault formation associated with convergent margins invading an
  ocean basin – for example the S. Scotia convergent margin that has recently migrated into the S.
  Atlantic – has been proposed and modeled numerically (e.g., Baes et al., 2011; Duarte et al.,
  2013; Chertova et al., 2014)".
- Stern & Gerya 2018 §6.4: the Gibraltar arc, "the most interesting example of a passive margin
  that might have transformed into a subduction zone". Its reading as a subduction zone is contested
  (Platt et al. 2003, 2013: perhaps a lithospheric drip).
- Stern & Gerya 2018 §5.1.1 lists the "conversion of oceanic transform faults/fracture zones/STEP
  faults into trenches" among the induced modes.
- Stern 2004 §3, transference, is the nearest induced case. A buoyant block jams a trench, and "the
  oceanic lithosphere outboard of the collision zone ultimately ruptures to become a new subduction
  zone". Examples are the Mussau Trench, about 10 km of underthrusting, and the India–Australia zone,
  deforming since 8.0–7.5 Ma with no trench yet. Stern & Gerya 2018 (abstract) judge transference
  "not well supported by natural observations".

**Rates in the two papers.** None is given for a trench advancing into a basin. Nearby numbers:
- Stern 2004: once subduction is self-sustaining, the hinge "rolls back" at about 10 % of the
  convergence rate (his ref. 84).
- Stern 2004: the asthenospheric wedge propagates at about 5 cm/yr. This is "unknown", by analogy
  with delamination.
- Stern & Gerya 2018 §6.2: initiation propagates along a weakness at "perhaps on the order of
  100 mm/yr".
- Puysegur began at about 11 Ma and "has not propagated significantly since".

**What would be an assumption.** The speed of advance, the age a basin must have, and the
trench's path. A rate would need Baes et al. 2011, Duarte et al. 2013 or Chertova et al. 2014;
these need fetching.

### (e) An old passive margin collapses

**What it does.** Where sea floor beside a continent, on the same plate, is older than a sourced
age, a new trench forms along the coast. The old floor goes under the continent.

**What the papers give for the age.** No age at which collapse happens. What they do give points
the other way:
- Stern 2004 §4.1: "There are no Cenozoic examples of a passive continental margin transforming into
  a convergent margin, in spite of the fact that seafloor adjacent to SE Africa, NW Africa and
  eastern N. America is about 170 Ma old." Citing Cloetingh et al.: "by the time that the adjacent
  oceanic lithosphere becomes dense enough to founder, it is too strong to fail".
- Stern & Gerya 2018 §6.4, after Cloetingh et al. (1989): "if a passive margin did not turn into a
  convergent margin in the first 20 Ma of its existence, the growing strength of the lithosphere
  beneath it made it increasingly unlikely to ever do so".
- Stern & Gerya 2018 §6.4, after Nikolaeva et al. (2010): "The age of the oceanic lithosphere does
  not play any significant role in the passive margin collapse". The controls are the continental
  margin's Moho temperature (> 660 °C) and the chemical buoyancy of its mantle. The model carries
  neither.

So the only sourced age is a lower bound on where Earth shows **no** collapse: 170 Ma beside SE
Africa, NW Africa and eastern North America.

**What the papers give for how often.** No collapse in the Cenozoic:
- Stern 2004: "no Cenozoic examples are known".
- Stern & Gerya 2018: none among "the many new subduction zones that formed in Cenozoic and younger
  time", with Gibraltar as the one possible, contested exception.
- N. and W. Iberia show compression and about 35 km of underthrusting, but "self-sustaining
  subduction ... never developed".
- Stern 2004 calls for "extreme skepticism"; Stern & Gerya 2018 leave it "unresolved".
- For scale, about half of today's subduction zones began in the Cenozoic (Stern 2004, citing
  Gurnis et al. 2004). None of them began at a passive margin.

**What would be an assumption.** Everything that makes the rule act: the trigger age, any rate
above zero, and where along a margin it starts. An age of 200 Myr would agree with Earth only in
that no Earth margin is that old.

## 3. Which worlds each would act on (500 Myr moments, #121's build)

Measured with `tools/p10_old_floor_where.py` on `out/p10start/plates_s1..10`. Columns are shares
of each world's old floor (older than 200 Myr) unless the list below says otherwise:
- `old` and `largest`: shares of the ocean and of the sphere;
- `against` and `near`: within 300 km and within 1000 km of its own plate's continent;
- `mid`: more than 1000 km from any continent and any converging boundary;
- `e_basins` and `c_basins`: in connected old basins that touch their own continent (e), or that
  touch a converging boundary at a continent (c);
- `at_trench`: within 300 km of a converging boundary;
- `margin_old`: share of the continental margin (ocean cells beside their own plate's continent)
  that is old; `margin_trench`: share of that old margin near a converging boundary;
- `margin_age`: mean age of the whole margin, in Myr;
- `on_largest`: share of the old floor on the largest plate.

| world | old | largest | against | near | mid | e_basins | c_basins | at_trench | margin_old | margin_trench | margin_age | on_largest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| world 1 | 0.20 | 0.26 | 0.25 | 0.52 | 0.08 | 1.00 | 0.65 | 0.34 | 0.53 | 0.22 | 235 | 0.23 |
| world 2 | 0.29 | 0.24 | 0.25 | 0.60 | 0.24 | 0.95 | 0.69 | 0.20 | 0.58 | 0.27 | 258 | 0.20 |
| world 3 | 0.35 | 0.40 | 0.24 | 0.63 | 0.22 | 1.00 | 0.57 | 0.10 | 0.57 | 0.12 | 273 | 0.29 |
| world 4 | 0.24 | 0.29 | 0.27 | 0.58 | 0.16 | 0.97 | 0.80 | 0.24 | 0.46 | 0.29 | 237 | 0.29 |
| world 5 | 0.29 | 0.28 | 0.31 | 0.71 | 0.14 | 0.99 | 0.80 | 0.20 | 0.60 | 0.24 | 253 | 0.20 |
| world 6 | 0.23 | 0.30 | 0.26 | 0.62 | 0.19 | 0.96 | 0.93 | 0.21 | 0.43 | 0.27 | 202 | 0.28 |
| world 7 | 0.30 | 0.27 | 0.28 | 0.70 | 0.17 | 0.99 | 0.87 | 0.15 | 0.47 | 0.13 | 238 | 0.42 |
| world 8 | 0.29 | 0.32 | 0.27 | 0.64 | 0.18 | 0.87 | 0.66 | 0.22 | 0.53 | 0.27 | 249 | 0.37 |
| world 9 | 0.36 | 0.25 | 0.23 | 0.59 | 0.26 | 0.94 | 0.90 | 0.14 | 0.62 | 0.15 | 301 | 0.54 |
| world 10 | 0.28 | 0.45 | 0.31 | 0.77 | 0.10 | 0.91 | 0.68 | 0.13 | 0.63 | 0.12 | 260 | 0.43 |

What the table shows:
- **The old floor is a passive-margin feature in every world.**
  - 23–31 % of it lies within 300 km of its own plate's continent, and 52–77 % within 1000 km.
  - Only 8–26 % lies in mid-ocean.
  - 43–63 % of every world's continental margin backs onto floor older than 200 Myr, and the
    margin's mean age is 202–301 Myr.
  - On Earth, no margin floor is older than about 170–180 Ma.
  - The worlds' oceans open and then do not close: their margins outlive Earth's.
- **(e) would act on all ten worlds.**
  - 87–100 % of the old floor lies in basins attached to their own continent.
  - At a trigger of 200 Myr, about half of every world's coast would qualify at once.
  - On Earth, by the papers, the frequency is zero.
- **(c) would act mostly where a trench already exists.**
  - Only 10–34 % of the old floor is within 300 km of a converging boundary, and only 12–29 % of the
    old margin is.
  - At basin scale 57–93 % of the old floor touches such a boundary. The basins are large and
    connected, so this overstates what a front moving from one end would reach.
  - It would act least on world 3, where 0.10 is near a trench. World 3's largest old basin holds
    0.33 of its old floor and touches no converging boundary.
  - World 10 (0.13) and world 7 (0.15) come next. World 1 (0.34) would see the most.

## 4. Recommendation, and the large plates

**Recommendation: (c), after reading Baes et al. 2011, Duarte et al. 2013 and Chertova et al.
2014 for a rate and a geometry.**
- (c) has a natural example, the South Scotia margin migrating into the South Atlantic, and
  numerical models.
- (e) has no Cenozoic example in either review. Its age dependence is contrary to the one model
  the reviews cite (age "does not play any significant role"). Its trigger and rate would both be
  assumptions, and it would act on about half of every coast at once.
- If (c) is not wanted, I would rather accept (b) as built than build (e).

**The large plates.** The largest plate is 0.40 of the sphere in world 3 and 0.45 in world 10.
Earth's largest, the Pacific, is 2.577 sr = 0.205 (Bird 2003 Table 1).
- **(c) adds no plate.** A trench advancing into a basin consumes the basin's plate from its edge,
  and the small plate behind the arc (as the Scotia plate) grows. That changes areas slowly, and
  only where a trench is.
  - World 3: its largest plate holds 0.29 of the old floor, but only 0.10 of the old floor is near
    a trench. (c) would hardly shrink that plate.
  - World 10: the largest plate holds 0.43 of the old floor, with 0.13 near a trench. Little change.
  - Expected for both: largest still about 0.40–0.45.
- **(e) would split them.** A new trench along a coast parts a plate into its continent and its
  ocean. The largest plates of worlds 3 and 10 carry 0.29 and 0.43 of the old floor, all of it
  attached to their continents. (e) would cut those oceans off and make the plates smaller.
  - The land would stay on one plate: 0.62 and 0.52 of the land.
  - How much smaller depends on the unsourced trigger and rate, so I give no number.
- **Neither fixes the cause.** The large plates came with (b), whose transform splits replace
  splits that part continents (entry 2026-12-19 (8)). If plates near Earth's size are wanted, the
  remedy belongs there, not in (c) or (e). A rule for it would need its own source, and it is not
  proposed here.

## Not done

No code and no runs, as ruled. The measuring tool is the only new file besides this note and the
progress entry.
