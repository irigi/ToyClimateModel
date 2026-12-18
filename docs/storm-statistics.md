# Invented storms against Earth's observed tropical cyclones: a record

Owner's order of 2026-12-18 ("After the storms", step 3). **A record, not a target:** nothing in the model or in the
storm rules (`docs/plans/fine-detail.md` §12) is tuned to it, and nothing was changed in response. Where a mismatch
points to a rule or to a reading of a paper, it is written as a question (116, 117) with the evidence.

- **Tool:** `tools/storm_stats.py`, tested by `tools/test_storm_stats.py`.
  - `toyclim storms <run>` lists every point of every track of the model's vortices, as the viewer draws them
    (`atlas::detail::storms::listing`).
  - `storm_stats.py list` makes the per-storm list: start, end, track, strongest wind, lowest pressure, outer radius.
  - `storm_stats.py compare` writes the tables below and the figures in `docs/figures/storms/`.
- **To rerun it on the final Earth run:**

  ```
  .venv/bin/python -I tools/storm_stats.py list <run> --out out/storm_stats/<name>
  .venv/bin/python -I tools/storm_stats.py compare out/storm_stats/<name> --figures <dir> \
      [--ncep-raw <folder with ncep_uwnd/, ncep_vwnd/>]
  ```

  The run needs the hourly weather stream (or 6-hourly) and the 5-daily snapshots of `t`, `q`, `ps`, `tos`.
- **Model:** `out/p9/t42_explorer`: one Earth year at T42, 6-hourly weather. It is an earlier Earth, not the accepted
  one.
- **Observations:** IBTrACS v04r01, storms with genesis in 1991–2020.
  - Citations: Knapp et al. 2010, BAMS 91, 363, doi:10.1175/2009BAMS2755.1; Gahtan et al. 2024,
    doi:10.25921/82ty-9e16.
  - Licence: publicly available from NOAA NCEI; no licence is stated and a citation is requested.
  - Fetched by `tools/fetch_reference.py --only ibtracs` into `reference/raw/ibtracs/`; the note is in `SOURCE.md`
    there.
  - Sizes: Chavas & Emanuel 2010 (doi:10.1029/2010GL044558), median r0 423 km.

**Definitions, the same for both.**
- **Storm:** a track whose largest surface wind reaches 34 kt (17.5 m/s).
- **Genesis:** its first point at or above 34 kt. **Lifetime:** from genesis to its last point at or above 34 kt.
- **Basin:** that of the genesis point, by IBTrACS's boundaries (Technical Details, Appendix C). The rule gives
  IBTrACS's own basin at the first point of 5019 of 5022 observed tracks.
- **Observed winds:** USA_WIND (1-minute means), and WMO_WIND (mostly 10-minute) only where USA_WIND is missing (46 of
  2665 storms). Only 00, 06, 12 and 18 UTC points of main tracks are used.
- **Model wind:** the drawn wind, a potential-intensity wind with no averaging period.
- **Model outer radius:** r0. The observed one is ROCI (the radius of the last closed isobar, not best-tracked), so the
  published median r0 is shown beside it.

## Tables

**Storms per year.** The model value is its one year; the observed columns are 1991–2020 by calendar year of genesis.

| | model | observed mean | year-to-year SD | range |
|---|---|---|---|---|
| storms (≥ 34 kt) | 83 | 88.8 | 9.0 | 71–104 |
| reaching 64 kt | 42 | 47.9 | 6.2 | 38–60 |
| northern hemisphere | 54 | 62.4 | 8.2 | 46–77 |
| southern hemisphere | 29 | 26.4 | 4.0 | 17–36 |
| North Atlantic (NA) | 7 | 14.5 | 5.6 | 7–30 |
| East North Pacific (EP) | 11 | 16.6 | 4.9 | 8–27 |
| West North Pacific (WP) | 24 | 25.8 | 4.7 | 14–34 |
| North Indian (NI) | **12** | 5.5 | 1.6 | 2–10 |
| South Indian (SI) | 11 | 16.5 | 2.7 | 10–23 |
| South Pacific (SP) | 17 | 9.8 | 3.5 | 4–20 |
| South Atlantic (SA) | 1 | 0.1 | 0.3 | 0–1 |
| of SP: south-east Pacific (120–70°W) | 0 | 0.0 | 0.0 | 0 |

**Distributions** (10th / 50th / 90th percentile):

| | model (83) | observed (2665) |
|---|---|---|
| \|genesis latitude\| [°] | 12 / 17 / 23 | 10 / 15 / 24 |
| \|latitude of strongest wind\| [°] | 13 / 19 / 24 | 12 / 18 / 29 |
| lifetime at ≥ 34 kt [h] | **0 / 12 / 65** | 24 / 102 / 240 |
| strongest wind [m/s] | 22 / 33 / 56 (largest 66.9) | 21 / 33 / 67 |
| lowest pressure [hPa] | **868 / 943 / 976** (lowest 820; 9 below 870) | 926 / 979 / 999 |
| outer radius at the strongest wind [km] | **899 / 1056 / 1077** | ROCI 222 / 333 / 444 (1584 storms); published median r0 423 |
| genesis within 5° of the equator | 0 | 19 (0.7 %) |

**Genesis month** (storms a year):

| month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N model | 1 | 0 | 1 | 0 | 2 | 6 | 5 | 9 | 8 | 12 | 7 | 3 |
| N observed | 0.6 | 0.3 | 0.5 | 0.9 | 2.9 | 5.1 | 8.8 | 13.3 | 13.6 | 9.5 | 4.9 | 1.9 |
| S model | 4 | 8 | 4 | 4 | 2 | 0 | 2 | 0 | 0 | 1 | 1 | 3 |
| S observed | 5.8 | 5.8 | 4.9 | 2.9 | 0.7 | 0.3 | 0.2 | 0.1 | 0.3 | 0.7 | 1.5 | 3.3 |

## Figures

- `docs/figures/storms/storms_tracks.png`: model tracks and genesis points (blue) above IBTrACS (orange: genesis
  points 1991–2020, and the tracks of 2020).
  - The model's genesis lies in the observed belts: the West Pacific, the Bay of Bengal and Arabian Sea, the East
    Pacific off Mexico, the South Indian Ocean, and the South Pacific from Australia to 150°W.
  - No model storm forms within 5° of the equator or in the south-east Pacific.
  - The model's tracks are short stubs of a few hundred kilometres. The observed ones run thousands of kilometres, and
    many recurve into the mid-latitudes.
  - Four model storms form where IBTrACS has none: 57°S 51°W, 57°N 3°W (North Sea), 43°N 11°W (Bay of Biscay) and
    23°N 36°E (Red Sea).
- `storms_basins.png`: storms per basin; whiskers show the observed year-to-year range.
  - The West Pacific, East Pacific and South Pacific are inside the observed range.
  - The North Atlantic (7) is at its lowest observed year.
  - The South Indian (11) is near its lowest.
  - The North Indian (12) is above its highest observed year (10).
- `storms_season.png`: genesis month per hemisphere and basin.
  - The southern hemisphere's season follows the observed one (January–March, with nothing in June–September except
    two storms in July).
  - The northern season peaks in October, not August–September.
  - The West Pacific peaks in October–November, not August.
  - The North Atlantic has no storm before September and peaks in December.
  - The North Indian peaks in August, the month in which almost none form on Earth; the observed seasons are May and
    October–November.
- `storms_distributions.png`:
  - Genesis latitude and latitude of strongest wind overlap the observed ones, with a second model peak at 20–22°.
  - Lifetime: most model storms last under a day.
  - Strongest wind: the median is right, but nothing goes above 70 m/s.
  - Pressure: the model is far deeper, down to 820 hPa.
  - Outer radius: the model sits at 900–1100 km, the observed ROCI at 200–450 km, and the published median r0 is
    423 km.

## What matches, what does not, and where it comes from

**Matches.** All of these are inside the observed year-to-year range:
- the global count and the count reaching 64 kt;
- the hemispheric split and the southern season;
- the genesis latitudes, including none near the equator;
- the empty south-east Pacific and South Atlantic (the single SA storm is the 57°S one below);
- the median strongest wind.

**Does not match, with the source of each.**

1. **Lifetime (median 12 h, observed 102 h): from the invented layer's following of the model vortices.**
   - Storm tracks have a median of 9 six-hourly points.
   - Genesis comes exactly 24 h after a track starts, because the tests use 24 h means. The track then ends a median
     24 h later: 77 of 83 end over open sea.
   - 31 of 83 are followed within 12 h by a new track starting within 700 km with the same sense of rotation: one
     storm cut into pieces, each piece waiting another 24 h for genesis.
   - The cause is not the 6-hourly sampling. The hourly month `out/viewer/t42_detail`, with the same 6 h gap allowance,
     gives a median of 14 h and 4 of 11 cut.
   - The model's vortex hardly weakens before it is lost. Its own wind at the last point is 10.6 m/s against a peak of
     12.8 m/s (median), and its pressure is 2 hPa above its lowest.
   - So the vortex drops out of the detection (depth below the 7 × 7 mean ≥ 200 Pa, warm core ≥ 0.5 K: both are
     assumptions of §12) or out of the continuation reach. → **Question 117.**
2. **Outer radius (median 1056 km) and pressure (median 943 hPa, down to 820): from the invented layer's size rule.**
   - At 87 % of the 471 drawn points, r0 is exactly the bound min(PI/|f|, (π/2)√(U_β/β)) of Chavas & Reed (2019,
     eq. 12). At 81 % that bound is the Rhines term (median 1065 km; PI/|f| median 1614 km).
   - The model vortex's own r2 is never the smaller one.
   - The central pressure is integrated inward from r0 by gradient-wind balance, so a too-large r0 makes it too deep.
     By drawn wind: 17–25 m/s gives 974 hPa, 33–45 m/s gives 933 hPa, and 45–70 m/s gives 876 hPa (Earth's lowest
     observed is 870).
   - Chavas & Reed say outer size "qualitatively follows" the smaller scale. Their comparison is with the zonal-median
     r2 of their own CAM5 storms, not with observed sizes. → **Question 116.**
3. **The North Indian: too many (12 against 2–10), and in July–September: the VI threshold as published, applied to
   the model's monsoon depressions.**
   - The model's July–August deep shear there is right: 25.2 m/s monthly mean against 24.2 observed (NCEP 1991–2020,
     |V250 − V850|).
   - The vortices sit in a median 16 m/s of shear, yet VI ≤ 0.145 at 100 % of their points, because the moist monsoon
     mid-levels keep χm small.
   - On Earth those systems stay monsoon depressions.
   - No question: ruling 3 fixed the thresholds as published. It is a limit of one threshold on VI.
4. **The seasonal lag in the West Pacific and the North Atlantic: from the model's weather (too few model vortices in
   the observed peak months).**
   - Sea temperature in the genesis regions matches OISST within 0.2 °C in every basin, because the run's sea surface
     follows the observed climatology. Monthly-mean shear is within 1–2 m/s in the peak months.
   - The model has few tropical vortex tracks in July–August: West Pacific 18 and 24 against 35–40 a month in
     September–November; North Atlantic 2 and 6 against 14–20.
   - The North Atlantic's late storms (November–December) also have too little shear: 13.1 m/s against 20.6 observed.
5. **The North Atlantic and South Indian, low counts: mostly from the model's vortices, partly from ventilation.**
   - The NA had 100 tropical vortex tracks over open sea, but only 67 % of their points pass the VI test this hour,
     and 6 % pass the 24 h test.
   - One year cannot separate this from the year-to-year spread: 7 is still an observed year.
6. **High-latitude storms (4 of 83): from the rules as ruled.**
   - Under cold air aloft, the potential intensity over cold sea reaches 33–36 m/s (the polar-low regime). That passes
     Komacek's PI threshold, and ruling 3 forbids a latitude rule.
   - IBTrACS does not record polar lows, so these have no observed counterpart.
   - The Red Sea storm forms in a heat low over a coastal cell (81 % sea) with PI 102 m/s. Its PI is the same at every
     point; this was not investigated further.

## What one year cannot tell

- One model year is one draw. Its count, basins and seasons can only be placed within the observed spread, not
  called right or wrong. The North Atlantic at 7 and the South Pacific at 17 are each inside some observed year.
- The count of 83 may be right for the wrong reason: if the 31 cut tracks are pieces of one storm each, the year has
  52–60 storms (below every observed year). If the cuts are joined (question 117), each storm also waits 24 h less.
- The wind distribution compares a 1-minute observed wind with an unaveraged drawn wind. A 10-minute convention would
  lower the observed winds by about 7–12 % (from memory; not checked).
- ROCI is not r0, and it is not best-tracked. The published median r0 (423 km) is the better comparison.
- The run is an earlier Earth (`t42_explorer`). The final Earth run (#58) may differ in its vortices and shear.

## Questions for the owner

116 and 117 are written in `docs/progress.md` under "Open questions for the owner".
