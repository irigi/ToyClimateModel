# Why are today's clouds bright enough with too little water? (question 263)

2026-12-24, branch `cloud-brightness`. A measurement on saved output. No model run, no change, no repair. **Written and
committed before any number of this reading was computed.** The verdict on the water itself (E4n, entry (30)) stands and is
not read again; its numbers are used here as an input.

## 1. What is known, so that everyone sees what the limits were set with
- Global shortwave cloud effect today −45.6 W m⁻², #65 −54.7, observed −45.3. Liquid over the scored sea 0.26 to 0.63 of the
  observed centre today; ice about a quarter to two thirds of the lowest product.
- From older records of other states: the model's total cover is lower than CERES (about 0.5 to 0.57 against 0.67, global).
- **Not known to me:** cover, cloud effect and brightness per cover of either run in the five regions, and the observed droplet radius there.

## 2. From the code, checked first
- **The water written out is the water the radiation sees, in both runs.** The cloud scheme fills one memory per column
  (cover, liquid, ice). `clwvi`, `cl`, `cldwp` and the radiation (`TwoStream::cloud_optics`) read that same memory, after `water_ratio`,
  `water_max` and the 320 m thickness cap. The radiation multiplies it by nothing. The only difference is time: the
  radiation uses the clouds of the step before. **So this does not explain it.** #65 fills the same memory and changes no radiation code.
- **Optical depth per water** (visible): liquid Slingo (1989) τ = W (0.02817 + 1.305 / r), r = 10 µm fixed: 0.159 m² g⁻¹. The plain law
  3 / (2 ρ r) gives 0.150. **The law adds 6 %, no more.** Ice Ebert & Curry (1992) τ = W (0.003448 + 2.431 / r), r = 30 µm fixed: 0.0845 m² g⁻¹.
- **Overlap:** total cover C by maximum-random overlap; one clear and one cloudy column; each layer's optical depth is
  thinned by c_k / C. Inside the cloudy column **the cloud is even**: no thick and thin parts.

## 3. The identity
Per region, sums over cells and months. S = sunlight at the top, E = −(shortwave cloud effect) / S.

E = C · F(τ*, a), τ* = H · (k_l L + k_i I) / C

- C total cover; L, I grid-mean liquid and ice; k_l, k_i optical depth per g m⁻² at the effective radius; a = clear-sky reflection (α_cs).
- F(τ, a) = R + (1 − R)² a / (1 − a R) − a, with R = γτ / (1 + γτ), γ = ¾ (1 − 0.854): the two-stream reflection of an even,
  non-absorbing cloud over a ground of reflection a. **It is a ruler, the same for model and observation, not a radiation calculation.**
- τ* is found from E, C and a. **H is what is left ("how well the water is used"):** thick and thin parts, overlap, clouds and sun not
  coming together, sun angle, absorption, and the errors of the ruler and of the data. H is not measured; it is a remainder.

ln(E_model / E_observed) is split over a, C, L, I, k_l, k_i, H: each factor is changed from observed to model in all 5040 orders and
the mean of its effects is taken (Shapley). The parts D add up exactly.

**The question is what fills the gap of the water.** Gap G = −(D_L + D_I). Share of a factor s = D / G. If the region is
in truth too dim, that is a filling of its own: s_dim = −ln(E_model / E_observed) / G. All shares add up to 1.

## 4. Regions, runs, sources
Regions: the five of E4n, sea with little rain (scored). Rainy sea beside, without a verdict. Runs: today's clouds (judged) and
#65 (beside). Shares are formed only where G ≥ 0.10; else the parts are printed alone.

| factor | model | observed, central | changed one at a time |
|---|---|---|---|
| E, a, S | saved monthly `asr`, `asr_cs`, `rsdt` | CERES EBAF 4.1, clear sky for the total region | cloud effect ± 5.9 W m⁻² (its Table 6-1: 1° and month; a careful upper end for a region) |
| C | `clt` | CERES (MODIS, day and night) | Cloud_cci AVHRR-PM (day); CALIPSO-GOCCP |
| L | E4n reading | E4n centre M | M · F and M / F (its allowed factor) |
| I | snapshots, as in E4n | √(Cloud_cci · CCIC) | each of the two |
| k_l | r = 10 µm | same law at Cloud_cci's radius over the region | radius × 0.75 and × 1.25 (validation report: products spread "about 50 % of the mean") |
| k_i | r = 30 µm | same law at Cloud_cci's ice radius | Cloud_cci's own τ / ice path; radius × 0.75, × 1.25 |

Error of a share: the changes it takes in each row (the larger side), added in quadrature.

**Cover depends on each satellite's definition.** MODIS and AVHRR count a pixel as cloudy above their own detection limit, a
partly cloudy pixel as full; the lidar sees thinner cloud. The model counts any cloud, however thin. C and H are therefore
tied: more cover at the same reflection means less H. So their sum is printed too, and the model's cover counting only columns with τ > 0.3.

## 5. Verdict, per region and factor
- **Main cause:** share − error ≥ 0.5. **A part:** the whole range between 0.15 and 0.5. **Not:** share + error ≤ 0.15.
  **Undecided:** the range crosses a limit. If it is above 0.15 as a whole but crosses 0.5: "at least a part".
- **Over all:** a word holds for the sea if it holds in at least three of the five regions and the opposite ("not" against "main" or "part") holds in none.
- The limits are ours: half means that nothing else can be larger; 0.15 is about the size of the liquid law's 6 % and the calibration of the fluxes together.
- The three candidates: droplet size = k_l (and k_i for ice); optical-depth law = section 2, settled on paper; cloud cover = C.
  Overlap and evenness are inside H and cannot be told apart from it by observation.

## 6. Beside the verdict, to see what H is
1. Observed unevenness from Cloud_cci itself: exp(mean ln τ) / mean τ of its monthly fields (reflection goes nearly with ln τ).
2. Model: from the 5-daily snapshots, H between columns and times: F averaged over columns against F of the mean column.
3. Model: E from the ruler with maximum, maximum-random and random overlap of the saved layers.
4. CERES optical depth (mean of the logarithm, day) beside τ*.
If the H of the observations by 1 and by the remainder differ by more than a factor 1.5, H is "not understood" and that is said.

## 7. What would be wrong to conclude
No change follows from it. Nothing is said about land, about ice clouds alone, or about other planets than through the fixed radii.
