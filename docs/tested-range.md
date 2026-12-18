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
- **Widening the range:** each exoplanet benchmark that runs and is recorded widens the global-mean range. Its row goes into
  the table below with the run named, and the constant changes in the same commit.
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
