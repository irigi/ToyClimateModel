# How heat reaches the ground under stable air: plan of the measurement (2026-12-23)

Branch `night-coupling`; owner's order in the entry "2026-12-23 (13)" (branch `coord-rulings-2026-12-23`), questions 233 and 234.
**Written before any new number was computed.** Known before: the entries of 2026-12-21 (DTR), 2026-12-22 (item 1 budget; item 9 flux) and
2026-12-23 (4) (item 1 with the paper's set-up); their numbers are repeated here only as inputs. A measurement: nothing is repaired, tuned or
proposed as a default; no benchmark changes status. Order: each place by itself first (parts 1–3), then the common questions (parts 4–5).

## Quantities (all three places)

Ground budget: C dT_s/dt = SW + LW↓ − LW↑ − H − LE. Terms in W m⁻², positive = warms the ground. "Turbulent" = −H − LE. Beside them: T_L − T_s
(lowest level, σ 0.9925, minus ground), dry static energy difference, wind at the lowest level, bulk Richardson number Ri_a as the code forms it, and the heat
exchange coefficient C_H used. Where a run saved no C_H it is recomputed from an instantaneous state (restart, or 5-day field) with the code's formula. Such a
recomputation counts only if it reproduces a saved flux or u* within 10 % at the median.

**Offline replacement ("frozen air").** Air temperature, wind and LW↓ held, the ground balance solved for T_s with (i) the code's law (Louis 1979), (ii) the law of
Frierson et al. (2006, eqs. 13–14, opened), (iii) no exchange, (iv) unlimited exchange. It ignores that air which gives heat away cools, and that mixing brings down warmer air
from above; so (iv) is a ceiling for the first and not for the second. Both limits are written beside every number.

**Share of an error explained by a process** = change of T_s it can give / temperature error. ≥ 0.7 main cause; 0.3–0.7 part; < 0.3 small; "undecided" when the reading error
of the reference moves the share across a limit, or when the two limits of frozen air could.

## Part 1. Item 1 (Merlis & Schneider 2010, fast; slow as contrast)

Data: `out/item1_paper/ms10_{fast,slow}_paper_t42` (means of days 3500–4000 and the end state), `out/item1/ms10_*_heat_ps` (T21, older set-up, budget by level).
Regions: night side, antisolar bands 0–20, 30–50, 60–90°, the rows poleward of 80°, the coldest point.

References (figures opened; contour interval 10 K, reading error ± 5 K, ± 3 K for the abstract's "does not fall below ∼240 K"):
T_s: Fig. 1 fast, no 240 K contour, poles 240–250; slow night just below 250 (the 250 K line lies on the terminator). Near-surface air on the antisolar section: Fig. 13a (fast), poleward of about 78°
between 230 and 240 K near σ 0.8–0.97 and 240 or a little less at the ground, 250 ± 5 K at low latitudes with an inversion below 260 K; Fig. 9a (slow), 250 K line near σ 0.96, 260 near 0.90, 270 near 0.77.
**Not comparable:** the paper prints no surface flux, no exchange coefficient, no wind on the night side, no LW↓.

- 1a. LW↓ or turbulence: which carries the ground? Needed for the pass limit: σ(237⁴ − T_s⁴) and for 240 K.
- 1b. Is the low air as warm as the paper's? If T_L is colder than the paper by as much as T_s is: the fault is in the air (transport, subsidence, radiation), not in the exchange.
  If the low air is as warm as the paper's and only the ground is cold: the exchange.
- 1c. Frozen air with (i)–(iv). If even (iv) stays below 237 K at the coldest point, more exchange with the lowest level alone cannot repair the item.
- 1d. Optical depth of the code against eqs. 2.2–2.3 level by level at half levels, from code and from the end state; and LW↓ recomputed independently from the saved state. Allowed: 1 % in τ, 1 W m⁻² in LW↓.

## Part 2. Item 9 (Kaspi & Showman 2015, 1 → 3 bar)

Data: `out/item9/ks15_{p1,p3}_flux_t21`. References read off Fig. 14 and 15 (page opened): pole T_s 258.5 → 267 K, equator 301 → 304.5 K (± 1 each); maximum poleward eddy MSE flux 5.6 → 7.1 PW,
at 60° about 2.2 → 2.9 PW (± 0.2). Error in question: the pole warms by about 4 K, the paper by about 8.5 (± 1.4).
**Not comparable:** surface fluxes and the vertical flux of question 167 (definition not printed).

- 2a. The four terms at 60–90° and in the last row, 1 bar, 3 bar, change; T_L − T_s; is the air there stable at all?
- 2b. The change of T_s split by term, ΔT_s = Δ(term)/(4σT³).
- 2c. "Does not carry more" or "carries it and does not bring it down": poleward eddy and total MSE flux, and heat convergence poleward of 60°, against Fig. 14a (eddy with eddy).
  Eddy flux rises as in the paper (within ± 0.4 PW at the maximum and at 60°) and the pole still lags: not brought down. Rises less: not carried.
- 2d. Ceiling: T_L − T_s at the pole in both runs. Its change is the most that a change of the exchange with the lowest level can give; against the missing 4 K.

## Part 3. Earth (gate year, prescribed sea temperature; 35 stations)

Data: hourly stations and 5-day fields of `gate_view`, ISD 2011–2020. The split of the range is known: maximum −2.17 K, minimum +0.90 K.
- 3a. Mean night budget (local 21–5 h, no sun): LW↓, LW↑, H, LE, remainder = heat out of the ground and snow.
- 3b. Nights sorted by wind and cloud. Night minimum = lowest hourly 2 m temperature from 18 to 8 h local. Terciles of the mean 10 m wind (21–5 h) within each calendar month and station, the model's nights by the
  model's wind, the observed nights by the observed wind. Quantity: (minimum on calm nights − minimum on windy nights), and the same for the fall from the evening (18–20 h) to the minimum. The error of the calm
  third minus the error of the windy third, mean over stations with 95 % interval from resampling stations. Interval above 0: worst on calm nights, too much exchange in stable air is supported.
  Interval includes 0 and the half-width is below 0.5 K: alike on all nights, ground or level thickness. Below 0: against too much exchange. Wider: undecided. ISD has no cloud, so the cloud sort is of the model alone and is not a comparison.
- 3c. The ground: response of T_s to the night's heat loss in the model's soil (2.0e6 J m⁻³ K⁻¹, 1.0 W m⁻¹ K⁻¹; thermal inertia 1414 W m⁻² K⁻¹ s^½).
- 3d. Frozen air with the four laws at land cells in local night (5-day fields), change of T_s and of the 2 m temperature.
- **Not comparable:** no observed ground flux, no inversion and no turbulent flux exist at the stations. A flux range from another place (CASES-99: −5 to −30 W m⁻² in the first night, Svensson et al. 2011, opened) is named as order of magnitude only.

## Part 4. Question C: one process for items 1 and 9?

Yes only if the same term is the main cause in both by the shares above and with the same sign. No if the main terms differ, or the term's sign differs. Otherwise undecided.

## Part 5. Question D: one process for the cold locked night and Earth's warm nights?

(a) Sign: more exchange warms every ground that is colder than its air. So a common factor on the exchange moves both the same way, and cannot repair opposite errors; this holds by the balance itself and is checked by 1c and 3d.
(b) Hypothesis to test (advisor): one law, too strong in weakly stable air and too weak in very stable air. It needs all three: Earth's nights lie at smaller Ri_a than the locked night side (overlap of the two area-weighted
distributions of Ri_a below 0.5); the published law (Frierson) moves T_s down on Earth's nights and up on the locked night side; and the changes reach a share ≥ 0.3 of each error. One failing: this form is refuted for this law; any
other law with the same overlap test stays "not excluded". Overlap ≥ 0.5: the same Ri_a would have to be both too strong and too weak, one law of Ri_a cannot explain both.
(c) What else differs: wind, Ri_a, length of the night (endless; about 12 h) against the ground's time scale, heat capacity, radiation scheme (gray; bands), level heights, vapour. A table, each with its number.

## Part 6. Short runs (only after the coordinator's go; ≤ 2 h, ≤ 4 threads, release build, existing keys only)

- R1. GABLS1 on the model's own levels and step, against the large-eddy band (paper to be opened before the case is written): boundary-layer height, u*, surface heat flux. If the single-column mode cannot prescribe a falling
  ground temperature with existing keys, it is not run and that is reported.
- R2. One column of our own, ground free, no sun, dry air, geostrophic wind 2, 4, 8, 16 m s⁻¹, to steady state or 200 days: T_L − T_s, C_H, H. At what wind does the ground decouple? A record, no reference.
- R3. Item 1 fast at T21, continued 700 days with `[boundary_layer] gustiness` 1 (control) and 5 m s⁻¹: how far T_s and T_L of the night side follow a stronger exchange when the air is free to cool. A sensitivity to test
  frozen air, not a proposal; T21 because T42 is over 2 h, so it speaks for T21 only.
- R4. Gate Earth, one January and one July from saved restarts if within 2 h, with hourly temperature and wind of the lowest level at the stations: splits the day's −2.17 K into the 2 m diagnosis and the mixing. Only if output keys for it exist.
A run is dropped if parts 1–5 already decide its question. None is added after a result.

## Changes after the first numbers (2026-12-23)

- Part 2: the reading of Fig. 14a at 60° was wrong. Enlarged: 2.1 → 2.3 PW (± 0.1), not 2.2 → 2.9. Both readings are reported.
- Part 1: test added, the paper's polar air (Fig. 13a, contours at the edge of the frame) in place of ours in the ground balance.
- R1 falls away: the single-column mode cannot prescribe a falling ground temperature with existing keys.

## R2 and R3: plan (2026-12-23, before any run; ruling on question 233, entry "2026-12-23 (15)")

Purpose: does the frozen-air estimate (change of T_s with air, wind and LW↓ held) say the right thing when the air may answer? Nothing is judged against a paper, no run is added or changed after a result,
and neither run counts toward item 1. Release build, at most 4 threads, start only on the coordinator's word.

**Strength of the change.** Gustiness 6.3 m/s instead of 1, both runs. It imitates the exchange difference between the two laws: in the end state of `ms10_fast_paper_t21`, stable cells of the night side, ρ c_p C_H V is 7.25 W m⁻² K⁻¹ with the
model's law and 10.59 with that of Frierson et al. (2006); the model's law gives 10.59 with gustiness 6.3 (`tools/night_coupling_gust.py`). Per region the equal value differs (4.3 to 8.4; 5.6 poleward of 80°), so the match holds for the
night side as a whole. The temperature played no part in the choice.
**What it cannot do:** gustiness is not Frierson's law. It raises the exchange most where the wind is weak, and also evaporation and drag on the day side. A change of the night side may therefore come from the day side; the air's part is reported apart.

**R3.** `ms10_fast_night_{control,gust}_t21.toml`: `ms10_fast_paper_t21` continued from day 4000 to 4700, gustiness 1 and 6.3, days 4200–4700 averaged. Expected time under 1 h each on 2 threads (from 9639 s for 4000 days).
Regions: night side; night poleward of 80°; the coldest point for information. Measured: ΔT_s (gust − control), ΔT_L, ΔLW↓, Δ(−H), global mean T_s and evaporation; **frozen** ΔT_s = mean over the control's 25 snapshots (every 20 days) of the frozen-air
change for gustiness 1 → 6.3. **R = ΔT_s / frozen ΔT_s.** Interval: five blocks of 100 days, each with its own R, 95 % by Student's t (factor 2.78/√5).

| R with its whole interval | meaning for the frozen-air shares of item 1 |
|---|---|
| 0.7 to 1.3 | they hold as estimates, at T21 |
| below 0.7 | too large: the air cools as it gives heat; the share of the exchange (0.13–0.32) is an upper bound. Below 0.3: of no use |
| above 1.3 | too small: mixing from above or the day side adds; the share is a lower bound |
| interval crosses 0.7 or 1.3 | undecided |

If the global mean T_s changes by more than 1 K, or evaporation by more than 10 %, the change is not a night-side effect alone and R is reported but not read by the table ("undecided: planet changed").
A run that stops, or a spectral Courant number above 0.8 in more than 1 % of the steps, is reported and not repeated with other settings. It speaks for T21 only; T42 judges item 1.

**R2.** `cases/scm/night/free_ground_u{02,04,08,16}_g{1,6}.toml`: dry column, no sun, geostrophic wind 2, 4, 8, 16 m/s, gustiness 1 and 6.3, 20 days (8 runs, minutes). Start: isothermal 240 K. Nothing heats the column, so there is
no steady state (the plan above expected one); read are the means of days 3–10, and days 15–20 beside them. Measured: T_L − T_s, Ri, C_H, −H, LW↓, turbulent share of the ground's gain.
- Decoupled: turbulent share below 5 %. Coupled: above 20 %. Between: weakly coupled. Said for each wind.
- Frozen air: R as above, from the g6 minus g1 change of T_s against the frozen change in the states of the g1 run. The column has mixing from above but no heat brought in from the side. Same limits, no interval: a value within 0.1 of a limit is undecided.
- If R2 and R3 disagree in class, R3 counts for item 1, and the difference is reported as the part of the circulation.
- No statement about Earth or about which law is right follows from either run.
