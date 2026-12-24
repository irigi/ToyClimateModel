#!/usr/bin/env python3
"""Why today's clouds are bright enough with too little water (question 263): docs/plans/cloud-brightness.md.
Saved output and observations only.

    .venv/bin/python -I tools/cloud_brightness.py cci DIR      # DIR/2007MM.nc (Cloud_cci L3C) -> out/cloud-brightness/cci.npz
    .venv/bin/python -I tools/cloud_brightness.py model        # snapshots of both runs -> model.json
    .venv/bin/python -I tools/cloud_brightness.py read         # the reading -> reading.txt, reading.json
    .venv/bin/python -I tools/cloud_brightness.py corrected    # the same without the 6-hourly sampling of the sun
    .venv/bin/python -I tools/cloud_brightness.py after        # added after the reading, no weight -> after.txt
    .venv/bin/python -I tools/cloud_brightness.py figure       # docs/figures/cloud_brightness.png

E = -(shortwave cloud effect) / sunlight = C F(H (k_l L + k_i I) / C, a); H is the remainder. ln(E_model / E_obs) is split over
a, C, L, I, k_l, k_i, H by Shapley's mean over all orders. Means: E and a are ratios of region means of monthly fluxes; C, L, I
area means over the year, on the 1-degree cells of the frozen E4n masks (nearest model cell).
"""
import json
import math
import os
import pathlib
import sys
import warnings

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cloud_water_limit as cw  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out/cloud-brightness"
RAW = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel/reference/raw")
E4N = pathlib.Path("/home/blue-whale/Projects/tcm-wt-fable-cloudwater/out/cwlimit")
RUNS = {"today": pathlib.Path("/home/blue-whale/Projects/tcm-wt-maps/out/q141/year"),
        "#65": pathlib.Path("/home/blue-whale/Projects/tcm-wt-fable-cloudwater/out/q146/year")}
NAMES = ("a", "C", "L", "I", "k_l", "k_i", "H")
GAMMA = 0.75 * (1 - 0.854)


def kl(r):
    """Slingo (1989) band 1, m2/g, r in um (the model's law)."""
    return 2.817e-2 + 1.305 / r


def ki(r):
    """Ebert & Curry (1992) band 1, m2/g."""
    return 3.448e-3 + 2.431 / r


def ruler(tau, a):
    r = GAMMA * tau / (1 + GAMMA * tau)
    return r + (1 - r) ** 2 * a / (1 - a * r) - a


def invert(e, a):
    """tau with ruler(tau, a) = e, by bisection (the ruler rises with tau)."""
    lo, hi = 1e-6, 1e5
    if not 0 < e < ruler(hi, a):
        return math.nan
    for _ in range(200):
        m = math.sqrt(lo * hi)
        lo, hi = (m, hi) if ruler(m, a) < e else (lo, m)
    return m


def effect(x):
    a, c, liq, ice, k1, k2, h = x
    return c * ruler(h * (k1 * liq + k2 * ice) / c, a)


def with_h(e, a, c, liq, ice, k1, k2):
    """The seven factors; H from the measured E."""
    return a, c, liq, ice, k1, k2, invert(e / c, a) / ((k1 * liq + k2 * ice) / c)


def shapley(m, o):
    """Parts of ln(effect(m) / effect(o))."""
    n = len(m)
    f = {s: math.log(effect([m[i] if s >> i & 1 else o[i] for i in range(n)])) for s in range(1 << n)}
    out = [0.0] * n
    for i in range(n):
        for s in range(1 << n):
            if not s >> i & 1:
                k = bin(s).count("1")
                out[i] += math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n) * (f[s | 1 << i] - f[s])
    return out


def areas():
    table, masks = cw.frozen()
    ar = cw.areas(masks)
    return table, {k: m for k, m in ar.items() if k[1] != "band"}


def mean(x, m, w=None):
    """Area mean over mask m of a 1-degree field (weight w besides the area), nan left out."""
    w = cw.W1 * (1 if w is None else np.nan_to_num(w)) * m * np.isfinite(x)
    return float((np.nan_to_num(x) * w).sum() / w.sum())


def cci(folder):
    """Annual fields on 1 degree: cover-weighted in-cloud means over the months of Cloud_cci L3C."""
    import netCDF4

    files = sorted(pathlib.Path(folder).glob("2007??.nc"))
    assert len(files) == 12, len(files)
    acc = {}

    def add(k, x, w):
        ok = np.isfinite(x) & np.isfinite(w) & (w > 0)
        s = acc.setdefault(k, [np.zeros((180, 360)), np.zeros((180, 360))])
        for t, y in zip(s, (np.where(ok, x, 0) * np.where(ok, w, 0), np.where(ok, w, 0))):
            t += y.reshape(180, 2, 360, 2).sum((1, 3))

    for f in files:
        d = netCDF4.Dataset(f)
        assert d["lat"][0] < 0 and d["lon"][0] < -179
        g = lambda n: np.roll(np.ma.filled(d[n][0].astype(float), np.nan), 360, 1)  # noqa: E731,B023  lon from 0
        one = np.ones((360, 720))
        day, liq = g("cfc_day"), g("cph_day")
        add("cfc_day", day, one)
        add("cfc", g("cfc"), one)
        for n in ("cot", "cer"):
            add(n, g(n), day)
        add("ln_cot_log", np.log(g("cot_log")), day)
        for n, w in (("liq", day * liq), ("ice", day * (1 - liq))):
            add(f"cer_{n}", g(f"cer_{n}"), w)
            add(f"cot_{n}", g(f"cot_{n}"), w)
            add(f"{'l' if n == 'liq' else 'i'}wp", g("lwp" if n == "liq" else "iwp"), w)
    np.savez(OUT / "cci.npz", **{k: s[0] / np.where(s[1] > 0, s[1], np.nan) for k, s in acc.items()}, **{"w_" + k: s[1] for k, s in acc.items()})
    print({k: round(float(np.nanmean(s[0] / np.where(s[1] > 0, s[1], np.nan))), 3) for k, s in acc.items()})


def cover(c, how):
    """Total cover of layers [lev, col], top first."""
    if how == "maximum":
        return c.max(0)
    if how == "random":
        return 1 - np.prod(1 - c, 0)
    prev = np.vstack([np.zeros((1, c.shape[1])), c[:-1]])
    with np.errstate(divide="ignore", invalid="ignore"):
        f = np.where(prev < 1 - 1e-12, (1 - np.maximum(prev, c)) / (1 - prev), 0.0)
    return np.clip(1 - np.prod(f, 0), 0, 1)


def model():
    """Snapshots: liquid and ice, unevenness between columns and times, overlap, thin cloud; monthly fluxes and cover."""
    _, ar = areas()
    out = {}
    for run, path in RUNS.items():
        meta = json.loads((path / "meta.json").read_text())
        jy, jx = cw.nearest(meta)
        cell = (jy[:, None] * 128 + jx[None, :]).ravel()
        w = {k: np.bincount(cell, (m * cw.W1).ravel(), 64 * 128) for k, m in ar.items()}
        mon = {n: np.load(path / f"climatology/monthly_{n}.npy").astype(float).reshape(12, -1) for n in ("asr", "asr_cs", "rsdt", "clt")}
        days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) / 365.25
        # the fluxes are sampled every 6 h, at four fixed local hours per longitude: sunlight along a latitude row is uneven.
        # Beside the plan's ratio of means: each cell's reflected share times the row-mean sunlight (as tools/energy_diag.py)
        sun_z = np.repeat(mon["rsdt"].reshape(12, 64, 128).mean(2), 128, 1)
        lit = np.where(mon["rsdt"] > 1, mon["rsdt"], np.inf)
        eb, ab = (mon["asr_cs"] - mon["asr"]) / lit, (mon["rsdt"] - mon["asr_cs"]) / lit
        clwvi = 1e3 * np.load(path / "climatology/mean_clwvi.npy").astype(float).ravel()
        t0, dt = cw.seconds(meta["config"]["climatology"]["start"]), cw.seconds(meta["config"]["dt"])
        steps = [n for n in sorted(int(f.stem.split("_")[1]) for f in (path / "fields").glob("cl_[0-9]*.npy")) if n * dt >= t0 - 1 and abs((n * dt + 1) % meta["output_interval_s"]) < 2]  # the regular ones, as in E4n
        acc = {k: np.zeros(14) for k in ar}
        for n in steps:
            c, p, t = (np.load(path / f"fields/{v}_{n:06d}.npy").astype(float).reshape(-1, 64 * 128) for v in ("cl", "cldwp", "t"))
            q, f = 1e3 * c * p, np.clip((273.15 - t) / 20, 0, 1)
            liq, ice = (q * (1 - f)).sum(0), (q * f).sum(0)
            tau = kl(10.0) * liq + ki(30.0) * ice
            cv = {h: cover(c, h) for h in ("maximum", "max-random", "random")}
            m = min(int(((n * dt / 86400) % 365.25) / 365.25 * 12), 11)
            sun = mon["rsdt"][m]
            al = 1 - mon["asr_cs"][m] / np.maximum(sun, 1e-9)
            al = np.where(sun > 1, np.clip(al, 0, 0.95), 0.1)
            e = {}
            for h, x in cv.items():
                with np.errstate(divide="ignore", invalid="ignore"):
                    e[h] = np.where(x > 1e-6, x * ruler(tau / np.maximum(x, 1e-6), al), 0.0)
            thick = np.where(tau / np.maximum(cv["max-random"], 1e-6) > 0.3, cv["max-random"], 0.0)
            c1 = cv["max-random"]
            v = np.array([liq, ice, cv["max-random"], thick, sun * e["max-random"], sun * e["maximum"], sun * e["random"], sun, cv["maximum"], cv["random"], tau, al * sun, np.where(thick > 0, c1 * np.log(np.maximum(tau, 1e-9) / np.maximum(c1, 1e-6)), 0.0), np.where(tau <= 0, c1, 0.0)])
            for k in ar:
                acc[k] += v @ w[k] / w[k].sum() / len(steps)
        out[run] = {}
        for k in ar:
            g = lambda x: float(x @ w[k] / w[k].sum())  # noqa: E731,B023
            y = lambda n: g(days @ mon[n])  # noqa: E731,B023
            a = acc[k]
            tot = g(clwvi)
            out[run]["|".join(k)] = dict(
                S=y("rsdt"), cre=y("asr") - y("asr_cs"), a=1 - y("asr_cs") / y("rsdt"), C=y("clt"),
                L=tot * a[0] / (a[0] + a[1]), I=tot * a[1] / (a[0] + a[1]), snapshots=len(steps),
                C_snap=a[2], C_thick=a[3], E_snap=a[4] / a[7], E_max=a[5] / a[7], E_ran=a[6] / a[7], C_max=a[8], C_ran=a[9], tau_grid=a[10], a_snap=a[11] / a[7], tau_log=math.exp(a[12] / a[3]), C_empty=a[13],
                cre_true=-g(days @ (sun_z * eb)), a_true=g(days @ (sun_z * ab)) / g(days @ sun_z), S_true=g(days @ sun_z))
        print(run, len(steps), "snapshots")
    (OUT / "model.json").write_text(json.dumps(out, indent=1))


def observed():
    """Per area: E, a, S from CERES, C and the other covers, water, ice, radii."""
    import netCDF4

    table, ar = areas()
    warnings.filterwarnings("ignore", message=".*cannot be safely cast|Mean of empty", category=Warning)
    d = netCDF4.Dataset(RAW / "ceres_ebaf/CERES_EBAF_Ed4.1_2001-2020.nc")
    assert d["lat"][0] < 0 and 0 <= d["lon"][0] < 1
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) / 365.25
    y = lambda n: np.tensordot(days, np.ma.filled(d[n][:].astype(float), np.nan), 1)  # noqa: E731
    sun, cre, clr, cf = y("solar_mon"), y("toa_cre_sw_mon"), y("toa_sw_clr_t_mon"), y("cldarea_total_daynight_mon") / 100
    lt = np.log(np.ma.filled(d["cldtau_total_day_mon"][:].astype(float), np.nan))
    lt = np.nanmean(np.where(np.isfinite(lt), lt, np.nan), 0)
    z = dict(np.load(OUT / "cci.npz"))
    g = netCDF4.Dataset(RAW / "goccp/MapLowMidHigh330m_200606-201803_avg_CFMIP2_sat_3.1.2.nc")
    glon, glat = (np.ma.filled(g[n][:].astype(float), np.nan) for n in ("longitude", "latitude"))
    x = np.nanmean(np.ma.filled(g["cltcalipso"][:].astype(float), np.nan), 0)
    iy = np.abs(cw.LAT1[:, None] - glat[None]).argmin(1)
    ix = np.abs((np.arange(0.5, 360)[:, None] - glon[None] + 180) % 360 - 180).argmin(1)
    goccp = x[iy][:, ix]
    c = np.load(E4N / "ccic_gridsat_2007_2008.npz")
    out = {}
    for k, m in ar.items():
        t, lim = table["|".join(k).replace("|", " | ")], table["limits"][k[0]]
        s = mean(sun, m)
        r = dict(S=s, cre=mean(cre, m), a=mean(clr, m) / s, C=mean(cf, m), C_cci=mean(z["cfc_day"], m), C_goccp=mean(goccp, m),
                 A=t["mw"], B=t["cci"], M=lim["centre"] if k[1] == "clear" else math.sqrt(t["mw"] * t["cci"]), F=lim["factor"], I_cci=t["cci_ice"], I_ccic=ccic(c, m),
                 r_l=mean(z["cer_liq"], m, z["w_cer_liq"]), r_i=mean(z["cer_ice"], m, z["w_cer_ice"]),
                 k_l_cci=mean(z["cot_liq"], m, z["w_cot_liq"]) / mean(z["lwp"], m, z["w_lwp"]), k_i_cci=mean(z["cot_ice"], m, z["w_cot_ice"]) / mean(z["iwp"], m, z["w_iwp"]),
                 tau_cci=mean(z["cot"], m, z["w_cot"]), tau_cci_log=math.exp(mean(z["ln_cot_log"], m, z["w_ln_cot_log"])), tau_ceres=math.exp(mean(lt, m)))
        out["|".join(k)] = r
    return out


def ccic(c, m):
    """Ice of CCIC [g m-2] on the mask, gridded as in cloud_water_obs.py."""
    s, n = c["sum"].reshape(140, 2, 360).sum(1), c["n"].reshape(140, 2, 360).sum(1)
    x = np.full((180, 360), np.nan)
    x[20:160] = np.where(n > 0, 1e3 * s / np.maximum(n, 1), np.nan)
    return mean(x, m)


def word(s, e):
    lo, hi = s - e, s + e
    if lo >= 0.5:
        return "MAIN"
    if lo >= 0.15:
        return "a part" if hi <= 0.5 else "at least a part"
    return "not" if hi <= 0.15 else "undecided"


def read(corrected=False):
    """Section 3-6 of the plan. corrected: E and a of the model free of the 6-hourly sampling (added in review)."""
    mod, obs = json.loads((OUT / "model.json").read_text()), observed()
    e4n = {(r["region"], r["area"]): r["value"] for r in json.loads((E4N / "reading/e4n_2026-12-24.json").read_text())["runs"]["today"]["rows"]}
    lines, res, tag = [], {"observed": obs}, "_corrected" if corrected else ""

    def say(x=""):
        lines.append(x)
        print(x)

    def fac(o, **ch):
        """Observed factors with some inputs changed."""
        o = {**o, "r_l": o["r_l"], **ch}
        k1, k2 = kl(o["r_l"]), o.get("ki", ki(o["r_i"]))
        return with_h(-o["cre"] / o["S"], o["a"], o["C"], o["M"], math.sqrt(o["I_cci"] * o["I_ccic"]), k1, k2)

    for run in RUNS:
        res[run] = {}
        say(f"\n######## {run}")
        for k in obs:
            o, x = obs[k], mod[run][k]
            if corrected:
                x = {**x, "cre": x["cre_true"], "a": x["a_true"], "S": x["S_true"]}
            if run == "today":
                want = e4n[tuple(k.split("|"))]
                assert abs(x["L"] / want - 1) < 2e-3, (k, x["L"], want)  # the water of the E4n reading
            m = with_h(-x["cre"] / x["S"], x["a"], x["C"], x["L"], x["I"], kl(10.0), ki(30.0))
            f0 = fac(o)
            d0 = shapley(m, f0)
            tot = math.log(effect(m) / effect(f0))
            assert abs(sum(d0) - tot) < 1e-9
            groups = {"E, cloud effect": [dict(cre=o["cre"] - 5.9), dict(cre=min(o["cre"] + 5.9, -1))], "cover": [dict(C=o["C_cci"]), dict(C=o["C_goccp"])],
                      "liquid": [dict(M=o["M"] * o["F"]), dict(M=o["M"] / o["F"])], "ice": [dict(I_cci=o["I_ccic"]), dict(I_ccic=o["I_cci"])],
                      "r liquid": [dict(r_l=o["r_l"] * 0.75), dict(r_l=o["r_l"] * 1.25)],
                      "r ice": [dict(ki=o["k_i_cci"]), dict(r_i=o["r_i"] * 0.75), dict(r_i=o["r_i"] * 1.25)]}

            def shares(d, t):
                g = -(d[2] + d[3])
                return np.array([d[1], d[4], d[5], d[6], d[0], -t, d[1] + d[6]]) / g

            lab = ["cover", "k liquid (size)", "k ice (size)", "H, the rest", "clear-sky reflection", "region too dim", "cover + H"]
            gap = -(d0[2] + d0[3])
            say(f"\n{k}: E model {effect(m):.4f}, observed {effect(f0):.4f}, ln ratio {tot:+.3f} (effect {x['cre']:.1f} / {o['cre']:.1f} W/m2, sun {x['S']:.0f} / {o['S']:.0f})")
            say("            " + "".join(f"{n:>9}" for n in NAMES) + "   tau*  reflection per cover")
            for t, v in (("model", m), ("observed", f0)):
                tau = v[6] * (v[4] * v[2] + v[5] * v[3]) / v[1]
                say(f"  {t:9s} " + "".join(f"{y:9.3f}" for y in v) + f"  {tau:5.2f}  {effect(v) / v[1]:.3f}")
            say("  part D    " + "".join(f"{y:+9.3f}" for y in d0) + f"   gap of the water {gap:.3f}")
            r = res[run][k] = dict(model=m, observed=f0, parts=d0, ln_ratio=tot, gap=gap)
            if gap >= 0.10:
                s0, var = shares(d0, tot), []
                rows = {}
                for n, g in groups.items():
                    y = []
                    for ch in g:
                        f1 = fac(o, **ch)
                        d1 = shapley(m, f1)
                        g1 = -(d1[2] + d1[3])
                        y.append(shares(d1, math.log(effect(m) / effect(f1))) - s0 if g1 > 0.02 else np.full(7, np.inf))
                    y = np.abs(np.array(y)).max(0)
                    rows[n] = y
                    var.append(y**2)
                err = np.sqrt(np.sum(var, 0))
                r["shares"] = {n: dict(share=float(a), error=float(b), word=word(a, b), by={g: float(v[i]) for g, v in rows.items()}) for i, (n, a, b) in enumerate(zip(lab, s0, err))}
                for i, (n, a, b) in enumerate(zip(lab, s0, err)):
                    big = max(rows, key=lambda g: rows[g][i])  # noqa: B023
                    say(f"  share {n:21s} {a:+6.2f} +- {b:5.2f}  {word(a, b):16s} largest error from {big} ({rows[big][i]:.2f})")
            else:
                say("  the gap is below 0.10: no shares")
            say(f"  beside: cover with tau > 0.3 only {x['C_thick']:.3f} (all {x['C_snap']:.3f}); maximum / random overlap {x['C_max']:.3f} / {x['C_ran']:.3f}, ruler E {x['E_max']:.4f} / {x['E_snap']:.4f} (max-random) / {x['E_ran']:.4f}")
            hb = invert(x["E_snap"] / x["C_snap"], x["a_snap"]) / (x["tau_grid"] / x["C_snap"])
            say(f"  beside: H between columns and times, model {hb:.2f}; observed exp(mean ln tau)/mean tau {o['tau_cci_log']/o['tau_cci']:.2f} (Cloud_cci), CERES log tau {o['tau_ceres']:.2f}, Cloud_cci tau {o['tau_cci']:.1f}, log {o['tau_cci_log']:.1f}")
            say(f"  beside: observed cover CERES {o['C']:.3f}, Cloud_cci day {o['C_cci']:.3f}, GOCCP {o['C_goccp']:.3f}; radii {o['r_l']:.1f} / {o['r_i']:.1f} um; Cloud_cci tau per water {o['k_l_cci']:.4f} / {o['k_i_cci']:.4f}; ice {o['I_cci']:.1f} / {o['I_ccic']:.1f}")
            r["H_between"] = hb
    say("\nOver all, scored sea, today's clouds:")
    keys = [k for k in obs if k.endswith("clear")]
    res["over_all"] = {}
    for n in ("cover", "k liquid (size)", "k ice (size)", "H, the rest", "clear-sky reflection", "region too dim", "cover + H"):
        w = [res["today"][k].get("shares", {}).get(n, {}).get("word", "no shares") for k in keys]
        yes, no = sum(x in ("MAIN", "a part", "at least a part") for x in w), w.count("not")
        v = "MAIN" if w.count("MAIN") >= 3 and not no else "at least a part" if yes >= 3 and not no else "not" if no >= 3 and not yes else "undecided"
        res["over_all"][n] = v
        say(f"  {n:22s} {v:16s} " + ", ".join(w))
    (OUT / f"reading{tag}.txt").write_text("\n".join(lines) + "\n")
    (OUT / f"reading{tag}.json").write_text(json.dumps(res, indent=1))


def after():
    """Added after the reading, no weight in the verdict: Cloud_cci alone as the yardstick (its own cover, water and
    optical depth, which belong together), and the optical depth inside cloud side by side."""
    mod, obs, lines = json.loads((OUT / "model.json").read_text()), json.loads((OUT / "reading.json").read_text())["observed"], []
    res = {}
    for k, o in obs.items():
        t = [f"{k}"]
        for run in RUNS:
            x = mod[run][k]
            m = with_h(-x["cre"] / x["S"], x["a"], x["C"], x["L"], x["I"], kl(10.0), ki(30.0))
            f = with_h(-o["cre"] / o["S"], o["a"], o["C_cci"], o["B"], o["I_cci"], o["k_l_cci"], o["k_i_cci"])
            d = shapley(m, f)
            gap = -(d[2] + d[3])
            tau = (m[4] * m[2] + m[5] * m[3]) / m[1]
            res[f"{run}|{k}"] = dict(parts=d, gap=gap, tau=tau, tau_log=x["tau_log"], model=m, observed=f)
            t.append(f"  {run:6s} liquid / Cloud_cci {m[2] / f[2]:.2f}; tau in cloud {tau:5.1f}, log mean {x['tau_log']:5.1f} (cloud with tau > 0.3; cover {m[1]:.2f}, of it without water {x['C_empty'] / x['C_snap']:.2f}); parts " + " ".join(f"{n} {y:+.2f}" for n, y in zip(NAMES, d)) + f"; gap {gap:.2f}; H {m[6]:.2f} / {f[6]:.2f}")
        t.append(f"  observed tau in cloud {o['tau_cci']:5.1f}, log mean {o['tau_cci_log']:5.1f} (Cloud_cci), {o['tau_ceres']:5.1f} (CERES)")
        lines += t
    print("\n".join(lines))
    (OUT / "after.txt").write_text("\n".join(lines) + "\n")
    (OUT / "after.json").write_text(json.dumps(res, indent=1))


def figure():
    """Shares of the gap by factor; cloud effect; optical depth inside cloud. Scored sea."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    res, mod = (json.loads((OUT / f"{n}.json").read_text()) for n in ("reading", "model"))
    blue, orange, aqua, ink, grey = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": grey, "text.color": ink, "axes.labelcolor": ink, "xtick.color": grey, "ytick.color": ink,
                         "axes.spines.top": False, "axes.spines.right": False})
    keys = [k for k in res["observed"] if k.endswith("clear")]
    short = ["40-60N", "15-40N", "15S-15N", "15-40S", "40-60S"]
    f, ax = plt.subplots(1, 3, figsize=(14, 5.4), gridspec_kw=dict(width_ratios=[1.5, 1, 1], left=0.12, right=0.985, bottom=0.14, top=0.80, wspace=0.3))
    lab = [("cover", "cloud cover"), ("k liquid (size)", "droplet size"), ("k ice (size)", "ice crystal size"), ("clear-sky reflection", "clear-sky reflection"),
           ("region too dim", "not filled:\nregion is too dim"), ("H, the rest", "the rest (H),\nnot understood")]
    marks = "os^Dv"
    ax[0].axvspan(0.5, 2, color="#f1f1f1", lw=0)
    for x in (0, 0.15, 0.5):
        ax[0].axvline(x, color=grey, lw=0.8, ls="-" if x == 0 else ":")
    for i, k in enumerate(keys):
        for j, (n, _) in enumerate(lab):
            r = res["today"][k]["shares"][n]
            ax[0].errorbar(r["share"], len(lab) - 1 - j + 0.28 - 0.14 * i, xerr=r["error"], fmt=marks[i], color=blue, ms=6, elinewidth=1, label=short[i] if j == 0 else None)
    ax[0].set(xlim=(-0.8, 1.8), xlabel="share of the water gap that it fills")
    ax[0].set_yticks(range(len(lab)), [b for _, b in lab][::-1])
    ax[0].legend(frameon=False, ncol=5, loc="lower left", bbox_to_anchor=(-0.05, 1.0), columnspacing=0.9, handletextpad=0.2)
    y = np.arange(5)[::-1]
    o = res["observed"]
    for a, val, title in ((ax[1], (lambda r, k: -mod[r][k]["cre_true"], [("CERES", lambda k: -o[k]["cre"])]), "reflected by clouds [W/m2]"),
                          (ax[2], (lambda r, k: mod[r][k]["tau_log"], [("Cloud_cci", lambda k: o[k]["tau_cci_log"]), ("CERES", lambda k: o[k]["tau_ceres"])]), "optical depth inside cloud (log mean;\nmodel: cloud thicker than 0.3)")):
        for (n, g), m in zip(val[1][::-1], ("D", "s")):
            a.plot([g(k) for k in keys], y, m, color=ink, mfc="white" if m == "s" else ink, ms=8, ls="", label=f"observed, {n}")
        a.plot([val[0]("today", k) for k in keys], y, "o", color=blue, ms=8, label="today's clouds")
        a.plot([val[0]("#65", k) for k in keys], y, "^", color=orange, ms=8, label="#65")
        a.set_yticks(y, short)
        a.set(xlabel=title, xlim=(0, None), ylim=(-0.5, 4.5))
        a.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(-0.05, 1.0), columnspacing=0.9, handletextpad=0.2)
    f.text(0.015, 0.95, "Today's clouds over the sea with little rain: what makes up for the missing water?", fontsize=12)
    f.savefig(ROOT / "docs/figures/cloud_brightness.png", dpi=110)


def main():
    a = sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    if a[0] == "cci":
        cci(a[1])
    else:
        {"model": model, "read": read, "corrected": lambda: read(True), "after": after, "figure": figure}[a[0]]()


if __name__ == "__main__":
    main()
