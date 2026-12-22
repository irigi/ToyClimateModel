# Question 194: how a station samples the model near a coast — the rule, declared before scoring

Stage 1, written 2026-12-22 (branch `p8-q194`). **Nothing is scored here.** No value at a station, or at a station's
cells, of the coupled viewer year has been opened, plotted or computed; only its file names, array shapes, units, time
axis, land fraction and orography were read (the last two are model inputs, bit-identical to the gate year's). No
candidate sampling was tried on the gate year. No default, criterion, physics or SPEC.md change. The published step 9
verdicts (wind95 MET 13/17, diurnal range NOT MET 4/17, rain NOT MET) stay whatever the later score is.

Label used below: **[invented]** marks a number with no source.

## 1. How stations are sampled now

- `crates/toyclim-core/src/stations.rs:35, 63`: every station field is `PointSampler` (`grid.rs:134–186`), bilinear from
  the four surrounding Gaussian cells: linear in latitude between rows (clamped at the outermost row), periodic linear
  in longitude. Sea cells count like land cells. The saved `stations/*.npy` hold only the blended value, so they cannot
  be re-sampled; the hourly maps in `weather/` can.
- Height: the series is at the model's surface, z_model = the same bilinear mix of `orog`. Only the climate tables add
  a column at the station's height (`tools/step9_stations.py`, `atlas/height.rs:326`, question 197). The diurnal range
  uses no height.
- Other places that sample a point the same way: Γ and z_model (`atlas/height.rs:330`), the viewer's climate chart
  (`atlas/products.rs:710`) and meteogram (`atlas/flow.rs:698`), and the 00 UTC snapshots in `tools/dtr_causes.py:210`.
  `tools/downscale.py:90` is the same interpolation for maps, not stations. **This plan changes none of them.**
- No bug found: the four weights recomputed in Python reproduce the saved `land` (< 1e-4) and `orog` (< 0.1 m) at all 36
  stations.

The 36 matched stations (35 have a diurnal-range record; Summit has none). Land fraction and height are model inputs.

| Station | Half | Land fraction of the four cells (NW / NE / SW / SE) | Weights | Sampled land | Model surface [m] | Station, ISD [m] |
|---|---|---|---|---|---|---|
| iquitos | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.01 / 0.14 / 0.06 / 0.80 | 1.000 | 188 | 93 |
| manaus | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.14 / 0.27 / 0.21 / 0.38 | 1.000 | 67 | 80 |
| mumbai | score | 0.38 / 0.69 / 0.00 / 0.52 | 0.03 / 0.31 / 0.06 / 0.60 | 0.536 | 231 | 11 |
| miami | fit | 0.54 / 0.00 / 0.20 / 0.03 | 0.41 / 0.34 / 0.14 / 0.12 | 0.249 | -2 | 1 |
| darwin | fit | 0.00 / 0.00 / 0.11 / 0.62 | 0.02 / 0.03 / 0.44 / 0.51 | 0.370 | 42 | 31 |
| brasilia | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.03 / 0.81 / 0.01 / 0.15 | 1.000 | 682 | 1060 |
| bamako | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.82 / 0.17 / 0.01 / 0.00 | 1.000 | 382 | 380 |
| kinshasa | score | 1.00 / 1.00 / 0.92 / 1.00 | 0.47 / 0.45 / 0.04 / 0.04 | 0.997 | 449 | 313 |
| riyadh | fit | 1.00 / 0.97 / 1.00 / 1.00 | 0.14 / 0.22 / 0.25 / 0.40 | 0.994 | 456 | 624 |
| alice_springs | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.38 / 0.59 / 0.01 / 0.02 | 1.000 | 391 | 545 |
| tamanrasset | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.04 / 0.63 / 0.02 / 0.31 | 1.000 | 768 | 1412 |
| niamey | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.07 / 0.26 / 0.15 / 0.52 | 1.000 | 315 | 223 |
| denver | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.17 / 0.61 / 0.05 / 0.17 | 1.000 | 1743 | 1647 |
| tehran | score | 0.27 / 0.30 / 1.00 / 1.00 | 0.22 / 0.07 / 0.54 / 0.17 | 0.790 | 1149 | 1208 |
| madrid | fit | 0.58 / 0.54 / 1.00 / 1.00 | 0.00 / 0.00 / 0.27 / 0.73 | 0.999 | 450 | 640 |
| santiago | score | 0.00 / 0.93 / 0.16 / 0.99 | 0.09 / 0.44 / 0.08 / 0.39 | 0.808 | 975 | 474 |
| ankara | score | 0.77 / 0.99 / 0.90 / 0.94 | 0.24 / 0.64 / 0.03 / 0.09 | 0.931 | 622 | 952 |
| buenos_aires | fit | 0.92 / 1.00 / 0.84 / 0.49 | 0.02 / 0.00 / 0.80 / 0.18 | 0.775 | 6 | 20 |
| atlanta | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.01 / 0.54 / 0.01 / 0.44 | 1.000 | 197 | 308 |
| london | fit | 0.80 / 0.69 / 0.39 / 0.75 | 0.15 / 0.80 / 0.01 / 0.04 | 0.707 | 34 | 25 |
| paris | score | 0.69 / 0.34 / 0.75 / 1.00 | 0.01 / 0.06 / 0.09 / 0.85 | 0.936 | 240 | 120 |
| delhi | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.43 / 0.31 / 0.15 / 0.11 | 1.000 | 947 | 237 |
| kunming | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.22 / 0.24 / 0.25 / 0.29 | 1.000 | 1575 | 2103 |
| nairobi | score | 1.00 / 1.00 / 1.00 / 0.95 | 0.02 / 0.00 / 0.85 / 0.13 | 0.993 | 985 | 1624 |
| johannesburg | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.13 / 0.01 / 0.83 / 0.04 | 1.000 | 1148 | 1506 |
| chicago | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.14 / 0.41 / 0.12 / 0.34 | 1.000 | 240 | 205 |
| moscow | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.39 / 0.17 / 0.31 / 0.13 | 1.000 | 163 | 190 |
| montreal | score | 1.00 / 1.00 / 0.98 / 1.00 | 0.17 / 0.62 / 0.05 / 0.16 | 0.999 | 285 | 36 |
| fairbanks | score | 1.00 / 1.00 / 1.00 / 1.00 | 0.42 / 0.30 / 0.16 / 0.12 | 0.999 | 719 | 131 |
| kiruna | fit | 0.94 / 1.00 / 1.00 / 0.49 | 0.62 / 0.19 / 0.15 / 0.05 | 0.937 | 238 | 493 |
| yakutsk | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.64 / 0.09 / 0.24 / 0.03 | 1.000 | 526 | 99 |
| beijing | score | 1.00 / 0.81 / 0.90 / 0.33 | 0.47 / 0.39 / 0.08 / 0.06 | 0.875 | 661 | 35 |
| ulaanbaatar | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.02 / 0.62 / 0.01 / 0.34 | 1.000 | 1325 | 1330 |
| baker_lake | score | 1.00 / 0.98 / 1.00 / 0.99 | 0.09 / 0.45 / 0.07 / 0.38 | 0.989 | 159 | 19 |
| summit | fit | 1.00 / 1.00 / 1.00 / 1.00 | 0.34 / 0.17 / 0.33 / 0.16 | 1.000 | 2585 | 3207 |
| south_pole | fit | 1.00 / 1.00 / 1.00 / 1.00 | 1.00 / 0.00 / 0.00 / 0.00 | 1.000 | 2758 | – |

**Sea cells:** 19 of 36 stations have some sea in at least one of the four cells; the sampled value is more than 1 % sea at 12,
more than 10 % sea at 8 (Mumbai, Miami, Darwin, Tehran, Santiago, Buenos Aires, London, Beijing) and more than half
sea at 2 (Miami, Darwin). All of these are among the 35.

## 2. What is saved per surface type

- **No near-surface air value exists per tile, in the output or in the code.** Each cell has up to three tiles (open
  ocean, sea ice, land; `surface/mod.rs`), but one air column. The 2 m temperature is one number per cell, from the
  tile-mean skin temperature and the lowest level (`physics/boundary_layer.rs:357, 421`); the 10 m wind is one number
  per cell from the cell's roughness (line 433). A land-tile sampling therefore needs new model code and a new run.
- Skin temperature: `ts` is the cell mean (`primitive/output.rs:282`); `tos` is the sea's own (line 215); the land tile's
  own is not an output. Hourly maps of `ts` are not saved.
- Saved hourly for every cell in both viewer years (`weather/`, 13 files, 8766 samples, the same instants as the station
  series): `tas`, `uas`, `vas`, `precip`, `precip_conv`, `huss` and others. **Not** saved hourly per cell: `gust`, `cape`, `pw`.
- So only a rule that **chooses or weights whole cells** is possible. It works for `tas` and the cell's 10 m wind. The
  fitted rain generator (needs `cape`, `pw`) and gust generator (needs `gust`) cannot be fed under a new sampling.
- **What no such rule can do:** a coastal cell's own sea share stays in its 2 m temperature.

## 3. Sources opened

1. **ECMWF Forecast User Guide, section 8.1.4.1**, "Selection of grid points for meteograms"
   (confluence.ecmwf.int/display/FUG, last updated 2026-08-17): for a land location, of the four grid points around it "if
   there is at least one land grid point then the nearest land grid point is chosen (even though a sea grid point may be
   nearer)"; a land grid point has a fraction of land cover "greater than 50%"; with no land grid point the nearest is
   taken. **Section 2A.1.3.1** ("Land-Sea mask", updated 2026-05-24): the same 50 % definition. **Section 9.9** (updated
   2026-06-02): the choice changes the diurnal range, and it means that some coastal locations "may not reflect the
   effects of the nearby sea".
2. **ECMWF Forecast User Guide, section 3.4.1** (updated 2026-05-24): interpolation of 2 m temperature and 10 m wind near a
   coast uses the mask to decide which of the four points are land or sea, so that coastal gradients are not smoothed; it
   adds that the need is much smaller at today's resolution.
3. **Simmons et al. (2021), ECMWF Technical Memorandum 881, p. 11:** in the comparison of ERA5 with station temperatures,
   stations where the fractional land-sea mask at the station is below 0.5 are left out (reason given: unreliable
   feedback data there, not representativeness).
4. **Cowtan et al. (2015), Geophys. Res. Lett.**, doi 10.1002/2015GL064888, accepted manuscript (eprints.whiterose.ac.uk/95782), p. 7: the whole cell's air
   temperature stands for land in a mixed cell; separate land and sea air temperatures would be better "but these are not
   standard diagnostics in the CMIP5 models". P. 10: air temperatures are masked to cells with a non-zero land fraction,
   and land and sea are blended by land fraction with a floor of 0.25.
5. **Seierstad and Nipen (MET Norway), AMS 2017 poster 314121:** at 159 Norwegian coastal stations a *fitted* weighting of a
   land and a sea point beats the nearest point at most stations. **This speaks against assuming that land only is
   best**; a fitted weight per station is not allowed here (ruling 4).

None of these tests a T42 model (cells about 300 km wide). The ECMWF rule is for 9 km cells: at T42 it is an analogy.

## 4. The options

Notation: the four cells i with present bilinear weights w_i (Σ w_i = 1), saved land fraction f_i (`land`), cell values x_i.
Present sampling **P**: x = Σ w_i x_i.

| | Formula | Inland (all f = 1) | Coast | Small island / no land cell near |
|---|---|---|---|---|
| **A. Weighted by land fraction** | x = Σ w_i f_i x_i / Σ w_i f_i | as P | sea cells fade out continuously; no threshold | any land > 0 takes all the weight; if Σ w_i f_i = 0: P |
| **B. Nearest land cell** (source 1 as written) | x = x_n, n the nearest of the four with f > 0.5 | **changes**: one cell instead of four, at all 36 stations | one land cell | no f > 0.5: the nearest cell |
| **C. Bilinear over land cells** (threshold of source 1, idea of source 2) | m_i = 1 if f_i > 0.5, else 0; x = Σ w_i m_i x_i / Σ w_i m_i | as P | mostly-sea cells dropped, the rest keep their relative weights | Σ w_i m_i = 0: P |

Geometry only (sampled land fraction; the stations where A or C moves a weight by more than 0.005):

| Station | Half | P | A | B | C | Weight kept in C | z_model P → C [m] |
|---|---|---|---|---|---|---|---|
| mumbai | score | 0.54 | 0.58 | 0.52 | 0.58 | 0.91 | 231 → 249 |
| miami | fit | 0.25 | 0.49 | 0.54 | 0.54 | 0.41 | −2 → −3 |
| darwin | fit | 0.37 | 0.56 | 0.62 | 0.62 | 0.51 | 42 → 36 |
| tehran | score | 0.79 | 0.93 | 1.00 | 1.00 | 0.71 | 1149 → 1272 |
| santiago | score | 0.81 | 0.95 | 0.93 | 0.96 | 0.83 | 975 → 1051 |
| buenos_aires | fit | 0.78 | 0.80 | 0.84 | 0.84 | 0.82 | 6 → 1 |
| london | fit | 0.71 | 0.71 | 0.69 | 0.71 | 0.99 | 34 → 34 |
| paris | score | 0.94 | 0.96 | 1.00 | 0.97 | 0.94 | 240 → 250 |
| kiruna | fit | 0.94 | 0.95 | 0.94 | 0.96 | 0.95 | 238 → 237 |
| beijing | score | 0.88 | 0.91 | 1.00 | 0.91 | 0.94 | 661 → 690 |
| ankara | score | 0.93 | 0.94 | 0.99 | 0.93 | 1.00 | unchanged |
| nairobi | score | 0.99 | 0.99 | 1.00 | 0.99 | 1.00 | unchanged |

### Recommendation: C

- **Physics:** the stations stand on land. Over a mostly-sea cell the 2 m temperature follows a surface that hardly warms
  by day; mixing it in is a property of the interpolation, not of the model's land. In a mostly-land cell it follows land.
- **Sources:** the 50 % threshold and the four-cell limit are ECMWF's (source 1). Keeping bilinear weights among the
  land cells is this plan's own choice, so that inland stations do not change and the score isolates one thing.
- **Not A:** it has no threshold, but no source opened uses it for a station, and where a sliver is
  the only land near it gives a mostly-sea cell full weight. **Not B:** it would change every station and mix "nearest instead of bilinear" with "land
  instead of sea".
- **General:** only the run's own `land`. Aquaplanet: P. All-land planet: P. Sea ice is not land. No station or planet is
  named in the rule.
- **Weak points:** a jump at f = 0.5; the value may come from a cell up to a grid length away; Miami, Darwin and Mumbai keep
  38–46 % sea inside their cells; small islands gain nothing; a real coastal station does feel the sea (source 5).

## 5. The rule, exactly

1. `land`: the first `fields/land_<step>.npy` of the run, constant in time. `lat`, `lon`: `meta.json` → `grid`. Station
   coordinates: `lat`, `lon` in `docs/plans/p8_step9_isd.toml`.
2. Cells and weights w_i: exactly `PointSampler::new` (`grid.rs:145`), in 64-bit arithmetic.
3. m_i = 1 where f_i > 0.5 strictly, else 0 (no T42 Earth cell equals 0.5). W = Σ w_i m_i. If W > 0: w'_i = w_i m_i / W. If W = 0: w'_i = w_i.
   No minimum W: a small W still counts, as in ECMWF's "nearest land point … regardless of distance" (section 9.9).
4. A field is formed in each cell first and weighted afterwards: tas_i; wind_i = √(uas_i² + vas_i²).
5. Values: `weather/<v>/*.npy`, files in order of the step number, value = stored / scale + offset (`weather.json`).

**Affected stations** (w' ≠ w), fixed now, 10: held out: Mumbai, Tehran, Santiago, Paris, Beijing; fit half: Miami, Darwin, Buenos Aires,
London, Kiruna. The other 26 are identical by construction.

## 6. The scoring plan (stage 2; not started)

**Year:** `/home/blue-whale/Projects/ToyClimateModel/out/q56/coupled/view` (days 36 525–36 890.25, 8766 hourly samples).
**Observations:** the ISD files and `obs_stats` of step 9, unchanged (2011–2020).

**Step 0, check of the path.** P is recomputed from `weather/` and compared with `stations/`. Pass: |tas| ≤ 0.02 K, wind ≤ 0.01 m/s,
monthly diurnal range ≤ 0.01 K at all stations. On the gate year this was measured for P only: 0.0156 K, 0.0060 m/s, and 0.0053 K
against the published `step9.json` (16-bit storage and rounding). The three limits are those numbers rounded up [invented].
If it fails: stop.

**Step 1, two samplings, one year.** P and C, both from `weather/`, same code, scored once, both printed whatever they show.

| Row | Statistic | Threshold, copied | Where |
|---|---|---|---|
| Diurnal range (**primary**) | `monthly_dtr` (`step9_stations.py:267`): local days with ≥ 20 values, months with ≥ 10 such days | every observed month within 3 K; ≥ 75 % of the 17 held-out stations | SPEC.md 1694–1696; `step9_stations.py:80, 81, 477` |
| Wind 95th percentile (guard) | 95th percentile of the hourly wind, **no gust generator** (`model_cell`, line 460) | within 30 %; ≥ 75 % of the 17 | SPEC.md 1695–1696; line 470 |
| Rain rows | **not scored** | – | `cape`, `pw` not saved per cell; only 2 of 17 stations have hourly gauges |

- Nothing is fitted: neither row uses the generators, so the fit half serves as well as the held-out half for the
  paired comparison. The criterion rows are still counted on the 17 held-out stations.
- The wind row without the generator is **not** the published row; on the gate year both gave 13/17 (step 9, R3).
- Reported for each affected station, P beside C: monthly diurnal range, its largest monthly error, annual Tmax and Tmin
  errors, annual tas bias at the model surface and at the ISD height, wind ratio. For the height: Γ' = Σ w'_i Γ_i (`gamma.npy` of
  `toyclim lapse`) and z' = Σ w'_i z_i, the one rule of question 197 with the sampling's own weights.

**Step 2, the verdict, fixed now.** For each affected station s: e(s) = the mean over its observed months of |model − ISD| monthly
diurnal range; d(s) = e_C(s) − e_P(s); D = mean of d(s) over the 10 affected stations; n = number of them with d(s) < 0.
N_dtr, N_wind = held-out stations meeting each row. Apply in this order:

1. **Worse:** D ≥ +0.3 K, or N_dtr(C) < N_dtr(P), or N_wind(C) < N_wind(P).
2. **Better:** not worse, and D ≤ −0.3 K, and n ≥ 8 of 10, and |B_C| < |B_P| (added by ruling 3 below, before scoring).
3. **No different:** everything else.

- 0.3 K is a tenth of the criterion's 3 K [invented]. 8 of 10 has a one-sided chance of 5.5 % for ten independent fair coins; the
  level is [invented], and stations of one model year are not independent, so it is a rule, not a significance test.
- An affected station without a finite e(s) in both samplings stops the scoring. All 10 have both records.
- The verdict is about the sampling. Whether a row of P8 is met is stated separately, for P and C, and replaces nothing.

**Step 3, the coastal excess B** (a condition of "better" since ruling 3). B_X, for X = P, C: mean signed diurnal-range error of the 10 affected stations minus that of the 25
unaffected ones with a record; a station's signed error is the mean over its observed months of model − ISD. If sea cells cause the coastal excess, C moves this difference **towards zero**. If it
goes past zero, C is not simply removing a sampling error.

## 7. What the result can and cannot show

- **"Better" is weak evidence that C is right.** The model's diurnal range is too small at all 35 stations (gate year, −3.1 K), and
  dropping sea cells is expected to raise it. Any change that raises it lowers the error, right or wrong. Hence the
  wind guard, step 3, and choosing C on physics before the score.
- **The year is only partly independent.** Its weather is new; the model, the stations, the geometry and the observations are those
  of the gate year, whose scores (and the low values at Miami, Darwin, Mumbai) prompted the question.
- **Only P against C on the same year is cause and effect.** The coupled year has the model's own sea temperatures, is a single year
  and still warms (+0.16 K/decade at c5); the gate year had observed sea temperatures. A difference between the years
  must not be read as an effect of the sampling. The annual tas bias carries the coupled warmth in both samplings, so
  it is reported without a verdict.
- C also moves the sampled point and its height (Tehran +123 m, Santiago +76 m). A shift constant within a month does not
  change the diurnal range; the different place may.
- With 5 affected held-out stations, N_dtr can rise by at most 5. From the gate year's 4/17 that is 9/17, below the 13 needed: the
  row is **expected to stay NOT MET** (expected, not measured; the coupled year's own count is unknown).

## 8. Read again as a sceptic: every remaining choice

Settled above: which cells and weights (5.2); strict > 0.5 (5.3); no land cell (5.3); tiny W (5.3); wind formed before weighting
(5.4); source of the values for both samplings (step 0); months, local days and records (step 9's functions); which
stations are "affected" (listed); mean, not median, for D; order of the verdicts; what happens on missing values; height weights.

**For the coordinator's ruling before stage 2:**

1. Option C, or A or B instead.
2. The two invented numbers of the verdict: 0.3 K and 8 of 10.
3. The wind guard without the gust generator, and no rain rows. The alternative is a new run that saves `gust`, `cape` and `pw` hourly per cell.
4. What "better" leads to. Proposal: C is only *offered* as the method for future station scores. Adopting it changes how a P8
   criterion is measured, so it goes to the owner (owner rule 4). `stations.rs`, the viewer and `downscale.py` stay as they are.

## 9. Rulings (coordinator, 2026-12-22, before any scoring)

1. **Option C approved** as written in section 5: only the run's own land fraction, no station or planet named, falls back to the
   present sampling, no model physics changed. The threshold is ECMWF's; at T42 it is an analogy.
2. 0.3 K and 8 of 10 stand, labelled invented.
3. **"Better" needs one more condition, |B_C| < |B_P|** (step 3), because dropping sea cells raises the range almost
   automatically. If the other conditions hold and this one fails, the verdict is "no different". "Worse" is unchanged
   and comes first.
4. The wind guard without the gust generator is accepted, labelled as **not the published row**. Rain rows are not scored. No new run.
5. "Better" leads only to C being offered to the owner as the method for later station scores. The published step 9
   verdicts, `stations.rs`, the viewer and `downscale.py` stay as they are, whatever the result.

No change to the rule once step 0 has passed; anything that looks wrong is reported instead.

## 10. Result (2026-12-22; nothing above was changed after step 0)

Scored once on the coupled viewer year ("surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K still to come"): D = −0.355 K, n = 9 of 10,
B_P = −0.839 K, B_C = −0.112 K, N_dtr 1 → 0, N_wind 15 → 15 of 17. **Verdict: worse** (N_dtr falls, at Tehran). C is not offered; the present
sampling stays. Details: `docs/progress.md`, entry "2026-12-22 (2)".
