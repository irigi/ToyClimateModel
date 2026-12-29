# The tested range

Where this model has been run and recorded (owner, question 111, ruled 2026-12-18). It is narrower than the supported
envelope of SPEC.md §9.2 P-5, which is unchanged. A run outside it is **told, not refused**: it is outside the range this
model has been tested in, which does not mean its result is wrong.

- **Mean surface pressure** (ruling 2): checked at the start. Constant `TESTED_SURFACE_PRESSURE_BAR` in
  `crates/toyclim-core/src/config/envelope.rs`.
- **Global-mean surface temperature** (ruling 3): checked at every step with a surface. The first step outside gives
  one warning in the log and `tested_range.first_outside` in `run_health.json`. Constant `TESTED_GLOBAL_TS_K`.
- **Not checked:** the temperature of single cells. Its extremes are recorded in `run_health.json` → `tested_range`
  (ruling 4). There is no start-time temperature estimate (ruling 5).
- **Not checked either: CO₂ below 348 ppm** (an ice-age or pre-industrial Earth, planets without CO₂). The longwave has a known fault
  there; do not trust such a case (`docs/radiation/calibration.md`, "Known fault: CO₂ below 348 ppm").
- **Widening the range** (owner, 2026-12-18, correcting ruling 3): a limit widens only from a run with the **full
  physics** (clouds and band radiation) that is recorded as inside the published spread of its benchmark. Its row goes
  into the table below with the run named, and the constant changes in the same commit. Gray-radiation runs and failed
  benchmarks are listed with their numbers in the second table, but do not move a limit.
- **If `[convection] release_cape` becomes the default,** the pressure range becomes 0.3–3 bar in the same PR.

## Limits

| quantity | tested range |
|---|---|
| mean surface pressure | 0.5–3 bar |
| global-mean surface temperature | 285–302 K |

## Evidence

Full physics unless the physics column says otherwise. T_s is the global-mean surface (skin) temperature.

| run | physics | p_s [bar] | global-mean T_s [K] | record |
|---|---|---|---|---|
| Earth T21 gate A (`cases/bench/p5_gate/t42_gate_a.toml` at T21), every step of year 2 | full, prescribed sea surface | 1 | 286.4–291.6 | progress 2026-12-18 (question 111) |
| same, 5-daily rows of years 1–4 | full | 1 | 285.8–290.6 | progress 2026-12-17 (8) |
| aquaplanet, release 8000, 200 days | full, prescribed SST | 0.3 | 286.3 | progress 2026-12-17 (8) |
| aquaplanet, 200 days (with and without the release) | full, prescribed SST | 0.5 | 286.3 | progress 2026-12-17 (8) |
| aquaplanet, 40 and 60 days | full, prescribed SST | 1 | 286.3 | progress 2026-12-17 and (8) |
| aquaplanet, 200–240 days | full, prescribed SST | 3 | 286.3 | progress 2026-12-17 (PR A) |
| aquaplanet, sea 15 K warmer, 60 days | full, prescribed SST | 1 | 301.3 | progress 2026-12-17 (8) |
| 0.3-bar aquaplanet **without** the release | full | 0.3 | — | crashes on day 6 (question 91): why 0.3 bar is outside until the release is the default |

## Listed, not widening

Gray-radiation runs and failed benchmarks (owner, 2026-12-18): recorded here with their numbers; they do not move a limit.

| run | physics | p_s [bar] | global-mean T_s [K] | record |
|---|---|---|---|---|
| Merlis & Schneider (2010) fast, tidally locked, fixed roughness (`cases/bench/merlis_schneider2010/ms10_fast_z0_t21.toml`), days 365–1460 | gray, no clouds | 1 | 263.0 | benchmark item 1: night minimum 225.6 K, **not met** (~240 K) |
| Merlis & Schneider (2010) fast, fixed roughness and the paper's longwave form (`ms10_fast_lwms_t21.toml`), days 365–1460 | gray, no clouds | 1 | 260.7 | benchmark item 1: night minimum 224.0 K, **not met** (owner ruling, 2026-12-18) |
| Merlis & Schneider (2010) slow, fixed roughness (`ms10_slow_z0_t21.toml`), days 365–1095 | gray, no clouds | 1 | 262.8 | item 1 slow case: night minimum 245.4 K (criterion met) |
| Merlis & Schneider (2010) slow, fixed roughness and the paper's longwave form (`ms10_slow_lwms_t21.toml`), days 365–1095 | gray, no clouds | 1 | 261.7 | item 1 slow case: night minimum 244.2 K (criterion met) |
| Merlis & Schneider (2010) fast, the paper's printed set-up (`ms10_fast_paper_t21.toml`), days 3500–4000 | gray, no clouds | 1 | 259.1 | benchmark item 1: night minimum 213.6 K (pass from 237); record, the T42 run judges |
| Merlis & Schneider (2010) fast, the paper's printed set-up (`ms10_fast_paper_t42.toml`), days 3500–4000 | gray, no clouds | 1 | 259.6 | benchmark item 1: night minimum 227.8 K (pass from 237); NOT MET |
| Merlis & Schneider (2010) slow, the paper's printed set-up (`ms10_slow_paper_t21.toml`), days 3500–4000 | gray, no clouds | 1 | 259.3 | benchmark item 1: night minimum 238.4 K (pass from 237); record, the T42 run judges |
| Merlis & Schneider (2010) slow, the paper's printed set-up (`ms10_slow_paper_t42.toml`), days 3500–4000 | gray, no clouds | 1 | 259.3 | benchmark item 1: night minimum 238.5 K (pass from 237); MET (within ±3 K) |
| Kaspi & Showman (2015), 1 bar, Ω_E, P2 insolation (`cases/bench/kaspi_showman2015/ks15_p1_iso_p2_t21.toml`), days 1500–3000 | gray, no clouds | 1 | 296.8 | items 2 and 9 baseline: equator − pole 40.0 K (paper ≈ 42) |
| Kaspi & Showman (2015), 0.3 bar (`ks15_p03_iso_p2_t21.toml`) | gray, no clouds | 0.3 | — (no climatology) | item 9: humidity abort (q > 0.1) on day 122.5; outside the tested range, not a failure (owner ruling, 2026-12-18) |
