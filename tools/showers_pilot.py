#!/usr/bin/env python3
"""Single columns for docs/plans/showers-design.md (questions 305-309): writes the cases, runs `toyclim scm` one by one, prints one line each.

    tools/showers_pilot.py BINARY OUTDIR COLUMNS SETTINGS STEPS_MIN [PS_PA [STARTS]]
    tools/showers_pilot.py target/release/toyclim out/showers-design/cli day50-n,sea285w8-c T,TL,TQL 15,7.5,3.75

COLUMNS   seaTwW-c|n (sea fixed at T K, wind W m/s), day2, day50 (sea of that depth in m) and dayland (wet land), the last three
          with day and night; -c with clouds, -n without.
SETTINGS  the keys of SET. No pass or fail. 300 days, last 200 read; every step kept in OUTDIR/*.npz.
BINARY    "-" writes the cases only (for the leapfrog columns, row 8).
STARTS    e.g. 0,1,2,3: start i has all the air i * 0.01 K warmer (the temperature of a prescribed sea stays).
"""
import itertools
import pathlib
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OFF, LONG = "bl_trigger_rh = 0.0\n", 'deep_closure = "lengthen_tau_q"\n'
SET = {"asis": "", "T": OFF, "TM": OFF + 'shallow = "shallower"\n', "TQ": OFF + 'shallow = "qref"\n', "TL": OFF + LONG}
# design A of the plan: A1 to A4 here, A6 in the cloud block (cre_split only writes the convective cover)
SET["A"] = OFF + LONG + 'cloud_top = "most_buoyancy"\n'
CLOUDS = {"A": 'conv_rain_memory = "3h"\ncre_split = true\n'}
SET |= {"TML": SET["TM"] + LONG, "TQL": SET["TQ"] + LONG}


def once(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def case(name, setting, dt, ps, start=0):
    kind, clouds = name.rsplit("-", 1)
    x = once((ROOT / "cases/bench/p3_rce/rce_400.toml").read_text(), "planetary_albedo = 0.3\n", "")
    x = once(once(x, 'length = "2922day"', 'length = "300day"'), 'dt = "30min"', f'dt = "{dt}min"')
    x = once(x, 'output_every = "1day"', f'output_every = "{dt}min"\ndt = "{dt}min"')
    if kind.startswith("sea"):
        t, wind = kind[3:].split("w")
        x = once(x, "mixed_layer_depth = 2.0", "mixed_layer_depth = 2.0\nfixed = true")
        x = once(x, "wind = [5.0, 0.0]", f"wind = [{wind}, 0.0]")
    else:
        t = "295"
        x = once(once(once(x, "insolation = 340.25\n", ""), "cos_zenith = 0.5\n", ""), "diurnal = false", "diurnal = true")
        if kind == "dayland":
            sea = 'kind = "ocean"\nmixed_layer_depth = 2.0\nalbedo = 0.06'
            x = once(x, sea, 'kind = "land"\nheat_capacity = 2.0e5\nbeta = 1.0\nalbedo = 0.2')
        else:
            x = once(x, "mixed_layer_depth = 2.0", f"mixed_layer_depth = {kind[3:]}.0")
    x = once(once(x, "t_initial = 290.0", f"t_initial = {t}.0"), "t_air = 290.0", f"t_air = {float(t) + 0.01 * start:g}" + (".0" if start == 0 else ""))
    x = once(x, "\n[moisture]", f"{SET[setting]}budget_sigma = 0.77\n\n[moisture]")
    x = once(x, "surface_pressure = 100000.0", f"surface_pressure = {ps}")
    return x + ('\n[clouds]\nscheme = "diagnostic"\n' + CLOUDS.get(setting, "") if clouds == "c" else "")


def line(name, y, dt):
    """Showers = steps in a row with more than 1 mm/day; B = mean |r_i - r_(i-1)| / (2 mean r), 1 for rain in single steps."""
    r = y["precip_conv"] * 86400
    on, active, cape = r > 1, y["conv_active"] > 0, y["cape"]
    z = np.diff(np.r_[0, on.astype(int), 0])
    a, b = np.flatnonzero(z == 1), np.flatnonzero(z == -1)
    n, total = b - a, np.r_[0, np.cumsum(r)]
    w = total[b] - total[a]
    stop = np.r_[False, active[:-1]] & ~active
    tops = sorted(set(np.round(y["conv_top_p"][active] / 100).astype(int).tolist()))
    clt = y["clt"].mean() if "clt" in y else 0
    return (
        f"{name:28s} on {100 * active.mean():5.1f} %  B {abs(np.diff(r)).mean() / 2 / max(r.mean(), 1e-9):.3f} | {len(n) / 200:6.2f}/day, "
        f"length by rain {(w * n).sum() / max(w.sum(), 1e-9) * dt:6.0f} min, below 30 min {100 * w[n * dt < 30].sum() / max(r.sum(), 1e-9):5.1f} % | "
        f"rain {r.mean():.2f} + {86400 * y['precip_ls'].mean():.2f} | olr {y['olr'].mean():.1f} asr {y['asr'].mean():.1f} clt {clt:.2f} | "
        f"CAPE {np.median(cape):.3g}, stops with CAPE < 1: {(stop & (cape < 1)).sum() / max(stop.sum(), 1):.2f} | tops {tops}"
    )


def main():
    binary, out, columns, settings, steps = sys.argv[1:6]
    ps = float(sys.argv[6]) if len(sys.argv) > 6 else 1e5
    starts = [int(i) for i in sys.argv[7].split(",")] if len(sys.argv) > 7 else [0]
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for c in columns.split(","):
        for s in settings.split(","):
            for dt, i in itertools.product(steps.split(","), starts):
                name = f"{c}_{s}_{dt}" + ("" if ps == 1e5 else f"_ps{ps}") + (f"_s{i}" if i else "")
                f = out / f"{name}.toml"
                f.write_text(case(c, s, dt, ps, i))
                if binary == "-":
                    continue
                subprocess.run([binary, "scm", "--config", f, "--out", out / name], check=True, stdout=subprocess.DEVNULL)
                csv = out / name / "scm.csv"
                head = csv.open().readline().strip().split(",")
                x = np.loadtxt(csv, delimiter=",", skiprows=1)
                csv.unlink()
                worst = abs(x[:, -2:]).max(0)
                y = dict(zip(head, x[-round(200 * 1440 / float(dt)) :].T))
                np.savez(out / f"{name}.npz", **y)
                print(line(name, y, float(dt)), f"| residuals {worst[0]:.0e} W/m2 {worst[1]:.0e} kg/m2/s", flush=True)


if __name__ == "__main__":
    main()
