# /home/blue-whale/Projects/tcm-wt-maps/out/ladder/sea/years, years [8], commit 2f0b206c6131
beside /home/blue-whale/Projects/tcm-wt-maps/out/q141/year, years [7], commit bf94ab1329d6

## A. Must hold
| | step | before |
|---|---|---|
| exit code 0 | met (0) | met (0) |
| no abort (steps in a row above the limit) | met (0 of 24) | met (0 of 24) |
| no non-finite value | met (none) | met (none) |
| energy closure of the air <= 0.5 W m-2 | met (0.019) | met (0.018) |
| water closure <= 1e-3 mm/day | met (4.5e-07) | met (5.6e-06) |
| humidity fixer <= 1 % per day | met (0.130) | met (0.115) |
| storm index G <= 2.0 | met (1.44) | met (1.73) |
| spectral Courant number < 1 | met (0.732) | met (0.772) |
| vertical Courant number < 1 | met (0.709) | met (0.693) |

A: all met

## B. Differences to the step before, not to be read against limits
(35 stations)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| outgoing longwave, W m-2 | 240.5 | 240.6 | -0.1 | 0.4 (snapshots) | within the range | 240.4 (CERES) | toward |
| albedo | 0.2825 | 0.2839 | -0.0014 | 0.0022 (snapshots) | within the range | 0.2907 (CERES) | away |
| net balance at the top, down, W m-2 | 3.36 | 2.66 | +0.70 | 0.39 (every step) | marginal | 1.02 (CERES) | away |
| shortwave cloud effect, W m-2 | -45.0 | -45.6 | +0.6 | 0.6 (snapshots) | within the range | -45.2 (CERES) | toward |
| longwave cloud effect, W m-2 | 23.2 | 23.2 | -0.0 | 0.1 (snapshots) | within the range | 25.8 (CERES) | away |
| cloud cover | 0.561 | 0.566 | -0.006 | 0.004 (snapshots) | marginal | 0.674 (CERES) | away |
| low cloud | 0.356 | 0.365 | -0.009 | 0.003 (snapshots) | FINDING | - |  |
| middle cloud | 0.190 | 0.190 | +0.001 | 0.002 (snapshots) | within the range | - |  |
| high cloud | 0.366 | 0.365 | +0.001 | 0.005 (snapshots) | within the range | - |  |
| cloud water and ice, g m-2 | 55.1 | 56.2 | -1.1 | 0.5 (snapshots) | FINDING | - |  |
| liquid (snapshots), g m-2 | 33.7 | 34.6 | -0.9 | 0.5 (snapshots) | marginal | - |  |
| ice (snapshots), g m-2 | 21.6 | 21.8 | -0.2 | 0.2 (snapshots) | marginal | - |  |
| 2 m temperature over land, year, K | 282.54 | 282.73 | -0.19 | 0.42 (snapshots) | within the range | 281.50 (station maps, at their own height) | toward |
| the same, local summer, K | 290.71 | 290.93 | -0.23 | 0.60 (snapshots) | within the range | 290.56 (as above) | toward |
| the same, local winter, K | 274.89 | 274.51 | +0.39 | 0.90 (snapshots) | within the range | 272.66 (as above) | away |
| stations, mean of daily maximum and minimum, degC | 13.71 | 13.99 | -0.28 | - (two equal years: 0.10) | range not known | 14.53 (ISD) | away |
| stations, daily maximum, degC | 17.48 | 17.66 | -0.18 | - (two equal years: 0.13) | range not known | 19.70 (ISD) | away |
| stations, daily minimum, degC | 9.95 | 10.32 | -0.38 | - (two equal years: 0.06) | range not known | 9.36 (ISD) | toward |
| stations, daily range, K | 7.53 | 7.34 | +0.19 | - (two equal years: 0.08) | range not known | 10.34 (ISD) | toward |
| snow cover, northern hemisphere, February, Mkm2 | 28.0 | 29.3 | -1.3 | 3.6 (snapshots) | within the range | 46.3 (reference map) | away |
| the same, August, Mkm2 | 1.6 | 1.7 | -0.1 | 0.1 (snapshots) | within the range | 4.3 (reference map) | away |
| sea ice, north, year (prescribed), Mkm2 | 10.15 | 10.15 | -0.00 | 0.07 (snapshots) | within the range | - |  |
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
| sensible, open sea, W m-2 | 5.2 | 2.8 | +2.4 | - (two equal years: 0.1) | range not known | - |  |
| latent, open sea, W m-2 | 117.4 | 122.1 | -4.6 | - (two equal years: 0.5) | range not known | - |  |
| sensible, open sea 60S-60N, cells with NOCS, W m-2 | 5.1 | 2.7 | +2.3 | - (two equal years: 0.1) | range not known | 10.8 (NOCS, same cells) | toward |
| latent, open sea 60S-60N, cells with NOCS, W m-2 | 118.5 | 123.2 | -4.6 | - (two equal years: 0.5) | range not known | 105.7 (NOCS, same cells) | toward |
| sensible, open sea 60S-40S, cells with NOCS, W m-2 | -11.9 | -18.5 | +6.6 | - (two equal years: 0.2) | range not known | 9.0 (NOCS, same cells) | toward |
| latent, open sea 60S-40S, cells with NOCS, W m-2 | 76.8 | 87.1 | -10.2 | - (two equal years: 1.3) | range not known | 47.1 (NOCS, same cells) | toward |
| sensible, open sea 40S-20S, cells with NOCS, W m-2 | 11.4 | 10.5 | +1.0 | - (two equal years: 0.3) | range not known | 12.2 (NOCS, same cells) | toward |
| latent, open sea 40S-20S, cells with NOCS, W m-2 | 120.4 | 122.7 | -2.3 | - (two equal years: 0.3) | range not known | 114.4 (NOCS, same cells) | toward |
| sensible, open sea 20S-20N, cells with NOCS, W m-2 | 7.8 | 6.8 | +1.1 | - (two equal years: 0.4) | range not known | 9.8 (NOCS, same cells) | toward |
| latent, open sea 20S-20N, cells with NOCS, W m-2 | 142.1 | 142.7 | -0.7 | - (two equal years: 0.6) | range not known | 133.0 (NOCS, same cells) | toward |
| sensible, open sea 20N-40N, cells with NOCS, W m-2 | 13.1 | 11.7 | +1.5 | - (two equal years: 0.7) | range not known | 13.2 (NOCS, same cells) | toward |
| latent, open sea 20N-40N, cells with NOCS, W m-2 | 129.2 | 138.4 | -9.2 | - (two equal years: 3.7) | range not known | 123.9 (NOCS, same cells) | toward |
| sensible, open sea 40N-60N, cells with NOCS, W m-2 | 3.4 | 0.7 | +2.7 | - (two equal years: 1.0) | range not known | 12.2 (NOCS, same cells) | toward |
| latent, open sea 40N-60N, cells with NOCS, W m-2 | 79.3 | 88.4 | -9.1 | - (two equal years: 0.6) | range not known | 59.5 (NOCS, same cells) | toward |
| sensible, land, W m-2 | 21.6 | 21.0 | +0.6 | - (two equal years: 1.5) | range not known | 48.3 (CERES minus X-BASE) | toward |
| latent, land, W m-2 | 59.8 | 61.1 | -1.3 | - (two equal years: 1.7) | range not known | 38.7 (X-BASE, at most the rain) | toward |
| evaporative fraction of land | 0.735 | 0.744 | -0.009 | - (two equal years: 0.019) | range not known | 0.445 (X-BASE, CERES) | toward |

2. heat budget of the air
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| net longwave loss, W m-2 | 175.0 | 177.3 | -2.2 | - (two equal years: 0.0) | range not known | 187.9 (Stephens et al. 2012, +-12.5) | away |
| sunlight absorbed, W m-2 | 71.5 | 71.9 | -0.4 | - (two equal years: 0.0) | range not known | 75.0 (Stephens et al. 2012, +-10) | away |
| sensible heat, W m-2 | 8.1 | 6.4 | +1.7 | - (two equal years: 0.3) | range not known | 24.0 (Stephens et al. 2012, +-7) | toward |
| latent heat, W m-2 | 94.6 | 98.0 | -3.4 | 0.4 (every step) | FINDING | 88.0 (Stephens et al. 2012, +-10) | toward |

3. rain and water
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| rain, globe, mm/day | 3.281 | 3.399 | -0.118 | 0.016 (every step) | FINDING | 2.690 (GPCP) | toward |
| evaporation, globe, mm/day | 3.281 | 3.399 | -0.118 | 0.014 (every step) | FINDING | - |  |
| rain, sea, mm/day | 3.44 | 3.55 | -0.11 | 0.05 (snapshots) | FINDING | 2.91 (GPCP) | toward |
| rain, all land, mm/day | 2.86 | 3.00 | -0.14 | 0.14 (snapshots) | within the range | 2.10 (GPCP) | toward |
| rain, driest class below 60 deg, mm/yr | 306 | 316 | -10 | 81 (snapshots) | within the range | 116 (GPCP) | toward |
| rain, India, June to August, mm/day | 14.3 | 12.5 | +1.8 | 4.8 (snapshots) | within the range | 8.8 (GPCP) | away |
| convective share | 0.141 | 0.150 | -0.009 | 0.012 (snapshots) | within the range | - |  |
| runoff share of land rain | 0.288 | 0.301 | -0.013 | 0.017 (snapshots) | within the range | - |  |
Ratio to GPCP, step (before): rain globe 1.22 (1.26); rain sea 1.18 (1.22); rain land 1.36 (1.43); rain driest 2.64 (2.72); rain India 1.63 (1.42)

4. humidity
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| column humidity on rainless days, driest class | 0.320 | 0.325 | -0.005 | 0.024 (snapshots) | within the range | - |  |
| humidity at 10 m, open sea, g/kg | 11.17 | 11.45 | -0.28 | - | range not known | - |  |
| humidity of the lowest level (60 m), g/kg | 10.75 | 11.00 | -0.25 | 0.03 (snapshots) | FINDING | - |  |
| humidity at 850 hPa, g/kg | 7.27 | 7.41 | -0.15 | 0.05 (snapshots) | FINDING | 6.56 (ERA5) | toward |
| temperature at 850 hPa, K | 281.32 | 281.56 | -0.24 | 0.07 (snapshots) | FINDING | 283.31 (ERA5) | away |
| sea surface minus air at 10 m, K | 1.00 | 0.88 | +0.12 | - | range not known | - |  |
| sea surface minus air at 2 m, K | 0.88 | 0.77 | +0.10 | 0.03 (snapshots) | FINDING | - |  |
| 10 m wind, m/s | 7.43 | 7.37 | +0.07 | - | range not known | - |  |

5. shape
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| zonal correlation of rain | 0.926 | 0.885 | +0.040 | 0.042 (snapshots) | within the range | 1.000 (GPCP) | toward |
| map correlation of rain | 0.795 | 0.764 | +0.032 | 0.034 (snapshots) | within the range | 1.000 (GPCP) | toward |
| rain belt, maximum, deg | 7.10 | 7.11 | -0.01 | 1.33 (snapshots) | within the range | 6.57 (GPCP) | toward |
| rain belt, centroid 20S-20N, deg | 2.00 | 1.69 | +0.30 | 0.42 (snapshots) | within the range | 0.76 (GPCP) | away |
| jet, north, December to February, m/s | 36.7 | 38.6 | -1.9 | 4.5 (snapshots) | within the range | 41.8 (NCEP) | away |
| its latitude, deg | 37.7 | 34.9 | +2.8 | 5.6 (snapshots) | within the range | 32.1 (NCEP) | away |
| jet, south, June to August, m/s | 44.7 | 43.2 | +1.5 | 4.1 (snapshots) | within the range | 40.2 (NCEP) | away |
| its latitude, deg | -34.9 | -34.9 | +0.0 | 2.8 (snapshots) | within the range | -29.3 (NCEP) |  |

6. net heat into the sea, down
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| open sea, W m-2 | 11.2 | 10.3 | +0.9 | - (two equal years: 0.5) | range not known | - |  |
| of it sunlight, W m-2 | 198.7 | 197.8 | +0.9 | - (two equal years: 0.1) | range not known | - |  |
| of it longwave, W m-2 | -64.8 | -62.5 | -2.3 | - (two equal years: 0.1) | range not known | - |  |
| of it melting of falling snow, W m-2 | -0.09 | -0.08 | -0.01 | - (two equal years: 0.00) | range not known | - |  |
| open sea, as a mean over the globe, W m-2 | 6.27 | 5.77 | +0.50 | - (two equal years: 0.26) | range not known | - |  |
| whole surface, globe, every step, W m-2 | 3.25 | 2.66 | +0.59 | 0.51 (every step) | marginal | - |  |
| open sea 70S-60S, W m-2 | 17.4 | 20.7 | -3.3 | - (two equal years: 4.7) | range not known | - |  |
| open sea 60S-50S, W m-2 | 18.3 | 17.0 | +1.3 | - (two equal years: 0.0) | range not known | - |  |
| open sea 50S-40S, W m-2 | 6.1 | 1.6 | +4.5 | - (two equal years: 2.0) | range not known | - |  |
| open sea 40S-30S, W m-2 | -4.0 | -2.8 | -1.2 | - (two equal years: 0.2) | range not known | - |  |
| open sea 30S-20S, W m-2 | 10.6 | 9.2 | +1.4 | - (two equal years: 0.9) | range not known | - |  |
| open sea 20S-10S, W m-2 | 12.8 | 9.1 | +3.6 | - (two equal years: 0.1) | range not known | - |  |
| open sea 10S-0, W m-2 | 43.9 | 46.3 | -2.4 | - (two equal years: 0.3) | range not known | - |  |
| open sea 0-10N, W m-2 | 26.8 | 33.1 | -6.3 | - (two equal years: 0.7) | range not known | - |  |
| open sea 10N-20N, W m-2 | -1.9 | 0.8 | -2.6 | - (two equal years: 3.6) | range not known | - |  |
| open sea 20N-30N, W m-2 | 2.1 | -8.1 | +10.2 | - (two equal years: 6.3) | range not known | - |  |
| open sea 30N-40N, W m-2 | -3.4 | -3.9 | +0.5 | - (two equal years: 2.6) | range not known | - |  |
| open sea 40N-50N, W m-2 | 5.1 | 1.1 | +4.0 | - (two equal years: 0.5) | range not known | - |  |
| open sea 50N-60N, W m-2 | -25.1 | -30.1 | +5.1 | - (two equal years: 8.3) | range not known | - |  |
| open sea 60N-70N, W m-2 | -60.2 | -52.6 | -7.6 | - (two equal years: 6.1) | range not known | - |  |
| open sea 70N-80N, W m-2 | -44.4 | -40.4 | -3.9 | - (two equal years: 11.5) | range not known | - |  |

7. storms (information only)
| | step | before | change | range | reading | observed | |
|---|---|---|---|---|---|---|---|
| tropical storms in the year | 13.0 | 19.0 | -6.0 | - (two equal years: 2.0) | range not known | - |  |
| strongest wind of a storm, m/s | 27 | 29 | -2 | - (two equal years: 1) | range not known | - |  |
| largest hourly 10 m wind, m/s | 32.1 | 33.5 | -1.5 | - (two equal years: 0.7) | range not known | - |  |

## Section 4: the prediction
- rain of the globe: change -0.118 mm/day (-3.5 %), predicted -0.28; r = 0.42: the air makes up part of it
- latent heat of the open sea: change -4.6 W m-2 (-3.8 %), predicted -12.3; r = 0.38: the air makes up part of it (range not known)
- net heat into the open sea: change +0.9 W m-2 (+8.7 %), predicted +11.8; r = 0.08: the air makes up most of it (range not known)
- the same as a mean over the globe: change +0.50 W m-2 (+8.7 %), predicted +6.6; r = 0.08: the air makes up most of it (range not known)
The prediction may be off by the order of 1 W m-2, 0.1 in r: offline, the law gives about 5 W m-2 less latent heat than the model saves (about 4 with the new law).
Net heat into the open sea, change by part, W m-2 down (the prediction holds the first two): latent +4.62, sensible -2.37, sunlight +0.92, longwave -2.27, melting of falling snow -0.01; sum +0.90

Water, mm/day as a part of the global mean, change: rain | evaporation
- sea: -0.060 | -0.089
- ice: -0.005 | -0.003
- coast: -0.032 | -0.019
- land: -0.023 | -0.008
- globe, every step: -0.118 | -0.118

Warmth of the air, W m-2: latent -3.43, sensible +1.71, longwave loss -2.22, sunlight -0.42 -> sensible heat pays 50%, less loss by radiation 52%

What explains r, open sea, W m-2 up: new law on the old air | humidity | temperature | wind | rest (weather, offline error) | real change
- latent: -12.6 | +6.3 | +0.5 | +1.4 | -0.4 | -4.6
- sensible: +0.6 | -0.0 | +1.5 | +0.1 | +0.2 | +2.4
