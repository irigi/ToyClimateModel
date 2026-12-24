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
