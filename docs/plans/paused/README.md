PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# Paused plans for extended planets (P11)

Plans only: nothing here is built or approved. Written from the code at cfd32c2. Line numbers will move, so check them first.
Statements marked [M] come from memory: fetch the paper before using a number. PlaSim, ExoPlaSim and Isca are GPL: compare
results, never copy code.

| Plan | Smallest useful version | Needs first |
|---|---|---|
| [moons.md](moons.md) | long day, eclipses, interior heat | nothing |
| [better-ice.md](better-ice.md) | map of where ice sheets would stand, and how high | the new Earth defaults |
| [co2-frost.md](co2-frost.md) | map of where CO₂ would freeze | nothing; the full version needs CO₂-rich air |
| [co2-atmospheres.md](co2-atmospheres.md) | clear columns with CO₂ tables | a table source with a usable licence |
| [several-suns.md](several-suns.md) | one beam with pulsing, mixed light | nothing |

Shared parts: the disc-overlap function (moons, several suns); the beam list (several suns, light reflected by a giant
planet); changing air mass (CO₂ frost only).

Rules for all: off by default and byte-identical when off (`scripts/regress`); column tests before 3-D; no tuning on an
exoplanet; changes of SPEC.md are proposals for the owner.
