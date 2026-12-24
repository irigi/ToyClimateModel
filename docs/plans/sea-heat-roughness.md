# A roughness of its own for heat and vapour over open water: proposal and pass rule

Branch `sea-heat-roughness`, 2026-12-24 (stage 1, line 2; owner's decision of 2026-12-24). **Nothing is built, and the
proposed form has not been put on the saved year.** Numbers here come from published formulas and the present law:
`tools/sea_heat_roughness_refs.py`. Option only; the default stays as it is.

**Accepted and frozen by the coordinator on 2026-12-24 (questions 247–249) with one change: no planet key for the viscosity.** The air formula already in
the code is shared; the error for other gases is a recorded limit. Only the lines that named the key were changed (sections 3, 4 B2, 6), before any code was written.

## 1. The published forms
U = wind, u* = friction velocity, ν = kinematic viscosity of the air, z₀ₘ = roughness for momentum, R = z₀ₘu*/ν.

| form | z₀ for heat / vapour | source, opened | numbers in it | other pressure, gas, gravity |
|---|---|---|---|---|
| **smooth surface** | 0.40 ν/u* / 0.62 ν/u* | IFS Cy41r2 Part IV eq. 3.26, section 3.2.4 (ii), citing Brutsaert (1982) | none has a unit | carries over: ν holds pressure and temperature |
| Zeng et al. (1998) | z₀ₘ exp(2.57 − 2.67 R^¼), both | Brunke et al. (2003) eq. A36, citing Brutsaert (1982) | none has a unit | carries over |
| Fairall eq. 35 | z₀ₘ exp(3.4 − 3.5 R^¼), both | Fairall et al. (2003) p. 583 | none has a unit; fitted to ships | carries over, but only inside R = 0.1–100 |
| COARE 3.0 | min(1.1e-4 m, 5.5e-5 m · R^−0.6), both | Fairall et al. (2003) eq. 28 | **two lengths in metres**, fitted to ships | does not: ν enters only through R |
| COARE 3.5 | min(1.6e-4 m, 5.8e-5 m · R^−0.72), both | NOAA's code `coare35vn` | **two lengths in metres** | does not |
| CAM 3.0 | heat 2.2e-9 m stable, 4.9e-5 m unstable; vapour 9.5e-5 m | NCAR/TN-464 §4.10.2 (Large & Pond 1982) | **plain Earth lengths**, a jump at neutral | does not |
| IFS Cy49r1 (2024) | the smooth form plus a part that grows with the waves, about (z_ν z₀ₘ)^½ | IFS Cy49r1 eqs. 3.30–3.34 | "a tuning coefficient" 0.25 and a wave model | not without waves |

Fairall et al. write the general law as z₀ = (ν/u*) f(R) (their eq. 7). COARE's own fit (eq. 28) leaves that shape: with
ten times the viscosity its cap stays 1.1e-4 m, although a layer ten times thicker lies on the water.

C_H / C_E × 1000 at 10 m, neutral, on the model's own momentum roughness:

| wind [m/s] | now | **smooth** | Zeng | eq. 35 | COARE 3.0 form | C_D |
|---|---|---|---|---|---|---|
| 2 | 0.89 | 1.04 / 1.08 | 0.98 | 1.02 | 1.04 | 0.89 |
| 5 | 1.07 | 1.04 / 1.08 | 1.10 | 1.11 | 1.11 | 1.07 |
| 10 | 1.44 | 1.14 / 1.17 | 1.24 | 1.19 | 1.14 | 1.44 |
| 20 | 2.07 | 1.28 / 1.32 | 1.25 | 1.12 | 1.23 | 2.07 |
| 30 | 2.68 | 1.40 / 1.45 | 1.18 | 1.01 | 1.31 | 2.68 |

Measured from ships (Fairall et al. 2003, vapour): 1.08 at 5 m/s, 1.20 at 18 m/s. Measured for heat (Edson 2009, Fig. 9,
bin means read by eye): about 1.0 at 3–5, 1.2 at 8–12 m/s; bars about ± 0.4.

## 2. Recommendation: the smooth-surface form
**Principle, in this order:** (1) no number with a unit, because such a number is an Earth length; (2) inside the
measurement error where there are measurements; (3) no collapse and no blow-up where there are none, because storms and
other planets go there; (4) heat and vapour kept apart if the source prints them apart. How much heat it gives is not a reason.
- (1) removes COARE 3.0/3.5 and CAM 3.0. (2) leaves smooth and eq. 35; Zeng is about 9 % (rms) off below 10 m/s.
- (3) decides. Eq. 35 is fitted for R up to 100. The model reaches R = 460 at 30 m/s on Earth and 4600 at 10 bar; there eq. 35
  falls to 1.01 and 0.62. **Inside its range eq. 35 follows the ship data better:** measured z₀u*/ν falls to 0.1–0.2 at R = 40–80
  (Fig. 13, by eye), the smooth form keeps 0.62. That costs about 7 % of C_E at 20 m/s.
- (4) heat 0.40, vapour 0.62: 3–4 % apart. Heat spreads more slowly in air than vapour. COARE uses one value because its heat
  data were too weak to tell; CBLAST (Edson 2009) argues against equal values but finds vapour *lower*, the other way round. This
  difference is smaller than any measurement error: it follows the source, it is not established by the data.

**Against it:** ECMWF used this form until Cy49r1 and then added waves, because exchange grows in strong wind. The new part needs
a wave model and a number called tuning, so it fails (1). If the waves matter, the smooth form is too low in storms, not too high.

**Constants**

| constant | value | source | Earth data? |
|---|---|---|---|
| α_H, α_Q | 0.40, 0.62 | IFS Cy41r2 eq. 3.26 after Brutsaert (1982; book, not opened) | no; they belong to heat and vapour **in air** (our reading) |
| μ₀, T₀, S | 1.717e-5 kg m⁻¹ s⁻¹, 273 K, 120 K | ECMWF code, already in `rain_evaporation_ifs.rs` | a property of air |
| κ | 0.4 | as now | no |

## 3. How it enters the model
**Viscosity.** ν = μ(T_L)/ρ_L of the lowest level, μ(T) = μ₀ (T/T₀)^1.5 (T₀ + S)/(T + S). ρ already holds pressure, temperature and
the gas constant. At 288 K, 1013 hPa: 1.463e-5 m² s⁻¹; COARE's own formula gives 1.459e-5. The IFS documentation uses a fixed 1.5e-5.
- **Limit of the option, other gases:** the model knows a gas only by R and c_p, and μ stays that of air. C_H is then off by about 1.5 % in CO₂ and 5 % in H₂
  (from the viscosities in a COMSOL manual page, its table 5-2). Pressure, temperature and the gas constant do act, through ρ.
- Not covered: α_H and α_Q in other gases (the formula with Prandtl and Schmidt number is in Brutsaert 1975/1982, not opened).

**Friction velocity.** As the source defines it: u* = C_D^½ |V| of this step and this tile, with |V|² = u² + v² + w_g². C_D
needs only z₀ₘ and Ri, so there is no loop and no stored value.

**Lower limit in calm.** Under very stable air C_D goes towards zero and ν/u* without bound. The source is silent. Ours: u* is never taken below
κ w_g / ln(z_L/z₀ₘ), the neutral friction velocity of the gust alone. No new number.

| | 0.1 bar | 1 bar | 10 bar |
|---|---|---|---|
| ν at 288 K [m² s⁻¹] | 1.5e-4 | 1.5e-5 | 1.5e-6 |
| z₀h in calm (largest) | 2.3 mm | 0.23 mm | 0.023 mm |
| C_H × 1000 at 10 m, wind 2 / 10 / 30 m/s | 1.29 / 1.37 / 1.66 | 1.04 / 1.14 / 1.40 | 0.86 / 0.97 / 1.21 |

- **Calm:** z₀h is larger than z₀ₘ (floor 1.5e-5 m). That is right for a smooth surface, and exchange rises where the present law is too low.
- **Storm:** z₀h shrinks as 1/u*, z₀ₘ grows as u*²; C_H rises slowly instead of following C_D. C_H/C_D at 30 m/s: now 1.0, then 0.52.
- **Refused at load:** together with `z0_ocean` (fixed lengths); without gustiness (w_g ≤ 0); if the largest z₀ would exceed 2 m, the height
  of the 2 m diagnostics (needs about 1/6000 bar; water boils away long before).

**Where it goes in the code**
- *Louis functions:* only ln(z/z₀h) and ln(z/z₀q) change; F(Ri) keeps z₀ₘ, as over land now. A second coefficient C_E for vapour is added.
- *2 m diagnostics:* temperature with z₀h, humidity with z₀q (now one fraction serves both). **2 m values over the sea change even for the same
  air**, so the Earth year must be compared on the lowest level too.
- *10 m wind and gust:* use z₀ₘ and u*, unchanged; they change only through the stability of the changed fluxes.
- *Tropical storms:* the potential-intensity map uses a constant C_k/C_D = 0.7 (owner, question 114) and is not touched. Resolved storms get less
  heat from the sea per drag; weaker storms are **expected**, not measured.
- *Mixed cell:* the water tile gets its own lengths from its own C_D. Sea ice (1e-3 / 1e-4 m), snow and land are not touched. The model has no lake
  tile. The slab ocean is the same water tile, so it is included.
- *Key:* `[boundary_layer] ocean_scalar_roughness = "momentum"` (default, today's code path) or `"smooth"`.

**Seen on the way, not changed (no coding error):**
1. The momentum floor of 1.5e-5 m is an Earth length. Sources use 0.11 ν/u* there: ten times more at 0.1 bar. At 2–3 m/s this makes C_D 8–10 % low on Earth. Question 248.
2. In a coastal cell the water's z₀ₘ comes from the cell's mean u*, land included, as SPEC.md says ("the stored u*").
3. In light wind and unstable air the present law gives 25–40 % less heat than all three published laws (2–3 m/s, table in section 4).
   Mostly the Louis function, not the roughness; this repair removes only a part.

## 4. Pass rule (offline and single column)
**Reference:** COARE 3.0 with its own momentum roughness, 1013 hPa, 288 K, 10 m; for stratified air also COARE 3.5 and CAM 3.0. Its printed accuracy: "about
5 %" at 0–10 m/s, "better than 10 %" at 10–20 m/s; against its own data 4.0 % rms. No Earth climate number is used.

**Known when the limits were set.** For neutral air the values of all forms, the proposed one too, were computed to choose between them, so
A1–A3 are **not blind**. A4 was written from the published laws and the present law only; the proposed form was not computed there. B and C: nothing known, except C2 as stated.

| | test | pass | known: present law | known: proposed form |
|---|---|---|---|---|
| A1 | C_E neutral, whole winds 1–10 m/s, against COARE 3.0 | rms ≤ 5 % and no point > 10 % | 17.8, 28.9: fails | 3.2, 5.1 |
| A2 | the same, 11–20 m/s | rms ≤ 10 % and no point > 15 % | 53, 69: fails | 6.5, 7.4 |
| A3 | C_H neutral, 1–20 m/s, against COARE 3.0 | no point > 15 % | 69: fails | 8.6 |
| A4 | C_H in stable air (sea − air −1, −2, −5 K) and unstable air (+1, +2, +5 K), each at 5, 8, 10, 15, 20 m/s, sea 285 K, humidity 80 % of the sea's: mean distance in ln outside the band of the three published laws | stable ≤ 0.10 **and** unstable ≤ 0.10, and no point more than 0.05 farther out than now | 0.27 and 0.23: fails | not computed |
| A5 | the same at 2 and 3 m/s | printed, no verdict | unstable 0.30–0.54 | not computed |
| A6 | 21–30 m/s neutral | C_H and C_E within 20 % of COARE 3.0, no fall with wind; beyond it **undecided**, not fail | 72–105 %: undecided | +4 to +10 % |

*Why these limits.* A1, A2: the paper's printed accuracy, in the paper's own statistic (rms). **A 5 % limit on every point would be missed by the proposed form at 3 m/s
(−5.1 %), and also by COARE 3.0's own scalar form on this model's momentum roughness (up to 9 %)**; so the point limit is twice the rms limit (A1) or one and a half times (A2), our choice. A3: 15 % is the error
quoted for vapour by Garratt (1992) and Smith et al. (1996), as cited by Fairall et al.; no printed error for heat was found, and heat is measured worse. A4: 10 % as in A2; the three laws
differ among themselves by up to a factor 1.8 in stable air, so the band is wide. A5: the laws treat gusts differently there. A6: no data; 20 % is **assumed**.

**A4, if it fails:** the same table is made with the proposed lengths inside COARE's own stability functions. If that passes, the verdict is "roughness passes, the
Louis function fails": **undecided**, to the coordinator. If that fails too: **fail**.

| | test | pass |
|---|---|---|
| B1 | off = as before | with the key absent and with `"momentum"`: every existing test, and one 30-day column over sea, ice, land and a mixed cell, bitwise as before |
| B2 | transcription | z₀h, z₀q, μ, ν at five states (μ from the code's one air formula) against values worked by hand from the sources, relative error ≤ 1e-12 |
| B3 | momentum | from the same state: C_D, stress, u*, boundary-layer height bitwise as before, in one step |
| B4 | conservation | the model's own column limits, each scheme and the chain: energy 1e-6 W m⁻², water 1e-9 kg m⁻² s⁻¹; also at 0.1 and 10 bar and in a mixed cell |
| B5 | other tiles | ice, snow and land: lengths and coefficients bitwise as before, in cells of their own and beside water |
| B6 | smooth | wind 0–30 m/s and sea − air ± 10 K: largest jump of C_H and C_E between neighbours falls to ≤ 0.6 of itself when the step is halved (0.5 = continuous) |
| C1 | similarity | 0.1, 1, 10 bar and g = 3.7, 9.8, 24 m s⁻²: z₀h u*/ν = 0.40 and z₀q u*/ν = 0.62 to 1e-12 wherever the lower limit does not act |
| C2 | beside the two other forms without units (Zeng, eq. 35), neutral, 0.1 and 10 bar, R = 0.1–100 | C_H and C_E within 15 % of the nearer one. Known, not blind: −7 to +4 % at 0.1 bar, −6 to +5 % at 10 bar |
| C3 | calm and very stable | wind 0–1 m/s, air up to 30 K warmer, three pressures: all finite, z₀h and z₀q < 2 m, C_H and C_E > 0 |
| C4 | column runs, 30 days, at 0.1, 1 and 10 bar, calm and 30 m/s | no stop, all finite, B4 holds |

**Verdict.** *Pass:* A1–A4, B1–B6, C1–C4 all pass. *Fail:* any of them fails (A4 as described). *Undecided:* only A4 or A6 as described. A failure is
reported at once; no constant is changed to repair it. The other forms are not tried after a failure without a new decision.

**What a pass means:** the formula is right against its sources. It does not mean that Earth gets better, nor that it is switched on.

## 5. What the Earth year will later be read for (fields only; the coordinator sets the sheet)
Over ice-free sea, by latitude and season, land and ice apart: sensible and latent heat; sea − air temperature and humidity on the **lowest level** and at 2 m; wind and
stress; share of stable hours and the heat taken from the air in them; low cloud and radiation at the surface; rain; boundary-layer height; number and strength of storms.
**Expected:** less heat drawn from warm air over the storm tracks; less vapour in strong wind, a little more in light wind. **Not known:** the size. The offline 3.6–5.7 W m⁻² belong to other laws and to unchanged air.

## 6. Draft for SPEC.md §9.4.2 (not entered)
The line "Roughness: ocean Charnock, …" stays word for word. **After it, a new item:**

> - **Option, off by default:** roughness of open water for heat and vapour
>   (`[boundary_layer] ocean_scalar_roughness = "smooth"`; default `"momentum"`, the line above, with
>   z_0h = z_0q = z_0m): z_0h = 0.40 ν/u*, z_0q = 0.62 ν/u* (ECMWF 2016, IFS Documentation Cy41r2,
>   Part IV, eq. 3.26, after Brutsaert 1982). u* = C_D^½ |V| of the water tile in the same step, not
>   below κ w_g / ln(z_L/z_0m). ν = μ(T_L)/ρ_L, μ = 1.717e-5 kg m⁻¹ s⁻¹ (T/273 K)^1.5 · 393 K/(T + 120 K),
>   the viscosity of air, for every gas (C_H about 1.5 % off in CO₂, 5 % in H₂). Neutral
>   coefficient for vapour: κ² / [ln(z_L/z_0m) ln(z_L/z_0q)]. The Louis functions, z_0m, sea ice, snow
>   and land are unchanged. The 2 m temperature uses z_0h, the 2 m humidity z_0q. Not together with
>   `z0_ocean`. *(Owner, 2026-12-24: added as an option; the default changes only by the owner's decision.)*

## 7. Sources
Opened: Fairall et al. (2003), doi:10.1175/1520-0442(2003)016<0571:BPOASF>2.0.CO;2; Brunke et al. (2003), doi:10.1175/1520-0442(2003)016<0619:WBAAAL>2.0.CO;2 (its eq. A20 prints COARE's cap as 1.1e-5; the
paper itself has 1.1e-4, NOAA's code 1.15e-4); IFS Cy41r2 and Cy49r1 Part IV; NCAR/TN-464; Edson (2009), ECMWF workshop; Edson et al. (CBLAST, AMS abstract 108533); NOAA's COARE code; COMSOL CFD manual, table 5-2.
**Not opened (refused):** Brutsaert (1982, book); Brutsaert (1975); Zeng et al. (1998), taken from Brunke; Edson et al. (2013), taken from NOAA's code; Large & Pond (1982), taken from TN-464; DeCosmo et al.
(1996), doi:10.1029/95JC03796, abstract only; Large & Yeager (2004, 2009); Louis (1979).

## In plain words
The model lets high waves carry heat as well as they carry the wind's push. In nature a thin still film of air lies on the water, and heat must creep through it, waves or not. The new rule uses the thickness
of that film. The film is thicker in thin air and thinner in dense air, so the rule also holds on other planets. In a storm the exchange then becomes about half of today's, close to what ships measured up to 20 m/s;
beyond that nobody has measured well. The wind's push, ice and land stay as they are, and the rule stays switched off.
