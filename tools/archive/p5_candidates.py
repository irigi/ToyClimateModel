#!/usr/bin/env python3
"""P5 step 2c (owner decision of 2026-12-02): candidates r1 and r2 from the dense screen.

    .venv/bin/python -I tools/p5_candidates.py [--dir out/p5/F/dense] [--png fig] [--json f]

Rule (the owner's, with the readings written down before the screen's results were looked
at, 2026-12-03):
- A set qualifies on a state if it is eligible offline (criteria 1–2, cover ≥ 0.51, the
  state's closure, precipitation and map-correlation filters) and passes the shape test with
  the northern 40–70° maximum at least one row inside the band edge, read as: not on the
  band's poleward row (the shape test's own condition; the distance in rows is reported so a
  stricter reading can be checked).
- On d7's state a set must qualify at T21 (r10_h07_t085_pt) and at T42 (t42_d7).
- r1: the lowest J among the sets qualifying on d7's state; J is the T42 offline J (the
  replacement rule compares T42 J with t42_d7's).
- r2: the state with the fewest convection changes from the defaults (r10_h07_t0_pf 0;
  r10_h07_t0_pt and r10_h07_t085_pf 1; d7's state 2) that has any qualifying set, if that is
  not d7's state; within a tier of equal changes, the lowest T21 offline J over its states.
- The state's own cloud set ("own") is a reference, not a candidate; the named sets a1, d7,
  d4 and the 1024 Latin-hypercube sets are candidates. If r1 is d7's own cloud set, there is
  no new r1 run (the candidate stays d7).
"""
import argparse
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D7STATE = "r10_h07_t085_pt"
CHANGES = {"r10_h07_t0_pf": 0, "r10_h07_t0_pt": 1, "r10_h07_t085_pf": 1, D7STATE: 2}


def qualifies(e):
    return e["eligible"] and e["shape"] and e["n_max_rows_inside"] >= 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="out/p5/F/dense")
    ap.add_argument("--png")
    ap.add_argument("--json")
    a = ap.parse_args()
    d = ROOT / a.dir
    S = {s: json.loads((d / f"{s}.json").read_text())["sets"] for s in list(CHANGES) + ["t42_d7"]}
    names = [e["name"] for e in S[D7STATE]]
    out = {"states": {}}
    for s, sets in S.items():
        el = [e for e in sets[1:] if e["eligible"]]
        q = [e for e in sets[1:] if qualifies(e)]
        out["states"][s] = {"sets": len(sets) - 1, "eligible": len(el),
                            "eligible_shape": sum(e["shape"] for e in el),
                            "qualifying": len(q),
                            "own": {k: sets[0][k] for k in ("J", "eligible", "shape",
                                                             "n_max_lat", "trop_net_cre",
                                                             "so_net_cre")}}
        for nm in ("a1", "d7", "d4"):
            e = sets[names.index(nm)]
            out["states"][s][nm] = {k: e[k] for k in ("J", "eligible", "shape", "n_max_lat",
                                                       "n_max_rows_inside", "trop_net_cre",
                                                       "so_net_cre", "net_toa", "cover")}
            out["states"][s][nm]["lwp_45_65S"] = e["lwp"]["45-65S"]
    # r1
    both = [i for i in range(1, len(names))
            if qualifies(S[D7STATE][i]) and qualifies(S["t42_d7"][i])]
    r1 = min(both, key=lambda i: S["t42_d7"][i]["J"]) if both else None
    # r2
    r2, r2_state = None, None
    for tier in (0, 1):
        cand = [(S[s][i]["J"], s, i) for s, c in CHANGES.items() if c == tier
                for i in range(1, len(names)) if qualifies(S[s][i])]
        if cand:
            _, r2_state, r2 = min(cand)
            break

    def desc(s, i):
        e = S[s][i]
        return {"state": s, "set": names[i], "knobs": e["knobs"], "J": e["J"],
                "net_toa": e["net_toa"], "albedo": e["albedo"], "olr": e["olr"],
                "sw_cre": e["sw_cre"], "lw_cre": e["lw_cre"], "cover": e["cover"],
                "trop_net_cre": e["trop_net_cre"], "so_net_cre": e["so_net_cre"],
                "lwp_45_65S": e["lwp"]["45-65S"], "n_max_lat": e["n_max_lat"],
                "n_max_rows_inside": e["n_max_rows_inside"]}

    out["r1"] = None if r1 is None else {"t21": desc(D7STATE, r1), "t42": desc("t42_d7", r1)}
    out["r1_qualifying_on_d7_state"] = len(both)
    out["r2"] = None if r2 is None else desc(r2_state, r2)
    if r2 is not None and r2_state != D7STATE:
        out["r2"]["t42_on_d7_state"] = desc("t42_d7", r2)
    for s, v in out["states"].items():
        print(f"{s}: {v['sets']} sets, eligible {v['eligible']}, eligible + shape "
              f"{v['eligible_shape']}, qualifying {v['qualifying']}; own J {v['own']['J']:.2f}")
        for nm in ("a1", "d7", "d4"):
            x = v[nm]
            print(f"   {nm}: J {x['J']:.2f} elig {x['eligible']} shape {x['shape']} N max "
                  f"{x['n_max_lat']:.1f} ({x['n_max_rows_inside']}) trop {x['trop_net_cre']:.1f} "
                  f"SO {x['so_net_cre']:.1f} LWP45-65S {x['lwp_45_65S']:.1f}")
    print(f"qualifying on d7's state at T21 and T42: {len(both)}")
    print("r1:", json.dumps(out["r1"], indent=1, default=float))
    print("r2:", json.dumps(out["r2"], indent=1, default=float))
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, 2, figsize=(13, 5), sharey=False)
        for ax, s, title in ((axs[0], D7STATE, "T21 state r10_h07_t085_pt"),
                             (axs[1], "t42_d7", "T42 state t42_d7")):
            sets = S[s]
            x = [e["trop_net_cre"] for e in sets[1:]]
            y = [e["J"] for e in sets[1:]]
            ax.scatter(x, y, s=5, c="0.75", label="all sets")
            el = [e for e in sets[1:] if e["eligible"]]
            ax.scatter([e["trop_net_cre"] for e in el], [e["J"] for e in el], s=8, c="tab:blue",
                       label="eligible")
            q = [e for e in el if e["shape"] and e["n_max_rows_inside"] >= 1]
            ax.scatter([e["trop_net_cre"] for e in q], [e["J"] for e in q], s=14,
                       c="tab:orange", label="eligible + shape")
            for nm, mk in (("d7", "*"), ("d4", "s"), ("a1", "^")):
                e = sets[names.index(nm)]
                ax.scatter(e["trop_net_cre"], e["J"], marker=mk, s=110, c="k", label=nm)
            if r1 is not None:
                e = sets[r1]
                ax.scatter(e["trop_net_cre"], e["J"], marker="o", s=160, facecolors="none",
                           edgecolors="r", linewidths=2, label="r1")
            ax.axvline(-14.4, color="tab:green", ls="--", label="CERES −14.4")
            ax.set_xlabel("20°S–20°N net CRE, offline [W m⁻²]")
            ax.set_ylabel("J (offline)")
            ax.set_title(title)
            ax.set_ylim(0, min(80, max(y) * 1.05))
            ax.legend(fontsize=7)
        fig.suptitle("P5 step 2b: dense offline screen, 1024 Latin-hypercube cloud sets")
        fig.tight_layout()
        fig.savefig(ROOT / a.png, dpi=110)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
