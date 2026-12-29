# Design of our own longwave table for all planets: outline

Status, 29 Dec 2026: **outline for the checkpoint, not the design.** Paper only: no table, fit, model code or run.
Marks: [m] measured or read at the source, [e] estimated, [g] guessed.

## In plain words
We want a heat-radiation table that also works without CO2 and in hot moist air, and that we may pass on.
The hard part is the licence, not the disk. Open line lists exist for water and CO2. We found no open, complete
source for the smooth water absorption between the lines, and that decides hot moist air.
One finished table does carry it under a free licence: RRTMGP, published by the makers of the AER data themselves.
Proposal: shrink that table to a third or a quarter of its terms first. Our own spectra come only where it ends.
Whether a table made this way may be pushed is a question for the owner (346).

## 1. Sources (first reading; no account made, nobody contacted)
| source | licence as written | covers | gap |
|---|---|---|---|
| RRTMGP data v1.9, github.com/earth-system-radiation/rrtmgp-data | BSD 3-clause, copyright AER and Univ. of Colorado [m] | H2O with continuum, CO2, O3, N2O, CH4, N2 and more; 10-3250 cm-1; 160-355 K; 0.01-1097 hPa; 128 or 256 terms [m] | above 1.1 bar; below 160 K, above 355 K; made with MT_CKD 3.2 (Pincus et al. 2019), so older vapour |
| ExoMol H2O POKAZATEL, CO2 UCL-4000 | its licence page: **CC BY-SA 4.0**; its copies on Zenodo (5722861, 5716786): **CC BY 4.0** [m] | lines far beyond our heat | no ozone; coarse broadening files; no line coupling; the Zenodo water record has no line files |
| Chaverot et al. 2025, Zenodo 24169377 and 5359158 | CC BY 4.0 [m] | H2O, CO2, N2 to 1000 K, 100 bar; CO2 wings | computed from HITRAN lines; water continuum not included, it points to MT_CKD |
| HITRAN lines, N2-N2 and CO2-CO2 | asks for citation; no licence found [m] | everything | whether one may pass it on is not said |
| AER lines, MT_CKD | research only, not in products sold [m] | everything | conflicts with our MIT licence |
| GEISA | none found on its legal page or FAQ [m] | as HITRAN | not said |
| BPS water continuum (Paynter and Ramaswamy 2011) | no file or licence found [m] | window and near infrared | self part only from 800 cm-1 |

CC BY-SA would bind the table, as a file with its own licence, not our program [reading of the text, not legal advice].

## 2. Spectra
Our line-by-line tools exist (branch `longwave-ozone`): H2O, CO2, O3, both collision pairs, 130-350 K, 0.5 hPa-13 bar.
They read HITRAN and AER data, so they serve as a **local judge only**. Missing: ExoMol reader, 350-400 K, N2O, CH4.
Disk: ExoMol H2O 0-3000 cm-1 is 15.3 GB and CO2 1.1 GB, both packed [m]; spectra about 5 GB per set [e]. It fits.

## 3. Range
Aim: ground 0.3-3 bar; 130-360 K; CO2 0 to 1 %; vapour 0 to 0.1 kg/kg; ozone or none; N2 or air as background.
Left out: CO2- or hydrogen-dominated air, steam atmospheres, more than 3 bar, and 360-400 K unless a planet needs it
(hottest layer seen about 345 K).

## 4. Method
32 to 48 terms, each with fixed wavelengths, so clouds and emission are exact per term (Hogan and Matricardi 2022, p. 2, 10).
Absorption adds up gas by gas; CO2 has terms that hold it alone, so zero CO2 leaves clean vapour terms.
Moist hot air: own window terms and a vapour axis reaching 0.1 kg/kg, trained there with full weight.
Cost: 32 terms about 1.6 times today's step, 48 about 2 times [e].

## 5. Judging
New training and new unseen columns; the old sealed set stays closed. The 42 rows at 0 to 800 ppm plus rows of their
own for moist hot air. Limits from today's largest error in the tested range. Judge: our local line-by-line for the
truth, RRTMG as second reading. The rule is tried once on today's form before anything is built.

## 6. Price and early stop
| stage | worker days | machine hours | stop if |
|---|---|---|---|
| A. full 128-term RRTMGP, offline, on the 170 columns | 1 | under 1 | it misses the rows itself, above all moist hot air |
| B. extension above 1.1 bar and below 160 K | 1-2 | 5-10 | error above the limits |
| C. shrink to 32-48 terms | 3-4 | 10-30 | no gain after two fixed rounds |
| D. judging, code, speed | 2-3 | 10-20 | the pass rule fails |

Together 7-10 days, 25-60 hours [e]. Odds about one in two [g]; stage A alone settles the largest doubt.
Own spectra from ExoMol instead: 12-18 days, 100-200 hours, one in four [g], and still no open water continuum.

## Question for the checkpoint
**346.** The order says: push nothing computed from AER or HITRAN data. RRTMGP was computed from both, but AER itself
published it as BSD 3-clause. May a table shrunk from it be pushed with that notice?
- Yes: the plan above.
- No: only the ExoMol path is left, with a gap in the water continuum; I would then advise not to build.
