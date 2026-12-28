# Notice: tables of the few-band longwave

**These data are not under the repository's MIT licence. They are for scientific and research use only.**

## Files covered on the branch `longwave-ozone`
Absorption strengths computed from AER and HITRAN data:
- `tools/lw_strengths.json`
- `tools/lw_strengths2.json`
- `tools/lw_strengths3.json`
- `tools/lw_strengths4.json`
- `tools/lw_strengths_full54.json`
- `tools/lw_strengths_full54x.json`
- `tools/lw_strengths_full64.json`
- `tools/lw_strengths_fullB1.json`
- `tools/lw_strengths_fullB2.json`
- `crates/toyclim-core/src/physics/radiation/few_band_table.json`
- `crates/toyclim-core/src/physics/radiation/testdata/few_band_table_round3.json`

Numbers computed, chosen or fitted with those strengths or spectra, or with a line-by-line reference made from the same sources:
- `crates/toyclim-core/src/physics/radiation/testdata/few_band_ref.json`
- `crates/toyclim-core/src/physics/radiation/testdata/few_band_ref_full.json`
- `tools/lw_fewband_round1.json`
- `tools/lw_fewband_round2.json`
- `tools/lw_fewband_round3.json`
- `tools/lw_fewband_round4.json`
- `tools/lw_fewband_round5.json`
- `tools/lw_b_cuts.json`
- `tools/lw_vapour_layout.json`
- `tools/lw_vapour_shares.json`
- `docs/plans/longwave-ozone-entry/tables.txt`

Computed from HITRAN data alone (no AER data):
- `tools/lw_strengths_ozone.json`
- `docs/plans/longwave-ozone-entry/ozone_table.txt`
- `docs/plans/longwave-ozone-entry/ozone_where.txt`

## Sources
| what | source | edition |
|---|---|---|
| CO2, N2O and CH4 lines, CO2 line coupling | AER line file, files `02_CO2`, `04_N2O`, `06_CH4`; doi:10.5281/zenodo.18881607 | v3.9 |
| CO2 continuum | AER, LBLRTM, file `contnm.f90` | v12.17 |
| water vapour continuum | AER, MT_CKD_H2O, file `absco-ref_wv-mt-ckd.nc`; Mlawer et al. 2012, doi:10.1098/rsta.2011.0295 | 4.3 |
| water vapour lines | HITRAN, hitran.org | downloaded 2026; the edition was not recorded |
| N2-N2 absorption | HITRAN, file `N2-N2_2021.cia` | 2021 |
| ozone lines | HITRAN2024, doi:10.1016/j.jqsrt.2026.109807 | 2024 |

Not every file uses every source. Single values are also quoted in texts under `docs/plans/`. The original files are not in this repository. HITRAN asks to be cited; no licence text of HITRAN was found.

Acknowledgment: the AER data named above are by Atmospheric and Environmental Research, Inc. (AER), https://github.com/AER-RC.

## AER's notices, word for word
**1. `02_CO2` of the AER line file v3.9, lines 3 to 18** (without the mark `> 02_CO2    :` that begins every line):
```
 --------------------------------------------------------------------------
|  Copyright ©, Atmospheric and Environmental Research, Inc., 2025         |
|                                                                          |
|  All rights reserved.  Atmospheric and Environmental Research, Inc. (AER)|
|  grants USER the right to download, install, use and copy this database  |
|  for scientific and research purposes only.  This database may be        |
|  redistributed as long as this copyright notice is reproduced on         |
|  any copy made and appropriate acknowledgment is given to AER.           |
|  This database or any modified version of this database may not be       |
|  incorporated into any proprietary product or commercial product         |
|  offered for sale.                                                       |
|                                                                          |
|  This database is provided as is without any express or implied          |
|  warranties.                                                             |
|                       (https://github.com/AER-RC)                        |
 --------------------------------------------------------------------------
```
**2. `04_N2O` of the AER line file v3.9, lines 3 to 18** (without the mark `> 04_N2O    :`):
```
 --------------------------------------------------------------------------
|  Copyright ©, Atmospheric and Environmental Research, Inc., 2025         |
|                                                                          |
|  All rights reserved.  Atmospheric and Environmental Research, Inc. (AER)|
|  grants USER the right to download, install, use and copy this database  |
|  for scientific and research purposes only.  This database may be        |
|  redistributed as long as this copyright notice is reproduced on         |
|  any copy made and appropriate acknowledgment is given to AER.           |
|  This database or any modified version of this database may not be       |
|  incorporated into any proprietary product or commercial product         |
|  offered for sale without express written consent of AER.                |
|                                                                          |
|  This database is provided as is without any express or implied          |
|  warranties.                                                             |
|                       (https://github.com/AER-RC)                        |
 --------------------------------------------------------------------------
```
`06_CH4` of the same database carries no notice of its own.

**3. `contnm.f90` of LBLRTM v12.17, lines 1 to 18** (the sign after "Copyright" is damaged in our copy):
```
!  --------------------------------------------------------------------------
! |  Copyright �, Atmospheric and Environmental Research, Inc., 2022         |
! |                                                                          |
! |  All rights reserved. This source code is part of the LBLRTM software    |
! |  and is designed for scientific and research purposes. Atmospheric and   |
! |  Environmental Research, Inc. (AER) grants USER the right to download,   |
! |  install, use and copy this software for scientific and research         |
! |  purposes only. This software may be redistributed as long as this       |
! |  copyright notice is reproduced on any copy made and appropriate         |
! |  acknowledgment is given to AER. This software or any modified version   |
! |  of this software may not be incorporated into proprietary software or   |
! |  commercial software offered for sale without the express written        |
! |  consent of AER.                                                         |
! |                                                                          |
! |  This software is provided as is without any express or implied          |
! |  warranties.                                                             |
! |                       (http://github.com/AER-RC)                        |
!  --------------------------------------------------------------------------
```
**4. `LICENSE.md` of MT_CKD_H2O 4.3, lines 1 to 5:**
```
Copyright &copy;, Atmospheric and Environmental Research, Inc., 2022

All rights reserved. The MT_CKD_H2O source code and the water vapor continuum coefficients in the absco-ref_wv-mt-ckd file are designed for scientific and research purposes. Atmospheric and Environmental Research, Inc. (AER) grants USER the right to download, install, use and copy this software and data for scientific and research purposes only. The software and data may be redistributed as long as this copyright notice is reproduced on any copy made and appropriate acknowledgment is given to AER. The software and data or any modified version of this software and data may not be incorporated into proprietary software and data or commercial software and data offered for sale without the express written consent of AER.

This software and data are  provided as is without any express or implied warranties.
```
