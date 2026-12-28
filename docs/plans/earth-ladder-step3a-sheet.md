# out/ladder/rain/cam3/years, years [8, 9], commit e4853206f9bf
beside out/ladder/sea/years + out/ladder/sea/year9, years [8, 9], commit 2f0b206c6131

## A. Must hold
| | step | before |
|---|---|---|
| exit code 0 | met (0) | met (0 and 0) |
| no abort (steps in a row above the limit) | met (0 of 24) | met (0 of 24 and 0 of 24) |
| no non-finite value | met (none) | met (none and none) |
| energy closure of the air <= 0.5 W m-2 | met (0.019) | met (0.019 and 0.020) |
| water closure <= 1e-3 mm/day | met (2.4e-06) | met (4.5e-07 and 2.7e-06) |
| humidity fixer <= 1 % per day | met (0.179) | met (0.130 and 0.131) |
| storm index G <= 2.0 | met (1.67) | met (1.44 and 1.61) |
| spectral Courant number < 1 | met (0.767) | met (0.732 and 0.708) |
| vertical Courant number < 1 | met (0.583) | met (0.709 and 0.669) |

A: all met

## B. Differences to the step before, not to be read against limits
(35 stations)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| outgoing longwave, W m-2 | 236.2 | 240.6 | -4.4 | 0.4 (snapshots) | FINDING | 240.4 (CERES) | away |
| albedo | 0.2969 | 0.2829 | +0.0140 | 0.0022 (snapshots) | FINDING | 0.2907 (CERES) | toward |
| net balance at the top, down, W m-2 | 2.70 | 3.08 | -0.37 | 0.39 (every step) | within the range | 1.02 (CERES) | toward |
| shortwave cloud effect, W m-2 | -49.8 | -45.0 | -4.7 | 0.6 (snapshots) | FINDING | -45.2 (CERES) | away |
| longwave cloud effect, W m-2 | 25.8 | 23.1 | +2.7 | 0.1 (snapshots) | FINDING | 25.8 (CERES) | toward |
| cloud cover | 0.582 | 0.560 | +0.022 | 0.004 (snapshots) | FINDING | 0.674 (CERES) | toward |
| low cloud | 0.358 | 0.357 | +0.000 | 0.003 (snapshots) | within the range | - |  |
| middle cloud | 0.210 | 0.191 | +0.018 | 0.002 (snapshots) | FINDING | - |  |
| high cloud | 0.396 | 0.364 | +0.033 | 0.005 (snapshots) | FINDING | - |  |
| cloud water and ice, g m-2 | 63.4 | 55.1 | +8.3 | 0.5 (snapshots) | FINDING | - |  |
| liquid (snapshots), g m-2 | 38.4 | 33.7 | +4.7 | 0.5 (snapshots) | FINDING | - |  |
| ice (snapshots), g m-2 | 25.1 | 21.5 | +3.6 | 0.2 (snapshots) | FINDING | - |  |
| 2 m temperature over land, year, K | 282.49 | 282.50 | -0.01 | 0.42 (snapshots) | within the range | 281.50 (station maps, at their own height) | toward |
| the same, local summer, K | 290.78 | 290.73 | +0.05 | 0.60 (snapshots) | within the range | 290.56 (as above) | away |
| the same, local winter, K | 274.42 | 274.60 | -0.18 | 0.90 (snapshots) | within the range | 272.66 (as above) | toward |
| stations, mean of daily maximum and minimum, degC | 13.80 | 13.72 | +0.08 | - (two equal years: 0.10) | range not known | 14.53 (ISD) | toward |
| stations, daily maximum, degC | 17.54 | 17.48 | +0.06 | - (two equal years: 0.13) | range not known | 19.70 (ISD) | toward |
| stations, daily minimum, degC | 10.05 | 9.96 | +0.10 | - (two equal years: 0.06) | range not known | 9.36 (ISD) | away |
| stations, daily range, K | 7.49 | 7.52 | -0.04 | - (two equal years: 0.08) | range not known | 10.34 (ISD) | away |
| snow cover, northern hemisphere, February, Mkm2 | 31.8 | 29.6 | +2.2 | 3.6 (snapshots) | within the range | 46.3 (reference map) | toward |
| the same, August, Mkm2 | 1.9 | 1.7 | +0.2 | 0.1 (snapshots) | marginal | 4.3 (reference map) | toward |
| sea ice, north, year (prescribed), Mkm2 | 10.15 | 10.15 | -0.00 | 0.07 (snapshots) | within the range | - |  |
| sea ice, south, year (prescribed), Mkm2 | 11.04 | 11.04 | +0.00 | 0.07 (snapshots) | within the range | - |  |
| absorbed sunlight, W m-2 | 239.3 | 244.0 | -4.8 | 0.7 (snapshots) | FINDING | - |  |

Rows of P4 and P5, not to be read against limits: step (before)
- pass (pass) planetary albedo 0.27-0.33
- pass (pass) OLR 228-250 W/m²
- pass (pass) net TOA within ±8 W/m²
- pass (pass) SW cloud radiative effect -30 to -60 W/m²
- pass (pass) LW cloud radiative effect +15 to +35 W/m²
- pass (pass) total cloud cover 0.5-0.75
- pass (pass) cloud maxima in the ITCZ and storm tracks, subtropical minima
- pass (pass) energy closure (atmosphere) within 0.5 W/m²
- pass (pass) global-mean precipitation 2.4–3.4 mm/day
- pass (pass) zonal-mean precipitation vs GPCP: correlation ≥ 0.85
- pass (pass) tropical peak 5–9 mm/day between 10°S and 12°N
- pass (pass) subtropical minima < 2.5 mm/day in both hemispheres
- pass (pass) annual precipitation map pattern correlation ≥ 0.60
- pass (pass) land 2 m temperature RMSE ≤ 4.5 K (lapse-rate corrected)
- pass (pass) July − January land 2 m temperature: correlation ≥ 0.90
- pass (pass) July − January land 2 m temperature: amplitude ratio 0.75–1.3
- pass (pass) sea-level pressure DJF and JJA, 60°S–60°N: correlation ≥ 0.60 each
- pass (pass) winter jets at 200 hPa: 30–55 m/s at 25–45° in each hemisphere
- pass (pass) monsoon: JJA − DJF precipitation 10–25°N, 70–90°E ≥ 3 mm/day
- pass (pass) Köppen main group vs Beck et al.: ≥ 60% of land area agrees
- pass (pass) named regions have their majority class
- pass (pass) diurnal 2 m range: Sahara 10–22 K, open tropical ocean < 1.5 K
- fail (fail) NH snow cover: February 35–58 million km², August < 10 million km²
- pass (pass) G ≤ 2.0
- pass (pass) water closure within 1e-3 mm/day
- fail (fail) cost ≤ 30 min per model year (T42 L26, 8 threads)

## C. Meaningful in themselves

1. heat of the surface
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| sensible, open sea, W m-2 | 8.5 | 5.1 | +3.4 | - (two equal years: 0.1) | range not known | - |  |
| latent, open sea, W m-2 | 108.9 | 118.0 | -9.0 | - (two equal years: 0.5) | range not known | - |  |
| sensible, open sea 60S-60N, cells with NOCS, W m-2 | 8.4 | 5.0 | +3.4 | - (two equal years: 0.1) | range not known | 10.8 (NOCS, same cells) | toward |
| latent, open sea 60S-60N, cells with NOCS, W m-2 | 109.9 | 119.1 | -9.1 | - (two equal years: 0.5) | range not known | 105.7 (NOCS, same cells) | toward |
| sensible, open sea 60S-40S, cells with NOCS, W m-2 | -5.5 | -12.1 | +6.6 | - (two equal years: 0.2) | range not known | 9.0 (NOCS, same cells) | toward |
| latent, open sea 60S-40S, cells with NOCS, W m-2 | 69.5 | 76.9 | -7.4 | - (two equal years: 1.3) | range not known | 47.1 (NOCS, same cells) | toward |
| sensible, open sea 40S-20S, cells with NOCS, W m-2 | 14.6 | 11.5 | +3.1 | - (two equal years: 0.3) | range not known | 12.2 (NOCS, same cells) | away |
| latent, open sea 40S-20S, cells with NOCS, W m-2 | 114.9 | 120.0 | -5.1 | - (two equal years: 0.3) | range not known | 114.4 (NOCS, same cells) | toward |
| sensible, open sea 20S-20N, cells with NOCS, W m-2 | 9.9 | 7.8 | +2.1 | - (two equal years: 0.4) | range not known | 9.8 (NOCS, same cells) | toward |
| latent, open sea 20S-20N, cells with NOCS, W m-2 | 128.8 | 142.8 | -14.1 | - (two equal years: 0.6) | range not known | 133.0 (NOCS, same cells) | toward |
| sensible, open sea 20N-40N, cells with NOCS, W m-2 | 15.3 | 13.6 | +1.7 | - (two equal years: 0.7) | range not known | 13.2 (NOCS, same cells) | away |
| latent, open sea 20N-40N, cells with NOCS, W m-2 | 124.3 | 131.3 | -7.0 | - (two equal years: 3.7) | range not known | 123.9 (NOCS, same cells) | toward |
| sensible, open sea 40N-60N, cells with NOCS, W m-2 | 8.6 | 2.8 | +5.8 | - (two equal years: 1.0) | range not known | 12.2 (NOCS, same cells) | toward |
| latent, open sea 40N-60N, cells with NOCS, W m-2 | 77.4 | 79.9 | -2.6 | - (two equal years: 0.6) | range not known | 59.5 (NOCS, same cells) | toward |
| sensible, land, W m-2 | 26.9 | 21.7 | +5.2 | - (two equal years: 1.5) | range not known | 48.3 (CERES minus X-BASE) | toward |
| latent, land, W m-2 | 51.5 | 59.6 | -8.0 | - (two equal years: 1.7) | range not known | 38.7 (X-BASE, at most the rain) | toward |
| evaporative fraction of land | 0.657 | 0.733 | -0.076 | - (two equal years: 0.019) | range not known | 0.445 (X-BASE, CERES) | toward |

2. heat budget of the air
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| net longwave loss, W m-2 | 171.7 | 175.3 | -3.6 | - (two equal years: 0.0) | range not known | 187.9 (Stephens et al. 2012, +-12.5) | away |
| sunlight absorbed, W m-2 | 72.2 | 71.5 | +0.7 | - (two equal years: 0.0) | range not known | 75.0 (Stephens et al. 2012, +-10) | toward |
| sensible heat, W m-2 | 11.5 | 8.0 | +3.6 | - (two equal years: 0.3) | range not known | 24.0 (Stephens et al. 2012, +-7) | toward |
| latent heat, W m-2 | 87.1 | 94.8 | -7.8 | 0.4 (every step) | FINDING | 88.0 (Stephens et al. 2012, +-10) | toward |

3. rain and water
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| rain, globe, mm/day | 3.018 | 3.289 | -0.270 | 0.016 (every step) | FINDING | 2.690 (GPCP) | toward |
| evaporation, globe, mm/day | 3.019 | 3.289 | -0.270 | 0.014 (every step) | FINDING | - |  |
| rain, sea, mm/day | 3.19 | 3.44 | -0.25 | 0.05 (snapshots) | FINDING | 2.91 (GPCP) | toward |
| rain, all land, mm/day | 2.57 | 2.89 | -0.32 | 0.14 (snapshots) | FINDING | 2.10 (GPCP) | toward |
| rain, driest class below 60 deg, mm/yr | 166 | 303 | -137 | 81 (snapshots) | FINDING | 116 (GPCP) | toward |
| rain, India, June to August, mm/day | 14.6 | 15.3 | -0.7 | 4.8 (snapshots) | within the range | 8.8 (GPCP) | toward |
| convective share | 0.332 | 0.140 | +0.192 | 0.012 (snapshots) | FINDING | - |  |
| runoff share of land rain | 0.309 | 0.293 | +0.016 | 0.017 (snapshots) | within the range | - |  |
Ratio to GPCP, step (before): rain globe 1.12 (1.22); rain sea 1.09 (1.18); rain land 1.22 (1.37); rain driest 1.43 (2.61); rain India 1.66 (1.74)

4. humidity
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| column humidity on rainless days, driest class | 0.341 | 0.323 | +0.019 | 0.024 (snapshots) | within the range | - |  |
| humidity at 10 m, open sea, g/kg | 11.29 | 11.17 | +0.12 | - | range not known | - |  |
| humidity of the lowest level (60 m), g/kg | 10.93 | 10.75 | +0.18 | 0.03 (snapshots) | FINDING | - |  |
| humidity at 850 hPa, g/kg | 7.34 | 7.27 | +0.07 | 0.05 (snapshots) | marginal | 6.56 (ERA5) | away |
| temperature at 850 hPa, K | 281.14 | 281.32 | -0.18 | 0.07 (snapshots) | FINDING | 283.31 (ERA5) | away |
| sea surface minus air at 10 m, K | 1.30 | 0.99 | +0.32 | - | range not known | - |  |
| sea surface minus air at 2 m, K | 1.15 | 0.87 | +0.28 | 0.03 (snapshots) | FINDING | - |  |
| 10 m wind, m/s | 7.27 | 7.47 | -0.19 | - | range not known | - |  |

5. shape
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| zonal correlation of rain | 0.929 | 0.918 | +0.011 | 0.042 (snapshots) | within the range | 1.000 (GPCP) | toward |
| map correlation of rain | 0.819 | 0.804 | +0.015 | 0.034 (snapshots) | within the range | 1.000 (GPCP) | toward |
| rain belt, maximum, deg | 6.69 | 7.18 | -0.49 | 1.33 (snapshots) | within the range | 6.57 (GPCP) | toward |
| rain belt, centroid 20S-20N, deg | 1.80 | 1.96 | -0.15 | 0.42 (snapshots) | within the range | 0.76 (GPCP) | toward |
| jet, north, December to February, m/s | 38.6 | 38.9 | -0.3 | 4.5 (snapshots) | within the range | 41.8 (NCEP) | away |
| its latitude, deg | 37.7 | 37.7 | +0.0 | 5.6 (snapshots) | within the range | 32.1 (NCEP) |  |
| jet, south, June to August, m/s | 42.3 | 44.6 | -2.4 | 4.1 (snapshots) | within the range | 40.2 (NCEP) | toward |
| its latitude, deg | -32.1 | -34.9 | +2.8 | 2.8 (snapshots) | within the range | -29.3 (NCEP) | toward |

6. net heat into the sea, down
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| open sea, W m-2 | 10.6 | 10.9 | -0.4 | - (two equal years: 0.5) | range not known | - |  |
| of it sunlight, W m-2 | 191.6 | 198.7 | -7.1 | - (two equal years: 0.1) | range not known | - |  |
| of it longwave, W m-2 | -63.6 | -64.7 | +1.1 | - (two equal years: 0.1) | range not known | - |  |
| of it melting of falling snow, W m-2 | -0.08 | -0.09 | +0.00 | - (two equal years: 0.00) | range not known | - |  |
| open sea, as a mean over the globe, W m-2 | 5.89 | 6.09 | -0.20 | - (two equal years: 0.26) | range not known | - |  |
| whole surface, globe, every step, W m-2 | 2.61 | 3.04 | -0.43 | 0.51 (every step) | within the range | - |  |
| open sea 70S-60S, W m-2 | 19.6 | 18.8 | +0.8 | - (two equal years: 4.7) | range not known | - |  |
| open sea 60S-50S, W m-2 | 17.6 | 17.9 | -0.3 | - (two equal years: 0.0) | range not known | - |  |
| open sea 50S-40S, W m-2 | 3.2 | 5.8 | -2.6 | - (two equal years: 2.0) | range not known | - |  |
| open sea 40S-30S, W m-2 | -2.2 | -2.8 | +0.6 | - (two equal years: 0.2) | range not known | - |  |
| open sea 30S-20S, W m-2 | 9.8 | 11.6 | -1.8 | - (two equal years: 0.9) | range not known | - |  |
| open sea 20S-10S, W m-2 | 14.2 | 10.1 | +4.0 | - (two equal years: 0.1) | range not known | - |  |
| open sea 10S-0, W m-2 | 49.7 | 43.5 | +6.1 | - (two equal years: 0.3) | range not known | - |  |
| open sea 0-10N, W m-2 | 27.5 | 28.2 | -0.8 | - (two equal years: 0.7) | range not known | - |  |
| open sea 10N-20N, W m-2 | -6.1 | -3.3 | -2.8 | - (two equal years: 3.6) | range not known | - |  |
| open sea 20N-30N, W m-2 | -0.5 | -2.9 | +2.3 | - (two equal years: 6.3) | range not known | - |  |
| open sea 30N-40N, W m-2 | -5.0 | -2.8 | -2.2 | - (two equal years: 2.6) | range not known | - |  |
| open sea 40N-50N, W m-2 | -4.6 | 4.5 | -9.1 | - (two equal years: 0.5) | range not known | - |  |
| open sea 50N-60N, W m-2 | -27.9 | -22.3 | -5.7 | - (two equal years: 8.3) | range not known | - |  |
| open sea 60N-70N, W m-2 | -63.4 | -47.9 | -15.5 | - (two equal years: 6.1) | range not known | - |  |
| open sea 70N-80N, W m-2 | -55.2 | -39.2 | -16.0 | - (two equal years: 11.5) | range not known | - |  |

```
out/ladder/rain/cam3/years, years 8 and 9; in brackets: step 1, years 8 and 9

RULE, driest <60°
  rain 166.1 mm/yr (303.3; limits 210 and 266; every step 165.6)
  share of the excess that goes: 0.73 +- 0.17
  humidity on rainless days 0.341, rise +0.019 from 0.323 (limit 0.024); by year [0.336 0.346]
  VERDICT: Main cause

BESIDE IT, no weight in the verdict
  global rain 3.016 mm/day (3.287; limit 3.4: met)
  planetary_albedo: 0.297 (0.283)
  clear_sky_albedo: 0.151 (0.151)
  olr_W_m2: 236.233 (240.606)
  net_toa_W_m2: 3.024 (3.409)
  sw_cre_W_m2: -49.772 (-45.045)
  lw_cre_W_m2: 25.818 (23.103)
  total_cloud_cover: 0.582 (0.560)
  clwvi_kg_m2: 0.063 (0.055)
  pass (pass) planetary albedo 0.27-0.33
  pass (pass) OLR 228-250 W/m²
  pass (pass) net TOA within ±8 W/m²
  pass (pass) SW cloud radiative effect -30 to -60 W/m²
  pass (pass) LW cloud radiative effect +15 to +35 W/m²
  pass (pass) total cloud cover 0.5-0.75
  pass (pass) cloud maxima in the ITCZ and storm tracks, subtropical minima
  pass (pass) energy closure (atmosphere) within 0.5 W/m²
  water closure 2.4e-06 mm/day, energy closure 0.019 W/m2
  20S-20N outgoing longwave: 253.12 (260.81), change -7.70 W m-2; the control's two years differ by 0.11; the time step does +3.0
  20S-20N clear-sky longwave: 280.48 (283.57), change -3.10 W m-2; the control's two years differ by 0.06; the time step does +1.5
  20S-20N absorbed sunlight: 299.06 (308.02), change -8.96 W m-2; the control's two years differ by 0.34; the time step does +2.7
  20S-20N rain: 4.15 (4.48), change -0.33 mm/day; the control's two years differ by 0.07
  20S-20N convective rain: 1.93 (0.79), change +1.14 mm/day; the control's two years differ by 0.01
  20S-20N evaporation: 4.09 (4.52), change -0.43 mm/day; the control's two years differ by 0.04

REGIONS [mm/yr]: rain | GPCP | abs. ln(rain/GPCP) | formed large-scale, evaporated on the way, convective, evaporation at the ground | rainless humidity | tas, T of the boundary layer, of the layer above [K]
  driest: 154 | 114 | 0.30 | 229, 103 (45%), 29, 171 | 0.442 | 275.10, 274.14, 264.93
     step 1: 251 | 114 | 0.79 | 232, 0 (0%), 19, 260 | 0.437 | 274.83, 274.02, 264.80
  driest <60°: 166 | 116 | 0.36 | 279, 146 (52%), 33, 234 | 0.341 | 294.18, 290.88, 278.26
     step 1: 303 | 116 | 0.96 | 282, 0 (0%), 21, 364 | 0.323 | 293.51, 290.41, 277.87
  dry: 532 | 371 | 0.36 | 544, 162 (30%), 147, 433 | 0.462 | 276.85, 274.86, 265.37
     step 1: 620 | 371 | 0.51 | 519, 0 (0%), 100, 513 | 0.424 | 276.94, 275.05, 265.44
  dry <60°: 550 | 380 | 0.37 | 595, 202 (34%), 155, 504 | 0.416 | 284.58, 281.88, 270.72
     step 1: 654 | 380 | 0.54 | 552, 0 (0%), 101, 609 | 0.374 | 284.54, 282.00, 270.75
  rest: 1404 | 1182 | 0.17 | 998, 234 (23%), 643, 952 | 0.482 | 287.63, 284.83, 274.40
     step 1: 1541 | 1182 | 0.26 | 1109, 0 (0%), 429, 1046 | 0.441 | 287.71, 285.07, 274.50
  Sahara: 35 | 55 | 0.43 | 156, 123 (78%), 2, 46 | 0.302 | 299.93, 296.41, 283.06
     step 1: 188 | 55 | 1.24 | 185, 0 (0%), 2, 196 | 0.299 | 298.73, 295.40, 282.28
  Arabia: 88 | 93 | 0.05 | 192, 122 (63%), 16, 209 | 0.346 | 301.47, 297.54, 283.74
     step 1: 292 | 93 | 1.15 | 280, 0 (0%), 13, 420 | 0.317 | 300.55, 296.98, 283.39
  central Asia: 458 | 291 | 0.45 | 622, 231 (37%), 63, 404 | 0.407 | 283.28, 280.89, 269.59
     step 1: 554 | 291 | 0.64 | 511, 0 (0%), 46, 496 | 0.376 | 283.22, 280.95, 269.55
  Australia: 288 | 314 | 0.09 | 412, 183 (44%), 61, 304 | 0.354 | 295.06, 291.61, 279.81
     step 1: 417 | 314 | 0.28 | 391, 0 (0%), 32, 429 | 0.307 | 295.03, 291.80, 279.84
  SW US: 272 | 307 | 0.12 | 381, 159 (42%), 45, 314 | 0.341 | 285.92, 282.78, 271.31
     step 1: 385 | 307 | 0.22 | 348, 0 (0%), 36, 425 | 0.310 | 285.56, 282.62, 271.32
  southern Africa: 255 | 395 | 0.44 | 356, 159 (45%), 57, 274 | 0.382 | 294.59, 291.27, 278.81
     step 1: 360 | 395 | 0.09 | 333, 0 (0%), 28, 388 | 0.357 | 294.06, 290.92, 278.50
  all land: 938 | 769 | 0.20 | 730, 189 (26%), 398, 666 | 0.463 | 282.49, 280.27, 270.31
     step 1: 1055 | 769 | 0.32 | 787, 0 (0%), 266, 757 | 0.436 | 282.50, 280.42, 270.36
  globe: 1101 | 983 | 0.11 | 980, 244 (25%), 367, 1103 | 0.453 | 287.74, 284.36, 274.14
     step 1: 1201 | 983 | 0.20 | 1033, 0 (0%), 169, 1201 | 0.416 | 287.94, 284.67, 274.25
```
