#!/usr/bin/env python3
"""Energy the hyperdiffusion makes, from saved restarts (docs/plans/investigation-dry-planet.md, section H). Reads only, changes nothing.

    python tools/made_energy_restart.py RUN ...

The step that ended in the restart is undone and repeated by hand: X_before = (X - (1 - D) R) / D with the model's factors D (spectral/ops.rs) and, for the
temperature with `[diffusion] temperature = "pressure"`, the reference profile R at sigma p_s (primitive/tdiff.rs). W m-2, + = energy made:
- T: c_p/g sum dsigma <p_s (T - T_before)>: the smoothing keeps the mean of T on a sigma level, not the mean of p_s T;
- KE: heat the energy fixer returns (it reckons with p_0) less the kinetic energy lost with the true p_s.
A change per double step (2 dt) counts once per step, so the rate is change / (2 dt), as in heat_budget.rs.
One state per restart: a sample, not a mean. Left out: the time filter and the mass fixer of the last step."""
import json
import pathlib
import sys

import numpy as np

REF = (288.15, 101325.0, 0.190263, 216.65)


def legendre(M, mu):
    """P[m][l - m], l up to M + 1, integral of P^2 over mu = 1."""
    P = []
    for m in range(M + 1):
        p = np.sqrt(0.5) * np.ones_like(mu)
        for k in range(1, m + 1):
            p = p * np.sqrt((2 * k + 1) / (2 * k)) * np.sqrt(1 - mu**2)
        rows = [p, np.sqrt(2 * m + 3) * mu * p]
        e = lambda l: np.sqrt((l * l - m * m) / (4 * l * l - 1))
        for l in range(m + 2, M + 2):
            rows.append((mu * rows[-1] - e(l - 1) * rows[-2]) / e(l))
        P.append(np.array(rows[: M + 2 - m]))
    return P


class Trans:
    def __init__(s, M, mu, w, nlon):
        s.M, s.w, s.nlon, s.P = M, w, nlon, legendre(M, mu)
        s.l = np.concatenate([np.arange(m, M + 1) for m in range(M + 1)])
        s.m = np.concatenate([np.full(M + 1 - m, m) for m in range(M + 1)])
        s.off = np.concatenate([[0], np.cumsum([M + 1 - m for m in range(M + 1)])])
        s.H = []
        for m in range(M + 1):  # (1 - mu^2) dP/dmu
            e = lambda l: np.sqrt(max(l * l - m * m, 0) / (4 * l * l - 1))
            s.H.append(np.array([(l + 1) * e(l) * (s.P[m][l - m - 1] if l > m else 0 * mu) - l * e(l + 1) * s.P[m][l - m + 1] for l in range(m, M + 1)]))

    def syn(s, c, B=None):
        F = np.zeros((*c.shape[:-1], len(s.w), s.nlon // 2 + 1), complex)
        for m in range(s.M + 1):
            b = (B or s.P)[m][: s.M + 1 - m]
            F[..., m] = np.tensordot(c[..., s.off[m]:s.off[m + 1]], b, 1)
        return np.fft.irfft(F, s.nlon, axis=-1) * s.nlon

    def ana(s, f):
        F = np.fft.rfft(f, axis=-1) / s.nlon
        return np.concatenate([np.tensordot(F[..., m] * s.w, s.P[m][: s.M + 1 - m], ((-1,), (1,))) for m in range(s.M + 1)], -1)

    def mean(s, f):
        return (f.mean(-1) * s.w).sum(-1) / s.w.sum()


def one(run):
    run = pathlib.Path(run)
    j = json.loads((run / "meta.json").read_text())
    cfg, p = j["config"], j["planet"]
    dt, a, g, cp, p0 = json.loads((run / "run_health.json").read_text())["dt"], p["radius"], p["gravity"], p["cp"], p["p0"]
    M, mu = j["truncation"], np.sin(np.array(j["grid"]["lat"]))
    T = Trans(M, mu, np.array(j["grid"]["weights"]), len(j["grid"]["lon"]))
    sig = np.array(j["sigma"])
    rd = lambda n: np.load(run / f"restart/curr_{n}.npy").ravel()
    cplx = lambda z: z if np.iscomplexobj(z) else z[::2] + 1j * z[1::2]
    vor, div, tmp = (np.array([cplx(rd(f"{n}_{k:03d}")) for k in range(len(sig))]) for n in ("vor", "div", "tmp"))
    ps = np.exp(T.syn(cplx(rd("lnps"))))
    from_half = [0.0]  # sigma = middle of its layer: layer edges from the top
    for x in sig:
        from_half.append(2 * x - from_half[-1])
    ds = np.diff(from_half)
    d = cfg["diffusion"]
    if d.get("conserve_energy"):
        sys.exit(f"{run}: smoothed with the energy-keeping form, which this tool does not undo; use tools/energy_smoothing_forms.py made")
    n = d["order"]
    D = np.where(T.l > 0, 1 / (1 + 2 * dt / d["tau"] * (T.l * (T.l + 1) / (M * (M + 1))) ** n), 1.0)
    R = 0
    if d["temperature"] == "pressure":
        t0, pr, ex, tt = REF
        R = T.ana(np.maximum(t0 * (sig[:, None, None] * ps / pr) ** ex, tt))
    before = (tmp - (1 - D) * R) / D
    rate = 1 / (2 * dt)
    made_t = cp / g * rate * (ds * T.mean(ps * T.syn(tmp - before))).sum()
    ll = np.where(T.l > 0, T.l * (T.l + 1), 1)

    def ke(z, v):
        psi, chi = -z * a * a / ll * (T.l > 0), -v * a * a / ll * (T.l > 0)
        U = (T.syn(1j * T.m * chi) - T.syn(psi, T.H)) / a
        V = (T.syn(1j * T.m * psi) + T.syn(chi, T.H)) / a
        return 0.5 * (U**2 + V**2) / (1 - mu**2)[:, None]

    k1, k0 = ke(vor, div), ke(vor / D, div / D)
    lost = np.tensordot(ds, k0 - k1, 1)
    true, model = T.mean(ps * lost) / g * rate, T.mean(lost) * p0 / g * rate
    last = dict(zip(*(x.split(",") for x in np.array((run / "diagnostics.csv").read_text().splitlines())[[0, -1]])))
    area = 4 * np.pi * a * a
    chk = (T.mean(ps * np.tensordot(ds, k1, 1)) / g * area / float(last["kinetic_energy"]) - 1, T.mean(ps) / g * area / float(last["mass"]) - 1, ds.sum() - 1)
    if not ((cfg.get("dynamics") or {}).get("energy_fixer", True)):
        model = 0.0  # nothing is returned
    return made_t, model * T.mean(ps) / p0 - true, model, max(map(abs, chk))


if __name__ == "__main__":
    print(f"{'run':46s} made T   made KE   sum  | heat returned | recorded: all made, wind energy smoothed | check")
    A = []
    for r in sys.argv[1:]:
        t, k, h, c = one(r)
        q = pathlib.Path(r)
        L = (q / "diagnostics.csv").read_text().splitlines()
        rows = [dict(zip(L[0].split(","), map(float, x.split(",")))) for x in L[1:]]
        cl = json.loads((q / "run_health.json").read_text()).get("closure") or {}
        C, z = cl.get("energy_atm_W_m2", np.nan), rows[-1]
        f = min(rows, key=lambda x: abs(x["time_s"] - z["time_s"] + 86400 * cl.get("window_days", 0)))  # the period the closure covers
        D, sec = np.nan, z["time_s"] - f["time_s"]
        if sec > 0 and "cum_diffusion_ke" in z:
            D = (z["cum_diffusion_ke"] - f["cum_diffusion_ke"]) / sec / (4 * np.pi * json.loads((q / "meta.json").read_text())["planet"]["radius"] ** 2) / 2
        print(f"{'/'.join(q.parts[-2:])[-46:]:46s} {t:+.3f}   {k:+.3f}   {t + k:+.3f} | {h:.3f} | {C:+.3f}  {D:.3f} | {c:.1e}")
        A.append((t, k, t + k, h, C, D))
    A = np.array(A)
    if len(A) > 1:
        e = A.std(0, ddof=1) / np.sqrt(len(A))
        print(f"mean of {len(A)} states: T {A[:, 0].mean():+.3f} +- {e[0]:.3f}, KE {A[:, 1].mean():+.3f} +- {e[1]:.3f}, sum {A[:, 2].mean():+.3f} +- {e[2]:.3f}; recorded {A[:, 4].mean():+.3f}")
