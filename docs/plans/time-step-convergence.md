# Does the model's column converge as the time step shrinks, and what decides it? (question 285)

A reading. No repair, no default, no constant, no tuning. Written on 2026-12-24 before the first number of this series.
Ordered because outgoing longwave over the tropical sea changed by +3.9 ± 1.8 W m⁻² in 3-D when the step was halved (question 278, `docs/plans/rain-bursts.md`).

**Known beforehand, from question 278** (column S1 below, plain forward step, days 51–100): outgoing longwave 215.8, 242.4, 240.3, 239.4, 238.9 W m⁻² at 30, 15, 7.5, 3.75, 1.875 min; cloud cover 0.647, 0.293, 0.322, 0.335, 0.342; rain 2.68, 3.30, 3.26, 3.25, 3.24 mm/day.
So for this column the series is expected to shrink. That row is no blind test.

## 1. A point from the code that shapes the test
**The column and the globe do not mean the same by "15 min".** The column steps plainly forward: physics over Δt. The globe steps by leapfrog: physics is computed from the time level n − 1 and applied over **2 Δt**, in two interleaved chains that only the time filter ties together (`primitive/physics_step.rs`).
At 15 min the globe's physics therefore takes steps of 30 min. In question 278 the forward column at 30 min was in another, much cloudier state than at 15 min. So two ways of stepping are read:
- **F**, the column as it is;
- **L**, the globe's way in the column (test code): two levels, physics from n − 1 over 2 Δt, the globe's filter (ν 0.1, α 0.53 per step) on temperature, humidity and wind (after it the column's vapour mass is restored, as the globe restores its own); the ground takes fluxes × Δt, as in the globe.

L is the reference for all statements on the globe. It still has no dynamics: no transport, no waves, no semi-Lagrangian scheme, no diffusion, no fixers.

## 2. Columns
All L26, wind 5 m/s, sun constant, 300 days, **last 200 read**, 8 starts 0.01 K apart.

| | column | why |
|---|---|---|
| **S1** | `rce_400.toml`: sea, 2 m slab, S/4 at cos z 0.5, 400 ppm; diagnostic clouds, no fixed albedo | moist, convects; the column of question 278 |
| **S2** | S1 with the sea fixed at 290 K | moist, convected at 290 K in question 278, no feedback through the sea |
| **S3** | S1 without clouds | separates the clouds |
| **D** | S1's sun and radiation over dry land (one layer, 2·10⁵ J m⁻² K⁻¹, albedo 0.3), no water at all, dry convection | dry |
| **H** | strong-sun benchmark `ks15_s2000_p2_t21.toml` (gray, `sbm`, 1 m slab, albedo 0.35), taken at the equator: sun 2000/4 × (1 + 1.2/4) = 650 W m⁻² (`system/orbit.rs`; the first version of this plan had 600) | hot; no clouds in that benchmark. The 3 bar cases of the same benchmark have no convection, so they cannot serve here |

If a column does not convect in the noise runs (S1, S2, S3, H), it is named and replaced once: S2 by S1 with wind 2.5 m/s, H by the same benchmark at 1360 W m⁻².

## 3. What is read
Means over the last 200 days: outgoing longwave and absorbed sunlight, all-sky and clear-sky, net at the top; cloud cover, and by level; liquid and ice path; column vapour; rain, convective and large-scale; ground temperature; T, q and relative humidity by level; heating by convection, condensation, radiation and mixing by level;
showers: spacing (steps, hours), length, share of steps on.

**Limits L** ("matters"):

| | L | from |
|---|---|---|
| outgoing longwave, absorbed sunlight, net at the top, clear-sky both | 1 W m⁻² | a third of the tuning's own tolerance for the net balance, ± 3 (`docs/tuning.md`, N1); also the limit of question 278 |
| cloud cover | 0.01 | question 278; an eighth of the tuning's 0.08 (E3) |
| cloud liquid, ice | 5 % of the value, at least 1 g m⁻² | [mine] |
| column vapour | 2 % | question 278 |
| rain, total | 5 % | question 278 |
| convective share | 0.05 | question 278 |
| ground temperature | 0.2 K | [mine], about 1 W m⁻² at the top |
| any level: T, relative humidity, cloud cover | 0.5 K, 0.02, 0.02 | [mine]; the worst level counts, those above σ 0.05 are left out |

**Chance error e** of a difference: the larger of the standard error over the 8 starts and over ten 20-day blocks.

**Noise first.** Before any other step length runs: every column at 15 min, F and L, with starts 1–8 and again with starts 9–16. The two groups are equal but for the start. If their difference is beyond L or 2e > L, that quantity is marked "not judgeable" in that column, or the run is lengthened once to 900 days, for all steps alike.
The limits may be **loosened by nothing** after that; the freeze is committed before the series runs.

## 4. The series
F and L at 15, 7.5, 3.75, 1.875 min; F also at 30 min, beside it. d₁ = X(15) − X(7.5), d₂ = X(7.5) − X(3.75), d₃ = X(3.75) − X(1.875).
A scheme that is right in the limit and wrong in first order halves its difference with every halving: d₃ = d₁/4. Something done per step keeps d₃ = d₁ (or grows). The border is put at the middle in ratio, one half.

| verdict, per quantity | rule |
|---|---|
| **does not matter** | abs(d) + 2e ≤ L for all three |
| **converges** | abs(d₃) + 2e₃ ≤ ½ (abs(d₁) − 2e₁) |
| **does not converge** | abs(d₃) − 2e₃ ≥ ½ (abs(d₁) + 2e₁), and abs(d₃) − 2e₃ > 0 |
| **undecided** | else |

Beside "converges": the error left at 15 min, d₁ + d₂ + 2 d₃ (first-order rest). If it is beyond L, **15 min is too coarse for that quantity**. A jump into another state between two steps (cover changes by more than 0.2) is named as such; there the rule says little.

## 5. The cause, only for columns and quantities that matter
All in L at 15 min, one change at a time, test code only:
- **15/15** the reference; **7.5/7.5** the target; **15/7.5**: whole physics twice per step, each over half of 2 Δt, with leapfrog and filter at 15 min;
- **one scheme twice**, the others once: convection; condensation; boundary layer with the ground's exchange; dry adjustment. The clouds are a diagnosis from the state and from the convective rain of the last step: calling them twice changes nothing. In their place: clouds made from the mean convective rain of the step's two halves (with convection twice),
  and clouds made from the convective rain averaged over a fixed 2 h;
- **filter per second instead of per step:** 7.5 min with ν 0.05, and 15 min with ν 0.05.

Share s = (X(change) − X(15/15)) / (X(7.5/7.5) − X(15/15)). **Decides:** s − 2e ≥ 0.5. **Does not:** abs(s) + 2e ≤ 0.25. Else: takes part, or undecided. Shares need not add up to 1.

**Conservation before use.** Every test stepping passes a test of its own: column + ground energy residual ≤ 1e-6 W m⁻² and water residual ≤ 1e-9 kg m⁻² s⁻¹ in every step (the limits of the present column tests, `scm/tests.rs`), and with no change asked for, F is bit for bit the present column.
**If a scheme does not conserve when called twice: stop and report.**

## 6. What cannot be learnt here
The column has no dynamics: transport, waves, vertical motion, diffusion and fixers are absent. "Step of the dynamics" means here only the leapfrog with its filter. A column that converges does not prove that the globe does.

## 7. Then
List of what is written per step instead of per second, with file and line (section 9), and the design of the 3-D reading of the balance at the top (section 10). No 3-D run.

## 8. Before the first number was read
Code and tool were reviewed (`/code-review`, medium): eight findings, all right, all repaired; the noise runs made before that were not read and are made again. The main ones: the leapfrog's filter lost or made vapour; the sun of column H was wrong; for profiles every level must be judged, not only the one with the largest change; the error of a share counted the common runs twice.
Conservation: every way of stepping closes energy to 1e-8 W m⁻² and water to 1e-16 kg m⁻² s⁻¹ in every step. Over snow and ice "boundary layer twice" and "physics twice with leapfrog" are not used: there my handing of the two halves' mean flux to the ground does not close (0.16 W m⁻², melting snow), while the schemes themselves do when the halves follow each other. No column of this plan has snow or ice.

## 8a. Noise read, limits frozen (before any other step length ran)
256 cases at 15 min (the three added columns included), two equal groups of 8 starts each: **every quantity of every column is judgeable**, but for one level (S4 in F, cloud cover at σ 0.433: 2e 0.025 against 0.02); it is left out. No lengthening. The largest differences between equal groups are 0.28 W m⁻² (S1, absorbed sunlight) and 0.23 W m⁻² elsewhere; limits stay as in section 3.
But the time course showed that three columns do not serve as hoped:
- **S1 is not steady.** It warms (304 to 310 K), its cover climbs from 0.4 to 1.0, and near day 220 to 260 convection stops for good; the net balance then falls from +30 to −57 W m⁻². The mean over the window mixes two states, and the day of the change decides it. Question 278 read days 51 to 100, before that. S1 is run and shown, but **its verdicts are not counted**.
- **H does not convect**: all its rain is large-scale. Its replacement by the rule of section 2 (1360 W m⁻², 442 at the equator) does not either.
- S3 and H still warm by about 1 K per 20 days (balance +30 and +80 W m⁻²). All steps are read over the same days, so the comparison holds, but it is one of drifting columns.

A pilot at 15 min only (one start, F and L, 49 columns: sea fixed at 285 to 303 K with winds 2.5, 5, 8 m/s, with and without clouds; other suns; `out/timestep/pilot`) looked for steady columns that convect. **Three are added, none is taken out:**

| | column | at 15 min |
|---|---|---|
| **S4** | S1 with a sun of 280 instead of 340.25 W m⁻² | convects, near balance (−1 to −3 W m⁻²), 291 K |
| **S5** | S2 without clouds | convects, steady |
| **G** | H at 325 W m⁻² (S 1000 W m⁻²), so the gray benchmark physics, but no longer a strong sun | convects, near balance (+2 W m⁻²), 301 K |

This choice departs from the replacement rule of section 2 and was made after seeing F beside L at 15 min, so the size of that one difference was known; no series number was. The counted convecting columns are S2, S3, S4, S5, G. **No warm sea (295 K and more, fixed) convects in this column at any of the winds tried**; the warm tropical sea of the globe has no steady counterpart here.
