PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# CO₂-rich air: early Mars, outer habitable zone

Written from the code at cfd32c2; nothing was built or run. [M] = from memory, check in the paper. Paths are under
`crates/toyclim-core/src/` unless they start with another folder.

## What it opens

Air made of 1 % to 100 % CO₂ at 0.1 to 10 bar: early Earth, early Mars, cool planets kept warm by a thick greenhouse, and
locked planets with CO₂ air (two of the four THAI cases).

## What the model does today

- A CO₂ atmosphere can be typed in and will run, with a warning (`config/envelope.rs:4-41`). **Its radiation is then
  wrong**: the CO₂ term is fitted to 100–10 000 ppm (`physics/radiation/semigray.rs:407-414, 517`) and has no bands that
  open only at high CO₂.
- Pressure: fitted at 0.3, 0.5 and 1 bar; 2 and 3 bar are extrapolated with clearly larger errors
  (`docs/radiation/calibration.md:23-31`).
- The near-infrared absorption by dry air does not depend on the CO₂ amount, and Rayleigh scattering is that of Earth's
  air (`physics/radiation/semigray.rs:11, 311`).
- Heat capacity is constant, taken at 300 K (`atmosphere.rs:27-48`). For CO₂ it falls by about 13 % towards 200 K [M].
- **The effect of vapour on buoyancy is fixed to Earth's air:** the factor 0.608 is written as a number in
  `physics/boundary_layer.rs:171, 202, 416, 417`. In CO₂ air it is 1.44. Saturation already uses the right gas
  (`physics/condensation.rs:141`).
- Radiation sits behind one interface, `Opacity` (`physics/radiation/mod.rs:34-52`), so a second provider fits in.

## Method

**Correlated-k tables as a second provider, `KTable`**, as SPEC.md P11 foresees. Tables over pressure, temperature, CO₂
amount and water amount; each band has a few absorption strengths with weights, solved by the present solver. Made offline
from public line lists, read at start, stored with their recipe.

What the tables must contain, else the result is wrong for thick CO₂ [M]: CO₂ lines with sub-Lorentzian far wings;
CO₂–CO₂ collision-induced absorption (dominates above about 1 bar); water lines and continuum; Rayleigh scattering of CO₂
(about 2.5 times that of air per molecule).

**Rejected:** stretching the semi-gray fit to 100 % CO₂ (three longwave terms cannot hold windows that close one after
another; it would also need an off-Earth tuning target); line-by-line in the model (far too slow); taking tables or code
from Isca, PlaSim or ExoPlaSim (GPL: compare only).

**Cost.** One shortwave term costs about 2 µs per cloudy column, so 100–200 terms make radiation the main cost several
times over. Start with at most 8 longwave and 6 shortwave bands × 4–8 strengths, and use `[radiation] interval`.

## Steps, tests first

1. **Vapour factor from the gas.** Replace 0.608 by R_v/R_d − 1, under a key or with Earth's value reproduced exactly: for
   the present air it is not exactly 0.608, so default output would change. Test: 1.44 for CO₂ ± 0.01.
2. **Choose the tool and data before code.** Candidates [M]: Exo_k, HELIOS-K, petitRADTRANS tables, the LMD generic
   tables. Write down licence, range and size of each. If none has an acceptable licence, stop and report.
3. **Reference columns first.** 12 or more clear columns (0.1, 1, 3 bar; 1, 10, 100 % CO₂; dry and moist) with published or
   line-by-line fluxes. Write limits before comparing; proposal: 5 W m⁻² or 3 % in outgoing longwave.
4. **`KTable` longwave, column**, against step 3; then on Earth columns against the same RRTMG reference as the semi-gray
   scheme. Interpolation exact at table nodes; outside the table refuse, do not extrapolate.
5. **`KTable` shortwave, column**, for 5772, 3400 and 2600 K stars.
6. **Climate of a column** (`toyclim scm`): warming from doubling CO₂ in Earth's air, compared with the semi-gray result;
   then surface temperature against CO₂ pressure under a weak young Sun, dry and clear.
7. **Heat capacity:** one value at a typical temperature per case, written into the config. Full c_p(T) in the dynamics
   is a separate, larger task: not here.
8. **3-D, dry, then moist:** THAI Ben 2 (dry, 1 bar CO₂), then Hab 2 (moist). Predictions first.

`scripts/regress` byte-identical at the defaults after each step.

## Compare with

| Case | Source [M] |
|---|---|
| THAI Ben 2 and Hab 2 | Turbet et al. (2022), Sergeev et al. (2022), PSJ. The project already reads the THAI archive |
| Thick CO₂ under a weak Sun, clear columns | Wordsworth et al. (2010) Icarus; Halevy et al. (2009) JGR; Kopparapu et al. (2013) ApJ |
| Early Mars in 3-D | Forget et al. (2013), Wordsworth et al. (2013), Icarus: they do not reach 273 K with CO₂ and water alone |

A warm early Mars from this model would be a sign of an error, not a discovery.

## Likely failures

| Sign | Cause and answer |
|---|---|
| Too warm above 1 bar | far wings counted as Lorentzian, or the collision part counted twice |
| Large gap to published columns | published codes differ among themselves by tens of W m⁻² for thick CO₂ [M]: quote the spread, choose one reference beforehand |
| Too slow | fewer strengths in weak bands; longer radiation interval; no cut in vertical levels |
| Cold poles below the frost point | real: needs `co2-frost.md`. Until then report the share of the planet and mark the run |
| Clouds | the scheme is tuned on Earth. Publish clear-sky and cloudy results side by side |

## What stays missing

Scattering of infrared light by CO₂ ice clouds (the solver has none, `physics/radiation/solver.rs:21-24`); water vapour as a
large part of the air; methane and hydrogen, the usual candidates for warming early Mars.

## Proposals for SPEC.md (owner)

P-5: CO₂ up to 100 % when `KTable` is used, 1 % with the semi-gray scheme as now; there, refuse rather than warn. Add a table
of reference columns with limits as acceptance.

## Smallest useful version, and where to stop

**Steps 1–4 and 6:** clear columns. They answer "how warm would this planet be" in seconds and show whether the tables
are good. Stop there if step 3 fails its limits. 3-D only after that.

**Depends on:** nothing to start; cold cases need `co2-frost.md`. It is the largest of the five plans, and the only one that
needs outside data of uncertain licence. **The owner decides:** the licence question of step 2, the limits of step 3, and
whether the model should refuse CO₂ above 1 % until then.
