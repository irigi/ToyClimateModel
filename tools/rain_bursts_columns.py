#!/usr/bin/env python3
"""Columns of docs/plans/rain-bursts.md (section 2): write the cases, read them.

    tools/rain_bursts_columns.py write DIR
    BURST_DIR=DIR RAYON_NUM_THREADS=3 cargo test --release -p toyclim-core --lib -- \\
        --ignored columns_of_the_rain_bursts
    tools/rain_bursts_columns.py read DIR

Rules and limits are those of the plan.
"""
import pathlib
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
STARTS = 8
HELD = 'interval = "100000day"\n'
SEA = "mixed_layer_depth = 2.0"
CLOUDS = 'scheme = "diagnostic"'


def fixed(t):
    return {SEA: f"{SEA}\nfixed = true", "t_initial = 290.0": f"t_initial = {t}.0"}


# name: (convection keys, radiation keys, clouds, replacements, schemes left out)
VARIANTS = {
    "base": ("", "", True, {}, ""),
    "A1 trigger off": ("bl_trigger_rh = 0.0", "", True, {}, ""),
    "A1 trigger 0.70": ("bl_trigger_rh = 0.70", "", True, {}, ""),
    "A1 trigger 0.80": ("bl_trigger_rh = 0.80", "", True, {}, ""),
    "A2 P_T condition off": ("deep_requires_pt = false", "", True, {}, ""),
    "A3 tau 1 h": ("tau = 3600.0", "", True, {}, ""),
    "A3 tau 4 h": ("tau = 14400.0", "", True, {}, ""),
    "A3 tau 8 h": ("tau = 28800.0", "", True, {}, ""),
    "B no dry adjustment": ("", "", True, {}, "dry_adjustment"),
    "E no large-scale cond.": ("", "", True, {}, "large_scale_condensation"),
    "R radiation held": ("", HELD, True, {}, ""),
    "C no clouds": ("", "", False, {}, ""),
    "T sea 290 K": ("", "", True, fixed(290), ""),
    "T sea 295 K": ("", "", True, fixed(295), ""),
    "T sea 300 K": ("", "", True, fixed(300), ""),
    "T sea 305 K": ("", "", True, fixed(305), ""),
    "Q cooling of 290 K air": ("", HELD, True, fixed(300), ""),
    "Q cooling of 310 K air": ("", HELD, True, {**fixed(300), "t_air = 290.0": "t_air = 310.0"}, ""),
    "W wind 2.5 m/s": ("", "", True, {"wind = [5.0, 0.0]": "wind = [2.5, 0.0]"}, ""),
    "W wind 10 m/s": ("", "", True, {"wind = [5.0, 0.0]": "wind = [10.0, 0.0]"}, ""),
    # Added after the first reading: without the trigger the column with clouds falls into a cold overcast state.
    "added: no clouds, no trigger": ("bl_trigger_rh = 0.0", "", False, {}, ""),
    "added: no clouds, trig. 0.80": ("bl_trigger_rh = 0.80", "", False, {}, ""),
    "added: no clouds, rh_ref 0.80": ("rh_ref = 0.80", "", False, {}, ""),
    "added: no clouds, rh_ref 0.85": ("rh_ref = 0.85", "", False, {}, ""),
}
STEPS = {"base": [30, 15, 7.5, 3.75, 1.875]}
LIMITS = [("rain mm/day", None, 0.05), ("column water kg/m2", None, 0.02), ("cloud cover", 0.01, None), ("OLR W/m2", 1.0, None)]


def sub(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def key(name):
    return name.replace(" ", "_").replace("/", "")


def write(d):
    d.mkdir(parents=True, exist_ok=True)
    base = (ROOT / "cases/bench/p3_rce/rce_400.toml").read_text()
    base = sub(base, "planetary_albedo = 0.3\n", "")
    base = sub(base, 'length = "2922day"', 'length = "100day"')
    for name, (conv, rad, clouds, repl, skip) in VARIANTS.items():
        t = base
        air = 290.0
        for a, b in repl.items():
            t = sub(t, a, b)
            if a.startswith("t_air"):
                air = float(b.split("=")[1])
        t = sub(t, 'scheme = "sbm"', f'scheme = "sbm"\n{conv}')
        t = sub(t, 'scheme = "semigray"', f'scheme = "semigray"\n{rad}')
        if clouds:
            t += f"\n[clouds]\n{CLOUDS}\n"
        for dt in STEPS.get(name, [15, 7.5]):
            for i in range(STARTS):
                x = sub(t, 'dt = "30min"', f'dt = "{dt}min"')
                x = sub(x, f"t_air = {air}", f"t_air = {air + 0.01 * i:.2f}")
                tomllib.loads(x)
                f = d / f"{key(name)}_{dt}_{i}.toml"
                f.write_text(x)
                if skip:
                    f.with_suffix(".skip").write_text(skip)
    print(len(list(d.glob("*.toml"))), "cases")


class Run:
    def __init__(self, d, name, dt, i):
        f = d / f"{key(name)}_{dt}_{i}.toml"
        a = f.with_suffix(".names").read_text().splitlines()
        self.names = a[0].split()
        self.energy = float(a[1].split()[0])
        self.sigma, self.dp = (np.array(a[j].split(), float) for j in (2, 3))
        self.x = np.fromfile(f.with_suffix(".f32"), "<f4").reshape(-1, len(self.names)).astype(float)
        self.dt = dt
        n = self.names.index("ts") + 1
        l = len(self.sigma)
        self.t, self.q = self.x[:, n:n + l], self.x[:, n + l:n + 2 * l]
        self.conv = 86400 * self["precip_conv"]
        self.ls = 86400 * self["precip_ls"]

    def __getitem__(self, n):
        return self.x[:, self.names.index(n)]

    def means(self, part=slice(None)):
        clt = self["clt"][part].mean() if "clt" in self.names else np.nan
        water = (self.q[part] @ self.dp).mean() / 9.80665
        return np.array([(self.conv + self.ls)[part].mean(), water, clt, self["olr"][part].mean()])


def runs_of(on):
    """Start and length of every run of True; those cut by the ends are left out."""
    e = np.diff(np.r_[0, on.astype(int), 0])
    a, b = np.flatnonzero(e == 1), np.flatnonzero(e == -1)
    ok = (a > 0) & (b < len(on))
    return a[ok], (b - a)[ok]


def events(r):
    on = r.conv > 0
    a, n = runs_of(on)
    total = (r.conv + r.ls).sum()
    if len(a) < 3:
        return dict(on=on.mean(), n=len(a), length=np.nan, steps=np.nan, hours=np.nan, rate=np.nan,
                    single=np.nan, share=r.conv.sum() / total if total else np.nan)
    p = np.diff(a).mean()
    one = a[n == 1]
    return dict(on=on.mean(), n=len(a), length=n.mean(), steps=p, hours=p * r.dt / 60, rate=r.conv[on].mean(),
                single=r.conv[one].sum() / r.conv.sum(), share=r.conv.sum() / total)


def mean_events(rs):
    e = [events(r) for r in rs]
    return {k: np.nanmean([x[k] for x in e]) if np.isfinite([x[k] for x in e]).any() else np.nan for k in e[0]}


def esat(t):
    """IFS mixed-phase saturation pressure [Pa]; for the printed humidities only."""
    w = 611.21 * np.exp(17.502 * (t - 273.16) / (t - 32.19))
    i = 611.21 * np.exp(22.587 * (t - 273.16) / (t + 0.7))
    a = np.clip((t - 250.16) / 23.0, 0, 1) ** 2
    return a * w + (1 - a) * i


def read(d):
    print("## Events (mean over the starts). Spacing of starts in steps and hours; rate while on; share of convective")
    print("## rain in one-step events; share of convective in all rain")
    print(f"{'variant':30s} {'dt':>6s} {'on':>6s} {'length':>7s} {'steps':>7s} {'hours':>7s} {'mm/day':>7s} {'single':>7s} {'conv':>6s} {'rain':>6s}  energy")
    out = {}
    for name in VARIANTS:
        for dt in STEPS.get(name, [15, 7.5]):
            rs = [Run(d, name, dt, i) for i in range(STARTS)]
            e = mean_events(rs)
            m = np.array([r.means() for r in rs])
            out[name, dt] = e, m, rs if name == "base" else None
            print(f"{name:30s} {dt:6g} {e['on']:6.3f} {e['length']:7.2f} {e['steps']:7.2f} {e['hours']:7.2f} {e['rate']:7.1f} "
                  f"{e['single']:7.2f} {e['share']:6.2f} {m[:, 0].mean():6.2f}  {max(r.energy for r in rs):.0e}")
    print("\n## Counted in steps? r = hours at 7.5 min / hours at 15 min")
    for name in VARIANTS:
        a, b = out[name, 15][0], out[name, 7.5][0]
        r = b["hours"] / a["hours"]
        if min(a["on"], b["on"]) >= 0.9:
            v = "no bursts"
        elif not np.isfinite(r):
            v = "no events to read"
        else:
            v = "with the step" if r <= 0.6 else "in seconds" if r >= 0.9 else "partly"
        print(f"{name:30s} r {r:5.2f}  on {a['on']:.3f} / {b['on']:.3f}  {v}")
    print("\n## Mean state against 1.875 min")
    ref = out["base", 1.875]
    for dt in STEPS["base"][:-1]:
        for j, (n, absolute, rel) in enumerate(LIMITS):
            lim = absolute or rel * ref[1][:, j].mean()
            dd = out["base", dt][1][:, j] - ref[1][:, j]
            e = dd.std(ddof=1) / STARTS**0.5
            bl = []
            for k in range(5):
                part = [np.mean([r.means(slice(k * len(r.x) // 5, (k + 1) * len(r.x) // 5))[j] for r in o[2]]) for o in (out["base", dt], ref)]
                bl.append(part[0] - part[1])
            e = max(e, np.std(bl, ddof=1) / 5**0.5)
            m = dd.mean()
            v = "YES" if abs(m) - 2 * e > lim else "no" if abs(m) + 2 * e <= lim else "undecided"
            print(f"{dt:6g} min {n:20s} {out['base', dt][1][:, j].mean():9.3f}  d {m:+8.3f} ± {2 * e:.3f}  limit {lim:.3f}  {v}")
    print("\n## Autocorrelation of all rain, base, by lag in steps")
    for dt in STEPS["base"]:
        r = out["base", dt][2][0]
        x = r.conv + r.ls
        x = x - x.mean()
        c = [(x[:-k] * x[k:]).mean() / x.var() for k in (*range(1, 21), 28, 42)]
        print(f"{dt:6g} min", " ".join(f"{v:5.2f}" for v in c))
    print("\n## Sawtooth, base: range within an event cycle (mean over cycles), and the layer in which it is largest")
    for dt in STEPS["base"]:
        r = out["base", dt][2][0]
        a, _ = runs_of(r.conv > 0)
        cyc = list(zip(a[:-1], a[1:]))
        q = np.mean([np.ptp(r.q[i:j], axis=0) for i, j in cyc], axis=0) / r.q.mean(0)
        t = np.mean([np.ptp(r.t[i:j], axis=0) for i, j in cyc], axis=0)
        rh = r.q * (r.sigma * 1e5) / (0.622 * esat(r.t))
        k = [int(np.argmax(np.where(r.sigma > 0.3, v, 0))) for v in (q, t)]
        print(f"{dt:6g} min  q: {100 * q[k[0]]:.2f} % at σ {r.sigma[k[0]]:.3f};  T: {t[k[1]]:.3f} K at σ {r.sigma[k[1]]:.3f}")
        if dt == 15:
            print("   layer σ      ", " ".join(f"{s:6.3f}" for s in r.sigma[10:]))
            print("   q range %    ", " ".join(f"{100 * v:6.2f}" for v in q[10:]))
            print("   T range K    ", " ".join(f"{v:6.3f}" for v in t[10:]))
        for lab, m in (("BL (σ ≥ 0.9)", r.sigma >= 0.9), ("above (0.77-0.9)", (r.sigma >= 0.77) & (r.sigma < 0.9))):
            v = (rh[:, m] @ r.dp[m]) / r.dp[m].sum()
            n = min(16, int(np.diff(a).min()))
            s = np.mean([v[i - 3:i + n] for i in a if i > 3 and i + n < len(v)], axis=0)
            print(f"   humidity {lab:17s} 3 steps before the event to {n - 1} after:", " ".join(f"{x:.4f}" for x in s))


if __name__ == "__main__":
    {"write": write, "read": read}[sys.argv[1]](pathlib.Path(sys.argv[2]))
