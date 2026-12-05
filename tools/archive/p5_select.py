#!/usr/bin/env python3
"""Stage C → D of the joint P5 sweep: pick the pairs (convection / boundary-layer state, cloud
set) to confirm online, and write their case files.

    python tools/p5_select.py --score out/p5/B/score.json --offline-dir out/p5/C
        --cases cases/bench/p5_sweep/B --out-cases cases/bench/p5_sweep/D [--n 8]

Per stage-B state the best eligible offline cloud set (lowest J among sets that pass the hard
filters offline; tools/p5_offline.py) is kept. States are ranked by the owner's stage-D rule
applied to what is known before stage D: first the number of P5 rows the state passed online
in stage B, then the offline J of its best set. The first `n` become stage-D cases.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from p5_sweep import make_case  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--score", required=True)
    ap.add_argument("--offline-dir", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--base-case", default="cases/bench/p5_sweep/a1.toml")
    ap.add_argument("--out-cases", required=True)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--json")
    a = ap.parse_args()
    sc = json.loads(pathlib.Path(a.score).read_text())
    cand = []
    for name, s in sc.items():
        f = pathlib.Path(a.offline_dir) / f"{name}.json"
        if not f.exists():
            continue
        off = json.loads(f.read_text())
        if off["best"] is None:
            cand.append((name, s["p5_count"], None, None))
            continue
        b = off["sets"][off["best"]]
        cand.append((name, s["p5_count"], b["J"], b))
    ranked = sorted([c for c in cand if c[2] is not None], key=lambda c: (-c[1], c[2]))
    print("| rank | state | P5 rows (stage B) | best offline J | knobs |")
    print("|---|---|---|---|---|")
    for i, (n, p5, J, b) in enumerate(ranked):
        k = b["knobs"]
        print(f"| {i + 1} | {n} | {p5} | {J:.2f} | RH_c {k['rh_crit_surface']:.3f}/"
              f"{k['rh_crit_upper']:.3f}, β {k['water_ratio']:.4f}, r_max {k['water_max']:.2e}, "
              f"conv {k['conv_coef']:.3f}/{k['conv_max']:.2f}, LTS b {k['lts_intercept']:.3f}, "
              f"cap {k['low_thickness']:.0f} |")
    none = [c[0] for c in cand if c[2] is None]
    if none:
        print(f"\nno eligible offline set: {', '.join(none)}")
    chosen = ranked[:a.n]
    out = pathlib.Path(a.out_cases)
    for i, (n, p5, J, b) in enumerate(chosen):
        k = b["knobs"]
        src = pathlib.Path(a.cases) / f"{n}.toml"
        if not src.exists():
            src = pathlib.Path(a.base_case)
        sets = [f"clouds.rh_crit_surface={k['rh_crit_surface']:.4f}",
                f"clouds.rh_crit_upper={k['rh_crit_upper']:.4f}",
                f"clouds.water_ratio={k['water_ratio']:.5f}",
                f"clouds.water_max={k['water_max']:.4e}",
                f"clouds.conv_coef={k['conv_coef']:.4f}",
                f"clouds.conv_max={k['conv_max']:.4f}",
                f"clouds.lts_intercept={k['lts_intercept']:.4f}",
                f"clouds.low_thickness={k['low_thickness']:.1f}"]
        name = f"d{i + 1}_{n}"
        make_case(str(src), str(out / f"{name}.toml"),
                  f"P5 sweep stage D, {name}: stage-B state {n} with its best offline cloud set "
                  f"(offline J {J:.2f})",
                  sets, "Stage D (online confirmation of a stage-C pair).")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(
            [{"state": n, "p5": p5, "J": J, "knobs": b["knobs"] if b else None}
             for n, p5, J, b in ranked], indent=1))


if __name__ == "__main__":
    main()
