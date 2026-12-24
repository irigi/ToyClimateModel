#!/usr/bin/env python3
"""Columns of THAI Ben 1: our final state and the published models' time means, with our longwave.

    .venv/bin/python tools/ben1_columns.py RUN THAI_DIR OUT.npz

Our column temperatures are only in the restart (one state, the last step); it is synthesised with
tools/restart_regrid.py's transform. The longwave is `toyclim radiation` ($TOYCLIM_BIN), checked against the run's own
OLR field of the same step. The same code is then run on the published columns and compared with their own saved
fluxes. OUT.npz: hemisphere-mean, substellar, terminator and night columns of our run (half levels, T, T_s)."""
import json, os, pathlib, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ben1_budget import MODELS, SB, load_ours, load_thai, weights
from restart_regrid import read_spec, synth

BIN = os.environ.get("TOYCLIM_BIN", "/home/blue-whale/Projects/ToyClimateModel/out/q56/toyclim_defaults")
CP, G = 1039.559169648331, 9.12


def ours_lw(ph, t, ts, knobs=""):
    """Our longwave for columns ph [n, L+1], t [n, L], ts [n]: OLR, down at the ground, net up at half levels."""
    cols = [dict(p_half=list(map(float, a)), t=list(map(float, b)), q=[0.0] * len(b), ts=float(c), albedo=[0.3, 0.3], s0=0.0, mu0=0.5,
                 t_eff=2600.0, co2_ppm=400.0, gravity=G) for a, b, c in zip(ph, t, ts)]
    with tempfile.TemporaryDirectory() as d:
        k, c = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        k.write_text(knobs)
        c.write_text(json.dumps(cols))
        r = json.loads(subprocess.run([BIN, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, check=True).stdout)
    up, dn = np.array([x["lw_up"] for x in r]), np.array([x["lw_down"] for x in r])
    return up[:, 0], dn[:, -1], up - dn


def heating(ph, net):
    """K/day from the net upward flux at half levels."""
    return G / CP * np.diff(net, axis=-1) / np.diff(ph, axis=-1) * 86400


def our_state(run, which="curr"):
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    half = np.asarray(meta["config"]["sigma_half"])
    lat = np.asarray(meta["grid"]["lat"])
    M = meta["truncation"]
    nlat, nlon = len(lat), len(meta["grid"]["lon"])
    r = run / "restart"
    s = lambda n: synth(read_spec(r / f"{which}_{n}.npy"), M, nlat, nlon)
    t = np.stack([s(f"tmp_{k:03d}") for k in range(len(half) - 1)]) + meta["planet"]["t_ref"]
    ps = np.exp(s("lnps"))
    if ps.mean() < 10:
        ps = ps * 1e5
    return half, t, ps


def thai_columns(d, m):
    lat, lon, sub, f = load_thai(d, m)
    p, t = f["p"], f["t"]
    if p[0].mean() > p[-1].mean():
        p, t = p[::-1], t[::-1]
    ps = f.get("ps")
    if ps is None:
        ps = p[-1] * np.exp(G * 20.0 / (296.7 * t[-1]))
    ph = np.concatenate([np.zeros((1,) + ps.shape), np.sqrt(p[1:] * p[:-1]), np.maximum(ps, p[-1] * 1.0001)[None]])
    return lat, lon, sub, f, ph, t


def flat(a):
    return a.reshape(a.shape[0], -1).T


def hemi(v, w, day):
    return [float((v * m).sum() / m.sum()) for m in (w, w * day, w * (1 - day))]


if __name__ == "__main__":
    run, thai, out = sys.argv[1:4]
    lat, lon, sub, f = load_ours(run)
    w, day = weights(lat, lon, sub)
    half, t, ps = our_state(run)
    last = sorted(pathlib.Path(run, "fields").glob("olr_*.npy"))[-1].stem.split("_")[1]
    ts = np.load(pathlib.Path(run) / "fields" / f"ts_{last}.npy").astype(float)
    olr = np.load(pathlib.Path(run) / "fields" / f"olr_{last}.npy").astype(float)
    ph = half[:, None, None] * ps[None]
    o, d, net = ours_lw(flat(ph), flat(t), ts.ravel())
    o, d = o.reshape(ts.shape), d.reshape(ts.shape)
    print("check on the last state: OLR offline - saved field: mean %.3f rms %.3f max %.3f" % ((w * (o - olr)).sum(), np.sqrt((w * (o - olr) ** 2).sum()), np.abs(o - olr).max()))
    lines = pathlib.Path(run, "diagnostics.csv").read_text().splitlines()
    dg = dict(zip(lines[0].split(","), map(float, lines[-1].split(","))))
    print("global: offline OLR %.2f down %.2f | diagnostics OLR %.2f down %.2f" % ((w * o).sum(), (w * d).sum(), dg["olr"], dg["rlds"]))
    print("last state  [globe, day, night]: Ts", np.round(hemi(ts, w, day), 2), "OLR", np.round(hemi(o, w, day), 2), "down", np.round(hemi(d, w, day), 2))
    print("time mean   [globe, day, night]: Ts", np.round(hemi(f["ts"], w, day), 2), "OLR", np.round(hemi(f["olr"], w, day), 2), "down", np.round(hemi(f["lwd"], w, day), 2))
    # columns
    c = np.cos(np.radians(lat))[:, None] * np.cos(np.radians(lon - sub))[None]
    j, i = np.unravel_index(c.argmax(), c.shape)
    masks = {"day mean": w * day, "night mean": w * (1 - day), "substellar (40 deg)": w * (c > np.cos(np.radians(40))),
             "terminator (+-10 deg)": w * (np.abs(c) < np.sin(np.radians(10))), "antistellar (40 deg)": w * (c < -np.cos(np.radians(40)))}
    inv = (t[:-1].max(0) - ts) * (c < 0)
    jj, ii = np.unravel_index(inv.argmax(), inv.shape)
    e = np.zeros_like(w)
    e[jj, ii] = 1.0
    masks["strongest night inversion"] = e
    names, PH, T, TS = [], [], [], []
    for n, m in masks.items():
        m = m / m.sum()
        names.append(n)
        PH.append((ph * m).sum((1, 2)))
        T.append((t * m).sum((1, 2)))
        TS.append((ts * m).sum())
    np.savez(out, names=np.array(names), ph=np.array(PH), t=np.array(T), ts=np.array(TS), all_ph=flat(ph), all_t=flat(t), all_ts=ts.ravel(), all_w=w.ravel(), all_day=day.ravel())
    o1, d1, _ = ours_lw(PH, T, TS)
    for a in zip(names, TS, o1, d1, T):
        print("%-28s Ts %6.1f  OLR %6.1f  down %6.1f  T(lowest) %5.1f Tmax %5.1f" % (*a[:4], a[4][-1], a[4].max()))
    print("\nour longwave on the published models' time-mean columns, minus their own saved fluxes [globe, day, night]")
    for m in MODELS:
        la, lo, su, g, h, tt = thai_columns(thai, m)
        ww, dd = weights(la, lo, su)
        oo, do, _ = ours_lw(flat(h), flat(tt), g["ts"].ravel())
        oo, do = oo.reshape(ww.shape), do.reshape(ww.shape)
        print("%-8s own OLR %s ours-own %s | own down %s ours-own %s" % (m, np.round(hemi(g["olr"], ww, dd), 1), np.round(hemi(oo - g["olr"], ww, dd), 1), np.round(hemi(g["lwd"], ww, dd), 1), np.round(hemi(do - g["lwd"], ww, dd), 1)))
