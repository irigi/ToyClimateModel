# Why the convection switches off after one step, and whether other faults share the cause (question 289)

A reading, 2026-12-24, branch `convection-switch`. Documents only: nothing computed, no code, no repair, no proposal for a default or for tuning.
State it starts from: `docs/plans/rain-bursts.md` (278) and `docs/plans/time-step-convergence.md` on its branch (285, 287): convection is on for one step, then off for a nearly fixed number of steps, at every step length.

## 1. The switches: our code beside the published schemes
Code: `crates/toyclim-core/src/physics/convection.rs`. F = Frierson 2007, J. Atmos. Sci. 64, 1959, doi:10.1175/JAS3935.1 (opened, author's copy). S = SPEEDY description, Molteni & Kucharski, version 41, appendix B.2 and B.8 (opened).
P_q = rain the drying would give, P_T = rain the warming would give (F, eqs. 3, 4). τ = 2 h, reference humidity 70 % of saturation along the rising parcel.

| case | our code | source | same? |
|---|---|---|---|
| Parcel not buoyant (CAPE = 0) | nothing (line 410) | F: adjusts from the ground to the level of zero buoyancy; without such a level there is nothing to adjust | in substance. F counts vapour in the buoyancy (section 2d, "virtual pseudoadiabat"), our code compares plain temperatures (line 400). So **ours sees moist air near the ground as less buoyant than the paper does** |
| P_T > 0, P_q > 0 | deep convection, T_ref shifted so that heating = drying (448–490) | F section 2b, eqs. 5–6 | yes. Rain = P_q, so it **fades to zero as P_q goes to zero** |
| **P_T > 0, P_q ≤ 0: the adjustment would give no or negative rain** | **nothing, by default** (429–443, `shallow = "none"`) | **F goes on with a mixing that does not rain** (section 2c): "shallower" (eqs. 7–9, his control run) or "q_ref" (eqs. 10–15). To do nothing is his third, "simplest option": "a certain amount of discontinuity", used as "the limit against which we test the other" two | **the default is a variant of the paper, but not the one it recommends.** Both mixings are in our code, switched off |
| P_T ≤ 0, P_q > 0 | nothing (444, `deep_requires_pt`) | F section 2a: deep convection if "both P_T and P_q are positive"; no other rule given | yes |
| **Humidity of the two lowest layers (σ ≥ 0.9 and 0.77–0.9) not above 85 %** | **nothing** (448, `bl_trigger_rh`) | **F has no such condition.** It is taken from S, eq. 8 (there 90 %) | **no: a part of another scheme, without the part that belongs to it** (below) |
| Memory, separate limit for switching off | none | F, S: none | yes |

### What the paper says of doing nothing
Abstract: "without shallow convection, the convection scheme is largely ineffective at preventing convection from occurring at the grid scale." Section 3b: without it "the relaxed adjustment of the SBM scheme is unable to prevent buildup and rapid release of instability".
Section 4, end: what the tropical circulation is sensitive to "is the abruptness of the convective criterion". The paper does not describe one-step showers or a dependence on the time step; its control rains "most of the time" in the rain belt (section 4a).

### The borrowed threshold
In SPEEDY threshold and strength belong together:
- *Switch* (eq. 8): humidity of both layers above RH_cnv q_sat; **or** (eq. 7) the energy of the second layer alone is high enough. The introduction of the description names the humidity condition only.
- *Strength* (eqs. 12, 13): the mass flux is what relaxes the lowest layer's humidity **towards that same threshold** within 6 h. **At the threshold the convection is therefore zero** and grows with the distance from it.
- Beside it there are two mixings without rain: an additional transport of vapour from the lowest layer to dry layers above, tied to the deep mass flux (eq. 21), and an own "shallow convection" between the two lowest layers, whenever they are unstable, independent of the humidity threshold (B.8, eqs. 64–67, 6 h).

Our code took the switch of eq. 8 and kept Frierson's strength, which dries towards 70 % along the parcel. So **at 85 % the rain does not start from zero but at full strength** (about 45 mm/day in the column of question 278). The drying leads away from the threshold,
and the next step finds the switch open. Nothing is left on when it is off. The combination is in neither source.
The code's comment says openly that eq. 7 and the closure "are not used"; that this turns a gradual scheme into an abrupt one is not said there.

**So, question by question:** does the source stop when the rain would be zero or negative? *Frierson's control does not stop, it mixes without rain; his simplest variant stops.* Our code stops. And one step earlier our code stops for a second reason that Frierson does not have at all.

**Order in the code matters:** the exit "no rain" (P_q ≤ 0) comes *before* the humidity trigger. They are two separate switches. A non-raining mixing would act only in the first case; it would not run in the pauses made by the trigger, where P_q > 0. All exits share one counter (`conv_skipped`), so no saved output says which one acted.

## 2. Where each switch comes from

| switch | who and when | why, and was it there to cure something else? | in SPEC.md? |
|---|---|---|---|
| CAPE > 0 | prototype | the scheme itself | yes, through "Frierson 2007" (§9.4.4) |
| "none" at P_q ≤ 0 | prototype. "Shallower" was made the default on 2026-11-21 and taken back by the **owner on 2026-11-22** (P4, question 13); excluded again for P5 on 2026-12-01 | **Not a choice for its own sake:** with a prescribed sea the Hadley cell fell from 15.6 to 4.7 · 10¹⁰ kg/s, and on Earth the zonal rain correlation from 0.820 to 0.663. In the paper's own setting our version reproduces the paper (−27 against −26 %). Why it collapses over a prescribed sea was never found | SPEC asks for "the paper's shallow-convection treatment chosen and recorded"; `docs/tuning.md` records this **gap as open** |
| `deep_requires_pt` | option in P4; on since the P5 freeze (owner, 2026-12-02) | Frierson's criterion; small effect alone; frozen as a pair with the trigger | no |
| **humidity trigger, 85 %** | built on the **owner's decision of 2026-11-26**, then "not adopted and stays off"; on since the P5 freeze (owner, 2026-12-02) | **Yes, twice something else.** Built against too dry winter air near the sea: convection fell from 53–61 % to ≤ 1.3 % of the samples there, the air did not get moister. Switched on later because the **cloud rows** (shape, energy balance) passed with it; it cost zonal rain correlation (0.87 → 0.82 in the sweep). 0.85 is the middle of the range 0.80–0.90, not a published value | no |
| `release_cape` | question 91, owner 2026-12-17; off | cure for a **result of the trigger**: at 0.3 bar it held back columns with CAPE near 17 000 J/kg, which then grew storms in single cells; with the trigger off that run survived, but kept the storms | no |
| `keep_lowest` | P4 | diagnostic, 0 | no |

- On 2026-11-26 the option put to the owner read "trigger **and closure** … as in SPEEDY" (P4, option 2). The order to build named the trigger only, "relaxation profile otherwise unchanged". So leaving out the closure was ordered; that it makes the start abrupt is not in the records I read.
- The one-step showers were not known when the trigger was adopted (found 2026-12-24).
- The cloud numbers were tuned with the trigger on.

## 3. Do known limitations share this origin?
There are two candidates: **(A)** the trigger, **(B)** nothing done when there would be no rain. "Common origin" can only mean *no mixing without rain while deep convection is off*.

| limitation | for | against | standing |
|---|---|---|---|
| Showers of one step (278) | in the column only a change of A ends them (off or 0.70); A has no closure | 3-D: not tested whether A is the cause | **A: shown in the column**, open in 3-D |
| Cloud from one step's rain (285, 287) | follows from the showers: the cloud is a logarithm of that step's rain | – | **certain** that it hangs on the showers; a fault of its own as well (section 4) |
| No shallow cumulus | the paper's mixing for it is off (B); SPEEDY has two mixings for it, we took neither. A alone would stop deep convection too | – | **certain** that the model has no such scheme |
| BOMEX: one stirred layer, no flux at 1605 m | "Convection does nothing here" (same as dry adjustment only), with both switches at their defaults | which switch acts is not recorded. The boundary-layer scheme stirs 1282 m deep where the detailed models have about 500 m: a fault of its own | B **likely** (*guess*: dry air above 1500 m makes P_q negative). A cannot be the cure: BOMEX has no rain, and A off only allows raining convection |
| Sea air too dry at 10 m | Frierson: without the mixing the scheme fires differently; too little is carried up | **was there before the trigger** (winter 0.70 / 0.67 against 0.80 / 0.82). The paper's mixing *takes* vapour from the low layer, so it would dry it further. What moved the number was `ri_crit`, the mixing depth | **A: refuted for the winter storm tracks. B: speaks against, by sign** |
| Too moist at 850 hPa | P6: "removal-pathway effect: too little convective drying", "with the P5 trigger … rare" (22 % convective rain) | lowering A to 0.80 brought only −1 point in the tropics, where the excess is 18 (−2 over the globe). B brings vapour *to* that height: P6 expected "up or unchanged" and found more vapour in the column (23.9 → 25.4) | A **contributes a little**; B **against** |
| Storm index, rain at the grid scale | Frierson: without the mixing "largely ineffective at preventing convection from occurring at the grid scale"; the 0.3 bar storms sit in columns A held back | Earth is within the limit (1.44, 1.73 of 2.0). With the mixing on it rose, 1.90 → 2.04. At 0.3 bar the storms stayed with A off | **open**; no one-way evidence |

**Result: no single origin.** The showers and the cloud made from them go back to A. The missing cumulus goes back to B. The two meet in one sentence, "nothing mixes while deep convection is off", but they are separate lines of code with separate histories. The dry air at 10 m belongs to neither by the evidence; the moist air at 850 hPa at most in part.

## 4. What other models do for the convective cloud

| model | convective cloud | rain or flux averaged? |
|---|---|---|
| ECMWF 1987, **the source of our logarithm** (Slingo 1987, Q. J. R. Meteorol. Soc. 113, 899, eq. 1) | a + b ln P | **yes: P "is averaged over the three hours prior to a call to the cloud and radiation routines"**; lowest base and highest top of the 3 h |
| Met Office GA7 (Walters et al. 2019, doi:10.5194/gmd-12-1909-2019, sect. 3.4) | a + b ln P | no: "only radiatively active on the time steps in which convection has been diagnosed" |
| **Met Office GA8** (Willett et al. 2026, doi:10.5194/gmd-19-1473-2026, 3.5.1, 3.5.12) | **logarithm given up**, cover = mass flux / (air density × 1 m/s) (eq. 10) | the logarithm "is difficult to justify", and since the cover "does not scale linearly with mass flux the time-averaged CCA becomes **dependent on the level of intermittency**". Besides, the *heating and drying* passed on are smoothed over **45 min** (eqs. 3–4) |
| CAM3 (NCAR/TN-464, eqs. 4.170–4.171) | k₁ ln(1 + 500 M), M = mass flux | none described there; its closure uses up CAPE over 2 h |
| IFS Cy41r2 (Part IV, eqs. 7.21–7.22) | convection is a **source** for a cloud that lives on in the model | needs none: the cloud itself remembers |
| SPEEDY v41 (eq. 28) | root of **all** rain, at most 10 mm/day, plus humidity | none described |
| PlaSim (Reference Manual 16, eq. 3.96, sect. 3.4.4) | 0.245 + 0.125 ln P, 0.05 to 0.8 | none described. Has a **shallow convection** that acts "when the penetrative convection is not operating due to the lack of moisture" |
| ExoPlaSim (Paradise et al. 2022, MNRAS 511, 3272; read as arXiv:2107.07685) | not described in the paper; deep convection after Kuo, shallow after Tiedtke, as PlaSim | not described |
| Isca, SimCloud (Liu et al. 2021, doi:10.5194/gmd-14-2801-2021) | **none**: cloud from humidity only; convection is Frierson 2007 | not needed |

- **The Met Office describes a fault of the same kind in its own model** (there laid to the explicit treatment of trigger and closure) (GA8, 3.5.1): "the effects of convection on one timestep can spuriously prevent it being triggered on the next timestep"; "considered to be unphysical", because over a grid box real convection "does not typically appear and disappear on the timescale of a model timestep".
- **Our code takes the logarithm but not the 3 h mean of its source.** For the option "anvil" `docs/papers/slingo1987.md` says so ("Not done"). The default cloud also uses the single step's rain.
- An average was tried here once, offline, for another purpose (P4 question 13, the fall of cloud in a warm climate), and not built. The column test of `time-step-convergence` shows it is no small matter: −41 W m⁻² longwave and −98 W m⁻² sunlight over a fixed sea with a 2 h mean.

## 5. The cheapest test (described, not run)
**Step 0, by hand, no model:** P_q, P_T and the two layer humidities of the printed BOMEX profile. This tells which exit the first step takes.

**Step 1, single columns, minutes in all.** Two columns that exist: BOMEX (`examples/bomex.rs`) and the shower column of question 278. Existing keys, changed one at a time, at 15 and 7.5 min: as is; trigger 0; `shallow = "shallower"`; both. The programs have to note at each step **which exit** was taken; that is a small addition to the examples, not to the model.

Fixed beforehand:
- *Common origin shown* if **one and the same** change both ends the one-step showers (events longer than 2 steps at both step lengths) and brings the BOMEX flux at 1605 m into its band (0.31–4.36 · 10⁻⁵ m/s) without rain.
- *Common origin refuted* if each fault answers only to its own switch: showers to the trigger, BOMEX to the mixing. **This is what I expect** (guess, from the order in the code).
- *Neither switch is the cause of BOMEX* if the flux at 1605 m stays 0 with both changed. Then the boundary-layer scheme is left.
- *Beside it, by sign only:* does the mixing make the lowest 400 m of BOMEX drier or moister, and 1243 m?

**What it cannot say:** anything about the storm index, the 850 hPa air of the whole tropics, or whether the trigger makes the showers in 3-D. For the last, one 3-D pair with the trigger off would be needed. It is a diagnosis: no result of it is a reason to change a default.

## 6. Certain, and guessed
**Certain (read in code and papers):** Frierson's control mixes without rain where ours stops; the humidity trigger is not Frierson's; it is SPEEDY's switch without SPEEDY's strength, so convection starts abruptly; Slingo's logarithm belongs to a 3 h mean; the Met Office names a fault of the same kind and changed both cloud formula and coupling.
**Guess:** that P_q ≤ 0 is what stops convection in BOMEX; that the trigger makes the showers in 3-D; that the faults are separate, until the test.
**Not opened:** Betts 1986 and Betts & Miller 1986 (only as recorded in P4), Tiedtke 1983, Kuo 1965/1974. No verdict here rests on them.
**Beside it:** `docs/tuning.md` (row 2026-11-21, shallow convection) names the file `f07b.pdf` for Frierson's paper; that file is his other paper of 2007, on Kelvin waves. The right one is `f07a.pdf`. The equations quoted there are those of the right paper. Corrected on this branch, 2026-12-24 (file name only).
