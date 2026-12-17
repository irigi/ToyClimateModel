#!/usr/bin/env python3
"""What limits the day-side albedo of a tidally locked run: offline changes of the saved cloud, through the
model's own radiation with both shortwave keys (docs/plans/cloud-deck-diagnosis.md). Changes nothing in the model.

Usage: python tools/cloud_deck_offline.py RUN --case yang|hab1 --bin TOYCLIM [--snapshots 3] [--stride 4] [--rrtmg]
Columns and clouds as tools/cloud_sw_sizing.py (ice-covered columns of the Yang case left out). Albedo = reflected /
incident over the columns, also for the rings 0-45 and 45-87 degrees from the substellar point. --rrtmg also runs
RRTMG_SW (needs the climlab environment). Single process. The case earth uses an Earth run with land and ice left out."""
import argparse, json, pathlib, subprocess, sys, tempfile
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr
import cloud_sw_sizing as cs

ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--case", required=True)
ap.add_argument("--bin", required=True); ap.add_argument("--snapshots", type=int, default=3)
ap.add_argument("--stride", type=int, default=4); ap.add_argument("--rrtmg", action="store_true")
a = ap.parse_args()
KNOBS = 'sw_form = "star_bands"\ncloud_nir_bands = "separate"\n'
G = {"yang": 13.73, "hab1": 9.12, "earth": 9.80665}[a.case]
KEEP = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "t_eff", "co2_ppm", "cloud", "mu_min")


def model(cols):
    with tempfile.TemporaryDirectory() as tmp:
        k, c = pathlib.Path(tmp) / "k.toml", pathlib.Path(tmp) / "c.json"
        k.write_text(KNOBS); c.write_text(json.dumps([{x: v for x, v in y.items() if x in KEEP} for y in cols]))
        r = subprocess.run([a.bin, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True,
                           text=True, env={"RUST_LOG": "error", "RAYON_NUM_THREADS": "1"})
        if r.returncode:
            sys.exit(r.stderr[-800:])
    return np.array([x["sw_up_top"] for x in json.loads(r.stdout)])


run = pathlib.Path(a.run)
cols, w, tags, skipped = cs.columns(run, a.case, a.snapshots, a.stride)
cs.model = lambda cc, knobs=None: [{"sw_up_top": x} for x in model(cc)]
cs.invert_albedo(cols)
mu = np.array([c["mu0"] for c in cols]); s = np.array([c["s0"] for c in cols]); core = mu > np.cos(np.radians(45))
mk = cs.with_cloud


def arr(c):
    f, l, i = (np.array(c[k]) for k in ("frac", "lwp", "iwp")); return f, l, i


def mean_cloud(sel):
    """Mean cover and in-cloud paths of the selected columns."""
    F, L, I = zip(*(arr(cols[j]) for j in np.flatnonzero(sel))); ww = (w * s)[sel]
    F, L, I = map(np.array, (F, L, I)); f = np.average(F, axis=0, weights=ww)
    d = lambda X: np.average(F * X, axis=0, weights=ww) / np.maximum(f, 1e-9)
    return f, d(L), d(I)


fc, lc, ic = mean_cloud(mu > np.cos(np.radians(30)))


def setc(c, f, l, i):
    return mk({**c, "frac": list(f), "lwp": list(l), "iwp": list(i)})


def rfill(c, beta, rmax):
    """The scheme's in-cloud water r = min(beta qs, rmax) without the low-cloud thickness cap."""
    ph, t = np.array(c["p_half"]), np.array(c["t"]); p = 0.5 * (ph[1:] + ph[:-1]); dm = np.diff(ph) / G
    qs = 0.622 * 611.2 / p * np.exp(17.67 * (t - 273.15) / (t - 29.65)); fi = np.clip((273.15 - t) / 20, 0, 1)
    r = np.minimum(beta * qs, rmax) * dm
    return setc(c, c["frac"], (1 - fi) * r, fi * r)


V = {"as saved": [mk(c) for c in cols],
     "clear": [{**c, "cloud": None} for c in cols],
     "overcast: cover 1 where cover > 0.05": [mk(c, frac=np.where(np.array(c["frac"]) > .05, 1., c["frac"])) for c in cols],
     "low decks at full layer depth (no 320 m cap)": [rfill(c, .0233, 1.1655e-4) for c in cols]}
for k in (0.7, 2, 4, 8):
    V[f"in-cloud water x{k}"] = [mk(c, scale=k) for c in cols]
V["core cloud (0-30 deg mean) everywhere"] = [setc(c, fc, lc, ic) for c in cols]
V["core cloud everywhere, water x4"] = [setc(c, fc, 4 * lc, 4 * ic) for c in cols]
V["core cloud everywhere, overcast, water x4"] = [setc(c, np.where(fc > .05, 1., 0), 4 * lc, 4 * ic) for c in cols]
V["as saved, no vapour in the column"] = [{**mk(c), "q": [1e-9] * len(c["q"])} for c in cols]
V["overcast, water x8, no vapour"] = [{**mk(c, frac=np.where(np.array(c["frac"]) > .05, 1., 0), scale=8), "q": [1e-9] * len(c["q"])} for c in cols]
for k in (0.5, 0.25):
    V[f"as saved, vapour x{k}"] = [{**mk(c), "q": [k * x for x in c["q"]]} for c in cols]


def steady(c, pr, c0, lr, keep=True):
    """In-cloud water at which Sundqvist's (1989) release c0 l (1 - exp(-(l/lr)^2)) equals the condensation, for the
    column's precipitation pr [kg m-2 s-1] spread over its cloudy layers as by uniform saturated ascent (weights
    cover x d q_sat). An estimate: the condensation per layer was not saved. Thinner than the scheme's own: kept."""
    f, l, i = arr(c); ph, t = np.array(c["p_half"]), np.array(c["t"]); p = 0.5 * (ph[1:] + ph[:-1]); dm = np.diff(ph) / G
    qs = 0.622 * 611.2 / p * np.exp(17.67 * (t - 273.15) / (t - 29.65)); fi = np.clip((273.15 - t) / 20, 0, 1)
    wt = f * np.clip(np.gradient(qs), 0, None); wt[f < 0.05] = 0.0
    if wt.sum() <= 0 or pr <= 0:
        return setc(c, f, l, i)
    rate = np.where(wt > 0, pr * wt / wt.sum() / np.maximum(f * dm, 1e-9), 0.0)  # in-cloud source [kg/kg/s]
    lo, hi = np.zeros_like(rate), np.full_like(rate, 0.05)
    for _ in range(60):
        m = 0.5 * (lo + hi); up = c0 * m * (1 - np.exp(-(m / lr) ** 2)) < rate
        lo, hi = np.where(up, m, lo), np.where(up, hi, m)
    r = np.maximum(hi * (rate > 0), (l + i) / dm)
    return setc(c, f, (1 - fi) * r * dm, fi * r * dm)


pr = []
for tag in tags:  # precipitation of the same columns, in the order of cs.columns
    f = lambda n: np.load(run / "fields" / f"{n}_{tag}.npy").astype(float)  # noqa: E731
    meta = json.loads((run / "meta.json").read_text())["grid"]; P = f("precip"); sic = f("sic")
    land = f("land") if a.case == "earth" else 0 * P
    for j, la in enumerate(meta["lat"]):
        for i in range(0, len(meta["lon"]), a.stride):
            if np.cos(la) * np.cos(meta["lon"][i] - np.pi) > 0.05 and not (land[j, i] > 0 or (a.case != "hab1" and sic[j, i] > 0.01)):
                pr.append(P[j, i])
pr = np.array(pr) / (86400.0 if np.max(pr) > 0.05 else 1.0)
assert len(pr) == len(cols)
for c0, lr in ((1e-4, 3e-4), (3e-4, 3e-4), (1e-4, 5e-4)):
    V[f"balance with condensation, c0 {c0:g}, l_r {lr:g}"] = [steady(c, x, c0, lr) for c, x in zip(cols, pr)]
path = lambda cc: np.array([np.sum(np.array(c["frac"]) * (np.array(c["lwp"]) + np.array(c["iwp"]))) if "lwp" in c else 0 for c in cc])
W = w * s
alb = lambda up, k: float((w * up)[k].sum() / W[k].sum())
al = np.ones(len(cols), bool)
print(f"{run} {a.case}: {len(cols)} columns, snapshots {tags}, incident left out (ice) {skipped[0]/sum(skipped):.3f}, "
      f"incident share of 0-45 deg {W[core].sum()/W.sum():.2f}")
if cols[0]["up_run"] is not None:
    print("run's own albedo", alb(np.array([c["up_run"] for c in cols]), al))
print(f"{'variant':48s} all    0-45   45-87   path g/m2" + ("   | RRTMG all 0-45 45-87" if a.rrtmg else ""))
for name, cc in V.items():
    u = model(cc); pw_ = path(cc) if name != "clear" else 0 * w
    line = (f"{name:48s} {alb(u, al):.3f}  {alb(u, core):.3f}  {alb(u, ~core):.3f}  "
            f"{1e3*np.average(pw_[core], weights=w[core]):6.0f} {1e3*np.average(pw_[~core], weights=w[~core]):5.0f}")
    if a.rrtmg and "vapour" not in name:
        if cc[0].get("cloud") is None:
            cc = [mk(c, scale=0.0, frac=0 * np.array(c["frac"])) for c in cols]
        cc = [{**c, "bnds": {"all": c["bnds"]["all"]}} for c in cc]
        r = np.array([cs.rrtmg(c)["all"][0] for c in cc]); line += f"   | {alb(r, al):.3f} {alb(r, core):.3f} {alb(r, ~core):.3f}"
    print(line, flush=True)
