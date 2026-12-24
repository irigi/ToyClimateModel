#!/usr/bin/env python3
"""Columns of docs/plans/time-step-convergence.md (question 285): write the cases, read them.

    tools/time_step_columns.py write {noise|series|cause} DIR
    STEP_DIR=DIR RAYON_NUM_THREADS=3 nice -n 19 cargo test --release -p toyclim-core --lib -- \\
        --ignored columns_of_the_time_step
    tools/time_step_columns.py {noise|series|cause} DIR

All cases may share one folder; a finished case is not run again. Rules and limits are those of the plan.
"""
import pathlib
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
STARTS = 8
BLOCKS = 10
DAYS = 300
SERIES = [15, 7.5, 3.75, 1.875]
CONV, COND = "simplified_betts_miller", "large_scale_condensation"
BL, DRY = "kprofile_boundary_layer", "dry_adjustment"
# change: (step [min], words of the way of stepping)
CAUSE = {
    "15/15": (15, "leap"),
    "7.5/7.5": (7.5, "leap"),
    "physics twice (15/7.5)": (15, "leap twice=all"),
    "convection twice": (15, f"leap twice={CONV}"),
    "condensation twice": (15, f"leap twice={COND}"),
    "boundary layer twice": (15, f"leap twice={BL}"),
    "dry adjustment twice": (15, f"leap twice={DRY}"),
    "cloud from 2 h of rain": (15, "leap cloud_rain=7200"),
    "15 min, filter 0.05": (15, "leap nu=0.05"),
    "7.5 min, filter 0.05": (7.5, "leap nu=0.05"),
}
# quantity: (fixed limit, relative limit, smallest limit)
LIMITS = {
    "olr": (1.0, None, 0), "asr": (1.0, None, 0), "net": (1.0, None, 0), "olr_cs": (1.0, None, 0), "asr_cs": (1.0, None, 0),
    "clt": (0.01, None, 0), "liquid": (None, 0.05, 1e-3), "ice": (None, 0.05, 1e-3), "pw": (None, 0.02, 0),
    "rain": (None, 0.05, 0), "conv share": (0.05, None, 0), "ts": (0.2, None, 0),
    "t level": (0.5, None, 0), "rh level": (0.02, None, 0), "cloud level": (0.02, None, 0),
}


def sub(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def columns():
    s1 = (ROOT / "cases/bench/p3_rce/rce_400.toml").read_text()
    s1 = sub(s1, "planetary_albedo = 0.3\n", "")
    s1 = sub(s1, 'length = "2922day"', f'length = "{DAYS}day"')
    clouds = '\n[clouds]\nscheme = "diagnostic"\n'
    sea = "mixed_layer_depth = 2.0"
    dry = sub(s1, 'kind = "ocean"\n' + sea + "\nalbedo = 0.06", 'kind = "land"\nheat_capacity = 2.0e5\nalbedo = 0.3\nbeta = 0.0')
    dry = sub(sub(dry, 'scheme = "sbm"', 'scheme = "dry"'), '[moisture]\ncondensable = "water"', "")
    h = sub(sub(s1, "insolation = 340.25", "insolation = 600.0"), sea + "\nalbedo = 0.06", "mixed_layer_depth = 1.0\nalbedo = 0.35")
    a, b = h.index("[radiation]"), h.index("[convection]")
    h = h[:a] + ('[radiation]\nscheme = "gray"\ntau_eq = 8.4\ntau_pole = 2.2\nlatitude_dependence = true\nf_linear = 0.2\n'
                 'tau_sw = 0.08\nreflectance = 0.0\n\n[boundary_layer]\nscheme = "kprofile"\nz0_ocean = [5e-3, 1e-5]\n\n') + h[b:]
    h = sub(h, 'condensable = "water"', 'condensable = "water"\nsaturation = "liquid"')
    return {"S1": s1 + clouds, "S2": sub(s1, sea, sea + "\nfixed = true") + clouds, "S3": s1, "D": dry, "H": h}


def case(d, col, text, mode, dt, start):
    name = f"{col}_{mode.replace(' ', '-').replace('=', '')}_{dt:g}_{start:02d}"
    x = sub(text, 'dt = "30min"', f'dt = "{dt}min"')
    x = sub(x, "t_air = 290.0", f"t_air = {290 + 0.01 * start:.2f}")
    tomllib.loads(x)
    f = d / f"{name}.toml"
    for g, t in ((f, x), (f.with_suffix(".way"), mode)):
        assert not g.exists() or g.read_text() == t, f"{g} exists and differs"
        g.write_text(t)


def write(what, d):
    d.mkdir(parents=True, exist_ok=True)
    for col, text in columns().items():
        for i in range(STARTS):
            if what == "noise":
                for mode in ("", "leap"):
                    case(d, col, text, mode, 15, i)
                    case(d, col, text, mode, 15, i + STARTS)
            elif what == "series":
                for dt in SERIES:
                    case(d, col, text, "", dt, i)
                    case(d, col, text, "leap", dt, i)
                case(d, col, text, "", 30, i)
            else:
                for dt, mode in CAUSE.values():
                    if not (col == "D" and any(x in mode for x in (CONV, COND, "cloud_rain"))) and not (
                            col in ("S3", "H") and "cloud_rain" in mode):
                        case(d, col, text, mode, dt, i)
    print(len(list(d.glob("*.toml"))), "cases in the folder")


class Runs:
    """Eight starts of one column, way and step: quantities as [start][block]."""

    def __init__(self, d, col, mode, dt, first=0):
        self.dt, self.q, self.lev, self.closure = dt, {}, {}, 0.0
        rows = []
        for i in range(first, first + STARTS):
            f = d / f"{col}_{mode.replace(' ', '-').replace('=', '')}_{dt:g}_{i:02d}.toml"
            a = f.with_suffix(".names").read_text().splitlines()
            self.names = a[0].split()
            self.closure = max(self.closure, float(a[1].split()[0]))
            self.sigma = np.array(a[2].split(), float)
            rows.append(np.fromfile(f.with_suffix(".f64"), "<f8").reshape(BLOCKS, len(self.names)))
        self.x = np.array(rows)
        self.has = set(self.names)

        def get(n):
            return self.x[:, :, self.names.index(n)] if n in self.has else np.zeros((STARTS, BLOCKS))

        for n in ("olr", "asr", "olr_cs", "asr_cs", "clt", "liquid", "ice", "pw", "ts"):
            if n in self.has:
                self.q[n] = get(n)
        self.q["net"] = get("asr") - get("olr")
        conv, ls = 86400 * get("precip_conv"), 86400 * get("precip_ls")
        self.q["rain"] = conv + ls
        self.q["conv share"] = conv / np.maximum(conv + ls, 1e-9)
        self.on, self.starts = get("on"), get("starts")
        for v in ("t", "rh", "cloud", "q"):
            j = self.names.index(f"{v}_0")
            self.lev[v] = self.x[:, :, j:j + len(self.sigma)]
        self.dp = self.x[0, 0, self.names.index("dp_0"):][:len(self.sigma)]

    def heat(self, scheme):
        l = len(self.sigma)
        return sum((86400 * self.x[:, :, i:i + l].mean((0, 1)) for i, n in enumerate(self.names)
                    if n.startswith("heat.") and n.split(".", 2)[2] == f"{scheme}_0"), np.zeros(l))

    def showers(self):
        on, st = self.on.mean(), self.starts.mean()
        return f"on {on:.3f}, spacing {1 / st:.1f} steps = {self.dt / 60 / st:.2f} h, length {on / st:.2f}" if st > 0 else f"on {on:.3f}, no events"


def spread(d):
    """Standard error of the mean of d[start][block]: the larger of over starts and over blocks."""
    return max(d.mean(1).std(ddof=1) / d.shape[0] ** 0.5, d.mean(0).std(ddof=1) / d.shape[1] ** 0.5)


def difference(a, b, name):
    """Mean of a - b and its standard error; for levels: per level."""
    if name.endswith(" level"):
        v = name.split()[0]
        k = a.sigma > 0.05
        d = (a.lev[v] - b.lev[v])[:, :, k]
        return d.mean((0, 1)), np.array([spread(d[:, :, i]) for i in range(d.shape[2])])
    d = a.q[name] - b.q[name]
    return d.mean(), spread(d)


def limit(name, ref):
    fixed, rel, low = LIMITS[name]
    return fixed if fixed else max(rel * abs(ref.q[name].mean()), low)


def names_for(r):
    return [n for n in LIMITS if n in r.q or (n.endswith(" level") and (n != "rh level" or "pw" in r.q)
                                              and (n != "cloud level" or "clt" in r.q))]


def usable(col, r):
    """Quantities that mean something in this column."""
    out = names_for(r)
    if col in ("S3", "D", "H"):
        out = [n for n in out if n not in ("clt", "liquid", "ice", "cloud level", "olr_cs", "asr_cs")]
    if col == "D":
        out = [n for n in out if n not in ("pw", "rain", "conv share", "rh level")]
    return out


def noise(d):
    print("Two equal groups of 8 starts, 15 min: difference, twice its error, limit")
    for col in columns():
        for mode in ("", "leap"):
            a, b = Runs(d, col, mode, 15), Runs(d, col, mode, 15, STARTS)
            print(f"\n{col} {'L' if mode else 'F'}: {a.showers()}; ts {a.q['ts'].mean():.2f} K, olr {a.q['olr'].mean():.2f}, "
                  f"net {a.q['net'].mean():+.3f}, rain {a.q['rain'].mean():.2f}, largest energy residual {max(a.closure, b.closure):.0e}")
            for n in usable(col, a):
                m, e = difference(a, b, n)
                lim = limit(n, a)
                j = int(np.argmax(np.abs(m) + 2 * e)) if np.ndim(m) else None
                mm, ee = (m, e) if j is None else (m[j], e[j])
                ok = abs(mm) <= lim and 2 * ee <= lim
                print(f"   {n:12s} {mm:+9.4f}  2e {2 * ee:8.4f}  L {lim:8.4f}  {'ok' if ok else 'NOT JUDGEABLE'}")


def verdict(d, e, lim):
    d, e = np.abs(d), np.array(e)
    if np.all(d + 2 * e <= lim):
        return "does not matter"
    if d[2] + 2 * e[2] <= 0.5 * (d[0] - 2 * e[0]):
        return "converges"
    if d[2] - 2 * e[2] >= 0.5 * (d[0] + 2 * e[0]) and d[2] - 2 * e[2] > 0:
        return "DOES NOT CONVERGE"
    return "undecided"


def series(d):
    for col in columns():
        for mode in ("", "leap"):
            r = [Runs(d, col, mode, dt) for dt in SERIES]
            print(f"\n## {col} {'L (as the globe)' if mode else 'F (the column as it is)'}")
            for x in r:
                print(f"   {x.dt:6g} min  {x.showers()}; energy {x.closure:.0e}")
            if not mode:
                y = Runs(d, col, mode, 30)
                print(f"       30 min  {y.showers()};  " + "  ".join(f"{n} {y.q[n].mean():.4g}" for n in usable(col, y) if n in y.q))
            print(f"   {'':12s}" + "".join(f"{f'{x.dt:g} min':>11s}" for x in r)
                  + f"{'d1 ± 2e':>20s}{'d2 ± 2e':>20s}{'d3 ± 2e':>20s}{'limit':>9s}{'left at 15':>11s}")
            for n in usable(col, r[0]):
                dd = [difference(r[i], r[i + 1], n) for i in range(3)]
                lim = limit(n, r[0])
                if n.endswith(" level"):
                    k = int(np.argmax(np.max([np.abs(m) for m, _ in dd], axis=0)))
                    s = r[0].sigma[r[0].sigma > 0.05][k]
                    vals = [x.lev[n.split()[0]].mean((0, 1))[x.sigma > 0.05][k] for x in r]
                    dd = [(m[k], e[k]) for m, e in dd]
                    label = f"{n.split()[0]} σ {s:.3f}"
                else:
                    vals, label = [x.q[n].mean() for x in r], n
                m, e = zip(*dd)
                v = verdict(m, e, lim)
                left = m[0] + m[1] + 2 * m[2]
                print(f"   {label:12s}" + "".join(f"{x:11.4f}" for x in vals) + "".join(f"{f'{a:+.4f} ± {2 * b:.4f}':>20s}" for a, b in zip(m, e))
                      + f"{lim:9.4f}{left:+11.4f}  {v}{', 15 MIN TOO COARSE' if v == 'converges' and abs(left) > lim else ''}")


def cause(d):
    for col in columns():
        a, b = Runs(d, col, "leap", 15), Runs(d, col, "leap", 7.5)
        print(f"\n## {col}, L. Share of the step 15 -> 7.5 min that a single change makes (± 2 errors)")
        rows = []
        for n in usable(col, a):
            if n.endswith(" level"):
                continue
            m, e = difference(b, a, n)
            if abs(m) - 2 * e > 0 and abs(m) + 2 * e > limit(n, a):
                rows.append((n, m, e))
        if not rows:
            print("   nothing that matters")
            continue
        print(f"   {'':26s}" + "".join(f"{n:>22s}" for n, _, _ in rows))
        print(f"   {'15/15':26s}" + "".join(f"{a.q[n].mean():>22.4f}" for n, _, _ in rows))
        print(f"   {'7.5/7.5 minus 15/15':26s}" + "".join(f"{f'{m:+.4f} ± {2 * e:.4f}':>22s}" for _, m, e in rows))
        for label, (dt, mode) in CAUSE.items():
            if label in ("15/15", "7.5/7.5"):
                continue
            try:
                x = Runs(d, col, mode, dt)
            except FileNotFoundError:
                continue
            line = f"   {label:26s}"
            for n, m, e in rows:
                # share by start and by block, so that the common error of 15/15 is kept
                u, v = x.q[n] - a.q[n], (b.q[n] - a.q[n]).mean()
                s = u.mean() / v
                es = ((spread(u) / v) ** 2 + (s * e / v) ** 2) ** 0.5
                w = "DECIDES" if s - 2 * es >= 0.5 else "not" if abs(s) + 2 * es <= 0.25 else ""
                line += f"{f'{s:+.2f} ± {2 * es:.2f} {w}':>22s}"
            print(line + f"   {x.showers()}")


if __name__ == "__main__":
    if sys.argv[1] == "write":
        write(sys.argv[2], pathlib.Path(sys.argv[3]))
    else:
        {"noise": noise, "series": series, "cause": cause}[sys.argv[1]](pathlib.Path(sys.argv[2]))
