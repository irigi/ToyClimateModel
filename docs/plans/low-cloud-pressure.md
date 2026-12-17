# Low cloud at other surface pressures: design

Fable, 2026-12-17. Answers finding 1 of `docs/plans/physics-review-2026-12.md`. **Design only: no model code is
changed by this document.** The tests used a throw-away build that is not committed. SPEC.md §9.4.7 needs the owner's
approval for the sentence in section 6.

## 1. The problem in plain words

The cloud scheme was built and tuned for Earth, where the air weighs 1 bar. Several of its limits are written as
Earth numbers: "below 750 hPa", "at 700 hPa", "3 g of vapour per kg of air". On a planet with thicker or thinner air
the same numbers mean something else. At 3 bar, 750 hPa is high in the air; at 0.5 bar it does not exist.

After 200 days the present model's clouds reflect 22 W m⁻² at 3 bar and 5 W m⁻² at 10 bar, against 67 at 1 bar.

## 2. The rule

> **The same temperature, relative humidity and relative height (σ = p / p_s) give the same low cloud at any surface
> pressure.** The only exception is the stability law, which is measured against the air that convection would make
> at that pressure.

Why σ is the right height: rising surface air at a given temperature and relative humidity starts to condense at the
same *fraction* of the surface pressure, whatever the pressure (σ 0.95 at 80 % humidity, from 0.1 to 10 bar, table
below). It also does not depend on gravity.

Let s = p₀ / 1 bar, with p₀ the planet's reference surface pressure (`Planet::p0`), not the local one. The knobs keep
their names and Earth values and are read as "value at 1 bar".

| # | Quantity | Now | Rule | Reason |
|---|---|---|---|---|
| 1 | `inv_pressure`, `freeze_dry_pressure`, `low_thickness_pressure` | fixed Pa | × s | same σ |
| 2 | Upper level of the stability, 700 hPa; reference pressure 1000 hPa of θ in the stability formula | fixed Pa | × s | same σ; otherwise the stability in kelvin is stretched by (1/s)^κ |
| 3 | Stability LTS | θ(700) − θ_s | minus [N(T_s, p₀) − N(T_s, 1 bar)] | section 3 |
| 4 | `freeze_dry_q` (3 g/kg) | per kg of air | ÷ s | same vapour pressure, so the same temperature marks "cold and dry" |
| 5 | `water_max` | per kg of air | ÷ s | same cloud water per m³ of air; section 4 |

Number 5 was not in the review. Without number 4, "cold and dry" starts at −5 °C at 1 bar, −20 °C at 0.3 bar and
+30 °C at 10 bar.

**Unchanged on purpose:** `lts_slope`, `lts_intercept`, the critical humidities, `conv_coef`, `conv_max`,
`water_ratio`, `low_thickness` (320 m) and `low_sigma`. Rain is limited by energy, not by air mass, so the convective
cover needs no factor.

## 3. The stability term

Scaling the levels is not enough. The stratus law says: the warmer the air aloft compared with the sea, the more
stratus. But ordinary convecting air is itself "warmer aloft", because condensation heats it, and that heating is
shared by more or less air. Rise of θ between the surface and σ 0.7 in convecting air
(`tools/low_cloud_pressure.py`):

| Sea surface | 0.1 bar | 0.3 | 0.5 | 1 | 2 | 3 | 10 |
|---|---|---|---|---|---|---|---|
| 275 K | 17.8 K | 13.0 | 9.9 | 6.0 | 3.3 | 2.2 | 0.7 |
| 285 K | 19.7 | 16.5 | 13.9 | 9.7 | 5.9 | 4.1 | 1.3 |
| 300 K | 21.5 | 19.7 | 18.2 | 15.2 | 11.1 | 8.6 | 3.2 |

With the slope 0.057 per K, 7 K is 0.4 of cloud cover. Uncorrected, thin air would get stratus over warm convecting
sea and thick air almost none. The idea of measuring stability against the moist adiabat is that of Wood and
Bretherton (2006, J. Climate 19, 6425–6432; the paper could not be downloaded here and must be read before coding).
Here only the **difference to 1 bar** is used, so Earth's fitted law is untouched.

N(T_s, P), the neutral rise, in one midpoint step (within 0.5 K of the full integration for 275–305 K and 0.1–10 bar):

    s₀ = 0.95, s₁ = 0.7, s_m = √(s₀ s₁)
    Γ(T, p) = (1 + L q / (R T)) / (1 + ε L² q / (c_p R T²)),  q = q_sat(T, p)
    T₀ = T_s s₀^κ
    T_m = T₀ (s_m/s₀)^(κ Γ(T₀, s₀ P))
    N = T₀ (s₁/s₀)^(κ Γ(T_m, s_m P)) s₁^(−κ) − T_s

κ, R and c_p are the planet's in both calls, so the correction concerns pressure alone.

## 4. The uncertain part: cloud water

Two arguments, and they do not agree:

- **Rain limits the water.** Drops grow and fall at a given amount of water per m³. That gives number 5 (÷ s).
- **Supply limits the water.** The water that condenses per metre of ascent at 12 °C is 0.41 times the 1-bar value at
  0.3 bar, 1.7 times at 3 bar, 2.3 times at 10 bar.

Number 5 is chosen because it needs no new term and follows the rule of section 2. Effect of the second argument on
absorbed sunlight (days 20–40): +15 W m⁻² at 0.3 bar, −9 at 3 bar, −24 at 10 bar. **This is the uncertainty of the
scheme away from 1 bar and belongs beside every P7 pressure result.** It can be bracketed without new code by setting
`water_max` × s, which undoes number 5 (+19 at 0.3 bar, −4 at 3 bar; −6 at 3 bar after 200 days).

For the record: under the second argument the planet absorbs *less* sunlight as pressure rises, which works against
the warming that P7 item 9 expects. That played no part in the choice, and must not play one later.

## 5. Tests

Aquaplanet with fixed sea temperature (APE Control), T21 L26, both shortwave keys on, fixed CO₂ mixing ratio.

**Earth is unchanged:** at 1 bar all 313 output files of a 40-day run, restart included, are byte-identical.

Days 200–240 (10 bar: days 660–720):

| Pressure | Cloud cover, now → rule | Sunlight reflected by cloud [W m⁻²] | Absorbed sunlight [W m⁻²] |
|---|---|---|---|
| 0.3 bar | 0.72 → 0.73 | 70 → 76 | 245 → 239 |
| 0.5 bar | 0.70 → 0.70 | 74 → 69 | 237 → 241 |
| 1 bar | 0.73, same | 67, same | 234, same |
| 2 bar | 0.78 → 0.75 | 54 → 67 | 234 → 221 |
| 3 bar | 0.65 → 0.80 | 22 → 63 | 256 → 215 |
| 10 bar | 0.13 → 0.81 | 5 → 52 | 241 → 194 |

Away from 1 bar the cloud effect is now of the same size as at 1 bar, which is what the rule asks for. It is a
consistency check, not evidence that real clouds behave so.

Step by step, absorbed sunlight in days 20–40 (a start-up period at 3 bar; only the differences matter):

| Added | 0.3 bar | 3 bar |
|---|---|---|
| Code as is | 246 | 268 |
| + levels and θ reference (1, 2) | 253 | 254 |
| + stability term (3) | 257 | 244 |
| + dryness per volume (4) | 261 | 234 |
| + water per volume (5) | 242 | 238 |
| Same, midpoint formula for N | 240 | 238 |

Steps 3 to 5 were first run with a one-level form of N; the last row and the 200-day table use the formula above.

**Tried and left alone:**

- `sigma_min` (no cloud above σ 0.1), lowered to 0.1 / s: no effect at 3 and 10 bar.
- `low_omega` (0.1 Pa s⁻¹), × s: 2–5 W m⁻². The argument goes both ways: the same ascent in metres per second gives a
  larger ω in thick air, but the overturning driven by radiative cooling moves the same mass per second at any
  pressure. Without a reason to change a published number, it stays.

**Limits of the tests:** fixed sea temperature, no land, one rotation rate, Earth gravity. The top of the atmosphere
is not in balance by construction. They show that the rule works in the model, not what climate results. At 10 bar
the longwave scheme is itself untested.

### Two things found on the way

- **0.3 bar crashes with the usual 20-minute step at T21**, on day 6, with the code as it is. The keys, the transport
  scheme and the temperature diffusion are not the cause; 10 minutes runs. The cause was not looked for. P7 item 9
  needs 0.3 bar, so its case must use 10 minutes until the cause is known.
- **Thick air needs long runs.** At 3 bar days 20–40 and days 200–240 differ by 22 W m⁻². P7 item 9 needs a
  start-up time that grows with pressure, checked by the equilibrium test.

## 6. Work order

1. Read Wood and Bretherton (2006). If it contradicts section 3, stop and report.
2. Write s once, as a ratio (`p0 / 1e5`), and multiply or divide the knobs by it. At 1 bar s is exactly 1.0 and the
   term of section 3 is x − x = 0, so Earth stays bitwise. (Computing p · 1e5 / p₀ instead is not exact.)
3. Column tests: (a) at s = 1 bitwise equal to the old code; (b) two columns with the same T, RH and σ at 0.3, 1, 3
   and 10 bar: same cover of the humidity cloud, same water per m² where the cap holds, same freeze-dry factor; (c) a column
   on the moist adiabat over the same sea gets the same stratus at every pressure (tolerance 0.03, from the 0.5 K of
   N), and one with a 5 K inversion added gets more by the same amount; (d) high ground at 1 bar as before.
4. `scripts/regress` bitwise for every 1-bar case. Cases away from 1 bar without clouds also bitwise.
5. Repeat the 200-day pairs at 0.5 and 3 bar; they must reproduce the table within 3 W m⁻².
6. SPEC.md §9.4.7, for the owner to approve: "Pressure levels, the freeze-dry humidity and the cap on in-cloud water
   are values at 1 bar and follow the planet's reference surface pressure; the stability law is corrected by the
   change of the moist adiabat with pressure (`docs/plans/low-cloud-pressure.md`)."

No knob is retuned, on any planet. If a P7 pressure row fails with this rule, it is recorded as failed.

## 7. Related, not part of this change

- **Temperature.** At 1 bar the stratus law also counts the moist adiabat as stability: over 27 °C water it gives
  about half cover to ordinary convecting air, and more as the sea warms (the cap by relative humidity limits it).
  That is an Earth-tuned weakness for hot planets. Replacing it changes Earth and needs a new retuning, so it
  belongs with prognostic cloud water (`docs/plans/cloud-deck-diagnosis.md`), not here.
- **Gravity.** The 320 m deck thickness is an Earth observation. If decks scale with the depth of the atmosphere it
  would be ∝ 1/g. Not tested.
