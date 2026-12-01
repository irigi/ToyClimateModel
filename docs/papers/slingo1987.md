# Slingo (1987): notes

Slingo, J. M., 1987: *The development and verification of a cloud prediction scheme for the
ECMWF model.* Q. J. R. Meteorol. Soc. **113**, 899–927.

**Copy.** Supplied by the owner on 2026-11-22; local copy at
`reference/raw/papers/slingo1987.pdf` (git-ignored, not redistributed). The PDF has a text
layer, but it garbles some equations (eqs. 4, 6, 9), so the equations below were checked on the
page images (2026-11-22/23). These notes were collected on 2026-12-01 from that check and the
text layer.

## The model it was built for (Table 2, p. 908)

- ECMWF spectral model T63 (operational from May 1985 at T106).
- 16 hybrid layers. The lowest layer is about 8 mb deep, and no cloud is allowed in it (p. 903).
- Δt 20 min, Kuo convection plus a shallow-convection scheme, fixed analysed SST.
- Clouds and radiation every 3 h.

## Structure (§2b, p. 903; Fig. 1)

- Four cloud types: convective, high, middle and low.
- Layer clouds are at most one model layer thick. In each of the three height regions, the
  maximum cloud goes into the single layer where it occurs.
- Overlap: maximum for adjacent cloudy layers, random for non-adjacent ones.
- From Fig. 1: the low/middle boundary is at about 800 mb (read from the figure).

## Equations (§2c, pp. 904–907)

| Eq. | Form | Notes |
|---|---|---|
| (1) | C_c = a + b ln P | P is the convective precipitation at cloud base, averaged over the previous 3 h. Table 1: C_c 0, 0.1 … 0.8 ↔ P 0.14, 0.31, 0.70, 1.6, 3.4, 7.7, 17, 38, 85 mm/day. toyclim fit: a = 0.2454, b = 0.1248 (P in mm/day). C_c ≤ 0.8 (GATE). Lowest base and highest top over the 3 h. |
| — | deep convection | "only 25 % of the predicted amount is allowed to occupy the full depth, the remaining 75 % being treated as low-level shallow convection" (p. 904) |
| (2) | C_H = 2.0 (C_c − 0.3) | Anvil cirrus. Only if convection reaches above 400 mb and C_c > 0.4 (P > 3.4 mm/day). |
| (3) | C_H = [max(0, (RH − 0.8)/0.2)]² | Extratropical and frontal cirrus. The 0.8 threshold is "somewhat arbitrary and may be model dependent" (p. 904). |
| (4) | C_M = [max(0, (RH_e − 0.8)/0.2)]² | Middle cloud. |
| (5) | RH_e = RH (1 − C_c) | The convective part is assumed saturated. |
| (6) | C_L′ = [max(0, (RH_e − 0.8)/0.2)]² | Low cloud of the first class (fronts, disturbances). |
| (7) | C_L = 0 for ω ≥ 0; C_L = C_L′ (−10 ω) for 0 > ω > −0.1 Pa s⁻¹; C_L = C_L′ otherwise | Vertical-velocity gate; 0.1 Pa s⁻¹ = 3.6 mb h⁻¹. |
| (8) | C_L′ = −6.67 Δθ/Δp − 0.667 | Inversion (second-class) low cloud. Δθ/Δp in K mb⁻¹, in the most stable layer below 750 mb. |
| (9) | C_L = 0 if RH_base < 0.6; C_L = C_L′ [1 − (0.8 − RH_base)/0.2] for 0.6 ≤ RH_base ≤ 0.8; C_L = C_L′ otherwise | RH at the inversion base. The text layer reads "{14 − …}"; the page image shows 1.0. |

- Combination (pp. 906–907): the clouds of eqs. (6)–(7) and of eq. (8) "are almost mutually
  exclusive so that the two schemes combine without difficulty". The paper gives no rule;
  toyclim takes the maximum.
- The equations "represent a probability of cloud occurring and should not in any way be
  thought of as representing a physical process" (p. 907).
- Eq. (8) is for stratus only. Trade cumulus and cold-air-outbreak convection belong to the
  convection scheme (p. 907).

## Liquid water (§3, p. 908; §6, Table 3)

- Control: LWC = 0.01 q_s ρ (q_s the saturation mixing ratio, ρ the air density, in g m⁻³).
  That is a 1 % supersaturation, over a full model layer.
- Table 3 sensitivity study: LWC by cloud type and height. The anvil cirrus value of
  0.035 g m⁻³ was transcribed from the page image (toyclim `anvil_water` 3.5e-5 kg m⁻³). The rest
  of Table 3 is in an image and was not transcribed.
- With control LWC the tropical cirrus is too transparent; OLR improves with the Table 3 values
  (pp. 917–918).

## Caveats the paper states

- **Vertical resolution** (p. 923): "a different vertical resolution may need changes,
  particularly to the dependence on atmospheric stability (Eq. (8)), reflecting the degree to
  which the model resolves boundary layer inversions". The constants of eq. (8) differ from
  Slingo (1980) because of the different levels.
- Threshold RH and other constants "may need to be modified" with another convection scheme
  (p. 923).
- Whether a scheme compensates for missing vertical resolution or hides model errors has to be
  decided case by case (p. 920).

## Use in toyclim (all off by default; see `docs/tuning.md`)

- **Convective geometry and anvil** (`[clouds] convective = "anvil"`): eqs. (1)–(2), the 25 %
  core share, Table 3 anvil water. Not done: the 3-hourly P average (the step's P is used).
- **`low_cloud = "slingo"`**: eqs. (5)–(9) at σ ≥ `low_sigma` 0.8. No cloud in the lowest
  layer. Inversion cloud placed at the base level. Not done: one cloud layer per region.
  - P4 finding: L26 does not resolve the trade inversion, so eq. (8) gives only 0.09–0.19 in the
    decks. This is the paper's own p. 923 caveat.
- **`low_cloud = "slingo_lts"`**: eqs. (5)–(7) gate the RH low cloud, and the Klein & Hartmann
  (1993) stability stratus replaces eqs. (8)–(9). See [klein1993.md](klein1993.md).
