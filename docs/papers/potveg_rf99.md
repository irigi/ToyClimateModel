# Potential natural vegetation map for PV item 3 (Ramankutty & Foley 1999)

Written 2026-12-18, **before any model vegetation map was made** (guide
`docs/plans/guides/vegetation-3d.md`, step 6). The table below fixes how the map's classes become
forest / grass / desert before any comparison. It is a **proposal**: decision 2 of the guide
(classes, and what counts as land) is the owner's; nothing has been scored with it.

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
- **The paper itself was not read**: Wiley returned HTTP 403 to the fetch, and no author copy
  was found. Everything below about the classes comes from the archive's README (quoted).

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

## Regridding (tools/fetch_reference.py, `--potveg`)

Each 0.5° pixel is a box; the Gaussian cells of T21 and T42 take, by area, the class fractions
of the pixels inside them (the binning of `box_average`), and the cell's reference class is the
majority of its forest / grass / desert area (15 and missing left out). Check before any model
run: the land-area share of each of the three classes on the T21 and T42 grids, weighting each
cell by its classified area, agrees with the 0.5° source's within 2 % of land.
