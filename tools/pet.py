"""Potential evaporation after Priestley & Taylor (1972), for P/PET and the lake balance (P8, owner ruling 7).

Source: C. H. B. Priestley and R. J. Taylor, 1972: On the assessment of surface heat flux and evaporation using
large-scale parameters. Mon. Wea. Rev. 100, 81-92 (out/papers/mwre-1520-0493_1972_100_0081_otaosh_2_3_co_2.pdf).
Transcribed:
- eq. (14): the evaporation from a horizontally uniform saturated surface, "the potential evaporation, PE", in
  energy units: PE = 1.26 s/(s + γ) (R − G).
- s = ∂q_s/∂T "at the appropriate temperature" (the surface temperature: "s/(s+γ) varies from 0.56 at a surface
  temperature of 10°C to 0.82 at 35°C"), γ = c_p/L.
- α = 1.26: "the best estimate of α is the overall mean (land and water) of 1.26" (1.28 without the fluxatron data).
- R − G: net radiation minus the heat flux into the ground.

Choices (stated, not the paper's):
- q_s(T, p) of the model (`physics/condensation.rs`), its liquid-water branch for a wet surface: the IFS form
  e_s = 611.21 exp(17.502 (T − 273.16)/(T − 32.19)) Pa, q_s = ε e_s/(p − (1 − ε) e_s), ε = R_d/R_v; s from
  d ln e_s/dT as the model's `dqsat_dt`. c_p and R_d are the run's planet; L = 2.5e6 J/kg and R_v = 461.5 J/(kg K)
  are the model's water (the model converts `lhf` to evaporation with the same L). With this L, s/(s+γ) is
  0.562 at 10 °C and 0.834 at 35 °C, 1000 hPa (the paper: 0.56, 0.82). The difference at 35 °C: the paper's L
  falls with temperature (with L(35 °C) = 2.42e6 J/kg: 0.830) and the psychrometric form s = ε (de_s/dT)/p is
  smaller than the exact ∂q_s/∂T (with both: 0.824). The model's own q_s and L are kept, so that PE and the
  model's evaporation use the same water.
- R − G = shf + lhf of the model (over land the surface energy balance: net radiation − ground heat = sensible +
  latent heat flux), the surface temperature `ts` and the surface pressure `ps`, monthly. A month with negative
  available energy has PE = 0 (the formula is for evaporation; dew is not potential evaporation).
- PE in mass units: PE / L [kg m-2 s-1].
"""
import numpy as np

ALPHA = 1.26  # Priestley & Taylor (1972), the overall mean
L_WATER = 2.5e6  # J/kg, the model's water (physics/condensation.rs)
R_VAPOR = 461.5  # J/(kg K)
IFS_A1, IFS_T0, IFS_W = 611.21, 273.16, (17.502, 32.19)


def esat_water(t):
    """e_s [Pa] and d e_s/dT over liquid water (IFS, as the model's mixed-phase curve above 0 °C)."""
    a3, a4 = IFS_W
    t = np.asarray(t, float)
    e = IFS_A1 * np.exp(a3 * (t - IFS_T0) / (t - a4))
    return e, e * a3 * (IFS_T0 - a4) / (t - a4) ** 2


def pt_ratio(t, p, cp=1004.64, rd=287.04, latent=L_WATER, rv=R_VAPOR):
    """s/(s + γ) at temperature t [K] and pressure p [Pa]."""
    eps = rd / rv
    e, de = esat_water(t)
    e = np.minimum(e, 0.5 * np.asarray(p, float))
    q = eps * e / (p - (1.0 - eps) * e)
    s = q * de / e * (1.0 + (1.0 - eps) * q / eps)
    g = cp / latent
    return s / (s + g)


def pe_mass(available, t, p, cp=1004.64, rd=287.04, latent=L_WATER, alpha=ALPHA):
    """Potential evaporation [kg m-2 s-1] from available energy R − G [W m-2]; negative energy gives 0."""
    return alpha * pt_ratio(t, p, cp, rd, latent) * np.maximum(np.asarray(available, float), 0.0) / latent


def pe_monthly(world):
    """Monthly PE [month][lat][lon] (kg m-2 s-1) of a run: shf + lhf, ts, ps. Raises MissingField."""
    planet = world.meta.get("planet", {})
    cp = float(planet.get("cp", 1004.64))
    rd = float(planet.get("gas_constant", 287.04))
    avail = world.monthly("shf") + world.monthly("lhf")
    return pe_mass(avail, world.monthly("ts"), world.monthly("ps"), cp, rd)
