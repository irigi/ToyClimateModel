# Guide: the exoplanet benchmarks (P7, what is left)

For an Opus session without access to Fable. Written 2026-12-16, checked against `origin/main` 23ca9e8. Read first: SPEC.md
1605–1646 (milestone), 723–736 (the spread rule P-2), `docs/scouting/p7_scouting_2026-12-13.md`, the note in
`docs/papers/` for the paper in hand, `docs/owner-rules.md`. "From memory" marks facts not checked in a source.

**Earth retuning.** Retuning Earth with both shortwave keys (`star_bands`, `separate`) is approved; read its state in
`docs/progress.md`. Items 1, 2 and 9 use gray radiation and no clouds, so they do **not** wait. Items 3–8 use the full
physics: their acceptance runs wait for the new defaults. Before that they may run as records, keys named in the case.

**No tuning here, ever.** A failed benchmark is recorded with its evidence (rules 1 and 6). More than two failures block P8.

## 1. State as checked

**No item is accepted or formally scored.** All runs are T21 records; the judgement below is this guide's reading of the rule.
P-2 in short: several models → their range widened by half its width on each side; one model, same physics → ±15 % or ±3 K
or ±3°; one model, other physics → ±30 %, ±6 K, ±6°; sweeps → sign and monotony.

| Item | Evidence | Reading | Missing |
|---|---|---|---|
| 1 Merlis & Schneider | both rotations run | **fails** on night minimum (fast 224.1 K against ~240); slow case passes it (246.0) | longwave form, rerun with fixed roughness |
| 2 Kaspi & Showman sweeps | 2 rotation points with the right insolation: 40.4 K (paper ≈ 40) and 30.9 (≈ 29) | these two pass | other rotations, gravity, instellation |
| 3 THAI | Ben 1: 228.2 K, albedo 0.253. Hab 1, both keys: 246.8 K, 0.197 | **Ben 1 fails** (widened 209.5–223.5 K; 0.255–0.315). **Hab 1 passes** both (224.6–252.6 K; 0.19–0.31) | Hab 1 day, night, cloud cover |
| 4 Regimes | one period (8.83 d), ran 1800 d, not classified | open | slow and fast rotators |
| 5 Shields | **not run** | open | everything |
| 6 Yang | one instellation, both keys: albedo 0.399, 269.1 K, not in balance | **cannot be judged**: the criterion is a trend | a second and third point |
| 7 Obliquity | 60°: poles 308.4 (≈ 308), equator 288.0 (≈ 300). 90° aborts by default, finishes with `star_bands` (equator 281.4, poles 311) | 90° has the right sign only with the key | 0°, 23.5°, 54° |
| 8 Eccentric, 3:2 | **not run** | record only | everything |
| 9 Pressure | 0.3 / 1 / 3 bar: 290.2 / 297.4 / 303.7 K; equator − pole 62.4 / 59.8 / 59.1 (paper 46 / 42 / 37) | signs right; 1 → 3 bar only −0.7 K | right insolation, full length |

Sources: scouting record, run table and per-item sections; in `docs/progress/P7.md` the entries "2026-12-15 — Owner decision on
questions 39 and 42" (reruns with fidelity keys), "2026-12-16 — Owner decision on questions 43–45" (90°), "2026-12-16 — Owner
decision on questions 43, 46 and 47" (Hab 1, Yang) and "2026-12-14 — P7, first scouting item" (Haqq-Misra). Owner ruling: 60° is the obliquity benchmark, 90° is recorded NOT MET
(`docs/progress/P7.md`, entry "2026-12-15 — Owner decision on questions 39 and 42"; `docs/papers/linsenmeier2015.md`).

## 2. Work that does not wait

Copy the case, change only what is named, put paper and section in the header. Commit the expected numbers before the run.

**Step A. Item 9 again (best value for the time).** The pressure runs still have **no sunlight at the poles**, the fault
that `[orbit] p2_insolation` removed from item 2 (60.5 → 40.4 K). Copy `ks15_p{03,1,3}_iso_t21.toml`; add `p2_insolation
= 1.2`, `[boundary_layer] z0_ocean = [5e-3, 1e-5]`; length 3000 d, climatology from day 1500. Keep the isothermal start and
`[convection] scheme = "none"` (the paper's mass sweep has no convection). Result: T_s rises and equator − pole falls at
both steps; targets ≈ 46 / 42 / 37.5 K. Cost: a 3000 d gray run took 138 min on 2 threads, so three at once on 6
threads, about 2.5 h. SPEC also names Komacek & Abbot (2019): not fetched.

**Step B. Rest of item 2.** The paper note holds only rotation and mass. First reread arXiv:1407.6349 for gravity and
instellation and write the numbers into `docs/papers/kaspi_showman2015.md`. Then rotations 1/4, 1/2, 2, 4 and three
points each for gravity and instellation, about ten runs of 138 min on 2 threads: about 7 h, four at a time. Measure:
equator − pole, Hadley edge, number of jets. T21 may not resolve the jets at 4 Ω⊕. If the jet count fails there, repeat
that point at T42 after timing 30 days, and report both.

**Step C. Item 1 again.** (1) Rerun the fast and slow cases with `z0_ocean = [5e-3, 1e-5]`; the key exists, but the case was
never rerun with it. About 16 min per 730 d on 4 threads was measured for gray runs. (2) The larger suspect is the
longwave: the paper spreads the water opacity as σ⁴ times the column total; the model uses the vapour above each level.
That form is not built (`docs/progress/P7.md`, entry "2026-12-15 — Owner decision on questions 39 and 42", B8b and B8c "wait"). It needs the owner's yes: a gray-only key, off by
default, column test first (surface opacity equal to 1e-12, profile equal to eq. 2.2). *Expected, not measured:* a dry
night side aloft leaks heat in our form. (3) Still below 237 K after both → "not met", with the steps' contributions.

**Step D. Ben 1 with `star_bands`.** Ben 1 is dry and cloud-free, so the Earth retuning cannot change it, and it was run
only with the old shortwave. Run `ben1_land_t21.toml` with the key (31 min on 2 threads for the old form). Report T_s and
albedo against the limits above. If it still misses, report it as not met: the known weak point is near-IR absorption of dry
air, which ignores composition (scouting record). Do not change the surface albedo.

**Step E. Item 8, set-up and unit check** (next section): the check needs only a short run.

## 3. Items that need new cases

**Item 8 (record).** Two cases. (a) e = 0.3, free rotation, Earth-like. (b) Boutle et al. (2017), Table 1 as read in the
scouting: a = 0.0485 AU, 881.7 W m⁻², 11.186 d, e = 0.3, 3:2, Ω = 9.7517e-6 s⁻¹, radius 7160 km, g = 10.9. Keys:
`spin = "resonant"`, `resonance = [3, 2]`, `eccentricity = 0.3` (`config/v2.rs:417-424`).
- *Test first:* time-mean `rsdt` over whole orbits = S / (4 √(1 − e²)) within 0.1 %; the factor is 1.0483 at e = 0.3.
  Check in the paper whether 881.7 is the flux at distance a or the orbit mean; the two differ by 4.8 %.
- **Trap:** in a 3:2 resonance, successive closest approaches face *opposite* sides of the planet. The model's calendar is one
  orbit long (`system/calendar.rs`), so monthly maps blend two different orbits and show a false symmetric planet. Average
  over an even number of orbits, and analyse odd and even orbits separately from snapshots. Never show the monthly map alone.
- Bolmont et al. (2016): only the title page was read; fetch it. Star: Proxima is not a blackbody; use a blackbody and
  say so, or a tabulated spectrum if `[star] spectrum` (PR #46) is merged and the owner agrees (P-5 says blackbody).

**Item 5, Shields et al. (2013).** Criterion: the M star's planet freezes over at *lower* instellation than the G star's.
The paper (arXiv:1305.6926): 92 % of the solar constant for the G star, 73 % for the M dwarf, with a 50 m slab.
- Physics present: two-band ice and snow albedo weighted by the star (`surface/albedo.rs`). Check that the case does **not**
  set `ice_snow_albedo`: that key removes the very effect being tested.
- Same planet, day and year for both stars, as in the paper (check there). The derived year follows the star; override with
  `allow_inconsistent` and say so.
- Order: start warm at 100 %, balance, then step S down, each stage from the previous restart. Stages: 100, 95, 90, 85, 80,
  75, 70 %, then halve the last interval. "Frozen" = sea ice ≥ 99 % of the ocean for a full year; "not frozen" = net
  TOA within ±1 W m⁻² and ice edge steady over 5 years. Anything else is "undecided": continue it.
- **Trap:** the restart check compares only numerics (`main.rs`, `numerics_of`), so a changed S loads without a word. Good for
  this sweep, but print S in every log and check `rsdt`.
- **Trap:** approaching from warm finds the freezing point; starting from ice finds a different one. Use warm only.
- Cost: T21 with both keys 11.1 min per model year, 8 threads, idle (before the shortwave speed-up). If a stage needs 20 years
  (a guess), 7 stages × 2 stars ≈ 52 h. That exceeds 24 h: ask the owner. Cheaper first look: 100, 85 and 75 % for
  both stars, about 22 h on the same guess; it can already show the sign.
- The sign may pass without clouds being right; the magnitude (±30 %) may not. Report them separately.

**Item 6, Yang et al. (2013).** Run S = 1200, 1600, 2000 W m⁻² (the paper has 1000–2600; above 2042 is outside our range).
Every point in balance: |net TOA| < 1 W m⁻². The present 1800 d was not enough (−6.4). Measured: both keys 12 690 s per
1800 d, on a shared machine. Continue from restarts. Criterion: day-side cloud **and** albedo rise with S. The paper's thick
cloud deck under the star is missing; the owner has that as a separate task. If its fix lands, rerun all points; mix no versions.

**Item 4, Haqq-Misra et al. (2018).** Three periods: > 20 d, 5–20 d, < 5 d (paper note). The middle one exists. Take star, flux
and period from Kopparapu et al. (2017), Table 1 (arXiv:1705.10362). Write the classification rule first: e.g. sign and
size of equatorial wind, night-side return flow, number of mid-latitude jets. Stay at or above 2500 K. Noda et al. (2017) could not be
fetched and is the alternative, so it is not needed.

**Item 7, obliquity.** Add 0°, 23.5° and 54° beside 60° and 90°, same case (3600 d took 98 min on 6 threads; 90° needs `star_bands`).
Result: pole − equator goes from negative to positive near 54°, interpolated. Linsenmeier ran only 0, 60, 90, so 23.5° and 54° are
tested by sign. The cold equator at 60° (−12 K) is diagnosed as too much cloud reflection (`docs/progress/P7.md`, entry "2026-12-16 — Owner decision on questions 43–45", step 1): record it, do not tune.
Ferreira et al. (2014) uses a dynamic ocean (from memory) and is not a like-for-like comparison.

**Item 3, Hab 1 finish.** After the new defaults: rerun `q46/hab1_keys_both.toml` (measured 28 806 s on a shared machine), then
extract day mean, night mean and cloud cover. Sergeev et al. print no night means: read them off the figures with ± stated, or
record "no published number".

## 4. Scoring and order
`tools/scorecard.py` has only Earth and aquaplanet suites (line 583); the tidally locked and sweep suites named in SPEC.md are
missing. Add them **before** the acceptance runs, with limits typed from the paper notes, and test them on the scouting
runs. One scorecard and one figure mirroring the paper's key figure per item.

Order now: A, D, C(1), E, B, scorecards. After the defaults: 3, 7, 6, 4, 8, then 5 (longest).

**Where this is likely to end** (judgement, not measurement): 2 and 9 likely pass; 1 and Ben 1 (item 3) are at real risk;
6 is open until the cloud deck exists. Three failures would block P8, so tell the owner early.

## 5. Traps
- `jw06` start once ignored surface pressure; fixed in question 34 step 6. Old `ks15_p03` and `ks15_p3` outputs are 1 bar runs.
- Humidity abort (q > 0.1 kg/kg): the supported limit, not a bug. Record; never raise it.
- A 1 m slab does not shorten spin-up once ice forms (scouting, item 3): check net TOA, not just temperature.
- `clt` is cover, not reflection: near-full cover with low albedo was the very fault in Yang and Haqq-Misra.
- Rain per year and climate zones are wrong for short orbits: see `maps-and-exports.md` section 2.
- "Equator" and "pole" have two definitions in the records (outermost rows, or bands |φ| < 10°, > 70°): 60.5 against 48.5 K in
  the same run. The paper comparison uses rows.

## 6. Decisions for the owner
1. Build the paper's gray longwave form for item 1 (step C2)? Without it the item probably stays not met.
2. Stars: blackbody (P-5) or tabulated spectra for AD Leo and Proxima, if PR #46 is merged?
3. Shields: the full sweep (about 52 h, guess) or three points first (about 22 h)?
4. Item 7: does 90° count as met if it passes under new defaults that include `star_bands`? It is now recorded NOT MET.
5. Is item 3 one criterion or two? Ben 1 fails while Hab 1 passes.

## 7. Must not be done
No tuning, no refit of the gas tables, no change of the humidity limit, no Earth-only or planet-only physics, no copying from PlaSim,
ExoPlaSim or Isca, no run over 24 h without the owner, no acceptance before the Earth defaults are settled (items 3–8).
