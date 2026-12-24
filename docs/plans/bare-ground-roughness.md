# Roughness of bare ground: how much does the land default of 0.1 m matter? (question 265)

Saved data and offline arithmetic only: no run, no change, no value proposed. Ordered by the coordinator on 2026-12-24.
**Method and limits below are written before the numbers.** Known to me already: 16.8 mm against 8.0 mm of daily evaporation from held-wet soil for 0.1 m against 4 mm
(`land-soil-resistance.md`, section 14); the model's day-night range at stations is about 3 K too small; three all-land station cells are at least half bare (Riyadh, Tamanrasset, "sahara" 24° N 10° E).

1. **What each land cell of the frozen Earth carries**, from code and stored configuration (`out/q56/gate_view/meta.json`).
2. **Share of land that is bare or sparse**: class 60 of the Copernicus map ("bare / sparse vegetation", plants on less than 10 %), per T42 cell; ice sheets apart.
3. **C_H and C_D** by the model's law (Louis 1979), z₀h = 0.1 z₀, for z₀ = 100, 10, 1 mm; at the lowest level and with 10 m as the reference height; neutral, and at the median Ri of day and night from item 4.
4. **Sensible heat at the three station cells**, hourly, gate year. The lowest-level state is found from the saved 2 m temperature, 10 m wind and skin temperature with the model's own profile functions
   (dry ground: the surface has the humidity of the air). Day: 10–16 h, night: 21–5 h solar time.
   - *Closure:* the rebuilt flux with 0.1 m against the saved flux: day mean within 10 %, night mean within 3 W m⁻². Missed: the numbers are printed, no reading.
   - *(i) Everything held* (air, skin): ΔH for 10 and 1 mm. This is the upper limit.
   - *(ii) Skin held,* the 2 m temperature diagnosed anew.
   - *(iii) Skin answers, air held:* longwave emission, sensible heat and a soil with the model's thermal inertia at the daily period, I √ω = 1414 · √(7.27·10⁻⁵) = 12.1 W m⁻² K⁻¹
     (phase left out). The day-night range of the 2 m temperature follows from it. In a real run the air would answer too.
   - *Beside it:* all all-land cells at least 80 % bare, in the 5-daily snapshots (00 UTC, so mostly nights), lowest level saved, wind from the hourly 10 m wind (method of `tools/night_coupling_earth.py`).
5. **Published values** by kind of ground, and sources for the form drag of relief, which speaks for a larger value on a cell of 300 km.

**What counts as relevant** (10 mm against 100 mm; 1 mm is printed):
- *for the day-night range:* |change| ≥ 0.3 K in (iii), mean of the three cells: a tenth of the missing 3 K. The sign is stated: a larger range helps, a smaller one makes the error worse.
- *for the heat of the land:* |ΔH| of (i), 24-hour mean of the three cells, times the bare share of the land, ≥ 1.4 W m⁻²: a tenth of the land's 14.0.
- Neither: "not relevant at this grid".

## Closure missed; second way in, fixed after the first numbers were seen
The first run missed its closure at all three cells: by day 14 % too little (219–247 against 256–286 W m⁻²), at night 7–9 W m⁻² too little. So by the plan it carries no reading. Cause, from the code
(`boundary_layer.rs`, "near-surface diagnostics from the new state"): the 2 m temperature and 10 m wind belong to the air *after* the step, the flux to the air *before* it. The lowest layer
is about 130 m thick and loses much of the difference within 900 s; the stress is 15 % low at night in the same way. No fault, but the saved diagnostics cannot give back the flux.

**Second way:** the air before the step is found from the saved flux and stress themselves (the temperature and wind at the lowest level with which the law with 0.1 m gives both). The fluxes then close by
construction, so another check is needed: this air must agree with the air of the first way within 1.5 K (median of the absolute difference) and its wind within 25 %. The limits for relevance stay.
Beside it, not in the first list: the 24-hour ΔH of (iii).

## Result (2026-12-24)
`tools/bare_ground_roughness.py`; gate Earth year. Nothing run, nothing changed.

**1. What the land carries.** No map. The stored configuration has no roughness key, prognostic vegetation is off, and `land_z0` is 0, which means the default: **every land cell has z₀ = 0.1 m for momentum
and 0.01 m for heat and vapour**, forest, desert and ice sheet alike, also under snow (the 1 mm of `z0_ice` is used on sea ice only, although `docs/tuning.md` calls it "sea-ice and snow roughness").

**2. Bare or sparse ground:** 15.7 % of the land without ice sheets, 14.2 % of all land. 168 of 1830 cells are at least 80 % bare, 64 more at least half (cells with more than half land).

**3. Exchange coefficients** (10⁻³; Ri at the lowest level, 65 m: −0.82 by day, 0.14 at night; medians of the three cells):

| height | z₀ | neutral C_D / C_H | day | night |
|---|---|---|---|---|
| 65 m | 100 mm | 3.81 / 2.81 | 7.92 / 6.83 | 1.36 / 1.00 |
| | 10 mm | 2.07 / 1.64 | 3.46 / 3.12 | 0.74 / 0.58 |
| | 1 mm | 1.30 / 1.08 | 1.76 / 1.60 | 0.46 / 0.38 |
| 10 m | 100 mm | 7.54 / 5.03 | 10.66 / 7.58 | 6.20 / 4.13 |
| | 10 mm | 3.35 / 2.51 | 4.45 / 3.55 | 2.76 / 2.07 |
| | 1 mm | 1.89 / 1.51 | 2.28 / 1.92 | 1.55 / 1.24 |

(At 10 m the same Obukhov-like stability is approximated by Ri proportional to height.)

**4. Three desert cells** (second way, check met at 3 of 3: 0.8–0.9 K, wind 9–11 %; the first way, whose closure was missed, gives the same reading). Means; saved flux 269 by day, −29 W m⁻² at night:

| instead of 100 mm | 10 mm | 1 mm |
|---|---|---|
| (i) everything held: ΔH day / night / 24 h | −147 / +12 / **−40** W m⁻² | −207 / +18 / −56 |
| (ii) skin held: range of the 2 m temperature | −0.6 K | −0.9 K |
| (iii) skin answers: skin by day / night | +3.7 / −0.6 K | +7.1 / −0.9 K |
| (iii) 2 m temperature by day / night | −0.3 / −0.4 K | −0.5 / −0.7 K |
| (iii) **range of the 2 m temperature** | **+0.13 K** | +0.12 K |
| (iii) ΔH 24 h | −17 W m⁻² | −35 W m⁻² |

(+ at night means less heat from the air to the ground.) All-land cells at least 80 % bare, nights of the 5-daily snapshots (8805 values): H −23, −13, −9 W m⁻² for 100, 10, 1 mm.

**Reading by the fixed limits**
- *Heat of the land:* **relevant.** −40 × 0.142 (share of all land) = −5.7 W m⁻² of the land mean with everything held (limit 1.4). With the skin answering −2.4, still above. **The sign: less sensible heat from the land**, which already
  gives too little (`surface-heat-split.md`). So a smaller value would not repair that error, it would add to it.
- *Day-night range:* **not relevant in this estimate.** +0.13 K (limit 0.3), in the helpful direction but far from the missing 3 K. Two effects nearly cancel: the skin swings about 4 K more, but the 2 m
  temperature then lies closer to the air above.
- **What the estimate leaves out:** the air is held. By day the air over the desert would be heated less, so its own daily swing would shrink. That could turn the small + into a −. Only a run could tell.
  Phase and depth of the soil's heat are simplified. Wind would grow with less drag; also left out.

**5. What the sources give** (read by me)
| ground | momentum | heat | source |
|---|---|---|---|
| bare soil, all kinds | 0.01–10 mm, "frequently around" 1 mm | below momentum | Meier et al. (2022), GMD 15, 2365 |
| desert plots in the Sahara, Namibia, North America (29 rows read) | 0.02–8.7 mm | – | Prigent et al. (2012), AMTD 5, 2933, Table 1 (after Marticorena, Greeley) |
| "desert" in a weather model | 13 mm | 0.13 mm | IFS documentation Cy43r1, Part IV, Table 8.3 |
| "semidesert" there | 170 mm | 1.7 mm | same |
| relief, as one effective value | up to several dekametres in mountains | "hardly affected" by relief | ECMWF Tech. Memo. 427 (2003) |

- **For a larger value than 10 mm:** on a cell of 300 km the drag of hills counts too. An older ECMWF model had 1.3 m over deserts (Prigent et al. 2012). The model has no other drag from unresolved relief (SPEC.md,
  known limits), so **0.1 m for momentum over deserts is not plainly wrong**.
- **For heat this argument does not hold.** Both ECMWF texts keep the roughness for heat small, and lower it where the momentum value is raised for relief. The model has 10 mm for heat over deserts, the IFS table
  0.13 mm. **The one-sided point is therefore the heat roughness, tied to momentum by the fixed ratio 0.1.**
- The desert rows come from places chosen for dust studies; rock and mountains are few among them. A value for whole T42 cells was not found.

*Corrected by the code review before the merge:* the first version used the bare share of the ice-free land (0.157: −6.3 and −2.7) against a limit taken from all land. The reading is the same.

**In plain words.** The model treats every piece of land as equally rough. For a desert that is too rough where heat is concerned, and perhaps not where wind is concerned, because hills
also brake the wind. It matters for how much heat the desert gives to the air. It does not explain why our days and nights differ too little. This is a finding; no value is proposed.
