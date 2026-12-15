"""Offline proposal for the semi-gray shortwave above 300 K (owner decision on questions 39 and 42 of
2026-12-15, ruling 3 and step 3). Nothing here changes the model, its defaults or its knobs.

    .rrtmg/bin/python -I tools/sw_hot_proposal.py fit --out <dir> [--procs 6]
    .rrtmg/bin/python -I tools/sw_hot_proposal.py pole <run> --fit <dir>/fit.json --out <dir>

The scheme (semigray.rs): visible band (no water), and the near-IR split into two gray pseudo-bands,
weights (1 - vis) * share and (1 - vis) * (1 - share), each with layer optical depth
tau = (k q m + d dp/p0) (p / p_ref)^n (k_wv = [0.00246, 0.238] m2 kg-1, dry_abs = [0, 0.406], n = 0.372).

Emulation. The two-stream solve is linear in the band sources, so a near-IR made of N gray terms
(k_i, d_i) with weights w_i (sum 1) gives  F = V + (1 - vis) sum_i w_i n_i,  where n_i are the near-IR
responses per unit near-IR flux of a model run with share = 1 and (k_wv[0], dry_abs[0]) = (k_i, d_i), and V
is the visible part (from a run with k = 1e9, where the near-IR is absorbed in the top layer: its reflected
and surface fluxes are 0). Every number below is the model's own code run through `toyclim radiation`.

Reference: RRTMG_SW (climlab), one run per band with the whole flux put into that band (bndsolvar, as in
tools/redstar_sw.py), so the response to any star is the Planck-weighted sum over the bands. Near-IR =
RRTMG bands below 12850 cm-1 (> 0.78 um; the model's edge is 0.75 um, a 3 % sliver of the band 12850-16000
cm-1 differs). Columns: Earth air (climlab defaults, 400 ppm CO2, no ozone), moist adiabats on L26 with a
200 K stratosphere, T_s 250-340 K every 10 K, RH 0.75 and 1, cos zenith 0.25 / 0.5 / 0.87, surface albedo
0.06 / 0.25; p_s = 1 bar of air + the surface vapour pressure.

Three forms, each fitted by non-negative least squares on (reflected at the top, down at the surface,
absorbed above 500 hPa) per unit incident flux:
  (1) the current two terms (no fit);
  (2) the best two-term refit: every pair of candidate terms, its weight by least squares, over 250-340 K;
  (3) N terms: per RRTMG near-IR band b, weights w_bi (sum 1) fitted on that band's responses; a star's
      weights are w_i(T_eff) = sum_b s_b(T_eff) w_bi / sum_b s_b, s_b the Planck share of band b.
"""
import argparse
import itertools
import json
import pathlib
import sys
import tempfile
import warnings
from multiprocessing import Pool

import numpy as np
from scipy.optimize import nnls

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402
import redstar_sw as rs  # noqa: E402

KS = [0.0, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0, 3.0]
DS = [0.0, 0.406]
TERMS = [(k, d) for k in KS for d in DS]
CURRENT = {"share": 0.717843, "k": [0.00246, 0.238], "d": [0.0, 0.406]}
VIS_EDGE = 0.75e-6  # [m] of the proposed forms; --vis-edge 0.625e-6 puts RRTMG band 12850-16000 cm-1 in the near-IR
NIR_BANDS = [i for i, b in enumerate(rs.BANDS) if b[1] <= 12850]
STARS = {"Sun": None, "3400 K": 3400.0, "3000 K": 3000.0}
TS = list(range(250, 341, 10))


def columns():
    half = cr.l26_half()
    out = []
    for ts in TS:
        for rh in (0.75, 1.0):
            ps = 1e5 + rh * 611.2 * np.exp(17.67 * (ts - 273.15) / (ts - 29.65))
            ph, t, q = cr.moist_adiabat(float(ts), ps, rh, half)
            for mu in (0.25, 0.5, 0.87):
                for alb in (0.06, 0.25):
                    out.append({"p_half": ph.tolist(), "t": t.tolist(), "q": q.tolist(), "ts": float(ts),
                                "albedo": [alb, alb], "s0": 1000.0 * mu, "mu0": mu, "co2_ppm": 400.0,
                                "rh": rh})
    return out


def triple(r, c):
    """(reflected at the top, down at the surface, absorbed above 500 hPa) per unit incident flux."""
    ph = np.asarray(c["p_half"])
    net = np.asarray(r["sw_net"])
    aloft = net[0] - np.interp(5e4, ph, net)
    return np.array([r["sw_up_top"], r["sw_down_sfc"], aloft]) / c["s0"]


def rrtmg_band(args):
    c, b = args
    f = np.zeros(14)
    if b is None:
        return None
    f[b] = 1.0 / rs.KURUCZ[b]
    r = rs.rrtmg_sw({**c, "bndsolvar": f.tolist(), "gases": "earth"})
    return triple(r, c).tolist()


def model_runs(cols, t_eff, knobs):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm", "cloud", "mu_min")
    cs = [{**{k: v for k, v in c.items() if k in keep}, "t_eff": t_eff} for c in cols]
    with tempfile.TemporaryDirectory() as tmp:
        r = cr.toyclim(knobs, cs, pathlib.Path(tmp))
    return r


def unit_responses(cols, t_eff):
    """V (visible part per unit incident) and n_i (near-IR responses per unit near-IR flux)."""
    e = {"vis_edge": VIS_EDGE}
    vis = vis_fraction(t_eff)
    big = model_runs(cols, t_eff, {**e, "nir_weak_share": 1.0, "k_wv": [1e9, 0.238], "dry_abs": [0.0, 0.406]})
    vv = np.array([triple(r, c) for r, c in zip(big, cols)])
    # with k = 1e9 the near-IR is absorbed in the top layer: all of it counts as absorbed aloft
    vv[:, 2] -= (1 - vis)
    n = []
    for k, d in TERMS:
        r = model_runs(cols, t_eff, {**e, "nir_weak_share": 1.0, "k_wv": [k, 0.238], "dry_abs": [d, 0.406]})
        n.append((np.array([triple(x, c) for x, c in zip(r, cols)]) - vv) / (1 - vis))
    return vv, np.array(n)  # [col, 3], [term, col, 3]


def vis_fraction(t_eff):
    """The model's visible fraction below 0.75 um (Planck), as semigray.rs computes it."""
    c2 = 1.438776877e-2
    x = c2 / (VIS_EDGE * t_eff)
    s = 0.0
    for n in range(1, 200):
        term = np.exp(-n * x) / n * (x ** 3 + 3 * x * x / n + 6 * x / n ** 2 + 6 / n ** 3)
        s += term
        if term < 1e-15:
            break
    return 15 / np.pi ** 4 * s


def fit_weights(n, target, rows=slice(None)):
    """NNLS weights over the terms with sum 1 (a heavy extra row); n [term, col, 3], target [col, 3]."""
    a = n[:, rows, :].reshape(n.shape[0], -1).T
    y = target[rows, :].ravel()
    big = 100.0
    a = np.vstack([a, big * np.ones(n.shape[0])])
    y = np.append(y, big)
    w, _ = nnls(a, y)
    return w


def star_shares(t_eff):
    """Planck share of each RRTMG band for a blackbody (None: the Kurucz Sun)."""
    if t_eff is None:
        return rs.KURUCZ / rs.KURUCZ.sum()
    f = rs.band_factors(t_eff) * rs.KURUCZ
    return f / f.sum()


def cmd_fit(a):
    cols = columns()
    print(f"{len(cols)} columns; RRTMG per band ({len(rs.BANDS)} bands)")
    cache = pathlib.Path(a.out) / "per_band.npy"
    if cache.exists():
        per_band = np.load(cache)
    else:
        with Pool(a.procs) as pool:
            per_band = np.array(pool.map(rrtmg_band, [(c, b) for b in range(14) for c in cols]))
        per_band = per_band.reshape(14, len(cols), 3)  # response per unit flux in band b
        pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
        np.save(cache, per_band)
    # RRTMG fails beyond its tables (p_s 1275 hPa at 340 K, RH 1: 1105 W m-2 absorbed above 500 hPa of 870
    # incident): keep only columns where, in every band, the absorption aloft does not exceed the atmosphere's
    alb = np.array([c["albedo"][1] for c in cols])
    atm = 1 - per_band[:, :, 0] - per_band[:, :, 1] * (1 - alb)
    ok = np.all(per_band[:, :, 2] <= atm + 0.01, axis=0) & np.all(per_band[:, :, 2] >= -0.01, axis=0)
    dropped = sorted({(c["ts"], c["rh"]) for c, k in zip(cols, ok) if not k})
    print(f"RRTMG outside its tables (absorption aloft above the atmosphere's) in {np.sum(~ok)} columns, "
          f"dropped: (T_s, RH) {dropped}")
    cols = [c for c, k in zip(cols, ok) if k]
    per_band = per_band[:, ok, :]
    res = {"terms": TERMS, "ts": [c["ts"] for c in cols], "stars": {}, "dropped": [list(x) for x in dropped]}
    # (3) band weights, fitted once on the band responses over 250-340 K (star-free)
    n_sun = None
    w_band = {}
    for t_name, t_eff in STARS.items():
        te = t_eff or 5772.0
        vv, n = unit_responses(cols, te)
        if n_sun is None:
            n_sun = n
            for b in NIR_BANDS:
                w_band[b] = fit_weights(n, per_band[b])
        s = star_shares(t_eff)
        ref = np.einsum("b,bcx->cx", s, per_band)
        # model forms: full fluxes F = V + (1 - vis) sum w n
        vis = vis_fraction(te)

        def full(w):
            return vv + (1 - vis) * np.einsum("i,icx->cx", w, n)
        cur = model_runs(cols, te, {})  # the current scheme, defaults
        f_cur = np.array([triple(r, c) for r, c in zip(cur, cols)])
        # (2) best pair over 250-340 K
        best = None
        for i, j in itertools.combinations(range(len(TERMS)), 2):
            w2 = fit_weights(n[[i, j]], (ref - vv) / (1 - vis))
            e = np.sum((full(np.bincount([i, j], weights=w2, minlength=len(TERMS))) - ref) ** 2)
            if best is None or e < best[0]:
                best = (e, i, j, w2)
        w_pair = np.bincount([best[1], best[2]], weights=best[3], minlength=len(TERMS))
        # (3) N terms from the band weights and this star's shares
        sn = np.array([s[b] for b in NIR_BANDS])
        w_n = sum(sn[i] * w_band[b] for i, b in enumerate(NIR_BANDS)) / sn.sum()
        forms = {"(1) current": f_cur, "(2) best pair": full(w_pair), "(3) N terms": full(w_n)}
        rows = {}
        ts = np.array([c["ts"] for c in cols])
        for name, f in forms.items():
            d = (f - ref) * np.array([c["s0"] for c in cols])[:, None]  # W m-2 at the column's incident flux
            rows[name] = {rng: {q: float(np.sqrt(np.mean(d[(ts >= lo) & (ts <= hi), qi] ** 2)))
                                for qi, q in enumerate(["up", "sfc", "aloft"])}
                          for rng, (lo, hi) in {"250-300": (250, 300), "310-340": (310, 340)}.items()}
            rows[name]["max_abs_sfc_310_340"] = float(np.max(np.abs(d[ts >= 310, 1])))
        res["stars"][t_name] = {"rows": rows, "pair": [TERMS[best[1]], TERMS[best[2]], best[3].tolist()],
                                "weights_n": w_n.tolist(), "vis": vis}
        print(f"\n== {t_name}: rms (model - RRTMG) [W m-2 at the column's incident flux], reflected / surface / aloft")
        for name, r in rows.items():
            print(f"  {name:14s} 250-300 K: {r['250-300']['up']:5.1f} {r['250-300']['sfc']:5.1f} {r['250-300']['aloft']:5.1f}"
                  f"   310-340 K: {r['310-340']['up']:5.1f} {r['310-340']['sfc']:5.1f} {r['310-340']['aloft']:5.1f}"
                  f"   max |sfc| 310-340: {r['max_abs_sfc_310_340']:5.1f}")
        print(f"  best pair: {TERMS[best[1]]} {TERMS[best[2]]} weights {np.round(best[3], 3).tolist()}")
        print("  N-term weights (k, d): " + ", ".join(f"{TERMS[i]}: {w:.3f}" for i, w in enumerate(w_n) if w > 1e-3))
    res["w_band"] = {int(b): w.tolist() for b, w in w_band.items()}
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / "fit.json").write_text(json.dumps(res, indent=1))
    earth_change(a, res)


def nterm_flux(cols, t_eff, w):
    """The N-term form's fluxes of `cols` [W m-2]: with weights summing to 1 the mixture is the weighted
    sum of the single-term runs (the visible part is the same in each)."""
    out = None
    for wi, (k, d) in zip(w, TERMS):
        if wi <= 0:
            continue
        f = current_flux(cols, t_eff, {"vis_edge": VIS_EDGE, "nir_weak_share": 1.0, "k_wv": [k, 0.238], "dry_abs": [d, 0.406]})
        out = {key: wi * v for key, v in f.items()} if out is None else {key: out[key] + wi * f[key] for key in out}
    return out


def current_flux(cols, t_eff, knobs=None):
    r = model_runs(cols, t_eff, knobs or {})
    return {"up": np.array([x["sw_up_top"] for x in r]), "sfc": np.array([x["sw_down_sfc"] for x in r]),
            "atm": np.array([x["sw_net"][0] - x["sw_net"][-1] for x in r]),
            "sfc_net": np.array([x["sw_net"][-1] for x in r])}


def earth_change(a, res):
    """How much the N-term form changes Earth columns at 260-300 K (Sun, RH 0.75, albedo 0.06, cos zenith
    0.5, 1000 W m-2 x 0.5): against the current scheme and against RRTMG."""
    w = np.array(res["stars"]["Sun"]["weights_n"])
    cols = [c for c in columns() if 260 <= c["ts"] <= 300 and c["rh"] == 0.75 and c["mu0"] == 0.5
            and c["albedo"][0] == 0.06]
    cur, new = current_flux(cols, 5772.0), nterm_flux(cols, 5772.0, w)
    with Pool(a.procs) as pool:
        ref = pool.map(rs.rrtmg_sw, [{**c, "bndsolvar": np.ones(14).tolist(), "gases": "earth"} for c in cols])
    print("\n== Earth columns (Sun, RH 0.75, albedo 0.06, cos zenith 0.5, 500 W m-2 incident) [W m-2]")
    print("T_s   reflected: RRTMG current N-term | surface down: RRTMG current N-term | atmosphere: current N-term")
    out = []
    for i, c in enumerate(cols):
        ra = ref[i]["sw_net"][0] - ref[i]["sw_net"][-1]
        print(f"{c['ts']:.0f}  {ref[i]['sw_up_top']:6.1f} {cur['up'][i]:6.1f} {new['up'][i]:6.1f} | "
              f"{ref[i]['sw_down_sfc']:6.1f} {cur['sfc'][i]:6.1f} {new['sfc'][i]:6.1f} | "
              f"{ra:6.1f} {cur['atm'][i]:6.1f} {new['atm'][i]:6.1f}")
        out.append({"ts": c["ts"], "rrtmg": [ref[i]["sw_up_top"], ref[i]["sw_down_sfc"], ra],
                    "current": [cur["up"][i], cur["sfc"][i], cur["atm"][i]],
                    "nterm": [new["up"][i], new["sfc"][i], new["atm"][i]]})
    (pathlib.Path(a.out) / "earth_change.json").write_text(json.dumps(out, indent=1))


def cmd_pole(a):
    """The Linsenmeier obliquity-90 run's summer pole, clear sky (the run saved no cloud water): current
    scheme against the N-term form, under the run's own sun."""
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    lat, lon, w = (np.asarray(meta["grid"][k]) for k in ("lat", "lon", "weights"))
    o = meta["config"]["orbit"]
    year, s0 = o["year"], o["instellation"]
    obl = np.radians(o["obliquity"])
    dt = meta["config"]["dt"]
    fit = json.loads(pathlib.Path(a.fit).read_text())
    wn = np.array(fit["stars"]["Sun"]["weights_n"])
    half = cr.l26_half()
    cols, wts = [], []
    names = sorted((run / "fields").glob("t_*.npy"), key=lambda p: int(p.stem.split("_")[1]))
    for p in names[:: a.every]:
        step = int(p.stem.split("_")[1])
        t_s = step * dt
        ls = 2 * np.pi * t_s / year  # e = 0, start_solar_longitude 0
        dec = np.arcsin(np.sin(obl) * np.sin(ls))
        f = lambda n: np.load(run / "fields" / f"{n}_{step:06d}.npy").astype(float)  # noqa: E731
        t, q, ts, ps, sic, asr = f("t"), f("q"), f("ts"), f("ps"), f("sic"), f("asr")
        # subsolar longitude: the one whose sunlit mask best matches asr > 1 W m-2 (no phase convention assumed)
        lit = asr > 1.0
        cands = np.radians(np.arange(0.0, 360.0, 1.0))
        score = [np.sum(((np.sin(lat)[:, None] * np.sin(dec) + np.cos(lat)[:, None] * np.cos(dec)
                          * np.cos(lon[None, :] - c0)) > 0) == lit) for c0 in cands]
        lss = cands[int(np.argmax(score))]
        for j in np.where(lat >= np.radians(a.lat_min))[0]:
            for i in range(len(lon)):
                mu = np.sin(lat[j]) * np.sin(dec) + np.cos(lat[j]) * np.cos(dec) * np.cos(lon[i] - lss)
                if mu <= 0.05 or sic[j, i] > 0.01:
                    continue
                cols.append({"p_half": (half * ps[j, i]).tolist(), "t": t[:, j, i].tolist(),
                             "q": np.maximum(q[:, j, i], 0).tolist(), "ts": float(ts[j, i]), "albedo": [0.069, 0.069],
                             "s0": float(s0 * mu), "mu0": float(mu), "co2_ppm": 380.0, "mu_min": 0.05})
                wts.append(w[j])
    wts = np.asarray(wts)
    print(f"{run}: {len(cols)} sunlit ice-free columns poleward of {a.lat_min} N, every {a.every}th snapshot")
    cur, new = current_flux(cols, 5772.0), nterm_flux(cols, 5772.0, wn)
    with Pool(a.procs) as pool:
        ref = pool.map(rs.rrtmg_sw, [{**c, "t_eff": 5772.0, "bndsolvar": np.ones(14).tolist(), "gases": "earth"}
                                     for c in cols])
    rr = {"up": np.array([x["sw_up_top"] for x in ref]), "sfc_net": np.array([x["sw_net"][-1] for x in ref]),
          "atm": np.array([x["sw_net"][0] - x["sw_net"][-1] for x in ref])}
    s_in = np.array([c["s0"] for c in cols])
    mean = lambda x: float(np.sum(wts * x) / np.sum(wts))  # noqa: E731
    out = {"n": len(cols), "ts_mean": mean(np.array([c["ts"] for c in cols])), "incident": mean(s_in)}
    print(f"  mean T_s {out['ts_mean']:.1f} K, incident {out['incident']:.1f} W m-2 (sunlit columns)")
    for name, f in (("RRTMG", rr), ("current", cur), ("N-term", new)):
        out[name] = {"absorbed": mean(s_in - f["up"]), "surface": mean(f["sfc_net"]), "atmosphere": mean(f["atm"])}
        print(f"  {name:8s} absorbed {out[name]['absorbed']:6.1f}, by the surface {out[name]['surface']:6.1f}, "
              f"by the atmosphere {out[name]['atmosphere']:6.1f} W m-2")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / "pole.json").write_text(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--out", required=True)
    f.add_argument("--procs", type=int, default=6)
    f.add_argument("--vis-edge", type=float, default=0.75e-6, help="visible edge of the proposed forms [m]")
    p = sub.add_parser("pole")
    p.add_argument("run")
    p.add_argument("--fit", required=True)
    p.add_argument("--lat-min", type=float, default=70.0)
    p.add_argument("--every", type=int, default=4)
    p.add_argument("--procs", type=int, default=6)
    p.add_argument("--out", required=True)
    p.add_argument("--vis-edge", type=float, default=0.75e-6, help="as in the fit used")
    a = ap.parse_args()
    global VIS_EDGE, NIR_BANDS
    VIS_EDGE = a.vis_edge
    NIR_BANDS = [i for i, b in enumerate(rs.BANDS) if b[1] <= 1e-2 / VIS_EDGE + 1]
    {"fit": cmd_fit, "pole": cmd_pole}[a.cmd](a)


if __name__ == "__main__":
    main()
