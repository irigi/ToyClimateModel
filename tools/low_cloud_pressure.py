"""How the ingredients of low cloud depend on surface pressure, offline (docs/plans/low-cloud-pressure.md).

Prints, for surface pressures 0.1 to 10 bar at fixed sigma and temperature:
  1. the rise of potential temperature between the surface and sigma 0.7 along the profile of
     convecting air (dry to the cloud base, moist above), and the cloud base (sigma);
  2. the same from the one-step midpoint formula proposed for the model, N(T_s, p0);
  3. the increase of adiabatic liquid water with height;
  4. the temperatures at which saturated air meets q = 3e-3 and the cloud-water cap,
     with the limits kept per kg of air (the code of December 2026).

Thermodynamics of the model: constant latent heat, saturation after Bolton (1980) (the model's
own curve differs by < 1 %, which does not matter here). Usage: python3 tools/low_cloud_pressure.py
"""
import numpy as np

R, CP, G, RV, LV = 287.04, 1004.64, 9.80616, 461.5, 2.5e6
KAPPA, EPS = R / CP, R / RV
PRESSURES = (0.1, 0.3, 0.5, 1, 2, 3, 10)  # bar
SST = (275, 285, 295, 300, 305)  # K


def e_sat(t):
    return 611.2 * np.exp(17.67 * (t - 273.15) / (t - 29.65))


def q_sat(t, p):
    return EPS * e_sat(t) / (p - (1 - EPS) * e_sat(t))


def gamma(t, p):
    """Moist over dry adiabatic d ln T / d ln p."""
    q = q_sat(t, p)
    return (1 + LV * q / (R * t)) / (1 + LV**2 * q * EPS / (CP * R * t * t))


def parcel(ts, p0, rh=0.8, top=0.7, n=2000):
    """theta(top) - T_s and the cloud-base sigma of a parcel lifted from the surface."""
    t, q, x, base, dx = ts, rh * q_sat(ts, p0), 0.0, None, np.log(top) / n
    for _ in range(n):
        p = p0 * np.exp(x)
        saturated = q >= q_sat(t, p)
        if saturated and base is None:
            base = np.exp(x)
        t += t * KAPPA * (gamma(t, p) if saturated else 1.0) * dx
        x += dx
    return t * top**-KAPPA - ts, base


def midpoint(ts, p0, s0=0.95, s1=0.7):
    """The proposed N(T_s, p0)."""
    sm = np.sqrt(s0 * s1)
    tl = ts * s0**KAPPA
    tm = tl * (sm / s0) ** (KAPPA * gamma(tl, s0 * p0))
    return tl * (s1 / s0) ** (KAPPA * gamma(tm, sm * p0)) * s1**-KAPPA - ts


def row(label, values):
    print(f"{label:>8}" + "".join(f"{v:>20}" for v in values))


if __name__ == "__main__":
    row("bar", PRESSURES)
    print("neutral theta rise [K] to sigma 0.7, parcel / midpoint formula (cloud base sigma)")
    for ts in SST:
        out = []
        for p in PRESSURES:
            rise, base = parcel(ts, p * 1e5)
            out.append(f"{rise:.1f}/{midpoint(ts, p * 1e5):.1f} ({base:.2f})")
        row(f"{ts} K", out)
    print("adiabatic liquid water gradient [g m-3 km-1] at sigma 0.87")
    for t in SST[:3]:
        row(f"{t} K", [f"{1e6 * 0.87e5 * p / (R * t) * G / LV * (1 - gamma(t, 0.87e5 * p)):.2f}"
                       for p in PRESSURES])
    print("temperature [C] of saturated air at sigma 0.9 that meets q = 3e-3; that meets the water cap")
    t = np.linspace(220, 330, 22001)
    for name, q in (("q_fd", 3e-3), ("cap", 1.1655e-4 / 0.0233)):
        row(name, [f"{t[np.argmin(abs(q_sat(t, p * 0.9e5) - q))] - 273.15:.1f}" for p in PRESSURES])
