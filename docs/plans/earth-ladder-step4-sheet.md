# out/ladder/snow/years, years [8], commit 6c938a54a26a
beside out/ladder/sea/years, years [8], commit 2f0b206c6131

## A. Must hold
| | step | before |
|---|---|---|
| exit code 0 | met (0) | met (0) |
| no abort (steps in a row above the limit) | met (0 of 24) | met (0 of 24) |
| no non-finite value | met (none) | met (none) |
| energy closure of the air <= 0.5 W m-2 | met (0.017) | met (0.019) |
| water closure <= 1e-3 mm/day | met (6.0e-07) | met (4.5e-07) |
| humidity fixer <= 1 % per day | met (0.130) | met (0.130) |
| storm index G <= 2.0 | met (1.60) | met (1.44) |
| spectral Courant number < 1 | met (0.750) | met (0.732) |
| vertical Courant number < 1 | met (0.713) | met (0.709) |

A: all met

## B. Differences to the step before, not to be read against limits
(35 stations)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| outgoing longwave, W m-2 | 240.3 | 240.5 | -0.2 | 0.4 (snapshots) | within the range | 240.4 (CERES) | toward |
| albedo | 0.2830 | 0.2825 | +0.0005 | 0.0022 (snapshots) | within the range | 0.2907 (CERES) | toward |
| net balance at the top, down, W m-2 | 3.38 | 3.36 | +0.03 | 0.39 (every step) | within the range | 1.02 (CERES) | away |
| shortwave cloud effect, W m-2 | -45.0 | -45.0 | -0.0 | 0.6 (snapshots) | within the range | -45.2 (CERES) | toward |
| longwave cloud effect, W m-2 | 23.1 | 23.2 | -0.1 | 0.1 (snapshots) | within the range | 25.8 (CERES) | away |
| cloud cover | 0.561 | 0.561 | +0.001 | 0.004 (snapshots) | within the range | 0.674 (CERES) | toward |
| low cloud | 0.357 | 0.356 | +0.002 | 0.003 (snapshots) | within the range | - |  |
| middle cloud | 0.191 | 0.190 | +0.000 | 0.002 (snapshots) | within the range | - |  |
| high cloud | 0.366 | 0.366 | -0.001 | 0.005 (snapshots) | within the range | - |  |
| cloud water and ice, g m-2 | 55.0 | 55.1 | -0.1 | 0.5 (snapshots) | within the range | - |  |
| liquid (snapshots), g m-2 | 33.7 | 33.7 | -0.1 | 0.5 (snapshots) | within the range | - |  |
| ice (snapshots), g m-2 | 21.5 | 21.6 | -0.1 | 0.2 (snapshots) | within the range | - |  |
| 2 m temperature over land, year, K | 282.36 | 282.54 | -0.18 | 0.42 (snapshots) | within the range | 281.50 (station maps, at their own height) | toward |
| the same, local summer, K | 290.71 | 290.71 | +0.01 | 0.60 (snapshots) | within the range | 290.56 (as above) | away |
| the same, local winter, K | 274.51 | 274.89 | -0.38 | 0.90 (snapshots) | within the range | 272.66 (as above) | toward |
| stations, mean of daily maximum and minimum, degC | 13.38 | 13.71 | -0.33 | - (two equal years: 0.10) | range not known | 14.53 (ISD) | away |
| stations, daily maximum, degC | 17.11 | 17.48 | -0.37 | - (two equal years: 0.13) | range not known | 19.70 (ISD) | away |
| stations, daily minimum, degC | 9.65 | 9.95 | -0.30 | - (two equal years: 0.06) | range not known | 9.36 (ISD) | toward |
| stations, daily range, K | 7.46 | 7.53 | -0.07 | - (two equal years: 0.08) | range not known | 10.34 (ISD) | away |
| snow cover, northern hemisphere, February, Mkm2 | 28.0 | 28.0 | +0.1 | 3.6 (snapshots) | within the range | 46.3 (reference map) | toward |
| the same, August, Mkm2 | 1.6 | 1.6 | +0.0 | 0.1 (snapshots) | within the range | 4.3 (reference map) | toward |
| sea ice, north, year (prescribed), Mkm2 | 10.15 | 10.15 | +0.00 | 0.07 (snapshots) | within the range | - |  |
| sea ice, south, year (prescribed), Mkm2 | 11.04 | 11.04 | +0.00 | 0.07 (snapshots) | within the range | - |  |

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
| sensible, open sea, W m-2 | 5.5 | 5.2 | +0.3 | - (two equal years: 0.1) | range not known | - |  |
| latent, open sea, W m-2 | 116.0 | 117.4 | -1.4 | - (two equal years: 0.5) | range not known | - |  |
| sensible, open sea 60S-60N, cells with NOCS, W m-2 | 5.3 | 5.1 | +0.3 | - (two equal years: 0.1) | range not known | 10.8 (NOCS, same cells) | toward |
| latent, open sea 60S-60N, cells with NOCS, W m-2 | 117.0 | 118.5 | -1.5 | - (two equal years: 0.5) | range not known | 105.7 (NOCS, same cells) | toward |
| sensible, open sea 60S-40S, cells with NOCS, W m-2 | -12.7 | -11.9 | -0.8 | - (two equal years: 0.2) | range not known | 9.0 (NOCS, same cells) | away |
| latent, open sea 60S-40S, cells with NOCS, W m-2 | 76.8 | 76.8 | -0.0 | - (two equal years: 1.3) | range not known | 47.1 (NOCS, same cells) | toward |
| sensible, open sea 40S-20S, cells with NOCS, W m-2 | 12.3 | 11.4 | +0.8 | - (two equal years: 0.3) | range not known | 12.2 (NOCS, same cells) | toward |
| latent, open sea 40S-20S, cells with NOCS, W m-2 | 118.1 | 120.4 | -2.4 | - (two equal years: 0.3) | range not known | 114.4 (NOCS, same cells) | toward |
| sensible, open sea 20S-20N, cells with NOCS, W m-2 | 8.3 | 7.8 | +0.5 | - (two equal years: 0.4) | range not known | 9.8 (NOCS, same cells) | toward |
| latent, open sea 20S-20N, cells with NOCS, W m-2 | 140.1 | 142.1 | -1.9 | - (two equal years: 0.6) | range not known | 133.0 (NOCS, same cells) | toward |
| sensible, open sea 20N-40N, cells with NOCS, W m-2 | 13.7 | 13.1 | +0.6 | - (two equal years: 0.7) | range not known | 13.2 (NOCS, same cells) | away |
| latent, open sea 20N-40N, cells with NOCS, W m-2 | 128.3 | 129.2 | -0.9 | - (two equal years: 3.7) | range not known | 123.9 (NOCS, same cells) | toward |
| sensible, open sea 40N-60N, cells with NOCS, W m-2 | 3.2 | 3.4 | -0.1 | - (two equal years: 1.0) | range not known | 12.2 (NOCS, same cells) | away |
| latent, open sea 40N-60N, cells with NOCS, W m-2 | 77.5 | 79.3 | -1.8 | - (two equal years: 0.6) | range not known | 59.5 (NOCS, same cells) | toward |
| sensible, land, W m-2 | 20.7 | 21.6 | -0.9 | - (two equal years: 1.5) | range not known | 48.3 (CERES minus X-BASE) | away |
| latent, land, W m-2 | 60.5 | 59.8 | +0.6 | - (two equal years: 1.7) | range not known | 38.7 (X-BASE, at most the rain) | away |
| evaporative fraction of land | 0.745 | 0.735 | +0.010 | - (two equal years: 0.019) | range not known | 0.445 (X-BASE, CERES) | away |

2. heat budget of the air
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| net longwave loss, W m-2 | 174.7 | 175.0 | -0.3 | - (two equal years: 0.0) | range not known | 187.9 (Stephens et al. 2012, +-12.5) | away |
| sunlight absorbed, W m-2 | 71.4 | 71.5 | -0.0 | - (two equal years: 0.0) | range not known | 75.0 (Stephens et al. 2012, +-10) | away |
| sensible heat, W m-2 | 8.2 | 8.1 | +0.1 | - (two equal years: 0.3) | range not known | 24.0 (Stephens et al. 2012, +-7) | toward |
| latent heat, W m-2 | 93.9 | 94.6 | -0.7 | 0.4 (every step) | marginal | 88.0 (Stephens et al. 2012, +-10) | toward |

3. rain and water
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| rain, globe, mm/day | 3.259 | 3.281 | -0.022 | 0.016 (every step) | marginal | 2.690 (GPCP) | toward |
| evaporation, globe, mm/day | 3.258 | 3.281 | -0.023 | 0.014 (every step) | marginal | - |  |
| rain, sea, mm/day | 3.40 | 3.44 | -0.04 | 0.05 (snapshots) | within the range | 2.91 (GPCP) | toward |
| rain, all land, mm/day | 2.90 | 2.86 | +0.04 | 0.14 (snapshots) | within the range | 2.10 (GPCP) | away |
| rain, driest class below 60 deg, mm/yr | 340 | 306 | +34 | 81 (snapshots) | within the range | 116 (GPCP) | away |
| rain, India, June to August, mm/day | 16.9 | 14.3 | +2.6 | 4.8 (snapshots) | within the range | 8.8 (GPCP) | away |
| convective share | 0.147 | 0.141 | +0.006 | 0.012 (snapshots) | within the range | - |  |
| runoff share of land rain | 0.290 | 0.288 | +0.002 | 0.017 (snapshots) | within the range | - |  |
Ratio to GPCP, step (before): rain globe 1.21 (1.22); rain sea 1.17 (1.18); rain land 1.38 (1.36); rain driest 2.93 (2.64); rain India 1.92 (1.63)

4. humidity
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| column humidity on rainless days, driest class | 0.327 | 0.320 | +0.007 | 0.024 (snapshots) | within the range | - |  |
| humidity at 10 m, open sea, g/kg | 11.16 | 11.17 | -0.01 | - | range not known | - |  |
| humidity of the lowest level (60 m), g/kg | 10.74 | 10.75 | -0.01 | 0.03 (snapshots) | within the range | - |  |
| humidity at 850 hPa, g/kg | 7.24 | 7.27 | -0.02 | 0.05 (snapshots) | within the range | 6.56 (ERA5) | toward |
| temperature at 850 hPa, K | 281.24 | 281.32 | -0.08 | 0.07 (snapshots) | marginal | 283.31 (ERA5) | away |
| sea surface minus air at 10 m, K | 1.04 | 1.00 | +0.04 | - | range not known | - |  |
| sea surface minus air at 2 m, K | 0.91 | 0.88 | +0.03 | 0.03 (snapshots) | marginal | - |  |
| 10 m wind, m/s | 7.36 | 7.43 | -0.07 | - | range not known | - |  |

5. shape
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| zonal correlation of rain | 0.924 | 0.926 | -0.002 | 0.042 (snapshots) | within the range | 1.000 (GPCP) | away |
| map correlation of rain | 0.805 | 0.795 | +0.010 | 0.034 (snapshots) | within the range | 1.000 (GPCP) | toward |
| rain belt, maximum, deg | 7.19 | 7.10 | +0.10 | 1.33 (snapshots) | within the range | 6.57 (GPCP) | away |
| rain belt, centroid 20S-20N, deg | 1.89 | 2.00 | -0.10 | 0.42 (snapshots) | within the range | 0.76 (GPCP) | toward |
| jet, north, December to February, m/s | 35.3 | 36.7 | -1.4 | 4.5 (snapshots) | within the range | 41.8 (NCEP) | away |
| its latitude, deg | 37.7 | 37.7 | +0.0 | 5.6 (snapshots) | within the range | 32.1 (NCEP) |  |
| jet, south, June to August, m/s | 43.3 | 44.7 | -1.4 | 4.1 (snapshots) | within the range | 40.2 (NCEP) | toward |
| its latitude, deg | -34.9 | -34.9 | +0.0 | 2.8 (snapshots) | within the range | -29.3 (NCEP) |  |

6. net heat into the sea, down
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| open sea, W m-2 | 12.3 | 11.2 | +1.1 | - (two equal years: 0.5) | range not known | - |  |
| of it sunlight, W m-2 | 199.1 | 198.7 | +0.4 | - (two equal years: 0.1) | range not known | - |  |
| of it longwave, W m-2 | -65.3 | -64.8 | -0.5 | - (two equal years: 0.1) | range not known | - |  |
| of it melting of falling snow, W m-2 | -0.09 | -0.09 | +0.00 | - (two equal years: 0.00) | range not known | - |  |
| open sea, as a mean over the globe, W m-2 | 6.87 | 6.27 | +0.60 | - (two equal years: 0.26) | range not known | - |  |
| whole surface, globe, every step, W m-2 | 3.52 | 3.25 | +0.27 | 0.51 (every step) | within the range | - |  |
| open sea 70S-60S, W m-2 | 16.9 | 17.4 | -0.5 | - (two equal years: 4.7) | range not known | - |  |
| open sea 60S-50S, W m-2 | 17.7 | 18.3 | -0.6 | - (two equal years: 0.0) | range not known | - |  |
| open sea 50S-40S, W m-2 | 7.1 | 6.1 | +1.0 | - (two equal years: 2.0) | range not known | - |  |
| open sea 40S-30S, W m-2 | 1.4 | -4.0 | +5.4 | - (two equal years: 0.2) | range not known | - |  |
| open sea 30S-20S, W m-2 | 9.5 | 10.6 | -1.1 | - (two equal years: 0.9) | range not known | - |  |
| open sea 20S-10S, W m-2 | 11.3 | 12.8 | -1.4 | - (two equal years: 0.1) | range not known | - |  |
| open sea 10S-0, W m-2 | 45.1 | 43.9 | +1.1 | - (two equal years: 0.3) | range not known | - |  |
| open sea 0-10N, W m-2 | 29.7 | 26.8 | +2.9 | - (two equal years: 0.7) | range not known | - |  |
| open sea 10N-20N, W m-2 | -0.5 | -1.9 | +1.4 | - (two equal years: 3.6) | range not known | - |  |
| open sea 20N-30N, W m-2 | 1.0 | 2.1 | -1.1 | - (two equal years: 6.3) | range not known | - |  |
| open sea 30N-40N, W m-2 | -0.0 | -3.4 | +3.3 | - (two equal years: 2.6) | range not known | - |  |
| open sea 40N-50N, W m-2 | 8.4 | 5.1 | +3.3 | - (two equal years: 0.5) | range not known | - |  |
| open sea 50N-60N, W m-2 | -22.1 | -25.1 | +3.0 | - (two equal years: 8.3) | range not known | - |  |
| open sea 60N-70N, W m-2 | -67.5 | -60.2 | -7.3 | - (two equal years: 6.1) | range not known | - |  |
| open sea 70N-80N, W m-2 | -63.1 | -44.4 | -18.7 | - (two equal years: 11.5) | range not known | - |  |

## D. Ice sheets and snow
The run's own words on its snow: smooth; trees from [surface.land] forest

1. heat at the ground (up; longwave down)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| sensible, Greenland, year, W m-2 | -21.7 | -28.2 | +6.5 | - (two equal years: 1.9) | range not known | - |  |
| sensible, Greenland, dark half-year, W m-2 | -30.5 | -39.4 | +8.9 | - (two equal years: 7.3) | range not known | - |  |
| sensible, Antarctica, year, W m-2 | -31.3 | -34.9 | +3.6 | - (two equal years: 0.2) | range not known | - |  |
| sensible, Antarctica, dark half-year, W m-2 | -42.6 | -46.5 | +3.9 | - (two equal years: 0.2) | range not known | - |  |
| sensible, open land N of 50N, year, W m-2 | -17.2 | -18.6 | +1.4 | - (two equal years: 2.6) | range not known | - |  |
| sensible, open land N of 50N, dark half-year, W m-2 | -37.8 | -42.1 | +4.3 | - (two equal years: 3.3) | range not known | - |  |
| sensible, forest N of 50N, year, W m-2 | -22.8 | -21.6 | -1.2 | - (two equal years: 1.8) | range not known | - |  |
| sensible, forest N of 50N, dark half-year, W m-2 | -44.2 | -43.2 | -1.0 | - (two equal years: 0.5) | range not known | - |  |
| sensible, all land, year, W m-2 | 15.4 | 15.8 | -0.4 | - (two equal years: 1.3) | range not known | - |  |
| latent, Greenland, year, W m-2 | 2.7 | 5.6 | -2.9 | - (two equal years: 1.3) | range not known | - |  |
| latent, Greenland, dark half-year, W m-2 | 1.0 | 4.7 | -3.7 | - (two equal years: 3.6) | range not known | - |  |
| latent, Antarctica, year, W m-2 | 1.0 | 2.3 | -1.3 | - (two equal years: 0.2) | range not known | - |  |
| latent, Antarctica, dark half-year, W m-2 | 0.3 | 1.5 | -1.2 | - (two equal years: 0.1) | range not known | - |  |
| latent, open land N of 50N, year, W m-2 | 49.6 | 51.4 | -1.7 | - (two equal years: 3.5) | range not known | - |  |
| latent, open land N of 50N, dark half-year, W m-2 | 25.2 | 28.3 | -3.1 | - (two equal years: 3.8) | range not known | - |  |
| latent, forest N of 50N, year, W m-2 | 54.7 | 54.4 | +0.2 | - (two equal years: 2.7) | range not known | - |  |
| latent, forest N of 50N, dark half-year, W m-2 | 27.0 | 27.1 | -0.0 | - (two equal years: 0.1) | range not known | - |  |
| latent, all land, year, W m-2 | 54.2 | 53.9 | +0.4 | - (two equal years: 1.5) | range not known | - |  |
| net longwave, Greenland, year, W m-2 | -37.7 | -42.5 | +4.8 | - (two equal years: 0.5) | range not known | - |  |
| net longwave, Greenland, dark half-year, W m-2 | -35.8 | -41.4 | +5.6 | - (two equal years: 1.0) | range not known | - |  |
| net longwave, Antarctica, year, W m-2 | -55.4 | -57.0 | +1.6 | - (two equal years: 0.8) | range not known | - |  |
| net longwave, Antarctica, dark half-year, W m-2 | -48.7 | -49.8 | +1.1 | - (two equal years: 0.3) | range not known | - |  |
| net longwave, open land N of 50N, year, W m-2 | -51.3 | -52.4 | +1.1 | - (two equal years: 0.8) | range not known | - |  |
| net longwave, open land N of 50N, dark half-year, W m-2 | -46.0 | -46.2 | +0.2 | - (two equal years: 1.6) | range not known | - |  |
| net longwave, forest N of 50N, year, W m-2 | -50.0 | -49.6 | -0.4 | - (two equal years: 0.4) | range not known | - |  |
| net longwave, forest N of 50N, dark half-year, W m-2 | -44.5 | -43.9 | -0.7 | - (two equal years: 0.3) | range not known | - |  |
| net longwave, all land, year, W m-2 | -70.8 | -71.7 | +0.8 | - (two equal years: 1.3) | range not known | - |  |
| outgoing longwave at the top, Greenland, year, W m-2 | 175.1 | 176.0 | -0.9 | 2.3 (snapshots) | within the range | - |  |
| outgoing longwave at the top, Greenland, dark half-year, W m-2 | 163.5 | 164.7 | -1.2 | 3.6 (snapshots) | within the range | - |  |
| outgoing longwave at the top, Antarctica, year, W m-2 | 149.5 | 152.6 | -3.1 | 2.6 (snapshots) | marginal | - |  |
| outgoing longwave at the top, Antarctica, dark half-year, W m-2 | 135.8 | 141.3 | -5.6 | 3.1 (snapshots) | marginal | - |  |

2. skin and air
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| skin, Greenland, year, K | 252.63 | 252.26 | +0.37 | 2.48 (snapshots) | within the range | - |  |
| skin, Greenland, dark half-year, K | 245.13 | 245.23 | -0.10 | 3.33 (snapshots) | within the range | - |  |
| skin, Antarctica, year, K | 232.58 | 234.71 | -2.13 | 1.46 (snapshots) | FINDING | - |  |
| skin, Antarctica, dark half-year, K | 224.68 | 228.30 | -3.62 | 2.12 (snapshots) | marginal | - |  |
| skin, open land N of 50N, year, K | 272.84 | 273.16 | -0.32 | 1.76 (snapshots) | within the range | - |  |
| skin, open land N of 50N, dark half-year, K | 263.74 | 264.17 | -0.43 | 2.88 (snapshots) | within the range | - |  |
| skin, forest N of 50N, year, K | 272.14 | 272.23 | -0.08 | 0.66 (snapshots) | within the range | - |  |
| skin, forest N of 50N, dark half-year, K | 262.61 | 262.90 | -0.29 | 1.04 (snapshots) | within the range | - |  |
| skin, all land, year, K | 281.58 | 281.91 | -0.33 | 0.57 (snapshots) | within the range | - |  |
| 2 m, Greenland, year, K | 254.21 | 253.22 | +0.99 | 2.49 (snapshots) | within the range | - |  |
| 2 m, Greenland, dark half-year, K | 247.20 | 246.45 | +0.74 | 3.30 (snapshots) | within the range | - |  |
| 2 m, Antarctica, year, K | 234.53 | 235.74 | -1.21 | 1.44 (snapshots) | within the range | - |  |
| 2 m, Antarctica, dark half-year, K | 227.15 | 229.58 | -2.42 | 2.13 (snapshots) | marginal | - |  |
| 2 m, open land N of 50N, year, K | 273.43 | 273.54 | -0.11 | 1.75 (snapshots) | within the range | - |  |
| 2 m, open land N of 50N, dark half-year, K | 264.88 | 265.01 | -0.13 | 2.89 (snapshots) | within the range | - |  |
| 2 m, forest N of 50N, year, K | 272.67 | 272.67 | +0.00 | 0.69 (snapshots) | within the range | - |  |
| 2 m, forest N of 50N, dark half-year, K | 263.60 | 263.77 | -0.17 | 1.08 (snapshots) | within the range | - |  |
| 2 m, all land, year, K | 281.48 | 281.66 | -0.18 | 0.53 (snapshots) | within the range | - |  |
| skin minus 2 m, Greenland, year, K | -1.58 | -0.96 | -0.62 | 0.02 (snapshots) | FINDING | - |  |
| skin minus 2 m, Greenland, dark half-year, K | -2.06 | -1.22 | -0.85 | 0.10 (snapshots) | FINDING | - |  |
| skin minus 2 m, Antarctica, year, K | -1.95 | -1.03 | -0.92 | 0.05 (snapshots) | FINDING | - |  |
| skin minus 2 m, Antarctica, dark half-year, K | -2.47 | -1.28 | -1.19 | 0.03 (snapshots) | FINDING | - |  |
| skin minus 2 m, open land N of 50N, year, K | -0.59 | -0.38 | -0.21 | 0.07 (snapshots) | FINDING | - |  |
| skin minus 2 m, open land N of 50N, dark half-year, K | -1.14 | -0.85 | -0.30 | 0.02 (snapshots) | FINDING | - |  |
| skin minus 2 m, forest N of 50N, year, K | -0.53 | -0.44 | -0.09 | 0.06 (snapshots) | marginal | - |  |
| skin minus 2 m, forest N of 50N, dark half-year, K | -0.98 | -0.86 | -0.12 | 0.08 (snapshots) | marginal | - |  |
| skin minus 2 m, all land, year, K | 0.10 | 0.25 | -0.14 | 0.05 (snapshots) | FINDING | - |  |
| share of snow snapshots with the lowest level more than 5 K warmer than the skin, Greenland | 0.514 | 0.405 | +0.109 | 0.062 (snapshots) | marginal | - |  |
| share of snow snapshots with the lowest level more than 5 K warmer than the skin, Antarctica | 0.473 | 0.311 | +0.162 | 0.021 (snapshots) | FINDING | - |  |
| share of snow snapshots with the lowest level more than 5 K warmer than the skin, open land N of 50N | 0.220 | 0.125 | +0.094 | 0.075 (snapshots) | marginal | - |  |
| share of snow snapshots with the lowest level more than 5 K warmer than the skin, forest N of 50N | 0.124 | 0.101 | +0.023 | 0.015 (snapshots) | marginal | - |  |
| share of snow snapshots with the lowest level more than 5 K warmer than the skin, all land | 0.326 | 0.237 | +0.089 | 0.022 (snapshots) | FINDING | - |  |

3. wind and stress on the ice
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| 10 m wind, Greenland, year, m/s | 4.95 | 3.04 | +1.92 | - (two equal years: 0.23) | range not known | - |  |
| 10 m wind, Greenland, dark half-year, m/s | 5.63 | 3.55 | +2.07 | - (two equal years: 0.80) | range not known | - |  |
| 10 m wind, Antarctica, year, m/s | 6.58 | 3.89 | +2.69 | - (two equal years: 0.01) | range not known | - |  |
| 10 m wind, Antarctica, dark half-year, m/s | 7.34 | 4.40 | +2.94 | - (two equal years: 0.01) | range not known | - |  |
| stress, Greenland, year, mN m-2 | 62.1 | 93.7 | -31.6 | - (two equal years: 4.5) | range not known | - |  |
| stress, Greenland, dark half-year, mN m-2 | 73.9 | 118.7 | -44.7 | - (two equal years: 22.3) | range not known | - |  |
| stress, Antarctica, year, mN m-2 | 113.8 | 158.7 | -44.9 | - (two equal years: 1.0) | range not known | - |  |
| stress, Antarctica, dark half-year, mN m-2 | 140.6 | 202.7 | -62.2 | - (two equal years: 1.5) | range not known | - |  |

4. snow on land north of 50 N without Greenland
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| snow, Jan, kg m-2 | 37.9 | 37.1 | +0.8 | 7.4 (snapshots) | within the range | - |  |
| snow, Feb, kg m-2 | 50.3 | 49.2 | +1.0 | 5.7 (snapshots) | within the range | - |  |
| snow, Mar, kg m-2 | 56.8 | 58.9 | -2.1 | 6.5 (snapshots) | within the range | - |  |
| snow, Apr, kg m-2 | 51.4 | 54.3 | -2.9 | 7.3 (snapshots) | within the range | - |  |
| snow, May, kg m-2 | 29.6 | 24.5 | +5.1 | 15.7 (snapshots) | within the range | - |  |
| snow, Jun, kg m-2 | 4.7 | 0.4 | +4.2 | 5.0 (snapshots) | within the range | - |  |
| snow, Jul, kg m-2 | 0.0 | 0.0 | +0.0 | 0.0 (snapshots) | within the range | - |  |
| snow, Aug, kg m-2 | 0.0 | 0.0 | +0.0 | 0.0 (snapshots) | within the range | - |  |
| snow, Sep, kg m-2 | 0.0 | 0.1 | -0.1 | 0.1 (snapshots) | marginal | - |  |
| snow, Oct, kg m-2 | 3.3 | 2.2 | +1.1 | 1.3 (snapshots) | within the range | - |  |
| snow, Nov, kg m-2 | 12.1 | 9.6 | +2.5 | 1.6 (snapshots) | marginal | - |  |
| snow, Dec, kg m-2 | 25.8 | 20.4 | +5.4 | 6.4 (snapshots) | within the range | - |  |
| cover, Jan | 0.659 | 0.621 | +0.039 | 0.096 (snapshots) | within the range | - |  |
| cover, Feb | 0.656 | 0.652 | +0.004 | 0.090 (snapshots) | within the range | - |  |
| cover, Mar | 0.643 | 0.643 | +0.001 | 0.120 (snapshots) | within the range | - |  |
| cover, Apr | 0.518 | 0.571 | -0.053 | 0.054 (snapshots) | within the range | - |  |
| cover, May | 0.306 | 0.312 | -0.006 | 0.087 (snapshots) | within the range | - |  |
| cover, Jun | 0.081 | 0.015 | +0.066 | 0.110 (snapshots) | within the range | - |  |
| cover, Jul | 0.000 | 0.000 | +0.000 | 0.000 (snapshots) | within the range | - |  |
| cover, Aug | 0.000 | 0.000 | +0.000 | 0.001 (snapshots) | within the range | - |  |
| cover, Sep | 0.004 | 0.014 | -0.010 | 0.007 (snapshots) | marginal | - |  |
| cover, Oct | 0.189 | 0.148 | +0.041 | 0.061 (snapshots) | within the range | - |  |
| cover, Nov | 0.427 | 0.393 | +0.034 | 0.074 (snapshots) | within the range | - |  |
| cover, Dec | 0.608 | 0.547 | +0.061 | 0.128 (snapshots) | within the range | - |  |
| cover falls below half of February's, day of the year | 125.8 | 130.2 | -4.4 | 9.1 (snapshots) | within the range | - |  |

6. coastal cells (land and water in the cell); no prediction
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| stress, whole cell, N of 50N, mN m-2 | 91.2 | 100.9 | -9.7 | - (two equal years: 4.6) | range not known | - |  |
| sensible, whole cell, N of 50N, W m-2 | -7.0 | -7.8 | +0.8 | - (two equal years: 1.8) | range not known | - |  |
| latent, whole cell, N of 50N, W m-2 | 38.9 | 39.2 | -0.3 | - (two equal years: 1.2) | range not known | - |  |
| stress, whole cell, round Antarctica, mN m-2 | 158.1 | 192.1 | -34.0 | - (two equal years: 0.8) | range not known | - |  |
| sensible, whole cell, round Antarctica, W m-2 | -4.2 | -9.2 | +5.0 | - (two equal years: 0.5) | range not known | - |  |
| latent, whole cell, round Antarctica, W m-2 | 17.0 | 17.8 | -0.8 | - (two equal years: 0.0) | range not known | - |  |
Stress on the water alone, N of 50N: 60.6 mN m-2; the year before did not save it: no change can be given
Stress on the water alone, round Antarctica: 167.2 mN m-2; the year before did not save it: no change can be given

The prediction. Sensible heat, W m-2; r = change / prediction (option) [mean of the coefficients; burial by depth]
- Greenland: +6.5 against +15.0, r = 0.43 +- 0.14 [0.44; 0.53]: the air makes up part of it; latent -2.9 against -2.8; skin +0.37 K against -3.01 K
- Antarctica: +3.6 against +16.5, r = 0.22 +- 0.01 [0.22; 0.33]: the air makes up most of it; latent -1.3 against -1.6; skin -2.13 K against -4.52 K
- open land N of 50N: +1.4 against +5.1, r = 0.27 +- 0.75 [0.33; 1.40]: not to be told from the weather; latent -1.7 against -2.6; skin -0.32 K against -0.49 K
- forest N of 50N: -1.2 against +2.1, r = -0.59 [-0.95; -3.10]: not read by r; latent +0.2 against -1.3; skin -0.08 K against -0.13 K
- all land: -0.4 against +2.7, r = -0.15 [-0.17; -0.29]: not read by r; latent +0.4 against -0.7; skin -0.33 K against -0.55 K

Sensible heat by month, change (predicted)
- Greenland: Jan +8.6 (+22.6), Feb -0.6 (+14.2), Mar +4.2 (+21.8), Apr +12.1 (+13.8), May +1.0 (+8.1), Jun +3.3 (+7.0), Jul +2.6 (+5.9), Aug +1.7 (+7.3), Sep +4.0 (+13.4), Oct +9.3 (+19.1), Nov +20.9 (+17.2), Dec +11.0 (+29.1)
- Antarctica: Jan +1.2 (+7.6), Feb +3.6 (+12.5), Mar +4.8 (+17.9), Apr +9.0 (+21.1), May +2.0 (+19.7), Jun +6.1 (+21.6), Jul +1.2 (+23.6), Aug +5.3 (+20.8), Sep -0.3 (+17.8), Oct +7.3 (+17.6), Nov +3.0 (+10.6), Dec +0.1 (+6.9)
- open land N of 50N: Jan +6.6 (+13.5), Feb -4.2 (+11.7), Mar +1.1 (+6.3), Apr -0.1 (+5.0), May -0.2 (+3.9), Jun -0.2 (+0.1), Jul -16.8 (+0.0), Aug -5.3 (+0.0), Sep +13.7 (+0.6), Oct +6.2 (+2.0), Nov +4.2 (+7.1), Dec +11.8 (+11.3)

Signs foreseen, no numbers
- 2 m temperature over land in winter colder: -0.38, met
- less outgoing longwave over Greenland: -0.87, met; two equal years differ by as much
- less outgoing longwave over Antarctica: -3.11, met
- snow stays longer: -4.37, not met; two equal years differ by as much
- stronger 10 m wind over Greenland: +1.92, met
- stronger 10 m wind over Antarctica: +2.69, met

5. Summit and South Pole: tools/polar_station_reading.py

```
summit: dark hours of the model by month 720 530 371 195 3 0 0 115 318 476 669 730
  wind check, model 2.76 m/s against 6.14 to 6.78: too low; the heat here gives no verdict on the roughness
  heat                 measured   17.69 (16.51 to 19.24; years 19.24 17.31 16.51; dark covered >= 0.56); model   29.54 ->   23.03: no verdict (wind)
  heat, eddy alone     measured     nan (nan to nan; years nan nan nan; dark covered >= 0.00)
  heat, formula alone  measured   18.83 (17.83 to 20.60; years 20.60 18.07 17.83; dark covered >= 0.56)
  skin                 measured  231.78 (230.51 to 232.84; years 230.51 232.84 231.98; dark covered >= 1.00); model  238.58 ->  238.75
  2 m                  measured  235.54 (234.59 to 236.70; years 234.59 236.70 235.34; dark covered >= 0.82); model  239.75 ->  240.68
  skin - 2 m           measured   -4.08 (-4.28 to -3.91; years -4.06 -3.91 -4.28; dark covered >= 0.82); model   -1.17 ->   -1.93: toward
  wind                 measured    6.41 (6.14 to 6.78; years 6.78 6.30 6.14; dark covered >= 0.97); model    2.76 ->    4.28: toward
  longwave down        measured  144.92 (140.59 to 149.27; years 140.59 149.27 144.90; dark covered >= 1.00); model  150.42 ->  154.65: not to be told apart

south_pole: dark hours of the model by month 0 0 292 731 730 730 731 730 532 0 0 0
  wind check, model 4.66 m/s against 5.87 to 6.78: within the limits
  heat                 measured   17.76 (16.81 to 18.81; years 18.81 16.81 17.65; dark covered >= 1.00); model   54.01 ->   49.19: toward
  heat, eddy alone     measured     nan (nan to nan; years nan nan nan; dark covered >= 0.00)
  heat, formula alone  measured     nan (nan to nan; years nan nan nan; dark covered >= 0.00)
  skin                 measured  213.45 (212.07 to 215.83; years 212.46 212.07 215.83; dark covered >= 1.00); model  223.16 ->  218.77
  2 m                  measured  214.84 (213.39 to 217.40; years 213.72 213.39 217.40; dark covered >= 1.00); model  224.62 ->  221.74
  skin - 2 m           measured   -1.37 (-1.54 to -1.26; years -1.26 -1.32 -1.54; dark covered >= 1.00); model   -1.46 ->   -2.97: away
  wind                 measured    6.21 (5.87 to 6.78; years 5.97 5.87 6.78; dark covered >= 1.00); model    4.66 ->    7.31: toward
  longwave down        measured  100.69 (97.04 to 106.59; years 97.04 98.43 106.59; dark covered >= 1.00); model   83.82 ->   76.27: not to be told apart
```
