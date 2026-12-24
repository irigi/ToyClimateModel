#!/usr/bin/env python3
"""Items 1 and 9: the ground budget under stable air, the exchange actually used, frozen-air replacements, optical depth, and
the heat carried to the pole (docs/plans/night-coupling-plan.md, parts 1 and 2). Read-only.

  tools/night_coupling_gray.py item1 RUN [RUN ...]     tidally locked runs (substellar longitude 270)
  tools/night_coupling_gray.py item9 RUN_1BAR RUN_3BAR
"""
import json
import os
import sys

import numpy as np

import night_coupling as nc

Z0M, Z0H = 5e-3, 1e-5
LAWS = ("louis", "fhz", "none", "infinite")


def clim(run, n):
    p = os.path.join(run, "climatology", n + ".npy")
    return np.load(p).astype(float) if os.path.exists(p) else None


def regions(s, locked):
    lat = np.degrees(s.lat)[:, None] * np.ones(s.shape[1])
    lon = np.degrees(s.lon)[None, :] * np.ones((s.shape[0], 1))
    w = s.w[:, None] * np.ones(s.shape)
    a = abs(lat)
    if not locked:
        return {"0-20": w * (a < 20), "60-90": w * (a > 60), "last row N+S": w * (a > a.max() - 0.01)}
    night = np.cos(np.radians(lat)) * np.cos(np.radians(lon - 270)) <= 1e-9
    anti = abs(lon - 90) <= 6
    return {"night": w * night, "antisolar 0-20": w * (anti & (a < 20)), "antisolar 30-50": w * (anti & (a > 30) & (a < 50)),
            "antisolar 60-90": w * (anti & (a > 60)), "poleward of 80, night": w * (night & (a > 80))}


def surface_table(run, s, reg):
    ts, sh, lh, dn, up, net = (clim(run, "mean_" + k) for k in ("ts", "shf", "lhf", "rlds", "rlus", "sfc_net"))
    tas = clim(run, "mean_tas")
    sw = net - dn + up + sh + lh
    reg = dict(reg)
    if "night" in reg:
        x = np.where(reg["night"] > 0, ts, 1e9)
        one = np.zeros(s.shape)
        one[np.unravel_index(x.argmin(), x.shape)] = 1
        reg["coldest point"] = one
    print("  time means [W/m2, + warms the ground]: Ts  tas-Ts |  LWdown  -LWup  -H  -LE  sun  net | LWdown share of the heat gain")
    for k, w in reg.items():
        m = lambda x: nc.wmean(x, w)
        gain = m(dn) + max(-m(sh), 0) + max(-m(lh), 0) + max(m(sw), 0)
        print(f"  {k:24s} {m(ts):7.2f} {m(tas - ts):6.2f} | {m(dn):7.1f} {-m(up):7.1f} {-m(sh):6.1f} {-m(lh):6.1f} {m(sw):6.1f} {m(net):6.2f} | {m(dn) / gain:.3f}")
    return reg


def instant(s, reg, rlds, other=0.0):
    """Exchange in the end state and frozen-air T_s; `rlds` from the state itself."""
    t, q, u, v = s.t[-1], s.q[-1], s.u[-1], s.v[-1]
    qs = nc.qsat_liquid(s.ts, s.ps)
    ri, za, rho, wind = nc.richardson(t, q, u, v, s.ts, qs, s.ps, s.sig[-1], s.rd, s.cp, s.g)
    cn = nc.coefficients("louis", za, Z0M, Z0H, 0 * ri)[1]
    ch, cf = (nc.coefficients(x, za, Z0M, Z0H, ri)[1] for x in ("louis", "fhz"))
    h = rho * s.cp * ch * wind * (s.ts - t - s.g * za / s.cp)
    out = {x: nc.frozen_air_ts(t, q, u, v, s.ps, s.sig[-1], rlds, other, Z0M, Z0H, s.rd, s.cp, s.g, x) for x in LAWS}
    print("  end state: Ts  T_L-Ts  wind_L | Ri p10/50/90 | C_H*1e3 (area mean) neutral louis fhz | rho cp C_H V | -H now | share Ri>1 | LWdown(state)")
    for k, w in reg.items():
        m = lambda x: nc.wmean(x, w)
        p = nc.wquant(ri, w, (0.1, 0.5, 0.9))
        print(f"  {k:24s} {m(s.ts):7.2f} {m(t - s.ts):6.2f} {m(wind):5.1f} | {p[0]:6.2f} {p[1]:6.2f} {p[2]:6.2f} | {1e3 * m(cn):.2f} {1e3 * m(ch):.3f} {1e3 * m(cf):.3f} |"
              f" {m(rho * s.cp * ch * wind):6.2f} | {-m(h):6.1f} | {m(ri > 1):.2f} | {m(rlds):6.1f}")
    print("  frozen air, T_s [K]: louis   fhz-louis   none-louis   infinite-louis | coldest value louis fhz infinite")
    for k, w in reg.items():
        m = lambda x: nc.wmean(x, w)
        lo = [np.where(w > 0, out[x], 1e9).min() for x in ("louis", "fhz", "infinite")]
        print(f"  {k:24s} {m(out['louis']):7.2f} {m(out['fhz'] - out['louis']):+6.2f} {m(out['none'] - out['louis']):+7.2f} {m(out['infinite'] - out['louis']):+7.2f}"
              f" | {lo[0]:6.1f} {lo[1]:6.1f} {lo[2]:6.1f}")
    return ri


def item1(run):
    s = nc.State(run)
    print(f"\n== {run}")
    reg = surface_table(run, s, regions(s, True))
    dp = np.diff(s.half)[:, None, None] * s.ps
    w = (s.q * dp).sum(0) / s.g
    tau = nc.tau_ms10(s.half, s.ps, w)
    code = 1.2 * (s.half[:, None, None] * s.ps / 1e5) + 0.01001 * w * (s.half[:, None, None] * s.ps / 1e5) ** 4
    print(f"  optical depth, code/paper - 1, largest over levels and columns: {abs(code[1:] / tau[1:] - 1).max():.2e}")
    rl = nc.rlds_gray(s.t, code)
    ri = instant(s, reg, rl)
    if "paper_t42" in run and "fast" in run:
        air_test(run, s, code)
    print("  T by level minus Ts, zonal/time mean, last rows N and S (mean):")
    zt, ts = clim(run, "zonal_t").reshape(s.sig.size, -1), clim(run, "mean_ts")
    for j in (0, 1, 2):
        c = 0.5 * (zt[-7:, j] + zt[-7:, -1 - j])
        print(f"   lat {np.degrees(s.lat[j]):5.1f} Ts(zonal) {0.5 * (ts[j].mean() + ts[-1 - j].mean()):6.1f} night Ts min {min(ts[j].min(), ts[-1 - j].min()):6.1f} T(sigma {', '.join('%.2f' % x for x in s.sig[-7:])}) = "
              + " ".join("%.1f" % x for x in c))
    p = os.path.join(run, "climatology", "heat_t.npy")
    if os.path.exists(p):  # independent check of LW down from the time-mean state, level by level formula
        t, q, ps = np.load(p), clim(run, "mean_q"), np.load(os.path.join(run, "climatology", "heat_ps.npy"))
        wm = (q * np.diff(s.half)[:, None, None] * ps).sum(0) / s.g
        d = nc.rlds_gray(t, nc.tau_ms10(s.half, ps, wm))
        for k, ww in reg.items():
            print(f"   LWdown from mean state (paper's formula) {k:24s} {nc.wmean(d, ww):7.2f}  model mean {nc.wmean(clim(run, 'mean_rlds'), ww):7.2f}"
                  f"  T_L-Ts mean {nc.wmean(t[-1] - clim(run, 'mean_ts'), ww):+.2f}  T at 0.97 {nc.wmean(t[-2] - clim(run, 'mean_ts'), ww):+.2f} 0.93 {nc.wmean(t[-3] - clim(run, 'mean_ts'), ww):+.2f} 0.87 {nc.wmean(t[-4] - clim(run, 'mean_ts'), ww):+.2f}")
    np.savez(os.path.join(os.environ.get("NC_OUT", "/tmp"), os.path.basename(run) + "_ri.npz"), ri=ri, w=reg["night"], wind=np.hypot(s.u[-1], s.v[-1]))


def air_test(run, s, tau):
    """Added after the first numbers: the polar air of the paper's Fig. 13a (contours where they meet the edges of the frame, about 88 deg:
    230 K at sigma 0.58 N, 0.44 S; 240 K at 0.98 N, 0.89 S; linear between, both ends averaged) in place of the model's, our exchange law kept."""
    sig = s.sig
    pn, ps_ = 230 + 10 * (sig - 0.58) / 0.40, 230 + 10 * (sig - 0.44) / 0.45
    paper = 0.5 * (pn + ps_)
    j = [0, -1]
    row = s.t[:, j].mean((1, 2))
    lay = sig > 0.5
    print("  air test, rows at 88 deg, end state: sigma, model T, paper T:", " ".join(f"{a:.2f}:{b:.0f}/{c:.0f}" for a, b, c in zip(sig[lay], row[lay], paper[lay])))
    a = lambda x: x[..., j, :]
    sun = a(sum(f * clim(run, "mean_" + n) for n, f in (("sfc_net", 1), ("rlds", -1), ("rlus", 1), ("shf", 1), ("lhf", 1))))  # half of each row is lit
    print(f"    sunlight absorbed by the ground, row mean {sun.mean():.1f} W/m2")
    for name, off, law in (("model air", None, "louis"), ("model air, Frierson law", None, "fhz"), ("paper air", 0, "louis"), ("paper air -3 K", -3, "louis"), ("paper air +3 K", 3, "louis"),
                           ("paper air, Frierson law", 0, "fhz"), ("paper air above sigma 0.98 only from LWdown", "lw", "louis")):
        t = s.t.copy()
        if off is not None:
            d = np.where(lay, paper - row + (0 if off == "lw" else off), 0.0)
            t += d[:, None, None]
        rl = nc.rlds_gray(t, tau)
        tl = s.t[-1] if off == "lw" else t[-1]
        x = nc.frozen_air_ts(a(tl), a(s.q[-1]), a(s.u[-1]), a(s.v[-1]), a(s.ps), s.sig[-1], a(rl), sun, Z0M, Z0H, s.rd, s.cp, s.g, law)
        print(f"    {name:46s} LWdown {a(rl).mean():6.1f}  Ts row mean {x.mean():6.1f}  lowest {x.min():6.1f}")


def item9(r1, r3):
    from mse_flux import Run, L, PW
    st = []
    for r in (r1, r3):
        s = nc.State(r)
        print(f"\n== {r}")
        reg = surface_table(r, s, regions(s, False))
        te = 8.4 + (2.2 - 8.4) * np.sin(s.lat) ** 2
        x = s.half[:, None, None]
        tau = (0.2 * x + 0.8 * x ** 4) * te[None, :, None] * np.ones((1,) + s.shape)
        m = {n: clim(r, "mean_" + n) for n in ("ts", "rlds", "rlus", "shf", "lhf", "sfc_net")}
        instant(s, reg, nc.rlds_gray(s.t, tau), m["rlus"] - m["rlds"] + m["shf"])  # sunlight and latent heat held at their means
        print("  hemispheres apart, last row N / S: Ts %.2f / %.2f" % (m["ts"][0].mean(), m["ts"][-1].mean()))
        zt, ts = clim(r, "zonal_t").reshape(s.sig.size, -1), clim(r, "mean_ts").mean(1)
        d = nc.rlds_gray(zt[:, :, None], tau[:, :, :1])[:, 0]
        sym = lambda f, j: 0.5 * (f[j] + f[-1 - j])
        for j in range(0, 6):
            print(f"   lat {np.degrees(s.lat[j]):5.1f} Ts {sym(ts, j):6.1f}  T-Ts at sigma {', '.join('%.2f' % v for v in s.sig[-6:])}: " +
                  " ".join("%+5.1f" % (sym(zt[k], j) - sym(ts, j)) for k in range(-6, 0)) + f"  LWdown paper formula {sym(d, j):6.1f} model {sym(clim(r, 'mean_rlds').mean(1), j):6.1f}")
        st.append((s, reg))
    print("\n== change 3 bar - 1 bar: dTs | dLWdown d(-H) d(-LE) d(sun) in W/m2 | the same / (4 sigma T^3) in K")
    for k in st[0][1]:
        w = st[0][1][k]
        v = []
        for r in (r1, r3):
            g = {n: nc.wmean(clim(r, "mean_" + n), w) for n in ("ts", "rlds", "rlus", "shf", "lhf", "sfc_net")}
            v.append([g["ts"], g["rlds"], -g["shf"], -g["lhf"], g["sfc_net"] - g["rlds"] + g["rlus"] + g["shf"] + g["lhf"]])
        d = np.array(v[1]) - v[0]
        f = 4 * nc.SB * (0.5 * (v[0][0] + v[1][0])) ** 3
        print(f"  {k:14s} {d[0]:+5.2f} | " + " ".join("%+6.1f" % x for x in d[1:]) + " | " + " ".join("%+5.2f" % (x / f) for x in d[1:]))
    print("\n== poleward transport [PW] (zonal integral, both hemispheres averaged)")
    for r in (r1, r3):
        R = Run(r)
        tot, mean = R.flux("sigma", 1)
        circ = 2 * np.pi * R.a * np.cos(R.lat)
        col = lambda f: circ * (f * R.dsig[None, :, None]).sum(1) / R.g / PW  # dry, latent by latitude
        T, M = col(tot), col(mean)
        E = T - M
        n = R.lat.size // 2
        anti = lambda f: 0.5 * (f[:n] - f[::-1][:n])
        la = np.degrees(R.lat[:n])
        ed, el = anti(E[0]), anti(E[1])
        asr, olr = (clim(r, "mean_" + k).mean(1) for k in ("asr", "olr"))
        ww = R.w * R.area
        cap = np.cumsum((olr - asr) * ww)[:n] / PW
        cap = 0.5 * (cap + np.cumsum(((olr - asr) * ww)[::-1])[:n] / PW)
        i = (ed + el).argmax()
        at = lambda f, x: float(np.interp(x, la[::-1], f[::-1]))
        print(f"  {os.path.basename(r)}: eddy MSE max {(ed + el)[i]:.2f} at {la[i]:.0f} (dry {ed[i]:.2f} latent {el[i]:.2f}); at 60: {at(ed + el, 60):.2f}, 70: {at(ed + el, 70):.2f}, 80: {at(ed + el, 80):.2f};"
              f" OLR-ASR poleward of 60: {at(cap, 58):.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "item1":
        for r in sys.argv[2:]:
            item1(r)
    else:
        item9(*sys.argv[2:4])
