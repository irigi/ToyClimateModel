# Pass rules for planet items 4, 5, 6 and THAI Hab 1 (P7)

2026-12-28, owner's decision 5: the rules now, one information run of Hab 1, the judged runs after the repairs. **Everything here is a proposal** until the coordinator, the advisor and, where a criterion is touched, the owner have agreed. SPEC.md is quoted, not changed. "Settled", "year" and "undecided" are used as defined in each section.

## Hab 1 (second case of item 3)

**SPEC.md:** "Global-mean, day-side and night-side surface temperatures, cloud cover and planetary albedo within the multi-model range widened per P-2." One run.

### Rule
| row | four models (ExoCAM, LMD-G, ROCKE-3D, UM) | source | accepted (P-2) |
|---|---|---|---|
| global T_s [K] | 245.6, 242.2, 244.0, 231.6 | Sergeev et al. 2022, Table 4 (p. 9) | **224.6 to 252.6** |
| day-side T_s [K] | 266.9, 264.8, 263.7, 260.7 | the models' own files; Fig. 2b prints 268, 266, 264, 261 | **257.6 to 270.0** |
| night-side T_s [K] | 224.2, 219.6, 224.2, 202.4 | files; Fig. 2c prints 224, 220, 224, 202 | **191.6 to 235.1** |
| cloud cover, global | 0.50, 0.28, 0.77, 0.60 | files; the paper prints only 77 % | **0.028 to 1.017** |
| planetary albedo | 0.24, 0.22, 0.27, 0.28 | Table 4 | **0.19 to 0.31** |

- **The cloud row can't fail in practice:** the models differ so much that nearly any cover is allowed. That is P-2 as written; I add no tighter number.
- **The paper's albedo is not reflected over incoming light.** It is the mean of every lit point's own albedo (the authors' tool; repeated from their files: 0.242, 0.218, 0.274, 0.281). Reflected over incoming light the same files give 0.227, 0.193, 0.227, 0.291. We measure ours the paper's way and print the other beside it. The earlier "0.197, only 0.007 above the edge" compared two different things.
- **Day side** = longitudes within 90° of the point under the star, a cell on the border counted half; the same cut is applied to the four models' files. The paper's own cut gives up to 1.3 K more by day.
- **Measured** over the last 3660 days: ten blocks of 366 days (60 orbits), a snapshot every 6 days, area means. The error is 95 %, from the spread of the blocks.
- **Settled:** see below. An unsettled run gives "undecided".
- **Words:** *met* = settled and all five rows inside with their whole error; *not met* = settled and at least one row outside with its whole error; otherwise *undecided*. A temperature row is also undecided if it is inside only because of the heat of growing ice (at most that heat divided by 1 W/m²/K, a weak response; a guess).
- **Tool:** `tools/thai_hab1.py`; ranges from `tools/thai_hab1_reference.py`.

### Settling: the test of 9.5.2 can't be met by this case
In the scouting run the planet still lost 2.3 W/m² after 20 years. This is **the heat of sea ice still growing on the dark side**, not a fault in the balance: loss and stored heat agree within about 0.1 W/m². The loss fell from 7.7 (years 2 to 3) to 2.3, about as one over the square root of time. At that pace 0.3 W/m² takes over a thousand years [estimate]; at our cap of 50 m ice is thrown away and the loss goes on. The surface under the THAI models is only a change of albedo at freezing in the protocol; how each treats ice thickness is not printed.

Proposed own check, printed beside 9.5.2 as written: (a) the trend of T_s over the ten blocks is below 0.02 K/yr *with* its error; (b) the net flux at the top plus the heat of growing ice, of snow piling up on it, and of what is discarded above the caps is within 0.3 W/m². The protocol itself asks for ±1 W/m² or no visible trend over ten years (Fauchez et al. 2020, p. 713). The planet's weather swings over about ten orbits, so (a) may need more than 20 years to be shown.

### Set-up against the paper
| | paper | ours | difference |
|---|---|---|---|
| sunlight | 900 W/m², always over one point, no tilt, circular | same; global mean 224.8 instead of 225.0 | none that matters |
| path of light | not printed | slanted by the local sun angle, cut at a cosine of 0.05 | – |
| star | BT-Settl 2600 K, Fe/H 0 (gravity not printed) | the same spectrum, log g 5.0 (5.5 gives the same shares within 0.007) | **our shortwave was fitted for 3000 to 3400 K and the Sun** |
| air | 1 bar N₂, 400 ppm CO₂, 28 g/mol, no ozone | same, no ozone | heat absorbed by N₂ alone is missing |
| longwave | – | semi-gray, fitted at 260 to 300 K | **the dark side is far colder; in dry air (Ben 1) this formula made the planet about 13 K too warm** |
| phases | water, ice and snow; "freezing" | ice below 271.35 K, latent heat of ice only at the surface | sea ice insulates and can grow to 50 m |
| ocean | slab 100 m, 4·10⁶ J/m³/K, no transport | slab 1 m, same heat capacity per volume, no transport | as the UM; "does not affect the time averaged steady state" (p. 3) |
| albedo | 0.06 water, 0.25 ice or snow | same | – |
| roughness | 0.01 m, heat 0.001 m | same | – |
| start | 300 K everywhere, dry, at rest | 300 K, at rest, humidity of our standard start | gone after weeks |
| smoothing | each model's own | ∇⁸, 2.4 h at the smallest wave | open (owner's decision 2) |
| grid, top | 4° × 5° or finer, top 1 to 10 Pa | T21 (5.6°), 26 levels, top layer 0 to 5 hPa | coarser, no upper stratosphere |
| mountains' wave drag, CO₂ frost | off | none | – |

SPEC.md P-5 names "blackbody spectrum" for the star; the paper wins on the set-up of a benchmark (P-3), so the case uses the paper's. The spectrum is not in git (no licence stated): `tools/star_spectra.py` says where it comes from and converts it.

### The information run: what it is read for, written before its numbers
Case `cases/bench/thai/hab1_info_t21.toml`, today's defaults (main aa0e175), T21, 7320 days. **It gives no verdict**, whatever its rows say, and it does not count.
1. **Does it settle by the proposed check, and how long would the judged run have to be?**
2. **Does the loss at the top equal the heat of growing ice and snow** (within 0.3 W/m²)? If not, the explanation above is wrong.
3. **Where each row lies** (inside, outside, undecided) and how far from the nearest edge. Only to know which rows are at risk.
4. **Is 95 % error small enough** for the rows to be decided at all?

*Rows tried once on an older run* (q46, blackbody star, days 4392 to 7320), as the rules ask: T_s 248.5 / 267.1 / 229.8 K, cover 0.57, albedo 0.220 (other definition 0.205). All five inside. So these limits were **not** written blind; they follow from SPEC.md and the published numbers alone.
*Expected* [guess]: much the same, T_s 245 to 251 K, the night side nearest to its warm edge.

### Questions
- **365. Which albedo?** *Recommended:* the paper's way, against Table 4 (narrower). Reflected over incoming light would be 0.143 to 0.340.
- **366. May Hab 1 be judged with the own settling check?** By 9.5.2 as written it can never be judged. *Recommended:* yes; the owner decides, since 9.5.2 is a criterion.
- **367. Star:** the paper's spectrum or a blackbody (P-5)? *Recommended:* the paper's.
- **368. T21 or T42** (all four items; P-5 calls T21 a preview)? *Recommended:* judge at T21, where all planet items but 1 and part of 2 were judged, and repeat at T42 only if a row is undecided. Hab 1 at T42 would take about 2 days [estimate], over the 24 h limit.
- **369. "Year"** in 9.5.2 for these planets? *Recommended:* 366 days (60 orbits) for Hab 1, and for the others the whole number of orbits nearest to 365 days. One orbit of 6 days would make "ten years" two months.
