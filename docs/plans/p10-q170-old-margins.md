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

---

## Addendum (2026-12-21): option (c) after the three papers — design only, nothing built

Owner's ruling of 2026-12-20 (ruling 4 of the entry "2026-12-20 — Owner rulings after the advisor's handover"):
option (c) "after Baes et al. 2011, Duarte et al. 2013 and Chertova et al. 2014 have been read for a rate"; (e) is
not built. This addendum reports what the papers say, proposes the rule and stops for a ruling. No code, no runs.

### A1. What was read, and what was not

| paper | DOI (identity checked against Crossref title, authors, journal) | read how | stored |
|---|---|---|---|
| **Baes, Govers & Wortel (2011)**, "Subduction initiation along the inherited weakness zone at the edge of a slab: insights from numerical models", GJI 184, 991–1008 | 10.1111/j.1365-246X.2010.04896.x | publisher's HTML full text (academic.oup.com), through a fetch tool that returns excerpts; cited below **by section and figure, not page** | **PDF needed from the owner** (the publisher's PDF link returned a bot-check page) |
| **Duarte, Rosas, Terrinha, Schellart, Boutelier, Gutscher & Ribeiro (2013)**, "Are subduction zones invading the Atlantic? Evidence from the southwest Iberia margin", Geology 41(8), 839–842 | 10.1130/G34100.1 | **not read**: publisher 403, HAL record has no file, VU portal 403 | **PDF needed from the owner** |
| **Chertova, Spakman, Geenen, van den Berg & van Hinsbergen (2014)**, "Underpinning tectonic reconstructions of the western Mediterranean region with dynamic slab evolution from 3-D numerical modeling", JGR Solid Earth 119, 5876–5902 | 10.1002/2014JB011150 | full PDF (27 pages), an author copy from the co-author's site (geologist.nl, D. J. J. van Hinsbergen) | `out/papers/chertova2014.pdf` (not in git) |

Chertova's pages below are the journal's (PDF page n = p. 5875 + n). Nothing from Duarte et al. 2013 is used; its
abstract-level claims seen in search results are not cited.

### A2. What the papers say (M = numerical model, O = observation or reconstruction)

**Rates of trench migration or rollback**

- Chertova §6.3, p. 5897 (M): "strong slabs can still develop very rapid slab rollback with trench speeds of up to
  8 cm/yr, as in our modeling".
- Chertova §6.4, p. 5898 (M): their simplified eastern boundary "causes a larger degree of freedom and higher flow
  speeds … the modeled speed of initial subduction rollback may be higher than in reality".
- Chertova §3, p. 5879 (O, a reconstruction they cite, Mauffret et al. 2004, not read): westward rollback toward
  Gibraltar "since Middle Miocene time accommodated by lithosphere tearing creating a … STEP fault … parallel to the
  north African margin, which results in opening the Algerian basin by >500 km of E-W extension". The slab "arrives near
  its modern position in the Tortonian".
  - **Derived here, not in the paper:** > 500 km from the Middle Miocene (Chertova's conclusions give 15 Ma for the
    trench reaching the African margin, p. 5899) to the Tortonian stall (~8 Ma, abstract and p. 5886) is
    **≳ 60–70 mm/yr** averaged over about 7–8 My.
- Chertova §3, p. 5879 (O, reconstruction): "the northern part of the slab rolled back with a slower rate, likely
  because it subducted the southern continental margin of Iberia instead of oceanic lithosphere".
- Chertova §6.1, p. 5893 (M): "an initial phase of fast rollback which reduces in speed once the slab entrains the
  deeper and viscous mantle and even more when the slab comes into contact with … the 660 km discontinuity".
- Baes §3.2.2 and Fig. 5 (M): "During the first 7 Myr of convergence, the trench moves towards the continent. At ∼7 Myr,
  the trench starts to move oceanwards (trench retreat)." **No trench speed is given** in the text read.
- Already in §2 above, from Stern (2004): the hinge rolls back at about 10 % of the convergence rate (secondary).

**Timing: how long before rollback, how long it lasts**

- Chertova p. 5879 (O, scenario S1): "initial rollback is southward during the first 5–10 My", then "rapid Early
  Miocene … rollback".
- Chertova §5.1.1, p. 5888 (M, model S1.1-8): "After an initial stage (35–30 Ma) of nearly stationary subduction, fast
  rollback develops". §6.4, p. 5899 (M, S1.4-7): "the initial phase of stationary subduction … takes around 8–10 My".
- Chertova §6.1, p. 5894 (M): "By ~10 Ma, subduction in all three models had slowed down considerably, consistent with
  geological constraints"; p. 5886: rollback "largely stalls at ~8 Ma" (a target taken from geology).
- Baes §3.2.1 (M, 100 Myr ocean, 2 cm/yr): slab pull dominates from 5.5 Myr; "At 5.5 Myr, nearly 80 km oceanic
  lithosphere has been subducted". §3.3.7 (1.5 cm/yr): dominant at about 8 Myr, "∼80 km" subducted. Range over the
  sensitivity runs (§3.3.1–3.3.6): about 3.5 Myr (wet olivine) to more than 9 Myr.

**When an old passive margin starts to subduct**

- Baes (M), Summary: "A preexisting weakness zone in the lithosphere is required to initiate subduction." The weakness
  is a STEP fault, the contact left along the edge of a slab (§1); §3 studies "incipient subduction at a STEP fault that
  is located along a former passive margin". Forcing: an imposed convergence normal to the fault, 2 cm/yr in the
  reference run, 1.5 cm/yr in §3.3.7 (§3.1; §2.1.1 gives 1 cm/yr on each side for the earlier models).
- Baes (M), plate age: the reference ocean is 100 Myr old (§3.1); a 15 Myr ocean (35 km plate, Fig. 7 caption) was
  tested in §3.3.4; conclusion: "subduction initiation is easier and more feasible for young oceanic lithosphere than for
  old oceanic lithosphere". The 100 Myr reference does become slab-pull driven (§3.2.1). Continental lithosphere 110 km
  (35 km crust + 75 km mantle, §2.1.1); 160 km tested (Fig. 7).
- Baes, Summary: a wide (∼100 km), low-viscosity weakness zone helps; "∼80 km convergence" before roll-back.
- Chertova p. 5879 (O, scenario S1): Africa–south Iberia convergence "is deemed insufficient to form a subduction
  zone and was accommodated by thrusting and Iberian margin thickening"; p. 5886: between 80 and 35 Ma that convergence
  "was not more than a few tens of kilometers".
- **Chertova §6.2, p. 5895 (M), against invasion of old floor:** moving the end of the weak African margin 50 km east
  moved the stall 30 km east: "the transition from the weak African margin to strong Atlantic lithosphere proves to be
  important for the rollback evolution". In their best models the trench tears along **weak continental margins**
  (τ_max 50–200 MPa, conclusion 3, p. 5899) and **stops at the old, strong Atlantic lithosphere**; it does not enter it.
  Their old slab (> 100 Ma) is strong and "cannot appreciably stretch" (p. 5899).
- Chertova p. 5888 (M): "When the trench reaches the African margin, lithosphere tearing starts to propagate to the
  west along the African and Iberian margins, creating slab edges and associated STEP faults". This is option (c)'s
  geometry: the trench reaches a continent and runs on along the margin.

**What none of the papers read gives:** a rate at which a trench advances into a **wide, old** ocean basin, or an
age at which it starts to. The one paper that argues for it, Duarte et al. 2013, is not read. Chertova's model is a
narrow basin (up to ~440 km, p. 5882) of 100 My old lithosphere (p. 5885) consumed between two margins, and it stalls
at the old Atlantic.

### A3. The rule proposed for (c), in the generator's own quantities

The generator has rigid plates with Euler vectors, ψ edges, crust age and type per cell, the converging pairs
(`upper`), and the collapsing transform (5.6b), which already closes two halves "about c × n" at `closing`. A trench
cannot move on its own in this generator: an edge moves only with a plate. So (c) needs a small plate behind the
trench, as the Scotia and Alboran plates are. **This corrects §4 above: (c) does add a plate, one small arc plate per
episode, until a join removes it.**

**Rule C (rollback with STEP tearing).** For every converging pair whose lower plate p is oceanic at the edge (the
existing upper/lower rule; no age test and no Earth geography):

1. **Onset.** When the pair has closed by `roll_onset_km` since it began to converge, the trench becomes a rolling
   trench. *Needs a new saved number per pair* (the closed distance; today `shortening` is kept only for continental
   contact).
2. **The arc plate.** The upper plate q gives up a strip `arc_width` wide along that converging edge; the strip
   becomes a new plate a. Its Euler vector is p's plus a rotation about c × n at `roll_speed`, where c is the middle of
   the converging edge and n its normal toward p (the same construction as 5.6b's closing). So a's front advances into
   p at `roll_speed` relative to p, whatever p and q do.
3. **Back-arc.** a's rear separates from q; the gap fills with new sea floor by the existing ψ rule (no new code). This
   is the Algerian basin of Chertova p. 5879.
4. **STEP.** Where a's flank runs along a continent of p, a slides past it as a transform; where a's front meets that
   continent head-on, continental crust is upper (existing rule) and a is cut back there. Both happen in the existing
   edge rule. This is Chertova p. 5888's tearing along the margins.
5. **End.** a keeps its motion for `roll_duration`, then draws as any plate (5.8); joins and collisions as today.

**Constants**

| constant | proposed | source or label |
|---|---|---|
| `roll_onset_km` | 80 km | Baes §3.2.1, §3.3.7 (M): slab pull dominant after ∼80 km subducted, at 2 and 1.5 cm/yr. Hall et al. 2003 via Stern & Gerya (already in 5.6b): ~100 km. |
| `roll_speed` | **owner's choice**, one of: (i) 60 mm/yr = 0.0094 rad/Myr; (ii) 0.1 × the pair's closing speed | (i) derived here from Chertova p. 5879 (O via Mauffret et al. 2004: > 500 km in ~7–8 My); upper bound 80 mm/yr, Chertova p. 5897 (M), which they say may be too fast (p. 5898). (ii) Stern 2004 (read for §2). *Assumption either way* that a narrow Mediterranean basin's rate holds for a wide old basin: **Duarte et al. 2013 would settle it**. |
| `roll_duration` | 20 Myr | *Assumption* from Chertova's timeline: fast rollback from ~30–25 Ma to a stall at ~10–8 Ma (pp. 5886, 5888, 5894, 5899). |
| `arc_width` | one cell edge | *Assumption*, no source read; the arc's width only sets where back-arc floor appears. |
| the speed unit | rad/Myr at Earth's radius | as `closing` and Bird's speeds (5.6b, 5.8): mm/yr ÷ 6371 km. |

**What the papers argue against.** Chertova's best models stall at the transition to strong old Atlantic
lithosphere (p. 5895), and Baes finds initiation easier for young floor (§3.3.4). Rule C has no age test, so it acts on
young and old floor alike. It will consume old floor only where a trench faces it. A rule that pushed trenches
preferentially into the oldest floor would have no source among the papers read.

### A4. Acceptance test (proposed; nothing run)

- **Seeds:** 311–320, ten unseen (no entry of `docs/progress.md` or the P10 plans uses them; 301–310 are the
  acceptance seeds, 11–40 the cover check, worlds 1–10 the measure of §3). 500 Myr, default settings plus Rule C.
- **The measure:** the share of the ocean on the map older than 200 Myr (`old_myr`, the owner's measure of question
  115; floor under another plate does not count), `tools/p10_old_sea_floor.py`.
- **Earth:** Müller, Sdrolias, Gaina & Roest (2008), G-cubed 9(4), doi:10.1029/2007GC001743, 6-minute age grid:
  **0.22 % of the ocean older than 180 Myr**, oldest 280 Myr (measured by `tools/p10_ocean_ages.py`, entry 2026-12-18,
  ruling 3). So Earth's share older than 200 Myr is **at most 0.22 %**. Later entries wrote "0.22 % older than
  200 Myr"; the measured figure is for 180 Myr. The 200 Myr share of the grid was not measured here (no runs).
- **Pass line (proposal):** at most 5 % on each of the ten seeds. This is the owner's own threshold of question 115 for
  going on to (c). Earth's ≤ 0.22 % is reported beside it as the target. It is not the pass line, because nothing read
  says the rule reaches it.
- **Unchanged rows:** rows 2, 8, 9, 10, 11, 12 on 301–310 and on 311–320; plate cover on seeds 11–40; the 1 Gyr record
  301–303; restart bitwise and thread count changes nothing.
- **Reported, not pass lines:** the largest plate as a share of the sphere (Earth 0.205, Bird 2003); arc plates made
  and joined; sea floor made and subducted per year (Earth 3.4 km²/a, Bird); mean sea-floor age; §3's table again.

### A5. One general model: check

- The rule uses only quantities every world has: crust type and age at the edge, the pair's closing distance, Euler
  vectors and the edge geometry. It has no latitude, no named place and no Earth-only branch.
- It acts on every converging oceanic edge of every world, not only on old basins or on chosen worlds. 200 Myr appears
  only in the measure, never in the rule.
- Its constants come from Earth, as all the generator's do (Bird's speeds, `closing`), in rad/Myr at Earth's radius.
- **Default:** switching Rule C on changes every generated world, which is a change of a default (owner rule 4). It
  would be built behind a setting, off, and switched on only by the owner after the acceptance.

### A6. Expected (not measured) and open points

- **Expected:** old floor falls where a trench faces it: 10–34 % of the old floor lies within 300 km of a converging
  boundary today (§3). One episode reaches about `roll_speed` × `roll_duration` = 1200 km at 60 mm/yr, or about 120 km
  at 10 % of 62 mm/yr. Back-arc basins add young floor, so the mean age falls on both counts. Whether the share falls
  below 5 % cannot be estimated without a run. Worlds 3, 7 and 10, with the least old floor near a trench, are the
  least likely to pass.
- **More plates for a while.** Each episode adds an arc plate. The rule that keeps the number of plates (5.8) splits
  less while arc plates exist. The large plates of worlds 3 and 10 would lose only the arc strip.
- **Not done:** Duarte et al. 2013 (needs the owner's PDF); Baes et al. 2011's PDF (for pages); the 200 Myr share of
  Müller's grid; any code or run.

### A7. Ruling (coordinator, on the owner's delegation, 2026-12-21)

1. **Rule C is not built now.** It waits for Duarte et al. 2013, which has been asked of the owner. Chertova p. 5895
   goes against the premise of (c). If Duarte gives no support and no rate for trenches invading wide old basins,
   question 170 falls back to the state after (b): the old-floor share is a known limitation, recorded, not fixed.
2. **`roll_speed`, if built:** 60 mm/yr, derived here from Chertova p. 5879, with 80 mm/yr (p. 5897) as the model's
   upper bound. 0.1 × closing only if Stern 2004 is cited with a page.
3. **Pass line accepted** (A4): ocean older than 200 Myr ≤ 5 % on each of seeds 311–320 at 500 Myr. Earth is
   reported as 0.22 % older than 180 Myr (Müller et al. 2008).
4. **Corrections accepted:** (c) adds an arc plate (A3), and Earth's figure is for 180 Myr.
5. **Off by default:** any build goes behind a setting that is off.
