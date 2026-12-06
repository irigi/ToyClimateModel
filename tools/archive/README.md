# Archived tools

One-off diagnostics of the P4 and P5 searches, moved here with `git mv` in the cleanup after the
P5 close (owner decision of 2026-12-05, ruling 11 and step 1c). Nothing was deleted or edited.

**Old path:** `tools/<name>.py`. The progress log cites the old paths.

**Running them.** Tools that import a tool still in `tools/` (for example `scorecard`,
`inversion_check` or `q13_step1`) need it on the path:
`PYTHONPATH=tools .venv/bin/python tools/archive/<name>.py` (without `-I`, which ignores
`PYTHONPATH`). Their case files are under `cases/archive/`.

| Tool | Entry that used it |
|---|---|
| `conv_cloud_offline.py`, `conv_cwp.py`, `cre_split.py` | P4 question 13, options (a) and (b), 2026-11-22 |
| `review_round.py`, `slab_bc.py` | P4 question 13 review round, 2026-11-23 |
| `low_cloud_map.py` | P4 question 13 (iv), owner step 4 of 2026-11-23 |
| `shallow_compare.py` | P4 question 13, SBM shallow-convection variants |
| `slab_screen.py` | P4 question 13 after step 7, 2026-11-24 |
| `eis_check.py` | P4 question 13, step A after the r3 gate, 2026-11-25 |
| `polar_cloud_profile.py` | P4 question 13, polar cloud, 2026-11-24/25 |
| `feedbacks.py` | P4 2×CO₂ feedback decomposition (diagnostic) |
| `q13_v4_figs.py` | P4 question 13, owner decision of 2026-11-27 |
| `q13_cap.py` | P4 question 13 thickness round, 2026-11-29 (also P5 stages A and C) |
| `p5_sweep.py`, `p5_select.py`, `p5_offline.py`, `p5_stage_a.py`, `p5_t42.py` | P5 joint sweep, stages A–E (entry 2026-12-01/02) |
| `p5_attrib.py`, `p5_dense.py`, `p5_candidates.py` | P5 stage F, steps 2a–2c (entry 2026-12-02/03) |
| `p5_snow.py` | P5 step 1b of 2026-12-02 (snow deficit) |
| `p5_wind.py`, `p5_gcell.py`, `p5_gcell_years.py`, `p5_snow_size.py` | P5 steps 1a, 1b and 3b of 2026-12-03 (entry 2026-12-03/04); `p5_gcell_years.py` also in the gate analysis of 2026-12-05 |
