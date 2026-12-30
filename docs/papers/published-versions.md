# Planet cases against the published version of their paper (2026-12-30; ruling 425, part B; reading only)

Asked: does another planet case carry a constant from a preprint that the published paper prints differently, as item 1 did (980 instead of 98 Pa)?

**Answer: no.** Every constant below has the same value in the published version (item 7: in the accepted manuscript). No case marked MET (item 2) carries a wrong number for this reason. Nothing was changed.

How it was checked: (1) each constant looked up in the published text; page and line are given, the line counted in `pdftotext -layout` of that page; (2) all numbers with their neighbouring words compared between the two versions by a script, the differences left over read by eye; (3) the figures our limits were read from looked at side by side where named. A number inside a figure and a formula broken up by the text extraction escape (2). PDFs: `ToyClimateModel/out/papers`, not in git.

| Paper | Our cases written from | Compared with | Numbers that differ |
|---|---|---|---|
| Kaspi & Showman 2015 (items 2, 9) | arXiv:1407.6349v2 (14 May 2015, after publication) | ApJ 804:60, publisher's PDF | none we use. Section 3.2: v2 "five cases ... 0.6 to 2 AU ... 342 to 5470 W/m2", published "six cases ... 0.6 to 3 AU ... 152 and 3800" (p. 11). Our notes have the published fluxes. Figs. 8, 11, 14, 15, 18 look the same |
| Fauchez et al. 2020 (Ben 1, Hab 1) | the published paper (Geosci. Model Dev. 13, 707) | itself | - |
| Turbet et al. 2022 (Ben 1) | arXiv:2109.11457v2 | Planet. Sci. J. 3:211 | none |
| Sergeev et al. 2022 (Hab 1) | arXiv:2109.11459v2 | Planet. Sci. J. 3:212 | none |
| Linsenmeier et al. 2015 (item 7) | arXiv:1401.5323v4 | **accepted manuscript of 13 Oct 2014** (Reading, centaur 71503); the typeset article, doi:10.1016/j.pss.2014.11.003, not had openly | none; Fig. 3 the same |
| Haqq-Misra et al. 2018 (item 4) | arXiv:1710.00435v4 (2020) | ApJ 852:67 | none we use. v4 corrects eq. 8 and beta after two published errata (doi:10.3847/1538-4357/ab9a4b, abb19a; not read); our rule uses neither. Figs. 5 and 9 look the same |
| Kopparapu et al. 2017 (item 4) | arXiv:1705.10362v2 | ApJ 845:5 | none |
| Shields et al. 2013 (item 5) | arXiv:1305.6926v1 | Astrobiology 13(8), 715 (eScholarship) | none |
| Yang, Cowan & Abbot 2013 (item 6) | arXiv:1307.0515 (19 July 2013) | ApJL 771:L45 | none. The published Table 1 is an excerpt (first 6 rows); our albedos at 1200, 1600 and 2000 W/m2 stand only in the arXiv table and in the journal's online table (not read) |
| Yang & Abbot 2014 (item 6, second source) | arXiv:1403.0905v1 | ApJ 784:155 | the one sentence we quote is the same; the rest not compared |
| Yang et al. 2016 (columns under a red star) | the published paper, read online on 2026-12-15 | ApJ 826:222 against arXiv:1809.01397 | none |

## Judged cases

**Items 2 (MET) and 9 (NOT MET), `kaspi_showman2015/ks15_*_p2_*`** (all share these; published pages of ApJ 804:60)

| Constant | Our case | Published | Where | Effect |
|---|---|---|---|---|
| longwave depth, equator / pole / linear share | 8.4 / 2.2 / 0.2 | same | p. 3, below eq. 8 | - |
| sunlight S0, Delta_s, tau_s | 1360, 1.2, 0.08 | same | p. 3, eq. 10 and below | - |
| albedo, slab | 0.35, 1 m | same | p. 4, l. 20 and eq. 11 | - |
| roughness, momentum / heat | 5e-3 / 1e-5 m | same | p. 4, l. 25-26 | - |
| gustiness | 1 m/s (the default) | same | p. 4, l. 26 | - |
| convection scheme, item 2 | relaxed, 2 h, 70 % | same | p. 5, l. 50 | - |
| convection scheme, item 9 | none | "no convection scheme" | p. 12, l. 33 | - |
| rotation; pressure; gravity | 1/8 to 4; 0.3, 1, 3 bar; 4 and 16 with p_s scaled | inside the paper's sweeps; air mass kept with gravity | pp. 6, 12, 14 | - |

The known differences from the paper (slanted sunlight, freezing, 2.4 h smoothing instead of 12 h; questions 330, 331) are the same against both versions: p. 3 eq. 10, p. 5 "only the vapor-liquid phase change", p. 4 "12 hr".

**Ben 1 (NOT MET), `thai/ben1_land_t21`, and Hab 1, `thai/hab1_info_t21` on `planet-item-rules`**

| Constant | Our case | Published | Where | Effect |
|---|---|---|---|---|
| star, orbit, sunlight | 2600 K, 0.02928 AU, 6.1 d, 900 W/m2 | same | Turbet p. 2 Table 1; Sergeev p. 2 Table 1 | - |
| radius | Ben 1 5798 km, Hab 1 5797 km | Turbet 5798, Sergeev 5797 | same tables | none (0.02 %) |
| gravity | 9.12 | same | same tables | - |
| air | 1 bar N2, 400 ppm CO2 | same | Fauchez Table 2 | - |
| land | albedo 0.3, 2e6 J/m3/K, conductivity 2 (from inertia 2000) | same | Fauchez Table 2 | - |
| ocean | albedo 0.06, ice and snow 0.25 | same | Fauchez Table 2 | - |
| roughness | 0.01 / 0.001 m | same | Fauchez Table 2 | - |
| reference rows | T_s 220, 217, 216, 213; 245.6, 242.2, 244.0, 231.6 and the other columns in `thai.md` | same | Turbet p. 8 Table 4; Sergeev p. 6 Table 4 | - |

Ben 1's judged case has a blackbody star, the paper BT-Settl (known, stated in the case).

**Item 7 (NOT MET), `linsenmeier2015/lin15_def_*`** (page numbers of the accepted manuscript as printed)

| Constant | Our case | Accepted manuscript | Where | Effect |
|---|---|---|---|---|
| radius, gravity, rotation | 6300 km, 9.81, 7.29e-5 | same | Table 1, p. 10 | - |
| CO2, year, day, sunlight | 380 ppm, 360 d, 24 h, 1365 W/m2 | same | Table 1; p. 10 | - |
| ocean | 50 m, albedo 0.069, no transport | same | Table 1 | - |
| ice | albedo 0.7, at most 3 m | 0.7; 9 m in Table 1, 3 m in Table 2 for every run listed | Tables 1, 2 | both versions print both; 3 m is right for the runs we compare with |
| tilt where the gradient turns | 54 +- 6 (SPEC.md) | about 55, for the sunlight | section 2.2 | - |

**Column cases on planets.** Yang et al. (2016): the columns of question 39 (376 ppm CO2, 340 W/m2 at 60 degrees, surface albedo 0.25, 200 K stratosphere, 250 to 360 K) were taken from the published paper, and the arXiv version prints the same numbers. The other planet columns (longwave of dry and tilted planets) are judged against line-by-line sums or RRTMG, not against a paper.

## Not yet judged (cases on `planet-item-rules`)

| Item | Constant in our case | Published | Where |
|---|---|---|---|
| 4 | 3700 K: L 0.0429, M 0.520, 1.102, 44.33 d; 3000 K: 0.00183, 0.143, 0.955, 8.83 d; 2600 K: 0.000501, 0.0886, 0.882, 4.51 d | same | Kopparapu p. 6 Table 1 |
| 4 | 1 bar N2, 50 m slab | same | Kopparapu p. 3 |
| 4 | paper's albedos (for the comparison only): ice 0.67 / 0.30, snow 0.80 / 0.68, ocean 0.07 / 0.06 | same | Kopparapu p. 3 |
| 5 | tilt 23 degrees, 50 m, 400 ppm CO2, 1122 W/m2 = 82.5 % of 1360 | tilt, depth, CO2 the same; 1224 W/m2 = 90 %, so 1360 | Shields, PDF pp. 11, 5, 13, 11 |
| 5 | freezing over at 92 % (Sun) and 73 % (AD Leo); ice and snow albedos as above | same | Shields, PDF pp. 13, 5 |
| 6 | 2 Earth radii, 1.4 g, 60 d, 50 m, no CO2, 3400 K | same | Yang 2013, pp. 1-2 |

Item 3 has no paper beside THAI. Item 8 has no case yet. The tidally locked cases of Part I use our own definition.

## Seen on the way, the same in both versions

- Shields et al. print "73 % ... (~979 W/m2)"; 73 % of 1360 is 993. Our rule uses the percentages; the difference is 1 %.
- Yang et al. (2013): albedo 0.53 at 1600 W/m2 in the text, 0.48 to 0.49 in the table (already noted in the pass rules).
