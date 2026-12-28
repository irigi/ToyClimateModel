#!/usr/bin/env python3
"""Reading of three Earth years with a smoothing time of 12 h in place of 2.4 h (docs/plans/earth-smoothing.md, question 326).
Information only: no pass, no verdict, no proposal. From saved output.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/earth_smoothing.py before          # allowances of the rows beside, control, trial on unchanged years -> limits file
    $P tools/earth_smoothing.py read RUN        # years 8 and 9 of the test run against years 8 and 9 of step 1

`read` needs the ladder's sheet of the run first: `tools/ladder_sheet.py measure RUN`, called in tcm-wt-maps (LADDER_ROOT).
- Rows and allowances of the plant years: docs/plans/plant-resistance-limits.json, unchanged; scores by tools/plant_resistance_rule.py.
- Rows beside: allowance = 2 sigma as there (two years against two), sigma = the larger of the scatter of the gate's years 2-6 and
  of the two pairs of equal years, where years exist; "pairs only" where nothing else was saved.
- Kinetic energy by wavenumber: E(l) = a^2/(2 l(l+1)) times the global mean square of vorticity and divergence of the eddies
  (m >= 1), from the hourly winds at 200 and 850 hPa, one hour a day (00 UTC), monthly means; rule (A) of
  investigation-polar-air.md, section 10.2, as printed there, on the 24 months. The restarts give one instant a year: beside it.
"""
import argparse
import json
import pathlib

import plant_resistance_rule as pr  # first: it limits the threads
import numpy as np

import water_budget as wb

ls = pr.ls
LIMITS = wb.ROOT / "docs/plans/earth-smoothing-limits.json"
TAU = 43200.0
M = 42
# (key of the ladder's sheet or of `extra`, words, unit, digits)
BESIDE = [("jet north", "jet, north, Dec-Feb, 200 hPa", "m/s", 1), ("jet north lat", "its latitude", "deg", 1), ("jet south", "jet, south, Jun-Aug, 200 hPa", "m/s", 1),
          ("jet south lat", "its latitude", "deg", 1), ("eke globe", "eddy kinetic energy, globe, mass mean", "m2/s2", 1), ("eke north", "the same, 30-60N", "m2/s2", 1),
          ("eke south", "the same, 30-60S", "m2/s2", 1), ("smoothing loss", "kinetic energy lost by the smoothing", "W m-2", 3), ("rain globe", "rain, globe", "mm/day", 3),
          ("LE globe", "latent heat, globe", "W m-2", 1), ("convective share", "convective share of the rain", "", 3), ("cloud cover", "cloud cover", "", 3), ("low", "low cloud", "", 3),
          ("middle", "middle cloud", "", 3), ("high", "high cloud", "", 3), ("cloud water", "cloud water and ice", "g m-2", 1), ("olr", "outgoing longwave", "W m-2", 1), ("asr", "absorbed sunlight", "W m-2", 1)]


# ---- kinetic energy ---------------------------------------------------------------------------------------------------
def packed():
    return np.concatenate([np.arange(m, M + 1) for m in range(M + 1)]), np.concatenate([np.full(M + 1 - m, m) for m in range(M + 1)])


def legendre(mu):
    """P[m][l, row] with the integral of P^2 over mu = 1, and H = (1 - mu^2) dP/dmu."""
    eps = lambda l, m: ((l * l - m * m) / (4.0 * l * l - 1)) ** 0.5 if l > m else 0.0  # noqa: E731
    P, H, c, top = [], [], np.sqrt(1 - mu ** 2), np.full(len(mu), 0.5 ** 0.5)
    for m in range(M + 1):
        if m:
            top = top * c * ((2 * m + 1) / (2 * m)) ** 0.5
        p = np.zeros((M + 2, len(mu)))
        p[m] = top
        for l in range(m + 1, M + 2):
            p[l] = (mu * p[l - 1] - (eps(l - 1, m) * p[l - 2] if l >= m + 2 else 0)) / eps(l, m)
        h = np.zeros((M + 1, len(mu)))
        for l in range(m, M + 1):
            h[l] = (l + 1) * eps(l, m) * (p[l - 1] if l > m else 0) - l * eps(l + 1, m) * p[l + 1]
        P.append(p[:M + 1])
        H.append(h)
    return P, H


class Winds:
    """E(l), l = 0..M, of the eddies from winds [..., lat, lon] on the T42 grid."""

    def __init__(self, a):
        self.a, self.mu = a, np.sin(np.radians(ls.LAT))
        x, w = np.polynomial.legendre.leggauss(len(self.mu))
        if abs(np.sort(self.mu) - x).max() > 1e-6:
            raise SystemExit("not a Gaussian grid")
        self.w = w[np.argsort(np.argsort(self.mu))]
        self.P, self.H = legendre(self.mu)

    def __call__(self, u, v):
        c = np.cos(np.radians(ls.LAT))[:, None]
        U, V = (np.fft.rfft(x * c, axis=-1)[..., :M + 1] / x.shape[-1] for x in (u, v))
        g = self.w / (1 - self.mu ** 2) / self.a
        e = np.zeros(u.shape[:-2] + (M + 1,))
        for m in range(1, M + 1):
            P, H = self.P[m] * g, self.H[m] * g
            um, vm = U[..., m], V[..., m]
            vor = 1j * m * (vm @ P.T) + um @ H.T
            div = 1j * m * (um @ P.T) - vm @ H.T
            e += np.abs(vor) ** 2 + np.abs(div) ** 2  # 1/2 * 2 for m > 0
        l = np.arange(1, M + 1)
        e[..., 1:] *= self.a ** 2 / (2 * l * (l + 1))
        e[..., 0] = 0
        return e


def monthly_spectra(paths, level):
    """[month, l]: monthly means of E(l) from one hour a day."""
    out = []
    for p in paths:
        w = Winds(json.loads((p / "meta.json").read_text())["planet"]["radius"])
        t = np.concatenate([np.load(f) for f in sorted((p / "weather/time").glob("*.npy"))]) / 86400
        midnight = np.round(t * 24).astype(int) % 24 == 0  # by the clock: the streams of the two years of step 1 begin at different hours
        size = [sum(len(x) for x in wb.hourly(p, f"{n}{level}")) for n in "uv"]
        if size != [len(t)] * 2:
            raise SystemExit(f"{p}: {len(t)} times, {size} winds")
        u, v = (np.concatenate([x[midnight[k]] for x, k in hours(p, f"{n}{level}")]).astype(float) for n in "uv")
        t = t[midnight]
        k = np.floor((t - 1e-6) / ls.YEAR * 12).astype(int)
        e = np.concatenate([w(u[i:i + 32], v[i:i + 32]) for i in range(0, len(u), 32)])
        out += [e[k == m].mean(0) for m in np.unique(k) if (k == m).sum() >= 15]
    return np.array(out)


def hours(p, n):
    at = 0
    for x in wb.hourly(p, n):
        yield x, np.arange(at, at + len(x))
        at += len(x)


def restart_spectrum(p):
    """The same from the last instant of a run, mean over the mass of the air (tools/polar_air_spectra.py, `spectrum`)."""
    meta = json.loads((p / "meta.json").read_text())
    l, m = packed()
    e = np.zeros(M + 1)
    for k, d in enumerate(np.diff(meta["config"]["sigma_half"])):
        for f in ("vor", "div"):
            c = np.load(p / f"restart/curr_{f}_{k:03d}.npy")
            e += d * np.bincount(l, np.where(m > 0, 1.0, 0.0) * (c ** 2).sum(-1), M + 1)
    e[1:] *= meta["planet"]["radius"] ** 2 / (2 * np.arange(1, M + 1) * np.arange(2, M + 2))
    e[0] = 0
    return e


def tail(E):
    """Rule (A) of section 10.2 there, per instant: ln of (last three waves / power law of the middle third), of (last three / the three before)."""
    mid, end = np.arange(M // 3, 2 * M // 3 + 1), np.arange(M - 2, M + 1)
    r, up = [], []
    for e in np.log(E[:, 1:]):
        e = np.concatenate([[np.nan], e])
        p = np.polyfit(np.log(mid), e[mid], 1)
        r.append((e[end] - np.polyval(p, np.log(end))).mean())
        up.append(e[end].mean() - e[end - 3].mean())
    return np.array(r), np.array(up)


def word(r, up):
    (x, s), (u, su) = ((z.mean(), z.std(ddof=1) / len(z) ** 0.5) for z in (r, up))
    if x > 2.8 * s or u > 2.8 * su:
        return "energy piles up"
    return "cut hard" if x + 2.8 * s < np.log(0.1) else "neither"


# ---- rows beside ------------------------------------------------------------------------------------------------------
def lost(diag, t0, t1, area, before=None):
    """W m-2 taken out of the wind by the smoothing between two days, from the running total."""
    a, b = ls.running(diag, t0, before), ls.running(diag, t1)
    return (b["cum_diffusion_ke"] - a["cum_diffusion_ke"]) / ((t1 - t0) * 86400) / area


def eddy(p):
    c = p / "climatology"
    d = np.diff(json.loads((p / "meta.json").read_text())["config"]["sigma_half"])[:, None]
    k = (0.5 * (np.load(c / "zonal_eddy_uu.npy") + np.load(c / "zonal_eddy_vv.npy")) * d).sum(0)
    w = ls.W[:, 0]
    box = lambda m: float((k * w * m).sum() / (w * m).sum())  # noqa: E731
    return {"eke globe": box(np.ones(64)), "eke north": box((ls.LAT >= 30) & (ls.LAT <= 60)), "eke south": box((ls.LAT <= -30) & (ls.LAT >= -60))}


def beside(paths):
    """Rows beside, mean over the years of one model; the jets and shares are linear or nearly so in the maps."""
    out = []
    for p in paths:
        r = ls.Run(p)
        before = None
        if r.diag["time_s"][0] / 86400 > r.t0:  # the run starts with its window: the total comes from the run before it
            before = ls.sc.load(pr.CONTROL[0] if p == pr.CONTROL[1] else ls.GATE)[3]
        s = json.loads((pr.SHEETS / f"{p.parent.name}_{p.name}.json").read_text())["rows"]
        d = {k: s[k] for k, *_ in BESIDE if k in s} | eddy(p)
        d["smoothing loss"] = lost(r.diag, r.t0, r.t1, 4 * np.pi * r.meta["planet"]["radius"] ** 2, before)
        out.append((len(r.years), d))
    n = sum(k for k, _ in out)
    return {k: sum(m * d[k] for m, d in out) / n for k, *_ in BESIDE}


def allowances():
    ranges = json.loads(ls.RANGES.read_text())["rows"]
    pairs = [[beside([r]) for r in p] for p in pr.SAME]
    g = ls.Year(2)
    area = 4 * np.pi * g.meta["planet"]["radius"] ** 2
    years = {"smoothing loss": [lost(g.diag, (y - 1) * ls.YEAR, y * ls.YEAR, area) for y in range(2, 7)]}
    out = {}
    trial = [[], []]
    for k, *_ in BESIDE:
        a = (sum((x[k] - y[k]) ** 2 for x, y in pairs) / (2 * len(pairs))) ** 0.5
        v = years.get(k) or (ranges[k]["years 2-6"] if k in ranges else None)
        b = None if v is None else float(np.std(v, ddof=1))
        out[k] = {"pairs": a, "gate years 2-6": b, "allowance": 2 * max(a, b or 0)}
        # a pair can never pass an allowance made from itself: each is tried on the scatter of the other pair and the gate years
        for i, j in ((0, 1), (1, 0)):
            d, other = (abs(pairs[q][0][k] - pairs[q][1][k]) for q in (i, j))
            lim = 2 * 2 ** 0.5 * max(other / 2 ** 0.5, b or 0)  # one year against one: scatter * sqrt(2)
            if d > lim:
                trial[i].append(f"{k} ({d:.3g}, allowance {lim:.3g}{', other pair only' if b is None else ''})")
    return out, trial


def say(change, allowance, better=None):
    if abs(change) <= allowance:
        return "no change seen"
    if better is None:
        return "higher beyond the allowance" if change > 0 else "lower beyond the allowance"
    return "better beyond the allowance" if better else "worse beyond the allowance"


# ---- watch rows -------------------------------------------------------------------------------------------------------
def watch(paths):
    """Stability: nothing is judged, everything is printed."""
    print("\nWATCH ROWS")
    for p in paths:
        h = json.loads((p / "run_health.json").read_text())
        c, q, t = h["courant_max"], h["vertical_courant_max"], h["tested_range"]
        print(f"{p.parent.name}/{p.name}: {h['steps']} steps from day {h['first_day']}; Courant largest {c['value']:.3f} (day {c['day']:.0f}, {c['lat']:.0f} deg, sigma {c['sigma']:.2f}); steps above 0.8: "
              f"{h['steps_above_warn']}, above 1 (the model's limit): {h['steps_above_limit']}, longest row {h['longest_above_limit']} of {h['abort_steps']}; vertical largest {q['value']:.3f}, above 0.8: {h['vertical_steps_above_warn']}")
        lo, hi = 1e9, -1e9
        for f in sorted((p / "fields").glob("t_[0-9]*.npy")):
            x = np.load(f)
            lo, hi = min(lo, float(x.min())), max(hi, float(x.max()))
        print(f"   skin, every step: {t['cell_ts_min']['value']:.1f} to {t['cell_ts_max']['value']:.1f} K; air, all levels, snapshots: {lo:.1f} to {hi:.1f} K")


def spectra(paths):
    out = {}
    print("\nKINETIC ENERGY OF THE EDDIES NEAR THE CUT-OFF, rule (A) on monthly means")
    for level in (200, 850):
        E = monthly_spectra(paths, level)
        r, up = tail(E)
        out[level] = np.exp(np.log(E[:, 1:]).mean(0))
        print(f"  {level} hPa, {len(E)} months: last three waves / power law of l 14-28: {np.exp(r.mean()):.3g} (se of ln {r.std(ddof=1) / len(r) ** 0.5:.2f}); / the three before: {np.exp(up.mean()):.2f}; total {E.sum(1).mean():.1f} m2/s2: {word(r, up)}")
    for p in paths:
        r, up = tail(restart_spectrum(p)[None])
        print(f"  last instant of {p.parent.name}/{p.name}, mean over the mass: {np.exp(r[0]):.3g}; {np.exp(up[0]):.2f} (one instant: no word)")
    return out


# ---- commands ---------------------------------------------------------------------------------------------------------
def before():
    a, trial = allowances()
    c = beside(pr.CONTROL)
    LIMITS.write_text(json.dumps({"control": c, "allowance": a}, indent=1, default=float) + "\n")
    print("| row beside | step 1 | one-year scatter: pairs | gate years 2-6 | allowance |\n|---|---|---|---|---|")
    for k, w, u, n in BESIDE:
        x = a[k]
        print(f"| {w}{', ' + u if u else ''} | {c[k]:.{n}f} | {x['pairs']:.{n + 1}f} | {'-' if x['gate years 2-6'] is None else format(x['gate years 2-6'], f'.{n + 1}f')} | {x['allowance']:.{n + 1}f} |")
    print("\nUNCHANGED MODEL, one year against one, allowance made without the pair itself (the other pair, gate years 2-6): rows beyond it")
    for p, bad in zip(pr.SAME, trial):
        print(f"  {p[0].parent.name}/{p[0].name} against {p[1].parent.name}/{p[1].name}: {'; '.join(bad) or 'none'}")
    watch(pr.CONTROL)
    spectra(pr.CONTROL)


def planned(path):
    """What keeps a run from being read; looked at before the ladder's sheet, which a run that stopped early cannot have."""
    meta = json.loads((path / "meta.json").read_text())
    done = path.parent / f"{path.name}.done"
    why = [] if done.exists() and done.read_text().split() == ["0"] else ["return code not 0 or not known"]
    h = json.loads((path / "run_health.json").read_text()) if (path / "run_health.json").exists() else {}
    if h.get("model_day") != 9 * ls.YEAR:
        why.append(f"ended on day {h.get('model_day')}, not on {9 * ls.YEAR}")
    flat = lambda d, at="": {k: v for n, y in d.items() for k, v in (flat(y, f"{at}{n}.") if isinstance(y, dict) else {at + n: y}).items()}  # noqa: E731
    old, new = flat(json.loads(pr.STEP1.read_text())["config"]), flat(meta["config"])
    diff = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)} - {"description", "length"}
    if diff != {"diffusion.tau"} or new["diffusion.tau"] != TAU:
        why.append(f"differs from step 1 in {sorted(diff)}, smoothing time {new.get('diffusion.tau')} s")
    if meta["git_hash"] != json.loads(pr.STEP1.read_text())["git_hash"]:
        why.append("not step 1's program")
    return why


def read(run):
    path = pathlib.Path(run).resolve()
    lim, own = json.loads(pr.LIMITS.read_text()), json.loads(LIMITS.read_text())
    if why := planned(path):
        print("ROWS NOT READ: " + "; ".join(why))
        if (path / "run_health.json").exists():
            watch([path])
        raise SystemExit(1)
    x, b = pr.measure(path), lim["control"]
    if x["years"] != [8, 9]:
        raise SystemExit(f"ROWS NOT READ: the sheet holds years {x['years']}, not 8 and 9")
    print("INFORMATION ONLY: no pass, no verdict, no proposal for a setting.\n\nROWS OF THE PLANT YEARS, allowances unchanged\n| row (an error: smaller is better) | 12 h | 2.4 h | change | allowance | reading |\n|---|---|---|---|---|---|")
    for k, w, u, n in pr.HARM:
        d = x[k] - b[k]
        print(f"| {w}{', ' + u if u else ''} | {x[k]:.{n}f} | {b[k]:.{n}f} | {d:+.{n}f} | {lim['allowance'][k]:.{n}f} | {say(d, lim['allowance'][k], d < 0)} |")
    d = x["humidity"] - b["humidity"]
    print(f"| humidity on rainless days, driest class (a value, no error) | {x['humidity']:.3f} | {b['humidity']:.3f} | {d:+.3f} | {pr.HUMIDITY} | {say(d, pr.HUMIDITY)} |")
    e = [z["LE land"] - lim["reference LE land"] for z in (x, b)]
    d = abs(e[0]) - abs(e[1])
    print(f"| evaporation of land above the reference, W m-2 | {e[0]:.1f} | {e[1]:.1f} | {d:+.1f} | {2 * lim['chance error']:.1f} | {say(d, 2 * lim['chance error'], d < 0)} |")
    print(f"\nSection A missed: {', '.join(f'{k} ({x['A text'][k]})' for k, ok in x['A'].items() if not ok) or 'none'}")
    old, new = pr.passed(b["gate rows"]), pr.passed(x["gate rows"])
    print(f"P4/P5 rows lost: {', '.join(sorted(old - new)) or 'none'}; gained: {', '.join(sorted(new - old)) or 'none'}")
    print("\nBESIDE\n| row (a value: higher or lower) | 12 h | 2.4 h | change | allowance | reading |\n|---|---|---|---|---|---|")
    y = beside([path])
    for k, w, u, n in BESIDE:
        a, c = own["allowance"][k], own["control"][k]
        print(f"| {w}{', ' + u if u else ''} | {y[k]:.{n}f} | {c:.{n}f} | {y[k] - c:+.{n}f} | {a['allowance']:.{n + 1}f}{' (pairs only)' if a['gate years 2-6'] is None else ''} | {say(y[k] - c, a['allowance'])} |")
    watch([*pr.CONTROL, path])
    print("\nstep 1:")
    old = spectra(pr.CONTROL)
    print("\n12 h:")
    new = spectra([path])
    for level in old:
        print(f"  {level} hPa, 12 h / 2.4 h by l: " + " ".join(f"{l}:{q:.2f}" for l, q in enumerate(new[level] / old[level], 1) if l % 3 == 0))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("before")
    s.add_parser("read").add_argument("run")
    a = p.parse_args()
    before() if a.cmd == "before" else read(a.run)


if __name__ == "__main__":
    main()
