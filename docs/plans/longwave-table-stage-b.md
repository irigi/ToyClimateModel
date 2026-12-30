# Stage B: the newer water continuum in the published table. Method and tests, written before any strength is computed

30 Dec 2026. Rule: `longwave-table-rule.md`. Decision of the evening (coordinator, "30 Dec 2026, 22:46"): published values may be used with the citation; the stop
"strengths can't be derived from the data file" in the rule is lifted by it. Nothing computed here is pushed before the coordinator's word.

## What the two sources hold
- **Data file, Zenodo 10909710, CC BY 4.0** (Mascio, Turner, Flynn 2024): no finished strengths. It holds the measured and computed skies (442 cases, 750 to 1290 cm-1), what each strength changes in them, and lists of laboratory values.
  From these the *first* step of the authors' retrieval can be repeated.
- **Paper, Mlawer et al. 2024** (doi:10.1029/2024JD041366): the finished strengths MT_CKD_4.2, as curves only: Fig. 2d (self, ratio to 4.1.1), Fig. 3 (temperature exponent, eq. 5), Fig. 4 (foreign). Appendix B, p. 30-31: how they join the older values outside.

They are not the same numbers: the file gives the first step, the paper the end of several, with the aerosol taken out of the foreign part. **So the paper's three curves are the source, as one set, and the file is the test.**

## How
1. The three curves and the older ones beside them (4.1.1) are read every 50 cm-1 from 750 to 1250: 11 wavenumbers. The older ones only to form ratios.
   Fig. 3 and 4 are drawn as lines in the PDF and are read from there exactly; Fig. 2 is a picture and is read by its colour.
2. Ratios new / old: self at 296 K, foreign, and the exponent's difference dn. The table's own continuum is MT_CKD 3.2; in the window the paper calls 1.0 and 4.1.1 the same (Fig. 2 and 4). Test 3 checks that on the table.
3. Outside: from 750 down to 600 and from 1250 up to 1400 the ratios go to 1 in a straight line in their logarithm, dn to 0. Appendix B says 600 and 1400 for the foreign part. **For the self part the paper gives no limits; the same two are my assumption.**
4. One factor per band of the table and temperature: mean of (new strength x black body at 290 K) over mean of (old strength x the same). Self: with (296/T)^dn. Foreign: one number.
   Bands touched: 500-630, 630-700, 700-820, 820-980, 980-1080, 1080-1180, 1180-1390, 1390-1480.
5. The table's own self and foreign entries are multiplied by it. Nothing else is touched. **No column is looked at, no factor adjusted.**

## How I know it came out right (all must hold before a column is read)
| | test | limit |
|---|---|---|
| 1 | against the paper's words: self 8 to 15 % weaker below 900 cm-1, 10 to 30 % in the window (820-1180); foreign about 5 times older one at 960-1150, 2 to 4 times elsewhere in the window | self ratio in 0.68-0.92 in the bands 700 to 1180; foreign 4-6 and 1.5-4.5 |
| 2 | against the data file: the first step repeated with a retrieval of my own (three factors per channel by least squares over 43 classes of moisture; the authors' script says "Property of Atmospheric and Environmental Research" and is not copied); median of the self factor in 780-820 and 820-980 | within 0.05 of the curve |
| 3 | the table really has the older continuum: its band means of self and foreign at 296 K against the older curves of Fig. 2a and 4 | within 15 % in the bands 820-980, 980-1080, 1080-1180 |
| 4 | all factors 1: fluxes as in stage A | bit for bit |

If a test fails: stop and report. **The judge's own continuum file (MT_CKD 4.3) is not opened for any of this;** it may be compared after the reading, to explain, never to adjust.

## Reading
Once, all of P1 to P6 that need no new reference, main reading of the rule (slant per band by `optimal_angle_fit`; the passage is the band's mean of exp(-depth), as in rte-rrtmgp `compute_optimal_angles`), beside it 1.66 and four slants.
P3 needs 170 columns at seven amounts line by line: under 2 machine hours; computed beside, read with the rest. **What counts for the stop: the 14 rows "2 moist air" of P1.**
