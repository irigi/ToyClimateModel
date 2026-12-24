#!/usr/bin/env python3
"""Columns of docs/plans/radiation-interval.md (sections 4.3, 7.2-7.7): write the cases, read them.

    tools/radiation_every_columns.py write DIR
    RADINT_DIR=DIR RAYON_NUM_THREADS=3 cargo test --release -p toyclim-core --lib -- \\
        --ignored columns_of_the_plan
    tools/radiation_every_columns.py read DIR

Limits and reading rules are those of the plan; nothing here is adjustable.
"""
import pathlib
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPIN_YEAR = 365.25 * 86400.0
# run kinds: name, steps in one reference step, keys (dt = the reference step)
KINDS = {
    "ref": (1, lambda dt: "every = 1"),
    "half": (2, lambda dt: "every = 1"),
    "n4": (1, lambda dt: "every = 4\nmax_sun_angle = 15.0"),
    "n2": (1, lambda dt: "every = 4\nmax_sun_angle = 7.5"),
    "old4": (1, lambda dt: f'interval = "{4 * dt}s"'),
    "old2": (1, lambda dt: f'interval = "{2 * dt}s"'),
}
# without a turning sun the angle does nothing
STILL = dict(KINDS, n2=(1, lambda dt: "every = 2"))
MU = [0.02, 0.05, 0.1, 0.3]


def block(text, name, body):
    """Replace the block [name] of a case, or append it."""
    out, skip, done = [], False, False
    for line in text.splitlines():
        if line.startswith("["):
            skip = line.strip() == f"[{name}]"
            if skip:
                out += [f"[{name}]", body, ""]
                done = True
                continue
        if not skip:
            out.append(line)
    if not done:
        out += ["", f"[{name}]", body, ""]
    return "\n".join(out) + "\n"


def sub(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def write(d):
    d.mkdir(parents=True, exist_ok=True)
    land = (ROOT / "cases/scm/dry_land_diurnal.toml").read_text()
    rce = (ROOT / "cases/bench/p3_rce/rce_400.toml").read_text()
    deck_clouds = 'scheme = "diagnostic"'

    def put(name, text, dt, days, kinds=KINDS, extra="", deck=None):
        for kind, (halves, keys) in kinds.items():
            t = sub(text, 'dt = "30min"', f'dt = "{dt / halves}s"')
            old = next(x for x in t.splitlines() if x.startswith("length"))
            t = sub(t, old, f'length = "{days * 86400.0}s"')
            rad = f'scheme = "semigray"\nheating_below_sigma = 0.8\n{extra}{keys(dt)}'
            t = block(t, "radiation", rad)
            tomllib.loads(t)
            (d / f"{name}_{kind}.toml").write_text(t)
            if deck is not None:
                s = "".join(c * halves for c in deck)
                (d / f"{name}_{kind}.deck").write_text(s)

    def spin(text, day):
        rate = 2 * np.pi / day + 2 * np.pi / SPIN_YEAR
        return sub(text, 'preset = "earth"', f'preset = "earth"\nrotation_rate = {rate!r}')

    def still(text, mu):
        return sub(text, 'wind_mode = "geostrophic"',
                   f'wind_mode = "geostrophic"\ninsolation = {1361.0 * mu}\ncos_zenith = {mu}')

    put("c1", land, 900.0, 30)
    put("c3a", spin(land, 21600.0), 225.0, 30)
    put("c3b", spin(land, 10800.0), 112.5, 30)
    # with water in the case: without a condensable there is no latent heat and snow never melts
    snow = sub(land, "beta = 0.0", "beta = 0.0\nsnow = 20.0")
    snow = block(block(snow, "convection", 'scheme = "sbm"'), "moisture", 'condensable = "water"')
    put("c7", snow, 900.0, 10)
    wet = sub(land, "beta = 0.0", "beta = 0.5")
    wet = block(wet, "convection", 'scheme = "sbm"')
    wet = block(wet, "moisture", 'condensable = "water"')
    wet = block(wet, "clouds", deck_clouds)
    for i in range(8):
        put(f"c2_{i}", sub(wet, "t_air = 300.0", f"t_air = {300 + 0.01 * i:.2f}"), 900.0, 30)
        sea = sub(rce, "t_air = 290.0", f"t_air = {290 + 0.01 * i:.2f}")
        sea = block(sea, "clouds", deck_clouds)
        put(f"c6_{i}", sea, 900.0, 100, STILL, "ozone_tau = 0.02425\nozone_p = 6429.6\n")
    thin = sub(land, "composition = { N2 = 0.7808, O2 = 0.2095, Ar = 0.0093, CO2 = 0.0004 }",
               "composition = { N2 = 0.9996, CO2 = 0.0004 }")
    thin = sub(thin, "gas_constant = 287.04", "gas_constant = 296.8")
    thin = sub(thin, "cp = 1004.64", "cp = 1039.0")
    for bar in (1, 0.1):
        for mu in MU:
            t = sub(thin, "surface_pressure = 100000.0", f"surface_pressure = {bar * 1e5}")
            put(f"c4_{bar}_{mu}", still(t, mu), 900.0, 30, STILL)
    dry_air = block(land, "moisture", 'condensable = "water"')
    dry_air = block(dry_air, "clouds", deck_clouds)
    n = 30 * 96
    for mu in (0.0, 0.1):
        case = still(dry_air, mu)
        for period in (12, 24, 48):
            for phase in range(4):
                deck = "".join("1" if (j + phase) % period < period // 2 else "0" for j in range(n))
                put(f"c5_{mu}_p{period}_{phase}", case, 900.0, 30, STILL, deck=deck)
        for life in (4, 12):
            for seed in range(8):
                g = np.random.default_rng([life, seed])
                on = np.cumsum(g.random(n) < 1.0 / life) % 2
                deck = "".join(str(x) for x in on)
                put(f"c5_{mu}_r{life}_{seed}", case, 900.0, 30, STILL, deck=deck)
    print(len(list(d.glob("*.toml"))), "cases")


class Run:
    def __init__(self, d, name, kind):
        lines = (d / f"{name}_{kind}.names").read_text().splitlines()
        self.names = lines[0].split()
        e, w, snow = lines[1].split()
        self.energy, self.water, self.snow = float(e), float(w), float(snow)
        x = np.fromfile(d / f"{name}_{kind}.f64", "<f8").reshape(-1, len(self.names))
        self.first = x
        if kind == "half":
            # diagnostics at the same starting times, the state at the same end times
            cut = self.names.index("ts")
            x = np.hstack([x[0::2, :cut], x[1::2, cut:]])
        self.x = x

    def __getitem__(self, n):
        if n == "sw":
            return 0.7 * self["rsds"]
        if n == "lw":
            return self["rlds"] - self["rlus"]
        if n == "rain":
            return self["precip_conv"] + self["precip_ls"]
        return self.x[:, self.names.index(n)]

    @property
    def layers(self):
        return self.x[:, self.names.index("ts") + 1:]


ORDER = {"FAIL": 0, "undecided": 1, "no judgement": 2, "pass": 3}


def verdict(d, e, limit):
    d, e = np.atleast_1d(np.abs(d)), np.atleast_1d(e)
    v = np.where(d + 2 * e <= limit, "pass", np.where(d - 2 * e > limit, "FAIL", "undecided"))
    v = np.where((2 * e > limit) & (v != "FAIL"), "no judgement", v)
    worst = min(range(len(v)), key=lambda i: (ORDER[v[i]], -(d[i] + 2 * e[i])))
    return v[worst], worst, float(d[worst]), float(e[worst])


def judge(label, get, sets, kind, limit, unit=""):
    """`sets`: list of {kind: Run} (several starts or seeds); `get`: Run -> number or array."""
    v = {k: np.array([np.atleast_1d(get(s[k])) for s in sets]) for k in ("ref", "half", kind)}
    d = v[kind] - v["ref"]
    e = np.abs(v["ref"].mean(0) - v["half"].mean(0)) / 2
    if len(sets) > 1:
        e = np.maximum(e, d.std(0, ddof=1) / len(sets) ** 0.5)
    r, i, _, ei = verdict(d.mean(0), e, limit)
    part = f" part {i}" if d.shape[1] > 1 else ""
    print(f"  {kind:5s} {label:34s} d {d.mean(0)[i]:+9.4f}  e {ei:8.4f}  limit {limit:g} {unit:6s} {r}{part}")
    return r


def daily(spd, days):
    def cut(x):
        return x[-spd * days:].reshape(days, spd)
    return cut


def power(x, n):
    """Variance of `x` in the bands within 10 % of one cycle in n and in 2 n steps."""
    j = np.arange(len(x))
    x = x - np.polyval(np.polyfit(j, x, 1), j)
    w = np.hanning(len(x))
    p = np.abs(np.fft.rfft(x * w)) ** 2 * 2 / (len(x) * (w**2).sum())
    f = np.fft.rfftfreq(len(x))
    return [p[np.abs(f * m - 1) <= 0.1].sum() for m in (n, 2 * n)]


def logs(label, get, sets, kind, limit, floor=None, one_sided=False):
    """A row on logarithms; `get`: Run -> array of positive numbers; `floor`: the amplitude
    (root) below which, in both runs, nothing is there to compare."""
    v = {k: np.array([np.atleast_1d(get(s[k])) for s in sets]) for k in ("ref", "half", kind)}
    out = []
    for i in range(v["ref"].shape[1]):
        a = {k: x[:, i] for k, x in v.items()}
        if floor is not None and max(a["ref"].mean(), a[kind].mean()) ** 0.5 < floor:
            print(f"  {kind:5s} {label:34s} part {i}: amplitudes {a['ref'].mean()**.5:.2e} and "
                  f"{a[kind].mean()**.5:.2e} below {floor:.2e}: pass")
            out.append("pass")
            continue
        d = np.log(a[kind] / a["ref"])
        e = max(d.std(ddof=1) / len(d) ** 0.5, abs(np.log(a["ref"] / a["half"]).mean()) / 2)
        m = d.mean()
        r = verdict(max(m, 0.0) if one_sided else m, e, np.log(limit))[0]
        print(f"  {kind:5s} {label:34s} part {i}: ratio {np.exp(m):6.3f}  x/÷ {np.exp(2 * e):6.3f}  limit {limit} {r}")
        out.append(r)
    return min(out, key=ORDER.get)


def read(d):
    def load(name):
        return {k: Run(d, name, k) for k in KINDS}

    result = {"n4": [], "n2": []}
    judged = ("n4", "n2", "old4", "old2")

    def row(kind, r):
        if kind in result:
            result[kind].append(r)

    def energy(name, sets):
        for k in ("ref", *judged):
            e = max(s[k].energy for s in sets)
            w = max(s[k].water for s in sets)
            r = "pass" if e <= 1e-6 else "FAIL"
            print(f"  {k:5s} largest residual {e:.2e} W/m2, water {w:.2e} kg/m2/s  {r}")
            row(k, r)

    for name, days, sets in [
        ("C1 dry land, 24 h", 10, [load("c1")]),
        ("C2 damp land with clouds, 24 h", 10, [load(f"c2_{i}") for i in range(8)]),
        ("C3a 6 h day", 40, [load("c3a")]),
        ("C3b 3 h day", 80, [load("c3b")]),
    ]:
        print(name)
        energy(name, sets)
        cut = daily(96, days)
        for k in judged:
            def ext(r):
                x = [cut(r["ts"]), cut(r.layers[:, -1])]
                return np.array([f(1).mean() for y in x for f in (y.max, y.min)])
            row(k, judge("daily max, min (ground; air)", ext, sets, k, 0.5, "K"))
            for q, what in (("lw", "net longwave, hours"), ("sw", "net sunlight, hours")):
                row(k, judge(what, lambda r: cut(r[q]).mean(0).reshape(24, 4).mean(1), sets, k, 10.0, "W/m2"))
            row(k, judge("net sunlight, mean", lambda r: cut(r["sw"]).mean(), sets, k, 1.5, "W/m2"))
            row(k, judge("layer temperature", lambda r: r.layers[-96 * days:].mean(0), sets, k, 0.5, "K"))
    groups = [(f"C4 {b} bar, cos z {mu}", 10, [[f"c4_{b}_{mu}"]]) for b in (1, 0.1) for mu in MU]
    for mu in (0.0, 0.1):
        for p in (12, 24, 48):
            groups.append((f"C5 cos z {mu}, deck period {p}", 20, [[f"c5_{mu}_p{p}_{i}"] for i in range(4)]))
        for life in (4, 12):
            groups.append((f"C5 cos z {mu}, random deck, life {life}", 20, [[f"c5_{mu}_r{life}_{i}" for i in range(8)]]))
    for name, days, alternatives in groups:
        print(name)
        for names in alternatives:
            sets = [load(n) for n in names]
            energy(name, sets)
            for k in judged:
                row(k, judge("ground temperature", lambda r: r["ts"][-96 * days:].mean(), sets, k, 0.5, "K"))
                row(k, judge("net longwave at the ground", lambda r: r["lw"][-96 * days:].mean(), sets, k, 1.0, "W/m2"))
                if name.startswith("C4"):
                    row(k, judge("layer temperature", lambda r: r.layers[-96 * days:].mean(0), sets, k, 0.5, "K"))
    print("C6 radiative-convective column over sea")
    sets = [load(f"c6_{i}") for i in range(8)]
    energy("c6", sets)
    half = 50 * 96
    mean_rain = np.mean([s["ref"]["rain"][-half:].mean() for s in sets])
    print(f"  mean rain {mean_rain * 86400:.2f} mm/day, cloud cover {np.mean([s['ref']['clt'][-half:].mean() for s in sets]):.3f}")

    def three(x):
        return x.reshape(-1, 12).mean(1).var()

    for k in judged:
        n = 4 if k in ("n4", "old4") else 2
        row(k, logs("variance of 3-hourly rain", lambda r: three(r["rain"][-half:]), sets, k, 1.25**2, 0.01 * mean_rain))
        row(k, logs("its growth, last/first 50 days", lambda r: three(r["rain"][-half:]) / three(r["rain"][:half]), sets, k, 1.25**2))
        for q, floor in (("rain", 0.01 * mean_rain), ("clt", 0.001), ("rad_low", 0.01)):
            row(k, logs(f"power at the call periods, {q}", lambda r: power(r[q][-half:], n), sets, k, 1.5, floor, True))
    print("C7 melting snow")
    sets = [load("c7")]
    energy("c7", sets)
    print("  snow left", {k: round(sets[0][k].snow, 3) for k in ("ref", *judged)}, "of 20 kg/m2")
    for k, v in result.items():
        print(f"\n{k}: " + ", ".join(f"{v.count(o)} {o}" for o in ORDER))


if __name__ == "__main__":
    {"write": write, "read": read}[sys.argv[1]](pathlib.Path(sys.argv[2]))
