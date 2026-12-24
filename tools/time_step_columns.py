#!/usr/bin/env python3
"""Columns of docs/plans/time-step-convergence.md (question 285): write the cases, read them.

    tools/time_step_columns.py write {noise|series|cause} DIR
    STEP_DIR=DIR RAYON_NUM_THREADS=3 nice -n 19 cargo test --release -p toyclim-core --lib -- \\
        --ignored columns_of_the_time_step
    tools/time_step_columns.py {noise|series|cause} DIR

All cases share one folder; a finished case is not run again. `noise` writes DIR/judgeable.json, which the others use. Rules and limits are those of the plan.
"""
import json
import pathlib
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
STARTS = 8
DAYS = 300  # the first 100 are not read; DIR/lengths.json, {"S1": 900}, lengthens a column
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
    h = sub(sub(s1, "insolation = 340.25", "insolation = 650.0"), sea + "\nalbedo = 0.06", "mixed_layer_depth = 1.0\nalbedo = 0.35")
    a, b = h.index("[radiation]"), h.index("[convection]")
    h = h[:a] + ('[radiation]\nscheme = "gray"\ntau_eq = 8.4\ntau_pole = 2.2\nlatitude_dependence = true\nf_linear = 0.2\n'
                 'tau_sw = 0.08\nreflectance = 0.0\n\n[boundary_layer]\nscheme = "kprofile"\nz0_ocean = [5e-3, 1e-5]\n\n') + h[b:]
    h = sub(h, 'condensable = "water"', 'condensable = "water"\nsaturation = "liquid"')
    fixed = sub(s1, sea, sea + "\nfixed = true")
    return {"S1": s1 + clouds, "S2": fixed + clouds, "S3": s1, "D": dry, "H": h,
            "S4": sub(s1, "insolation = 340.25", "insolation = 280.0") + clouds, "S5": fixed,
            "G": sub(h, "insolation = 650.0", "insolation = 325.0")}


def days(d, col):
    f = d / "lengths.json"
    return json.loads(f.read_text()).get(col, DAYS) if f.exists() else DAYS


def label(d, col, mode, dt, start):
    n = days(d, col)
    return f"{col}_{mode.replace(' ', '-').replace('=', '')}_{dt:g}_{start:02d}" + (f"_{n}d" if n != DAYS else "")


def case(d, col, text, mode, dt, start):
    name = label(d, col, mode, dt, start)
    x = sub(text, 'dt = "30min"', f'dt = "{dt}min"')
    x = sub(x, f'length = "{DAYS}day"', f'length = "{days(d, col)}day"')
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
                            col in ("S3", "S5", "H", "G") and "cloud_rain" in mode):
                        case(d, col, text, mode, dt, i)
    print(len(list(d.glob("*.toml"))), "cases in the folder")


class Runs:
    """Eight starts of one column, way and step: quantities as [start][block]."""

    def __init__(self, d, col, mode, dt, first=0):
        self.dt, self.q, self.lev, self.closure = dt, {}, {}, 0.0
        rows = []
        for i in range(first, first + STARTS):
            f = d / f"{label(d, col, mode, dt, i)}.toml"
            a = f.with_suffix(".names").read_text().splitlines()
            self.names = a[0].split()
            self.closure = max(self.closure, float(a[1].split()[0]))
            self.sigma = np.array(a[2].split(), float)
            rows.append(np.fromfile(f.with_suffix(".f64"), "<f8").reshape(-1, len(self.names)))
        self.x = np.array(rows)
        self.has = set(self.names)

        def get(n):
            return self.x[:, :, self.names.index(n)] if n in self.has else np.zeros(self.x.shape[:2])

        for n in ("olr", "asr", "olr_cs", "asr_cs", "clt", "liquid", "ice", "pw", "ts"):
            if n in self.has:
                self.q[n] = get(n)
        self.q["net"] = get("asr") - get("olr")
        conv, ls = 86400 * get("precip_conv"), 86400 * get("precip_ls")
        self.q["rain"] = conv + ls
        self.q["conv share"] = conv / np.maximum(conv + ls, 1e-9)
        self.on, self.starts, self.filter = get("on"), get("starts"), get("filter")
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


def values(r, name):
    """[start][block] of a quantity; `t 12` is level 12 of the profile t."""
    v, _, k = name.partition(" ")
    return r.lev[v][:, :, int(k)] if k.isdigit() else r.q[name]


def expand(r, name):
    """The single quantities behind a name: a profile's levels below sigma 0.05, or the name itself."""
    if name.endswith(" level"):
        return [f"{name.split()[0]} {k}" for k in np.flatnonzero(r.sigma > 0.05)]
    return [name]


def difference(a, b, name):
    d = values(a, name) - values(b, name)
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


def heading(col, mode):
    return f"{col} {'L (as the globe)' if mode else 'F (the column as it is)'}"


def shown(r, name):
    v, _, k = name.partition(" ")
    return f"{v} σ {r.sigma[int(k)]:.3f}" if k.isdigit() else name


def noise(d):
    print("Two equal groups of 8 starts, 15 min: difference, twice its error, limit. For profiles every level counts.")
    judge = {}
    for col in columns():
        for mode in ("", "leap"):
            a, b = Runs(d, col, mode, 15), Runs(d, col, mode, 15, STARTS)
            print(f"\n{heading(col, mode)}: {a.showers()}; ts {a.q['ts'].mean():.2f} K, olr {a.q['olr'].mean():.2f}, "
                  f"net {a.q['net'].mean():+.3f}, rain {a.q['rain'].mean():.2f}, filter {a.filter.mean():+.4f} W/m2, "
                  f"largest energy residual {max(a.closure, b.closure):.0e}")
            good = judge[f"{col} {mode}".strip()] = []
            for n in usable(col, a):
                lim, bad, worst = limit(n, a), [], None
                for x in expand(a, n):
                    m, e = difference(a, b, x)
                    if abs(m) <= lim and 2 * e <= lim:
                        good.append(x)
                    else:
                        bad.append(shown(a, x))
                    if worst is None or max(abs(m), 2 * e) > max(abs(worst[0]), 2 * worst[1]):
                        worst = (m, e)
                print(f"   {n:12s} {worst[0]:+9.4f}  2e {2 * worst[1]:8.4f}  L {lim:8.4f}  "
                      f"{'ok' if not bad else 'NOT JUDGEABLE: ' + ', '.join(bad)}")
    (d / "judgeable.json").write_text(json.dumps(judge, indent=1))


RANK = ["does not matter", "converges", "undecided", "DOES NOT CONVERGE"]


def verdict(d, e, lim):
    d, e = np.abs(d), np.array(e)
    if np.all(d + 2 * e <= lim):
        return RANK[0]
    if d[2] + 2 * e[2] <= 0.5 * (d[0] - 2 * e[0]):
        return RANK[1]
    if d[2] - 2 * e[2] >= 0.5 * (d[0] + 2 * e[0]) and d[2] - 2 * e[2] > 0:
        return RANK[3]
    return RANK[2]


def judged(d, col, mode, r, name):
    """The worst verdict among the judgeable single quantities of `name`: (quantity, d, e, verdict), and the unjudgeable."""
    good = json.loads((d / "judgeable.json").read_text())[f"{col} {mode}".strip()]
    lim, best, out = limit(name, r[0]), None, []
    for x in expand(r[0], name):
        if x not in good:
            out.append(x)
            continue
        m, e = zip(*(difference(r[i], r[i + 1], x) for i in range(3)))
        v = verdict(m, e, lim)
        key = (RANK.index(v), max(map(abs, m)))
        if best is None or key > best[0]:
            best = (key, x, m, e, v)
    return (best[1:] if best else None), out


def series(d):
    for col in columns():
        for mode in ("", "leap"):
            r = [Runs(d, col, mode, dt) for dt in SERIES]
            print(f"\n## {heading(col, mode)}")
            for x in r:
                print(f"   {x.dt:6g} min  {x.showers()}; filter {x.filter.mean():+.4f} W/m2; energy residual {x.closure:.0e}")
            if not mode:
                y = Runs(d, col, mode, 30)
                print(f"       30 min  {y.showers()};  " + "  ".join(f"{n} {y.q[n].mean():.4g}" for n in usable(col, y) if n in y.q))
            if "clt" in usable(col, r[0]):
                c = [x.q["clt"].mean() for x in r]
                for i in range(3):
                    if abs(c[i] - c[i + 1]) > 0.2:
                        print(f"   JUMP INTO ANOTHER STATE between {r[i].dt:g} and {r[i + 1].dt:g} min (cover {c[i]:.2f} -> {c[i + 1]:.2f}): "
                              "the verdicts below say little")
            print(f"   {'':14s}" + "".join(f"{f'{x.dt:g} min':>11s}" for x in r)
                  + f"{'d1 ± 2e':>20s}{'d2 ± 2e':>20s}{'d3 ± 2e':>20s}{'limit':>9s}{'left at 15':>11s}")
            for n in usable(col, r[0]):
                got, out = judged(d, col, mode, r, n)
                note = f"   [{len(out)} not judgeable]" if out and n.endswith(" level") else ""
                if got is None:
                    print(f"   {n:14s}" + "".join(f"{x.q[n].mean():11.4f}" if n in x.q else "" for x in r) + "   NOT JUDGEABLE")
                    continue
                x, m, e, v = got
                lim, left = limit(n, r[0]), m[0] + m[1] + 2 * m[2]
                print(f"   {shown(r[0], x):14s}" + "".join(f"{values(y, x).mean():11.4f}" for y in r)
                      + "".join(f"{f'{a:+.4f} ± {2 * b:.4f}':>20s}" for a, b in zip(m, e)) + f"{lim:9.4f}{left:+11.4f}  {v}"
                      + (", 15 MIN TOO COARSE" if v == RANK[1] and abs(left) > lim else "") + note)


def cause(d):
    for col in columns():
        r = [Runs(d, col, "leap", dt) for dt in SERIES]
        a, b = r[0], r[1]
        print(f"\n## {col}, L. Share of the step 15 -> 7.5 min that a single change makes (± 2 errors)")
        rows, small = [], []
        for n in usable(col, a):
            got, _ = judged(d, col, "leap", r, n)
            if got is None or got[3] == RANK[0]:
                continue
            m, e = difference(b, a, got[0])
            (rows if abs(m) > 4 * e else small).append((got[0], m, e))
        if small:
            print("   matters in the series, but 15 -> 7.5 min is too small against its error for a share: "
                  + ", ".join(shown(a, n) for n, _, _ in small))
        if not rows:
            print("   nothing to share out")
            continue
        print(f"   {'':26s}" + "".join(f"{shown(a, n):>22s}" for n, _, _ in rows))
        print(f"   {'15/15':26s}" + "".join(f"{values(a, n).mean():>22.4f}" for n, _, _ in rows))
        print(f"   {'7.5/7.5 minus 15/15':26s}" + "".join(f"{f'{m:+.4f} ± {2 * e:.4f}':>22s}" for _, m, e in rows))
        for name, (dt, mode) in CAUSE.items():
            if name in ("15/15", "7.5/7.5"):
                continue
            try:
                x = Runs(d, col, mode, dt)
            except FileNotFoundError:
                continue
            line = f"   {name:26s}"
            for n, m, _ in rows:
                u, v = values(x, n) - values(a, n), values(b, n) - values(a, n)
                s = u.mean() / m
                es = spread(u - s * v) / abs(m)  # the 15/15 runs are in both, so their noise is kept together
                w = "DECIDES" if s - 2 * es >= 0.5 else "not" if abs(s) + 2 * es <= 0.25 else ""
                line += f"{f'{s:+.2f} ± {2 * es:.2f} {w}':>22s}"
            print(line + f"   {x.showers()}")


if __name__ == "__main__":
    if sys.argv[1] == "write":
        write(sys.argv[2], pathlib.Path(sys.argv[3]))
    else:
        {"noise": noise, "series": series, "cause": cause}[sys.argv[1]](pathlib.Path(sys.argv[2]))
