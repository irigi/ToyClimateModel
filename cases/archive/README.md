# Archived trial cases

Trial and diagnostic cases of the P4 and P5 searches, moved here with `git mv` in the cleanup after
the P5 close (owner decision of 2026-12-05, ruling 11 and step 1b). Nothing was deleted or edited.

**Old path:** every file was at `cases/<same sub-path>`. For example
`cases/archive/bench/p5_sweep/B/r10_h07_t085_pt.toml` was `cases/bench/p5_sweep/B/r10_h07_t085_pt.toml`.
The progress log and the run directories under `out/` cite the old paths.

**Lookups skip this folder.** `scripts/regress`, `scripts/night_runs` and the viewer's
`--case=<name>` search `cases/` by file stem and leave `cases/archive/` out, because several stems
exist here and in the kept cases (`earth_amip_t42`, `bistab_cold`, `sweep_88`–`sweep_98`). To run
an archived case, give its full path.

**Still loads:** on 2026-12-05 all 185 files parsed with the current config
(`toyclim list-cases --dir cases/archive`, no INVALID). None was run again.

| Folder or group | Used by (log entry; P4 entries are in `docs/progress/P4.md`) |
|---|---|
| `bench/p4_aquaplanet/ext_*` | P4 completion plan step 1, 2026-11-21: 5-year extension of the slab pair for the trend test |
| `bench/p4_aquaplanet/snap3d_*`, `snapconv_*` | 2026-11-21 (P4 completion plan, steps 1–5): 90-day snapshots and convection-frequency diagnostics |
| `bench/p4_aquaplanet/snapconv_shallow_*` | 2026-11-21/22: diagnostic run with SBM "shallower" shallow convection |
| `bench/p4_aquaplanet/cresplit_*`, `cwpsnap_*` | 2026-11-22 (evening), question 13 option (b): diagnosis first |
| `bench/p4_aquaplanet/snapseries_*` | 2026-11-22 (afternoon), questions 11 and 13: snapshot series (also `tools/archive/conv_cloud_offline.py`) |
| `bench/p4_aquaplanet/anvil_*` | 2026-11-23 (night), question 13 (b) step 4.2: slab pair with the anvil geometry |
| `bench/p4_aquaplanet/lid05_*` | P4 2×CO₂ attribution (diagnostic only): cloud lid σ 0.05 |
| `bench/p4_aquaplanet/noice_*` | P4 2×CO₂ attribution without sea ice (`docs/progress/closed-questions.md`) |
| `bench/p4_aquaplanet/gate2_t21_800.toml` | continuation of the 800 ppm slab to year 55 (2026-11-21); superseded by the frozen-default rerun of the pair |
| `bench/p4_earth/rhc/` | 2026-11-21 (P4 completion plan): RH-critical round |
| `bench/p4_earth/anvil/` | 2026-11-22, question 13 (b) step 3: T21 Earth AMIP with the anvil geometry |
| `bench/neale_hoskins2000/q13/` | P4 question 13 step 4 (2026-11-21/22): APE Control T21 with the SBM shallow-convection variants (diagnostic) |
| `bench/p4_review/` | 2026-11-23, question 13 review round |
| `bench/p4_slingo/` | 2026-11-23 (afternoon), question 13 (iv): Slingo low cloud |
| `bench/p4_lts/t21/`, `t21b/`, `t21r/`, `step5/`, `step6/`, `gate/` | 2026-11-23 to 2026-11-24, question 13 (vi)/(A): stability stratus rounds and the r6 gate |
| `bench/p4_lts/screen/` | 2026-11-24/25, question 13 after step 7: screen |
| `bench/p4_lts/gate_r3/`, `close_r3/` | 2026-11-25, question 13: the r3 gate and its close (slab pair, sweep, bistability) |
| `bench/p4_q13diag/` | 2026-11-26, question 13 diagnosis after step A |
| `bench/p4_q13bl/` | 2026-11-26, boundary-layer humidity toggles |
| `bench/p4_q13scr/` | 2026-11-26 (evening), convection screen s1–s6 |
| `bench/p4_q13res/` | 2026-11-26 (late evening), resolution and mixing-depth diagnostics v1–v5 |
| `bench/p4_q13l32/` | 2026-11-27, level and mixing runs (L32) |
| `bench/p4_q13cap/` | 2026-12-01, low-cloud thickness round; `t42_r3` also the base of `tools/archive/p5_t42.py` |
| `bench/p5_sweep/a1.toml`, `b1.toml`, `B/`, `D/`, `E/` | entry 2026-12-01/02, P5 joint sweep, stages A–E |
| `bench/p5_sweep/F/r1_*`, `r2_*` | entry 2026-12-02/03, stage F, T21 online confirmation |
| `bench/p5_gate/t21_check.toml`, `t21_check_rad1h.toml`, `t42_gate2.toml` | entries 2026-12-03/04 and 2026-12-04/05: T21 check, radiation-interval check, the gate case before gate A |
| `bench/p5_diag/` (with `loo/`) | entry 2026-12-03/04: wind, sponge, G-cell continuations and leave-one-out runs |

**Kept in place** (acceptance rows, regress, viewer, scorecards, tests):
- `cases/core`, `idealized`, `scm` and `worlds`.
- The published comparators and the P1–P3 gates.
- `p4_aquaplanet/aquaplanet_t21*`, `gate_t21_{400,800}` (P4 row 4; parent of the P2 sweep) and `snap_t21_400` (`tools/co2_forcing.py`).
- `p4_earth/earth_amip_t{21,42}`.
- `p4_feedback/` (fixed-SST pair, P4 record).
- `p4_retest/` (P1 row 5 and P2 row 6 retests; `bistab_cold` is used by a test).
- `p5_sweep/F/t42_r1.toml` (years 1–2 of the stage-F gate that closed P4).
- `p5_gate/t42_gate.toml` (the stage-F gate), `t42_gate_a.toml`, `t42_gate_b.toml` and `t21_gate_a.toml`.
- `p5_step6/` (P2 sweep), `p6/`.

**Removed options (2026-12-07).** The archived cases that set `[clouds] convective = "anvil"` (or
its knobs), `low_cloud = "slingo"`, `low_rh`, `low_gate`, `lts_level` or `low_thickness_deep`
no longer parse: these options were removed (owner decision of 2026-12-06, ruling 7). Run them
with a build of 2e56431 or earlier.
