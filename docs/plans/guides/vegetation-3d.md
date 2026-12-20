# Guide: vegetation in the 3-D model (PV items 3–6)

For an Opus session without access to Fable. Written 2026-12-16, checked against `origin/main` 23ca9e8
(line numbers are of that commit). Read first: SPEC.md 1648–1672 (milestone) and 1266–1304 (§9.4.10),
`docs/pv-vegetation-design.md` (all of it), `docs/owner-rules.md`. "From memory" marks physics facts not
checked in a paper. Nothing here changes a criterion, SPEC.md or a default.

**Earth retuning.** The owner approved retuning Earth's clouds with both shortwave keys (`sw_form =
"star_bands"`, `cloud_nir_bands = "separate"`) and the solar spectrum. Read its present state in
`docs/progress.md` before any acceptance run. Steps 1–6 below do **not** wait for it. Steps 7–10 do: their
numbers count only with the defaults the owner has accepted.

## 1. State as checked

| Item | State | Where |
|---|---|---|
| 1 column tests | pass | `docs/progress.md:58`, entry at 554 |
| 2 `mode = "off"` bitwise | pass | same |
| 3–6 | nothing built; the 3-D model refuses `prognostic` | `primitive/setup.rs:477-484` |

Already usable in 3-D (all in `crates/toyclim-core/src/`):
- fractions per grid point, `Surface.vegetation` (`surface/mod.rs:259`); albedo, roughness, bucket and evaporation
  already read them per point (`surface/vegetation/mod.rs:304-365`, `surface/land.rs:41-42`);
- the fractions already go into the restart file (`surface/mod.rs:632-633`, read at 679-680);
- the climate accumulator takes many points (`surface/vegetation/climate.rs:68-163`) and the iteration takes a
  closure (`climate.rs:242`). The pattern to copy is `scm/vegetation.rs` (83 after a step, 132 iteration).

Missing: the 3-D driver; the accumulator in the restart file; output fields; `init = "map:"`; a potential-vegetation map in
`reference/` (`tools/fetch_reference.py` has none); the papers for items 3 and 5 (`docs/papers/vecode.md`,
"Not fetched or not read").

## 2. Decisions needed from the owner (ask all at once, before step 7)

1. **Tree rule for the Earth acceptance.** Default is `brovkin1997` (annual mean temperature). Ruling 6 of question 36
   bars it from any planet other than Earth; `gdd_a11` is the season-aware form, with constants fitted here, an
   assumption (`docs/papers/vecode.md`, third search). Recommendation: accept Earth with `gdd_a11`, report the 1997 form
   beside it. Otherwise the accepted rule and the rule used on other worlds differ.
2. **How (f, v) become forest / grass / desert, and what counts as land.** SPEC.md does not say. Proposal, fixed before
   any comparison: forest if f ≥ 0.5; else desert if v < 0.2; else grass. Permanent ice (Antarctica, Greenland) is left
   out of the score, and the score with ice is printed beside it. Ice counted as "desert" would be right for free.
3. **Sea surface for items 3–5.** Proposal: the prescribed sea surface of the P5 gate, because item 4 reruns the P5 rows.
   Item 5 then understates global differences, since the ocean cannot respond. Say so in the record.
4. **Stopping rule of the iteration in 3-D** (see trap T1).
5. **"Two generated worlds" of item 6.** There is no world generator yet, only `toyclim world import`. Proposal: the
   owner's TropoPlate world and one from `tools/make_planet.py`.
6. Any run longer than 24 h (owner rule 4).

## 3. Steps that can start now

Write each test before the code, see it fail, then build. New code goes into a **new file**
`primitive/vegetation.rs`: `primitive/mod.rs` has 698 lines and `surface/mod.rs` 700, and the project keeps files
under about 700.

**Step 1. Accumulator save and load.** Test: feed N steps, save, load into a new accumulator, continue; the final
climatology is bitwise that of the uninterrupted one, with the cut inside an orbit. Save `t_sum, w_sum, p_sum, sf_sum,
end, skip_until`, the last climatology, the "diagnose" flag, the iteration number and the list of changes.

**Step 2. The hook in `physics_step`** (after `sfc.apply_physics`, `primitive/mod.rs:~289`). Tests at T21, a few days:
- off: `scripts/regress --against origin/main --threads "1 4"` PASS;
- on, fractions fixed: energy and water closure no worse than the same run with vegetation off; print both;
- on, fractions changed by hand in mid-run from (1,1) to (0,0) with full buckets: water closes and the excess shows as
  runoff (design note §7);
- 1 and 4 threads bitwise identical;
- run to day 20 = run to day 10 + restart to day 20, bitwise.

Pass `settings.dt`, **not** `dtp`, to the accumulator: `dtp` is two steps long after the first step. Precipitation is
`exchange[X::PRECIP]`. "Snow free" means no land snow at the end of the step, as in the column model.

**Step 3. Start modes.** Tests: forest gives (1,1) on land below the snow cap and (0,0) on glacier; desert gives (0,0);
diagnosed runs the first orbit bare, then takes the equilibrium; `map:` reads a file and refuses a wrong shape. Buckets:
`set_land` fills with the fixed 150 kg m⁻² (`surface/mod.rs:306-310`); refill with the vegetation's own capacity,
as `scm/vegetation.rs` does in `setup`.
Glacier (coordinator ruling R8, 2026-12-20): a land cell is glacier where the planet's land-ice map
`[surface.land] ice` (read only with vegetation) is ≥ 0.5, or where its snow is at the snow cap; on the map's glaciers
f = v = 0 for every `init`, and they are not stepped or counted. Without the map only the snow cap applies (a cold
start reaches it nowhere on Earth). Earth's map: `tools/fetch_reference.py --landice` (ETOPO 2022 surface − bedrock).

**Step 4. Start from a spun-up Earth restart.** Loading a vegetation-off restart with vegetation on fails today, since the
arrays `grid_veg_*` are absent. Test: an explicit option ("initialise vegetation from `init`") loads it; without the
option the error stays. Never fall back silently.

**Step 5. Output.** Fields for the tree and vegetated fractions, snapshots and climatology; `mrro` in the climatology maps.
Test: names appear only when vegetation is on; off stays bitwise. Every figure says "equilibrium, not a transient"
(SPEC.md §9.4.10).

**Step 6. Reference map and papers.** Fetch Ramankutty & Foley (1999) and its data through `tools/fetch_reference.py`, with
URL, date and licence. Write the class table (their biomes → forest / grass / desert) to `docs/papers/` **before**
seeing a model map. Test: class areas on the T21 and T42 grids agree with the source's within 2 % of land.
Then one trial at T21, default keys, 2–3 iterations, to find faults only. Do not score it.

## 4. Steps that wait for the new Earth defaults

**Step 7 (item 3).** T42, T21 beside it, `init = "diagnosed"`. Result: agreement in % of land area, target ≥ 60 %.
Also report: the 3 × 3 table of classes, agreement by continent, the list of changes per iteration, and the land-mean
bucket capacity against 150 kg m⁻² (design note §9 point 5).

**Step 8 (item 4).** P5 gate case, 1 + 5 years, vegetation at its equilibrium; `tools/scorecard.py` suites `earth_amip`
and `earth_energy`, the same gate with vegetation off beside it. Pass → fail is a blocker, not something to tune.

**Step 9 (item 5, record).** Forest and desert starts. Report global land temperature and precipitation differences, the map
of cells ending in different classes, and West Africa. First fetch Fraedrich et al. (1999) and Claussen (1998).

**Step 10 (item 6, record).** Test world and two further worlds, both starts, **`tree_form = "gdd_a11"`** (ruling 6).

### Machine time
Measured idle at 8 threads (`docs/progress.md`, questions 48–52, step 3; in PR #46, so possibly not on your base): T42
29.9 min per model year with keys off, 56.8 with both; T21 both 11.1. Both-key values predate a speed-up of the shortwave of
about 30 %. The number of iterations is **not measured**. If it took 8 iterations of 2 years plus 3 years of spin-up (19
years, a guess), one T42 start would take 9.5 h keys off or at most 18 h with both. The maximum of 20 iterations (43 years)
would exceed 24 h with both keys: run segments and ask first. Step 8: 6 years, 3.0 h or at most 5.7 h.

## 5. Traps

- **T1. The stopping rule will probably never be met in 3-D.** It asks that the *largest* change over *all* land points be
  below 0.01 (`climate.rs:227-236`). Two-year means of a 3-D climate vary from one pair of years to the next, so some cell
  will nearly always move more. (Expected, not measured.) Measure it: print largest, 95th percentile and land-area mean. If
  the mean settles while the largest does not, report "not converged by the rule" with these numbers and propose an
  area-mean rule, or more years per climatology, to the owner. Do not loosen the tolerance yourself.
- **T2.** `diagnosed` runs its first orbit bare, so it starts on the dry, bright side. Where two equilibria exist it may
  end like the desert start. Compare with step 9 before calling a Sahara or Sahel result "the" equilibrium.
- **T3.** No soil albedo map exists: bare land is 0.15 / 0.30 everywhere (`surface/albedo.rs:15`). The real Sahara is
  brighter (from memory), so too much vegetation there is a likely error. Record it; a fitted Sahara albedo is
  forbidden (no knob may depend on place).
- **T4.** `land_z0` is zero everywhere and never set. Zero means "use the default" in `physics/surface_flux.rs:134`. Before
  anyone gives it terrain roughness, it must be combined with the vegetation's (owner, 2026-12-15, ruling 6).
- **T5.** Change fractions only between steps (design note §7).
- **T6.** Weight every land statistic by cell area × land fraction, not by cell count.

## 6. Likely failures

| Sign | Do |
|---|---|
| closure worse with vegetation on | blocks (rule 2). Test with fixed fractions: if fine, the fault is in the update |
| restart not bitwise | blocks. Usually a missing accumulator array or `skip_until` |
| map below 60 % | one diagnostic round: insert the *observed* climate (`tas.npy`, `pr.npy` in `reference/derived/t42`) into f*, v*. If that also fails, the rule is the limit; if it passes, the model's climate is. Then "record as not met and close" (rule 1) |
| a P5 row turns to fail | report with the cell map of the change; stop before item 5; do not tune |
| oscillation between two states | `relaxation = 0.5`, stated; if it persists, record both states |

## 7. Must not be done
No tuning on the forest/desert pair or any non-Earth world; on Earth only against the vegetation map and CERES clear-sky
land albedo, logged in `docs/tuning.md`. No default change (`mode` stays off). No `brovkin1997` off Earth. No
scale factor to force the 150 kg m⁻² mean. No copying of PlaSim or ExoPlaSim source.
