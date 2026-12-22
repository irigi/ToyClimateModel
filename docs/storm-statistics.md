# Invented storms against Earth's observed tropical cyclones: a record

Owner's orders of 2026-12-18 ("After the storms", step 3; then rulings on questions 116 and 117). **A record, not a
target:** nothing in the model or in the storm rules (`docs/plans/fine-detail.md` §12) is tuned to a statistic here.
Four states of the invented layer are recorded side by side:

- **First version** (PR #93): the tracking and size rules as first built.
- **Tracking fix** (question 117): storms continue on a weaker test than starts them (Bengtsson et al. 2007) and are
  linked across gaps as TempestExtremes links them (Ullrich & Zarzycki 2017); size 0.40 × the Chavas & Reed scale
  (on the r0 target of the owner's first ruling on question 116, since replaced).
- **Warm core** (PR #110): drawn only while the model's low keeps a warm core (fading out, owner's ruling 1);
  Hart's (2003) frontal test built but off (this run saves no 900–600 hPa thickness); the eye of Chavas, Lin & Emanuel
  (2015, p. 3657) added to the profile; size 0.69 × the Chavas & Reed scale, calibrated once on Earth's measured median
  radius of 12 m/s winds (Chavas & Emanuel 2010, 197 km; `docs/tuning.md`).
- **Step 2** (the PR of this record; owner's rulings at the storm checkpoint): the radius of largest wind of Chavas &
  Knaff (2022) from the radius of the 17.5 m/s wind, and CLE15 from (vm, rm), so the outer radius follows; the drawn
  wind grows and falls at Emanuel's (2000) observed average rates (question 134, option b); a gap of at most 18 h in
  the warm-core test is drawn across, as TempestExtremes bridges a gap in a track, and a storm tropical again only
  after longer is not drawn again (the flicker of track 1955). Size factor unchanged, 0.69.

- **Published constants** (question 151, 2026-12-22): Chavas & Knaff's radius with the constants of the published paper, and the
  size factor derived again, 0.69 → 0.62. Tables, old beside new, in "The published constants of Chavas & Knaff" below. All
  tables above and below that section are of the states named in their columns, with the preprint's constants.

- **Tool:** `tools/storm_stats.py`, tested by `tools/test_storm_stats.py`.
  - `toyclim storms <run>` lists every point of every track of the model's vortices, as the viewer draws them
    (`atlas::detail::storms::listing`), with why each storm's track ends, its warm core, its tropical weight, Hart's B
    where known, r12 and the environmental pressure.
  - `storm_stats.py list` makes the per-storm list; `storm_stats.py compare` writes the tables below and the figures
    in `docs/figures/storms/` (of this state; those of the first version are in the history of PR #93).
  - `storm_stats.py asym850 <run> <points.csv> <track ids>`: the 850 hPa stand-in for Hart's B, a diagnostic only.
- **To rerun it on the final Earth run:**

  ```
  .venv/bin/python -I tools/storm_stats.py list <run> --out out/storm_stats/<name>
  .venv/bin/python -I tools/storm_stats.py compare out/storm_stats/<name> --figures <dir> \
      [--ncep-raw <folder with ncep_uwnd/, ncep_vwnd/>]
  .venv/bin/python -I tools/storm_stats.py errors out/storm_stats/<name>... --figure <file>
  ```

  The run needs the hourly weather stream (or 6-hourly) and the 5-daily snapshots of `t`, `q`, `ps`, `tos`. With
  `thk900_600` (or `phi600` and `phi900`) in the hourly stream, Hart's test switches on (the listing's header says `hart = on`).
- **Model:** `out/p9/t42_explorer`: one Earth year at T42, 6-hourly weather. It is an earlier Earth, not the accepted
  one. The column "gate year" is `out/q56/gate_view` (see "The gate year" below): the gate Earth with prescribed sea
  temperatures, one year at T42, hourly weather with `thk900_600`, so Hart's test is on. Hourly checks: `out/viewer/t42_detail` (one month) and Opus 1's test month `out/q56/view_test` (January).
- **Observations:** IBTrACS v04r01, storms with genesis in 1991–2020.
  - Citations: Knapp et al. 2010, BAMS 91, 363, doi:10.1175/2009BAMS2755.1; Gahtan et al. 2024,
    doi:10.25921/82ty-9e16.
  - Licence: publicly available from NOAA NCEI; no licence is stated and a citation is requested.
  - Fetched by `tools/fetch_reference.py --only ibtracs` into `reference/raw/ibtracs/`; the note is in `SOURCE.md`
    there.
  - Sizes: Chavas & Emanuel 2010 (GRL 37, doi:10.1029/2010GL044558): median r12 197 km, measured in QuikSCAT winds.
    Their median r0 (423 km) is r12 carried outward with their own outer-model constants, not a measurement, and is
    not comparable with the viewer's r0.
  - Wind and pressure: Knaff & Zehr 2007 (Wea. Forecasting 22, 71, doi:10.1175/WAF965.1), eqs. 6 and 7.

**Definitions, the same for both.**
- **Storm:** a track whose largest drawn surface wind reaches 34 kt (17.5 m/s).
- **Genesis:** its first point at or above 34 kt. **Lifetime:** from genesis to its last point at or above 34 kt,
  counting only the drawn (tropical) part of the track, as Bengtsson et al. (2007) count a TC; the whole track's length
  is given beside it.
- **Basin:** that of the genesis point, by IBTrACS's boundaries (Technical Details, Appendix C). The rule gives
  IBTrACS's own basin at the first point of 5019 of 5022 observed tracks.
- **Observed winds:** USA_WIND (1-minute means), and WMO_WIND (mostly 10-minute) only where USA_WIND is missing (46 of
  2665 storms). Only 00, 06, 12 and 18 UTC points of main tracks are used.
- **Model wind:** the drawn wind: the model's own largest wind plus the storm's excess over it times its tropical
  weight; a potential-intensity wind with no averaging period.
- **Model outer radius:** r0. The observed one is ROCI (the radius of the last closed isobar, not best-tracked): not
  the same radius.

## Tables

**Storms per year.** The model values are its one year; the observed columns are 1991–2020 by calendar year of
genesis.

| | first version | tracking fix | warm core | step 2 | gate year | coupled year (†) | observed mean | SD | range |
|---|---|---|---|---|---|---|---|---|---|
| storms (≥ 34 kt) | 83 | 96 | 92 | **83** | 62 | 67 | 88.8 | 9.0 | 71–104 |
| reaching 64 kt | 42 | 74 | 72 | **44** | 34 | 34 | 47.9 | 6.2 | 38–60 |
| northern hemisphere | 54 | 59 | 58 | 53 | 46 | 21 | 62.4 | 8.2 | 46–77 |
| southern hemisphere | 29 | 37 | 34 | 30 | 16 | 46 | 26.4 | 4.0 | 17–36 |
| North Atlantic (NA) | 7 | 8 | 8 | 7 | 6 | 3 | 14.5 | 5.6 | 7–30 |
| East North Pacific (EP) | 11 | 17 | 16 | 15 | 10 | 8 | 16.6 | 4.9 | 8–27 |
| West North Pacific (WP) | 24 | 24 | 24 | 23 | 22 | 7 | 25.8 | 4.7 | 14–34 |
| North Indian (NI) | 12 | 10 | 10 | 8 | 8 | 3 | 5.5 | 1.6 | 2–10 |
| South Indian (SI) | 11 | 10 | 9 | 8 | 2 | 22 | 16.5 | 2.7 | 10–23 |
| South Pacific (SP) | 17 | 25 | 23 | 20 | 12 | 20 | 9.8 | 3.5 | 4–20 |
| South Atlantic (SA) | 1 | 2 | 2 | 2 | 2 | 4 | 0.1 | 0.3 | 0–1 |
| of SP: south-east Pacific (120–70°W) | 0 | 0 | 0 | 0 | 0 | 3 | 0.0 | 0.0 | 0 |

(†) Coupled year: surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K still to come. This holds for every
number of that column, here and below. (‡) 4123 as first published; see "Correction of the gate year".

**Distributions** (10th / 50th / 90th percentile):

| | first version (83) | tracking fix (96) | warm core (92) | step 2 (83) | gate year (62) | coupled year (67) (†) | observed (2665) |
|---|---|---|---|---|---|---|---|
| \|genesis latitude\| [°] | 12 / 17 / 23 | 10 / 15 / 25 | 10 / 15 / 24 | 10 / 16 / 24 | 10 / 18 / 29 | 10 / 19 / 54 | 10 / 15 / 24 |
| \|latitude of strongest wind\| [°] | 13 / 19 / 24 | 10 / 19 / 27 | 10 / 19 / 26 | 11 / 19 / 28 | 13 / 21 / 30 | 12 / 22 / 52 | 12 / 18 / 29 |
| lifetime at ≥ 34 kt [h] (drawn part) | 0 / 12 / 65 | 12 / 66 / 198 | 7 / 60 / 186 | **6 / 60 / 191** | 6 / 36 / 131 | 3 / 40 / 132 | 24 / 102 / 240 |
| whole track [h] | | | 84 / 207 / 526 | 86 / 216 / 533 | 133 / 355 / 690 | 94 / 263 / 632 | |
| strongest wind [m/s] | 22 / 33 / 56 | 28 / 49 / 66 | 28 / 48 / 66 | **21 / 37 / 64** | 20 / 34 / 60 | 20 / 33 / 59 | 21 / 33 / 67 |
| lowest pressure [hPa] | 868 / 943 / 976 | 830 / 898 / 960 | 842 / 912 / 965 | **856 / 938 / 983** | 873 / 953 / 982 | 873 / 946 / 985 | 926 / 979 / 999 |
| lowest drawn pressure of all [hPa] | 820 | 782 | 803 | 790 | 809 | 773 | Earth's record 870 |
| storms below 870 hPa | 9 | | 20 | 13 | 6 | 6 | 0 |
| outer radius at the strongest wind [km] | 899 / 1056 / 1077 | 356 / 423 / 431 | 608 / 730 / 743 | 531 / 750 / 810 | 598 / 760 / 831 | 272 / 744 / 827 | ROCI 222 / 333 / 444 |
| radius of 12 m/s, median of drawn points [km] | | 89 | 197 | **199** | 211 | 210 | 197 (Chavas & Emanuel 2010) |
| drawn points | 471 | 1521 | 1372 | 1472 | 4125 (‡) | 4974 | |
| drawn points poleward of 45° | 10 | 135 | 48 | 64 | 34 | 375 | |
| genesis within 5° of the equator | 0 | 0 | 0 | 0 | 2 | 3 | 19 (0.7 %) |

**How storms end** (the diagnostic of question 117, on the first version's tracks).
At the first saved hour after a storm's track ended, what the nearest candidate failed:

| why the track ended | storms |
|---|---|
| lost its warm core (median 0.32 K against the 0.5 K test; range −0.68 to 0.50 K) | 45 |
| no pressure minimum within reach | 14 |
| a vortex just beyond reach | 12 |
| shallow (146–199 Pa against the 200 Pa test) | 9 |
| colder than around at 850 hPa | 4 |

Most storms were cut by falling just under the thresholds that start them. Since the tracking fix, none is followed
within 12 h by a new track within 700 km (31 of 83 were); in this state track start to genesis is a median 63 h,
genesis to the track's end 126 h (tracking fix: 60 h and 126 h). In this state 18 of 96 storm tracks end their drawn life (18 h without a warm core) before the
track itself ends; 367 of the 1372 drawn points are partly faded (warm core between 0 and 0.5 K).

**Hourly months.** `out/viewer/t42_detail`: first version 11 storms, lifetime median 14 h, 4 of 11 cut; tracking fix
7 storms, median 89 h; this 6 storms, 28 / 40 / 130 h, none cut, whole tracks 86 / 337 / 549 h.

**Genesis month** (storms a year):

| month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N first version | 1 | 0 | 1 | 0 | 2 | 6 | 5 | 9 | 8 | 12 | 7 | 3 |
| N warm core | 3 | 2 | 1 | 1 | 2 | 6 | 5 | 9 | 10 | 10 | 7 | 2 |
| N step 2 | 3 | 2 | 0 | 0 | 2 | 6 | 4 | 9 | 9 | 9 | 7 | 2 |
| N gate year | 1 | 1 | 0 | 1 | 2 | 5 | 3 | 6 | 8 | 8 | 6 | 5 |
| N coupled year (†) | 0 | 1 | 0 | 0 | 0 | 2 | 5 | 3 | 2 | 4 | 4 | 0 |
| N observed | 0.6 | 0.3 | 0.5 | 0.9 | 2.9 | 5.1 | 8.8 | 13.3 | 13.6 | 9.5 | 4.9 | 1.9 |
| S first version | 4 | 8 | 4 | 4 | 2 | 0 | 2 | 0 | 0 | 1 | 1 | 3 |
| S warm core | 4 | 5 | 5 | 4 | 4 | 1 | 3 | 0 | 0 | 1 | 3 | 4 |
| S step 2 | 4 | 5 | 4 | 4 | 3 | 1 | 2 | 0 | 0 | 1 | 2 | 4 |
| S gate year | 2 | 4 | 2 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 3 |
| S coupled year (†) | 2 | 4 | 11 | 14 | 7 | 4 | 2 | 0 | 0 | 0 | 1 | 1 |
| S observed | 5.8 | 5.8 | 4.9 | 2.9 | 0.7 | 0.3 | 0.2 | 0.1 | 0.3 | 0.7 | 1.5 | 3.3 |

(The tracking fix's month table was not kept.)

## Wind against pressure: NOT MET (question 133)

The owner's test (ruling 3 of 2026-12-18): each storm's pair (wind, lowest pressure) inside the scatter of a published
wind–pressure relation, and no drawn pressure below Earth's record. The check stays in `storm_stats.py compare` as a
record that reports.

- **Knaff & Zehr eq. 7** at each storm's lowest drawn pressure, with the model's own environmental pressure (their
  800–1000 km annulus) and the storm's translation, for sizes S from 0.18 to 0.83 (their Small and Large composites'
  means, Table 1) widened by twice their RMSE (2 × 5.8 hPa): **15 of 92 inside**. Drawn minus eq. 7 at S = 0.49:
  −84 / −38 / −14 hPa (10th / 50th / 90th percentile). Lowest: 803 hPa at 76 m/s, 10°N (eq. 7: 912 hPa); 815 hPa at
  74 m/s (913); 821 hPa at 71 m/s (909).
- **Earth's record** (870 hPa, Typhoon Tip 1979): 20 of 92 storms below it.
- **The radius of largest wind** is 2–4 times smaller than Knaff & Zehr's eq. 6 at the same wind and latitude: 34 km
  against 56 km at 18–33 m/s, 20 against 51 km at 33–50 m/s, 13 against 46 km at 50–90 m/s.
- **Where it comes from.** The pressure follows from the drawn wind by gradient-wind balance, starting from the model's
  pressure at r0, and does not count the model's own low twice. Density (psl / Rd tas, about 1.15 kg m⁻³), units, the
  Coriolis term (about 1 hPa of the deficit) and the starting pressure were checked; the profile reproduces CLE15's
  Fig. 2 (test `cle15_figure_2`, at an assumed f = 5 × 10⁻⁵ s⁻¹). Two errors were found and fixed: the size target
  (r0 423 km, which made r12 89 km and a 77 m/s storm's rm 4 km) and the missing eye of CLE15 (p. 3657). The r12 is
  measured on the drawn surface wind (the model's own and the storm's addition, faded with it), so the factor is 0.69. What
  remains is the profile's core: with the outer size fixed, CLE15's merge gives a radius of largest wind far smaller
  than observed, and the cyclostrophic deficit grows as the core shrinks. CLE15 report this bias themselves (p. 3658:
  "a negative bias in V, which is equivalently a negative bias in r").
- **Step 2: with the radius of largest wind of Chavas & Knaff (2022), still NOT MET** (owner: option a, question 133
  stays open). Their eqs. 2–4 and 7 (arXiv preprint 2106.11809v1, June 2021; the published constants,
  doi:10.1175/WAF-D-21-0103.1, could not be checked; fitted on North Atlantic storms; latitude only through f) give the
  radius at 1161 of the 1164 drawn points with vm ≥ 20 m/s, and the drawn profile is CLE15's from (vm, rm). Knaff &
  Zehr eq. 7: **28 of 83 inside**; drawn minus eq. 7 −73 / −26 / −9 hPa; lowest 790 hPa at 78 m/s, 10°N (eq. 7:
  907); 812 hPa at 74 m/s (911); 823 hPa at 70 m/s (913); **13 of 83 below 870 hPa**. Radius of largest wind 39 /
  22 / 13 km at 18–33 / 33–50 / 50–90 m/s (eq. 6: 57 / 52 / 46 km). Chavas & Knaff's radius equals CLE15's own:
  both follow from the radius of the 17.5 m/s wind, which is small (median 113 km at 50–90 m/s; their sample's median
  141 km south of 15°N to 278 km north of 40°N, all intensities). The fewer deep storms come from the slower
  strengthening (below), not from the radius. Why the ring of strong wind is narrow is question 150.

## The gate year (question 56, `out/q56/gate_view`; a record, no rule changed on it)

The gate Earth (x81, both shortwave keys, TSIS-1 Sun, prescribed sea temperatures), year 7 after the gate run, T42,
hourly weather; read through a link, nothing written into the run. Drawn with the code of step 2 (main at #119), the
code of the "step 2" column. Two things differ from that column at once, and one year cannot separate them: the
model (the gate Earth, not the earlier `t42_explorer` Earth) and the stream (hourly with the thickness, so Hart's test
is on; 6-hourly without it there).
- **Hart's test acts.** Of 73 drawn tracks, 40 end their drawn life fading by Hart's B (the 24 h mean at or above
  8 m, where the fade starts; 10 m is Hart's threshold). Of 4125 drawn points, 3529 have B below 8 m, 503 between 8
  and 10 m, 93 at 10 m or more.
- **Poleward:** 34 of 4125 drawn points (0.8 %) lie poleward of 45°, all of one storm: track 325, a February low
  south of Iceland (genesis 56.9°N 17.1°W, drawn 23 h at 55–63°N, 23 m/s, 936 hPa; one of the 6 North Atlantic
  storms). Its B (24 h mean) has a median of −0.9 m and climbs to 8.5, 9.1 and 9.7 m in its last drawn hours: it fades
  as it turns nearly frontal. Step 2 had 64 of 1472 (4.3 %, 6-hourly points) in 8 storms. Poleward of 35°: 66 points
  against 101. The step-2 tracks at 45–57°S and in the North Pacific at 50–60°N are gone; the one in the North
  Atlantic at 55–63°N is this low (`gate_year/storms_tracks.png`).
- **Fewer and shorter storms:** 62 (34 reaching 64 kt) against 83 (44); observed 88.8 (47.9). The drawn lifetime
  median is 36 h (step 2: 60 h; observed 102 h); the whole tracks are longer (median 355 h against 216 h). The South
  Indian has 2 (observed range 10–23), the southern hemisphere 16 (17–36).
- **Genesis further from the equator:** |genesis latitude| 10 / 18 / 29° (step 2: 10 / 16 / 24°; observed 10 / 15 /
  24°); 2 storms start within 5° of the equator (observed 0.7 %).
- **Wind and pressure (question 133, still NOT MET):** 19 of 62 inside the Knaff & Zehr band (step 2: 28 of 83);
  drawn minus eq. 7 −66 / −24 / −10 hPa (step 2: −73 / −26 / −9); 6 storms below 870 hPa, the lowest 809 hPa at
  74 m/s, 18° (step 2: 13, 790 hPa).
- **Sizes:** r12 median 211 km (Chavas & Emanuel 2010: 197 km; step 2: 199); radius of largest wind 43 / 24 / 13 km at
  18–33 / 33–50 / 50–90 m/s (Knaff & Zehr eq. 6: 55 / 56 / 46 km).
- **Figures:** `docs/figures/storms/gate_year/` (the same four as for step 2, which stay in `docs/figures/storms/`).
  Tracks: short, and but for track 325 (above) in the tropical belts; none recurves into middle latitudes, where
  IBTrACS's tracks of 2020 run to 40–50°N (those include the extratropical stage, which Hart's test now leaves
  undrawn). Distributions: the drawn
  lifetime piles up below a day; the pressures spread 800–990 hPa against the observed 900–1010 hPa.
  Basins: the North Atlantic (6) and the South Indian (2) below their lowest observed years (7, 10); the North Indian
  (8) and the South Pacific (12) inside; the South Atlantic 2 (observed 0.1 a year). Season: the northern one peaks
  in September–October and runs on into December (5 storms; observed 1.9); the North Indian forms in July–December,
  not in its pre-monsoon May peak; the South Indian has one storm in January and one in March, none in December or
  February (its observed peak is December–March).

### Correction of the gate year (2026-12-22)

Drawn points **4123 → 4125**; with Hart's B below 8 m **3528 → 3529**, between 8 and 10 m **502 → 503**. Nothing else
in this record changed: `storms.csv` is byte for byte the same (62 storms), as are the wind–pressure numbers.
- **Cause:** question 197 (commit 6c68dc4, PR #134). The mask of Hart's thickness estimates the surface pressure with
  the model's own lapse rate instead of 6.5 K/km, the one height rule of the model. B changes at 11 095 of 281 348 track
  points; two points of track 2250 (24°N 39°E, September, 10 m/s, weight 0.02) fall from B 10.1 to 9.8 m, below the
  10 m threshold, and are drawn.
- **Check:** a binary from before that commit, run on the same year today, gives the published listing byte for byte
  (sha256 e8fdbbc0…), so neither the run nor the tracker changed. Both years use today's code (coordinator, 2026-12-22).

## The coupled year (question 56, `out/q56/coupled/view`; a record, no rule changed on it)

**Every number here: surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K still to come.**

The coupled Earth (its own sea temperatures, year 100–101, from the restart of segment c5), T42, hourly weather with
`thk900_600`; same binary, tracker, constants and size factor as the gate year. **The differences from the gate year are
not attributed to coupling alone:** one year each, with other sea temperatures and other weather. In IBTrACS the number
of storms varies from year to year by 9.0 (SD, 1991–2020; range 71–104).
- **Number:** 67 storms (gate year 62; observed 88.8), 34 reaching 64 kt (34; 47.9). Both are below the lowest
  observed year (71 and 38), as in the gate year.
- **The hemispheres are reversed:** 21 northern and 46 southern storms (gate year 46 and 16; observed ranges 46–77 and
  17–36). West Pacific 7 (observed 14–34), North Atlantic 3 (7–30), East Pacific 8 (8–27); South Indian 22 (10–23),
  South Pacific 20 (4–20), South Atlantic 4 (0–1), 3 storms in the south-east Pacific (none observed).
  The southern season peaks in March–April (11 and 14 storms), not January–February. The calendar was checked: the
  months of absorbed sunlight are the same in both years.
- **Sea temperature beside it:** 20–5°S 27.4–29.8 °C through the year (observed 24.6–27.8); 5–20°N 27.2–29.6 (26.2–28.3);
  55–65°S 8.1–14.1 °C (observed 0.2–2.9), the coupled model's ice-free, too warm Southern Ocean, a known limitation
  (P6b). Monthly-mean shear 250–850 hPa in the genesis regions' peak months: North Atlantic 14.9 m/s (observed 7.9), East
  Pacific 15.3 (5.2), South Indian 6.2 (7.4), South Pacific 5.5 (6.6). These go the same way as the counts; one year
  does not show that they cause them.
- **Poleward:** 375 of 4974 drawn points (7.5 %) lie poleward of 45° (gate year 34 of 4125), on 13 tracks. Eight storms
  form at 53–66°S in April–July (21.6–35.8 m/s), over that warm water: Hart's test does not stop them.
  This also sets the 90th percentile of the genesis latitude (54°) and the 10th of the outer radius (272 km).
- **Hart's test:** 41 of 94 drawn tracks end their drawn life with B at or above 8 m (gate year 40 of 73); B below 8 m at
  4591 points, 8–10 m at 364, 10 m or more at 19.
- **Wind and pressure (question 133, still NOT MET):** 23 of 67 inside the Knaff & Zehr band (gate year 19 of 62);
  drawn minus eq. 7 −75 / −22 / −7 hPa (−66 / −24 / −10); 6 storms below 870 hPa (6), the lowest 773 hPa at 82 m/s, 11°S
  (eq. 7: 911), the lowest drawn pressure anywhere in this record.
- **Sizes:** r12 median 210 km (211); radius of largest wind 40 / 24 / 14 km at 18–33 / 33–50 / 50–90 m/s (43 / 24 / 13;
  eq. 6: 57 / 52 / 49 km).

## Where the pressure error is largest (question 133's last diagnostic round, 2026-12-22)

**Read this first: part of every correlation below is built in.** The drawn pressure is computed from the drawn wind and
the radius of largest wind by gradient-wind balance, and Knaff & Zehr's eq. 7 itself contains the wind, the latitude and
a size (held at S 0.49, their sample's mean). The table says **where the error is largest, not what causes it.**

`tools/storm_stats.py errors`: drawn pressure minus eq. 7 at every drawn point (62 and 67 storms; 73 and 94 tracks).
Spearman's rank correlations. "Storms" is one value per storm, at its lowest drawn pressure or the median over its drawn
points; the range is 2.5–97.5 % when whole tracks are drawn again, because the points of one storm are not independent.
The code was fixed on the gate year before the coupled year was run. Coupled year (†): surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K still to come.

| error against | year | points | range | storms, lowest pressure | storms, medians |
|---|---|---|---|---|---|
| largest wind | gate | **−0.81** (n 4125) | −0.87 to −0.73 | **−0.94** (n 62) | −0.82 |
| | coupled (†) | **−0.77** (n 4974) | −0.85 to −0.65 | **−0.88** (n 67) | −0.69 |
| radius of largest wind / eq. 6 | gate | +0.61 (n 4125) | +0.48 to +0.70 | +0.84 (n 62) | +0.66 |
| | coupled (†) | +0.43 (n 4974) | +0.20 to +0.59 | +0.35 (n 67) | +0.30 |
| latitude, either hemisphere | gate | +0.22 (n 4125) | +0.05 to +0.36 | +0.33 (n 62) | +0.47 |
| | coupled (†) | +0.36 (n 4974) | +0.20 to +0.53 | +0.55 (n 67) | +0.63 |
| r12 | gate | −0.13 (n 3319) | −0.30 to −0.01 | −0.05 (n 62) | −0.25 |
| | coupled (†) | −0.26 (n 3949) | −0.46 to −0.07 | −0.42 (n 67) | −0.33 |

**With the wind held fixed** (a partial rank correlation: what is linear in the rank of the wind is taken out of the
ranks of both the error and the quantity; not a comparison inside narrow classes of wind):

| error against | gate, points | gate, storms | coupled (†), points | coupled (†), storms |
|---|---|---|---|---|
| radius of largest wind / eq. 6 | +0.27 (+0.03 to +0.45) | +0.17 | −0.03 (−0.35 to +0.25) | −0.46 |
| latitude | +0.27 (+0.16 to +0.36) | +0.36 | +0.45 (+0.29 to +0.59) | +0.56 |
| r12 | +0.18 (+0.01 to +0.31) | +0.37 | −0.05 (−0.31 to +0.19) | −0.29 |

| drawn wind [m/s] | error, median [hPa], gate / coupled (†) | r12, median [km] | radius of largest wind / eq. 6, median |
|---|---|---|---|
| below 17.5 | −9 / −8 | 205 / 204 | 1.45 / 1.74 |
| 17.5–33 | −13 / −12 | 193 / 182 | 0.79 / 0.75 |
| 33–50 | −30 / −31 | 244 / 235 | 0.45 / 0.47 |
| 50–90 | −66 / −62 | 222 / 250 | 0.28 / 0.31 |

- **The error is largest at the strongest winds**, in both years and at points and storms alike.
- **Does the order repeat?** At points, yes: wind, radius of largest wind over eq. 6, latitude, r12 in both years. At
  storms, no: the wind stays first, but in the coupled year latitude and r12 come before the radius ratio.
- **With the wind held fixed only latitude repeats.** The two size relations are weakly positive in the gate year and
  zero (points) or negative (storms) in the coupled year.
- **The storms poleward of 45° make that difference** (looked at after the result, so a remark and not a test): they
  have a small error (median −0.4 hPa) and a small radius ratio (median 0.14), at latitudes far from Knaff & Zehr's sample (mean 23.7°N, SD 6.4°). With
  the points poleward of 45° left out, the coupled year gives −0.81 / +0.70 / +0.22 / −0.11 at points and −0.93 / +0.82 /
  +0.42 / −0.22 at 59 storms (order of the first table), and with the wind fixed +0.35 / +0.29 / +0.24 at points and
  +0.20 / +0.35 / +0.11 at storms (order of the second), near the gate year's.
- **Question 150's explanation** (one size factor gives every storm about the same outer size, so a strong storm gets too
  small a core): **not decided.** Its premise shows in both years: r12 hardly grows with the wind (rank correlation
  +0.24 / +0.28) while the radius of largest wind falls to 0.3 of eq. 6 in the strongest class, where the error is
  largest. But the pressure is computed from that radius and wind, so this cannot be independent support, and
  at a fixed wind the size relations do not repeat over all points.
- **Second route:** the storm counts, the storms inside the band and the correlations at points and at the lowest pressures,
  plain and with the wind fixed, were recomputed by a separate script (own reading, geometry, ranks and residuals):
  identical to the digits given. The ranges and the storm medians were not recomputed.
- **Figure** `docs/figures/storms/pressure_error.png` (gate year above, coupled year below; grey: drawn points, blue: storms
  at their lowest pressure). Against the wind, a narrow band bends from −10 hPa at 20 m/s to −120 hPa at 74 m/s and
  −138 hPa at 82 m/s (coupled); few points lie above zero (16 in the gate year, 179 in the coupled year, 177 of these
  poleward of 45°). Against the radius ratio, every error beyond −30 hPa sits below a ratio of 0.8, nearly all below 0.6, and the error is flat, near −10 hPa, above 1. Against r12 no trend, only a wedge around
  100–300 km and a few storms at 400–850 km. Against latitude, the deep errors lie at 5–30°; the coupled year adds
  a cluster at 53–68° with errors near zero, some positive.
- **Closed as a round:** question 133 stays NOT MET. No further diagnostic is planned until there is a source for a
  size that depends on intensity. **An option for later, nothing preferred or built:** replace the single size factor by
  such a relation. Papers to read first (abstracts only so far, through Crossref): Chavas & Knaff 2022,
  doi:10.1175/WAF-D-21-0103.1 (also question 151); Chavas, Lin, Dong & Lin 2016, doi:10.1175/JCLI-D-15-0731.1; Chavas &
  Lin 2016, doi:10.1175/JAS-D-15-0185.1.

## The published constants of Chavas & Knaff (question 151, 2026-12-22)

**What changed** (coordinator's ruling): eq. 7 of Chavas & Knaff (2022, *Wea. Forecasting* 37, p. 570) as published, b 0.699,
β_V −0.00618, β_VfR −0.00210, in place of the preprint's 0.608, −0.00767, −0.00183; and the size factor derived again by the same
procedure, on the same year (`out/p9/t42_explorer`) and target (median r12 197 km): **0.69 → 0.62** (195.8 km; with 0.69 the new
constants give 229.0 km; `docs/tuning.md`). Nothing else changed, and nothing was fitted to a pressure or a count.
**Question 133 stays NOT MET.**

The old column is the published record; today's code with the old numbers gives its listing byte for byte (all
three years). Coupled year (†): surface still warming +0.16 K/decade at c5; estimated 0.2–0.3 K still to come.

| | explorer year, old → new | gate year, old → new | coupled year (†), old → new |
|---|---|---|---|
| storms (≥ 34 kt); reaching 64 kt | 83; 44 → the same | 62; 34 → the same | 67; 34 → the same |
| drawn points | 1472 → 1472 | 4125 → 4125 | 4974 → 4974 |
| strongest wind, 10/50/90 % [m/s] | 21 / 37 / 64 → the same | 20 / 34 / 60 → the same | 20 / 33 / 59 → the same |
| r12, median [km] (observed 197) | 199 → 196 | 211 → 204 | 210 → 201 |
| lowest pressure, 10/50/90 % [hPa] | 856 / 938 / 983 → the same | 873 / 953 / 982 → the same | 873 / 946 / 985 → 874 / 947 / 985 |
| lowest of all [hPa] | 790.0 → 789.7 | 809.0 → 808.7 | 773.1 → 772.7 |
| storms below 870 hPa | 13 → 13 | 6 → 6 | 6 → 6 |
| **inside the Knaff & Zehr band** | 28 → **26** of 83 | 19 → **19** of 62 | 23 → **23** of 67 |
| drawn minus eq. 7, 10/50/90 % [hPa] | −73 / −26 / −9 → the same | −66 / −24 / −10 → the same | −75 / −22 / −7 → −75 / −22 / −6 |
| outer radius at the strongest wind, 10/50/90 % [km] | 531 / 750 / 810 → 551 / 764 / 823 | 598 / 760 / 831 → 551 / 764 / 838 | 272 / 744 / 827 → 272 / 747 / 833 |

**By intensity** (drawn points, medians [km], old → new; eq. 6 is Knaff & Zehr's radius at the same wind and latitude):

| drawn wind | year | radius of largest wind | eq. 6 | r12 | r17.5 that sets the radius | r17.5 as drawn |
|---|---|---|---|---|---|---|
| 17.5–33 m/s | explorer | 39 → 39 | 57 | 177 → 169 | 105 → 90 | – |
| | gate | 43 → 42 | 55 | 193 → 187 | 116 → 100 | 120 → 118 |
| | coupled (†) | 40 → 39 | 57 | 182 → 174 | 112 → 96 | 114 → 110 |
| 33–50 m/s | explorer | 22 → 23 | 52 | 216 → 222 | 108 → 94 | – |
| | gate | 24 → 24 | 56 | 244 → 245 | 122 → 104 | 139 → 140 |
| | coupled (†) | 24 → 24 | 52 | 235 → 237 | 117 → 101 | 134 → 136 |
| 50–90 m/s | explorer | 13 → 14 | 46 | 213 → 224 | 114 → 98 | – |
| | gate | 13 → 13 | 46 | 222 → 232 | 117 → 100 | 124 → 130 |
| | coupled (†) | 14 → 15 | 49 | 250 → 255 | 123 → 106 | 132 → 138 |

"r17.5 that sets the radius" is the first profile's (from the outer size), the input of Chavas & Knaff's formula. "As drawn" is that of the
final profile, made from the wind and the radius of largest wind; read once with a temporary build (not committed), so the listing does not hold it. Observed for
comparison: median 146 km (Chavas & Knaff 2022, Fig. 4, p. 569, North Atlantic, all winds from 20 m/s, median wind 33 m/s).

**The errors table** (`storm_stats.py errors`; rank correlation of drawn pressure minus eq. 7, old → new):

| error against | year | points | storms, lowest pressure | points, wind held fixed | storms, wind held fixed |
|---|---|---|---|---|---|
| largest wind | gate | −0.81 → −0.81 | −0.94 → −0.94 | | |
| | coupled (†) | −0.77 → −0.77 | −0.88 → −0.88 | | |
| radius of largest wind / eq. 6 | gate | +0.61 → +0.60 | +0.84 → +0.83 | +0.27 → +0.26 | +0.17 → +0.15 |
| | coupled (†) | +0.43 → +0.41 | +0.35 → +0.36 | −0.03 → −0.04 | −0.46 → −0.45 |
| latitude | gate | +0.22 → +0.22 | +0.33 → +0.34 | +0.27 → +0.28 | +0.36 → +0.37 |
| | coupled (†) | +0.36 → +0.36 | +0.55 → +0.55 | +0.45 → +0.46 | +0.56 → +0.56 |
| r12 | gate | −0.13 → −0.25 | −0.05 → −0.17 | +0.18 → +0.21 | +0.37 → +0.37 |
| | coupled (†) | −0.26 → −0.38 | −0.42 → −0.47 | −0.05 → −0.02 | −0.29 → −0.23 |

| drawn wind [m/s] | error, median [hPa], gate, old → new | coupled (†), old → new | radius / eq. 6, gate | coupled (†) |
|---|---|---|---|---|
| below 17.5 | −9 → −9 | −8 → −8 | 1.45 → 1.22 | 1.74 → 1.47 |
| 17.5–33 | −13 → −13 | −12 → −12 | 0.79 → 0.77 | 0.75 → 0.75 |
| 33–50 | −30 → −30 | −31 → −31 | 0.45 → 0.45 | 0.47 → 0.47 |
| 50–90 | −66 → −66 | −62 → −62 | 0.28 → 0.30 | 0.31 → 0.32 |

- **Almost nothing changes, and the reason is the target.** The published formula gives a larger radius of largest wind from the same r17.5. With the
  median r12 held at 197 km the factor must fall, so the r17.5 that sets the radius falls by about 14 %, and the two cancel. The r17.5 as drawn hardly moves. The storm lists are equal but for pressure
  and outer radius.
- **r12 grows more clearly with the wind** than before (rank correlation at points +0.24 → +0.39 in the gate year, +0.28 → +0.43 in the coupled year).
- **Figure** `docs/figures/storms/ck22_published/pressure_error.png` (gate year above, coupled year below): as the figure of the last
  round. Against the wind, a narrow band bends from about −10 hPa at 20 m/s to −122 hPa at 74 m/s and −138 hPa at 82 m/s; against the radius ratio all errors beyond −30 hPa lie
  below about 0.8; against r12 no trend but a wedge around 100–350 km, with a few storms at 400–850 km; against latitude the deep errors lie at 5–30°, and the
  coupled year has its cluster near zero at 50–68°.
- **Output:** `out/storm_stats_ck22_published/` (not committed).

## Hart's frontal test and the Japan lows

- **Rule:** Hart (2003, MWR 131, 585, eq. 2): B = h (mean 900–600 hPa thickness right of the motion − left of it),
  semicircles of 500 km, frontal from B = 10 m, with Hart's 24 h running mean. Applied only where the run saves the
  900–600 hPa thickness hourly (`thk900_600`, or `phi600` and `phi900`); off in `t42_explorer`, and the legend says so;
  on in the gate year (see above). Where 900 hPa
  lies below the lowest model level (σ_L p_s < 900 hPa + 5 hPa, p_s estimated from the hourly sea-level pressure and
  the orography) the saved value is the lowest level's and the thickness is left out.
- **The 850 hPa stand-in, a diagnostic only** (the 850 hPa temperature for the layer, 11.9 m of thickness per K;
  `storm_stats.py asym850`), on Opus 1's test month, median of the 24 h mean of B:

  | track | what | B850 [m] | 24 h mean ≥ 10 m |
  |---|---|---|---|
  | 74 (first version) | winter low, 41°N 149–160°E, January | 126 | 100 % |
  | 352 (first version) | winter low, 41°N 138°E | 56 | 100 % |
  | 35 (tracking fix) | the same low followed to 57°N | 132 | 100 % |
  | 105 | southern storm moving poleward, 19–35°S | 17 | 92 % |
  | 383 | **tropical storm, 60 m/s, Coral Sea 13–19°S** | **16** | **96 %** |
  | 259 | tropical storm, 12°S | 3 | 0 % |

  It would undraw a real tropical storm (383), so it is not a rule.
- **The Japan lows** pass the warm-core test (+1.6–1.8 K and +0.9 K at 250 hPa): drawn for 12 and 1 hours in the
  first version, for 43 hours up to 57°N with the tracking fix, and for 3 hours at 41°N in this state. Bengtsson et
  al.'s (2007) test of vorticity falling with height would not exclude them (track 74: 6.8 × 10⁻⁵ s⁻¹ against their
  6 × 10⁻⁵ at T63). **A recorded limitation** until a run saves the thickness.

## Strength (question 134, option b)

The drawn largest wind moves towards its target (0.85 × the ventilated potential intensity over sea, 0 over land or
ice) at Emanuel's (2000, MWR 128, 1139) observed average rates: up at 12 m/s per day and down at 8 m/s per day over
sea (p. 1144), down at 20 m/s per day over land or ice (storms limited by landfall, p. 1148). The rates are observed on
Earth's oceans (North Atlantic best tracks from 1958, western North Pacific from 1970) and **an assumption on other
planets**; a theory or simulations of the intensification rate, giving its dependence on the potential intensity, the
Coriolis parameter and the boundary layer and tested on Earth's rate, would settle it. The strength statistics stay a
record. Earth year (warm core → step 2): lifetime maximum / PI 0.38 / 0.50 / 0.69 / 0.78 / 0.81 → 0.27 / 0.38 /
0.59 / 0.78 / 0.82 (10 / 25 / 50 / 75 / 90th percentile), none above 0.9 in either; storms reaching 33 m/s 78 % →
53 % (IBTrACS 54 %; Emanuel's sample about 40 %).

## Warm-core gaps (the flicker)

A storm that fails the warm-core test for at most 18 h between two outputs that pass it is drawn across the gap, its
weight interpolated in time, as TempestExtremes bridges up to two missed 6-hourly steps in a track (Ullrich & Zarzycki
2017, section 3.1, `--maxgap 2`). A storm tropical again only after a longer gap is not drawn again: the gap is
measured on the point that ends it too. Earth year: 35 drawn points in 17 tracks are bridged; 21 of 83 storm tracks
end their drawn life before the track ends; 390 of 1472 drawn points are partly faded. Track 1955 (below) is no
longer drawn after day 2495.0.

## Figures (step 2; `storm_life.jpg` of the warm-core state)

- `docs/figures/storms/storms_tracks.png`: model tracks and genesis points (blue) above IBTrACS (orange: genesis
  points 1991–2020, and the tracks of 2020).
  - The model's genesis lies in the observed belts; none within 5° of the equator or in the south-east Pacific.
  - The tracks are longer than in the first version, but most still run a few hundred to a thousand kilometres and
    few recurve; the observed ones run thousands of kilometres.
  - Short drawn stretches remain at 50–60°N in the North Atlantic and North Pacific and at 45–57°S: lows still
    warm-cored there (64 drawn points poleward of 45°; warm core 48).
- `storms_basins.png`: storms per basin; whiskers show the observed year-to-year range. The South Pacific (20) is at
  its highest observed year (20); the North Indian (8) inside; the South Indian (8) below its lowest (10); the North
  Atlantic (7) at its lowest; the others inside.
- `storms_season.png`: genesis month per hemisphere and basin. The northern season peaks in September–October, not
  August–September; the North Indian peaks in July–September (the monsoon months); the southern season roughly
  follows the observed one, with storms also in May–July.
- `storms_distributions.png`:
  - Genesis latitude and latitude of strongest wind overlap the observed ones.
  - Lifetime: a peak at under a day (about a third of the storms), then a tail like the observed one.
  - Strongest wind: two peaks, near 25 and 55–60 m/s; 44 reach 64 kt (observed 38–60).
  - Pressure: spread from about 790 to 990 hPa, deeper than observed (question 133).
  - Outer radius: the model's r0 at about 750 km (now following from vm and rm); the observed ROCI (another radius)
    at 200–450 km.

- `storm_life.jpg`: one storm's whole life in the viewer (track 1955, West Pacific, October; winds map at the
  surface, Drawn detail with storms on; the last panel the rainfall map; taken with the factor 0.68, before it became
  0.69: outer radii 1.5 % smaller).
  - Day 2490.2 (30 m/s): a small invented spiral east of the Philippines, "invented" under its orange L.
  - Day 2495.0 (the last full point, 51 m/s): a ring of packed isobars east of Luzon.
  - Day 2495.2: gone. Its warm core fell from +0.62 to −0.45 K in one 6-hourly step, so the weight went from 1 to 0
    between two saved hours (playback blends the two over the 6 h). Only the model's broad 975 hPa low is left.
  - Day 2496.2: drawn again for one saved hour (warm core 0.38 K, weight 0.85) at 23°N 132°E, then gone for good. On
    6-hourly output this reads as a flicker. **Since step 2 it is not drawn again** (the warm core came back 24 h
    after it was lost, beyond the gap).
  - Rain at the peak: the storm's invented spiral of rain sits inside the model's wide rain area.
  - The L's numbers (978, 958, 951 hPa) are the lowest values of the 0.5° pressure image the isobars are drawn from.
    They are not the storms' central pressures (963, 895, 904 hPa): a radius of largest wind of 12–18 km is not
    resolved at 0.5°.

## What matches, what does not, and where it comes from

**Matches** (inside the observed year-to-year range): the global count; the hemispheric split; the genesis
latitudes, including none near the equator; the empty south-east Pacific; the median radius of 12 m/s winds (by
calibration, once); the North Atlantic, East and West Pacific counts; since step 2, the number reaching 64 kt and the
share reaching 33 m/s.

**Does not match, with the source of each.**

1. **Pressure: question 133**, above.
2. **Strength** (median strongest wind 37 m/s against 33): built as question 134 (b), above. Lifetime maximum / PI
   still has none above 0.9, where Emanuel (2000) finds hurricanes spread evenly up to about 0.9; long-lived storms
   still hold at their target. A record.
3. **Lifetime** (drawn median 60 h, observed 102 h): many storms still live under a day (10th percentile 6 h): the
   drawn part fades with the warm core, which the model's vortices lose and regain.
4. **The North Indian** (8, in June–November): the VI threshold as published, applied to the model's monsoon
   depressions (the moist monsoon mid-levels keep χm small; the model's shear there is right, 25.2 against 24.2 m/s).
   A recorded limitation.
5. **The seasonal lag** in the West Pacific and the North Atlantic, and the late North Atlantic storms: from the
   model's weather (too few model vortices in the observed peak months; the sea temperature in the genesis regions
   matches OISST within 0.2 °C). A recorded limitation.
6. **Storms at odd places** (in the first version 57°S 51°W, 57°N 3°W, 43°N 11°W and the Red Sea; now the
   high-latitude stretches above): warm-cored lows over cold sea with potential intensity at the polar-low level; no
   latitude rule (ruling 3 of question 114). A recorded limitation; Hart's test would act on the frontal ones.
7. **The South Pacific** (20, at the highest observed year): from the model's vortices and ventilation (VI passes at 60 %
   of the points there); not investigated further in one year.

## What one year cannot tell

- One model year is one draw. Its count, basins and seasons can only be placed within the observed spread.
- The wind distribution compares a 1-minute observed wind with an unaveraged drawn wind. A 10-minute convention would
  lower the observed winds by about 7–12 % (from memory; not checked).
- ROCI is not r0, and it is not best-tracked.
- The run is an earlier Earth (`t42_explorer`). The final Earth run may differ in its vortices and shear; it will
  also save the thickness, which switches Hart's test on.

## Questions for the owner

116 and 117 are closed (rulings of 2026-12-18; `docs/progress.md`). 134 (strength) is ruled and built. 133 (wind
against pressure) stays open, NOT MET with Chavas & Knaff's radius; its last diagnostic round is recorded above, and no
further one is planned without a source. 150 (why the ring of strong wind is narrow) and 151 (which constants) wait for
the papers named there.
