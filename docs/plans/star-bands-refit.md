# Refit of the `star_bands` shortwave gas table (question 56): cause, trial fit, expected effect on rain

2026-12-17, Fable. Offline work only; no model code, default or case is changed. The trial tables are evidence that a
refit can work, not tables to adopt.

## 1. Cause of the clear-sky error

With the Sun as TSIS-1, the present 10-term table lets 4 to 5 W m⁻² too much sunlight reach the surface. Two causes:

1. **The candidate terms given to the fit were too few.** The band 12850–16000 cm⁻¹ (0.62–0.78 µm, 16 % of sunlight)
   absorbs through oxygen and water. The fit counts it as visible, and visible candidates had no dry absorption at all
   and only a few Rayleigh depths. This one band gives +2.3 reflected, +2.4 at the surface and −1.9 aloft, about half of
   the surface error. Using all the present candidates does not help (surface rms 4.00, against 4.09 for the table).
2. **The fit columns were all saturated or nearly so** (moist adiabats, relative humidity 0.75 and 1). Real columns are
   drier aloft.

The form itself is good enough. With wider candidates and real columns added:

| Sun, W m⁻² | terms | rms reflected / surface / aloft | mean reflected / surface / aloft |
|---|---|---|---|
| present table, 108 adiabats | 10 | 2.50 / 4.09 / 3.68 | — |
| trial, 108 adiabats | 12 | 1.29 / 1.00 / 1.67 | +0.09 / +0.32 / +0.03 |
| trial, 150 real columns | 12 | 1.63 / 1.85 / 1.32 | +0.86 / +1.33 / −0.53 |

Red stars on the adiabats, aloft rms: present 6.85 (3400 K) and 8.55 (3000 K); trial 12 terms 3.76 and 4.27; 14 terms
2.00 and 1.95. These numbers use RRTMG's band shares for the Sun, not the TSIS-1 file, so they differ slightly from
`tools/sun_spectrum_check.py`.

## 2. The larger finding: the present default absorbs too much sunlight in clouds

3840 columns of `out/q53/t42_default` (year 3) with the run's own clouds, put through `toyclim radiation`:

| Global mean, W m⁻² | Absorbed, total | Absorbed by the atmosphere |
|---|---|---|
| default | 242.9 | 82.5 |
| cloud key alone | 238.1 | 75.5 |
| both keys, present table | 235.8 | 71.2 |
| both keys, trial 12 terms | 237.2 | 74.1 |
| both keys, trial 14 terms | 237.2 | 74.2 |
| both keys, trial 14 terms, MACv2 aerosol | 235.5 | 77.9 |

Atmospheric absorption minus RRTMG over the sunlit open ocean (no ozone in either): default **+15.4** with clouds and
−7.2 without; both keys, present table −7.9 and −9.8; both keys, 12 terms **−1.2** and −3.5.

So the default's error under clouds is large and positive. Sunlight absorbed by the air replaces heat that rain would
otherwise supply, so this error kept the default's rain low (3.35 mm/day). The `cloud_nir_bands` key removes it, and the
rain goes up. That part of the increase is a correction, not a defect.

## 3. Expected effect on rain

1 mm/day of rain is 28.9 W m⁻². The refit returns 2.9 W m⁻² to the atmosphere: about **−0.10 mm/day**, so the
baseline goes from 3.64 to about 3.54. This ignores the slower response of the climate.

- The refit alone does not meet the limit of 3.4.
- The offline screen had 149 cloud settings that met everything except rain, with estimates from 3.45 up. The same
  shift puts the best of them near 3.35. The margin is about 0.05, which is small.
- The MACv2 aerosol (existing option, published values, off) would add 3.8 W m⁻², about −0.13 mm/day more. It is an
  input describing Earth's air, like the ozone column, and stays off on other planets. Using it is an owner decision.

## 4. Scripts

Run from the repository root with `.rrtmg/bin/python -I`, in this order: `tools/proto/sbr_refit.py` (present table, wider
candidates, bands), `sbr_fit2.py` (real columns, elimination; writes `out/sbr/t12r.json` and others), `sbr_allsky.py`
(section 2). They need `out/q39b/hot/per_band.npy` and `out/q53/t42_default`. They are working scripts: the real refit
belongs in `tools/fit_sw_star_bands.py`.

Limits: the 150 fit columns come from the same run as the section 2 columns; oxygen is fitted as Earth's share of the
dry air; the solver cost of 12 to 14 terms was not measured.
