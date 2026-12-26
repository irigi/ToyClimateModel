# Our mixing near the ground under stable air, tested by itself in one column (GABLS1)

Plan of 2026-12-26, part c of the investigation week. **Status: section 6 FROZEN as written by the coordinator, decided 2026-12-26 19:39, no number of our own model known.** Question 316 decided: the driver alone, no key, no change of the model code. **Run once on 2026-12-26 at 19:51; result: `docs/progress.md`, "2026-12-26 (stable-column, 2)": F, O and O30 "mix too much".**
A measurement: no verdict on a benchmark, no tuning, no changed default. It says nothing about P7 item 9. Whether it bears on the South Pole or the Southern Ocean is an open question.

## 1. Sources, all read in full unless said otherwise
| short | what | where found |
|---|---|---|
| **B06** | Beare et al. (2006), An intercomparison of large-eddy simulations of the stable boundary layer, Boundary-Layer Meteorol. 118, 247–272, doi 10.1007/s10546-004-2820-6. **Read: the authors' accepted manuscript (dated 13 July 2004, 32 pages); pages below are its own.** The printed version was not to be had | Bergen University's deposit, now in the Norwegian archive NVA (nva.sikt.no, record 0198cc814c12-56f7ea9d-920e-4366-810e-637ca64a515f) |
| **C06** | Cuxart et al. (2006), Single-column model intercomparison for a stably stratified atmospheric boundary layer, same journal 118, 273–303, doi 10.1007/s10546-005-3780-1. Read: the publisher's typeset online version, 31 unnumbered pages; pages below are 272 + PDF page | the first author's project page turbulencia.uib.es/gabls (`1dcomp.pdf`), in the Internet Archive, copy of 2009-12-12 |
| **D-LES**, **D-SCM** | the instructions to the participants (MacVean 2003, 5 pages; Cuxart 2003, revised 2006, 5 pages) | gabls.metoffice.com and the page above, both in the Internet Archive |
| **data** | the participants' own output for C06: 20 column-model files, mean and standard deviation of the large-eddy models at 3.125 m (`dades_gabls.tar`; folder `pre_GABLS`, before anyone adjusted a scheme) | the page above |

Files (not in git): `ToyClimateModel/out/papers/` `beare2006_accepted.pdf`, `cuxart2006.pdf`, `gabls1_les_description.pdf`, `gabls1_scm_description.pdf`, `gabls1_data/`. Reference numbers below: `tools/gabls1_reference.py`, which reads the published data only.

**The data are those of the paper:** h, surface heat flux and u* of the last hour were compared with C06 Table IV (p. 287), large-eddy mean and all columns: they agree within the rounding, except h of ECMWF-MO and Louvain-ε, where the table has the value at the end (282 and 208 m) and not the hour's mean (285 and 202). Large-eddy = LES below.
Three defects of the data: the LES time series ends at 8.5 h (in C06 Fig. 2 as well); the LES mean of the y-stress is near zero, which contradicts its own wind angle, so it is **not used**; the heat lost by the LES mean profile (205 K m up to 400 m) is 17 % less than its surface flux summed over the time (248), so its temperatures are shown but not used for a verdict.

## 2. Is it the right case?
**Yes, for one kind of night: windy and weakly stable.** It was made for this question ("why do climate models require more mixing …", B06 p. 2), it switches off radiation and soil, all constants are printed, and 20 column schemes have run it, among them five operational ones after Louis (1979, 1982), three of the operational ones on their own grids.

| | bulk Richardson number between ground and our lowest level |
|---|---|
| this case, from the LES mean at 58 m (computed here) | **0.05** |
| Earth's land nights, our model (entry "2026-12-23 (14)") | median 0.13, 10–90 % 0.04–0.78 |
| locked planet, poleward of 80° | 0.05–0.12 |

- So it stands at the **mild end of Earth's nights**. That is where our nights are most in error (windy +1.3 K, calm +0.5 K), but a good result says nothing about calm, very stable nights.
- The ground's temperature is prescribed, so the ground cannot let go of the air (C06 p. 276, 284). Warm nights by heat from the soil cannot show here.
- The reference is itself a model. C06 p. 284: the LES mix slightly too much, less so at finer resolution.
- Harder cases exist in the same series (GABLS3 with a real night, GABLS4 over Antarctica). Their papers were **not** read; not proposed for this week.

## 3. The case
| quantity | value | source |
|---|---|---|
| geostrophic wind | 8 m/s in x, 0 in y, same at all heights | B06 §2 p. 3; C06 §2 p. 276 |
| Coriolis parameter | 1.39e-4 s⁻¹, "73° N" | same. With Earth's rotation 73° gives 1.395e-4; **we take 72.38°, which gives 1.39e-4** |
| start, potential temperature | 265 K up to 100 m, then +0.01 K/m (268 K at 400 m) | B06 p. 3; C06 p. 276 |
| start, wind | geostrophic, zero at the ground | B06 p. 4; C06 p. 276 |
| moisture, radiation | none | C06 p. 276 |
| ground temperature | 265 K, falling by 0.25 K/h without a break (262.75 K at 9 h) | B06 p. 3; C06 p. 277 |
| roughness | 0.1 m for momentum **and** heat | B06 p. 4; C06 p. 277 |
| recommended surface law | ∂u/∂z = u*/(κz)(1 + 4.8 z/L), ∂θ/∂z = θ*/(κz)(1 + 7.8 z/L), κ = 0.4 | C06 eqs. 1–2 p. 277; B06 p. 4 |
| constants | g 9.81 m/s², θ₀ 263.5 K, ρ₀ 1.3223 kg/m³, p_s 1013.2 hPa | C06 p. 277; B06 p. 4 (without p_s) |
| domain, grid, step | 400 m; column models 64 layers of 6.25 m, first mass point 3.125 m, 10 s; own grids allowed; also proposed 25, 50, 100 m | C06 p. 276; D-SCM p. 2 |
| duration, averages | 9 h; profiles and surface values: **mean of the ninth hour**, every step | B06 p. 4; D-SCM pp. 2–3 |
| depth h | height where the stress has fallen to 5 % of its surface value, divided by 0.95 | B06 p. 4; C06 p. 284 |
| turbulence at the start | only for schemes with turbulent energy: not needed | C06 p. 276 |

## 4. Published results
**LES at 3.125 m, eight models, ± one standard deviation** (C06 Table IV p. 287; more digits from the data):

| | mean ± σ | mean ± 2σ | beside it |
|---|---|---|---|
| h [m] | 177 ± 16 | **145–209** | 168–204 in the eight models; 149–204 at 1 to 3.125 m (B06 Table IV p. 19). B06's mean is 182: another averaging |
| −w′θ′ at the ground [K m/s] | 0.0117 ± 0.0016 | **0.0085–0.0149** | 0.0094–0.0148 at 2 m resolution, from B06 p. 6 (buoyancy flux 3.5–5.5e-4 m² s⁻³). 0.0117 is 15.5 W/m² |
| u* [m/s] | 0.287 ± 0.021 | **0.245–0.329** | 0.24–0.28 at 2 m, B06 p. 6 |
| angle between surface stress and geostrophic wind | 35° ± 3 | **29–41°** | C06 Table IV |
| Obukhov length [m] | 149 ± 31 | 87–211 | |
| height of the strongest wind | 150–205 m (range, C06 Table V p. 290) | | 9.4 m/s at 160 m in the mean profile |

**Column models** (C06 Table IV; seven "operational", twelve "research"):

| | h | −w′θ′ | u* | angle |
|---|---|---|---|---|
| operational | 285–483 | 0.013–0.027 | 0.29–0.36 | 21–36° |
| research | 120–290 | 0.005–0.018 | 0.25–0.34 | 30–46° |

**LES mean profile, ninth hour** (data; σ in brackets):

| height | 10 m | 25 | 50 | 100 | 150 | 200 |
|---|---|---|---|---|---|---|
| wind [m/s] | 3.55 (0.34) | 4.74 (0.32) | 6.04 (0.33) | 8.00 (0.49) | 9.32 (0.42) | 8.67 (0.52) |
| wind angle | 34.8° | 32.8 | 29.6 | 21.8 | 10.6 | 0.1 |
| θ [K] | 263.36 (0.06) | 263.52 (0.05) | 263.70 (0.04) | 264.06 (0.09) | 264.61 (0.23) | 265.72 (0.38) |

What the paper says about models that mix too much: warmer than LES in the lower part, colder above, no strongest wind near the top, h too large (C06 pp. 288–289). Changing the grid up to 50 m mattered little; the height of the **first point** mattered more (C06 p. 291).
Figures opened: C06 Fig. 2 and 3. In Fig. 2 the depth of the first-order schemes (left) climbs to 290–430 m within two to four hours, while the grey LES band stays at 160–190 m; in Fig. 3 their temperature lines cross the grey band from the warm to the cold side at about 150–200 m. No number was read from a figure.

## 5. Our column
**The scheme, corrected against the order.** Louis (1979) is used on the stable side only for the exchange between ground and lowest level (`surface_flux.rs`). The mixing in the air is another law: a prescribed curve of K up to a depth h where the bulk Richardson number reaches 1, zero above, the same K for heat and momentum, reduced under stable air after Frierson et al. (2006, eqs. 16–20; as cited in `boundary_layer.rs`, not reopened).
The two are not one consistent pair: the air's formula was made for Frierson's own surface law. The test can therefore fail in either part, and section 6 keeps them apart.

**Our layers in this case** (L26, computed from the initial state):

| layer | 0–116 m | 116–348 m | 348–786 m |
|---|---|---|---|
| full level | **58 m** | 231 m | 565 m |
| LES mean over the layer: wind, θ | 6.09 m/s, 263.74 K | 8.39 m/s, 266.07 K | initial state |

- **The whole LES boundary layer (177 m) is one and a quarter of our layers.** The three weather models that ran on their own grids had 6 to 8 points below 400 m (C06 p. 277), the lowest air level at 9 to 21 m (data); we have two. Some models also tried layers of 100 m, but C06 (p. 291) describes that only in words. So for our own grid there is no published number to stand beside.
- **h cannot be judged on our grid.** A perfect stress curve ((1 − z/H)^1.5, B06 eq. 3 p. 10) known only at 116 and 348 m gives, by the 5 % rule, 280, 319 and 331 m for true depths of 145, 177 and 209 m. The strongest wind cannot be seen either.
- Surface heat flux, u* and angle can be compared on any grid: a perfect scheme would give the same values.

**What the column can do with today's keys:** geostrophic wind and rotation, no radiation, no convection, dry air, any layers (`sigma_half`), any step, both roughness lengths over a prescribed sea surface (`z0_ocean = [0.1, 0.1]`; the tile is only a name here: dry air, no ice forms while `fixed` is on).
**What is missing:**
1. a prescribed ground temperature that falls;
2. the initial profile (the keys know only a constant lapse rate from the lowest level);
3. hourly means of profiles, and the fluxes between the layers.

2 and 3 go into a driver of the kind of `examples/bomex.rs`, outside the model: initial state from the printed profile as layer means, fluxes from what the mixing step changes in each layer, summed from the top. θ is taken against the surface pressure, so that it equals T at the ground.

### The key (for 1) — NOT built (question 316: the driver alone)
`[scm.surface] t_trend = -0.25`, in K per hour, any sign.
- **Single column only:** it stands in the `[scm]` block, which the globe does not read. General: any planet, any prescribed surface.
- Needs `fixed = true`, else refused at load; so refused for land, which has no prescribed temperature today.
- During the step from t to t + Δt the ground has `t_initial + t_trend·(t + Δt)`, the value at the end of the step, as in the implicit scheme. Computed from the clock, not added up, so no round-off drift.
- **Off (absent): the branch is not entered.** Shown by: byte-identical output of all cases in `cases/scm` before and after, and `scripts/regress` for the globe.
- Tests before use: 262.75 K after 9 h at 10 s and at 30 min; the heat the air loses equals the summed surface flux (energy residual < 1e-6 W/m², the limit of `scm/tests_case_keys.rs`); refusals; trend 0 gives bitwise the run without the key.

**A way without the key (question 316).** The driver is needed anyway, and it can set the same temperature before each step through the column's public field `surface.t_ml`, as `bomex.rs` does with its forcing. Same numbers, no change to the model, no neutrality to show. My advice: this way, unless the key is wanted for other cases. The owner's decision allows the key; it does not become wrong by not being needed.

## 6. Runs, limits, readings (FROZEN 2026-12-26 19:39, before the first run)
All with the model's defaults (gustiness 1 m/s, friction heats the air, Ri_c 1), the case's roughness, dry, 9 h.

| run | layers | step | question |
|---|---|---|---|
| **F** | 64 of 6.25 m, above 400 m growing until they meet L26 | 10 s | **the scheme** |
| F3 | 3.125 m up to 400 m | 5 s | is F converged? |
| F-g0, F-h0 | as F | 10 s | F without gustiness; without heating by friction (the case has neither). Information |
| G25, G50, G100 | 25, 50, 100 m up to 400 m | 10 s | where between F and O the change comes. Information |
| **O** | L26 | 10 s | **the grid** |
| O15 | L26 | 15 min | the step. Information |
| **O30** | L26 | 30 min | **the globe's step at T42**: it computes the physics over twice its 15 min |
| S | none | none | the surface law alone: Louis against C06 eqs. 1–2, both fed with the LES wind and temperature at 3, 10, 25 and 58 m. Information; the recommended law is meant for the lowest tens of metres |

**Before anything is read:** energy residual < 1e-6 W/m² in every step; ground 262.75 K at the end; F and F3 differ by less than 1σ in h, −w′θ′ and u*. If not, F is replaced once by F3 with a still finer check; if that fails too, no verdict.

**Class of F** by three quantities, h, −w′θ′ and u*, each low, inside or high against mean ± 2σ of the LES (section 4):

| class | rule |
|---|---|
| **inside the published spread** | all three inside |
| **mixes too much** | at least two high, none low |
| **mixes too little** | at least two low, none high |
| **undecided** | everything else, or a class that would change if a value moved by the difference F − F3 |

If "too much": also said whether F lies within the range of the operational models of 2003 or beyond it.
**Class of O and O30** by −w′θ′ and u* only: both inside; too much = at least one high, none low; too little = at least one low, none high; else undecided.
**Grid and step matter** if −w′θ′ changes by more than 0.0032 K m/s, u* by more than 0.042 m/s or the angle by more than 6° (2σ each): O against F for the grid, O30 against O for the step.
Not judged, only reported: angle, Obukhov length, profiles in units of σ, height and speed of the strongest wind, h on the own grid.

**Tried on the published models, not on ours:** "inside" for WVU, York, Louvain-ε, SMHI and both of Stockholm; "too much" for all seven operational models, UIB-UPC, Louvain-L and the Met Office research model; "too little" for NASA; "undecided" for ECMWF-MO and Wageningen (only h too high). Sandia prints no h. This is the paper's own grouping, so the rule separates what it should.

**What each outcome would mean**

| F (scheme) | O30 (what the globe runs) | reading |
|---|---|---|
| inside | inside | the mixing is sound for windy, weakly stable air; look elsewhere for the warm nights |
| too much | too much | the scheme is a candidate for the warm nights of windy type; the sign is wrong for item 1 |
| inside | too much | the grid or the step, not the law, is the candidate: O tells which |
| too much | inside | two errors cancel in this case; no comfort for others |
| too little | too little | the wrong way for Earth's nights; a small part of item 1 at most |
| anything else | | written down as it is, no candidate named |

"Candidate" is the strongest word this test allows: the case does not contain soil, radiation, clouds or calm nights. **Expected: nothing is predicted here;** operational schemes of this family mixed too much in C06, which is not evidence about ours.

**Added while building, before any run of the table (limits untouched):** in F-h0 the scheme drops the wind energy it destroys, so its energy residual is that loss by construction; the driver adds the loss back before the test. "A value moved by F − F3" is read as one quantity at a time. The "still finer check" is F1, 1.5625 m and 2.5 s, made only if F and F3 fail. u* and w′θ′ are taken with the density at the ground, θ against the surface pressure, and a profile value of a step is the mean of its two ends.

## 7. Cost
Building and testing: one working day at most (guess). The runs: seconds to a minute each on one thread (guess, no timing exists). The driver scores runs, so it gets a code review first.

## 8. Questions (both decided 2026-12-26 19:39: 316 the driver alone, 317 frozen as written)
- **316** (coordinator): the key, or the driver alone (section 5)?
- **317** (coordinator): are the limits of section 6 frozen as proposed? Two choices are mine: the band of ± 2σ of the LES, and "two of three" for the class.
