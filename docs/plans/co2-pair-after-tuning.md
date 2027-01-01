# The 400/800 ppm pair after the tuning: cases and rule

2 January 2027, branch `tuning-rounds`. **Prepared, NOT STARTED.** Written before any model time of these runs exists. They start only on the coordinator's word.

**In plain words:** two ocean planets that differ in one thing: one has twice as much CO2. Both start from the same state and run 30 years. The difference of their temperatures is how strongly our model warms when CO2 doubles. December's answer was 4.9 K, which the owner accepted as a known weakness. This pair shows what the three repairs do to that number. The number is a record: our heat radiation makes the push of doubled CO2 too strong, so it isn't a forecast for the real Earth.

## 1. The runs
| | |
|---|---|
| Cases | `cases/bench/tuning/pair_t21_400.toml`, `pair_t21_800.toml`: T21, 26 levels, smoothing 2.4 h, step 20 min, ocean everywhere, 20 m slab, sea ice |
| Start state, **one for both** | end of December's 400 ppm run, year 75: `ToyClimateModel/out/q56/slab_t21_400/restart`, day 27393.75. It was settled, 296.7 K, without ice |
| What was changed in the state | one entry of its record: `conserve_energy = true`. All 223 arrays equal to December's by checksum, and the two copies have the same bytes |
| Program | `toyclim_0e78bc8` (sha256 ba2f9068…) |
| Length | 30 years, years 76 to 105, in yearly pieces; as in December. Ten more for both, once, if a member isn't settled (section 6, C2) |
| Time, threads, disk | about 12 h, 10 to 14 (*estimate* from the trial day; December: 13.9 h, *measured*); 4 + 4 threads; about 0.7 GB |

**Is 30 years enough for the 800 ppm member?** It starts about 5 K too cold. A 20 m sea follows with a time of about 3 years (*estimate:* 8.4e7 J/m²K over about 0.85 W/m²K), so after the 20 years left out less than 0.01 K should be missing.

## 2. Where each setting comes from, and what differs
**Between the two members:** the CO2 alone, and two numbers that follow from it and are not used (the gas constant and heat capacity the model reckons from the mixture; the case names both). 118 keys are equal.

**Against December's cases** (made by the program from both filled-in cases; 105 keys equal):

| key | December | now | source |
|---|---|---|---|
| `conserve_energy`, `ocean_scalar_roughness`, `reevaporation` | off | on, smooth, on | the three repairs; plan, section 1, owner, 30 December |
| seven cloud constants, `sw_form`, `cloud_nir_bands`, `saturation` | not named | named | the same values as the defaults then and now; question 458, question 56, question 30 |
| `climatology.every` | 1 day | 6 h | output only. With one sample a day every place is always seen at the same hour |
| `climatology.maps`, `monthly` | 13 maps | 27, monthly too | output only: fluxes at the surface; the joining of yearly pieces needs the months |
| dates, description | | | |

Smoothing and step: questions 441 and 457. Ocean, slab 20 m, albedo 0.06, orbit, Sun: SPEC.md P4, criterion 4, and its gate case.

**Against the tuning's T21 Earth** these stay as in P4's case, on purpose, so that the change from December is the repairs' alone:
- the temperature is smoothed along the model's levels and the sponge at the top is off. These are older defaults that the case named when the defaults changed (owner, question 32, ruling 6). The energy repair works with both forms;
- no factor 0.98 for salt: it is a setting of Earth cases (owner, question 30, ruling 3).

## 3. What is read, once, when both have ended
Read are **years 96 to 105**; years 76 to 95 are left out, as in December.

| row | limit | source | word |
|---|---|---|---|
| each member settled | trend below 0.02 K/yr; net heat within ±0.3 W/m² of the closure residual | SPEC.md §9.5.2 | judged |
| 400 ppm: global surface temperature | 283 to 293 K | SPEC.md P4, criterion 4 | recorded; December had 296.7 K, outside |
| warming by doubled CO2 | 1.5 to 6 K | SPEC.md P4, criterion 4 ("record the value") | recorded; December had 4.91 K |
| energy closure | 0.5 W/m² | SPEC.md P4, criterion 5 | judged |
| water closure | 1e-3 mm/day | SPEC.md §9.5.2, run health | judged |

- The plan has this pair "for the record". **It changes no constant, and no knob is ever chosen for this number** (SPEC.md, P4 completion plan).
- If a member isn't settled, both get ten more years, once (section 6, C2). If one still isn't, the warming is given with the words "not settled", with its trend.
- *Information:* heat at the top, clear sky and cloud effects of both members and their change; rain; ice; the annual temperatures; the chance error of the warming from the years' spread; December's numbers beside them.
- **Tools:** `tools/tuning_coupled.py join` (the years in one folder), then, unchanged, `tools/equilibrium.py` for "settled" and the temperatures and `tools/scorecard.py --no-write` for both closures over the ten years.

## 4. What the weak heat radiation means for 800 ppm
Known beforehand, so that nobody takes the number for more than it is.
- **The fault below 348 ppm doesn't act here:** both members are above it.
- **But the step from 400 to 800 is itself too strong** (*measured* offline, clear sky, air held fixed). On Earth's air the model's heat at the top changes by 4.3 W/m², the reference (RRTMG) by 3.3 to 3.4: about 27 % too much. On this ocean planet it is 9 % at the 400 ppm state and 29 % at the warmer 800 ppm state (question 11, older constants). The reason: our CO2 term grows with the logarithm of CO2 over 360 ppm, is almost zero at 400 and large at 800.
- **The 800 ppm planet lies in warm moist air,** where the scheme is a known weak point and the excess is largest. December's 800 ppm run reached 302.3 K on single days; the tested range ends at 302 K. A warning about that in the log is expected and stops nothing.
- **So the warming is probably too large,** and by how much isn't known: no run gives the push with the upper air adjusted, and the clouds add their part (in December −1.4 W/m² of cloud effect). If the push alone were 27 % too strong and all else right, 4.9 K would be about 3.9 K (*rough arithmetic, no result*).
- **What can be used:** the change from December to now, since both carry the same radiation fault. What can't: the warming as a statement about the Earth, or as a reason to praise or blame the repairs.
- One more caution: in December the 800 ppm member came from a state of its own and was not settled (−0.044 K/yr). A small part of any difference from 4.91 K can come from that.

## 5. What stops them
After each year: the model ends itself or with an error; a step with a Courant number above 1, horizontal or vertical; a value that isn't finite; step, smoothing, a repair, a constant or the last day not as planned. The other member runs on. Below 10 GB of disk or at 24 h of computing a member stops and waits; 24 h is not expected.

Commands, **only on the coordinator's word:**

    export TUNING_SET=co2pair TUNING_TOOL=tools/tuning_coupled.py
    bash cases/bench/tuning/run.sh start        # also: status, stop

## 6. Decided, 2 January, before the start (advisor)
- **C1.** A record; P4's criterion 4 isn't judged anew.
- **C2. If a member isn't settled in years 96 to 105, BOTH members get the same ten more years, 106 to 115, once, without asking again.** Then years 106 to 115 are read alone for both, and both pieces are reported (SPEC.md §9.5.2). If one still isn't settled, the word is "not settled": there is no second repeat. `plan co2pair2` makes these years from the ends of year 105 and refuses if both members are settled:

      $P tools/tuning_coupled.py join co2pair pair_400 96 105     # and pair_800
      $P tools/tuning_coupled.py plan co2pair2
      TUNING_SET=co2pair2 TUNING_TOOL=tools/tuning_coupled.py bash cases/bench/tuning/run.sh start
      $P tools/tuning_coupled.py join co2pair2 pair_400 106 115   # and pair_800

- **C3.** The "implied equilibrium response" is left out: its tool is archived and wasn't tried with today's model.
- **C4.** December's form is kept. Two sentences that go with every number of this pair, also into the hand-over:
  1. **The pair uses the older smoothing form and no sponge, not today's defaults.**
  2. **The warming is not a statement about the Earth, because the step from 400 to 800 ppm is about 27 % too strong in our longwave.**

  A pair with today's defaults would be a separate one, on the owner's word.

## 7. Done and not done
Cases and state made; both loaded by the program with length zero. **One model day of each tried on 2 January,** on 2 threads beside other work, health only: code 0, no warning, all values finite, Courant numbers 0.48 and 0.41 (vertical), the three repairs on in the runs' own records. 6.6 s for a day.
- **New estimate:** about 12 h for the 30 years, 10 to 14 (10 if 4 threads share the work without loss, 14 as in December); the ten more years 3.5 to 5 h.
- **Disk, from the measured files:** 12 MB a year and member, about 0.7 GB in all.
- The water closure over this single day was 1.8e-3 (400 ppm) and 7.4e-3 mm/day (800 ppm), above the 1e-3 that holds for the ten years read. One day is short, and the 800 ppm member has just had its CO2 doubled; December's runs had 8e-7 over ten years. Whether it goes away with time is seen in the first year.
- Not tried: a whole year, and the change from one yearly piece to the next with these cases.
