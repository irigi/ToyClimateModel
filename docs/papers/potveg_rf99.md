# Potential natural vegetation map for PV item 3 (Ramankutty & Foley 1999)

Written 2026-12-18, **before any model vegetation map was made** (guide
`docs/plans/guides/vegetation-3d.md`, step 6). The table below fixes how the map's classes become
forest / grass / desert before any comparison. **Accepted by the owner (question 130 (b), 2026-12-18)**
as fixed before the runs, ice left out; the thresholds are assumptions (section "Model side").

## Source

- Data: SAGE, University of Wisconsin–Madison, "Global Potential Vegetation Dataset",
  https://sage-public-files.s3.amazonaws.com/global-potential-vegetation/potveg_nc.tar.gz
  (linked from https://sage.nelson.wisc.edu/data-and-models/datasets/global-potential-vegetation-dataset/),
  downloaded 2026-12-18 without an account. File used: `vegtype_0.5.nc` (720 × 360, 0.5°,
  variable `vegtype`, missing value 9e20). The 5-arc-minute file is in the same archive.
- Terms: the SAGE dataset index says "You may freely download any of our datasets"; no other
  licence text was found. The page asks for the citation below and warns that the map "is meant
  to be used only for continental to global scale applications". **Not committed** (only the
  regridded arrays may be, if the owner agrees; `reference/` is git-ignored).
- Citation: Ramankutty, N. and Foley, J. A. (1999), Estimating historical changes in global land
  cover: croplands from 1700 to 1992, Global Biogeochemical Cycles 13(4), 997–1027,
  doi:10.1029/1999GB900046.
- The paper was first refused (Wiley 403); the owner fetched it (`out/papers/ramankutty1999.pdf`,
  read 2026-12-18, pp. 997–1002). §3 and Figure 1 (p. 1001) and **Table 1** (p. 1002) agree with
  the README: the 15 types are regrouped DISCover Olson Global Ecosystems classes (Table 1 lists
  them), regions dominated by land use (> 50 % crops or < 20 % dominant potential vegetation)
  filled from Haxeltine & Prentice (1996), and climate rules: tropical if t_min > 0 °C, temperate
  if t_min > −45 °C and GDD₅ > 1200, else boreal; types 9–12 with GDD₅ < 350 become tundra (13),
  desert (14) with GDD₅ < 350 becomes polar desert (15). **The paper gives no tree-cover or
  vegetation-cover threshold for any type.**

## What the README says (verbatim excerpts)

"Source data: DISCover - the 1 km resolution land cover classification data set from the EROS
data center. Classification system used: The Olson Global Ecosystems Framework legend with 94
classes." … "We first reclassified the 94 classes of the Olson legend into our 15 biome types
… Within each 5 min gridcell, we looked for the dominant potential vegetation category." …
"All the flagged regions were filled in with the vegetation types of Haxeltine & Prentice [HP]."
… "Some GDD rules were used to classify Tundra and Polar desert."

Legend:

| code | class | proposed |
|---|---|---|
| 1 | Tropical Evergreen Forest/Woodland | forest |
| 2 | Tropical Deciduous Forest/Woodland | forest |
| 3 | Temperate Broadleaf Evergreen Forest/Woodland | forest |
| 4 | Temperate Needleleaf Evergreen Forest/Woodland | forest |
| 5 | Temperate Deciduous Forest/Woodland | forest |
| 6 | Boreal Evergreen Forest/Woodland | forest |
| 7 | Boreal Deciduous Forest/Woodland | forest |
| 8 | Evergreen/Deciduous Mixed Forest/Woodland | forest |
| 9 | Savanna | grass |
| 10 | Grassland/Steppe | grass |
| 11 | Dense Shrubland | grass |
| 12 | Open Shrubland | grass (sensitivity: desert) |
| 13 | Tundra | grass |
| 14 | Desert | desert |
| 15 | Polar Desert/Rock/Ice | left out of the score (sensitivity: desert) |

## Reasons (mine, for the owner to accept or change)

- The model has two types: trees and grass (SPEC.md §9.4.10). Every class whose name says
  "Forest/Woodland" is forest; everything vegetated without a forest is "grass", since grass is
  the model's only non-tree vegetation. The model side of the comparison is the guide's proposal:
  forest if f ≥ 0.5, else desert if v < 0.2, else grass.
- **Open shrubland** (12) is the uncertain one: sparse woody cover on dry land (the Australian
  interior, the Great Basin, the Sahel margins). It is vegetated, so it is grass here; the score
  with 12 as desert is reported beside it.
- **Polar desert/rock/ice** (15) is mostly ice and rock, which the model handles through the
  snow-free rule (ruling 9), not through the vegetation forms. Counting it as desert would be
  "right for free" wherever the model has permanent snow (guide §2, decision 2). It is left out
  of the score; the score with it counted as desert is printed beside it. Where the map has no
  class (missing value, e.g. where the README's land-water mask says water), the cell's land is
  left out too.

## Model side: the thresholds (question 130 (b): source or assumption)

Model cell: forest if f ≥ 0.5; else desert if v < 0.2; else grass (guide §2, decision 2).
**Both thresholds are assumptions**: no paper read gives a rule that turns VECODE's (f, v) into
classes. What the papers give, for reference only (the thresholds stay as accepted, fixed before
any model vegetation map):
- Claussen (1998, Global Change Biology 4, 549–559), **Table 2** (p. 552): the surface values of
  each biome group in ECHAM–BIOME: forest ratio c_F forest 0.75, grassland 0.05, desert 0.00;
  vegetation ratio c_v forest 0.9, grassland 0.6, desert 0.2. These are values given to a class,
  not thresholds; a cell at Claussen's desert value (v = 0.2) is grass under our rule.
- Brovkin et al. (1997, p. 258; `docs/papers/vecode.md`): f = 0.01 shown as the desert line.
- Claussen (1998) **Table 1** (p. 551) groups the BIOME biomes differently from our table: savanna
  and xerophytic woods/shrub as forest, warm and cool grass/shrub and tundra as grassland, hot,
  cool and polar desert as desert.

What would settle them: a paper that classifies VECODE fractions into biome groups for a map
comparison (e.g. the map legends of Brovkin et al. 2002 or Claussen et al. 1999, not read for
this), or the tree-cover definitions behind the DISCover / Olson classes (Loveland et al. 2000,
not read).

## Regridding (tools/fetch_reference.py, `--potveg`)

Each 0.5° pixel is a box; the Gaussian cells of T21 and T42 take, by area, the class fractions
of the pixels inside them (the binning of `box_average`), and the cell's reference class is the
majority of its forest / grass / desert area (15 and missing left out). Check before any model
run: the land-area share of each of the three classes on the T21 and T42 grids, weighting each
cell by its classified area, agrees with the 0.5° source's within 2 % of land.
