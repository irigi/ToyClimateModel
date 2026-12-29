#!/usr/bin/env python3
"""Item 7 at 54 degrees with the wind-driven ocean against the control (information only).

  tools/tilt_wind_ocean.py forcing RUN DIR          one year of ground temperature and stress (weather stream) for examples/ocean_cycle
  tools/tilt_wind_ocean.py start make|check SOURCE OCEAN COPY   labelled start state: SOURCE/restart plus the ocean state of DIR OCEAN
  tools/tilt_wind_ocean.py merge OUT YEAR0 YEAR...  ten yearly pieces as one folder OUT (name ending in _c1; the state of YEAR0 goes to the
                                                    folder without _c1), for tools/equilibrium.py and `read`
  tools/tilt_wind_ocean.py health YEAR              stop rules after a year
  tools/tilt_wind_ocean.py read RUN CONTROL --settled yes|no [--fig PNG]
  tools/tilt_wind_ocean.py --self-test
Rules, words and definitions: docs/plans/investigation-dry-planet.md, section S.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

import tilt_budget as tb
from tilt_low_cloud import FACTOR, blocks, contrast, significant, yearly

SHARE, WINTER = 4.05, 2.25  # K: quarters of the contrast 16.2 and of the 9 K the winter pole is too warm
WARM, ICE, DEEP, P5 = 2.0, 0.01, 1.0, 6.0
CELLS = 0.05  # largest share of cells with limited outflow, mean of a year
EQ, POLE = tb.BANDS[0], tb.BANDS[-1]
DEPTH = 350.0  # m, the layer below the mixed layer at rest
T_REF = 293.0  # K, heat of moving water is counted from here (near the mean of the sea), so that water moved without warming counts little
OCEAN = {"layer_depth": 400.0, "reduced_gravity": 0.03, "stommel_cells": 1.5, "friction_min": 1e-6, "diffusivity": 3125.0,
         "vertical_diffusivity": 1e-5, "ekman_epsilon": 1e-5}  # the defaults, as the program echoes them


# ------------------------------------------------------------------ words
def word(d, se, dtg, ice, deep, settled):
    """Question 363."""
    if not settled:
        return "not settled"
    if ice > ICE:
        return "cannot be told, ice"
    if not significant(d, se):
        w = "not shown"
    elif d <= -SHARE:
        w = "a share, toward the papers"
    elif d >= SHARE:
        w = "the wrong way"
    else:
        w = f"less than a quarter ({'falls' if d < 0 else 'grows'})"
    if abs(dtg) >= WARM:
        w += f", on a planet {abs(dtg):.1f} K {'colder' if dtg < 0 else 'warmer'}"
    return w + (", deep water still moving" if abs(deep) > DEEP else "")


def winter_word(d, se, ice, settled):
    """Question 364."""
    if not settled:
        return "not settled"
    if ice > ICE:
        return "cannot be told, ice"
    if not significant(d, se):
        return "not shown"
    if d <= -WINTER:
        return "the winter pole gets colder, a share"
    return "the wrong way" if d >= WINTER else f"less than a quarter ({'colder' if d < 0 else 'warmer'})"


def after_solstice(m, row, winter=True):
    """Local months (northern spring equinox = start of month 1) of the rows `row` north and south, 25 days after the
    solstice; m[..., 12, nlat]."""
    k = 9 if winter else 3
    f = lambda x, i: 2 / 3 * x[..., i % 12] + x[..., (i + 1) % 12] / 3  # noqa: E731
    return 0.5 * (f(m[..., :, row], k) + f(m[..., :, -1 - row], k + 6))


# ------------------------------------------------------------------ start state
def forcing(run, out):
    w, out = Path(run) / "weather", Path(out)
    out.mkdir(parents=True)
    meta = {f["name"]: f for f in json.loads((w / "weather.json").read_text())["fields"]}
    files = sorted((w / "time").glob("*.npy"))
    t = np.concatenate([np.load(f) for f in files])
    n = t.size
    assert np.allclose(np.diff(t), 360 * 86400 / n) and abs(t[-1] % (360 * 86400)) < 1, "not one full year"
    for name, new in (("ts", "ts"), ("tauu_sea", "tauu"), ("tauv_sea", "tauv")):
        x = np.concatenate([np.load(w / name / f.name).astype(float) for f in files]) / meta[name]["scale"] + meta[name]["offset"]
        np.save(out / f"{new}.npy", x.astype("<f4"))
        print(name, x.shape, f"mean {x.mean():.4f}, {x.min():.3f} to {x.max():.3f}")


def overturning(v, vl, ts, td, lat, a):
    """Northward heat carried by the flow of the upper 50 m relative to the layer [W]; v northward [..., nlat, nlon]."""
    return tb.RHO_C * 50.0 * ((v - vl) * (ts - td)).mean(-1) * 2 * np.pi * a * np.cos(np.radians(lat))


def packed(x):
    x = np.asarray(x, float).ravel()
    return np.concatenate([x, np.zeros(x.size % 2)]).reshape(-1, 2)


def start(what, source, ocean, copy):
    s, o, r = Path(source) / "restart", Path(ocean), Path(copy) / "restart"
    want = json.loads((s / "restart.json").read_text())
    sf = want["config"]["surface"]
    assert "wind_ocean" not in sf and want["scalars"]["steps"] * want["config"]["dt"] == 10800 * 86400, "not the expected source"
    sf["wind_ocean"] = OCEAN
    n = np.load(o / "ocean_td.npy").size
    new = {"grid_ocean_taux": np.zeros(n), "grid_ocean_tauy": np.zeros(n), "grid_ocean_parity": np.zeros(1)}
    for k in ("td", "eta", "u", "v"):
        new[f"grid_ocean_{k}"] = np.load(o / f"ocean_{k}.npy")
    assert n == 2048 and new["grid_ocean_v"].size == n - 64 and all(np.isfinite(v).all() for v in new.values())
    want["arrays"] = want["arrays"] + list(new)
    if what == "make":
        r.mkdir(parents=True)
        for x in s.glob("*.npy"):
            shutil.copy2(x, r)
        for k, v in new.items():
            np.save(r / f"{k}.npy", packed(v))
        (r / "restart.json").write_text(json.dumps(want, indent=2))
        (r.parent / "TEST_ONLY.txt").write_text(
            f"Copy of {s}\nwith the state of the wind-driven ocean added (examples/ocean_cycle) and surface.wind_ocean in restart.json.\n"
            "For questions 363 and 364 only. No benchmark run may start from it.\n")
    h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    old = sorted(x.name for x in s.glob("*.npy"))
    if sorted(x.name for x in r.glob("*.npy")) != sorted(old + [f"{k}.npy" for k in new]) or any(h(s / x) != h(r / x) for x in old):
        sys.exit("arrays differ")
    if any(not np.array_equal(np.load(r / f"{k}.npy"), packed(v)) for k, v in new.items()):
        sys.exit("ocean state differs")
    if json.loads((r / "restart.json").read_text()) != want:
        sys.exit("settings differ")
    print(f"{Path(copy).name}: {len(old)} arrays equal by sha256, {len(new)} of the ocean added, only wind_ocean differs in the settings")


# ------------------------------------------------------------------ yearly pieces
def health(year):
    h = json.loads((Path(year) / "run_health.json").read_text())
    d = np.genfromtxt(Path(year) / "diagnostics.csv", delimiter=",", names=True)
    lim = d["ocean_limited_cells"].mean() / 2048
    x = h["courant_max"]["value"], abs(h["closure"]["energy_atm_W_m2"]), lim
    print("Courant {:.3f} (0.8), energy closure {:.3f} W/m2 (0.3), cells with limited outflow {:.4f} (0.05), T_s {:.2f} K".format(*x, d["ts"].mean()))
    return x[0] <= 0.8 and x[1] <= 0.3 and x[2] <= CELLS  # false for nan


def merge(out, first, years):
    final, years = Path(out), [Path(y) for y in years]
    assert final.name.endswith("_c1") and len(years) == 10 and not final.exists()
    state, out = final.with_name(final.name[:-3]), final.with_name(final.name + ".part")
    if out.exists():  # joining was interrupted: only this tool writes here
        shutil.rmtree(out)
    state.mkdir(parents=True, exist_ok=True)
    (state / "restart").unlink(missing_ok=True)
    (state / "restart").symlink_to((Path(first) / "restart").resolve())
    (out / "climatology").mkdir(parents=True)
    (out / "restart").symlink_to((years[-1] / "restart").resolve())
    shutil.copy2(years[-1] / "meta.json", out)
    head, rows = None, []
    for y in years:
        a = (y / "diagnostics.csv").read_text().splitlines()
        assert head in (None, a[0]) and len(a) == 361, f"{y}: {len(a) - 1} daily rows"
        head = a[0]
        rows += a[1:]
    t = np.array([float(x.split(",")[1]) for x in rows])
    assert np.allclose(np.diff(t), 86400), "the years do not follow each other"
    (out / "diagnostics.csv").write_text("\n".join([head] + rows) + "\n")
    c = [json.loads((y / "climatology/sums.json").read_text()) for y in years]
    # 1440 samples a year; a month has 120, give or take one by rounding of its edges in the program
    k = np.array([x["monthly_count"] for x in c])
    assert (k.sum(1) == 1440).all() and abs(k - 120).max() <= 2, f"samples {k.tolist()}"
    (out / "climatology/sums.json").write_text(json.dumps({"monthly_count": k.sum(0).tolist()}))
    for f in sorted((years[0] / "climatology").glob("*.npy")):
        if not f.name.startswith("sums_"):
            x = [np.load(y / "climatology" / f.name).astype(float) for y in years]
            mean = np.array([np.average([y[m] for y in x], axis=0, weights=k[:, m]) for m in range(12)]) if f.name.startswith("monthly_") else np.mean(x, 0)
            np.save(out / "climatology" / f.name, mean)
            if f.name.startswith("mean_") and x[0].ndim == 2:
                np.save(out / "climatology" / f.name.replace("mean_", "yearly_"), np.mean(x, -1))
            if f.name in ("monthly_tas.npy", "monthly_ts.npy"):
                np.save(out / "climatology" / f.name.replace("monthly_", "yearly_monthly_"), np.mean(x, -1))
    out.rename(final)
    print(f"{final}: {len(years)} years, day {t[0] / 86400 - 1:.0f} to {t[-1] / 86400:.0f}")


class Side(tb.Run):
    """A ten-year window with its yearly zonal means y[name] = (10, nlat) and winter temperatures by year."""

    def __init__(self, path):
        super().__init__(54.0, path)
        c = self.path / "climatology"
        for v in ("olr_cs", "asr_cs", "clt", "sfc_net"):
            self.ann[v] = np.load(c / f"mean_{v}.npy").astype(float).mean(-1)
            self.mon[v] = np.load(c / f"monthly_{v}.npy").astype(float).mean(-1)
        self.load_restarts()
        self.annual_budget()
        n = self.lat.size
        self.deep = (c / "mean_ocean_td.npy").exists()
        if self.deep:
            self.y = {f.stem[7:]: np.load(f) for f in c.glob("yearly_*.npy") if "monthly" not in f.name}
            self.wy = np.array([after_solstice(m, 0) for m in np.load(c / "yearly_monthly_tas.npy")])
            q = [tb.RHO_C * (DEPTH + self.eta(p)) * (self.grid(p, "td") - T_REF) for p in (tb.before(self.path), self.path)]
            T = (self.r1.time - self.r0.time)
            self.dsto = (q[1] - q[0]).mean(-1) / T
            # wind-driven overturning by month [W]: flow of the mixed layer relative to the whole layer, times T_s - T_d.
            # The heat of a net flow of water depends on the temperature it is counted from, this part does not
            v, vl, ts, td = (np.load(c / f"monthly_{n}.npy").astype(float) for n in ("vo", "vo_layer", "ts", "ocean_td"))
            self.over = overturning(v, vl, ts, td, self.lat, self.a)
        else:
            self.y = yearly(self.path, self.diag["time_s"][-1])
            self.wy = winter_from_weather(self.path, self.diag["time_s"][-1])
            self.dsto, self.over = np.zeros(n), np.zeros((12, n))
        # with the lower layer in the storage: what the air and the sea bring, and the sea's part from the surface flux
        self.closure -= self.gm(self.dsto)
        self.conv = self.sto + self.dsto - self.ann["n"] - self.capz + self.closure
        slab = self.cap * (self.r1.tml - self.r0.tml).mean(-1) / (self.r1.time - self.r0.time)
        sea = slab + self.dsto - self.ann["sfc_net"]
        self.sea_left = self.gm(sea)
        self.sea = sea - self.sea_left

    def grid(self, path, name):
        return np.load(Path(path) / "restart" / f"grid_ocean_{name}.npy").reshape(-1)[:2048].reshape(self.lat.size, -1)

    def eta(self, path):
        return self.grid(path, "eta")

    def pe(self, x):
        return tb.band(x, self.lat, self.w, *POLE) - tb.band(x, self.lat, self.w, *EQ)

    def bands(self, x):
        return [tb.band(x, self.lat, self.w, *b) for b in tb.BANDS]

    def terms(self):
        a = self.ann
        return {"sunlight, clear sky": a["asr_cs"], "clouds, sunlight": a["asr"] - a["asr_cs"], "longwave, clear sky": -a["olr_cs"],
                "clouds, longwave": a["olr_cs"] - a["olr"], "brought by the air": self.conv - self.sea, "brought by the sea": self.sea,
                "storage and residual": -(self.sto + self.dsto - self.capz + self.closure)}

    def january(self):
        """Northward overturning part 25 days after the northern winter solstice by row, both hemispheres used [W]."""
        f = lambda i: 2 / 3 * self.over[i] + self.over[i + 1] / 3  # noqa: E731
        return 0.5 * (f(9) - f(3)[::-1])


def winter_from_weather(path, t_end):
    """Ground temperature of the winter pole by year from the weather stream (stands in for the spread of the air's)."""
    w = Path(path) / "weather"
    files = sorted((w / "time").glob("*.npy"))
    t = np.concatenate([np.load(f) for f in files])
    x = np.concatenate([np.load(w / "ts" / f.name).astype(float).mean(-1) for f in files]) + 273.15
    k = np.ceil((t - (t_end - 3600 * 86400)) / (30 * 86400) - 1e-9).astype(int) - 1
    assert k.min() == 0 and k.max() == 119
    m = np.array([x[k == i].mean(0) for i in range(120)]).reshape(10, 12, -1)
    return np.array([after_solstice(y, 0) for y in m])


def read(a):
    r, c = Side(a.run), Side(a.control)
    ok = a.settled == "yes"

    def line(n, x, y, se):
        print(f"  {n:<46}{x:9.3f} {y:9.3f} {y - x:+9.3f}  se {se:.3f}  {'significant' if significant(y - x, se) else 'not significant'}")
        return y - x

    def yearline(n, v, f):
        se = np.hypot(blocks([f(k) for k in c.y[v]]), blocks([f(k) for k in r.y[v]]))
        return line(n, f(c.ann[v]), f(r.ann[v]), se), se
    print("== control, run, run less control; se from five blocks of two years")
    d, se = yearline("contrast, item 7's rows [K]", "ts", contrast)
    dtg, _ = yearline("mean T_s [K]", "ts", r.gm)
    sw = np.hypot(blocks(c.wy), blocks(r.wy))
    dw = line("winter pole, air at 2 m [K]", after_solstice(c.mon["tas"], 0), after_solstice(r.mon["tas"], 0), sw)
    line("summer pole, air at 2 m [K]", after_solstice(c.mon["tas"], 0, False), after_solstice(r.mon["tas"], 0, False), np.nan)
    yearline("longwave out, poles less equator [W m-2]", "olr", r.pe)
    yearline("absorbed sunlight, poles less equator", "asr", r.pe)
    yearline("cloud cover, globe", "clt", r.gm)
    for v, n in (("ts", "T_s [K]"), ("asr", "absorbed sunlight"), ("olr", "longwave out"), ("clt", "cloud cover"), ("pw", "vapour [kg m-2]")):
        print(f" {n:<20}" + "   ".join(f"{lo}-{hi}: {x:.2f} -> {y:.2f}" for (lo, hi), x, y in zip(tb.BANDS, c.bands(c.ann[v]), r.bands(r.ann[v]))))
    print("== account poles less equator [W m-2], + favours warm poles (control, run, change), then the change at the equator and at the poles")
    tc, tr = c.terms(), r.terms()
    for k in tc:
        q = tr[k] - tc[k]
        print(f"  {k:<22}{c.pe(tc[k]):+8.2f} {r.pe(tr[k]):+8.2f} {r.pe(q):+8.2f}   {tb.band(q, r.lat, r.w, *EQ):+8.2f} {tb.band(q, r.lat, r.w, *POLE):+8.2f}")
    print(f"  sums {sum(c.pe(v) for v in tc.values()):+.3f} {sum(r.pe(v) for v in tr.values()):+.3f}; closure {c.closure:+.3f} {r.closure:+.3f}")
    print("== heat carried by the sea, PW northward (control must be near zero)")
    for x, n in ((c, "control"), (r, "run")):
        F, J = tb.transport(-x.sea, x.w, x.a) / 1e15, x.january() / 1e15
        F = 0.5 * (F - F[::-1])
        i, k = abs(F).argmax(), abs(J).argmax()
        print(f"  {n:<8} left over in the globe {x.sea_left:+.3f} W/m2; year, largest {F[i]:+.2f} at {x.edge[i]:.0f}; 'January', overturning part, largest {J[k]:+.2f} at {x.lat[k]:.0f}")
        yo = 0.5 * (x.over.mean(0) - x.over.mean(0)[::-1]) / 1e15
        print("           lat     " + " ".join(f"{e:6d}" for e in range(-75, 76, 15)))
        print("           year    " + " ".join(f"{np.interp(e, x.edge, F):+6.2f}" for e in range(-75, 76, 15)))
        print("           January " + " ".join(f"{np.interp(e, x.lat[::-1], J[::-1]):+6.2f}" for e in range(-75, 76, 15)))
        print("           year, overturning part alone " + " ".join(f"{np.interp(e, x.lat[::-1], yo[::-1]):+6.2f}" for e in range(-75, 76, 15)))
    deep = r.pe(r.dsto)
    if r.deep:
        td = np.load(r.path / "climatology/mean_ocean_td.npy").astype(float).mean(-1)
        print("  lower layer [K]: " + "   ".join(f"{lo}-{hi}: {x:.2f}" for (lo, hi), x in zip(tb.BANDS, r.bands(td))) +
              f"; takes up {r.gm(r.dsto):+.3f} W/m2, poles less equator {deep:+.2f} (1)")
    ice = max(r.y["sic"].max(), 0)
    print(f"\n363: change of the contrast {d:+.2f} K, se {se:.2f}, largest yearly ice cover {ice:.3f}, beyond {P5:.0f} K: {'yes' if abs(d) > P5 else 'no'}")
    print("WORD 363:", word(d, se, dtg, ice, deep, ok))
    print(f"364: winter pole {dw:+.2f} K, se {sw:.2f}")
    print("WORD 364:", winter_word(dw, sw, ice, ok))
    if a.fig:
        figure(c, r, a.fig)


def figure(c, r, png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "axes.titlelocation": "left"})
    f, ax = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    for x, col, n in ((c, "#666666", "slab"), (r, "#257de0", "wind-driven ocean")):
        ax[0, 0].plot(x.lat, x.ann["ts"], color=col, lw=2, label=n)
        ax[0, 1].plot(x.edge, tb.transport(-x.sea, x.w, x.a) / 1e15, color=col, lw=2, label=n + ", year")
        ax[0, 1].plot(x.lat, x.january() / 1e15, color=col, lw=2, ls=":", label=n + ', "January", overturning')
        for row, ls, m in ((0, "-", "pole"), (x.lat.size // 2 - 1, ":", "equator")):
            y = 0.5 * (x.mon["ts"][:, row] + np.roll(x.mon["ts"][:, -1 - row], -6))
            ax[1, 0].plot(np.arange(12) + 0.5, y, color=col, lw=2, ls=ls, label=f"{n}, {m}")
        ax[1, 1].plot(x.lat, x.ann["asr"] - x.ann["olr"], color=col, lw=2, label=n)
    if r.deep:
        ax[0, 0].plot(r.lat, np.load(r.path / "climatology/mean_ocean_td.npy").mean(-1), color="#00a37a", lw=2, ls="--", label="lower layer")
    ax[0, 0].set(title="a  Ground temperature, year", ylabel="K")
    ax[0, 1].set(title="b  Heat carried by the sea", ylabel="PW northward")
    ax[1, 0].set(title="c  Ground temperature by month", ylabel="K", xlabel="months after the local spring equinox")
    ax[1, 1].set(title="d  Sunlight absorbed less longwave out", ylabel="W m⁻²")
    for p in (ax[0, 0], ax[0, 1], ax[1, 1]):
        p.set(xlabel="latitude [°]", xticks=range(-90, 91, 30))
    for p in ax.flat:
        p.legend(frameon=False)
    f.savefig(png, dpi=95)


def self_test():
    assert word(-5, 0.3, 0, 0, 0, True) == "a share, toward the papers" and word(5, 0.3, 0, 0, 0, True) == "the wrong way"
    assert word(-1, 1, 0, 0, 0, True) == word(-5, np.nan, 0, 0, 0, True) == "not shown"
    assert word(-1, 0.1, -2, 0, 1.1, True) == "less than a quarter (falls), on a planet 2.0 K colder, deep water still moving"
    assert word(-5, 0.3, 0, 0.02, 0, True) == "cannot be told, ice" and word(-5, 0.3, 0, 0, 0, False) == "not settled"
    assert winter_word(-2.25, 0.1, 0, True) == "the winter pole gets colder, a share" and winter_word(2.3, 0.1, 0, True) == "the wrong way"
    assert winter_word(-1, 0.1, 0, True) == "less than a quarter (colder)" and winter_word(-1, 0.5, 0, True) == "not shown"
    m = np.zeros((12, 32))
    m[9:11, 0], m[3:5, 31] = [3, 6], [6, 9]  # winter north 4, south 7
    assert abs(after_solstice(m, 0) - 5.5) < 1e-12
    m = np.zeros((12, 32))
    m[3:5, 0], m[9:11, 31] = 1, 1
    assert abs(after_solstice(m, 0, False) - 1) < 1e-12 and after_solstice(m, 0) == 0
    one = np.ones((32, 64))
    assert abs(overturning(0.01 * one, 0 * one, 290 * one, 285 * one, np.zeros(32), 6.3e6)[0] / 1e15 - 4e6 * 50 * 0.05 * 2 * np.pi * 6.3e6 / 1e15) < 1e-9
    assert packed(np.arange(3)).tolist() == [[0, 1], [2, 0]]
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    s = ap.add_subparsers(dest="cmd")
    p = s.add_parser("forcing")
    p.add_argument("run"), p.add_argument("dir")
    p = s.add_parser("start")
    p.add_argument("what", choices=("make", "check")), p.add_argument("source"), p.add_argument("ocean"), p.add_argument("copy")
    p = s.add_parser("merge")
    p.add_argument("out"), p.add_argument("first"), p.add_argument("years", nargs="+")
    s.add_parser("health").add_argument("year")
    p = s.add_parser("read")
    p.add_argument("run"), p.add_argument("control"), p.add_argument("--settled", choices=("yes", "no"), required=True), p.add_argument("--fig")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.cmd == "forcing":
        forcing(a.run, a.dir)
    elif a.cmd == "start":
        start(a.what, a.source, a.ocean, a.copy)
    elif a.cmd == "merge":
        merge(a.out, a.first, a.years)
    elif a.cmd == "health":
        sys.exit(not health(a.year))
    elif a.cmd == "read":
        read(a)
    else:
        ap.error("a command is needed")


if __name__ == "__main__":
    main()
