#!/usr/bin/env python3
"""Kinetic energy near the cut-off from saved restarts (docs/plans/investigation-polar-air.md, section 10.2).

  tools/polar_air_spectra.py NAME=RUN[@A-B] ... [--ref NAME=NAME42 ...] [--csv F.csv] [--png F.png]

RUN is a folder of blocks (b*/restart); one instant per block end, days A to B. E(l) = kinetic energy per unit mass of the
eddies (m >= 1) by total wavenumber l, a^2 / (2 l(l+1)) times the global mean square of vorticity and divergence, mean over
the mass of the atmosphere. Errors: standard error of ln E over the instants. Rules (A) and (B) are those of the plan.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def packed(M):
    """l and m of the packed coefficients, m by m (spectral/packing.rs)."""
    return (np.concatenate([np.arange(m, M + 1) for m in range(M + 1)]),
            np.concatenate([np.full(M + 1 - m, m) for m in range(M + 1)]))


def spectrum(block, eddies=True):
    """E(l) [m2/s2], l = 0..M, of the instant at the end of a block, and its mass weighting over the levels."""
    meta = json.loads((block / "meta.json").read_text())
    M, a = meta["truncation"], meta["planet"]["radius"]
    ds = np.diff(json.loads((block / "climatology/heat_budget.json").read_text())["sigma_half"]) if (
        block / "climatology/heat_budget.json").exists() else np.diff(meta["config"]["sigma_half"])
    l, m = packed(M)
    # global mean of f^2 = 1/2 sum over l of |f_l0|^2 + 2 sum over m > 0 of |f_lm|^2 (P normalised to 1 over sin(lat))
    w = np.where(m > 0, 1.0, 0.0 if eddies else 0.5)
    e = np.zeros(M + 1)
    for k, d in enumerate(ds):
        for f in ("vor", "div"):
            c = np.load(block / f"restart/curr_{f}_{k:03d}.npy")
            e += d * np.bincount(l, w * (c ** 2).sum(-1), M + 1)
    e[1:] *= a ** 2 / (2 * np.arange(1, M + 1) * np.arange(2, M + 2))
    e[0] = 0
    return e


def instants(run, days=None):
    out = []
    for b in sorted(Path(run).glob("b*[0-9]")):
        t = int(b.name[1:])
        if days is None or days[0] <= t <= days[1]:
            out.append(spectrum(b))
    if not out:
        raise SystemExit(f"{run}: no instants in {days}")
    return np.array(out)


def mean_se(x):
    return x.mean(), x.std(ddof=1) / np.sqrt(len(x))


def tail(E):
    """Rule (A), per instant: ln of (last three waves / power law of the middle third), ln of (last three / the three before)."""
    M = E.shape[1] - 1
    mid, end = np.arange(M // 3, 2 * M // 3 + 1), np.arange(M - 2, M + 1)
    r, up = [], []
    for e in np.log(E[:, 1:]):
        e = np.concatenate([[np.nan], e])
        p = np.polyfit(np.log(mid), e[mid], 1)
        r.append((e[end] - np.polyval(p, np.log(end))).mean())
        up.append(e[end].mean() - e[end - 3].mean())
    return np.array(r), np.array(up)


def word_a(r, up):
    (x, s), (u, su) = mean_se(r), mean_se(up)
    if x > 2.8 * s or u > 2.8 * su:
        return "energy piles up"
    if x + 2.8 * s < np.log(0.1):
        return "cut hard"
    return "neither"


def word_b(d, se):
    if d - 2.8 * se > np.log(2):
        return "too much energy"
    if d + 2.8 * se < -np.log(2):
        return "too little energy"
    return "within a factor of 2" if abs(d) + 2.8 * se < np.log(2) else "undecided"


def word_t21(a, b):
    """Both rules together for a T21 run."""
    if b == "too little energy" and a != "energy piles up":
        return "smoothing too strong"
    if b == "too much energy" and a != "cut hard":
        return "smoothing too weak"
    return "neither" if b == "within a factor of 2" and a == "neither" else "undecided"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--csv")
    ap.add_argument("--png")
    a = ap.parse_args()
    R = {}
    for s in a.runs:
        n, p = s.split("=", 1)
        p, _, d = p.partition("@")
        R[n] = instants(p, tuple(map(int, d.split("-"))) if d else None)
    ref = dict(x.split("=", 1) for x in a.ref)
    for n, E in R.items():
        M = E.shape[1] - 1
        r, up = tail(E)
        wa = word_a(r, up)
        x, s = mean_se(r)
        u, su = mean_se(up)
        print(f"\n{n}: T{M}, {len(E)} instants; eddy kinetic energy {E.sum(1).mean():.1f} m2/s2")
        print(f"  (A) last three waves / power law of l {M // 3}-{2 * M // 3}: {np.exp(x):.3g} (ln {x:+.2f}, se {s:.2f}); "
              f"/ the three before: {np.exp(u):.2f} (ln {u:+.2f}, se {su:.2f}): {wa}")
        if n in ref:
            F = R[ref[n]]
            band = np.arange(15, 22)
            q = [np.log(z[:, band]).mean(1) for z in (E, F)]
            (x1, s1), (x2, s2) = map(mean_se, q)
            d, se = x1 - x2, float(np.hypot(s1, s2))
            wb = word_b(d, se)
            print(f"  (B) l 15-21 against {ref[n]}: {np.exp(d):.2f} times (ln {d:+.2f}, se {se:.2f}): {wb}; together: {word_t21(wa, wb)}")
            print("      by l: " + " ".join(f"{k}:{np.exp(np.log(E[:, k]).mean() - np.log(F[:, k]).mean()):.2f}" for k in range(1, M + 1)))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run", "l", "E_m2_s2", "se_lnE", "instants"])
            for n, E in R.items():
                for k in range(1, E.shape[1]):
                    x, s = mean_se(np.log(E[:, k]))
                    w.writerow([n, k, f"{np.exp(x):.5g}", f"{s:.3f}", len(E)])
    if a.png:
        plot(R, a.png)


def plot(R, png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    bars = sorted({n.split()[0] for n in R})
    fig, ax = plt.subplots(1, len(bars), figsize=(5.2 * len(bars), 4.4), sharey=True, squeeze=False)
    col = {"T21-2.4h": ("#2a78d6", "-"), "T21-12h": ("#eb6834", "-"), "T42-2.4h": ("#1baf7a", "--"), "T42-12h": ("#4a3aa7", "--")}
    for x, b in zip(ax[0], bars):
        for n, E in R.items():
            if n.split()[0] != b:
                continue
            k = np.arange(1, E.shape[1])
            c, ls = col.get(n.split()[1], ("k", "-"))
            x.loglog(k, np.exp(np.log(E[:, 1:]).mean(0)), color=c, ls=ls, lw=2, label=n.split()[1])
        k = np.array([10, 42])
        y = 2 * np.exp(np.log(R[[n for n in R if n.startswith(b)][0]][:, 10]).mean())
        x.loglog(k, y * (k / 10.0) ** -3, color="0.6", lw=1)
        x.text(30, y * 3.0 ** -3 * 1.3, r"$l^{-3}$", color="0.4")
        x.set_title(b.replace("bar", " bar"), loc="left")
        x.set_xlabel("total wavenumber l")
        x.grid(alpha=0.25, lw=0.5)
    ax[0][0].set_ylabel("eddy kinetic energy per wavenumber [m² s⁻²]")
    ax[0][0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(png, dpi=150)


if __name__ == "__main__":
    main()
