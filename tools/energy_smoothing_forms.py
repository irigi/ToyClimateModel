#!/usr/bin/env python3
"""Forms of the temperature smoothing, tried on saved restarts (docs/plans/energy-smoothing-repair.md). Reads only, changes nothing.

    python tools/energy_smoothing_forms.py made RUN ...        energy each form makes in the last smoothing step, W m-2 (+ = made)
    python tools/energy_smoothing_forms.py share RUN ...       what the flux form leaves, sum of the sizes over the levels, in % of today's form; relief x1 and x3
    python tools/energy_smoothing_forms.py record DAYS RUN ... energy made in the air in pieces of DAYS, from the run's own diagnostics.csv
    python tools/energy_smoothing_forms.py noise RUN ...       Courant numbers, winds and grid-scale noise near the steepest land, one line per run
    python tools/energy_smoothing_forms.py growth RUN ...      does the smoothing alone ever grow? steeper relief, other smoothing times

The step is undone as in made_energy_restart.py, for a run with `conserve_energy` with its extra term (by iteration), and repeated with
- today:  dT = (D - 1)(T - R), R the fixed profile at sigma p_s (primitive/tdiff.rs), or 0 for a run with `temperature = "sigma"`
- CAM:    dT = (D - 1) T - sigma dT/dsigma (D - 1) ln p_s, NCAR/TN-464, eqs 3.84 and 3.193-3.196, local gradient on our levels
- flux:   dT = today + grad(ln p_s).grad(G), laplace(G) = today, so p_s dT = div(p_s grad G): Becker and Burkhardt 2007, eqs 38 and 50,
          with the hyperdiffusive flux grad G in place of K grad T; the product is taken on the grid and analysed once per level."""
import json
import pathlib
import sys

import numpy as np

import made_energy_restart as mr


def load(run):
    run = pathlib.Path(run)
    r = run / "restart" if (run / "restart").is_dir() else run
    j = json.loads((run / "meta.json").read_text())
    p, M, mu = j["planet"], j["truncation"], np.sin(np.array(j["grid"]["lat"]))
    tr = mr.Trans(M, mu, np.array(j["grid"]["weights"]), len(j["grid"]["lon"]))
    sig = np.array(j["sigma"])
    cplx = lambda z: z if np.iscomplexobj(z) else z[::2] + 1j * z[1::2]
    rd = lambda n: cplx(np.load(r / f"curr_{n}.npy").ravel())
    half = [0.0]
    for x in sig:
        half.append(2 * x - half[-1])
    d = j["config"]["diffusion"]
    dt = json.loads((run / "run_health.json").read_text())["dt"]
    return dict(j=j, p=p, tr=tr, mu=mu, sig=sig, ds=np.diff(half), T=np.array([rd(f"tmp_{k:03d}") for k in range(len(sig))]), lnps=rd("lnps"), d=d, dt=dt, M=M)


def factor(s, tau=None):
    l, M = s["tr"].l, s["M"]
    return np.where(l > 0, 1 / (1 + 2 * s["dt"] / (tau or s["d"]["tau"]) * (l * (l + 1) / (M * (M + 1))) ** s["d"]["order"]), 1.0)


def profile(s, ps):
    t0, pr, ex, tt = mr.REF
    return s["tr"].ana(np.maximum(t0 * (s["sig"][:, None, None] * ps / pr) ** ex, tt))


def reference(s, ps):
    """R of the run's own smoothing."""
    return profile(s, ps) if s["d"]["temperature"] == "pressure" else 0 * s["T"]


def before_step(s, D, R):
    """T before the smoothing step that ended in the saved state."""
    T0 = (s["T"] - (1 - D) * R) / D
    if s["d"].get("conserve_energy"):
        for _ in range(50):
            new = (s["T"] - flux(s, (D - 1) * (T0 - R)) - (1 - D) * R) / D
            far, T0 = np.abs(new - T0).max(), new
            if far < 1e-11:
                return T0
        sys.exit(f"the step could not be undone: {far}")
    return T0


def dot(s, A, B):
    """grad A . grad B on the unit sphere (spectral in, grid out)."""
    t = s["tr"]
    return (t.syn(1j * t.m * A) * t.syn(1j * t.m * B) + t.syn(A, t.H) * t.syn(B, t.H)) / (1 - s["mu"] ** 2)[:, None]


def flux(s, dT):
    """The extra term of the flux form, spectral. The radius cancels: grad ln p_s . grad(a^2 laplace^-1 dT) / a^2."""
    t = s["tr"]
    ll = np.where(t.l > 0, t.l * (t.l + 1), 1)
    return t.ana(dot(s, s["lnps"], -dT / ll * (t.l > 0)))


def cam(s, T, D):
    """- sigma dT/dsigma (D - 1) ln p_s, vertical derivative as TN-464 eqs 3.194-3.196 with B = sigma."""
    t, ds, g = s["tr"], s["ds"], s["tr"].syn(T)
    half, n = np.cumsum(ds), len(ds)
    G = np.zeros_like(g)
    for k in range(n):
        lo = half[k] * (g[k + 1] - g[k]) if k < n - 1 else 0
        up = half[k - 1] * (g[k] - g[k - 1]) if k > 0 else 0
        G[k] = (lo + up) / (2 * ds[k])
    return -t.ana(G * t.syn((D - 1) * s["lnps"]))


def forms(run, relief=1):
    """`relief`: ln p_s less its mean times this number, after the step has been undone with the state's own p_s."""
    s = load(run)
    t, ps = s["tr"], np.exp(s["tr"].syn(s["lnps"]))
    D = factor(s)
    T0 = before_step(s, D, reference(s, ps))
    if relief != 1:
        s["lnps"] = np.where(t.l > 0, relief, 1) * s["lnps"]
        ps = np.exp(t.syn(s["lnps"]))
    today = (D - 1) * (T0 - reference(s, ps))
    out = dict(today=today, CAM=(D - 1) * T0 + cam(s, T0, D), flux=today + flux(s, today))
    f = s["p"]["cp"] / s["p"]["gravity"] / (2 * s["dt"])
    res = {}
    for n, x in out.items():
        g = t.syn(x)
        lev = f * s["ds"] * t.mean(ps * g)
        res[n] = (lev.sum(), np.abs(lev).sum(), np.sqrt((s["ds"] * t.mean(g**2)).sum()), 86400 / (2 * s["dt"]) * np.abs(g).max())
    e = t.syn(out["flux"] - today)
    res["extra"] = (np.sqrt((s["ds"] * t.mean(e**2)).sum()), 86400 / (2 * s["dt"]) * np.abs(e).max())
    return res


def growth(run, reliefs=(1, 3), times=(43200.0, 8640.0, 600.0, 1.0)):
    """The smoothing alone as a full matrix, x -> x + dT + extra term, x with its mean, p_s held (ln p_s less its mean times `relief`).
    Modes that grow (|eigenvalue| > 1 + 1e-9), and the largest gain in one step without the mean (2-norm). Order and grid as the run's."""
    s = load(run)
    t, z = s["tr"], s["lnps"]
    im, w = t.m > 0, np.where(t.m > 0, np.sqrt(2), 1.0)
    X = np.concatenate([np.eye(len(t.l), dtype=complex), 1j * np.eye(len(t.l))[im]])
    for k in reliefs:
        s["lnps"] = np.where(t.l > 0, k, 1) * z
        ps = np.exp(t.syn(s["lnps"]))
        for tau in times:
            dT = (factor(s, tau) - 1) * X
            Y = X + dT + np.concatenate([flux(s, b) for b in np.array_split(dT, 1 + len(dT) // 200)])
            A = np.concatenate([Y.real * w, (Y.imag * w)[:, im]], 1).T / np.concatenate([w, w[im]])
            e = np.abs(np.linalg.eigvals(A))
            yield k, ps.max() / ps.min(), tau, e.max(), int((e > 1 + 1e-9).sum()), np.linalg.norm(A[1:, 1:], 2)


def record(run, days):
    """Change of the air's energy and vapour less what comes in at the top and the ground, W m-2 (as write_health in toyclim-headless), per piece."""
    run = pathlib.Path(run)
    L = (run / "diagnostics.csv").read_text().splitlines()
    n = L[0].split(",")
    a = np.array([[float(x) for x in r.split(",")] for r in L[1:]])
    c = lambda k: a[:, n.index(k)]
    area = 4 * np.pi * json.loads((run / "meta.json").read_text())["planet"]["radius"] ** 2
    made = c("energy") + c("latent_energy") - c("cum_toa_net") + c("cum_sfc_net")
    t, i, out = c("time_s"), 0, []
    half = np.median(np.diff(t)) / 2  # a piece ends at the row nearest to its length
    for j in range(1, len(t)):
        if t[j] - t[i] >= days * 86400 - half:
            out.append((made[j] - made[i]) / (t[j] - t[i]) / area)
            i = j
    return np.array(out), (made[-1] - made[0]) / (t[-1] - t[0]) / area, (t[-1] - t[0]) / 86400


LAYERS = (0.25, 0.5, 0.85)  # sigma: nearest full level


def rough(f, k):
    """rms over the cells k of a cell less the mean of its eight neighbours (rows next to a pole left out by the caller), per level."""
    e = np.roll(f, 1, -1) + np.roll(f, -1, -1)
    row = e + f
    d = f[..., 1:-1, :] - (row[..., :-2, :] + row[..., 2:, :] + e[..., 1:-1, :]) / 8
    return np.sqrt((d**2)[..., k[1:-1]].mean(-1))


def noise(run):
    """The tenth of all cells with the steepest smoothed surface height (|grad Phi_s|, 60 S to 60 N), and the rest there:
    T less the profile R, K, and the divergence, 1e-6 per s, at three levels; from the state at the run's end."""
    run = pathlib.Path(run)
    s = load(run)
    t, r = s["tr"], run / "restart"
    cplx = lambda z: z if np.iscomplexobj(z) else z[::2] + 1j * z[1::2]
    oro = t.ana(np.load(sorted((run / "fields").glob("orog_*.npy"))[0]).reshape(len(t.w), t.nlon))
    slope = np.sqrt(np.maximum(dot(s, oro, oro), 0)) / s["p"]["radius"]
    band = np.broadcast_to((np.abs(s["mu"]) < np.sin(np.radians(60)))[:, None], slope.shape)
    steep = band & (slope >= np.quantile(slope[band], 0.9))
    lev = [int(np.abs(s["sig"] - x).argmin()) for x in LAYERS]
    ps = np.exp(t.syn(s["lnps"]))
    T = t.syn((s["T"] - profile(s, ps))[lev])
    d = t.syn(np.array([cplx(np.load(r / f"curr_div_{k:03d}.npy").ravel()) for k in lev])) * 1e6
    h = json.loads((run / "run_health.json").read_text())
    c = h["courant_max"]
    cv = max(h["daily_vertical_courant_max"])
    return np.array([h["steps_above_warn"], h["steps_above_limit"], c["value"], cv, c["wind"], *rough(T, steep), *rough(d, steep), *rough(T, band & ~steep), *rough(d, band & ~steep)])


NAMES = ["steps > 0.8", "steps > 1", "Courant", "vertical C", "wind m/s"] + [f"{q} {p} {x}" for p in ("steep", "rest") for q in ("T", "div") for x in LAYERS]


if __name__ == "__main__":
    what, runs = sys.argv[1], sys.argv[2:]
    if what == "made":
        print(f"{'run':44s} | made, W m-2: today    CAM   flux | flux, sum of |level| | rms of the step, K: today, extra | largest, K/day: today, extra")
        A = []
        for r in runs:
            f = forms(r)
            A.append([f[n][0] for n in ("today", "CAM", "flux")])
            print(f"{'/'.join(pathlib.Path(r).parts[-3:])[-44:]:44s} | {f['today'][0]:+17.4f} {f['CAM'][0]:+.4f} {f['flux'][0]:+.5f} | {f['flux'][1]:.5f} | {f['today'][2]:.4f} {f['extra'][0]:.5f} | {f['today'][3]:.1f} {f['extra'][1]:.2f}", flush=True)
        if len(A) > 1:
            print("mean", np.round(np.mean(A, 0), 4))
    elif what == "share":
        for r in runs:
            for k in (1, 3):
                f = forms(r, k)
                print(f"{'/'.join(pathlib.Path(r).parts[-3:])[-44:]:44s} relief x{k}: today {f['today'][1]:.4f} W m-2, flux form {f['flux'][1]:.6f}, share {100 * f['flux'][1] / f['today'][1]:.3f} %", flush=True)
    elif what == "record":
        for r in runs[1:]:
            x, whole, span = record(r, float(runs[0]))
            if not len(x):
                print(f"{'/'.join(pathlib.Path(r).parts[-3:])[-44:]:44s} no piece of {runs[0]} days; all rows, {span:.1f} days: {whole:+.4f}")
                continue
            print(f"{'/'.join(pathlib.Path(r).parts[-3:])[-44:]:44s} {len(x)} pieces of {runs[0]} days: mean {x.mean():+.4f}, smallest {x.min():+.4f}, largest {x.max():+.4f}")
    elif what == "noise":
        A = np.array([noise(r) for r in runs])
        for i, n in enumerate(NAMES):
            x = A[:, i]
            print(f"{n:16s} mean {x.mean():8.3f}  scatter {x.std(ddof=1) if len(x) > 1 else 0:7.3f}  largest {x.max():8.3f} | " + " ".join(f"{v:.3f}" for v in x))
    else:
        for r in runs:
            print("/".join(pathlib.Path(r).parts[-3:]))
            for k, q, tau, e, n, g in growth(r):
                print(f"  relief x{k} (p_s max/min {q:.1f}), tau {tau / 3600:7.4f} h: largest |eigenvalue| {e:.9f}, growing modes {n}, largest gain in one step {g:.4f}", flush=True)
