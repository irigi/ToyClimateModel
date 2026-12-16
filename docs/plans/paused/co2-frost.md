PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# CO₂ frost: air that freezes onto the ground

Written from the code at cfd32c2; nothing was built or run. [M] = from memory, check in the paper. Paths are under
`crates/toyclim-core/src/` unless they start with another folder.

## What it opens

Cold planets where part of the air freezes: polar caps of dry ice that grow and shrink with the seasons, air pressure that
changes through the year (Mars: by about a quarter [M]), and night sides or poles that swallow the atmosphere for good.

## How far this makes sense without CO₂-rich air

**Full version: only after `co2-atmospheres.md`.** Frost matters where CO₂ is a large part of the air, and the radiation is
fitted to 100–10 000 ppm CO₂ only. `config/envelope.rs:4-41` warns above 1 % but does not stop.

**Within today's 1 % limit** the frost point is very low (my arithmetic, curve of James et al. 1992 [M]):

| Total pressure | CO₂ | Freezes below |
|---|---|---|
| 0.1 bar | 1 % | 136 K |
| 1 bar | 400 ppm | 131 K |
| 1 bar | 1 % | 151 K |
| 10 bar | 1 % | 170 K |
| 1 bar | pure CO₂ | 194 K |

The frost would take out a trace gas and hardly change the pressure. The climate effect is the loss of its greenhouse
warming. So the cut-down version is a **warning map, not a new process** (step 1). It is useful at once: it tells the user
that a cold run left the range in which its own CO₂ amount can be true.

## What the model does today

- CO₂ is a fixed mixing ratio: one number for the planet (`physics/mod.rs:53`).
- One condensing substance, water (`physics/condensation.rs:91-110`).
- Air mass is forced to its starting value every step (`primitive/mod.rs:255-262`): this fights any frost.
- Rain and snow do not change the surface pressure, so there is no example to follow for a change of air mass.
- The ground has no frost reservoir; the surface solve can hold a tile at an upper temperature (`t_max`,
  `physics/boundary_layer.rs:303-320`) but not at a lower one.
- Nobody has checked the model below about 150 K. I found no explicit temperature floor.

## Method

Surface frost as in the Mars models (Forget et al. 1998; Hourdin et al. 1993 [M]):

1. When the ground would cool below the frost point T_f(p_CO₂), hold it at T_f and turn the missing energy into frost:
   mass per second = deficit / L, with L ≈ 5.9 × 10⁵ J kg⁻¹ [M]. The mirror image of melting at `t_max`.
2. The frost mass leaves the air: surface pressure falls by g × mass; the air-mass target becomes
   start − frost on the ground. Momentum, heat and the other gases of the removed air are accounted for.
3. Frost has its own albedo and emissivity and returns to the air when the ground warms.
4. In the free air: where T < T_f(p), warm to T_f and drop the condensed mass to the ground in the same step.
5. Non-condensing gases stay behind and enrich near the cap; CO₂ becomes a transported tracer. Needed for mixtures, not for
   nearly pure CO₂.

**Size, pure CO₂ at 1 bar:** a dark pole at 194 K radiates 80 W m⁻², that is 12 kg of frost per m² and day out of
10 200 kg m⁻². The air survives a winter, not a permanent night without heat supply. That competition is the science.

**Rejected:** frost without changing the pressure (wrong exactly where frost matters); CO₂ ice clouds that scatter
infrared light (the solver has no longwave scattering, `physics/radiation/solver.rs:21-24`: say so, do not imitate it with
a tuned number); flow of dry-ice glaciers.

## Steps, tests first

1. **Warning map (cut-down version).** Outputs `co2_frost_margin` = lowest monthly T_s − T_f, and for the air column. Test:
   T_f against three published points; nothing changes in the state. `scripts/regress` byte-identical.
2. **Mass that may change.** The target of `fix_mass` becomes state, saved in the restart. Test: with no frost
   byte-identical; with a prescribed loss of 1 % per 10 days the global air mass follows to 1e-10 relative, and water and
   energy budgets close as before.
3. **Frost on the ground, column.** No sun, no air heat: rate = σT_f⁴ / L within 0.1 %; T_s = T_f; air + frost constant to
   1e-12; energy to 1e-6 W m⁻². Then sun on: all frost returns and the pressure is back.
4. **Frost in the air, column:** T ≥ T_f everywhere after the step; energy closed.
5. **3-D, T21, dry and almost pure CO₂**, gray radiation, no water: a Mars-like year. Pressure follows frost mass to 1e-8;
   the cap edge is zonal on a uniform planet. No claim about real Mars yet.
6. **Mixtures (tracer CO₂)** only if the owner wants night-side collapse with N₂ present.

## Compare with

| Case | Source [M] |
|---|---|
| Mars pressure year at the Viking landers | Hess et al. (1980); Hourdin et al. (1993); Forget et al. (1999) |
| Collapse of CO₂ air at low tilt and low sunlight | Forget et al. (2013) Icarus; Soto et al. (2015) Icarus |
| Night-side collapse on locked planets | Wordsworth (2015) ApJ; Turbet et al. (2018) A&A |
| Planets that cannot leave a snowball because CO₂ freezes | Turbet et al. (2017) EPSL |

Real Mars is at 6 mbar with dust that sets its temperatures. It is outside 0.1–10 bar and there is no dust cycle: use its
pressure *cycle* as a check of the method, not as a target.

## Likely failures

| Sign | Cause and answer |
|---|---|
| Noise at the cap edge | a whole coarse cell switches at T_f. Allow partial cover, as with snow |
| Pressure drifts over years | the spectral ln p_s and the grid frost mass disagree: correct the air mass against the frost, never the reverse |
| Model stops at the pole | too much mass removed in one layer per step: limit to a share of the lowest layer, carry the rest, report it |
| Cap grows without end | may be true (collapse). Say so and stop the run by a rule written beforehand, e.g. pressure below 0.1 bar |
| Semi-implicit instability when very cold or thin | reference state is built for the starting pressure and 300 K (`planet.rs:7-30`): check the column of step 2 at half the pressure |

## Proposals for SPEC.md (owner)

P-5 says "no CO₂ condensation": step 1 makes the model check this and needs no change. The full version needs the
CO₂ limit lifted and the mass rule changed from "dry mass constant" to "air + frost constant".

## Smallest useful version, and where to stop

**Step 1 alone**: no new physics, no dependency, useful for every cold run. Stop there until `co2-atmospheres.md` has passed
its column tests. Then steps 2–5. **The owner decides:** whether step 1 may be done on its own; whether collapse of the
atmosphere is an accepted end of a run.
