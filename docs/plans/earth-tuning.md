# The one Earth tuning: the plan (APPROVED by the owner on 2026-12-30; frozen)

> **Approved on 30 December 2026, in the evening, as written in 1ecb97a. From here on this plan is frozen: no rule, limit, range or number in it is changed.** The owner's words, as recorded in the coordinator's `docs/progress.md` ("30 Dec 2026, evening"):
> 1. "Yes, the Earth tuning may run as written in the plan, with the three repairs switched on."
> 2. "Yes, the fine grid uses the weaker smoothing and the shorter time step on trial, by the limits in the plan."
> 3. "Yes, the coarse grid uses the weaker smoothing on trial as well, by the frozen rule in the plan. No planet test counts with the new value until I have agreed."
>
> The two points left to the coordinator (where the start run starts, the second T21 run) and the limit 1.14 are confirmed; the rule for T21 is agreed by the advisor (420). Everything below this box is the text of 1ecb97a, unchanged.

Paper only: no model run, nothing tuned, no default, SPEC.md or `docs/tuning.md` changed. **Nothing starts before the owner's word.** *Measured* = from saved runs; *estimated* = from saved offline work or simple sums; *guess* is marked. All fluxes in W/m²; "net" = heat the planet keeps at the top.

## In plain words, for the owner
**What is switched on.** Three repairs you have already agreed to: how the sea gives off heat and vapour, falling rain that partly dries up on its way down, and a smoothing of the air that no longer makes energy. A fourth change comes on trial: a five times gentler smoothing, with a shorter time step on the finer map. In its long test nothing got lost, and there was no strong gain either. The reason for it is that today's smoothing wipes out most of the energy of the smallest whirls, far more than most published models do.

**What is turned.** Five settings of the clouds: when cloud forms high up, how much water it holds (two settings), how much low cloud lies over cool seas, and the size of the droplets. One value each, the same for every planet.

**What decides.** First the model runs three years with today's settings and all repairs together. Then a quick calculation tries about a thousand combinations, and at most three (five if none is good enough) are run for real. They are compared with the observed Earth: clouds, cloud water, humidity, winds, rain. Today's settings stay unless another set is clearly better, and the winner must prove itself on three more years. No other planet has a say.

**What can go wrong.** The gentler smoothing and the drying rain have never run together; if they do not get on, we go back to today's smoothing and ask you. Perhaps no set beats today's. Cloud water over the southern subtropical seas will probably stay wrong. With a free ocean the Earth will probably stay about 5 degrees too warm, as you accepted. On the coarser map, where the planets run, the clouds are too bright, and this tuning does not mend that.

**How long.** Two to three hours of preparation (a guess), then a good 3 days of computing, nearly 4 with a second round. With pauses count on 4 to 5 days. The longest single run is the 30 hours you allowed.

**What you are asked**
1. **May the tuning run as written here, with the three repairs on?** *Advice: yes.*
2. **On the finer map: the gentler smoothing and the shorter step on trial, with the first three years deciding by limits fixed now?** A model year then takes about 3 hours 20 minutes instead of 2 hours 40; the times above already count this. *Advice: yes.*
3. **On the coarser map of the planets: the gentler smoothing on trial as well?** Before the repairs it made the rain of single regions better there, but land gave off even more water than before and got too much rain. No accepted requirement was lost. We measure this again with the repairs on, against today's smoothing, by limits fixed now. *Advice: yes; no planet test is read with it until you have said which value counts.*

## More on the background
The repairs make the Earth rain about right. Now a handful of cloud constants are to be fitted to the observed Earth once more, and only to the Earth.

**The main difficulty.** With the repairs the model keeps 2.7 W/m² of heat; the real Earth keeps about 1. Its clouds reflect about 4 W/m² too much sunlight, and under a clear sky it keeps about 6 too much. The two faults partly cancel. The clear-sky gap is **several things of opposite sign**: a radiation formula that lets out too little heat, a missing ozone layer (in the heat radiation) that would hold heat back, air that is too cold, missing dust and haze, and a part nobody can attribute yet. **A better radiation table would not close it**; with ozone it would make it larger. No cloud constant mends it either.

**The owner has decided (29 Dec, question 399): the clear-sky fault is not hidden behind brighter clouds,** because the same constants are used on every planet. The price: with a free ocean the model Earth will probably end near 293 K, where at most 292 is allowed and the real Earth has about 288. That is no new miss: today's model Earth with a free ocean is already at 292.6 K. Brighter clouds would not give a right Earth either, only one about 1.2 K less warm.

**What the tuning can and cannot give.** It can move cloud from where there is too much (the tropics) to where there is too little, and thin the tropical clouds. It will probably not reach the observed cloud water in the subtropics; by the owner's letter D that is then written down as a known fault. It should not be expected to pass the failed planet tests.

**One more thing to know:** the tuning fits the finer grid, but the planets run on the coarser one, where the same constants give another Earth, with clouds that reflect about 8 W/m² more.

**Cost:** section 8.

## 1. The starting state
Every setting that differs from main. The owner approves this list once, as a whole.

| setting | result of its own test | measured in |
|---|---|---|
| `ocean_scalar_roughness = "smooth"` (owner's yes, 29 Dec, question 398) | one row missed (B6: 0.604, limit 0.6), accepted by the owner as not blocking; the rest met | T42, years 7–9 |
| `reevaporation = true` (rain form 3a) | "main cause": driest land 303 → 166 mm/yr | on the line above, years 7–9 |
| `conserve_energy = true` | all rows hold except A0 as first written; A0b holds | on the first line, **without 3a**, years 7–11 |
| **THE ONE LINE OF THE SMOOTHING DECISION: `tau = "12h"` and `dt = "10min"` at T42, ON TRIAL; if the trial fails, `tau = "2.4h"` and `dt = "15min"`, both together** | **held, "with energy piling up at 200 hPa"** (1.09 of the power law, so close to the law itself; 2.4 h: 0.22, far too little): 13 rows no change, no named row lost | T42, first line + energy repair, **without 3a**, years 9–13 |

Everything else in this plan is the same for both values of that line; only the times of section 8 differ. T21 has its own line in section 6. The default itself, on either grid, is the owner's; the advisor (419) and the coordinator advise 12 h on trial on both. Published times for the smallest wave are 9 to 14 h at T42 and 6 to 20 h at T21 (ECHAM4, ECHAM5, CAM3; PlaSim has another form; places in the coordinator's `docs/progress.md`, entry 419).

**Never run together:** 3a with the energy repair, with 12 h, or with a 10 min step.

**What the start state is known to be worse in, or not to show**
- **With 12 h two scored rows start worse:** E2 (clouds in the tropics) by +0.09 ± 0.05 and E5 (winter low cloud) by +0.17 ± 0.10; the clouds' effect on heat falls 22.9 → 22.4 (observed 25.8). E3 (−0.09 ± 0.04) and E6 (−0.21 ± 0.17) start better.
- **Harm is counted from the start run.** So what 12 h itself makes worse does not appear as harm of a candidate. The 3a run with 2.4 h is therefore printed beside every table (E2 1.94, E5 0.29).
- **The J of the long test (19.3 against 20.7, −1.4 ± 1.3) holds the old E4, not C,** and is not comparable with any J of this plan. It rests on one row, E6.
- **A gain that comes from the smoothing is not a gain of the tuning.** Candidates are compared with the start run, which has the same smoothing. The difference between the start run and the older runs is described by hand and credited to no constant.
- **Made energy:** expected −0.05 W/m² with 12 h, −0.02 to −0.03 with 2.4 h (limit ±0.10). The smoothing's own share (limit 0.01) is not in a run's output; it is worked out by hand from the last restart (`tools/energy_smoothing_forms.py`).
- **The effect of a higher `conv_max` cannot be computed by the screen** (section 2).
- **The 10 min step is a second change of default,** with an effect of its own (2.4 h in both): rain 3.316 against 3.280 mm/day, latent heat +1.0 W/m², showers' share 0.123 against 0.144.
- *Net of the start run, estimated:* about +3.0 exact. 12 h without 3a has +3.33 (five years, 3.21 to 3.42), 2.4 h +3.24; 3a took 0.36 off. N1 ends at +4.02.

**The start run:** T42, 1 year left out + 2 read, constants untouched, 4 threads, in yearly pieces. The only place before the tuning where the repairs meet; it is not a tuning run. About 10 h with 12 h and 10 min, 8 h with 2.4 h and 15 min (section 8).
**Where it starts (changed on 30 Dec, for the coordinator to confirm):** from the end of the long test's own 12 h run (`tcm-wt-veg/out/smooth-t42/12h/y13/restart`, day 4748.25), not from the gate's restart. That state already has the sea roughness, the energy repair, 12 h and 10 min; only 3a is new. The one year left out then has one change to settle, not four, and no restart has to be converted. The fallback has such a state too: `tcm-wt-physfix/out/energy_smoothing/earth/energy_on/y11/restart` (2.4 h, 15 min, day 4017.75). Step and smoothing in both restart records are the ones the case needs (read, not tried).

**Its output, exact keys.** The long test's own list is too thin for the screen and the score.
- `output_every = "5day"`, `output_fields = ["ps", "ts", "t", "q", "rh", "omega", "v", "cl", "cl_split", "cldwp", "land", "orog", "sic", "snw", "precip"]`.
- `weather = { every = "1h", start = <first read year>, fields = ["precip", "clt_now", "u200", "v200", "u850", "v850"] }`. `precip`: humidity on rainless days. `clt_now`: the screen's sunlight (`docs/plans/earth-tuning-offset.md`). **The winds were missing in this plan until 30 Dec; without them the limits on the last waves below could not be read.**
- `[climatology]`: `every = "6h"`, `monthly = true`, the `maps` of the long test's case (they include `clwvi`). `station_every = "1h"` with the long test's stations and `station_fields`; `diagnostics_every = "1day"`.
- *Checked on the saved 3a run (30 Dec):* with only these snapshots and streams the score tool and the screen's check of today's constants give the same results as with the full output, except for the return code and the computing time, which lie in files beside the run. (Its maps were left whole.)
- **Disk** (*from measured file sizes*): snapshots 0.51 GB a year, hourly stream 0.83 GB a year (138 MB a field, two years), maps 0.2 GB a year: **about 3.8 GB for the three years.** The earlier 2.5 GB had no winds. Candidates get the same output, so that round 2 can be screened from any of them.

**To be built and reviewed BEFORE the start run**

| what | hours |
|---|---|
| Case file `cases/bench/tuning/start_t42_12h_10min.toml` = the long test's 12 h case + `[condensation] reevaporation = true` + the output above; its fallback twin, which differs in the one line; the two T21 cases of section 6. The test that loads every case of the repository | 0.3 |
| Run script for yearly pieces, after the long test's; and the limits below as a tool. The parts exist (`tools/earth_smoothing_long.py`, branch `earth-smoothing`); it must be turned from a pair to one run and get the fixed numbers | 0.3 |
| The two T21 start states: record of the energy repair added to the restarts of the T21 pair, checked | 0.2 |
| Program built from main, frozen with its checksum; `scripts/check`, GitHub | 0.5–1 |
| Code review (medium) of script, limits and converter, repairs | 0.5 |
| Trial of 10 days from the start state: restart accepted, every file of the list there, size, minutes a day; the tools' reading of the files. The screen itself needs a whole year (37 snapshots) and was tried on the saved 3a year instead | 0.3 |
| **together, by the clock (*guess*)** | **2 to 3** |

*Later, before the coupled run:* its start state has the old step and smoothing in its record and must be converted in the same way.

**It must keep every one of these, by name:**
- *Sound run:* exit code 0; no abort; no non-finite value; energy closure ≤ 0.5; water closure ≤ 1e-3 mm/day; humidity fixer ≤ 1 % a day; storm index G ≤ 2.0; horizontal and vertical Courant number < 1; made energy within ±0.10 and the smoothing's own share ≤ 0.01.
- *Rows of P4/P5:* albedo 0.27–0.33; outgoing longwave 228–250; net within ±8; cloud effect on sunlight −30 to −60, on heat +15 to +35; cloud cover 0.5–0.75; cloud maxima and minima by latitude; rain 2.4–3.4 mm/day; zonal rain correlation ≥ 0.85; tropical rain peak 5–9 mm/day between 10° S and 12° N; subtropical minima < 2.5 mm/day; rain map correlation ≥ 0.60; land 2 m temperature error ≤ 4.5 K; July − January: correlation ≥ 0.90, amplitude 0.75–1.3; pressure maps ≥ 0.60 in both seasons; winter jets 30–55 m/s at 25–45°; Indian monsoon ≥ 3 mm/day; Köppen ≥ 60 %; named regions; daily range (Sahara 10–22 K, tropical sea < 1.5 K). *Failing already and not counted: northern snow cover, speed.*
- *Of 3a:* driest land ≤ 210 mm/yr; humidity there on rainless days ≤ 0.347.

*No contradiction:* the start run is held to the gate's rows (net within ±8); the candidates must also meet N1 (net −1.98 to +4.02, section 5).

**"12 h does not hold with 3a": the limits, fixed on 30 Dec, before the start run.** Any one of these:

| | limit | long test, 12 h |
|---|---|---|
| horizontal Courant number, any step | above 0.8 | 0.535 |
| vertical Courant number, any step | above 1 | 0.589 |
| **last three waves at 200 hPa against the power law, mean of the 24 months of the two read years** | **above 1.14** | 1.09; single years 1.07 to 1.12 |
| hook at 200 hPa (last three waves above the three before, beyond 2.8 standard errors) | any | 0.79, none |
| growth at 200 hPa over the read years, beyond 2.8 standard errors | any | 0.0 ± 0.5 % a year |
| the word "energy piles up" at 850 hPa | any | 0.69, "neither" |
| skin temperature | below 180.7 or above 340.1 K | 188.0; 335.8 |
| air temperature, snapshots | below 158.1 or above 323.4 K | 162.8; 317.5 |
| a value not finite, or a stop by the model itself | any | none |
| any named row above | lost | none lost |

- **The gap closed here:** before, only a hook or growth counted. A piling up that is stronger from the start but steady, say 1.5, would have passed in silence. Section 9 of `earth-smoothing-t21.md` says "if the start run piles up more: back".
- **Why 1.14:** single years of the long test scatter by 1.7 % around 1.094. The difference between a mean of two years and its mean of five then has a standard error of 1.4 %; 2.8 of them make 4 %. So 1.14 means "more than in the long test, beyond chance". It is no measure of harm; none is known. A rise below about 4 % is not seen.
- *Beside it, looked at after the limit was worked out:* at 2.4 h, 3a does not raise the value (0.19; without 3a 0.21 and 0.21).
- Temperatures: 5 K beyond the extremes of the long test's control over its seven years, that test's own rule.
- Growth over two read years is a weak test. The left-out year is not read for it.
- **The same limits hold for every candidate and the winner;** one that breaks them is out. They stay as they are for 2.4 h.

**The row to watch is the driest land,** but less than thought: in the first three-year run 12 h went with 375 against 303 mm/yr; in the long test with 354 against 361, no change seen. 3a had 166, the limit is 210.
**If a limit is broken:** the same start run with 2.4 h and 15 min (8 h), and the owner is asked. If that fails too: stop, no tuning.

## 2. The constants
**Five are turned.** Effect of a tenth of the range near today's value (*estimated*, a smooth fit to the 1029 sets of `screen_new.json` on an **older state**; it only shows directions). "Clouds" = effect of clouds on sunlight; plus = they reflect less.

| constant | what it is | now | range (`docs/tuning.md`) | published | clouds | net | acts on |
|---|---|---|---|---|---|---|---|
| `rh_crit_upper` | humidity at which cloud begins aloft | 0.876 | 0.75–0.95 | 0.70–0.80 (CAM 3.0, Table C.1, p. 199) | +1.4 | +0.7 | cover, both cloud effects |
| `water_ratio` | cloud water as a share of the most vapour the air can hold | 0.0406 | 0.005–0.05 | none found | +0.4 | +0.9 | water in cold cloud |
| `water_max` | upper limit of cloud water | 1.10e-4 | 1e-4–1e-3, **now at the low end** | PlaSim 0.21e-3 kg/m³ at the ground (manual, eq. 3.99); another quantity | −3.3 | −3.1 | water in warm cloud, E4n |
| `lts_intercept` | low cloud over cool sea | −0.598 | −0.75 to −0.35 | −0.557 (Klein and Hartmann 1993, Fig. 13, p. 1603) | −1.0 | −0.8 | subtropical low cloud |
| **`r_liquid`** | droplet size, one value for the whole planet | 10 µm | **8–14** (question 400) | 14 over sea, 8 over warm land (CAM 3.0, section 4.8.4) | not known | not known | brightness for the same water |

**Why droplet size now.** The last rule (16 Dec, section 1) held it at 10 µm and gives no reason. Cloud water was then scored more leniently and passed. With the stricter score, brightness and water pull against each other (section 3), and larger drops are the only constant that lets clouds hold more water without reflecting more: at the same brightness 14 µm allows about 1.4 times the water (*estimated:* optical thickness goes as water over drop size). No split into land and sea: that would be an Earth term.
**Held:** `rh_crit_surface` (0.947, at its upper end), `conv_coef`, `conv_max`: almost no effect in the old screen. With 3a showers make 33 % of the rain, before 14 %; so the new screen prints their effect once more. If one tenth of a range then moves the net or the clouds by more than 0.5, **that is a question, not a sixth constant.** **One of these effects is not known from the screen: a higher `conv_max`.** The saved cloud cover is already cut at the run's own `conv_max`, so the screen can't show what a higher limit would do. No model run is made for it (coordinator, 29 Dec).
**Not touched:** radiation tables, 3a's constant (1e-5; CAM uses 5e-6 to 1e-5), convection, mixing, surface, snow, smoothing, ice particle size, `low_thickness`, `lts_slope`.
Several ranges are our own, not published, and today's `rh_crit_upper` lies outside CAM's values. No range is widened.

## 3. The targets
**Two ways to compute the net.** *Exact:* the sum over every time step (`cum_toa_net`). *Maps:* the means of maps taken every 6 hours; at T42 about 0.3 higher, at T21 about 0.4 (path N 0.15). **The rule uses the exact one for the net, N1 and the ocean estimate:** it leaves nothing out, as the observed mean does, and an ocean feels the exact sum. **The maps are used only for the split, the cloud effects and H2,** because only they are split into clear sky and cloud. The 0.3 between them cannot be given to one part of the split. The P4 row "net within ±8" stays as its tool computes it (maps).

| | gate today (years 2–6) | with 3a, without the energy repair (years 8, 9) | observed, with its error | allowance |
|---|---|---|---|---|
| net at the top, **exact** (maps) | **+2.84** (+3.15) | **+2.70** (+3.02) | +1.02 (CERES, already fitted to ocean heat; the raw data are good to ±4, Stephens et al. 2012, first page) | N1: −1.98 to +4.02 (sections 4, 5) |
| cloud effect, sunlight / heat | −45.7 / +23.4 | **−49.8 / +25.8** | −45.3 / +25.8 (CERES) | E1: 5, seven bands |
| the same, tropics, net | −29.0 | **−33.8** | −14.6 (CERES) | E2: 10 |
| cloud cover | 0.567 | **0.582** | 0.674 (CERES) | E3: 0.08 by band |
| cloud water, clear of rain: largest miss | 3.99, undecided | **3.99, fail** | two satellite products | **E4n: 1** |
| winter low cloud, 40–60° N; S | 0.507; 0.549 | **0.517; 0.547** | 0.497; 0.584 (CALIPSO) | E5: 0.10 |
| winter sea humidity, N; S | 0.668; 0.633 | **0.718; 0.680** | 0.802; 0.819 (ICOADS) | E6: 0.05 |
| Hadley cells, 10¹⁰ kg/s | 6.10; 9.63 | **6.89; 10.76** | 6.24; 8.16 (NCEP) | E7: 25 % |
| rain, mm/day | 3.39 | **3.02** | 2.69 (GPCP; ±7 to 9 %, Adler et al. 2012, Table 2 and p. 98) | row 2.4–3.4 |

**Conflicts**
1. **Clouds against net.** With clouds exactly as observed the net would be near +7.1 (maps +7.4). No constant of section 2 mends the clear sky.
2. **Brightness against cloud water.** The old screen reached 1.6 times today's water at 15–35° S and 1.7 times at 15–35° N without leaving the observed brightness by more than 3. Needed for E4n = 1: 2.6 and 1.7 (tropics 1.4 of 1.8 reached, 40–60° S 1.17 of 1.16). (Rough: older state, slightly other bands.) Larger drops may add up to 1.4. **So 15–40° S stays out of reach or at its very edge; the others may be reached.** Ice is too little from 40° S to 40° N, and no constant acts on ice alone.
3. **Rain against net** was the tightest pair last time (3.38 of 3.4); with 3a it no longer binds.

**Scored** (every weight 1): J = E1² + E2² + E3² + **C²** + E5² + E6² + E7² + E8² (E8: zonal rain correlation), C = the new cloud water term, section 5.
**Must hold:** the named rows of section 1.
**Watched, never used to choose:** stations, evaporation and sensible heat of land and sea, southern Africa (3a makes it too dry), heat into the sea by latitude, temperature and vapour aloft. E6 and E7 are scored but hardly moved by the five constants; E6 alone is about 30 % of J with 3a.

## 4. Decided (question 399): the clouds do not hide the clear-sky fault
> **The owner, 29 Dec, verbatim:** "I way A, neither forced. A free-ocean Earth that ends too warm is recorded as a miss with its cause and not mended by brighter clouds."

*Measured split of the start state without the energy repair:* clear sky reflects too little +2.2; clear sky sends out too little heat +4.1; clouds reflect too much −4.4; clouds' heat 0.0; sum +2.0 (all from maps; by the exact sum the net's error is +1.7). All nets in the table are exact ones. **B and C were weighed and not taken;** they stay here for the record.

| | **A. Neither forced: taken** | B. Aim at +1 | C. Aim at about +2.1 |
|---|---|---|---|
| net | inside −2 to +4 | +1.0 | +2.1 |
| clouds | no brighter than in the start state | knowingly 6.1 too bright (cloud effect about −51.5, observed −45) | 5.0 too bright (about −50.5) |
| last rule's H2 "clouds no worse" | kept | **broken** | **broken** |
| free ocean, *estimated* | 292.8 K at +2.7 (as now); 293.7 K at +4.0 | 291.7 K | 292.4 K |
| against the real Earth's surface temperature, **287.9 K** | about 5 to 6 K too warm | about 4 K too warm | about 4.5 K too warm |
| 30 h coupled run (range 284–292 K) | **probably leaves it, upwards** | may stay inside, just | on the edge, rather outside |
| what it means | the fault stays visible | the fault is hidden and carried to every planet as too bright clouds | the same, less |

- **A has little room, and that must be said:** with the clouds' heat as now, a net of at most +4 means clouds still 3.1 too bright (4.4 today). So A cannot bring the global brightness to the observed value; it can only improve its distribution and the cloud water. A larger room would need a wider band for the net.
- **All three ways leave the free-ocean Earth warm.** A (as now) and B differ by about 1.2 K, each ±1 K at least. B does not buy a right Earth; it buys the upper edge of the allowed range, with clouds 1.7 brighter on every planet.
- **Today's coupled Earth, before any of this, is not at the edge of 284–292 K but already beyond it** (*measured*, December, `docs/progress.md`): every year since year 71 above 292 K, last year (100) 292.64 K, still rising 0.16 K in ten years, end estimated at 292.9 K; accepted by the owner on 20 Dec as a known limitation. So A breaks nothing that held. The range itself is not loosened: a miss stays a miss, with its cause.
- *The real Earth:* skin temperature, mean 1991–2020, 14.79 °C = 287.9 K, computed from the NCEP/NCAR file `ncep_skt` (the model's number is skin temperature too). The air at 2 m has 287.3 K there, and 287.5 K in ERA5 (15.10 °C in 2024, 0.72 above 1991–2020; Copernicus press release on 2024).
- **If the coupled run leaves its range,** it is recorded as a miss with its cause and **not** mended by brightening clouds afterwards.
- **Where +2.1 comes from:** dust and haze take 1.1 from the real Earth's net (Kinne 2019, ACP 19, Table 3, p. 10928); our model has none. **It adds a judgement of ours to an observation.** The source gives no error for its 1.1; our own offline aerosol gives 1.6 times his value under a clear sky, so +2.1 is good to about ±0.7 (*guess*). And it corrects for one missing thing only: longwave ozone, also missing, is six times larger and of the same sign. **So it is no target. It is printed beside every candidate's net, as "+2.1, what a model without aerosol should fairly keep (estimate)".**
- **The ocean's temperature** is a line through two earlier coupled runs (exact net with prescribed sea −0.81 → 290.4 K; +2.84 → 292.9 K; 0.68 K per W/m²), made with other clouds and without the repairs. At least ±1 K (*guess*).

## 5. The rule (frozen with the owner's yes)
It continues the rule of 16 Dec (`docs/tuning.md`, sections 1–8).

**Order**
1. **Start run**, section 1. Its split, its E4n and the regions at the cap are written down and pushed.
2. **The screen is always made new on the start run's own state. No candidate is taken from the old one.** 1024 sets in the ranges of section 2 (seed fixed before), year 2, 37 snapshots, every 8th longitude. New in it: droplet size, and cloud water on the E4n sea areas. The clouds' effect on sunlight is brought to the hours of sun by a factor from the start run's hourly cover. The factor assumes that the daily cycle of clouds does not change with the constants; this is not checked for `lts_intercept` and `r_liquid`. The candidates' real runs judge that.
   *How far the screen's radiation is trusted (note of the advisor, 29 Dec):* **as a global mean only.** By area its offset is large in places (+6.0 W/m² at 15–40° N clear of rain). Terms that read sunlight by area: **E1** (seven bands), **E2** (20° S to 20° N) and, for information, the clouds' error in the tropics. Each is the run's own band value plus the offline difference to set 0, so an offset that is the same for all sets drops out. **What does not drop out:** an error that grows with the change itself, and a daily cycle that shifts with the constants. So after the first candidates the change of E1 and E2 the screen foretold is set beside the real change (run minus start run) and printed in the report. Check first: the set with today's constants must give the start run's albedo within 0.005 and both cloud effects within 2; else one repair, then stop.
3. **Allowed sets:** the P4/P5 energy rows, rain by the offline estimate ≤ 3.4, cloud shape; **H2:** the clouds' part of the sunlight error no larger than the start run's; **N1:** exact net −1.98 to +4.02. In the screen: the start run's exact net plus the offline change. *A change to be seen:* the band is CERES ±3 and stays, but in December it was read on the maps; read exactly, its upper end is about 0.3 wider and its lower end 0.3 tighter.
4. **Round 1: at most 3 candidates,** T42, 1 + 2 years, from the start run's restart: the two lowest J that lie at least 0.05 apart in one constant, and the set nearest today's constants with a J lower than the start's.
   *December's extra candidate, the set with the smallest cloud error, is dropped* (question 410, decided 29 Dec): with "neither forced" H2 already bounds the cloud error, it is part of J, and a fourth run costs 6 to 10 h. The screen prints which set it is and where it stands in J, as information; it is not run.
5. **Round 2: at most 2 more,** only if no candidate is allowed or none beats the start. New screen on the nearest candidate's state. Then stop.
6. **Winner:** allowed online; most P4/P5 rows; then lowest J.
7. **Winner and start state both go on to 1 + 5 years.**

**The start state is itself a candidate.** If none beats it beyond chance, today's constants stay.

**Cloud water in J (questions 401 and 406, decided).** For each of the five sea regions s = its miss in allowances; **s is capped at 2, in J only.** C = root mean square of the five capped values. *Not the largest one:* two regions stand at the cap (15–40° N 2.76, 15–40° S 3.99), so the largest would be 2 whatever we do, and cloud water would steer nothing. With 3a C = 1.75, and J = 17.0 instead of 14.5. E4n itself is always reported uncapped and judged pass or fail at 1.

**Letter D as a rule:** J without C is printed for every candidate. A candidate whose J without C is worse than the start's beyond chance does not win, however good its cloud water.

**Chance.** Single years differ by about 1.4 in J (20.5, 21.9) and 0.6 in the exact net (3.35, 2.77; maps 3.67, 3.15). A difference in J counts only if it is larger than the larger of the two runs' own differences between their years; else the set nearer to today's constants wins.

**Harm.** Every named row lost and every E term worse than the start's beyond chance is named. A lost named row excludes the candidate.

**Check on years that chose nothing.** Years 4–6 of winner and start: the winner must still be better in J and lose no row. If not, the words are "gain not confirmed" and the owner decides. Independent rows, read once at the end: stations' daily range, land evaporation (X-BASE), heat of the sea surface (NOCS), jets.

**Overfitting to the prescribed sea.** The sea surface is the same every year, so years 4–6 test the weather, not the sea. Therefore heat into the sea is never fitted, and the coupled run comes after the choice. **The coupled run changes no constant, whatever it shows.** It can add a known fault or a question.

**Known faults to be written with the result:** E4n where it fails, ice, net and clear sky, southern Africa, snow, speed, and section 9.

**Stop and ask:** no allowed set in the screen; no allowed run after round 2; a run unstable; any run that would pass 24 h (except the coupled one).

## 6. Grid, and what follows for the planets
- **Tuned at T42 only.** One set of constants for all grids and planets.
- **The planets run at T21, where the same constants give another Earth** (*measured*, prescribed sea):

| | T42, 2.4 h (gate, years 2–6) | T21, 2.4 h (years 3–12) | T21, 12 h (years 3–12) | observed |
|---|---|---|---|---|
| net at the top, **exact** (maps) | **+2.84** (+3.15) | **+1.58** (+2.04) | **+1.30** (+1.70) | +1.02 |
| cloud effect on sunlight | −45.7 | **−53.9** | **−53.2** | −45.3 |
| cloud cover | 0.567 | **0.610** | **0.611** | 0.674 |

- **The smoothing is not the reason:** with 12 h the clouds at T21 still reflect about 7.5 more. (At T42, 12 h changed absorbed sunlight by only +0.1; two years, repaired sea roughness.)
- *Equal in these three:* constants, old sea roughness, no 3a, no energy repair. *Different besides the grid:* the time step (15 min at T42, 20 at T21) and the years. Against the T42 runs with the **repaired** sea roughness (−45.0; net +3.06, maps +3.41) the sea differs too. How 3a acts at T21 is not known.
- A second set for T21 is not made; the difference is printed beside every planet result.
- The winner runs once at T21 too (1 + 5 years), against the start state's run above. A named row lost there is a question.
- **THE LINE FOR T21: `tau = "12h"`, ON TRIAL, step 20 min as today; if the trial fails, `tau = "2.4h"`, step 20 min.** At T21 12 h showed clear gain (rain of the 13 regions) and clear harm (evaporation of land 18.8 → 21.5 W/m² above the reference, error of the rain on all land 0.255 → 0.300); no row of P4/P5 was lost, none gained. **That was measured before the repairs;** none of the three was on.
- **So the harm is read again in the start state, against 2.4 h:** two T21 Earths with today's constants and all three repairs, 12 h and 2.4 h, 1 + 5 years, one thread each, beside the T42 start run (9 h, no time added). They start from the ends of the T21 pair (`tcm-wt-veg/out/smooth-t21/{12h,2p4h}/y12/restart`). *New against the earlier plan: the 2.4 h run.* Without it, what the smoothing does could not be told from what the repairs do.
- **What sends T21 back to 2.4 h, fixed now** (the frozen rule for "clear harm" of `earth-smoothing-t21.md`, section 4, with its old allowances from ten years). Any one of these, 12 h against 2.4 h:
  - evaporation of land worse by more than 1.7 W/m² (it was +2.7), or the error of the rain on all land worse by more than 0.042 (it was +0.045);
  - any other error row worse by more than twice its allowance, or more than three rows worse beyond it;
  - a row of P4/P5 or a named row of section 1 lost that 2.4 h keeps;
  - more steps above Courant number 1 than with 2.4 h, or a stop by the model.
  - *Its weakness:* five years scatter 1.4 times as much as ten, so a false "back to 2.4 h" is somewhat more likely than the old rule meant. That errs towards today's setting.
  - A smaller harm is written down with its numbers, and 12 h stays on trial.
- If T42 goes back to 2.4 h, T21 does not follow by itself; the owner is asked about both then.
- **No planet test is read on a changed T21 before the owner has said which value counts there.** The winner's T21 run uses the value left by this trial.

## 7. Other planets: safety without tuning on them
Cloud constants do nothing in the tests without clouds (items 1, 2, 9 and the dry THAI case). For the tests with clouds (THAI Hab 1, item 5, item 7 at 54°, and items 4 and 6 once the longwave without CO₂ is mended) start and winner each run a short T21 stretch from the same restart, about 3 Earth years.
- **Read:** stability, energy and water closure, and "moved by how much" in surface temperature, albedo and cover.
- **Not read against any benchmark number, and no such number may choose a set.** The winner is fixed and pushed before the first planet run.
- *Only a crash or a broken closure* that the start state does not have sends the winner back to the owner.
- The judged planet tests are run anew afterwards, by their own rules; not in this price.

## 8. Price (30 Dec, 12 threads: up to three T42 runs of 4 threads at once)
**What the 10 min step costs, measured:** a T42 year took 200 min with it (14 years, 180 to 222; two runs at once with 4 threads each, mostly a third job of 4 threads beside) and 159 min with 15 min (four years, 152 to 164, one run of 4 threads, mostly beside other jobs). **So about a quarter more, 41 min a year; the totals below count it.** The load of the machine was not the same in both; by the number of steps alone it could be up to half more. The fuller output is not in these numbers; the 10-day trial will show it. All else *estimated*.

| step | 12 h, 10 min step | 2.4 h, 15 min step |
|---|---|---|
| building, review, trial (section 1) | 2–3 h | the same |
| start run, 3 years; beside it the two T21 Earths (6 years, 1 thread each, 1.5 h a year measured) | 10 h | 9 h |
| screen | 1–2 h | 1–2 h |
| round 1: 3 candidates × 3 years, all at once | 10 h | 8 h |
| round 2, if needed: screen, 2 candidates × 3 years | 11–12 h | 9–10 h |
| winner and start, 3 more years each, at once; beside them the winner's T21 Earth | 10 h | 9 h |
| coupled run (allowed), 8 threads; beside it the short planet runs (10 h, 4 threads) | 30 h: about 18 years (15 to 24) | 30 h: about 27 (23 to 36) |
| 400/800 ppm pair at T21, for the record, 8 threads (13.9 h measured) | 14 h | 14 h |
| **computing, without / with round 2** | **about 3.1 / 3.6 days** | **about 3.0 / 3.4 days** |

- **By the calendar 4 to 5 days** with the preparation, readings between the steps and pauses for the owner's other work (*guess*). If 12 h fails its trial: 8 h more.
- The coupled years come from five December segments of 10 years, 8.4 to 13.3 h each on 8 threads with 15 min; × 1.5 for the 10 min step. No coupled year was timed with 10 min.
- Longest single run: 14 h (the 400/800 ppm pair), except the coupled one. From the last coupled state it is probably not settled after 18 years; then the word is "not settled", and more hours are asked for.
- **What a yes to this plan covers:** the runs of the table, each once. **What needs the owner's word again:** any continuation of the coupled run beyond its 30 h, any other run or chain of pieces past 24 h, a third round of candidates, a change of a range or a sixth constant, new defaults after the winner, and the judged planet tests.
- Before it: the screen tool, `docs/plans/earth-tuning-screen.md`. The model's physics is not changed; the offline radiation gets one new input (droplet size).
- Disk: about 3.8 GB for each T42 run of 3 years; for all runs of the table 35 to 45 GB (*estimate*). 98 GB are free (30 Dec). Nothing starts below 10 GB free.

## 9. Draft texts (not entered anywhere yet)
**(a) `docs/tuning.md`, new section, after the owner's yes:**
> *Earth tuning after the repairs: the rule.* As the rule of 2026-12-16, with these changes. Constants: `rh_crit_upper`, `water_ratio`, `water_max`, `lts_intercept`, `r_liquid` (8–14 µm, one value for the planet); `rh_crit_surface`, `conv_coef`, `conv_max` held. Reference for H2 and for harm: the start run, not path N. The net and N1 are read on the exact sum `cum_toa_net`; the split, the cloud effects and H2 on the 6-hourly maps. **E4n (`docs/plans/cloud-water-limit.md`) replaces E4 in J:** C = root mean square over the five sea regions of min(s, 2); the regions at the cap are fixed from the start run before any candidate is read. The cap acts in J only; E4n is reported uncapped and judged at 1. (Decided: questions 401 and 406, 2026-12-29.) J of the two rules cannot be compared. Order, number of tries, chance and stop: `docs/plans/earth-tuning.md`, section 5.

**(b) `docs/tuning.md`, "Clear-sky and cloud errors kept apart", point 4, a correction:**
> *Wrong so far:* "CERES EBAF clear-sky fluxes are from cloud-free scenes". Our reference files use the EBAF Ed4.1 product for the **total region** (`toa_lw_clr_t_mon`), which is corrected to what a model's clear sky is (−2.2 for heat, +0.5 for sunlight in the global mean; Data Quality Summary, pp. 3, 5, 6). C_LW therefore holds no large difference of sampling.

**(c) `docs/plans/cloud-water-limit.md`, section 8, point 9** ("E4n is not part of J"): "replaced by the owner's letter D and questions 401 and 406 of 2026-12-29".

**(d) Known faults, for `docs/tested-range.md` (new section "Known faults of the Earth") or the register:**
> *Measured on the T42 Earth with rain form 3a, years 8 and 9 (`docs/plans/clear-sky-split.md`).*
> - **The air is too cold:** about 2 K from 850 to 400 hPa, 7 to 8 K at 150 to 200 hPa (global mean, against two reanalyses). Cause not known; *guesses:* ozone heating, mixing, smoothing.
> - **No ozone in the longwave:** the clear sky lets out 6.7 W/m² more than it would with ozone. The formula's own error (3.7 too little, same gases) hides part of it.
> - **No aerosol:** the real one takes 3.5 W/m² of sunlight under a clear sky, 1.1 of the net for the whole sky (estimate, Kinne 2019, Table 3).
> - **Not attributed:** 2.5 to 4.9 W/m² of the missing outgoing heat stay even with observed air. The reference's own error is 2.6.
> - **The Earth depends on the grid:** with the same constants clouds at T21 reflect about 8 W/m² more than at T42 (−53.9 against −45.7; −53.2 with 12 h smoothing; observed −45.3), and the net is +1.6 (+1.3) instead of +2.8 (exact sums). The constants are fitted at T42, the planets run at T21. Cause not known.

## 10. Open
- **The owner's approval of this whole plan,** the starting state of section 1 included. Nothing starts before it.
- **The smoothing per grid** (sections 1 and 6): the owner's, questions 2 and 3 at the top.
- **Where the start run starts** (section 1) **and the second T21 run** (section 6): for the coordinator to confirm.
- **For the owner after the tuning:** should the planet tests be judged at T42 where their papers' grids allow it, or should the grid dependence (section 6) be looked into first?
- *Not found:* a published range for `water_ratio`; a printed error for Kinne's 1.1. *Not known before the new screen:* the effect of droplet size, and everything in section 2 on the repaired state.

Sources: `tools/p5_score.py`, `tools/cloud_water_limit.py`, `tools/energy_diag.py`, `tools/clear_sky_split.py` on `ToyClimateModel/out/q56/t42_gate_x81` and `tcm-wt-maps/out/ladder/{sea,rain/cam3}`; sheet `earth-ladder-step3a-sheet.md`; output in `tcm-wt-tuning/out/tuning-plan/` (not in git).
