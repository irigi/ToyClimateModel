# out/ladder/rain/ifs/years, years [8, 9], commit e4853206f9bf
beside out/ladder/sea/years + out/ladder/sea/year9, years [8, 9], commit 2f0b206c6131

## A. Must hold
| | step | before |
|---|---|---|
| exit code 0 | met (0) | met (0 and 0) |
| no abort (steps in a row above the limit) | met (0 of 24) | met (0 of 24 and 0 of 24) |
| no non-finite value | met (none) | met (none and none) |
| energy closure of the air <= 0.5 W m-2 | met (0.015) | met (0.019 and 0.020) |
| water closure <= 1e-3 mm/day | met (1.3e-06) | met (4.5e-07 and 2.7e-06) |
| humidity fixer <= 1 % per day | met (0.241) | met (0.130 and 0.131) |
| storm index G <= 2.0 | met (1.56) | met (1.44 and 1.61) |
| spectral Courant number < 1 | met (0.765) | met (0.732 and 0.708) |
| vertical Courant number < 1 | met (0.461) | met (0.709 and 0.669) |

A: all met

## B. Differences to the step before, not to be read against limits
(35 stations)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| outgoing longwave, W m-2 | 237.3 | 240.6 | -3.3 | 0.4 (snapshots) | FINDING | 240.4 (CERES) | away |
| albedo | 0.2955 | 0.2829 | +0.0126 | 0.0022 (snapshots) | FINDING | 0.2907 (CERES) | toward |
| net balance at the top, down, W m-2 | 2.11 | 3.08 | -0.96 | 0.39 (every step) | FINDING | 1.02 (CERES) | toward |
| shortwave cloud effect, W m-2 | -49.3 | -45.0 | -4.3 | 0.6 (snapshots) | FINDING | -45.2 (CERES) | away |
| longwave cloud effect, W m-2 | 25.0 | 23.1 | +1.9 | 0.1 (snapshots) | FINDING | 25.8 (CERES) | toward |
| cloud cover | 0.569 | 0.560 | +0.009 | 0.004 (snapshots) | FINDING | 0.674 (CERES) | toward |
| low cloud | 0.356 | 0.357 | -0.001 | 0.003 (snapshots) | within the range | - |  |
| middle cloud | 0.205 | 0.191 | +0.013 | 0.002 (snapshots) | FINDING | - |  |
| high cloud | 0.382 | 0.364 | +0.019 | 0.005 (snapshots) | FINDING | - |  |
| cloud water and ice, g m-2 | 65.8 | 55.1 | +10.7 | 0.5 (snapshots) | FINDING | - |  |
| liquid (snapshots), g m-2 | 41.0 | 33.7 | +7.4 | 0.5 (snapshots) | FINDING | - |  |
| ice (snapshots), g m-2 | 24.9 | 21.5 | +3.4 | 0.2 (snapshots) | FINDING | - |  |
| 2 m temperature over land, year, K | 282.54 | 282.50 | +0.04 | 0.42 (snapshots) | within the range | 281.50 (station maps, at their own height) | away |
| the same, local summer, K | 290.75 | 290.73 | +0.02 | 0.60 (snapshots) | within the range | 290.56 (as above) | away |
| the same, local winter, K | 274.54 | 274.60 | -0.06 | 0.90 (snapshots) | within the range | 272.66 (as above) | toward |
| stations, mean of daily maximum and minimum, degC | 13.96 | 13.72 | +0.23 | - (two equal years: 0.10) | range not known | 14.53 (ISD) | toward |
| stations, daily maximum, degC | 17.67 | 17.48 | +0.18 | - (two equal years: 0.13) | range not known | 19.70 (ISD) | toward |
| stations, daily minimum, degC | 10.25 | 9.96 | +0.29 | - (two equal years: 0.06) | range not known | 9.36 (ISD) | away |
| stations, daily range, K | 7.42 | 7.52 | -0.10 | - (two equal years: 0.08) | range not known | 10.34 (ISD) | away |
| snow cover, northern hemisphere, February, Mkm2 | 33.4 | 29.6 | +3.8 | 3.6 (snapshots) | marginal | 46.3 (reference map) | toward |
| the same, August, Mkm2 | 1.8 | 1.7 | +0.1 | 0.1 (snapshots) | within the range | 4.3 (reference map) | toward |
| sea ice, north, year (prescribed), Mkm2 | 10.15 | 10.15 | -0.00 | 0.07 (snapshots) | within the range | - |  |
| sea ice, south, year (prescribed), Mkm2 | 11.04 | 11.04 | +0.00 | 0.07 (snapshots) | within the range | - |  |
| absorbed sunlight, W m-2 | 239.7 | 244.0 | -4.3 | 0.7 (snapshots) | FINDING | - |  |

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
| sensible, open sea, W m-2 | 11.8 | 5.1 | +6.8 | - (two equal years: 0.1) | range not known | - |  |
| latent, open sea, W m-2 | 106.2 | 118.0 | -11.7 | - (two equal years: 0.5) | range not known | - |  |
| sensible, open sea 60S-60N, cells with NOCS, W m-2 | 11.8 | 5.0 | +6.7 | - (two equal years: 0.1) | range not known | 10.8 (NOCS, same cells) | toward |
| latent, open sea 60S-60N, cells with NOCS, W m-2 | 107.2 | 119.1 | -11.9 | - (two equal years: 0.5) | range not known | 105.7 (NOCS, same cells) | toward |
| sensible, open sea 60S-40S, cells with NOCS, W m-2 | 2.2 | -12.1 | +14.3 | - (two equal years: 0.2) | range not known | 9.0 (NOCS, same cells) | toward |
| latent, open sea 60S-40S, cells with NOCS, W m-2 | 62.5 | 76.9 | -14.4 | - (two equal years: 1.3) | range not known | 47.1 (NOCS, same cells) | toward |
| sensible, open sea 40S-20S, cells with NOCS, W m-2 | 16.8 | 11.5 | +5.4 | - (two equal years: 0.3) | range not known | 12.2 (NOCS, same cells) | away |
| latent, open sea 40S-20S, cells with NOCS, W m-2 | 113.3 | 120.0 | -6.7 | - (two equal years: 0.3) | range not known | 114.4 (NOCS, same cells) | toward |
| sensible, open sea 20S-20N, cells with NOCS, W m-2 | 11.6 | 7.8 | +3.8 | - (two equal years: 0.4) | range not known | 9.8 (NOCS, same cells) | toward |
| latent, open sea 20S-20N, cells with NOCS, W m-2 | 127.0 | 142.8 | -15.8 | - (two equal years: 0.6) | range not known | 133.0 (NOCS, same cells) | toward |
| sensible, open sea 20N-40N, cells with NOCS, W m-2 | 17.5 | 13.6 | +3.9 | - (two equal years: 0.7) | range not known | 13.2 (NOCS, same cells) | away |
| latent, open sea 20N-40N, cells with NOCS, W m-2 | 124.6 | 131.3 | -6.8 | - (two equal years: 3.7) | range not known | 123.9 (NOCS, same cells) | toward |
| sensible, open sea 40N-60N, cells with NOCS, W m-2 | 13.8 | 2.8 | +10.9 | - (two equal years: 1.0) | range not known | 12.2 (NOCS, same cells) | toward |
| latent, open sea 40N-60N, cells with NOCS, W m-2 | 72.4 | 79.9 | -7.5 | - (two equal years: 0.6) | range not known | 59.5 (NOCS, same cells) | toward |
| sensible, land, W m-2 | 29.1 | 21.7 | +7.3 | - (two equal years: 1.5) | range not known | 48.3 (CERES minus X-BASE) | toward |
| latent, land, W m-2 | 49.7 | 59.6 | -9.9 | - (two equal years: 1.7) | range not known | 38.7 (X-BASE, at most the rain) | toward |
| evaporative fraction of land | 0.631 | 0.733 | -0.102 | - (two equal years: 0.019) | range not known | 0.445 (X-BASE, CERES) | toward |

2. heat budget of the air
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| net longwave loss, W m-2 | 172.3 | 175.3 | -3.0 | - (two equal years: 0.0) | range not known | 187.9 (Stephens et al. 2012, +-12.5) | away |
| sunlight absorbed, W m-2 | 72.3 | 71.5 | +0.8 | - (two equal years: 0.0) | range not known | 75.0 (Stephens et al. 2012, +-10) | toward |
| sensible heat, W m-2 | 14.3 | 8.0 | +6.4 | - (two equal years: 0.3) | range not known | 24.0 (Stephens et al. 2012, +-7) | toward |
| latent heat, W m-2 | 84.7 | 94.8 | -10.1 | 0.4 (every step) | FINDING | 88.0 (Stephens et al. 2012, +-10) | toward |

3. rain and water
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| rain, globe, mm/day | 2.937 | 3.289 | -0.352 | 0.016 (every step) | FINDING | 2.690 (GPCP) | toward |
| evaporation, globe, mm/day | 2.938 | 3.289 | -0.351 | 0.014 (every step) | FINDING | - |  |
| rain, sea, mm/day | 3.14 | 3.44 | -0.30 | 0.05 (snapshots) | FINDING | 2.91 (GPCP) | toward |
| rain, all land, mm/day | 2.41 | 2.89 | -0.48 | 0.14 (snapshots) | FINDING | 2.10 (GPCP) | toward |
| rain, driest class below 60 deg, mm/yr | 240 | 303 | -64 | 81 (snapshots) | within the range | 116 (GPCP) | toward |
| rain, India, June to August, mm/day | 16.6 | 15.3 | +1.4 | 4.8 (snapshots) | within the range | 8.8 (GPCP) | away |
| convective share | 0.635 | 0.140 | +0.495 | 0.012 (snapshots) | FINDING | - |  |
| runoff share of land rain | 0.296 | 0.293 | +0.003 | 0.017 (snapshots) | within the range | - |  |
Ratio to GPCP, step (before): rain globe 1.09 (1.22); rain sea 1.08 (1.18); rain land 1.14 (1.37); rain driest 2.06 (2.61); rain India 1.90 (1.74)

4. humidity
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| column humidity on rainless days, driest class | 0.382 | 0.323 | +0.060 | 0.024 (snapshots) | FINDING | - |  |
| humidity at 10 m, open sea, g/kg | 11.31 | 11.17 | +0.14 | - | range not known | - |  |
| humidity of the lowest level (60 m), g/kg | 10.98 | 10.75 | +0.23 | 0.03 (snapshots) | FINDING | - |  |
| humidity at 850 hPa, g/kg | 7.32 | 7.27 | +0.05 | 0.05 (snapshots) | within the range | 6.56 (ERA5) | away |
| temperature at 850 hPa, K | 281.00 | 281.32 | -0.32 | 0.07 (snapshots) | FINDING | 283.31 (ERA5) | away |
| sea surface minus air at 10 m, K | 1.55 | 0.99 | +0.56 | - | range not known | - |  |
| sea surface minus air at 2 m, K | 1.37 | 0.87 | +0.50 | 0.03 (snapshots) | FINDING | - |  |
| 10 m wind, m/s | 7.20 | 7.47 | -0.27 | - | range not known | - |  |

5. shape
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| zonal correlation of rain | 0.914 | 0.918 | -0.003 | 0.042 (snapshots) | within the range | 1.000 (GPCP) | away |
| map correlation of rain | 0.801 | 0.804 | -0.003 | 0.034 (snapshots) | within the range | 1.000 (GPCP) | away |
| rain belt, maximum, deg | 6.70 | 7.18 | -0.49 | 1.33 (snapshots) | within the range | 6.57 (GPCP) | toward |
| rain belt, centroid 20S-20N, deg | 1.69 | 1.96 | -0.27 | 0.42 (snapshots) | within the range | 0.76 (GPCP) | toward |
| jet, north, December to February, m/s | 40.8 | 38.9 | +1.9 | 4.5 (snapshots) | within the range | 41.8 (NCEP) | toward |
| its latitude, deg | 37.7 | 37.7 | +0.0 | 5.6 (snapshots) | within the range | 32.1 (NCEP) |  |
| jet, south, June to August, m/s | 44.7 | 44.6 | +0.1 | 4.1 (snapshots) | within the range | 40.2 (NCEP) | away |
| its latitude, deg | -34.9 | -34.9 | +0.0 | 2.8 (snapshots) | within the range | -29.3 (NCEP) |  |

6. net heat into the sea, down
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| open sea, W m-2 | 9.6 | 10.9 | -1.3 | - (two equal years: 0.5) | range not known | - |  |
| of it sunlight, W m-2 | 192.2 | 198.7 | -6.5 | - (two equal years: 0.1) | range not known | - |  |
| of it longwave, W m-2 | -64.4 | -64.7 | +0.3 | - (two equal years: 0.1) | range not known | - |  |
| of it melting of falling snow, W m-2 | -0.10 | -0.09 | -0.01 | - (two equal years: 0.00) | range not known | - |  |
| open sea, as a mean over the globe, W m-2 | 5.37 | 6.09 | -0.73 | - (two equal years: 0.26) | range not known | - |  |
| whole surface, globe, every step, W m-2 | 2.01 | 3.04 | -1.02 | 0.51 (every step) | FINDING | - |  |
| open sea 70S-60S, W m-2 | 19.0 | 18.8 | +0.2 | - (two equal years: 4.7) | range not known | - |  |
| open sea 60S-50S, W m-2 | 18.8 | 17.9 | +0.9 | - (two equal years: 0.0) | range not known | - |  |
| open sea 50S-40S, W m-2 | 1.0 | 5.8 | -4.8 | - (two equal years: 2.0) | range not known | - |  |
| open sea 40S-30S, W m-2 | -5.7 | -2.8 | -2.9 | - (two equal years: 0.2) | range not known | - |  |
| open sea 30S-20S, W m-2 | 10.9 | 11.6 | -0.7 | - (two equal years: 0.9) | range not known | - |  |
| open sea 20S-10S, W m-2 | 15.3 | 10.1 | +5.2 | - (two equal years: 0.1) | range not known | - |  |
| open sea 10S-0, W m-2 | 49.3 | 43.5 | +5.8 | - (two equal years: 0.3) | range not known | - |  |
| open sea 0-10N, W m-2 | 28.7 | 28.2 | +0.5 | - (two equal years: 0.7) | range not known | - |  |
| open sea 10N-20N, W m-2 | -10.0 | -3.3 | -6.6 | - (two equal years: 3.6) | range not known | - |  |
| open sea 20N-30N, W m-2 | -1.0 | -2.9 | +1.8 | - (two equal years: 6.3) | range not known | - |  |
| open sea 30N-40N, W m-2 | -15.0 | -2.8 | -12.2 | - (two equal years: 2.6) | range not known | - |  |
| open sea 40N-50N, W m-2 | -8.2 | 4.5 | -12.7 | - (two equal years: 0.5) | range not known | - |  |
| open sea 50N-60N, W m-2 | -19.2 | -22.3 | +3.1 | - (two equal years: 8.3) | range not known | - |  |
| open sea 60N-70N, W m-2 | -58.5 | -47.9 | -10.5 | - (two equal years: 6.1) | range not known | - |  |
| open sea 70N-80N, W m-2 | -61.8 | -39.2 | -22.5 | - (two equal years: 11.5) | range not known | - |  |

```
out/ladder/rain/ifs/years, years 8 and 9; in brackets: step 1, years 8 and 9

RULE, driest <60°
  rain 239.5 mm/yr (303.3; limits 210 and 266; every step 240.4)
  share of the excess that goes: 0.34 +- 0.17
  humidity on rainless days 0.382, rise +0.060 from 0.323 (limit 0.024); by year [0.386 0.379]
  VERDICT: Contributes

BESIDE IT, no weight in the verdict
  global rain 2.936 mm/day (3.287; limit 3.4: met)
  planetary_albedo: 0.296 (0.283)
  clear_sky_albedo: 0.151 (0.151)
  olr_W_m2: 237.322 (240.606)
  net_toa_W_m2: 2.412 (3.409)
  sw_cre_W_m2: -49.304 (-45.045)
  lw_cre_W_m2: 24.968 (23.103)
  total_cloud_cover: 0.569 (0.560)
  clwvi_kg_m2: 0.066 (0.055)
  pass (pass) planetary albedo 0.27-0.33
  pass (pass) OLR 228-250 W/m²
  pass (pass) net TOA within ±8 W/m²
  pass (pass) SW cloud radiative effect -30 to -60 W/m²
  pass (pass) LW cloud radiative effect +15 to +35 W/m²
  pass (pass) total cloud cover 0.5-0.75
  pass (pass) cloud maxima in the ITCZ and storm tracks, subtropical minima
  pass (pass) energy closure (atmosphere) within 0.5 W/m²
  water closure 1.3e-06 mm/day, energy closure 0.015 W/m2
  20S-20N outgoing longwave: 254.58 (260.81), change -6.24 W m-2; the control's two years differ by 0.11; the time step does +3.0
  20S-20N clear-sky longwave: 280.81 (283.57), change -2.76 W m-2; the control's two years differ by 0.06; the time step does +1.5
  20S-20N absorbed sunlight: 300.10 (308.02), change -7.92 W m-2; the control's two years differ by 0.34; the time step does +2.7
  20S-20N rain: 4.08 (4.48), change -0.40 mm/day; the control's two years differ by 0.07
  20S-20N convective rain: 2.98 (0.79), change +2.19 mm/day; the control's two years differ by 0.01
  20S-20N evaporation: 4.03 (4.52), change -0.49 mm/day; the control's two years differ by 0.04

REGIONS [mm/yr]: rain | GPCP | abs. ln(rain/GPCP) | formed large-scale, evaporated on the way, convective, evaporation at the ground | rainless humidity | tas, T of the boundary layer, of the layer above [K]
  driest: 207 | 114 | 0.60 | 272, 189 (69%), 124, 199 | 0.467 | 274.84, 273.92, 264.80
     step 1: 251 | 114 | 0.79 | 232, 0 (0%), 19, 260 | 0.437 | 274.83, 274.02, 264.80
  driest <60°: 240 | 116 | 0.72 | 340, 273 (80%), 173, 274 | 0.382 | 293.66, 290.34, 277.94
     step 1: 303 | 116 | 0.96 | 282, 0 (0%), 21, 364 | 0.323 | 293.51, 290.41, 277.87
  dry: 523 | 371 | 0.34 | 552, 308 (56%), 280, 410 | 0.479 | 276.97, 274.97, 265.59
     step 1: 620 | 371 | 0.51 | 519, 0 (0%), 100, 513 | 0.424 | 276.94, 275.05, 265.44
  dry <60°: 522 | 380 | 0.32 | 582, 380 (65%), 321, 468 | 0.446 | 284.60, 281.89, 270.93
     step 1: 654 | 380 | 0.54 | 552, 0 (0%), 101, 609 | 0.374 | 284.54, 282.00, 270.75
  rest: 1284 | 1182 | 0.08 | 880, 497 (56%), 902, 904 | 0.511 | 287.75, 284.88, 274.52
     step 1: 1541 | 1182 | 0.26 | 1109, 0 (0%), 429, 1046 | 0.441 | 287.71, 285.07, 274.50
  Sahara: 33 | 55 | 0.51 | 184, 175 (95%), 27, 46 | 0.330 | 299.49, 295.91, 282.55
     step 1: 188 | 55 | 1.24 | 185, 0 (0%), 2, 196 | 0.299 | 298.73, 295.40, 282.28
  Arabia: 435 | 93 | 1.54 | 412, 345 (84%), 377, 440 | 0.417 | 299.11, 295.33, 282.42
     step 1: 292 | 93 | 1.15 | 280, 0 (0%), 13, 420 | 0.317 | 300.55, 296.98, 283.39
  central Asia: 478 | 291 | 0.50 | 549, 372 (68%), 296, 411 | 0.432 | 283.37, 281.05, 269.96
     step 1: 554 | 291 | 0.64 | 511, 0 (0%), 46, 496 | 0.376 | 283.22, 280.95, 269.55
  Australia: 146 | 314 | 0.76 | 335, 299 (89%), 107, 161 | 0.371 | 296.12, 292.60, 280.42
     step 1: 417 | 314 | 0.28 | 391, 0 (0%), 32, 429 | 0.307 | 295.03, 291.80, 279.84
  SW US: 328 | 307 | 0.06 | 381, 239 (63%), 182, 333 | 0.355 | 286.07, 283.01, 271.80
     step 1: 385 | 307 | 0.22 | 348, 0 (0%), 36, 425 | 0.310 | 285.56, 282.62, 271.32
  southern Africa: 312 | 395 | 0.24 | 350, 280 (80%), 257, 348 | 0.409 | 293.55, 290.36, 278.12
     step 1: 360 | 395 | 0.09 | 333, 0 (0%), 28, 388 | 0.357 | 294.06, 290.92, 278.50
  all land: 880 | 769 | 0.14 | 675, 388 (57%), 594, 640 | 0.489 | 282.53, 280.27, 270.40
     step 1: 1055 | 769 | 0.32 | 787, 0 (0%), 266, 757 | 0.436 | 282.50, 280.42, 270.36
  globe: 1072 | 983 | 0.09 | 911, 520 (57%), 681, 1073 | 0.473 | 287.62, 284.17, 274.13
     step 1: 1201 | 983 | 0.20 | 1033, 0 (0%), 169, 1201 | 0.416 | 287.94, 284.67, 274.25
```
