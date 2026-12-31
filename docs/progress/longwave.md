# Progress archive: The longwave: dry air, low CO₂, licences

Moved unchanged from `docs/progress.md` on 2026-12-31 (its lines in commit a141e8d: 11015–11106, 11107–11207, 11208–11242, 14751–14758, 14916–14925); newest at the bottom.
Links count from the folder `docs/`, as in the file the text comes from.

## 2026-12-23 — THAI Ben 1: the longwave in cold dry air and the day–night contrast (branch `cold-co2`, questions 236–237)

Owner's order: entry "2026-12-23 (13)" on branch `coord-rulings-2026-12-23`. A measurement; no repair, no default, criterion or constant changed.

**Plan, committed before any number was computed** (known before: Turbet et al. 2022 Table 4 and text; the archived numbers of `out/bench/thai_ben1_accept`; the
model's longwave formulas; the advisor's note of the same day, used as advice).

*Expectation from reading the code, before measuring.* The dry part of the longwave is a constant optical depth over the whole "rest" of the spectrum outside 8–14 µm (weak part 0.53, strong part
7.8 at 1 bar), fitted to columns that all held water vapour. Real dry N₂ + 400 ppm CO₂ absorbs near 15 µm only. So I expect too much absorption in dry air, too low OLR and too much longwave to the ground.

*Quantities.* (1) Budget: absorbed starlight, OLR, T_s of the globe, of the day and of the night half (area-weighted time means, the star above / below the horizon), beside **each** of the four models, from their time-mean files
in the THAI archive (CC-BY), and their spread. (2) Prescribed values: albedo, heat capacity, conductivity, roughness, gravity, flux, spectrum, N₂–N₂ absorption against Fauchez et al. (2020) and Turbet et al. (2022) Table 3.
(3) Longwave on our own columns (day mean, night mean, substellar, terminator, night with its inversion) and on isothermal-shifted copies with air 180–300 K: OLR, downward at the ground, heating by level. N₂–N₂ on and off, separately.
(4) Our longwave on the published models' own columns against the fluxes these models saved for them.

*References and their error.* RRTMG (climlab): its validity below about 250 K near the ground is checked first in its own source; outside its temperature tables it is shown, not used. Line-by-line: written here from HITRAN lines (CO₂) and HITRAN CIA (N₂–N₂),
no scattering, checked against RRTMG where RRTMG is valid and against the published models' saved fluxes. Error taken as the largest of: line-wing choice (25 cm⁻¹ cut or none), grid halving, layer refinement, and those two checks. If its error exceeds 3 W m⁻², question A is "undecided".
The published models are references with their own error: their spread.

*From W m⁻² to kelvin.* (i) Exact identity for the mean T_s: σ⟨T_s⁴⟩ = OLR + G, and ⟨T_s⟩ = ⟨T_s⁴⟩^¼ − C, with G the greenhouse and C the contrast term. Ours minus each model is split into absorbed starlight, imbalance, G and C (average over orders of replacement).
(ii) The gas part: all our columns are shifted by one common ΔT until the reference OLR equals our absorbed starlight; −ΔT is the longwave's share. This keeps the contrast and the lapse rates fixed; it is an estimate, not a run.
(iii) The ground: change of the downward flux divided by 4σT_s³, day and night separately; an upper limit, since the air also couples by turbulence.

*What each outcome would mean* (for the 4.8 K above the widened range; the distance to the models' mean is 11.8 K).
- Gas longwave: **main cause** if its share is ≥ 2.4 K after subtracting its error; **not the cause** if < 1 K or of the other sign; **undecided** between, or if no reference is valid.
- Contrast: main cause if the term C explains ≥ 2.4 K of the difference to every model; not the cause if < 1 K to the models' mean; else undecided. Day agrees and night is warmer: night-side coupling. Both warmer alike: greenhouse.
- Starlight: share from the difference in absorbed starlight, same limits.
- Shares are not independent (more longwave to the ground also narrows the contrast); if (i) and (ii) disagree by more than 2 K, the split is "undecided" and only a run can decide.

*Short runs, only after the coordinator's go* (each ≤ 2 h, ≤ 4 threads): R1, control, a repeat of the case continued from the restart, 200 days; R2, the same with the existing keys that hold the longwave's dry terms (`lw_rest`, `lw_rest_strong`, `lw_window`)
set so that the dry columns of step (3) match the reference, in a case of its own. R2 is a sensitivity run and never a proposal for a default: the values would be derived from the line-by-line columns, not from Ben 1's temperature. R2 starts only if (3) finds a difference above the reference error.

**CHECKPOINT, results (2026-12-23, saved data and offline columns only; no run, no build).** Tools `tools/ben1_budget.py`, `ben1_columns.py`, `lbl_dry.py`, `ben1_lbl.py`, `ben1_share.py`, `ben1_fig.py`, `ben1_sensitivity_fit.py`; numbers in `out/cold_co2/`
(git-ignored); figures `docs/figures/P7/ben1_day_night.png`, `ben1_longwave_heating.png` (both opened). THAI data obtained from https://ckan.emac.gsfc.nasa.gov/organization/thai, a data repository of the Sellers Exoplanet Environments Collaboration (SEEC), funded in part by NASA.

*C. Day and night* (published: the values printed in Turbet et al. 2022, Fig. 8; ours: time mean, cells on the terminator counted half in each half; the 260.3 K of `docs/benchmarks.md` counts them otherwise).

| T_s [K] | ours | ExoCAM | LMD-G | ROCKE-3D | UM |
|---|---|---|---|---|---|
| globe (Table 4) | 228.3 | 220 | 217 | 216 | 213 |
| day half | 262.4 | 260 | 262 | 265 | 260 |
| night half | **194.2** | 184 | 175 | 166 | 166 |
| longwave down at the ground, day / night [W m⁻²] (archive) | 100 / 72 | 76 / 50 | 70 / 44 | 91 / 37 | – |
| absorbed starlight, globe [W m⁻²] (archive) | 165.5 | 161.5 | 160.3 | 163.9 | 161.1 |

The day agrees; the night is 10 K above the warmest model and 28 K above the coldest. The models differ among themselves by 18 K at night, 5 K by day, 7 K on the globe. The same averaging applied to the archive files gives 257.3 / 259.9 / 265.4 K by day, so the day carries a definition error of up to 3 K, the night none.
Neither UM file of the archive reproduces the paper's 213 K (206.3 and 209.6 K, nights 151 and 159 K); the time-mean file is the one with 15 bands, the paper names 12. The UM's temperatures are therefore taken from the paper only; its files are used for radiation.

*Prescribed values:* albedo, heat capacity, conductivity (inertia 2000), depth (3.6 m, "at least 3 m"), roughness, gravity, radius, flux, rotation, composition and start agree with Fauchez et al. (2020), Tables 1–2. Different: the star is a 2600 K blackbody, not BT-Settl; N₂–N₂ absorption, which the protocol asks for, has no term of its own in ours.
The published models deviate more (ExoCAM inertia 4000, ROCKE-3D roughness 0.041 m and inertia 1200, UM one ground layer; ROCKE-3D and UM have no N₂–N₂).

*Reference.* **RRTMG is not valid on the night half near the ground:** its tables reach down to 264 K at 1054 hPa, 249 K at 706, 220 K at 388, 186 K at 117 hPa and are extrapolated below (`rrtmg_lw_setcoef.f90`, `tref`, `jt`); only 52 % of the mass of our mean night column lies inside. The advisor's note expected the opposite.
**And it does contain N₂** (minor gas in bands 1 and 15, `rrtmg_lw_taumol.f90`), against this task's premise. The line-by-line calculation (HITRAN lines, HITRAN N₂–N₂ of 2021, tabulated 70–400 K) is the reference. Its checks: LMD-G's own columns, same physics: OLR +0.4, down −2.1 W m⁻² against LMD-G's saved fluxes;
UM columns without N₂–N₂ against the UM's 9-band file: −0.3 and +1.2; RRTMG inside its tables: OLR within 2, down within 4; no line cut at 25 cm⁻¹: OLR −1.3 (day; +0.7 night), down +2.4; halved grid 0.0; doubled layers 0.4. Outside this: ExoCAM is 12 W m⁻² more opaque downward than the reference, ROCKE-3D's day 15. **Error taken: 2 W m⁻² in OLR, 5 downward.**

*A. Our longwave on our own columns* (256 cells of the last state, day 1098; our scheme offline reproduces the saved OLR field to 0.09 W m⁻² rms; temperatures by level are saved only there, and that state is 0.7 K colder than the mean).

| W m⁻² | globe ours / reference | day | night |
|---|---|---|---|
| OLR | 165.3 / 172.4 (**−7.1**) | 233.6 / 255.2 (−21.6) | 97.0 / 89.6 (+7.4) |
| down at the ground | 85.8 / 52.0 (**+33.8**) | 100.3 / 66.3 (+34.0) | 71.3 / 37.8 (+33.6) |

Heating: we cool the troposphere about twice as fast (night, 700 hPa: −1.15 against −0.62 K/day; day −0.79 against −0.54) and the air above 50 hPa 3 to 14 times too slowly (2 hPa, night: −0.11 against −0.98).
Temperature dependence, isothermal column, share of the ground's emission sent back down, ours / reference: 180 K 0.52 / 0.26; 220 K 0.46 / 0.27; 260 K 0.41 / 0.27; 300 K 0.39 / 0.27, i.e. +15 W m⁻² at 180 K and +54 at 300 K.
**So the error is that of dry air, not of cold air:** it is there at every temperature, relatively largest in the cold. Cause in the scheme: the dry terms are a constant absorption over all wavelengths outside 8–14 µm, fitted only to columns with vapour; dry N₂ + CO₂ is transparent over most of that range. The published models' own columns say the same: our scheme sends 23 to 60 W m⁻² more to the ground than theirs.

*B. N₂–N₂* on our columns: downward +15.5 W m⁻² (day +16.7, night +14.5); OLR +0.8 on the globe (day −2.5, night +4.1, because the warm air above the cold ground radiates). Ours has no term for it; through the fit to RRTMG part of it is contained in the dry constants, and the sum is far too large already. ExoCAM and LMD-G have it, ROCKE-3D and the UM do not (Turbet et al., Table 3).
With it the two would send about 16–17 W m⁻² more to the ground (on their own columns), so their nights are probably too cold for the protocol (expected, not measured).

*D. The 4.8 K, and the 11.8 K to the models' mean (216.5 K).*
- Starlight: we absorb 1.6 to 5.3 W m⁻² more: **0.5 to 1.8 K, mean 1.2 K** (exact split). Our air absorbs 21.8 W m⁻² of it against 9.8 to 15.0 in the models; blackbody or absorption is not separated. By the plan (limit 1 K, 2.4 K): undecided, small.
- Split of the difference to the three models whose files reproduce Table 4 (ExoCAM / LMD-G / ROCKE-3D; sum 7.6 / 11.0 / 12.4 K): greenhouse 4.1 / 3.8 / 0.9 K, day–night contrast 1.9 / 5.4 / 10.7 K. The contrast is the larger part against two of three, below 2.4 K against ExoCAM: **undecided by the plan's rule**, and it is a description, not a cause.
- Gas longwave: with the pattern of temperatures kept, the reference would put the globe **2.6 ± 0.8 K** colder; ≥ 2.4 K after subtracting the error is not reached: **undecided by the plan's rule**. This leaves out its effect on the contrast: the night ground gets 33.6 W m⁻² too much, up to 20 K if the air did not respond (upper limit; about 10 K on the globe).
- *Corrected and added after review (2026-12-23):* the share in kelvin stays **undecided**; 2.6 K is a rough estimate with fixed temperature pattern and is not to be quoted as "half of the error". The constants of the sensitivity run R2 were fitted at 1 bar and 400 ppm CO₂; Ben 1 is at both (its pressure varies by a few per cent), so they are not used outside their range, and must not be used for any other case.
- *Starlight absorbed by our air:* 21.8 W m⁻² against 9.8–15.0 in the models; the split by star spectrum and absorption is in the entry "2026-12-23 (2)", part "starlight".
- **What is certain:** the longwave error exists, is 7 times its uncertainty at the ground, and has the sign and the place (night) of the temperature error. **What is not:** how many of the 4.8 K vanish when it is removed, because the air and the winds respond. The two candidate causes of `docs/benchmarks.md` are not independent: (a) feeds (b).

*Amendment of the planned runs, written before any run.* R1 as planned is dropped: the accepted run is the control (same start, length, mean); instead a 61-day start of the unchanged case with the binary built from main is compared with it (4 min, must be identical). R2 is the full 1098 days (about 65 min on 2 threads), case
`cases/bench/thai/ben1_lwdry_sens_t21.toml`, expectation and reading in its header. The three keys named in the plan could not match both OLR and downward flux, so the existing key `lw_co2_strat` joins them. The values match generic dry columns (OLR rms 0.7, down 2.4 W m⁻², defaults 23.9 and 33.1); on our Ben 1 cells, not used in the fit, they are +2.5 and +1.6 from the reference.
They would be wrong for moist air: a sensitivity run, no candidate for anything.

*Possible repairs, named only.* (1) Refit the dry constants with dry columns in the set, perhaps with the existing CO₂ band key: about a day offline; touches every planet and Earth, whose tuning would have to be redone. (2) A separate N₂–N₂ term and a CO₂ band in place of the constant dry absorption: a new scheme with column tests, some days, then the same retuning.
(3) Correlated-k tables (`docs/plans/paused/co2-atmospheres.md`, needs the owner's word). On Earth the same constants act where air is very dry (polar winter, high deserts); whether it matters there is measured in the entry "2026-12-23 (2)".

*Not done:* no run; heating of the published models not compared level by level; both the shortwave check against BT-Settl and Earth's dry columns followed in the entry "2026-12-23 (2)".

*In plain words.* Our planet's day side is as warm as in the four published models; its night side is too warm. We compared our treatment of heat radiation with an exact calculation. In air without any water vapour, ours holds back far too much heat: the night ground receives almost twice the heat radiation it should. Our formula was adjusted to air that always holds some vapour, and it keeps part of that blanket when the vapour is gone.
This fits the error we see, but only a run of about an hour can show how much of it this explains.

236. **May the sensitivity run R2 of THAI Ben 1 start after both long runs have ended?** (for the coordinator; this entry.) About 65 min on 2 threads plus a 4 min check and a release build. It decides how much of the 4.8 K the dry-air longwave explains. **Proposed: yes.** **Answered: yes; run on 2026-12-24, result in the entry of that date (−15.4 K, main cause).**
237. **For the owner, with the decision of 26 December: is the dry-air longwave to go on the list of repairs?** (this entry.) It changes the general model and so Earth; options and cost above. No recommendation is given here.

## 2026-12-23 (2) — P7: the dry-air longwave error on the model Earth (branch `cold-co2`, saved data only; coordinator's order after ruling 236)

**Plan, committed before any number of this measurement** (known before: the Ben 1 entry above; `docs/radiation/calibration.md`: residuals of the fit on moist columns, 1 bar, rms 4.9 W m⁻² OLR and 5.3 down; surface downward longwave at 35 stations −3.4 W m⁻² against CERES).

*Columns.* Gate Earth `out/q56/gate_view` (year 7, T42, read only): `t`, `q`, `ps`, `ts` by level are saved every 5 days. Used: the 12 snapshots nearest the 15th of each month, every 4th longitude (staggered by latitude), all latitudes; for the small boxes every cell. The snapshots are all at one time of day, so each longitude has one local time: no diurnal mean.
Clear sky: clouds, ozone and aerosol left out on both sides. Our scheme is run offline with the run's longwave keys and checked against the saved `olr_cs`.

*Bins of water vapour path [kg m⁻²]:* < 0.5, 0.5–1, 1–2, 2–5, 5–10, 10–20, 20–40, > 40; area share of each.
*Regions:* Antarctic winter (land south of 70° S, June–August), Arctic winter (north of 70° N, December–February), Tibet (30–38° N, 78–100° E; year and December–February), Sahara, Arabia, central Asia (the boxes of `tools/dry_rain.py`), the driest class (land below 60° with less than 250 mm/yr of GPCP rain, as there), all land, globe.

*Reference.* (R) RRTMG with the gases of the fit (400 ppm CO₂, climlab's CH₄ and N₂O, N₂, vapour, no ozone) on every column; the mass share inside its temperature tables is given by bin. (L) The line-by-line code of Ben 1 with water vapour added (HITRAN H₂O lines, MT_CKD 4.3 continuum), on about 8 columns per bin drawn evenly, without CH₄ and N₂O, compared with RRTMG without them.
Reference error by bin: the mean |L − R| of these columns, at least 2 W m⁻² in OLR and 3 at the ground. Where less than 90 % of the mass is inside the tables, ours is judged against R corrected by the bin's mean L − R. If L and R differ by more than 8 W m⁻² in a bin inside the tables, L is not trusted and the bin is "undecided".
CH₄ + N₂O and ozone are given separately (RRTMG with and without): the Earth cases carry none of them in their composition.

*What counts* (Δ = ours − reference, clear sky; "after the error" = |Δ| minus the reference error).
- **Matters for the Earth tuning** if either: columns with < 5 kg m⁻² contribute ≥ 0.5 W m⁻² (OLR) or ≥ 1 W m⁻² (ground) to the global mean Δ, after the error; or Δ over all land or over the driest class is ≥ 3 W m⁻² (OLR) or ≥ 5 (ground) after the error.
- **Does not matter** if both contributions are < 0.25 / < 0.5 W m⁻² and both regions < 1.5 / < 2.5 W m⁻² with the error added.
- Else **undecided**. Polar winter, Tibet and the desert boxes are judged by themselves (limits 3 / 5 after the error) and reported as "matters there"; they do not decide the global verdict.
- An error in the driest class that is as large in moist columns is a general misfit, not the dry-air error; it is named as such: the dry-air error is the part of Δ that grows from the 10–20 bin to the driest bins.

*Beside it, not mixed in:* clouds and CERES. *Repair options of question 237:* from the formulas, and by switching the dry constants offline (a = 0; no fit) to see in which bins the fluxes move.

**Addition to the plan (coordinator's three additions; committed before any number of either part).** Order A, C, B, starlight. Known before from old entries: a single column at 290 K gave 4.91 (ours) against 4.12 W m⁻² (RRTMG) for doubled CO₂ in the P3 calibration; the fit's CO₂ terms were later left unchanged.
- **A, curve and nights.** Δ by water vapour bin over all columns; the bin above which |Δ| stays below the reference error is reported (none, if it never does). The land cells of the 35 stations of the day-night entries: the mean over all 74 snapshots in which the sun is below the horizon at the cell.
  *Candidate for the too warm nights:* mean Δ down at these cells ≥ +5 W m⁻² after the error; *not a candidate:* below 0, or below +2 with the error added; else undecided. The comparison with CERES is all-sky and day and night, so the clouds' share is only stated.
- **C, item 7.** Run `out/bench/lin15_def_o54_t21` and its continuation `_c1` (not equilibrated). Temperature and humidity by level exist only in the two restarts, both at the northern spring equinox: the north pole is then at the end of its winter, the south pole at the end of its summer. **There is no saved column of midwinter or midsummer.** Measured: Δ for rows poleward of 80° in both and within 10° of the equator, clear sky.
  If `tools/tilt_budget.py` can hand over its monthly estimated columns, their midwinter and midsummer values are given as an estimate. The clouds' +27 W m⁻² is a pole − equator contrast of the greenhouse effect at the top (entry 2026-12-22 (4)), so the like quantity is the contrast of −Δ(OLR), poles minus equator.
  *Rival cause:* contrast ≥ 9 W m⁻² (a third of 27) after the reference error, warming the poles; *not a rival:* < 4 with the error added or the other sign; else undecided. The ground's contrast is given beside it with no verdict.
- **B, doubled CO₂.** The globe's columns of A, 400 → 800 ppm, temperature, vapour and surface fixed, clear sky, no stratospheric adjustment: change of the net downward longwave at the top (instantaneous) and at a tropopause fixed as p = 300 − 200 cos(latitude) hPa. Reference RRTMG, checked with the line-by-line code on the same subset; error the larger of 0.2 W m⁻² and their mean difference.
  *Part of the sensitivity's excess is forcing:* ours larger by ≥ 0.4 W m⁻² at the tropopause after the error; *not:* |difference| < 0.2 with the error added, or ours smaller; else undecided. No new sensitivity value is derived.

**Plan for the starlight column (committed before its numbers; those of A, B and C were known).** The protocol's own spectrum file is not in the THAI archive (listing opened 2026-12-23; the old address is closed). Used instead, if it can be fetched: BT-Settl (CIFIST), 2600 K, solar metallicity, from the open SVO theory server; log g as near 5.2 as the grid has. One Ben 1 day-side column (area mean of the day half), 400 ppm CO₂, albedo 0.3, global mean by integrating over the sun's height (diffuse return at diffusivity 1.66). E = ours − line-by-line with BT-Settl.
Share of the star spectrum: line-by-line with the 2600 K blackbody minus with BT-Settl. Share of our absorption formula: ours − line-by-line with the blackbody. A share is **the main cause** if it is ≥ 2/3 of E and ≥ 2 W m⁻²; else both are named. Lines beyond 2200 cm⁻¹ from HITRAN, cut at 25 cm⁻¹, no scattering, no collision-induced bands (stated as missing).

### Results (2026-12-23; saved data and offline columns, no run, no build)

Tools: `tools/lbl_moist.py`, `tools/earth_dry_lw.py`, `tools/earth_dry_lw_report.py`, `tools/ben1_starlight.py`. Checks: our offline scheme against the saved clear-sky OLR of the same 24 576 cells rms 0.47 W m⁻² (133 cells differ by more than 2, largest 15.6, not followed up); RRTMG in batches equals climlab to all digits.

**Verdicts by the fixed limits**

| question | verdict |
|---|---|
| Does the dry-air error matter for Earth's global mean? | **undecided**: columns below 5 kg m⁻² (10 % of the globe) add −0.46 ± 0.20 to the global OLR and −0.01 ± 0.30 to the longwave at the ground |
| … in polar winter? | **matters there, at the top**: OLR −6.7 ± 2.0 in Antarctic winter; Arctic winter −5.0 ± 2.0, on the limit of 3. At the ground no (−2.0, +2.5; error 3) |
| Tibet, Sahara, Arabia, central Asia, driest class | below the limits (largest at the ground: Arabia +8.2 ± 5.5, Sahara +7.6 ± 4.7) |
| A. Candidate for the too warm nights? | **undecided**: +3.6 ± 4.9 at 32 station cells [corrected 2026-12-24: +4.0 ± 4.9, same verdict] |
| C. Rival of the clouds in item 7? | **undecided**: contrast +5.9 of the clouds' +27 (+3.7 against RRTMG alone); and not a dry-air error |
| B. Is part of the sensitivity's excess forcing? | **yes**, clear sky and without stratospheric adjustment |

**A. By water vapour, ours minus reference, clear sky [W m⁻²]** (figure `docs/figures/P7/earth_clear_longwave_error.png`, opened: two panels, means with the spread of 80 % of the columns over the grey band of the reference's error)

| vapour kg m⁻² | area | OLR | error | down at ground | error | same columns, vapour removed: OLR / down |
|---|---|---|---|---|---|---|
| < 0.5 | 1.1 % | −6.2 | 2.0 | −4.7 | 3.0 | −6.4 / +22.6 |
| 0.5–1 | 0.9 % | −4.9 | 2.0 | −4.3 | 3.0 | −9.3 / +24.0 |
| 1–2 | 2.1 % | −4.5 | 2.0 | +0.5 | 3.0 | −11.6 / +25.6 |
| 2–5 | 6.0 % | −4.3 | 2.0 | +1.1 | 3.0 | −14.8 / +25.9 |
| 5–10 | 12.5 % | −2.7 | 2.0 | −0.2 | 3.0 | −17.3 / +26.5 |
| 10–20 | 24.4 % | −2.1 | 2.1 | −0.6 | 3.8 | −18.0 / +27.9 |
| 20–40 | 34.6 % | −3.3 | 3.3 | −1.3 | 6.7 | −19.8 / +29.2 |
| > 40 | 18.4 % | −5.7 | 4.4 | +0.3 | 8.9 | −21.2 / +29.8 |

- **Where it falls under the reference's error:** at the ground from 1 kg m⁻² of vapour upwards; at the top only around 10–40 kg m⁻² (equal to the error), above 40 it is larger again. Globe: OLR −3.5 ± 2.9, down −0.6 ± 5.5. All land −3.3 / +2.8, driest land below 60° −2.1 / +5.8.
- **The last column was added after seeing the others** (a diagnostic, no limit fixed; against RRTMG). With the vapour taken away the same columns show the error of Ben 1 at once: +23 to +30 W m⁻² at the ground. About 0.3 kg m⁻² of vapour is enough to hide it, because the vapour terms were fitted together with the dry ones and make up for them. **The dry-air error is in the scheme for Earth too, but Earth's air is nowhere dry enough to show it at the ground.** It shows at the top in polar winter.
- *Nights.* 32 of the 36 stations with a record have a snapshot with the sun down (all snapshots but one are at 00 UTC; that one is left out, as are Darwin, Alice Springs, Kunming and Beijing). Mean +3.6 W m⁻² [corrected 2026-12-24: +4.0; range and the 9 above +5 unchanged; Darwin, Alice Springs, Denver and Fairbanks are left out, Beijing and Kunming are in; the four driest −4 to +3], from −3.9 (South Pole) to +11.2 (Riyadh); 9 above +5, among them Riyadh, Bamako, Tamanrasset, Niamey, Delhi. The four driest cells have −4 to +2: **if it warms the nights, it is not through dry air** but through the fit in warm, dry-ish subtropical air.
- *With CERES, beside it.* CERES is all-sky, day and night: ours −3.4 W m⁻² at 35 stations. The two do not contradict each other: a clear-sky scheme error of about +3 to +4 (if the day is like the night) would mean that clouds and the model's own temperature and vapour together give about −6 to −7 [corrected 2026-12-24: about +4, so about −7]. Not measured separately.
- *Other gases, global OLR / down:* CH₄ + N₂O −3.5 / +1.5 (in the fit reference); ozone −7.1 / +2.1 (neither in ours nor in the reference). So "ours − reference" is no comparison with the real sky.

**C. Item 7, 54° (not equilibrated).** The saved columns are those of the northern spring equinox; midwinter and midsummer are estimates. Ours − RRTMG, OLR / down: north pole (end of winter) −5.6 / −3.9, south pole (end of summer) −2.1 / −0.2, equator −0.2 / −2.3; corrected by the line-by-line difference of each class −9.1 / +5.2, −8.6 / +7.0, −3.0 / +2.4.
Contrast poles − equator of the greenhouse effect **+5.9 W m⁻²** (+3.7 with RRTMG alone; reference error about 3 to 6), at the ground +3.7. It has the sign of the excess (poles too warm) and about a fifth of the clouds' +27. Estimated months, RRTMG alone: June +3.5 and December +3.3, year +3.5.
**The winter pole is not dry:** 298 K and about 21 kg m⁻² of vapour in midwinter (estimate), 17.5 at its end (saved). The dry-air error cannot be the rival; what remains is the error in warm, moist air. No change of the item's status.

**B. Doubled CO₂, 400 → 800 ppm, clear sky, globe [W m⁻²]**

| | ours | RRTMG | line-by-line − RRTMG (80 columns) |
|---|---|---|---|
| at the top, instantaneous | 4.32 | 3.39 | −0.35 |
| at the fixed tropopause | 12.7 | 5.3 | −0.38 |

- Ours is larger by 0.9 at the top and by 7.4 at the tropopause, beyond the error at both. **Part of the excess sensitivity belongs to forcing**; how much of the 4.91 K is not derived. Entry P4 had 3.78 against 3.45 at the top with older constants.
- *Why the tropopause value is so large:* our CO₂ term, ln(CO₂/360) with one constant depth per unit of pressure, is almost zero at 400 ppm and large at 800 ppm, so the stratosphere goes from nearly transparent to strongly emitting (down at 92 hPa in the moist tropics 7.8 → 15.3 W m⁻²; RRTMG 9.1 → 10.2). In a run the stratosphere cools and takes much of this back; the adjusted forcing was **not** computed, so 12.7 must not be quoted as the forcing.
- In columns with less than 2 kg m⁻² doubling CO₂ gives a **negative** change at the top in ours (−1.5 to −0.2; RRTMG −0.6 to +0.7).

**Repair options of question 237: which columns would move** (from the formulas and by switching the dry constants a to 0 offline; nothing fitted, none recommended)
- *(1) Refitting the dry constants: changes the moist columns too.* With a = 0 the OLR rises by 4 W m⁻² in the driest and by **8 to 10 in every bin above 5 kg m⁻²** (globe +9.0), because the air above about 400 hPa is dry everywhere. At the ground it falls by 9 in the driest bin and by less than 0.5 above 5 kg m⁻². The vapour terms would have to be refitted with it, since they now make up for the dry ones, and Earth's tuning redone.
- *(2) A CO₂ band and an N₂–N₂ term in place of the constant:* the same; the constant goes, so all columns change at the top and the vapour terms must be refitted.
- *(3) Correlated-k tables:* replace everything; all columns change.
- *A change that acts only where vapour is nearly absent* (below about 0.3 kg m⁻²) would leave Earth's ground almost untouched, but there is no such term in the formulas today; it would be a new scheme and is only named here.
- So no existing option changes only dry columns. What a repair does to Earth is decided at the top of the atmosphere, not at the ground.

**Starlight of Ben 1.** The protocol's own spectrum file is not in the THAI archive; used was BT-Settl (CIFIST) 2600 K from the SVO server, log g 5.0 and 5.5. Absorbed by the air, global mean: ours 22.0 (the run: 21.8), line-by-line with a 2600 K blackbody 14.0, with BT-Settl 10.1 / 9.8 W m⁻² (the models: 9.8–15.0).
Of the excess of 12 W m⁻², 8.0 is our absorption formula and 3.9 to 4.2 the blackbody: 67 and 66 %, on the limit of 2/3, so **both are named**, the formula being the larger. No error estimate was made for the starlight; collision-induced bands are missing in the line-by-line values.

**Expected and found.** Expected: a small effect on Earth, largest in polar winter: found at the top, not at the ground. Not expected: that a trace of vapour hides an error of 25 W m⁻², and the size of the CO₂ change in our stratosphere.

**Not done.** R2 (waits for the go); midwinter and midsummer columns of the 54° run (not saved); adjusted CO₂ forcing; clouds over the CO₂ forcing; the daytime error at the stations.
*Weak point:* my line-by-line code sends 5 to 8 W m⁻² less to the ground than RRTMG in moist air. It leaves out the lines' self-broadening and everything beyond 2200 cm⁻¹, which act in that direction; I did not test whether they are enough. It enters as the reference's error, which is why the moist bins and the nights stay undecided. Above 40 kg m⁻² the difference at the ground (8.2) passes the limit of 8, so that bin is undecided by itself.

*In plain words.* Our formula for heat radiation goes badly wrong in perfectly dry air. On Earth this hardly shows at the ground, because even a trace of water vapour hides it; only the polar winter loses too little heat to space. It does not explain the warm nights through dry air. The tilted planet's winter pole is warm and moist, so dry air is not its problem either.
Two other things came out: our air reacts too strongly to a doubling of CO₂ in clear sky, so part of the high climate sensitivity comes from there; and the formula cannot be repaired for dry planets without also shifting Earth's radiation to space and its tuning.

## 2026-12-24 — THAI Ben 1, sensitivity run R2: the dry-air longwave is the main cause of the warm globe (branch `cold-co2`, question 236)

Allowed by the ruling on question 236 and the coordinator's go of 2026-12-24. No default, criterion or constant of the model changed. **R2 does not count toward the benchmark, and its values are no candidate for a default** (they are wrong for moist air). The benchmark stays at 228.3 K, outside the range.

**Runs.** Release build of the branch; its model code is identical to main (de9205a). *Control:* the unchanged case for 61 days (`out/q236/start61`) is bitwise identical to `out/bench/thai_ben1_accept` (8 fields and all rows of `diagnostics.csv`). *R2:* `cases/bench/thai/ben1_lwdry_sens_t21.toml` unchanged, 1098 days, mean of days 366–1098, 2 threads, 47 min, `out/q236/r2`; closure of the air's energy −0.02 W m⁻².

**Expected** (case header, before the run): globe 213–225 K, night colder by up to 20 K, day much less. Limits: R2 minus control ≤ −2.4 K main cause, > −1 K not, between undecided.

**Found: globe 228.3 → 212.9 K, −15.4 K. By the fixed limit the dry-air longwave is the main cause.** The answer is far from the limit, and larger than expected: the globe ends 0.1 K below the expected span, the night falls by 28 K instead of at most 20.

Beside it, no verdict (area-weighted halves; W m⁻², T_s in K):

| | control | R2 | R2 − control | ExoCAM | LMD-G | ROCKE-3D | UM (9 / 15 bands) |
|---|---|---|---|---|---|---|---|
| T_s globe | 228.3 | 212.9 | −15.4 | 220.7 | 217.3 | 215.9 | 206.3 / 209.6 |
| T_s day | 262.4 | 259.3 | −3.1 | 257.3 | 259.9 | 265.4 | 261.3 / 260.5 |
| T_s night | 194.2 | 166.6 | −27.6 | 184.0 | 174.7 | 166.4 | 151.3 / 158.7 |
| coldest / warmest cell | 176.3 / 311.9 | 158.0 / 317.2 | −18.3 / +5.3 | 168.9 / 306.3 | 153.2 / 309.1 | 150.4 / 320.6 | 146.2 / 318.1; 154.2 / 317.6 |
| longwave down, globe | 86.1 | 55.4 | −30.7 | 63.1 | 56.9 | 63.8 | 41.3 / 45.6 |
| longwave down, day / night | 100.2 / 71.9 | 72.2 / 38.6 | −28.1 / −33.3 | 75.9 / 50.4 | 69.8 / 43.9 | 90.7 / 37.0 | 54.8 / 27.8; 59.0 / 32.2 |
| OLR, globe | 166.2 | 167.0 | +0.8 | 161.3 | 160.8 | 163.7 | 160.2 / 160.9 |
| OLR, day / night | 234.1 / 98.3 | 262.9 / 71.2 | +28.8 / −27.1 | 238.1 / 84.6 | 249.4 / 72.3 | 263.8 / 63.6 | 270.2 / 50.2; 264.0 / 57.8 |
| absorbed starlight | 165.5 | 165.5 | 0.0 | 161.5 | 160.3 | 163.9 | 160.8 / 161.1 |

- **Would 209.5–223.5 K hold?** 212.9 lies inside. It is 0.1 K below the published span itself (213–220). Not a pass: this is no benchmark run.
- **The run is still cooling slightly:** the snapshots end at 211.3–212.3 K, and 1.5 W m⁻² more leaves at the top than comes in (control 0.7).
- The night's longwave and temperature are now among the published ones; day and night differ by 93 K (control 68; models 73, 85, 99, 110 / 102). Exact split of the −15.4 K: contrast −9.2, greenhouse −6.5, imbalance +0.3 K. The starlight plays no part.
- **15 K is three times the 4.8 K that were to be explained.** R2 is now 2.9 to 7.8 K *colder* than the three models whose files reproduce Table 4, although it absorbs 1.7 to 5.3 W m⁻² more starlight. So removing this error leaves a smaller one of the other sign.
- The offline estimate of 2.6 K in the entry "2026-12-23" kept the temperature pattern fixed and was far too small, as that entry warned.

**Not known.** Where the remaining cold difference comes from (the heat brought to the night side is a candidate, not measured). The constants were checked against the line-by-line code on generic columns and on the control's cells, not on R2's own, colder state. Whether a repair that also holds in moist air would give the same 15 K. What it would do to Earth: only the offline numbers of the entry "2026-12-23 (2)" exist. No second run with other values was made.

*In plain words.* We ran this dry planet once more, with only the heat radiation of dry air set to what an exact calculation gives. The planet became 15 degrees colder, almost all of it on the night side; the day side changed by 3 degrees. So the false blanket of our dry air is the main reason why the planet was too warm.
With it gone the planet lies in the published range, near its cold end, and now slightly colder than most of the other models: another, smaller error had been hidden. This was a test, not a repair: the values used would be wrong for Earth.

## 2026-12-28 (licences-of-the-longwave-tables) — question 386 decided by the owner

The owner agreed to the coordinator's proposal and asked for an entry in the roadmap, to be asked about it again at the very end. Docs only.
- The tables of longwave strengths computed from AER's and HITRAN's data stay where they are, on six public working branches (`lw-few-band`, `lw-dry-repair`, `lw-info-year`, `longwave-ozone`, `tilt-low-cloud`, `investigation-dry-planet`), with `LONGWAVE_TABLES_NOTICE.md` beside them. None is on `main`; the default longwave does not use them.
- Any new table uses openly licensed sources wherever possible (SPEC.md P11).
- **To be asked again at the very end of the plan** (SPEC.md, after P11).
- *Known so far, not checked in depth:* lines of CO2, methane and N2O could come from HITRAN (free, asks to be cited, no statement on commercial use found) or ExoMol (CC BY-SA 4.0); the vapour continuum is the hard part, since the usual model, MT_CKD, is AER's.

## 2026-12-29 (docs-low-co2) — Known fault of the longwave below 348 ppm CO2; the repair failed (questions 390 to 394)

Documents only; no code, default or criterion changed. The repair and its tools stay on the unmerged branch `lw-low-co2`.
- **The fault** (`docs/plans/hot-top-without-co2.md`): at zero CO2 the longwave's CO2 term is about -45 at every height and takes away the vapour's opacity. Items 4 and 6: outgoing longwave 43 and 34 W/m2 rms off, cooling at sigma 0.053 2.0 and 1.4 K/day where RRTMG has 9.7 and 7.0. Both items are held.
- **Below 348 ppm no case is to be trusted** (`docs/radiation/calibration.md`, one line in `docs/tested-range.md`): rows outside their limit 36, 28, 22, 19, 19, 16 of 42 at 0, 10, 50, 100, 180, 280 ppm, none at 348. At 280 ppm the misses are small, at the ground of Earth columns 5.9 against 5.7 W/m2 rms.
- **The repair failed** (`docs/plans/longwave-low-co2.md`, section 7): 94 rows missed; Earth columns, outgoing longwave at 0 ppm 27.1 W/m2 rms (today 7.2, limit 6.6). It keeps the vapour whole, but then CO2 hardly acts in moist air: 4.3 W/m2 from 0 to 348 ppm, RRTMG 24.1.
- **Decided (394):** known fault, no further form, no cap, no fit.

**In plain words.** With less carbon dioxide than the air had in the late 1980s our heat formula makes mistakes: small ones for the air before industry, large ones for planets without any. We tried to mend it and it didn't work. Now the documents say so where one would look before starting such a planet or an ice-age Earth. The Earth of today isn't touched.
