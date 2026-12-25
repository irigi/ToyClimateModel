# The strength of convection's humidity trigger, as in its source (question 294)

Ordered 2026-12-25 (coordinator, for the advisor's decision of 09:08, item 2). **State: step 1, the source and its possible readings. Nothing built, no rule yet, no choice made here.**
Ruling: one change, the strength of the trigger as in the source; the exit "no rain" and the mixing stay; no constant fitted on a column; off = bitwise as today; valid for any planet.

## 1. The source
**What was read:** Molteni & Kucharski, "Description of the ICTP AGCM (SPEEDY) Version 41", ICTP, 18 pages, the authors' technical note (`reference/raw/papers/speedy` of the main folder, not in git). Pages 2, 4–6 and 16; equations checked on the page images. No source code was opened.
**What could not be had:** the paper itself, Molteni 2003, Clim. Dyn. 20, 175, doi:10.1007/s00382-002-0268-2. The publisher refuses it and no free copy is listed (Unpaywall, OpenAlex, 2026-12-25). So "as in the source" below means the note of version 41. Whether the paper of 2003 differs (its model had 5 layers, the note's has 8) is not known.

| what | text of the note | page, eq. |
|---|---|---|
| Unstable | a level k exists with MSS_N > MSS_{k+h} (saturated moist static energy of the lowest layer above that of the half level) | 5, (6) |
| **Switch** | then active where MSE_{N−1} > MSS_{k+h} (the text calls it "the actual moist static energy at N−1"; the formula prints MSS_{N−1}), **or** where Q_N > RH_cnv Qsat_N **and** Q_{N−1} > RH_cnv Qsat_{N−1} | 5, (7), (8) |
| **Strength** | cloud-base mass flux F* such that the vapour tendency of the lowest layer is "a relaxation of humidity towards the threshold": ∂Q_N/∂t = −g F* (Qsat_N − Q_{N−h}) / Δp_N = −(Q_N − RH_cnv Qsat_N) / τ_cnv | 5, (12) |
| | F* = Δp_N / (g τ_cnv) · (Q_N − Q_thr) / (Qsat_N − Q_{N−h}) | 6, (13) |
| Rain | P = upward vapour flux into the top layer − F^m Qsat there; entrainment on the way | 6, (14)–(18) |
| Mixing without rain | extra vapour flux ε′ F* (0.7 Qsat_k − Q_k) to dry layers above | 6, (21) |
| Constants | RH_cnv 0.9; τ_cnv 6 hours; 0.7; ε′ 0.8. **The largest entrainment is not given** | 16 |
| Layers | N: σ 0.9–1; N−1: σ 0.77–0.9 | 1 |

## 2. What differs from ours
| | source | ours |
|---|---|---|
| Threshold | 0.9 | 0.85, the middle of the range 0.80–0.90 (P5 freeze) |
| Layers | N, N−1, one model layer each | the same σ ranges, 3 and 2 of our levels, layer means |
| Second way in, eq. (7) | yes, without any humidity condition | none |
| Strength at the threshold | **zero for the lowest layer**, grows with Q_N − Q_thr | full strength at once |
| What sets it | the vapour of the lowest layer alone, 6 h | the distance of the whole column from 70 % along the parcel, 2 h |
| Kind of scheme | mass flux: one number F* carries everything | Betts-Miller: every level relaxes by itself; there is no mass flux to scale |
| **Humidity of layer N−1** | **an on/off, in the source too: F* does not contain it** | on/off |

The last line matters, see section 3.

## 3. Which layer closes the trigger? (unchanged model, read now)
`which_layer_closes_the_trigger` in `scm/tests_convection_switch.rs` (test code, not run by default); 200 days, 15 and 7.5 min.

| column | dry steps in which only the lowest / only the upper layer is ≤ 0.85 | the other layer | drying of the lowest layer in a rain step, ours against eq. (12) with 0.85 [Qsat per day] |
|---|---|---|---|
| S5, no clouds | **all / none** | upper 0.89–0.91 | 1.72 against 0.001 |
| S2, clouds | **none / all** | lowest 0.91–0.93 | 2.5 against 0.30 |

Both step lengths give the same.
- **S5: the source's strength acts where the trigger closes.** It would go to zero at the threshold, and the convection could settle at the strength the column needs.
- **S2: it does not.** There the upper layer opens and closes it, and for that layer the source has a switch like ours. The strength would be smaller but not zero at the moment of closing.
- **The globe** (gate, years 2–6, 366 snapshots of the layers' humidity, every place, whether convection was possible or not): tropical sea, only the lowest layer too dry 30 %, only the upper 21 %, both 40 %, neither 10 %. Both layers close it there; how often each ends a shower is not saved.

**A first estimate for S2** [estimate, from these numbers, no run]: the column needs 1.6 mm/day of convective rain and rains 26 mm/day in one step of 16, a mean strength of 0.06. The source's strength with the threshold 0.85 would be about 0.12 of ours when the upper layer closes: twice what is needed. So the showers would become weaker and closer together, **but would probably not end**.
With the threshold 0.9 it would be about 0.04, less than needed; the column would grow moister until something else balances it.

## 4. What "strength as in the source" can mean inside a Betts-Miller scheme
The source gives one condition, eq. (12), for the lowest layer. A Betts-Miller scheme has a tendency at every level, so the condition has to be carried over. Possible readings, **not chosen**:

| | reading | rain at the lowest layer's threshold | for | against |
|---|---|---|---|---|
| **R1** | The whole adjustment (heating and drying, all levels) is multiplied by one factor a, so that the lowest layer dries as in eq. (12): a = [(Q_N − Q_thr)/τ_cnv] / [our drying of that layer] | fades to zero | nearest to the source: there too one number scales everything; energy and water stay closed, because all is scaled alike; the profile stays Frierson's | undefined where our scheme does not dry the lowest layer (needs a stated way out). At most about a sixth to a quarter of today's strength even near saturation [estimate] |
| **R2** | One factor again, but from the water of the column: rain = the vapour that eq. (12) takes out of the lowest layer, a = [Δp_N (Q_N − Q_thr)/(g τ_cnv)] / [our rain] | fades to zero | always defined, since our rain is positive there | in the source the rain is not equal to that vapour (18): the sinking air dries the layers between as well. The source's own rain cannot be computed, **the entrainment constant is not in the note** |
| **R3** | Only the lowest layer changes: there the drying is eq. (12); above, everything as today | stays large above, 2 h, 70 % | touches least | **does not fade**, so the switch stays abrupt; hardly "the strength of the trigger" |

A ramp from 0 at the threshold to 1 at saturation is simpler but is not in the source; not listed as a reading.

**With R1 or R2 four side questions stay, each with an answer in the source that differs from ours:**
1. **Threshold: 0.9 (source) or 0.85 (ours)?** "Strength as in the source" can keep 0.85 as Q_thr: one change. Taking 0.9 too is a second change, of a value from the P5 freeze.
2. **Upper layer:** the source keeps the on/off. A strength that fades for this layer as well would be **our invention**, although S2 seems to need just that.
3. **Second way in, eq. (7):** leaving it out keeps "one change". With it convection could go on with a dry upper layer; but eq. (13) gives a negative flux when Q_N is below the threshold, and the note does not say what happens then.
4. **τ_cnv 6 h beside our 2 h:** 6 h only enters the factor; 2 h then cancels in R1 and R2 for the total, it no longer sets the amount of rain, only the profile's shape stays. That is a larger change than "a softer start".

## 5. Are the constants tied to the Earth?
**Not in their form.** RH_cnv is a share of saturation, valid for any vapour that condenses. The layers are shares of the surface pressure; g and Δp cancel in R1 and stand in R2 as they should. No latitude, no pressure in hPa, no temperature.
**In their origin, yes:** 0.9 and 6 h are chosen for an Earth model, without a derivation in the note, just as our 2 h, 0.7 and 0.85 are. 6 h is a fixed time, not scaled with gravity or rotation. I read the stop condition ("tied to the Earth in a way that is not general") as not met, because this is the same kind of constant the scheme already has. **The advisor may see it otherwise.**

## 6. To be decided before the rule is written
1. Is the technical note enough as the source, since the paper is closed? (The order names "its appendix or technical note"; the paper could still be bought or asked for.)
2. R1, R2 or R3? 3. Threshold in Q_thr: 0.85 or 0.9?
4. **Is the form still wanted, although by section 3 it probably does not end the showers of S2?** After a miss no second form is allowed, so this should be settled now, not after the column test.
