#!/usr/bin/env python3
"""The winner at T21 against today's constants at T21, and the same constants on both grids (docs/plans/earth-tuning-years-4-6.md, "What the T21 run is read for").

    $P tools/tuning_t21_pair.py REF_T21 RUN_T21 REF_T42.json RUN_T42.json     # T21: folders with y13 to y18 (13 left out); T42: scores of tools/tuning_score.py

Both T21 runs have 2.4 h, so the frozen "clear harm" rule of the smoothing does not apply; its named rows and error rows are only reused, and its old
allowances, x sqrt(2) because they are for ten years, are printed as a measure of chance. A named row lost is a question, no exclusion.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tuning_limits as tl  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

import earth_smoothing_t21 as e2  # noqa: E402


TURNED = ("rh_crit_upper", "water_ratio", "water_max", "lts_intercept", "r_liquid")
FIVE = 2 ** 0.5  # the allowances are for two means of TEN years; for five against five x sqrt(2), as `control` in earth_smoothing_t21.py does


def config(piece):
    return json.loads((pathlib.Path(piece) / "meta.json").read_text())["config"]


def constants(piece):
    c = config(piece)["physics"]["clouds"]
    return {k: c.get(k) for k in TURNED}


def rest(piece):
    """The record without the five constants and the dates: must be the same in all years of both runs of a grid."""
    c = config(piece)
    c["physics"]["clouds"] = {k: v for k, v in c["physics"]["clouds"].items() if k not in TURNED}
    c.pop("length"), c.pop("weather", None)
    c["climatology"].pop("start")
    return json.dumps(c, sort_keys=True)


def planned(ref, run, s42):
    """Refuses anything but today's constants first and x787 second, on both grids, all else equal."""
    import tomllib
    case = tomllib.loads((tl.ls.ROOT / "cases/bench/tuning/start_t21_2p4h.toml").read_text())["clouds"]
    want = [{k: case.get(k) for k in TURNED}, json.loads((tl.ls.ROOT / "out/tuning/r1/lanes.json").read_text())["r1_x787"]["knobs"]]
    for n, k, d, s in zip(("today's constants", "x787"), want, (ref, run), s42):
        if s["p5"]["truncation"] != 42:
            raise SystemExit(f"NOT READ: {s['name']} is not a T42 score")
        for q in [pathlib.Path(d) / f"y{y}" for y in range(13, 19)] + s["pieces"]:
            if constants(q) != k:
                raise SystemExit(f"NOT READ: {q} does not have the constants of {n}: {constants(q)}")
    for g in ([pathlib.Path(d) / f"y{y}" for d in (ref, run) for y in range(13, 19)], [q for s in s42 for q in s["pieces"]]):
        if len({rest(q) for q in g}) != 1:
            raise SystemExit(f"NOT READ: the runs differ in more than the five constants and the dates: {g[0]} ...")
        c = config(g[0])
        if not (c["diffusion"].get("conserve_energy") and (c["physics"].get("condensation") or {}).get("reevaporation") and c["physics"]["boundary_layer"].get("ocean_scalar_roughness") == "smooth"):
            raise SystemExit("NOT READ: not the three repairs")


def main(ref, run, ref42, run42):
    s42 = [json.loads(pathlib.Path(p).read_text()) for p in (ref42, run42)]
    planned(ref, run, s42)
    arms = []
    for d in map(pathlib.Path, (ref, run)):
        p = [d.resolve() / f"y{y}" for y in range(13, 19)]
        for q in p:
            c = json.loads((q / "meta.json").read_text())["config"]
            if tl.el.code(q) != "0" or (c["truncation"], c["diffusion"]["tau"], c["dt"]) != (21, 8640.0, 1200.0):
                raise SystemExit(f"NOT READ: {q} is not finished or not T21 with 2.4 h and 20 min")
        a = tl.arm21(p[1:], before=p[:1])
        a["years"] = [e2.scores([e2.load(q)]) for q in p[1:]]
        arms.append(a)
    a, b = arms
    print("T21, years 14 to 18: named rows")
    for k in a["keep"]:
        if not (a["keep"][k] and b["keep"][k]):
            print(f"  {k}: today's constants {'kept' if a['keep'][k] else 'LOST'}, x787 {'kept' if b['keep'][k] else 'LOST'}")
    print(f"  of {len(a['keep'])} rows lost: today's {sum(not v for v in a['keep'].values())}, x787 {sum(not v for v in b['keep'].values())}; lost by x787 alone: {[k for k in a['keep'] if a['keep'][k] and not b['keep'][k]] or 'none'}")
    for n, x in (("today's", a), ("x787", b)):
        rain = [y["rain driest mm"] for y in x["years"]]
        rh = x["extra"]["humidity on rainless days, 24 h"]
        print(f"  {n}: driest land rain {x['scores']['rain driest mm']:.1f} mm/yr ({', '.join(f'{v:.0f}' for v in rain)}), humidity {np.mean(rh):.4f} ({', '.join(f'{v:.3f}' for v in rh)}); G {x['scores']['G']:.2f}; "
              f"made energy {', '.join(f'{v:+.3f}' for v in x['extra']['made energy'])}; largest Courant number {x['extra']['largest Courant number']:.3f}, steps above 1 {x['steps above 1']}")
    lim = json.loads((tl.ls.ROOT / "docs/plans/earth-smoothing-t21-limits.json").read_text())["rows"]
    print("T21 error rows: today's constants, x787, change, in allowances for five years against five")
    for k, w, u, n in e2.ERRORS:
        x, y = a["scores"][k], b["scores"][k]
        print(f"  {w}{', ' + u if u else ''}: {x:.{n}f}, {y:.{n}f}, {y - x:+.{n}f}, {(y - x) / (FIVE * lim[k]['allowance']):+.2f}")
    print("the same constants on both grids: T42, T21, T21 less T42 (today's | x787)")
    get = {"net at the top, exact": (lambda s: s["energy"]["net_exact"], "net"), "clouds' effect on sunlight": (lambda s: s["p5"]["p4"]["sw_cre"], "sw cloud"),
           "clouds' effect on heat": (lambda s: s["p5"]["p4"]["lw_cre"], "lw cloud"), "cloud cover": (lambda s: s["p5"]["p4"]["cover"], "cloud cover")}
    for n, (f, k) in get.items():
        v = []
        for s, x in zip(s42, arms):
            t = float(np.mean([e2.load(pathlib.Path(d).resolve() / f"y{y}")["numbers"][0] for d in [ref if x is a else run] for y in range(14, 19)])) if k == "net" else x["scores"][k]
            v.append((f(s), t, t - f(s)))
        print(f"  {n}: " + " | ".join(f"{p:.3f}, {q:.3f}, {d:+.3f}" for p, q, d in v))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
