# Tools

Python tools for runs under `out/`. Run them with `.venv/bin/python -I tools/<tool>.py`. The
radiation tools need the RRTMG environment, `.rrtmg/bin/python -I`. The one-off diagnostics of the P4
and P5 searches are in [archive/](archive/README.md).

| Tool | What it computes | Used by |
|---|---|---|
| `scorecard.py` | gate scorecards (aquaplanet, earth_energy, earth_amip suites; storm index G) | every gate; P1, P4, P5 rows; `scripts/regress` |
| `koppen.py` | Köppen–Geiger classes from a monthly climatology | `scorecard.py` (Köppen row), `downscale.py`, `export_layers.py` |
| `earth_maps.py` | model-vs-reference maps of an Earth AMIP run | P2 row 7 and P5 record figures |
| `equilibrium.py` | §9.5.2 equilibrium test (10-year T_s trend, net TOA vs closure residual) | P2 row 5, P3 row 4, P4 row 4, every slab run |
| `tilt_budget.py` | heat budget by latitude and month of saved aquaplanet runs: transport, storage, greenhouse, offline clear sky; `--self-test` | P7 question 168 (a) |
| `tilt_compare.py` | pole, equator, season and band differences from the table of `tilt_budget.py`, a tilt between two runs interpolated | item 7, investigation week, section P |
| `tilt_lw.py` | clear-sky longwave of two forms against line by line on saved columns of the 54° planet | item 7, investigation week, section Q |
| `join_climatology.py` | joins the online climatologies, diagnostics and stations of a run continued in segments (sums added); test `test_join_climatology.py` (two halves of one run reproduce its climatology) | P6b T42 years 40–50 (ruling 3 of 2026-12-15) |
| `p2_slab_rows.py` | G, EF over ice-free ocean, perennial ice vs T_f on a slab run | P2 row 5 |
| `p2_bistab.py` | both branches of the bistability pair hold | P2 row 6 |
| `p2_sweep_table.py` | instellation sweep table (T_s, ice, ice edges, trends) | P2 row 6 sweep (record) |
| `energy_diag.py` | net TOA minus CERES EBAF split into insolation, clear-sky SW, SW CRE, clear-sky OLR, LW CRE (global, bands, ocean/land), closure against `cum_toa_net`, ocean surface net | owner decision 2026-12-05 step 3a |
| `codron_oht.py` | implied ocean heat transport (total, Ekman, diffusive), equatorial SST minimum, ocean conservation residual, rows against Codron (2012) Fig. 4 | P6a rows |
| `radiation_attrib.py` | clear-sky OLR, LW↓ and reflected SW of the model scheme against RRTMG (with and without ozone) on a run's own columns; the model state against NCEP (T, q); zonal figure | owner decision 2026-12-06 steps 1a, 1b |
| `trade_stress.py` | trade-wind stress estimated as f ∫v dp/g in the boundary layer, run against NCEP (and NCEP uflx) | owner decision 2026-12-06 step 1c |
| `p2_sweep_fig.py` | instellation sweep figure | P2 row 6 sweep (record) |
| `p5_rows.py` | the P5 rows of several runs as a table | P5 gate |
| `p5_shape.py` | the shape row of P4 criterion 3 per model year | P4 criterion 3 at the P5 gate |
| `p5_score.py` | score table of gate candidates (P5 rows, E-metrics) | P5 gate report |
| `cre_bands.py` | cloud radiative effect by latitude band vs CERES EBAF | P4 criterion 2; `p5_shape.py`, `p5_score.py` |
| `q13_cap_report.py` | report tables of cloud runs (CRE, cover, water path) | `p5_shape.py`, `p5_score.py` |
| `q13_step1.py`, `q13_v4.py` | cloud-profile and threshold helpers of question 13 | `p5_shape.py`, `q13_cap_report.py` |
| `bl_humidity.py` | near-surface RH, evaporation, precipitation by region | `q13_*` helpers (question 13 record) |
| `cloud_split.py` | low / middle / high cloud vs CALIPSO-GOCCP | `q13_*` helpers (question 13 record) |
| `hadley_ref.py` | Hadley-cell reference from NCEP/NCAR | `bl_humidity.py` |
| `water_path.py` | liquid and ice water paths vs ESA Cloud_cci | `q13_*` helpers, `p5_score.py` |
| `inversion_check.py` | trade-inversion resolution at L26 (Slingo 1987 low cloud) | cited by the cloud code; `lts_check.py` |
| `lts_check.py` | offline check of the LTS stratus law | cited by the cloud code (run without `-I`: it imports `inversion_check`) |
| `calibrate_radiation.py` | semi-gray knob fit against RRTMG | P3 row 2 |
| `redstar_sw.py` | offline red-star shortwave: semi-gray vs RRTMG_SW with a blackbody imposed per band, Yang et al. (2016) columns and a run's own day side | question 39 |
| `rce_rrtmg.py` | RRTMG single-column RCE on L26 | P3 row 3 |
| `rce_strat.py` | stratospheric 2×CO₂ cooling in single-column RCE | P3 record |
| `co2_forcing.py` | clear-sky 2×CO₂ forcing on saved states vs RRTMG | question 11 (closed), P4 record |
| `state_columns.py` | RRTMG columns of saved states for the radiation fit | `calibrate_radiation.py --state-cols` |
| `scm_plot.py` | single-column run plots | P1 rows 1–3, P2 row 1 |
| `zonal_mean.py` | zonal-mean cross sections; Held–Suarez metrics | M5; `scripts/regress`; P5 record |
| `tidally_locked.py` | tidally locked maps and the M5 metrics | M5; `scripts/night_runs` |
| `moist_stats.py` | zonal P and E, water budget | `scripts/night_runs`; P1 record |
| `station_stats.py` | station series and distributions | P5 record (ten cities); `scripts/night_runs` |
| `plot_field.py` | map, polar or zonal plot of an output field | `scripts/night_runs` |
| `point_rain.py` | point-scale rain statistics (stochastic downscaling, uncalibrated) | `scripts/night_runs` (P8 groundwork) |
| `world_data.py` | one loader for the map tools: run, grid, calendar, climatology, orography, heightmap, the model's cell membership | `downscale.py` and the P8 map tools |
| `downscale.py` | monthly climatology downscaled to the heightmap (or `--res`), model cell means kept; Köppen there; test `test_downscale.py` | P8; `scripts/night_runs` |
| `fig_downscale.py` | a region of a downscaled run beside the model cells | P8 figures |
| `layers.py` | further layers: Whittaker, biotemperature, `glacier`, snow line (Ohmura 1992), wind roses, ocean currents | `test_layers.py` (P8 step 6) |
| `orographic.py` | linear orographic precipitation, Smith & Barstad (2004), for `downscale.py --orographic`; test `test_orographic.py` | P8 guide step 4 |
| `orographic_steps.py` | the orographic term per weather step (every 6 h), stable windows only and all windows, for `downscale.py --orographic-steps`; test `test_orographic.py` rule 7 | P8 guide step 4, question 190 |
| `orographic_boxes.py` | the four mountain boxes: windward minus lee and correlation with WorldClim, with and without the orographic term | P8 guide step 4 |
| `pet.py` | potential evaporation, Priestley & Taylor (1972) eq. 14, for P/PET and the lake balance | `layers.py`, `rivers.py`, `test_pet.py` |
| `rivers.py` | rivers and lakes: runoff routed on the relief (Priority-Flood, D8), discharge, basins, the Earth ranking | `test_rivers.py` (P8 step 5) |
| `make_atlas.py` | the atlas of a run: every P8 layer written, or listed as not available with why | `test_atlas.py` (P8 step 8) |
| `geotiff.py` | minimal GeoTIFF writer: single band, geographic grid on the planet's sphere | `export_layers.py`, `test_geotiff.py` (P8 step 7) |
| `export_layers.py` | map layers for other tools (16-bit PNG and GeoTIFF), from a downscaled folder | `scripts/night_runs` (P8 groundwork) |
| `fetch_reference.py` | Earth reference data (`reference/derived/`) | Earth cases and scorecards |
| `make_planet.py` | procedural test-world heightmap | `cases/worlds/` |
| `make_ape_sst.py` | APE Control SST maps, optional offset | `cases/bench/p4_feedback/` |
