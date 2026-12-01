# Klein & Hartmann (1993): notes

Klein, S. A. and D. L. Hartmann, 1993: *The seasonal cycle of low stratiform clouds.*
J. Climate **6**, 1587–1606.

**Copy.** Supplied by the owner on 2026-12-01; local copy at
`reference/raw/papers/klein1993.pdf` (git-ignored, not redistributed; © 1993 AMS). It is a
scanned PDF without a text layer, read from the page images on 2026-12-01. Pages read: 1587–1592
(introduction, data, definitions, Table 1, Fig. 3) and 1601–1605 (section 6, Figs. 13–16,
discussion, summary). Pages 1593–1600 (the region-by-region seasonal cycles, sections 4a–5)
were not read.

## What the paper defines

- **Stability, eq. (1)** (p. 1589):
  Δθ ≡ θ(p = 700 mb) − θ(p = sea-level pressure, T = surface air temperature).
  - It is the potential-temperature difference between 700 mb and the surface.
  - 700 mb was chosen rather than 850 mb because the trade inversion rises from about 900 mb far
    from the ITCZ to about 750 mb near it (p. 1588).
  - 700 mb temperatures: ECMWF analyses 1980–1987, monthly climatology.
  - Surface air temperature and sea-level pressure: COADS, December 1951 – November 1981, on a
    2° grid.
  - Table 1 footnote: for the Peruvian, Arctic, Circumpolar and Chinese regions, ECMWF
    climatological 1000 mb temperatures replace the COADS surface air temperature.
- **"Stratus"** (p. 1588): the low-cloud amount of the Warren et al. (1986, 1988)
  surface-observer atlases, as stratus + stratocumulus + fractocumulus + fractostratus +
  sky-obscuring fog. This is an area fraction of sky seen from the surface, averaged by season,
  not a layer fraction. Ocean atlas 1952–1981; 5° × 5° between 50°N and 50°S.
- **Ten stratus regions, Table 1** (p. 1592):
  - five subtropical marine: Peruvian, Namibian, Californian, Australian, Canarian;
  - three mid-latitude marine: North Pacific, North Atlantic, Circumpolar Ocean;
  - Arctic;
  - China.

  Table 1 gives each region's maximum and minimum stratus with its season, and the stability in
  °C. Examples: Peruvian SON 72 % at stability 22; Californian JJA 67 % at 22; Canarian 35 % at 16.

## The fit

- **Fig. 13** (p. 1603): seasonally averaged stratus amount against seasonally averaged
  stability. It covers the five subtropical regions and China, four seasons each, 24 points
  (p. 1601).
  - **y = 5.70 x − 55.73** (y in %, x in °C), **r² = 0.884**.
  - The x range of the data is about 13–22 °C.
  - North Pacific and North Atlantic JJA points are plotted but **not included** in the
    regression. They lie above the line because of their large summertime fog component
    (pp. 1601, 1605).
- **Sensitivity.**
  - The abstract and summary (pp. 1587, 1605) give "a 6 % increase in stratus fractional area
    coverage … with each 1 °C increase in static stability".
  - The interannual July anomalies at weather ship N (30°N, 140°W) give roughly 4 % per °C
    (p. 1601, Fig. 15). Stability explains 61 % of the variance there, surface air temperature 39 %.
  - Peru JJA (0–10°S, 80–100°W): stratus against SST has r = −0.75, about 5 % per °C (Fig. 16,
    p. 1602).
- **Inside a region** (p. 1592): over the Californian deck the air is 0.5–1 °C cooler than the
  SST, and the stability's annual cycle follows the 700 mb temperature.
- **Discussion** (pp. 1603–1605):
  - The relation is a climatological association, not necessarily causal ("in either
    direction").
  - Stratus may feed back positively on stability.
  - The authors note that Slingo (1987)'s inversion-based scheme exists and has been put into
    the NCAR CCM (Slingo and Slingo 1991).
  - Arctic stratus does not follow stability (moisture and advection control it).
  - Mid-latitude summer stratus contains much fog, tied to warm advection over SST gradients.

## Check against toyclim's `slingo_lts` (`physics/clouds/low.rs`), for P5 first item 2

The CAM constants are confirmed:
- `lts_slope` 0.057 K⁻¹ and `lts_intercept` −0.5573 are Fig. 13's 5.70 % per K and −55.73 %,
  written as fractions;
- the law min(1, max(0, …)) clipping is CAM's, not the paper's;
- the paper gives a line fitted for 13–22 °C.

Differences between the paper's definition and the code (recorded, not changed; the fixes
belong to P5):
1. **Upper level.**
   - The paper uses θ at 700 mb.
   - The code uses the model level with σ nearest 0.7 (CAM: the level nearest 700 hPa by
     reference pressure).
   - This is P5 first item 1 (interpolate in ln p to 700 hPa). It is the level-set dependence
     measured on 2026-12-01: `cl_lts` 0.114 → 0.049 when that level moved from σ 0.696 to 0.721.
2. **Lower level.**
   - The paper uses **surface air temperature** at sea-level pressure, or 1000 mb temperature
     in four regions.
   - The code uses the open-ocean **skin temperature (SST)** reduced to p_s, as CAM does.
   - Over the subtropical decks the air is 0.5–1 °C cooler than the SST (p. 1592). θ_s from SST
     therefore gives an LTS about 0.5–1 K **lower** than the paper's, about 3–6 % less stratus at
     the published slope.
   - Using the model's lowest-level or 2 m air temperature would follow the paper. Whether to
     change it is an owner decision; it was not measured.
3. **What is predicted.**
   - The paper relates seasonal-mean, region-mean observer-seen low-cloud amount, fog included,
     to seasonal-mean stability.
   - The code applies the line every physics step, per grid column, as a layer fraction placed
     in one level.
   - This is CAM's use, not something the paper tested. It is a stated limitation, not a
     constant to change.
4. **Domain.**
   - The fit excludes the mid-latitude and Arctic regions. CAM, and the code, apply it over all
     open ocean.
   - The paper's mid-latitude summer points lie above the line (fog), so the law should
     under-predict there. That is consistent with the mid-latitude low-cloud deficit found in P4.
