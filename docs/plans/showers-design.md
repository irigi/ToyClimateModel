# Showers and convective cloud that do not hang on the time step: design (questions 305–309)

Investigation week, first stage, 2026-12-26. Sources and existing programs only; no model code is changed. **State: candidate A accepted by the coordinator (2026-12-26); the rule in section 6 is FROZEN. Nothing is built. The Hadley test came first (`showers-hadley.md`): with the mixing "out", without it "undecided". Question 324 (2026-12-27): form A built WITHOUT the mixing, by decision, not by the rule. **Result: NOT PASSED** (row 5 in both 0.3 bar columns, as expected; section 13). The stage ends; the keys stay off.**

## In plain words
Showers in our model switch on and off with the computer's time step. Most of that comes from a humidity switch we added ourselves. Without it, part of the fault stays. This note finds three further places where the scheme jumps instead of changing smoothly.
Two of them have a published form that does not jump, and that form is already in our code, switched off. The third is our own way of searching for the cloud top: it can stop at a rounding error near the ground.
**Proposed: use the published scheme whole, without our switch, and mend the search. No new number is needed for the showers.** The cloud then sees the rain of the last 3 hours, as in its source.
The largest risk is the tropical circulation: it collapsed on 22 November when one of these parts was switched on. The first test on the globe must be that one.

## 1. Why the trigger was put in, and what broke without it
| when | what | result |
|---|---|---|
| 22 Nov | **not the trigger:** mixing without rain ("shallower", "qref"; Frierson 2007, 2c) switched on, aquaplanet T21 with prescribed sea | Hadley cell 15.6 → 4.7 and 5.5 · 10¹⁰ kg/s, equatorial rain 9.6 → 6.3 and 6.7 mm/day. In the paper's own setting (slab sea) our code gives −27 %, the paper −26 %. Cause never found. Mixing off since |
| 26 Nov | trigger built against too dry winter air over the sea | **not cured** (0.700 → 0.709, observed 0.80); left off |
| 2–3 Dec | sweep of 24 states with many cloud sets | trigger on, for **one** reason: only that run passed the cloud cover by latitude. Cost: zonal rain correlation 0.873 → 0.815 |

- So the trigger guards one row, the shape of the cloud by latitude. **Run r2, today's cloud set (x889) without the trigger, failed that row in both years** and the rain map (0.686 of 0.694). Without the trigger new cloud constants are therefore needed, not only likely.
- In thin air the trigger did harm: at 0.3 bar it held back columns with 17 000 J/kg until the run broke (question 91).
- No column can show the cloud by latitude or the Hadley cell. A passed column says nothing about the reason the trigger is there.

Sources: `docs/tuning.md` 2026-11-22, 11-26, 12-02, 12-03; `convection-trigger.md` 7.2.

## 2. What others do
| source (opened, unless said) | onset and duration | what we can take | tied to the Earth? |
|---|---|---|---|
| **Frierson 2007**, J. Atmos. Sci. 64, 1959, 2a–2d | integrals from the ground **to the level of zero buoyancy**; P_T > 0 "is equivalent to CAPE + CIN > 0"; mixing without rain made continuous at zero rain; "mathematically continuous when possible" (section 5) | the whole scheme; ours departs from it in three places (section 3) | τ 2 h and 70 % are chosen for the Earth; the form is not |
| **O'Gorman & Schneider 2008**, J. Climate 21, 3815, p. 3817 | where the drying outweighs the heating, "the time scale for the specific humidity adjustment is lengthened" | rain then fades to zero with P_T. In our code, off (`deep_closure = "lengthen_tau_q"`) | no; used by them for a wide range of climates |
| **Met Office GA8**, Willett et al. 2026, doi:10.5194/gmd-19-1473-2026, 3.5.1, eqs. 3–4 | names our fault: convection on one step "can spuriously prevent it being triggered on the next". Heating and drying are smoothed over 45 min | a memory of the tendencies | 45 min is "not physically constrained": at least about 3 steps, longer than the time of buoyancy waves (15 min on Earth, longer in weak gravity) |
| the same, 3.5.3, eq. 5 | memory of convective rain at each level, 3 h, used for entrainment | the form of our cloud memory | 3 h from Earth's storms |
| the same, 3.5.12, eq. 10 | cloud cover linear in the mass flux, 1 m/s | a cover whose mean does not hang on blinking | our scheme has no mass flux; 1 m/s is an Earth observation |
| **Slingo 1987**, p. 904 | rain "averaged over the three hours prior"; the source of our cloud logarithm | the average we left out | 3 h, and mm/day of water |
| Hottovy & Stechmann 2015 (authors' copy, 27 Jan 2015) | **one** threshold gives sliding: on and off without end. **Two** thresholds give events with a length. Mean rain the same for every trigger | the theory of our fault; a second threshold | the thresholds are column water over tropical seas |
| Davies et al. 2013, section 2 (describes their model of 2009) | memory with its own time; when it is close to the time of the forcing, showers become irregular | a warning | – |
| Pan & Randall 1998, as told by Randall & Lappen (NASA, 2001), eqs. 2–3 | energy of the clouds carried in time: ∂K/∂t = M_B A − K/τ_D, K = α M_B² | too far from our scheme: needs a mass flux and two free constants | α has units |
| Martin et al. 2017, doi:10.5194/gmd-10-105-2017, 3.1 | the Met Office's rain blinks at every step length and grid; "all-or-nothing" | the fault is common | – |
| IFS Cy41r2, eqs. 7.21–7.22 | convection feeds a cloud that lives on | belongs to cloud water as its own quantity (#65), not here | – |

**Not to be had:** Williamson 2013 (server does not answer; only the abstract is known here), Davies et al. 2009, Pan & Randall 1998, Colin et al. 2019 (doi:10.1175/JAS-D-18-0036.1; the archive refuses programs), Mapes & Neale 2011. Nothing below rests on them. Betts & Miller 1993 as read in `convection-trigger.md` 7.3.

## 3. What is left when the trigger is off (measured in single columns)
The known columns S2 and S5 rain at every step without the trigger, so **they cannot show the rest of the fault**. The pilot found columns that do. Length of a shower, weighted by its rain, at 15 / 7.5 / 3.75 min (steps in a row above 1 mm/day):

| column, trigger off | today's scheme | with the published closure |
|---|---|---|
| sea 50 m, day and night, no clouds | 109 / 61 / 34 min | **26 / 34 / 34 h** |
| the same with clouds | 77 / 42 / 23 min | **11.1 / 10.9 / 10.6 h** |
| wet land, day and night, clouds | 107 / 99 / 106 min, but the rain itself 0.98 / 1.57 / 2.21 mm/day | **8.4 / 8.5 / 8.5 h**, rain 3.75 / 3.73 / 3.71 |
| sea 295 K, 5 m/s, clouds | rains on; 12 min; 7 min (two states) | rains at every step |
| **sea 285 K, 8 m/s, clouds** | 152 / 76 / 37 min | **no cure:** 142 / 72 / 37 min |
| **sea 295 K, 8 m/s, clouds** | 120 / 118 / 105 min | **worse:** 54 / 34 / 19 min |

With the trigger on, all rain of every convecting column falls in showers of one step (15 and 7.5 min), with one exception (sea 285 K, 8 m/s at 7.5 min: 13 min on average).

**Three jumps are behind it:**
1. **P_T = 0 ("no warming").** Today the rain is P_q even when P_T is almost zero, then nothing at P_T ≤ 0. With the closure of O'Gorman & Schneider the rain is the smaller of the two and fades out. *Shown:* it alone turns four of the six columns.
2. **The search for the cloud top** (`convection.rs`, the scan after the parcel). It goes up and ends at the first level without buoyancy once **any** buoyancy was found. Near the ground the stirred air is exactly neutral, so a rounding error decides. In the 285 K column every single stop has a CAPE of 4 · 10⁻¹³ J/kg, between steps with 80: the rain falls from 3 mm/day to 0 and back.
   In the 295 K, 8 m/s column the top jumps between 266 and 696 hPa. That the search does this too is likely (an inhibited layer between), not shown. Frierson counts the inhibition (CIN) in; our search stops at it.
3. **The top is a whole model level.** When it moves by one level, a whole layer joins or leaves. *Read in the code;* its share was not separated.

At P_q = 0 there is a fourth, published jump: without the mixing, heating and drying aloft stop at once, although the rain fades. In these columns the mixing changed next to nothing (109 / 61 / 34 → 109 / 63 / 34 min).

**Thin air (0.3 bar) shows a different need.** Without the mixing the columns sit at 10 000 to 29 000 J/kg and convection hardly ever acts; all rain is large-scale. With the mixing, either form, the same columns convect (sea 290 K: at every step; CAPE 11 000 → 200). Over the 50 m sea at 0.3 bar the showers still follow the step with mixing and closure (138 / 74 min); there every stop has a CAPE below 1 J/kg. At 3 bar the closure alone does much (50 m sea: 73 / 64 min → without a break; with clouds 16 / 8 min → 15 h and more).

**On the globe [estimate]:** 13 snapshots, tropical sea, search repeated outside the model, trigger off. Of all places, 63 % are "no rain"; 8 % are so with a CAPE below 1 J/kg, and only 2 % would rain with a search that goes on. With the trigger on it is 0.2 %. So **the search is a clear fault but probably not what holds back convection in most places.** Whether it ends the showers there (82 % of stops are "no rain") these snapshots cannot tell.
About a fifth of the convective rain comes from columns whose convection ends in the lowest layers and would not run with the other search.

**A toy with one number** (moisture filled steadily, emptied by rain) sorts the cures. A switch that jumps blinks at every step length. Smoothing over 45 min keeps the mean, but the swing of the rain still halves with the step (4.3 / 2.2 / 1.1 mm/day). No jump: steady rain at once. Two thresholds: 2.4 to 2.7 showers a day at every step length. **So smoothing alone is no cure at our step; the jump must go.**

## 4. The candidates
### A. The published scheme whole, with a rain that does not jump — accepted
P_q = ∫ (q − q_ref) dp/g and P_T = ∫ (c_p/L)(T_ref − T) dp/g, from the ground to p_LZB (Frierson, eqs. 3–4). q_ref = 0.7 q_sat(T_parcel).

| part | form | source | state |
|---|---|---|---|
| A1 | no humidity trigger | Frierson has none | key exists |
| A2 | P_q > P_T > 0: drying slowed to τ P_q / P_T, no shift of T_ref, rain = P_T / τ. P_T ≥ P_q > 0: as today, rain = P_q / τ | O'Gorman & Schneider 2008, p. 3817 | key exists |
| A3 | cloud top = level with the most cumulated buoyancy B(p) = ∫ R (T_parcel − T) d ln p from the ground, inhibition counted | "CAPE + CIN > 0", Frierson 2a. **That this level is the paper's is my reading**; with one buoyant layer both are the same | to build |
| A4 | p_LZB where the buoyancy crosses zero, linear in ln p between two levels; each layer enters with the share w of it that lies below p_LZB, in the integrals, the shift and the tendencies | the integrals of eqs. 3–4 have that limit; the code already does this for "shallower" | to build |
| A5 | P_q ≤ 0 < P_T: mixing without rain, "qref": f = ∫q dp / ∫q_ref dp, T_ref shifted to no net heating | Frierson 2c, eqs. 10–15 | key exists; **it is the part of 22 November** |
| A6 | cloud from remembered rain at each level: dP̄_k/dt = (w_k P − P̄_k) / 3 h, cover = today's logarithm of P̄_k | 3 h: Slingo p. 904; form: GA8 eq. 5 | to build; the probe of question 285 has a simpler one |

- **Energy and water:** all parts scale or shift within the column, so rain = water lost and heating = L · rain hold as today.
- **Free constants: none for the showers.** 3 h is published. In the leapfrog the memory advances once per step Δt with 1 − exp(−Δt / 3 h), so both chains share it.
- **Keys:** A3 with A4 get one key of their own, A6 another, beside those of A1, A2 and A5, so the parts can be told apart. "A" is the named set of all of them. Today's search for the top stays as it is outside A; it is a known fault, question 320.
- **Why "qref" and not "shallower":** at P_q = 0 it is the same as deep convection, and it never fails to find a depth.
- **Known gap:** A3 can still jump where two layers have equal cumulated buoyancy. The 295 K, 8 m/s column tests just that. If it jumps there, A fails.
- **Jump that stays, found while planning the build (2026-12-26, read in the code and the paper, not run):** at P_T = 0 the **rain** fades to zero with A2, but the **heating profile** does not. A2 slows the drying only; the air aloft is still warmed and the air below cooled at full strength until P_T reaches 0, then nothing. With A5 the same holds for the mixing. This is in the published scheme too. Row 7 asks for the rain only, so it would not see this. The columns may.
- **Second gap:** A3 can choose the lower of two tops, below an inhibited layer, although a parcel with enough energy would go on through it. The scheme then rains from a shallower depth than nature might.
- **Without A5 (A⁻)** the Hadley risk is smaller, but thin air stays without convection. It is the same code with one key off; its columns would run beside A, for information.

### B. Memory of the tendencies
dS̄/dt = (S − S̄) / 45 min for the heating and drying of every level (GA8, eqs. 3–4), rain = the water S̄ takes out, cloud from it.
- *For:* published for just this fault; keeps energy and water, being linear.
- *Against:* by the toy no cure by itself at 15 min; globe and column act as if at 30 min, near the 45 min; it can dry a layer that is dry already; needs a memory of T and q at each level. The time should follow gravity, for which there is no source.
- *Use:* only on top of A, if A leaves a rest. Not proposed now.

### C. Two thresholds for the humidity trigger
On above 0.85, off below a lower value; one remembered bit per column.
- *For:* keeps the trigger and its cloud by latitude; showers get a length in hours.
- *Against:* **the lower value is free**, no source gives it for our layers, and it sets the length of the showers. Convection stays an on/off at full strength, the cloud too. The thin-air fault of the trigger stays. The other jumps stay.

| | A | B | C |
|---|---|---|---|
| step independence | shown for A2 in 4 of 6 columns; for A3, A4 only expected | not alone | expected (toy) |
| free constants | 0 | 0 to 1 | 1 |
| other pressure, gravity, condensable | form general; 2 h, 70 %, 3 h are Earth numbers, as today | 45 min hangs on gravity | threshold a guess |
| largest risk | Hadley cell | lag | tuned length |

**Limit of all three:** the cloud logarithm counts rain in mm/day of water. For another condensable the latent heat would be the better measure. Not touched here.

## 5. At other pressures, and what needs new cloud constants
- Shares of saturation, P_q, P_T and p_LZB hold at any pressure and gravity. Rain is limited by energy, not by the mass of air (`low-cloud-pressure.md`), so the cover needs no factor.
- **The three Earth numbers elsewhere:** *2 h:* a stand-in for the time gravity waves need to spread the heat [my reading, no source], so perhaps longer in weak gravity; O'Gorman & Schneider kept it over a wide range of climates. *70 %:* chosen near the humidity of Earth's rainy tropics [my reading]; nothing known for another planet. *3 h:* the length of Earth's storms; nothing known.
- **Constants to be chosen again with the tuning:** `conv_coef`, `conv_max` (today 0.186 and 0.524), and probably the critical humidities, `water_ratio` and `water_max`, because the air below σ 0.5 becomes drier. On the globe without the trigger, sunlight changed by −14 W/m² through convective cloud and +16 through the other clouds, net −0.9 ± 1.4. Tuned on the Earth only.
- Planet tests that run with the default convection change with it (item 7). Items 1 and 9 do not use the trigger; item 1 uses this scheme and would feel A3, A4.

## 6. Pass rule for the columns (FROZEN 2026-12-26, before the build; not blind)
Steps 15, 7.5 and 3.75 min, 300 days, last 200 read, 4 starts 0.01 K apart; a row holds if all four starts give it. **All columns must meet all rows: one miss ends the stage, no second form.** No constant may be changed.

**Columns:** sea 50 m day and night, with and without clouds; wet land with clouds; sea 285 K 8 m/s (cold) and 295 K 8 m/s (warm) with clouds; S2 and S5 (steady). Thin, 0.3 bar: sea 290 K and sea 50 m, no clouds. Thick, 3 bar: sea 50 m, with and without clouds.

| | row | limit | from | today's model, trigger on / off |
|---|---|---|---|---|
| 1 | shower length weighted by rain, 3.75 against 15 min | 0.8 to 1.25, or above 12 h at both; **a column that passes by "above 12 h" must still meet row 3** | [mine]; coordinator | missed / missed |
| 2 | convective rain in showers shorter than 30 min | ≤ 25 % at every step | 25 %: `rain-bursts.md`; 30 min [mine] | missed / missed at 3.75 min in 5 of the 6 columns of section 3 |
| 3 | blinking B = mean abs(r_i − r_i−1) / (2 mean r), also for the convective cover | B(3.75) ≤ ½ B(15), or B(15) ≤ 0.02 | 1 = never less, ¼ = smooth in time; ½ is their middle in ratio | missed / missed |
| 4 | means, 3.75 against 15 min | rain 5 %, convective share 0.05, cover 0.01, longwave and sunlight 1 W/m² | `time-step-convergence.md` | not read at 3.75 / missed on land (rain +125 %) and at 295 K, 5 m/s (sunlight +75) |
| 5 | convection is there | convective share ≥ 0.5 in every column | [mine]; a column that stops convecting is no cure | missed in some / missed at 0.3 bar |
| 6 | energy, water, every step, forward and leapfrog | 10⁻⁶ W/m², 10⁻⁹ kg/m²/s | present column tests | met |
| 7 | **no jump:** rain on a line of states through P_T = 0, P_q = 0, a new top level, a neutral layer near the ground | change goes to zero with the distance. Printed beside it, not judged: "the rain has no jump, the heating still has one, as in the source" (coordinator, 2026-12-27) | the definition | missed |
| 8 | leapfrog, the globe's way, rows 1–3 at 15 and 7.5 min, three columns: **day50-c, dayland-c, sea285w8-c** (named 2026-12-27, before the build) | as above, B ratio ≤ 0.71 | half the span of row 3 | – |
| 9 | keys off | bit for bit | – | – |
| 10 | **restart in the middle**, A on, forward and leapfrog, the memory of A6 in the restart | bit for bit the unbroken run | coordinator | – |

**Today's model in the eleven columns (2026-12-27, before the build; defaults, trigger on; `tools/showers_rows.py`).** Every row tried; the number is how many of the 4 starts meet it.

| column | 1 length | 2 short | 3 blinking | 4 means | 5 share | **convective share at 15 / 7.5 / 3.75 min (row 5)** |
|---|---|---|---|---|---|---|
| day50-n | 0 | 0 | 0 | 4 | 4 | 0.99 / 0.99 / 0.98 |
| day50-c | 0 | 0 | 0 | 0 | 4 | 0.66 / 0.70 / 0.73 |
| dayland-c | 0 | 0 | 0 | 0 | **0** | 0.00 / 0.00 / 0.00 |
| sea285w8-c | 0 | 0 | 4 | 0 | **0** | 0.31 / 0.28 / 0.27 |
| sea295w8-c | 0 | 0 | 0 | 0 | 4 | 0.75 / 0.73 / 0.72 |
| S2 (sea290w5-c) | 0 | 0 | 0 | 0 | 4 | 0.98 / 1.00 / 1.00 |
| S5 (sea290w5-n) | 0 | 0 | 0 | 4 | 4 | 0.91 / 0.90 / 0.90 |
| 0.3 bar, sea290w5-n | 0 | 0 | 0 | 4 | **0** | 0.00 / 0.00 / 0.00 |
| 0.3 bar, day50-n | 0 | 0 | 0 | 4 | **0** | 0.00 / 0.00 / 0.00 |
| 3 bar, day50-n | 0 | 0 | 0 | 0 | 4 | 0.82 / 0.78 / 0.76 |
| 3 bar, day50-c | 0 | 0 | 0 | 4 | 4 | 0.91 / 0.89 / 0.89 |

- **Today's model misses the rule in every column.** Nearly all convective rain falls in single steps (length 15 / 7 to 8 / 4 min). Exception: sea285w8-c (15 / 19 / 23 min).
- **Row 6 is met,** forward (at most 6 · 10⁻⁸ W/m², 1 · 10⁻¹⁶ kg/m²/s) and leapfrog at 15 and 7.5 min, one start (3 · 10⁻⁸, 3 · 10⁻¹⁷).
- **In dayland-c and at 0.3 bar there is no convective rain,** so rows 1 to 3 cannot be read there and count as missed; row 4 at 0.3 bar is met by large-scale rain alone.
- **Rows today's model cannot judge:** 7 (needs the unit test; by the code it jumps), 8 (the leapfrog column writes 20-day means only, no single steps), 9 (no new key exists), 10 (the column has no restart, and A6 does not exist). Row 8 did not name its three columns; they were named afterwards, before the build.
- Rain of 1 mm/day or less belongs to no shower; it is below 1 % of the convective rain here.

*Not judged, printed:* the columns with A2 alone, and with A without A5. BOMEX; rain there, where the case has none, stands in the first lines of the report (today no moisture gets out of the lowest layer; trigger off with mixing carried it but rained 0.6 to 1.5 mm/day where there is none); the sunlight of S2, which will fall by about 100 W/m² with today's cloud constants.

**Not blind:** all numbers of section 3 were known when these limits were written. A2 alone would miss rows 1 to 3 (the 285 K and the 295 K, 8 m/s column; B ratio 0.71 in the cloudy 50 m column), and row 4 at 295 K, 8 m/s (sunlight −4). The wet-land column meets rows 1 to 4 with it, so the rule can be met.

**Order, and what would make me stop:**
1. Row 7 as a unit test. If A3 with A4 cannot be made free of jumps: **stop**.
2. Columns. One row missed: **stop, report, no second form.**
3. **Before both:** the collapse of 22 November again, with the parts of A that exist (`showers-hadley.md`). The Earth step of A is not part of this week.
4. A constant would have to be added or fitted, or the form holds only at 1 bar: **stop**.

## 7. Weak points
- **Corrections from the code review (2026-12-27).** `showers_lzb.py` has a parcel that is slightly too cold, works on temperatures in single precision, and leaves out the columns stopped by P_T ≤ 0. So **the globe estimate of section 3 (2 % and 0.2 %) is not reliable, and the size of question 320 on the globe is unknown.** The fault itself, seen in the column, stands. `showers_pilot.py` counted showers of 1 to 2 steps instead of those below 30 min. Read anew by the rule (one start), trigger off misses row 2 in four of the six 1-bar columns read (both 50 m seas, wet land, sea 285 K), not "5 of the 6 columns of section 3".
- One start for each pilot column. Forward steps only; the globe's leapfrog acts like twice the step.
- The closure changes the climate of the columns too (50 m sea with clouds: sunlight −28 W/m², rain 3.77 → 3.19 mm/day). Whether that is nearer to nature a column cannot say.
- The columns have no rising or sinking air. On the globe the wind sets when showers begin.
- That A keeps the convective share near 60 % on the globe is not known. The closure lowers convective rain where it acts; O'Gorman & Schneider report less of it outside the tropics.

## 8. Files
`tools/showers_pilot.py` (columns), `tools/showers_lzb.py` (snapshots). Local, not in git: `out/showers-design/` with `table.txt` (all columns of the table), `pilot.txt`, `pilot2.txt`, `lzb.txt`, `toy.py`. New papers in `out/papers` of the main folder: `willett2026_ga8`, `hottovy_stechmann2015`, `davies2013_memory`, `martin2017_gmd`, `randall_pan_ntrs2001`, `yano2020_cqe` (only searched, not used).

## P. Pilot with existing keys (written 2026-12-26, before its first number)
**Purpose:** to find columns that show the fault that is left when the humidity trigger is off. The two known shower columns S2 and S5 rain at every step then, so they cannot show it.
**No verdict, no limits.** The numbers only choose columns; whatever is seen here is no longer blind and will be named as such.
- Program: `columns_of_the_convection_switch` (test code, unchanged), 300 days, last 200 read, one start each.
- Columns: fixed sea at 285, 290, 295, 300 K with wind 2.5, 5, 8 m/s, with and without clouds; a day-and-night sun over a 2 m and a 50 m deep sea and over wet land (one soil layer).
- Settings: as is; trigger off; trigger off with "shallower" and with "qref"; trigger off with the closure `lengthen_tau_q`; the last two together.
- Steps 15, 7.5 and 3.75 min. One thread.
- Read: share of steps with raining convection, showers per day, their length in minutes, share of the convective rain in showers of at most 2 steps, exits, rain in its two parts, longwave, sunlight, cover.

**What departed from this plan:** the closure cannot run in the named test program (its checks refuse it), so those columns, and all at 0.3 to 3 bar, ran with `toyclim scm`. Where both ran the same column the numbers agree. The settings with mixing or closure ran on 8 columns, not all. The thin and thick columns were added after the first reading.

## 9. Build plan and unit tests (written 2026-12-26; no code yet; waits for the Hadley result)
**Keys, all off by default:**
| key | part | where |
|---|---|---|
| `[convection] cloud_top = "scan"` (today, default) or `"most_buoyancy"` | A3 + A4 | `physics/convection.rs` |
| `[clouds] conv_rain_memory = "3h"` (absent = today) | A6 | `physics/clouds/`, value in the cloud memory of the column, which the restart already carries |
| `bl_trigger_rh = 0`, `deep_closure = "lengthen_tau_q"`, `shallow = "qref"` | A1, A2, A5 | exist |

"A" = all of these, written out in one case file. `cloud_top = "most_buoyancy"` together with `keep_lowest`, `release_cape` or `shallow = "shallower"` is refused, since none of them is defined for a part layer.

**A3, A4 exactly.** b = T_parcel − T at the levels, linear in ln p between them; b = 0 at the lowest level, where the parcel starts. B(p) = R ∫ b d ln p upward from there, inhibition negative. Every downward crossing of b is a candidate; the one with the largest B > 0 is p_LZB; none: no convection. If b > 0 at the highest level, p_LZB is the model top. Share w_k = the part of layer k below p_LZB; w enters P_q, P_T, the shift, f_q and every tendency. CAPE as printed stays today's number, so that old outputs compare.

**A6 exactly.** After convection, for each level: P̄_k ← P̄_k + (w_k P − P̄_k)(1 − exp(−Δt / 3 h)), Δt the model step in both time schemes, once per step. Cover of level k = today's logarithm of P̄_k. Cold start: P̄ = 0.

**Unit tests** (each written so that today's scheme fails it where today's scheme is at fault):
1. *No jump (row 7):* states on a line through P_T = 0, P_q = 0, a crossing that passes a level, a crossing that passes a layer edge, and a neutral layer near the ground (± 10⁻¹³ K). The change of the rain must shrink in proportion when the distance is cut 10, 100, 1000 times. **Printed beside it, not judged: the same for the heating and drying of each level** (the jump named above).
2. *Conservation:* water and energy of the column for random states, deep and mixing, with fusion, forward and leapfrog (row 6).
3. *Known top:* with one buoyant layer and the crossing on a layer edge, `most_buoyancy` gives the tendencies of `scan` to rounding.
4. *Inhibited layer:* two buoyant layers with a lid; the larger B wins; the two scans differ as expected.
5. *Refinement:* L26, L52, L104 of the same profile: rain converges; with `scan` it steps.
6. *Memory:* steady rain fills P̄ to 1 − e⁻¹ after 3 h at steps 15, 7.5 and 3.75 min alike; dry air empties it the same way.
7. *Restart (row 10):* cut in the middle, bit for bit, forward and leapfrog; an old restart without the memory starts at 0 with a log line, or is refused if the length is wrong.
8. *Keys off (row 9):* bit for bit, and `scripts/regress`.
9. *Pressure:* the no-jump and conservation tests at 0.3, 1 and 3 bar and at half gravity.

**Order:** tests 1 to 5 with A3 + A4; then A6 with 6 and 7; the tool that reads rows 1 to 5 and 8, reviewed; then the columns.

## 10. Checkpoint 2026-12-27: what follows for the form of A
**The rule chooses no form** (`showers-hadley.md`: undecided). Both forms meet an obstacle:

| form | Hadley cell | thin air, 0.3 bar, row 5 (share ≥ 0.5) |
|---|---|---|
| A with the mixing | **collapses in every reading** (−66 to −74 %) | share 1.00 with the existing parts |
| A without the mixing | −25 ± 9 % against today, −1 ± 17 % against the control | **share 0.00** with the existing parts, both columns (one start, 15 and 7.5 min) |

So **A without A5 will very probably miss the frozen rule in the two thin columns,** and one miss ends the stage. A3 and A4 change where the top is, not whether the column is dry against q_ref; that is why I expect no help from them [expectation]. This conflict is not mine to solve; the rule is unchanged.

**Building plan, once a form is chosen** (one thread; my time and machine time are estimates unless marked):
| step | work | machine |
|---|---|---|
| 1. A3 + A4, unit tests 1 to 5, 9; the heating jump printed | 1.5 h | 0.5 h builds and tests |
| 2. The two thin columns first: early stop | – | 5 min |
| 3. A6, tests 6 and 7 (restart) | 1.5 h | 0.5 h |
| 4. Test code: leapfrog column writes every step (row 8); reader for the remembered cover; reviews | 1 h | 0.5 h |
| 5. Eleven columns, 3 steps, 4 starts: A, and printed A2 alone and the other form | – | 11 min per set (measured), 35 min |
| 6. Leapfrog columns, row 8 | – | 10 min |
| 7. Keys off: `scripts/regress`, `scripts/check` | 0.5 h | 1 to 2 h |
| 8. Report | 0.5 h | – |

Together about 5 h of work and 4 to 5 h of machine, **one working day.** The stage ends 30 December 19:00; begun by 29 December morning it still fits.

## 11. Decision and expectation, written before the build (2026-12-27, question 324)
- **Built: A without the mixing** (A1 to A4 and A6; A5 dropped, the existing `qref` stays off). It is a decision of the coordinator with the advisor, not the answer of the Hadley rule. The rule says: with the mixing "out" (74 ± 7 % lost); without it "undecided" (25 ± 9 % against today, 1 ± 17 % against the control). A fact beside it, not an excuse: the baseline is odd, with the trigger 17 % of the tropical rain is convective, without it 78 %.
- **The column rule is unchanged:** all eleven columns count, the thin ones too; one miss ends the stage; no second form; no constant added.
- **EXPECTED NOT PASSED: row 5 in both columns at 0.3 bar.** The set runs all the same, once, all columns in one go, and every row is read and printed also after a miss.
- **Printed beside it, not judged:** the columns with A2 alone. A form with the mixing is not built, so none is printed (addition (d) falls away in that part).
- **Keys:** as in section 9, but `cloud_top = "most_buoyancy"` is refused with any `shallow` other than "none". Both keys warn at the start of a run: "experimental, not accepted".

**Why the share is 0.00 at 0.3 bar (read and run anew with the existing exit probe, 15 min, one start).** Not for lack of buoyancy and not through the search for the top: the parcel is buoyant at every step (CAPE median 10 800 J/kg over the 290 K sea, 28 900 over the 50 m sea). At 98 % of the steps the scheme leaves because P_q ≤ 0, in today's model and in the existing parts alike: in thin air the rising parcel holds far more vapour and ends up to 30 K warmer than the air around it, so 70 % of *its* saturation is far more water than the column holds. All rain then falls by large-scale condensation. (The other 2 %: today the trigger closes; with the existing parts it runs, with rain below 0.005 mm/day.) A3 and A4 do not touch this.

## 12. Built and tested, before the columns (2026-12-27)
**Built, off by default, "experimental, not accepted" in the log:** `[convection] cloud_top = "most_buoyancy"` (A3, A4), `[clouds] conv_rain_memory = "3h"` (A6). No constant added.

| row | result of the unit tests |
|---|---|
| 7, no jump of the **rain** | met at P_T = 0, at P_q = 0, where the top passes every layer edge and level centre between σ 0.55 and 0.2, and with ±10⁻¹³ K in stirred air; at 1, 0.3 and 3 bar and at half gravity. The change shrinks tenfold with each tenfold smaller distance |
| 10, restart | met bit for bit: on the globe cut after the first (forward) step and in the leapfrog, in the column forward and leapfrog |
| 6, water and energy | met in the test columns, forward and leapfrog (≤ 7 · 10⁻⁹ W/m², 2 · 10⁻¹⁷ kg/m²/s) and in 4000 random columns |

- **The rain has no jump, the heating still has one, as in the source.** Example at P_T = 0: the level that changes most loses 15 K/day at once, at any distance. **At P_q = 0 the same holds, and for the drying too** (34 K/day, 54 g/kg/day at 1 bar): without the mixing the scheme stops there. Printed, not judged.
- **Row 7 carries two readings (coordinator, 2026-12-27): met on the states listed before the build; read strictly missed, the rain still jumps where two layers hold equal buoyancy (15.2 to 11.9 mm/day).**
- **The named gap is real:** where two layers hold equal cumulated buoyancy, the top moves at once and the rain with it (example: 15.2 to 11.9 mm/day). Section 4 left this to the sea 295 K, 8 m/s column. I read row 7 by the list of section 9, written before the build, so I did not stop here; read strictly, "a new top level" could include it.
- **Today's scheme fails the same tests,** as it should: at P_T = 0 it stops from full rain, and 10⁻¹³ K near the ground changes its rain from 27 to 185 mm/day.
- **Code review:** four findings, all mended: a leapfrog column that turned to NaN would have passed row 6; a map field `cl_split` of zeros; the summary could say "met" where row 8 was missed; the memory (and the older `conv_probe`) used the case's step and not the column's where they differ (the columns of this rule always gave both).
- *My own slip:* the first build and its first unit-test run used more than two threads for about 40 s.

## 13. Result of the set (read once, 2026-12-27): NOT PASSED
**In BOMEX this form rains 0.24 mm/day (mean of 24 h) where the case has none.** It is large-scale rain: the convection never acts there, the run equals the one without moist convection byte for byte, and so does today's model.

**Nine of the eleven columns meet every row read. Both columns at 0.3 bar miss row 5 with a share of 0.00, as written down before the build. One miss ends the stage.** Number = starts of 4 that meet the row.

| column | 1 length | 2 short | 3 blinking | 4 means | 5 share | 6 energy, water | 8 leapfrog | all |
|---|---|---|---|---|---|---|---|---|
| day50-n | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |
| day50-c | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | met | met |
| dayland-c | 4 | 4 | 4 | 4 | 4 (0.99) | 4 | met | met |
| sea285w8-c | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | met | met |
| sea295w8-c | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |
| S2 (sea290w5-c) | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |
| S5 (sea290w5-n) | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |
| **0.3 bar, sea290w5-n** | 0 | 0 | 0 | 4 | **0 (0.00)** | 4 | – | **MISSED** |
| **0.3 bar, day50-n** | 0 | 0 | 0 | 4 | **0 (0.00)** | 4 | – | **MISSED** |
| 3 bar, day50-n | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |
| 3 bar, day50-c | 4 | 4 | 4 | 4 | 4 (1.00) | 4 | – | met |

Row 7: met on the states listed before the build; read strictly missed, the rain still jumps where two layers hold equal buoyancy (15.2 to 11.9 mm/day). Row 9: see the end of this section. Row 10: met. Rows 1 to 3 at 0.3 bar cannot be read (no convective rain) and count as missed.

**What the numbers do not say.** Over the sea the convection now runs at **every step of the 200 days**: the showers have not become longer, they are gone, and it rains without a break (row 1 is met by "above 12 h"). Only the wet land has showers, 8.7 h long at 15, 7.5 and 3.75 min alike. A column has no wind that rises and sinks; on the globe that would decide when it rains.

**The 295 K, 8 m/s column: it does not jump there.** The top lies in one layer (226 hPa) at all steps, at every step length and start: 0 switches in 200 days, 0 % of the rain. With A2 alone the top switches between 266 and 696 hPa 43, 70 and 128 times a day (15 / 7.5 / 3.75 min) and 35, 26 and 23 % of the convective rain falls in the steps right after a switch. So A3 cures it here; but the column is steady, and that says little about states that pass through the gap. **Wet land does:** there the top moves by two layers or more 2.0, 1.7 and 1.4 times a day, with 1.6, 0.5 and 0.2 % of the rain (one start). No limit applies to these.

**Printed, not judged: A2 alone** (what A3, A4 and A6 add). It misses eight of the eleven: the two thin ones, row 3 in both 50 m seas at 1 bar and at 3 bar (those with clouds also row 4), and rows 1 to 4 in sea285w8-c and sea295w8-c.

**What changes in the columns, today's model → A** (sunlight absorbed, W/m²): S2 254 → 149, sea285w8-c 223 (196 at 3.75 min) → 152, sea295w8-c 260 → 166, wet land 342 → 266, 50 m sea with clouds 313 to 326 → 309, 3 bar with clouds 345 → 249. With today's cloud constants the air column becomes far too bright.

**Cost:** 127.7 ms per step against 124.3 today (T21, one thread, mean of 4 short runs each; single runs differ by up to 12 ms, so the difference is not resolved). The cloud memory grows from 3 to 5 numbers per layer and place.

**What it would touch if ever switched on:** every case with moist convection. The Earth and aquaplanet gates would need new cloud constants (P4, P5); the overturning (A1 and A2 alone: 14.9 against 19.9); benchmark item 1, which uses this scheme; planets with thin air keep no convection.

**Row 9, keys off:** met. `scripts/regress --against origin/main` (aa0e175) PASS: six short cases and today's Earth (T42, 12 steps, against its anchor 1088db4) byte for byte the same at 1 and 2 threads; five columns the same byte for byte. `scripts/check` OK: 577 tests passed, 0 failed, 52 long ones not run (ignored). The Earth case was skipped in the first pass because its input files were missing in this folder; it was run on its own after they were linked.
