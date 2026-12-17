PAUSED (owner, 2026-12-16). Do not start without the owner's explicit go-ahead (SPEC.md P11).

# Better ice: sea ice, and the height of ice sheets

Written from the code at cfd32c2; nothing was built or run. [M] = from memory, check in the paper. Paths are under
`crates/toyclim-core/src/` unless they start with another folder.

## What it opens

Ice ages, cold worlds with part of the sea frozen, and planets near the snowball limit, where two things decide the result:
how fast ice grows and melts through the year, and how ice sheets cool themselves by rising into cold air.

**What it will not do:** repair the missing southern sea ice of the Earth runs. That comes from too much sunlight reaching
the Southern Ocean through its clouds (`docs/progress.md`, P6b), not from the ice scheme. Do not tune ice against it.

## What the model does today

| Item | Code |
|---|---|
| Sea ice without heat storage (Semtner zero-layer); one conduction term through ice and snow | `surface/mod.rs:430-446` |
| Ice cover = min(1, h / 0.5 m), no drift; cap 50 m, the energy of the excess is reported | `surface/mod.rs:372-381`, `surface/sea_ice.rs:54-160` |
| Ice albedo depends on band and on melting within 1 K, not on thickness | `surface/albedo.rs` |
| Land snow capped at 5000 kg m⁻² (5.5 m of ice); the excess leaves as frozen runoff | `surface/land.rs:88-94` |
| When the snow is gone the bare ground appears: no ice body below it | `surface/land.rs` |
| Surface height fixed for a run, and not in the restart | `primitive/setup.rs:215-220`, `primitive/mod.rs:97-98` |

SPEC.md §9.4.5 promises a `glacier` mask (cells at the snow cap in every month). I found no such output in the Rust or
Python code; part B needs it, so it is step 5.

## Part A: sea ice

**Method.** Winton (2000), *A reformulated three-layer sea ice model*, J. Atmos. Oceanic Technol. [M]: two ice layers with
heat capacity, the upper one with brine, below a snow layer without heat capacity. It is energy-conserving by design,
needs no iteration and fits the tile interface (`g0`, `g1`, heat capacity). Plus albedo that falls towards open water for
thin ice, as a function of thickness with a published form.

**Rejected:** many-layer models (Bitz & Lipscomb 1999): more cost for little at this resolution. A thickness distribution
(five categories): the next step if leads prove to matter, not the first. **Drift:** not worth it now. It needs a
rheology or an arbitrary speed limit, real currents the slab does not have, and contradicts "no ice drift" in §9.4.5. What
is lost: the model keeps ice where it forms, so it cannot export ice to lower latitudes.

Steps, tests first:

1. **Stefan growth**, column: constant surface temperature, h(t) = √(2 k ΔT t / (ρ L)); within 1 % after 100 days.
2. **Energy**, column: 10 years of forced seasons; the change of ice, snow and brine enthalpy equals the sum of fluxes to
   1e-6 W m⁻². Salt and water are conserved.
3. **Central Arctic year** (Maykut & Untersteiner 1971 forcing, table in Semtner 1976): mean thickness near 2.9 m with a
   seasonal range near 1 m [M]. The zero-layer scheme is known to exaggerate the seasonal range [M]: run both, print both.
4. `[surface] sea_ice = "zero_layer"` (default) or `"winton"`; `scripts/regress` byte-identical at the default, restart
   continuation exact with the new arrays. Then one T21 pair on the Earth slab: ice area by month, both hemispheres.

## Part B: height of ice sheets, without flow

§9.7 excludes ice flow and stays true here. The model does not predict how an ice sheet moves; it answers "if an ice
sheet fills this area, how high is it, and does it survive there?"

**Method: a loop outside the model**, one run per round:

1. Run 20–30 years. For each land cell take the surface mass balance: snowfall − sublimation − melt.
2. Mark ice where the balance is positive, then remove marked areas smaller than about three cells.
3. Height from the perfectly plastic profile: thickness H = √(2 τ d / (ρ_i g (1 − δ))), d = distance to the ice edge,
   τ = 0.5–1 × 10⁵ Pa, bed sinking δ = ρ_i/ρ_mantle ≈ 0.28; surface rise (1 − δ) H. With τ = 10⁵ Pa: 1.8 km at d = 200 km,
   4.0 km at 1000 km (Earth gravity). Gravity enters, so it generalises: heavier planets get flatter sheets.
4. New heightmap, carry the state over, repeat until the ice edge moves by less than one cell.

The carry-over exists in part: `tools/restart_regrid.py` (P10) already moves ln p_s hydrostatically to a new surface
height, but it is made for a change of truncation; reuse it at equal truncation.

**The hard part is the ice edge.** Ice would flow from the gaining to the losing area, and this loop has no flow. Use the
budget: extend each sheet outwards over cells with negative balance until the loss of the added cells equals the gain of
the rest. That replaces flow by mass conservation. It is an equilibrium estimate, and every figure must say so.

**Rejected:** height changing inside a run (moves the model's reference surface, breaks the mass and energy budgets for a
change that takes 10 000 years); a shallow-ice flow model (contradicts §9.7, needs an owner decision).

Steps, tests first:

5. **Mass balance and glacier mask** as a tool on the monthly climatology: the mask is empty on a warm planet; the sum of
   the balance equals snowfall − sublimation − melt of the run to 0.1 %.
6. **Bare ice under the snow.** A land cell marked as ice gets ice albedo and unlimited melt when its snow is gone, else it
   turns to dark ground in its first summer. Off by default. Column test: energy used = L_f × melt to 1e-9.
7. **Profile tool:** a circular sheet against the formula; volume conserved by the edge rule; nothing on an ocean cell.
8. **Earth check, not tuning:** remove Antarctica and Greenland down to their bed, with the ice mask prescribed, and let
   the profile rebuild the height: the summits within 25 % of 4.0 and 3.2 km. Needs a bed map (ETOPO5 is the ice
   surface), for example Bedmap and BedMachine: check the licences.
9. **Two starts** on one generated world at two instellations: no ice, and full ice. Where they end differently, the
   height feedback holds the ice. This is the result worth publishing.

## Compare with

Abe-Ouchi et al. (2013) Nature, *Insolation-driven 100,000-year glacial cycles and hysteresis of ice-sheet volume* [M]:
size of the height feedback and the two branches. Shields et al. (2013) Astrobiology for ice around different stars (already
used in the project). Also fetch: Hibler (1979) for lead opening; Cuffey & Paterson, *The Physics of Glaciers*, for the
plastic profile; Goodman & Pierrehumbert (2003), why ice on a snowball ocean flows (not covered here).

## Likely failures

| Sign | Cause and answer |
|---|---|
| Ice edge jumps every round | relax: move the height half-way per round; report the last three rounds |
| Precipitation spikes at the sheet's rim | steep truncated terrain at T21. Use the existing terrain filter; do not touch the cloud scheme |
| Winton scheme unstable for thin ice | below about 0.1 m fall back to zero-layer [M] |
| Snowball ice hits the 50 m cap | as today: bookkeeping. Real thickness there is set by interior heat (k ΔT / F, over 1 km for 0.08 W m⁻²) |
| Earth's ice gets worse with better physics | expected while the Southern Ocean clouds are wrong. Record; no tuning |

## Proposals for SPEC.md (owner)

§9.4.5: the sea-ice option and bare ice under snow. §9.7: "no ice-sheet flow" stays; add "ice height only as an equilibrium
estimate by repeated runs". P10's rule that ice does not change sea level stays: state the volume, do not apply it.

## Smallest useful version, and where to stop

**Step 5 plus the profile tool (step 7), applied once.** It shows where ice sheets would stand and how high, as a map, with
no change to the model. Part A and part B are independent; B gives more that is new to look at. Stop after one world in
step 9.

**Depends on:** new Earth defaults from the running retuning (else ice margins are computed twice). Part A needs nothing
else. For interior heat see `moons.md` step 5. **The owner decides:** A, B or both; whether an equilibrium estimate of
height is acceptable under §9.7.
