# A better limit for the cloud water (E4n), fixed blind

2026-12-24, branch `cloud-water-limit`, stage 1 line 5 (question 149). ~~**Proposal only.**~~ **Frozen on 2026-12-24 by
ruling of the coordinator (259 yes, 260 accept, 261 no) after a second, blind review; no number changed.** Changes after
the review are marked [review] with the old wording struck through; section 8 closes the choices and wins over
sections 4 and 6 where they differ. `docs/tuning.md` stays as it is until the owner decides. Nothing in the model, in
`docs/tuning.md` or in SPEC.md is changed. No model output was opened and no run was made.

## 1. What I knew when I set the limits

I set the limits from observations and papers. I did not open entries (12) and (18), question 149, the branches
`cloud-water-146` and `fable-cloud-water`, or any run folder. **One leak:** a search for "Cloud_cci" in
`docs/tuning.md` printed line 276 (change log of 2026-11-24, defaults that are no longer in use). It gives, for
10°S–10°N, a model liquid of 213.5 and ice of 12.1 g m⁻² (observed 21.1 and 68.4), and 0.6 times the observed total
at 45–65°S. I know nothing about the present default or about #65. Because of the leak, two things are said openly:
- the liquid rule comes from a formula applied equally to all regions, so it was not shaped by that number;
- for ice I had first planned "too little ice = undecided". Knowing that an old version had very little ice, I made
  this stricter: below half of the lowest product is a fail.

## 2. What the products measure

| | Cloud_cci AVHRR-PM v3 | RSS v7 microwave (AMSR-E, SSM/I F13) | MAC-LWP | CCIC (trained on 2C-ICE) |
|---|---|---|---|---|
| Water | liquid **or** ice, one phase per pixel, as seen from above | liquid | liquid; also liquid + rain | all frozen water, snow included |
| Mean | grid mean (all-sky) in our files | grid mean | grid mean, clear sky counted | grid mean |
| When | daytime only, early afternoon, drifting | all hours; about 01:30/13:30 and 06/18 | all hours, daily cycle fitted | every 3 h |
| Where | land and sea | sea without ice | sea without ice | land and sea, 70°S–70°N |
| Rain | not separated | removed by an assumed split above 180 g m⁻² | same split; total given too | – |
| Under ice cloud | the column gets the phase of its top; the notes warn of large errors with several cloud layers | sees the liquid; little affected | same | sees only the 11 µm brightness; learned from radar and lidar |
| Stated error | liquid −3.2 g m⁻², scatter 26.4 against AMSR-E, **after leaving out footprints with ≥ 20 % ice**; ice −307 (paper) or −365 g m⁻² (note), in-cloud, against DARDAR | clear-sky bias, global mean 1.1 g m⁻² | clear-sky bias −0.65 g m⁻² after correction; up to a factor 2 in shallow cumulus; "un-validated" in cloudy scenes | bias −3 to −4 % against 2C-ICE, which is about 20 % above DARDAR |
| Without account | yes (CEDA; we have 2003–2012) | **yes**, about 1 MB per month | **no** (NASA Earthdata login) | yes, 5.4 MB per 3-hour map |

Three facts carry the proposal.
1. The microwave sees what the model reports: all liquid in the column, at all hours, also below ice cloud.
   Cloud_cci does not. Over rainy tropical sea it gives 17 g m⁻² where the microwave gives 97.
2. The microwave fails where it rains. It cannot separate cloud water from rain. Elsaesser et al. trust it where
   cloud water is more than 0.8 of cloud water plus rain.
3. Even where both methods are at their best they differ. ~~AMSR-E is 26.4 g m⁻² above MODIS in the global mean
   (Lebsock & Su 2014, abstract; 6.3 of it is the clear-sky bias, corrected here).~~ [review] Lebsock & Su 2014,
   abstract, on older versions (AMSR-E version 2, MODIS collection 5.1): "After applying a common data filter to the
   observations to account for sampling biases, AMSR-E is biased high relative to MODIS in the global mean by
   26.4 gm−2." Their 6.3 g m⁻² clear-sky part belongs to the RSS version 6 retrieval; for version 7, used here,
   Elsaesser et al. give a mean correction of 1.14.

For ice the products differ by a factor of about 3 (Duncan & Eriksson 2018; Pfreundschuh et al. 2025). They count snow
with cloud ice. The model's cloud holds no separate snow. So ice can only be bracketed.

Sources read: Elsaesser et al. 2017 (doi 10.1175/JCLI-D-16-0902.1, PMC6999728); Stengel et al. 2020 (ESSD 12, 41);
Cloud_cci user guide PUG v5.1, validation report PVIR v6.1 and the two obs4MIPs notes; Duncan & Eriksson 2018 (ACP 18,
11205); Amell et al. 2024 (AMT 17, 4337); Pfreundschuh et al. 2025 (doi 10.1029/2024JD042618); RSS read routines.
Read only as abstracts: Lebsock & Su 2014 (doi 10.1002/2014JD021568), Seethala & Horváth 2010 (doi
10.1029/2009JD012662). Could not be opened: Hilburn & Wentz 2008 (doi 10.1175/2007JAMC1635.1). MAC-LWP itself was not
downloaded; its published correction and its rain formula are applied to the open RSS files instead. No MODIS document
was opened; the MODIS statements come from the papers above.

## 3. The quantities

**Regions:** the sea at 40–60°N, 15–40°N, 15°S–15°N, 15–40°S, 40–60°S.
**Clear-of-rain sea:** 1° cells where microwave cloud water / (cloud water + rain) > 0.8 in the annual mean, both
products exist, and the nearest model cell is less than half land. The mask comes from observations only. Rain water =
H · 0.091 R^0.84 (Elsaesser eq. 7). H is the height of the 0 °C level in the NCEP climatology. ~~The monthly mean rain
R overstates the rain water a little, so the mask is on the careful side.~~ [review] The monthly mean rain R overstates
the rain water by a factor of about 1.4–1.6 (June 2005, daily AMSR-E maps, `tools/cloud_water_rain_mean.py`: 1.45–1.59
in the clear sea, 1.38–1.51 in the rainy sea). So the mask is careful, and the upper end over rainy sea is loose.
**Rainy sea:** the other sea cells of the same region.

**Observed liquid:** mean of AMSR-E and SSM/I F13, 2003–2008, with the clear-sky correction (Elsaesser eq. 1), and
Cloud_cci liquid of the same years and cells. Tool: `tools/cloud_water_obs.py` (observations only, 15 s; the
ice maps are fetched by `tools/cloud_water_ccic.py`). Frozen numbers and masks: `cloud-water-limit.json`,
`cloud-water-limit-masks.npz` beside this file.

**Model liquid L and ice I:** grid means of all hours, from `cl`, `cldwp`, `t` and the map `clwvi`. A scheme that
diagnoses the cloud water and one that carries it both fill these fields, so the same reading serves both.

## 4. The proposed limit E4n

**(a) Liquid, clear-of-rain sea: this is the score.** For each region r, with A = microwave and B = Cloud_cci:
- centre M = √(A·B); half-distance d = |ln(A/B)| / 2;
- allowed factor F = exp(max(d, d_typ) + e); d_typ = rms of d over the five regions; e = largest difference
  AMSR-E / F13 and largest year-to-year scatter, added in quadrature. d_typ stops a chance agreement of the two
  products in one region from making a limit tighter than the methods deserve;
- s_r = |ln(L/M)| / ln F. **E4n = the largest s_r. Limit 1.**

| region | share of sea | microwave A | Cloud_cci B | centre M | factor F | L must be in |
|---|---|---|---|---|---|---|
| 40–60°N | 47 % | 92.7 | 60.1 | 74.7 | 1.335 | 55.9 – 99.7 |
| 15–40°N | 17 % | 53.1 | 32.7 | 41.7 | 1.354 | 30.8 – 56.4 |
| 15°S–15°N | 16 % | 50.0 | 28.2 | 37.6 | 1.415 | 26.6 – 53.1 |
| 15–40°S | 29 % | 65.4 | 38.5 | 50.2 | 1.385 | 36.2 – 69.5 |
| 40–60°S | 66 % | 83.7 | 76.4 | 80.0 | 1.335 | 59.9 – 106.8 |

d_typ = 0.228, e = 0.061. All in g m⁻².

*Strict enough?* In every region the whole range is less than a factor of 2 beyond either product: if the truth is
anywhere between A and B, then twice the truth and half the truth both fail. The tropics hold this only just.
[review] This is said of the clear-of-rain sea only. Over rainy tropical sea, twice the microwave value (194) still
passes (b).
*Compensation:* the largest value counts, not a mean, so one region cannot pay for another. Inside a region cells can still
pay for each other; the scatter between cells is printed (section 6), without weight, because the two products
themselves scatter by a factor of 1.4 to 2 from cell to cell.

**(b) Liquid, rainy sea: a bracket, not a score.** L must lie between half the microwave cloud water ~~("as large as a
factor of 2", Elsaesser on Lebsock & Su)~~ and the microwave cloud water plus rain (times e^e). [review] The half is
**our choice**. Elsaesser et al. say that errors "may be as large as a factor of 2 in regions of shallow cumulus
convection". That is not said of deep rain, and shallow cumulus also lies in the sea that (a) scores.
**(c) Ice, land and sea of the same latitudes: a bracket.** Upper end: CCIC total ice (snow included), times e^e.
Lower end: Cloud_cci ice.

| region | rainy sea: L must be in | ice: I must be in | below this I fails |
|---|---|---|---|
| 40–60°N | 49 – 151 | 61 – 149 | 31 |
| 15–40°N | 38 – 133 | 39 – 111 | 19 |
| 15°S–15°N | 49 – 202 | 60 – 200 | 30 |
| 15–40°S | 43 – 143 | 38 – 107 | 19 |
| 40–60°S | 48 – 138 | 65 – 160 | 32 |

**Verdict** (closed wording in section 8)**.**
- **Fail:** any s_r > 1; or any region of (b) outside its bracket; or any band of (c) above the upper end or below
  half of the lower end.
- **Undecided:** no fail, but ice in a band lies between half the lower end and the lower end (a cloud without snow
  could do that rightly); or a check of section 6 fails.
- **Pass:** none of these.

Liquid and ice are judged apart and their sum is never used, so one cannot pay for the other.

**What it does not judge.** Liquid over land (only Cloud_cci sees it, by day and from above). In rainy sea a factor of
2 is caught only at the edges, because no product can do better: that is most of the tropical sea. Whether the cover is
right (score E3 does that): half the cover with twice the water inside gives the same grid mean.

**Earth data in the numbers.** All of this is a yardstick for Earth. Nothing of it enters the model, so nothing needs
to hold on other planets.

## 5. Relation to the old E4

The old E4 stays in `docs/tuning.md` until the owner decides. Differences: the old one compares all model liquid with
liquid seen from above, by day; takes a mean over regions, so that one region can hide another; includes the global
mean, which counts the bands twice; and allows a factor of 2. Values of J with the old and the new term cannot be
compared. Proposed text to stand beside it:

> E4n: largest over five sea regions, clear of rain, of |ln(L / M)| / ln F, with M and F from RSS microwave and ESA
> Cloud_cci (`docs/plans/cloud-water-limit.md`, section 4); with two brackets that must hold, liquid over rainy sea and
> ice. E4 (old): kept for the record, not used in a verdict.

## 6. How it will be read (once, no choices left)

Script to write after the go: `tools/cloud_water_limit.py <run> --limits <frozen table>`; it is tested on made-up
fields first (a known L; twice L; half L; land and mask edges), never on a run.

1. Refuse to start unless `cl_*`, `cldwp_*`, `t_*` and `climatology/mean_clwvi.npy` exist and the snapshots cover a
   whole number of years inside the climatology window, at least 48 per year. Stop if one is missing; no replacement.
2. Window: the run's own climatology window. The same for every run compared.
3. Per snapshot and column: f = clamp((273.15 − T)/20, 0, 1), as in the model; liquid = Σ cl·cldwp·(1 − f), ice =
   Σ cl·cldwp·f. Mean over the snapshots.
4. Put each 1° cell on its nearest model cell, by latitude and longitude, using the grid's own order of rows (the
   runs store north first). Use the frozen masks. For another grid than T42, run `cloud_water_obs.py --land` with that
   grid's land fraction first; the formulas stay, the table is made again before the run is opened.
5. Region means, weighted by area. L = mean(`clwvi`) × liquid share of the snapshots; I = mean(`clwvi`) × ice share.
   The full mean map removes the sampling error of the total.
6. Checks; if one fails, the verdict is "undecided", unless the region fails with every variant:
   snapshot total and `clwvi` agree within 5 % in every region; the verdict is the same with odd and with even
   snapshots; and the same with T shifted by −1 K and +1 K in f.
7. Print every s_r, both brackets, the verdict. For information only, without weight: the four seasons; scatter
   between cells; Cloud_cci over land beside the model's liquid seen from above (columns in daylight, maximum-random
   overlap, phase of the level where the optical depth from the top passes 0.15); the old E4.
8. Runs: only if the owner says yes to judging #65 once more: its saved year and the default it was compared with, once,
   in one call. The result is reported whatever it is.

## 7. What the two cloud schemes write (read from the code only, 2026-12-24)

Diagnosing scheme: `physics/clouds/mod.rs` on main. Carrying scheme: `physics/clouds/water.rs` and the case
`cases/bench/q146/gate_cloudwater_t42.toml` on branch `cloud-water-146` (code and case file without comments; no
documents, results or commit messages opened).

| | diagnosing | carrying |
|---|---|---|
| `clwvi` is all suspended water and ice, without rain and snow | yes: Σ cover × in-cloud water, convective cloud included; the scheme has no rain or snow in it | yes: the whole carried condensate after rain, snow and falling ice have left the layer; ice still falling into a cloud below counts as cloud |
| Σ `cl`·`cldwp` equals it, also where `cl` = 0 | yes: a layer without cover gets no water | yes: a layer with cover ≤ 0.001 is emptied (evaporated or rained out), so nothing is missed |
| phase | the model's f(T), 273.15 K and 20 K; not settable in a case | the same function; one tracer for both phases, no phase of its own |

`clwvi`, `cl` and `cldwp` all come from the same, latest physics step. The phase uses the temperature inside that step,
the snapshot the one after it; the T ± 1 K variants cover this. So **both keep all five variants.** The case file writes
`cl`, `cldwp`, `t` every 5 days and the `clwvi` map every 6 h; its window is day 2556.75 to 2922, one year, 73 snapshots.
The gate cases of the diagnosing scheme on main (q56, q141, q142) write the same fields. **A reading is possible by code
and case file.** Whether the files are on disk was not looked at.

## 8. Closing wording (ruling of 2026-12-24; binding)

1. The unrounded values in `cloud-water-limit.json` and the masks bind, at the frozen commit; the script checks their
   SHA-256. s_r ≤ 1 passes. The ends of the brackets are inside.
2. The variants are exactly five, one change at a time: all, odd, even snapshots; T − 1 K, T + 1 K. **Fail** if the same
   region and quantity fails in all five. **Pass** if all five pass and the 5 % check holds. **Otherwise undecided.** If
   the 5 % check fails in any area: undecided, whatever else is found; the cause is reported and nothing is rescaled.
   Ice between half the lower end and the lower end is neither pass nor fail.
3. Undecided is not a pass. There is no second reading with other choices; it goes to the owner.
4. Each run has its own verdict. Runs are not ranked by s_r.
5. The window is the one in the run's stored configuration, whole years, written down before the call. All its regular
   snapshots are used.
6. The script is written, tested on made-up fields and committed before the call; it prints the commit. If it has to be
   repaired after a real reading, both outputs are reported.
7. A value of (a) that fails but is at most 15 % above A or below B is printed "fail, narrow". It remains a fail. The
   brackets (b) and (c) have no narrow fail.
8. Region means are taken on the 1° cells of the frozen table with cos(latitude). Liquid share = sum of liquid / sum of
   (liquid + ice) of the region. For (c) the region is the whole band, land and sea.
9. E4n is not part of J. Neither E4 nor E4n is used for a tuning until the owner decides.
10. The rows for information may not be cited for or against the verdict.

Before any reading the code review found one wrong key name in the script (`start` for the model's `start_s`); it was
repaired and the frozen commit is the one after it. The limits and the rule did not change.

Script: `tools/cloud_water_limit.py`; test: `tools/test_cloud_water_limit.py` (made-up fields only). Two rows of
information planned in section 6 step 7 are left out: the view from above over land (the saved output does not say which
columns are in daylight) and the old E4 (`tools/water_path.py` prints its numbers). They had no weight.

## 9. In plain words

We want to check how much liquid water the model's clouds hold. Until now we compared it with a satellite that looks
from above in daylight and misses water hidden under ice cloud. Another kind of satellite measures all the water in the
column, day and night, but only over sea, and it gets confused by rain. So we use both, only where it hardly rains.
The two still differ by up to about 1.8 times. The allowed range follows from that difference, and is just narrow
enough that water wrong by a factor of 2 fails. Each region must pass alone. Where it rains, and for ice, the satellites
know too little; there the model must only stay within wide bounds.
