"""Question 56, step 5: score the T42 runs of the Earth retuning by sections 3-5 and 7 of the rule (docs/tuning.md,
"Earth retuning with both shortwave keys: the rule"), years 2 to the last, beside the present default on the same window.

Per run: rain, net TOA, albedo, OLR, SW and LW CRE, D_SW (global and 20°S-20°N), C_SW and the compensation K_SW, J and
E1-E8, P5 rows passed, H1 (the P5 energy rows and filters, `tools/p5_score.py`), H2 (|D_SW| <= the default's), H3 (run
health: the record in meta.json read as `tools/scorecard.py` does; no "fail" row, no NaN), N1 (net TOA -1.98 to +4.02);
the screen's estimates (`out/q56/screen_new.json`) beside the measured values; each scored year: J by
`tools/q56_years.py` (J of the run + the snapshot difference between the year and both years) and the globals by the
same difference in `diagnostics.csv` (5-daily; the absolute snapshot values are biased, see q56_years.py). Rows per year
are not counted (they need the 6-hourly maps). A run in RUNS without a restart folder is reported as failing H3. Then the winner by section 7.

    .venv/bin/python -I tools/q56_score.py --out out/q56/score
"""
import argparse
import contextlib
import csv
import io
import json
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import p5_score  # noqa: E402
import scorecard  # noqa: E402

RUNS = {"default": "out/q53/t42_default", "base_new": "out/q56/t42_base_new", "x784": "out/q56/t42_cand_x784",
        "x81": "out/q56/t42_cand_x81", "x527": "out/q56/t42_cand_x527", "x804": "out/q56/t42_cand_x804"}
CANDS = ("x784", "x81", "x527", "x804")
CERES_NET = 1.02
Y = 365.25 * 86400
KEYS = ("rh_crit_surface", "rh_crit_upper", "water_ratio", "water_max", "conv_coef", "conv_max", "lts_intercept")


def energy(path, out):
    j = out / f"energy_{pathlib.Path(path).name}.json"
    src = ROOT / path / "meta.json"
    if not j.exists() or j.stat().st_mtime < src.stat().st_mtime:
        subprocess.run([sys.executable, "-I", str(ROOT / "tools/energy_diag.py"), str(ROOT / path), "--json", str(j)],
                       check=True, capture_output=True)
    return json.loads(j.read_text())


def diag_year(path, lo, hi):
    rows = [r for r in csv.DictReader(open(ROOT / path / "diagnostics.csv")) if lo * Y <= float(r["time_s"]) < hi * Y]
    if not rows:
        raise SystemExit(f"{path}: no diagnostics between years {lo} and {hi}")
    a = lambda k: sum(float(r[k]) for r in rows) / len(rows)  # noqa: E731
    asr, olr = a("asr"), a("olr")
    return {"P": (a("precip_conv") + a("precip_ls") + (a("precip_evap") if "precip_evap" in rows[0] else 0)) * 86400, "net_toa": asr - olr, "albedo": 1 - asr / a("rsdt"),
            "olr": olr, "sw_cre": asr - a("asr_cs"), "lw_cre": a("olr_cs") - olr}


def run_defaults(path, qs):
    """The cloud-knob defaults of the binary that made the run (knobs not in its case file): x81 if its commit
    contains the default change of 2026-12-18, else the P5 freeze."""
    h = json.loads((ROOT / path / "meta.json").read_text()).get("git_hash", "").split("-")[0]
    new = h and subprocess.run(["git", "merge-base", "--is-ancestor", qs.DEFAULTS_X81_COMMIT, h], cwd=ROOT,
                               capture_output=True).returncode == 0
    return qs.DEFAULTS_X81 if new else qs.PRESENT


def health(path):
    meta = json.loads((ROOT / path / "meta.json").read_text())
    if not meta.get("run_health") and (ROOT / path / "run_health.json").exists():
        meta["run_health"] = json.loads((ROOT / path / "run_health.json").read_text())
    rows = scorecard.health_rows(meta)
    nan = any("nan" in str(v).lower() for _, _, v in rows)
    return rows, bool(rows) and not nan and all(s != "fail" for _, s, _ in rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--run", action="append", metavar="NAME=PATH",
                    help="score these runs instead of the step-5 set; the first is the reference ('default' in the "
                         "output), the others are candidates (e.g. the gate run against path N)")
    a = ap.parse_args()
    global RUNS, CANDS
    if a.run:
        pairs = [x.split("=", 1) for x in a.run]
        RUNS = {"default" if i == 0 else n: p for i, (n, p) in enumerate(pairs)}
        CANDS = tuple(n for n, _ in pairs[1:])
    a.out.mkdir(parents=True, exist_ok=True)
    years = a.out / "years"
    runs = {n: p for n, p in RUNS.items() if (ROOT / p / "restart").exists()}
    missing = [n for n in RUNS if n not in runs]  # crashed, aborted or unfinished: H3 fails (rule section 8)
    if "default" in missing:
        raise SystemExit("the default run has no restart folder")
    sys.path.insert(0, str(ROOT / "tools"))
    import q56_years
    wins = {n: q56_years.windows(ROOT / p) for n, p in runs.items()}
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/q56_years.py"), *[str(ROOT / p) for p in runs.values()],
                    "--out", str(years)], check=True, capture_output=True)
    args = [f"{n}={ROOT / p}" for n, p in runs.items()]
    for n, p in runs.items():
        nm = pathlib.Path(p).name
        args += [f"{n}@{t}={years / f'{nm}_{t}'}" for t, _ in wins[n]]
    with contextlib.redirect_stdout(io.StringIO()):
        sys.argv = ["p5_score.py", *args, "--base", "default", "--json", str(a.out / "p5_all.json"),
                    "--md", str(a.out / "p5_all.md")]
        p5_score.main()
    sc = json.loads((a.out / "p5_all.json").read_text())
    scr = {e["name"]: e for e in json.loads((ROOT / "out/q56/screen_new.json").read_text())["sets"]}
    en0 = energy(runs["default"], a.out)
    d0 = abs(en0["global"]["cre_sw"])
    res = {}
    for n, p in runs.items():
        s, en = sc[n], energy(p, a.out)
        g, t = en["global"], en["bands"]["20S-20N"]["mean"]
        hrows, h3 = health(p)
        csw, dsw = g["clear_sw_refl"], g["cre_sw"]
        r = {"P": s["precip"], "net_toa": s["p4"]["net_toa"], "albedo": s["p4"]["albedo"], "olr": s["p4"]["olr"],
             "sw_cre": s["p4"]["sw_cre"], "lw_cre": s["p4"]["lw_cre"], "d_sw": dsw, "d_sw_trop": t["cre_sw"],
             "c_sw": csw, "k_sw": min(abs(csw), abs(dsw)) if csw * dsw < 0 else 0.0,
             "c_lw": g["clear_olr"], "d_lw": g["cre_lw"],
             "k_lw": min(abs(g["clear_olr"]), abs(g["cre_lw"])) if g["clear_olr"] * g["cre_lw"] < 0 else 0.0,
             "J": s["J"], "E": s["E"], "rows": s["p5_count"], "rows_pass": s["p5_pass"], "rows_value": s["p5_value"],
             "filters": {**s["filters"], "shape": bool(s["p4"]["shape"])},
             "h1": bool(s["eligible"] and s["p4"]["shape"]), "h2": bool(abs(dsw) <= d0), "h3": h3,
             "health": hrows, "n1": bool(abs(s["p4"]["net_toa"] - CERES_NET) <= 3.0), "lost": s.get("lost", [])}
        r["eligible"] = r["h1"] and r["h2"] and r["h3"]
        dy = {t: diag_year(p, min(ys) - 1, max(ys)) for t, ys in wins[n]}
        clim = {"P": r["P"], "net_toa": r["net_toa"], "albedo": r["albedo"], "olr": r["olr"], "sw_cre": r["sw_cre"],
                "lw_cre": r["lw_cre"]}
        r["years"] = [t for t, _ in wins[n] if t != "yall"]
        for y in r["years"]:
            r[y] = {k: clim[k] + dy[y][k] - dy["yall"][k] for k in clim}
            r[y]["J"] = s["J"] + sc[f"{n}@{y}"]["J"] - sc[f"{n}@yall"]["J"]
        r["j_spread"] = max(r[y]["J"] for y in r["years"]) - min(r[y]["J"] for y in r["years"])
        cl = json.loads((ROOT / p / "meta.json").read_text())["config"]["physics"]["clouds"]
        r["knobs"] = {k: cl[k] for k in KEYS if k in cl}
        sname = {"base_new": "own_new"}.get(n, n)
        if sname in scr:
            e = scr[sname]
            r["screen"] = {"P_est": e["p_est"], "net_toa": e["net_toa"], "albedo": e["albedo"], "J": e["J"],
                           "d_sw": e["d_sw"], "knobs": e["knobs"]}
        res[n] = r
    for n in missing:
        res[n] = {"missing": True, "eligible": False, "h1": False, "h2": False, "h3": False, "n1": False}
    # section 7
    elig = [n for n in CANDS if n in res and res[n]["eligible"]]
    winner, why = None, "no candidate is eligible (H1, H2 and H3 online)"
    if elig:
        key = lambda n: (-res[n]["rows"], not res[n]["n1"], res[n]["J"])  # noqa: E731
        order = sorted(elig, key=key)
        winner, why = order[0], "most rows, then N1, then lowest J"
        lead = order[0]
        same = [x for x in order if (res[x]["rows"], res[x]["n1"]) == (res[lead]["rows"], res[lead]["n1"])]
        spread = max(res[x]["j_spread"] for x in same)
        tied = [x for x in same if res[x]["J"] - res[lead]["J"] < spread]
        if len(tied) > 1:  # rule 7.3: within the year noise, the set nearest the present knobs (section 6 scaling)
            import q53_screen as qs
            x0 = qs.scaled(qs.PRESENT)
            dist = {}
            for x in tied:
                k = {**dict(zip(KEYS, run_defaults(RUNS[x], qs))), **res[x]["knobs"]}
                dist[x] = float(max(abs(v) for v in qs.scaled(tuple(k[q] for q in KEYS) + (True,)) - x0))
            winner = min(tied, key=lambda x: dist[x])
            why = (f"{', '.join(tied)} within the year spread {spread:.2f} of the lowest J: the one nearest the present "
                   f"knobs (distances {', '.join(f'{x} {dist[x]:.3f}' for x in tied)})")
    out = {"runs": res, "eligible": elig, "winner": winner, "why": why, "default_abs_d_sw": d0}
    if winner:
        w, d = res[winner], res["default"]
        out["rows_lost"] = [{"row": k, "default": d["rows_value"][i], "winner": w["rows_value"][i]}
                            for i, k in enumerate(p5_score.p5_rows.SHORT)
                            if d["rows_pass"][i] and not w["rows_pass"][i] and not k.startswith("cost")]
        out["E_worse"] = [{"E": k, "default": d["E"][k], "winner": w["E"][k]} for k in d["E"] if w["E"][k] > d["E"][k]]
    (a.out / "q56_score.json").write_text(json.dumps(out, indent=1, default=str))
    f = lambda x, s="{:.2f}": "—" if x is None else s.format(x)  # noqa: E731
    lines = ["| run | P (screen est.) | net TOA (screen) | albedo | OLR | SW / LW CRE | D_SW glob / trop | C_SW, K_SW | J | "
             "rows | H1 | H2 | H3 | N1 | per year (y2, y3, …): P, net TOA, J |", "|" + "---|" * 15]
    for n, r in res.items():
        if r.get("missing"):
            lines.append(f"| {n} | no restart folder: crashed, aborted or unfinished |" + " |" * 8
                         + " no | no | no | no | |")
            continue
        sc_ = r.get("screen", {})
        lines.append(
            f"| {n} | {r['P']:.3f} ({f(sc_.get('P_est'), '{:.3f}')}) | {r['net_toa']:+.2f} ({f(sc_.get('net_toa'), '{:+.2f}')}) "
            f"| {r['albedo']:.4f} | {r['olr']:.1f} | {r['sw_cre']:.1f} / {r['lw_cre']:+.1f} | {r['d_sw']:+.2f} / "
            f"{r['d_sw_trop']:+.2f} | {r['c_sw']:+.2f}, {r['k_sw']:.2f} | {r['J']:.2f} | {r['rows']} / 19 | "
            f"{'yes' if r['h1'] else 'no (' + ', '.join(k for k, v in r['filters'].items() if not v) + ')'} | "
            f"{'yes' if r['h2'] else 'no'} | {'yes' if r['h3'] else 'no'} | {'yes' if r['n1'] else 'no'} | "
            + "; ".join(f"{y}: {r[y]['P']:.3f}, {r[y]['net_toa']:+.2f}, {r[y]['J']:.2f}" for y in r["years"]) + " |")
    lines += ["", f"Eligible: {', '.join(elig) or 'none'}. Winner: {winner or 'none'} ({why})."]
    if winner:
        lines.append("Rows lost against the default (cost row left out): " + (
            "; ".join(f"{x['row']} (default {x['default']}, winner {x['winner']})" for x in out["rows_lost"]) or "none"))
        lines.append("E terms worse than the default: " + (
            "; ".join(f"{x['E']} {x['default']:.2f} -> {x['winner']:.2f}" for x in out["E_worse"]) or "none"))
    (a.out / "q56_score.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
