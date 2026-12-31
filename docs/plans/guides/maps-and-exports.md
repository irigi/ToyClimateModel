# Guide: maps, local statistics and exports (P8)

For an Opus session without access to Fable. Written 2026-12-16, checked against `origin/main` 23ca9e8. Read first: SPEC.md
1674–1700 (milestone), 1248–1264 (§9.4.9), 961 onward (field names), `docs/owner-rules.md`. "From memory" marks facts not
checked in a source. Nothing here changes a criterion, SPEC.md or a default.

**Earth retuning.** The retuning of Earth with both shortwave keys is approved; read its state in `docs/progress.md`. All
**tools** (steps 1–8) can be built now on existing runs. What must wait: the station calibration, and every accepted
Earth number (step 9).

**May it start?** SPEC.md says more than two failed P7 benchmarks block P8. Owner rule 3 allows the *tools* to be built now.
So build; do not declare P8 accepted.

## 1. State as checked

| Piece | State |
|---|---|
| `tools/make_atlas.py` | does not exist |
| `tools/downscale.py` | fixed 6.5 K/km (SPEC wants the model's own); **cell means not preserved**; Python loop per pixel |
| `tools/export_layers.py` | 16-bit PNG + JSON; **no GeoTIFF** |
| `tools/point_rain.py` | constants are placeholders (its own docstring); uses the rain rate only |
| `tools/koppen.py`, `atlas/koppen.rs` | same rules, same result in every cell compared (`docs/progress/P9.md`, entry "2026-12-07 — P9 stage V0") |
| Holdridge, Whittaker, rivers, lakes, glacier mask, snow line, wind roses | not built |
| P/PET | Priestley & Taylor (1972) not available (question 23) |

**These tools do not work on the final Earth run as it stands** (`out/q38/t42/eq6` in the main folder; read it, never write
there):
- `downscale.py:136` reads `fields/orog_000000.npy`; a restarted segment has no step 0. Take any `orog_*.npy`.
- `--orographic` needs monthly `u850`, `v850`; that run saved none.
- There is no `mrro` (runoff) climatology in that run, nor in the TropoPlate slab records. Rivers need it.

`out/p9/t42_explorer` has monthly u850, v850, precip, evap, tas: use it to develop downscaling. It is an earlier Earth, not
an accepted one.

## 2. A defect that decides whether this works on exoplanets

The Köppen limits are millimetres per *Earth* year, but the code sums rain over the *planet's* year: `downscale.py:135`,
`koppen.py` (`month_s`), `atlas/products.rs:135, 226, 259`. Checked 2026-12-16 with `koppen.classify`: 27 °C and
1800 mm per Earth year is "Af" (rain forest); the same rain rate on a 6.1-day orbit (TRAPPIST-1e) is "BWh" (hot desert).
The layer labelled `mm/year` has the same fault. The vegetation code does it right: per 365.25 days (`climate.rs:47-50`).
Also, `koppen.py` crashes on a calendar with one month, which the tidally locked cases use (`months = ["all"]`).

Fix as step 1. For Earth nothing may change beyond the ratio of the case's year to 365.25 days. It touches the viewer's atlas
module: agree with the viewer session first (owner rule 8). Also recheck any climate map already shown for a short- or
long-year world.

## 3. Steps that can start now

**Step 1. One loader and the year fix.** New `tools/world_data.py`: opens a run, finds orography and heightmap
(`meta.json` → `config.surface.heightmap`), months, units; clear errors for missing fields. Tests: the case above gives
"Af" for a 6.1-day and a 365.25-day year; a one-month calendar classifies from annual values and the legend says so (SPEC.md
§9.4.9); the Earth class map before and after differs in no more than the cells explained by the year ratio; list them.
Then the same change in `atlas/` with the same test in Rust.

**Step 2. Cell means preserved.** Test first: after downscaling, the area-weighted mean of every fine field over each model
cell equals the model's value to 1e-6 relative (precipitation) or 1e-6 K (temperature), on Earth, the test world and
TropoPlate. Use the model's own cell membership (`grid.rs:286`, `box_average`), otherwise coasts never close. Multiply
precipitation by a factor per cell, after clipping negatives. If a cell has model rain but a fine sum of zero, spread it evenly.
*Choice to state:* for temperature the mean is taken at the model's height, so shift by a constant per cell.

**Step 3. The model's own lapse rate**, per cell and month. Tests: an artificial atmosphere with 5 K/km gives 5; inversions
and cells where 850 hPa lies under the ground follow a written rule. Needs monthly temperature on levels with heights:
check which maps a run has (`t850` and `tas` exist in `t42_explorer`). If there are too few, list the maps the next Earth run
must save.

**Step 4. Orographic rain** (Smith & Barstad 2004). Fetch the paper; the constants now stand only in a docstring. Test:
the paper's single-ridge example, peak within 5 %. Then the four mountain boxes: sign of windward minus lee, and correlation
against WorldClim compared with plain interpolation. Fix the box limits and windward sides in a file before the first
comparison. The moist stability is fixed at 0.005 s⁻¹; SPEC asks for the model's.

**Step 5. Rivers and lakes.** Tests: a tilted plane, a bowl (becomes a lake), a two-basin world; total outflow + lake gain =
total runoff to 1e-9. Depression filling: fetch Planchon & Darboux (2002) or an equivalent. The ocean is `h ≤ 0`, so dry land
below sea level (Caspian, Dead Sea) is ocean here. Earth row: 7 of the 10 largest basins among the model's 20; take the
ranking from a fetched source (e.g. Dai & Trenberth 2002, from memory) before routing. Until a run saves `mrro`, P − E over
land may stand in, labelled so; it is not an acceptance value.

**Step 6. Further layers.** Holdridge and Whittaker (fetch limits, per Earth year as in step 1), snow line, glacier mask (snow
at the cap), wind roses, ocean currents. A missing input gives "layer not available: field X missing", not an empty map.
P/PET stays out until the paper is supplied.

**Step 7. GeoTIFF.** `rasterio` and `tifffile` are not installed; `tools/requirements.txt` is numpy, matplotlib, netCDF4,
xarray, numcodecs. Either ask the owner for one dependency, or write an uncompressed single-band writer (a few tags).
Test: an independent reader (`gdalinfo` or QGIS) shows the right corners and values. For other planets write the planet's
radius, not Earth's WGS84.

**Step 8. `tools/make_atlas.py <run>`.** Test: finishes on an Earth run, the test world and a tidally locked world, and lists
every layer as written or "not available, why". Open and describe every figure.

**Size.** The TropoPlate heightmap is 4096 × 8192. Twelve months in float64 is 3.2 GB per field, and the per-pixel
Köppen loop runs over about 13 million land pixels. Work in latitude bands, float32, vectorised. Offer an output grid
(e.g. 0.25°) but test the cell means at that same resolution.

## 4. Step 9, after the new Earth defaults: stations

1. Before that run starts, hand its author this list, since it cannot be added later: hourly stations, at least 20 in
   different Köppen classes, with `precip, precip_conv, prsn, tas, gust, sfcwind, clt, cape, pw, ps`; climatology maps
   `mrro, u850, v850, t850` and more temperature levels. Present gate cases have 12 stations with few fields.
   `snc` (snow cover) is named in SPEC.md but is not in the code.
2. Choose stations and the held-out half **before** looking at model output; commit the list. Public hourly data, e.g. NOAA
   ISD (from memory; check access and licence).
3. Fit the point-rain generator on one half, with large-scale predictors only: convective share, CAPE, column water,
   rate, wind. **Never latitude, longitude or a station name**, or it cannot be used on another planet.
4. Score the held-out half by the four SPEC rows, ≥ 75 % of stations. Fit once, score once.

## 5. Machine time
Steps 1–8 are post-processing: no model run. Step 9 uses the Earth run planned anyway. Measured T42 cost, 8 threads idle: 29.9
min per model year keys off, 56.8 both keys before the recent speed-up (`docs/progress.md`, questions 48–52, step 3, in
PR #46). Run times of the tools are not measured.

## 6. Likely failures

| Sign | Do |
|---|---|
| cell means off at coasts | membership differs from the model's; use its binning. Not a tolerance to widen |
| lee side too wet | check wind sign and that rows run north to south; then record |
| Himalaya fails | T42 orography is smooth and the monsoon wind may be wrong; 3 of 4 is enough for correlation, but the sign is asked in all four: report "not met" with the wind beside it (rule 1) |
| extreme hourly rain outside × 3 | report with the model's own hourly distribution; do not add a place-dependent factor |
| big basins missing | compare the model's runoff with observed basin precipitation first: routing or climate? |

## 7. Decisions for the owner
1. GeoTIFF: allow one dependency, or an own small writer?
2. Output grid for very large heightmaps: full size or 0.25°?
3. Confirm "millimetres per 365.25 days" for biome limits on all planets. (Recommended. SPEC.md divides the orbit into 12 parts
   but does not say per which year the limits count. A one-line clarification of SPEC.md is proposed, not made.)

## 8. Must not be done
No write into `out/` of another session. No tuning of the model on downscaled fields. No acceptance on the present Earth run.
No edit of `godot/` or `atlas/` without agreement with the viewer session.
