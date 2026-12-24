# The few-band longwave in Rust, as an option that is off: plan and pass rule

Ordered by the coordinator on 2026-12-24. Written and committed before any Rust line. The form itself, its rules and its judging belong to `docs/plans/lw-dry-repair.md` (branch `lw-dry-repair`); **it is not judged yet, and nothing here says that it is good.** This plan only says how the form gets into the model and when the Rust code counts as a faithful copy. If the judging fails, the code stays off or on its branch.

- Key: `[radiation] lw_form = "semigray"` (default, today's longwave) or `"few_band"`. Only under `scheme = "semigray"`. The shortwave is the same in both.
- Reference: `tools/lw_fewband.py` at commit 9ee8a80 of `lw-dry-repair` with `lw_strengths3.json` (variant `r8`) and `lw_fewband_round3.json`: 14 intervals, 36 terms.

## 1. Where the numbers live

- **One generated file, `crates/toyclim-core/src/physics/radiation/few_band_table.json`,** compiled into the program. Written by `tools/lw_few_band_table.py`; never edited by hand.
- It holds everything the form needs, so that **no count is in the code**: the intervals; the terms (interval, share, for each gas none, a table or a power law); the grid in ln p and T; the vapour line strengths per interval already averaged from the nine constants; continuum; the N₂–N₂ table; trace gases; the stated range. Another number of intervals, classes or terms (42 are expected, 44 possible) is another file, not other code.
- The tool reads the strengths file, the constants file and the N₂–N₂ data with the reference's own functions and writes the SHA-256 of all three inputs and of the reference tool into the file. `check` makes it again and compares.
- **Checksum:** a 64-bit FNV-1a over all numbers in a fixed order, written by the tool and compared by the program when it first reads the table. The program also refuses shares that do not add up to 1 per interval, tables of the wrong size, and numbers that are not finite.
- Size: 27 × 19 × 11 = 5643 strengths (45 kB in memory, 51 kB more numbers with six vapour classes: 10 kB), plus Planck shares by temperature (section 4).

## 2. The form, term by term

For each layer, optical depth of a term (before the solver's diffusivity 1.66, which the reference also uses):

    vapour: line strength of the interval × p/p_r × exp(a_w (T − T_r))  — or the term's own table, if it has one
          + continuum × e/e_r × exp(σ (T_r − T)),        times the vapour mass
    CO2:    table (ln κ, linear in ln p and T) or power law,  times the CO2 molecules
    N2–N2:  table by T × density of the dry air without CO2,  times its molecules
    CH4, N2O: power laws, only if given

- **Interpolation:** as the reference: the place in the grid is found once per layer and used by all terms; ln κ linear in ln p and in T. **Outside the grid the edge value** (p below 0.1 hPa or above 3000 hPa; T outside 150–320 K). The pressure factor of the vapour lines is not cut, the temperature in its exponent is.
- **Sources:** exact Planck integral of each interval as a share of σT⁴, tabulated once in T as the present scheme does (50–1000 K, 0.25 K, direct outside), 14 look-ups per layer, spread over the terms by their shares.
- **The rest of the spectrum** (below 10 and above 3000 cm⁻¹, about 0.03 % of σT⁴ at 288 K) is one more solver band without any gas. In the reference it is the ground's emission straight to space. So the ground emits exactly σT⁴ and the energy closes. With 36 terms the solver has 37 bands.
- **Molecules:** the reference takes the molar mass of dry air as fixed; the model takes it from the planet's gas constant, M = R*/R_d, and the ratio of vapour to dry gas as R_d/R_v. For Earth this differs by 2 · 10⁻⁵. For other mixtures the model's way is the right one.
- **Gases:** the model knows N₂, O₂, Ar and CO₂. CO₂ from the composition, as today. N₂–N₂ absorption uses all dry gas but CO₂, as the reference does (O₂ and Ar count as N₂).
- **Clouds** stay gray: their longwave optical depth is added to every band, also to the gas-free one. **Surface emissivity** stays 1. **Overlap** and the two-column solve are untouched.
- **Ozone:** the existing key `lw_ozone_band = [f, τ_core, τ_wing]` with `lw_ozone_p`, `lw_ozone_width` acts in the 980–1080 cm⁻¹ interval: each term there is split into a core and a wing part. Not set = no ozone. The table names the interval.
- **Aerosol:** `aerosol_lw_tau` is the optical depth in the window. It acts in the intervals whose centre lies in the window (8–14 µm): 700 to 1250 cm⁻¹.

## 3. Keys together with `few_band`

| key | with `lw_form = "few_band"` |
|---|---|
| `lw_rest`, `lw_rest_strong`, `lw_strong_share`, `lw_window`, `lw_n`, `lw_n_window`, `lw_n_co2`, `lw_p_ref`, `lw_co2_curvature`, `lw_co2_band`, `lw_co2_strat` | **refused** (constants of the other form; never ignored silently) |
| `lw_ozone_tau` | refused, with a hint at `lw_ozone_band` |
| `lw_ozone_band`, `lw_ozone_p`, `lw_ozone_width`, aerosol keys, all shortwave keys, `albedo`, `interval`, … | act as said above |
| `ch4_ppm`, `n2o_ppm` (new, default 0) | volume amounts; refused with `semigray`, whose constants already hold these gases |

**One general model:** no input exists only for Earth. Everything is a property of gases, or an amount the case gives.

**Outside the stated range: warn and go on** (proposal). At the start, one line each, if the mean surface pressure is outside 0.3–3 bar, CO₂ above 3200 ppm, or CH₄ / N₂O above ten times the amount their strengths were made for. During the run once, when any layer is colder than 150 or warmer than 320 K. The limits stand in the table file. Never refused: the project's other ranges (SPEC.md P-5, `docs/tested-range.md`) also warn, and a refused run tells nothing. A run outside is no evidence for the form.

## 4. Memory and cost

- Memory: strengths 45–55 kB and Planck shares 3801 × 15 numbers (456 kB), once per program, shared by all threads. Per thread: optical depths, sources and transmissions of 37 bands × levels, about 25 kB each with 26 levels.
- Work per column, 26 levels: 27 (33) tables of 4 values with one exponential each, 3 power laws, 2 exponentials for vapour per layer; then the solver's one exponential per term and layer, once clear and once more in cloudy layers. So about twice the exponentials of the solver alone. 36 terms against today's 3: the longwave costs roughly 12 to 25 times as much; for the whole step their plan estimates × 2.0–2.9 (36 terms) and × 2.2–3.3 (42) of 78 ms. With 44 terms about 5 % more than with 42.
- Threads: as now, columns in parallel, nothing shared is written except one flag for the warning. Vector use: as in the present solver, plain loops over levels inside a term, no hand-written vector code, no new crate. If the exponentials turn out to dominate, that is a proposal for later, not part of this.
- Measured only roughly here; the quiet timing is postponed.

## 5. Pass rule (fixed before the code)

**A. Off means unchanged, bit for bit**
1. All existing tests pass without any change to them; `scripts/regress --against origin/main` byte-identical at 1 and 8 threads (its six cases are gray: it checks the frame, not this scheme).
2. Since those cases do not use the semi-gray scheme: a T21 case with clouds, 2 days, old and new program, all output files byte-identical; and the same case with `lw_form = "semigray"` written out.

**B. Rust equals the Python reference.** All 104 `fit` columns; **`held` and `earth` are never read, for any purpose.** Amounts of CO₂ 0, 100, 400, 1600 and 10 000 ppm; at 400 ppm also with CH₄ 1.9 and N₂O 0.33 ppm, with ozone, and with both.
1. Upward and downward flux at every one of the 27 levels: largest difference **≤ 0.005 W m⁻²**.
2. Heating of every layer: largest difference ≤ 0.01 K/day.
3. Optical depth of every term and layer: relative difference ≤ 5 · 10⁻⁵ wherever it is above 10⁻¹² (in tests, on the columns kept in the repository).
   *Known differences, all below these limits by estimate:* Stefan–Boltzmann constant (7 · 10⁻⁸), Planck integral (the reference sums 400 points), R_d/R_v instead of 0.622 (2 · 10⁻⁵; the comparison gives the model the reference's molar mass). Nothing else may differ.
4. A made-up table with vapour classes (42 terms) against the same reference, some columns, same limits: the count comes from the data.
5. A miss that comes from the Python is reported, not repaired here.

**C. Exact, as unit tests, with `few_band`**
1. Heating summed over the column = difference of the net fluxes, 10⁻⁹ W m⁻²; top = air + ground, 10⁻⁶, with and without clouds and with `interval`.
2. One temperature everywhere: OLR = σT⁴, 10⁻⁹ relative. *(P3 test 3)*
3. No absorber: OLR = σT_s⁴ and nothing down, 10⁻⁹ relative.
4. Each absorber alone (vapour, CO₂, N₂–N₂, CH₄, N₂O, ozone) lowers OLR and raises the flux to the ground, where air is nowhere warmer above; more CO₂ never raises OLR.
5. Vapour × 1000: the flux to the ground is that of the lowest layer to 10⁻³ relative (the gas-free band apart).
6. Twice the gravity at the same pressures halves every optical depth, 10⁻¹² relative.
7. Finite numbers for CO₂ = 0, q = 0, 100 K and 400 K.
8. Shares of σT⁴ add up to 1 at 100–400 K, 10⁻¹²; a damaged table is refused; the refused keys are refused.

**D. SPEC.md §9.4.1 and P3, printed for both forms, judged for `few_band` as written there**
- Test 2 is shortwave only: it must not change (same bits). Test 4: OLR at 288 K within 8 W m⁻² of RRTMG (251.1), slope 1.7–2.5 W m⁻² K⁻¹ from 265 to 300 K. Test 5: 400 → 800 ppm lowers OLR by 2.5–5 W m⁻².
- P3 criterion 2: OLR and flux to the ground within 8 W m⁻² rms of RRTMG over the 378 columns of `docs/radiation/calibration.json` at 0.3–1 bar; 2 and 3 bar recorded. RRTMG there has CH₄ and N₂O, so `few_band` gets them too (1.9 and 0.33 ppm as in their plan); printed also without.
- **A miss in D says something about the form, not about the copy.** It is reported and does not fail this rule.

**E. In the model, with `few_band`**
- Restart bitwise and the same bits at 1 and 3 threads, short T21 run with clouds.
- A single-column run of a few days and **2 days of T21: only that it runs, stays finite and closes its energy.** No climate is read.

**Verdict.** "Faithful copy" needs A, B and C complete and E. Every row of A, C, D and E that makes sense there is first run on the unchanged scheme. No limit is changed afterwards; if one turns out to be wrong, both numbers are shown.

**Stop and report:** an existing test changes with the key off; Python and Rust disagree beyond B and the cause is in the Python.

## 6. Rulings of the coordinator (2026-12-24) and what they changed; before any code
1. The default is called `"semigray"`, as in `scheme = "semigray"`.
2. Outside the stated range: warn, never refuse. The warning names the quantity and says that the result there is untested. **Thresholds and texts are data in the table file**, as rules of the kind "all of these conditions": one more (hot, dry air with much CO2 in the column) is coming.
3. `ch4_ppm`, `n2o_ppm` as keys, default 0, refused with `"semigray"`. A composition that names CH4 or N2O is already refused today (the model knows only N2, O2, Ar, CO2), so a double entry cannot happen; a test holds that fast.
4. Aerosol, looked up in `semigray.rs`: today `aerosol_lw_tau` is pure absorption, in the window band only (8-14 um = 714-1250 cm-1) and in the ozone band cut out of it.

   | | today | `few_band` |
   |---|---|---|
   | kind | absorption, no scattering | the same |
   | where | 714-1250 cm-1, ozone band included | intervals with their centre in 714-1250 cm-1: 700-1250 cm-1 |
   | how much | `aerosol_lw_tau` over the column | the same |

   So it does not act over the whole spectrum; the only difference is 700-714 cm-1.
5. Clouds in every band, the gas-free rest included: yes.

## 7. Corrections to this plan, written before the code
- **B, molecules.** The reference keeps vapour/dry gas = 0.622 at every CO2 amount, but changes the molar mass with CO2. The model takes both from the gas constant, and at 10 000 ppm that is 0.5 % in the vapour pressure, not 2e-5. So the comparison gives the model both of the reference's numbers (two optional inputs of `toyclim radiation`), and the difference with the model's own numbers is printed beside it. The limits stay.
- **Checksum:** over the text of the file after its first line instead of over the numbers. It covers more (texts and thresholds too).
- **ln strengths are written with 9 decimals** (relative rounding 1e-9).
- **Where the start warnings go:** to the notes of the tested range (`docs/tested-range.md`), so they are in the log and in the run-health record.
- **Threads:** `scripts/regress` at 1 and 4 threads instead of 1 and 8 (the machine is shared; the limit for this work is 4).
- **Existing tests:** two test columns (`tests_thick.rs`, `star_bands_tests.rs`) had to name the two new optional inputs of the offline column as `None`. Nothing else in existing tests was touched.

*Written after the first numbers:*
- The table had no rule for vapour above 0.1 kg/kg, although the form's stated range ends there. Found through part D (12 of the RRTMG columns lie outside), added.
- The unit test against the reference first missed (0.049 W/m2). The cause was the test: it took the model's own layer pressures; the reference has the mean of the half levels. The two differ by up to 2 % near the top.

## 8. Result (2026-12-24)

**The Rust code is a faithful copy of the reference.** This says nothing about how good the form is; that is judged in `lw-dry-repair.md`.

**The form failed its judging** (2026-12-24, told by the coordinator: round 5 with 42 terms missed part 2, the heat radiation to the ground on the Earth columns). So `few_band` stays off and on this branch: no Earth year, no pull request. The table here is that of **round 3** (36 terms), not the judged one. The way on is the owner's decision. The vapour continuum stands in one function (`Table::continuum`), so that a table in temperature with self and foreign part could take its place; nothing of that is built.

| part | result | limit |
|---|---|---|
| A off = unchanged | `scripts/regress` against b06eddb, six cases at 1 and 4 threads: identical; T21 with clouds, 2 days: all 316 files identical except the git hash (and the echoed key, if written out); all existing tests pass | bit for bit |
| B flux, 104 `fit` columns, 8 gas mixtures | largest difference **0.00025 W/m2** | 0.005 |
| B heating | 0.00016 K/day | 0.01 |
| B optical depth, made-up columns | 7e-10 relative | 5e-5 |
| B 42 terms (made-up vapour classes) | flux within 0.00022 W/m2 | 0.005 |
| C exact tests | all pass | |
| E restart; 1 and 3 threads | bit for bit | |
| E 2 days of T21 | runs, all fields finite; energy closure of the run-health record -0.12 W/m2 (today's scheme on the same days: -0.09) | |
| E single column, 10 days | runs; largest energy residual 6e-9 W/m2 | |

**D, both forms against RRTMG** [W/m2]

| | today | `few_band` | with CH4 1.9 and N2O 0.33 ppm | limit |
|---|---|---|---|---|
| test 4: OLR at 288 K | 246.2 | 256.4 | 254.2 | 251.1 ± 8 |
| test 4: slope 265-300 K | 1.716 | 1.922 | 1.954 | 1.7-2.5 |
| test 5: 400 → 800 ppm | 4.62 | 4.13 | 4.06 | 2.5-5 |
| P3 criterion 2: OLR rms, 378 columns, 0.3-1 bar | 3.60 | **8.88, missed** | **8.33, missed** | 8 |
| the same without 12 columns with vapour above 0.1 kg/kg | 3.39 | 6.59 | 5.78 | |
| criterion 2: down at the ground | 6.71 | 4.98 | 5.24 | 8 |
| 2 and 3 bar, recorded: OLR / down | 15.6 / 9.8 | 4.9 / 9.4 | 7.4 / 10.4 | none |

- **The miss of criterion 2 belongs to the form, not to the copy.** It comes from 12 columns at 310 K with more than 0.1 kg/kg of vapour, outside the stated range. Today's scheme was fitted to these very columns; the new form was not.
- Test 2 (shortwave) is unchanged: no line of the shortwave was touched.
- **Aerosol** of 0.02 in one Earth-like column (288 K): OLR -0.50 today, -0.54 with `few_band`; down at the ground +1.95 and +2.28.
- **Cost, roughly, on a busy machine:** the 2 days of T21 took 16.0 s instead of 11.7 s (4 threads, one run each). No timing per radiation call for 36 and 42 terms: another run uses the machine until the night, so it would not be fair.

**Known limits.** Warnings of the start are in the log and the run-health record; those during a run (temperature, vapour) are in the log only. `toyclim radiation` gives only the latter.
