# Where do the 19 K of the red star's planet come from? (29 Dec 2026)

**Information, saved files only. No run, no constant, no default touched; never a target of tuning.** Our AD Leo planet at 82.5 % has 289 K, the paper's (Shields et al. 2013) about 270 K. Beside it our Hab 1 run (2600 K star), 3 K warmer than the warmest of its four published models.

## What each explanation would show (written before the numbers were read)
*Known when this was written:* T_s, ice, albedo, column water, cloud cover, sunlight at the ground of the item 5 pair; T_s, cloud cover, albedo of Hab 1 and of its models. *Not yet read:* everything clear-sky, the cloud effects, the greenhouse, sunlight taken up by the air, all of this in the four models too.

The four models of Hab 1 are the yardstick, because Shields et al. print no budget. "Outside" = beyond all four.

| | Hab 1 would show | item 5 would show |
|---|---|---|
| **1. Vapour takes up too much red light** | the air's share of the incoming light above all four; clear-sky albedo below all four | clear-sky albedo very low, the air takes a larger part of the light than the ground does |
| **2. Clouds** a) reflect too little, b) hold back too much heat | a) cloud effect on sunlight weaker than all four; b) cloud effect on heat stronger than all four | a) the red star's planet reflects less by its clouds than the Sun's planet, by more than the paper's own two stars differ |
| **3. The clear air holds back too much heat** | clear-sky greenhouse, as a share of the ground's emission, above all four, or above them for the same column water | cannot be told from item 5 alone: there is no number to hold it against |

- **Shared sign:** an explanation counts as shared only if it is outside in Hab 1 in the warming sense *and* its item 5 column agrees. Inside the four = no support. More than one may hold.
- **In kelvin:** ground emission = outgoing heat / (1 - greenhouse share). The difference of the ground's emission temperature to each model is split exactly into clear-sky sunlight, cloud effect on sunlight, imbalance, clear-sky greenhouse, cloud effect on heat (logarithmic means). The split names where the difference *sits*, not what caused it: warmer air holds more vapour, which appears under 1 and 3.
- **End:** these three, then stop.

---
# Read (29 Dec, after the above was pushed as 8f2daac)
Tool: `tools/red_star_warmth.py`. It repeats the cloud effects printed for the four Hab 1 models (Sergeev et al. 2022, Table 4) within 0.6 W/m², and for LMD-G the light taken up by the air two ways (87.2 and 87.0 W/m²).

**Answer: not settled.** Hab 1 gives no shared sign for red light in vapour or for clouds. One known part is found, our longwave in Earth-like air: about a quarter of the push needed [estimate]. The rest has no proven cause; clouds under AD Leo are the open suspect.

## 1. What the paper has
- **Gases** (p. 11, 20): CO₂ held at 400 ppm, ozone zero, CH₄, H₂O, O₂ "Earth-like", CH₄ without a number. **So the case lies outside the registered fault, which begins below 348 ppm.** Nothing of the 19 K is explained by that.
- **It prints no global budget:** no sunlight taken up by planet, air or ground, no cloud effect, no greenhouse, no column water. What it has:

| | red star | Sun | page |
|---|---|---|---|
| T_s, ice edge at 90 % / 100 % | 288 K, 58.6° | 287 K, 58.3° | 20 |
| mean albedo, almost frozen, at 74 % / 93 % | 0.51 | 0.55 | 21 |
| planetary albedo over open water, 64 % cloud: **a one-dimensional estimate, not the climate model** | 0.234 | 0.319 | 43, Table 2 |
| only as curves or colours against latitude: surface temperature, rain, heating by light, cloud difference, surface albedo | | | 52 to 57 |

- **How much of the 19 K is melting ice** (Fig. 17, p. 60, read from the drawing): with ice and snow darkened to 0.2 the paper's own red star planet has about 283 K at 82.5 %, 13 K more than with bright ice. Our planet has hardly any ice left. So the push that has to be explained is worth **about 6 K; the ice makes 19 of it** [inference].
- **The same in light:** the paper's planet needs 90 instead of 82.5 % of the light to look like ours, about 20 W/m² more taken up at an albedo of 0.2 to 0.25 [computed].

## 2. Our two planets, W/m²
| | red star, years 16 to 25 | red star, year 1 | Sun, year 1 |
|---|---|---|---|
| T_s, ice | 289.0 K, 6 % | 285.6 K, 9 % | 282.6 K, 13 % |
| light arriving / taken up | 280.5 / 229.9 | 280.5 / 231.1 | 280.5 / 188.3 |
| albedo, all / clear sky | 0.180 / 0.051 | 0.176 / 0.057 | 0.329 / 0.152 |
| share of the light taken by air / ground | 0.41 / 0.41 | 0.40 / 0.43 | 0.17 / 0.51 |
| surface albedo | 0.074 | 0.082 | 0.124 |
| cloud effect on light / heat / both | −36.2 / +28.5 / −7.8 | −33.4 / +25.2 / −8.2 | −49.5 / +29.3 / −20.2 |
| clear-sky greenhouse, share of the ground's heat | 0.353 | 0.336 | 0.329 |
| column water | 29.8 kg/m² | 23.3 | 15.3 |
| cloud cover | 0.63 | 0.60 | 0.68 |

The Sun's planet has no year without ice, and in year 1 it is far from balance (−28 W/m² at the top). So its column shows the star's effect only roughly.

## 3. Hab 1, ours and its four models
| | ours | ExoCAM | LMD-G | ROCKE-3D | UM | ours is |
|---|---|---|---|---|---|---|
| T_s | 248.6 | 245.6 | 242.2 | 244.0 | 231.6 | above all |
| light taken by the air, share | 0.448 | 0.460 | 0.388 | 0.372 | 0.430 | inside |
| light taken by the ground, share | 0.336 | 0.313 | 0.419 | 0.401 | 0.279 | inside |
| clear-sky albedo | 0.073 | 0.058 | 0.096 | 0.029 | 0.077 | inside |
| cloud effect on light | −32.2 | −37.9 | −21.8 | −44.6 | −48.1 | inside |
| cloud effect on heat | +10.6 | +15.5 | +5.1 | +9.3 | +10.1 | inside |
| column water, kg/m² | 6.7 | 7.7 | 6.4 | 3.9 | 4.9 | inside |
| **clear-sky greenhouse, share** | **0.171** | 0.134 | 0.127 | 0.144 | 0.087 | **above all** |
| day half / night half | 0.270 / −0.013 | 0.245 / −0.095 | 0.244 / −0.128 | 0.249 / −0.063 | 0.220 / −0.284 | above all, both |

Where our extra warmth sits (ground's emission temperature, K): clear greenhouse +2.9, +3.4, +2.1, +6.3; clouds and light +2.0, −3.6, +4.4, +5.8; clouds and heat −1.9, +1.7, +0.2, −0.6; clear-sky light −1.2, +1.8, −3.5, +0.3.

## The three explanations against what was written before
1. **Vapour takes up too much red light: no support.** Inside the four in both rows. In item 5 air and ground take equal shares, not the air more. The older column check (clear sky, 3000 K star) has the light sent back right within 1.5 W/m² rms, too little for more than about 1 K. *Limit:* AD Leo's planet holds four times the water of Hab 1, and its measured spectrum was not in that check.
2. **Clouds: no shared sign, but not cleared for item 5.** Hab 1 is inside in both rows; the four models are so far apart (−22 to −48) that this is a weak test. In item 5 our two stars differ by 0.153 in albedo in year 1. The paper's one-dimensional numbers, with our ice added, give about 0.11. That is some 11 W/m² too little sent back under the red star [rough estimate; a layer estimate against a climate model].
3. **Clear air holds back too much heat: outside in Hab 1, but not by a shared fault of the longwave.**
   - *Hab 1:* against RRTMG in this run's own columns our outgoing longwave is right on average (−0.2 W/m²). So the larger share comes from the state of its air and ground, most strongly on the dark side, where our ground is less cold beneath the air than in all four models.
   - *Item 5:* in 24 columns of our own Earth, the nearest thing to this planet (289 K, 30 kg/m²), our clear-sky outgoing longwave is **6.0 W/m² too small** on average, and 3.8 in moist adiabats. This is known, not new. The earlier column estimate for a whole Earth with a better longwave was +3.8.
   - *So:* 4 to 6 of the about 20 W/m² needed, **about a quarter** [estimate].

*Where the −6.0 and −0.2 come from:* `out/lowco2/means.txt` of branch `lw-low-co2`; mean error at 0 ppm plus the difference of the two changes from 0 to 348 ppm (Earth 3.0 − 33.1 + 24.1; Hab 1 8.1 − 25.9 + 17.6). They fit the rms there, 6.3 and 2.1. The columns are at 348 ppm, not 400, and one per latitude, not weighted by area.

**What stays open:** about 14 W/m². The paper's model has errors of its own, which we cannot see. **Three explanations read: stop, as ordered.**

**What would decide it (not started, needs an order):** columns of the saved year 25 of the red star's planet, clear and cloudy, through RRTMG with AD Leo's spectrum, about 128 columns at one thread. It would give the errors in light, clouds and heat for exactly this planet. It uses no 3-D run and is never a target of tuning.

*Figure `docs/figures/red_star_warmth.png`:* left, each row's four models as grey dots on a bar, ours as a blue diamond: inside the bar for the light and the clouds, to the right of all four in the three greenhouse rows. Right, our extra warmth against each model by place: the clear greenhouse lies on the warm side for all four (2 to 6 K), and so does, much smaller, the heat of growing ice (0.4 to 1.7 K, "not in balance"); clouds and light scatter from −4 to +6 K.
