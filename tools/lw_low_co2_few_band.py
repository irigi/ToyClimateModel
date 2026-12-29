#!/usr/bin/env python3
"""INFORMATION reading (question 395): the few-band longwave as it stands, on the columns, rows and limits of docs/plans/longwave-low-co2.md (section 8).

    .rrtmg/bin/python -I tools/lw_low_co2_few_band.py --forms DIR --ref DIR --program BINARY --out FILE     # once
    .rrtmg/bin/python -I tools/lw_low_co2_few_band.py --ref DIR --trial                                      # the tool on RRTMG itself: no row above, no difference

--forms: checkout with the few-band tools and tables (branch longwave-ozone); read only, checked by sha256, nothing written there. No form is
changed or fitted, no other column is opened. Its tables are not under the repository's licence and are not copied.
Vapour, CO2 and the nitrogen of the air; no methane, nitrous oxide or ozone. CO2 as volume share of the dry air.
"""
import argparse, hashlib, json, pathlib, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_low_co2 as low  # noqa: E402

FORMS = {"54 terms": "lw_strengths_full54.json", "B1, 75 terms": "lw_strengths_fullB1.json"}
SHA = {
    "lw_strengths_full54.json": "14ebdd2ecd80060a86bfee52744d71385aeacb7042c547b3b675d6c69c9fdc8f",
    "lw_strengths_fullB1.json": "0130e7e68231afe874e8ddc9808ff0237e5908a87ca6c44c857db9daf726bc65",
    "lw_b_form.py": "880ec8a68a7f59724a6ae5e6c0d8753102078fba8cf3f34e15188fd6e9a55d43",
    "lw_vapour_full.py": "6cdf546470a1bdb73402fcb3b92264de8c736101507e348651f18c82f95b6422",
    "lw_fewband.py": "2791a224ec6619a843068889e17ab0809f2ad99f31a119511c747d5a43fdafb4",
}
PROGRAM = "0bbd4eb39f085a0ded73f6a45b311635adc590eee1d68712bd657d0e805f002e"
CHORD = {0: 30, 10: 21, 50: 17, 100: 16, 180: 17, 280: 16, 348: 0}  # rows above the limit, the failed repair (longwave-low-co2-chord.txt)
LBL = {("i4", 0): 10.6, ("i6", 0): 7.5, ("i4", 348): 17.6, ("i6", 348): 12.8}  # line by line at sigma 0.053, K/day, mean column (section 4)
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def few_band(forms, strengths, cols, co2):
    """Net downward longwave at the half levels, OLR, down at the ground, as lw_low_co2.run gives them."""
    sys.path.insert(0, str(pathlib.Path(forms) / "tools"))
    import lw_b_form
    import lw_fewband as fb
    lw_b_form.use()
    a = lambda k: np.array([c[k] for c in cols], float)
    f = fb.Form(a("p_half"), a("t"), a("q"), a("ts"), a("gravity"), strengths).fluxes(None, co2 * 1e-6)
    return [(x[1] - x[0], float(x[0, 0]), float(x[1, -1])) for x in f]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("forms", "program", "out"):
        ap.add_argument("--" + x)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args()
    d = json.loads((pathlib.Path(a.ref) / "reference.json").read_text())
    lim, groups = json.loads(low.FROZEN.read_text()), d["columns"]
    if a.trial:
        forms = {"RRTMG itself": lambda n, c: d["rrtmg"][n][str(c)]}
    else:
        for f, s in SHA.items():
            if sha(pathlib.Path(a.forms) / "tools" / f) != s:
                sys.exit(f"{f} is not the frozen file")
        if sha(a.program) != PROGRAM:
            sys.exit("--program is not the named one")
        if pathlib.Path(a.out).exists():
            sys.exit(f"{a.out} exists: read once")
        forms = {k: (lambda n, c, s=s: few_band(a.forms, s, groups[n], c)) for k, s in FORMS.items()}
    lines = []

    def say(*x):
        lines.append(" ".join(map(str, x)))
        print(lines[-1], flush=True)
    counts, name = {}, lambda x: "%5.2f/%5.2f" % x
    for form, get in forms.items():
        got = {n: {c: get(n, c) for c in low.AMOUNTS} for n in groups}
        if not all(np.isfinite([*x[0], x[1], x[2]]).all() for n in got for f in got[n].values() for x in f):
            say(f"{form}: NOT FINITE in some column")
        res = {n: {c: low.score(got[n][c], d["rrtmg"][n][str(c)], groups[n]) for c in low.AMOUNTS} for n in groups}
        over = {c: [(n, r) for n in lim for r in lim[n] if not all(res[n][c][r][i] <= lim[n][r][i] + 1e-9 for i in (0, 1))] for c in low.LOW}
        counts[form] = {c: len(over[c]) for c in low.LOW}
        say(f"\n===== {form}: rms / largest; * = above the limit")
        for n in lim:
            say(f"\n{n} ({len(groups[n])} columns)   limit       " + " ".join(f"{c:>12}" for c in low.LOW))
            for r in lim[n]:
                say(f"{r:<14} {name(tuple(lim[n][r]))}   " + " ".join(name(res[n][c][r]) + ("* " if (n, r) in over[c] else "  ") for c in low.LOW))
        say("")
        for n in groups:
            o, q = (np.array([[x[1] for x in src(c)] for c in low.LOW]) for src in (lambda c: got[n][c], lambda c: d["rrtmg"][n][str(c)]))
            g, h = (np.array([[x[2] for x in src(c)] for c in low.LOW]) for src in (lambda c: got[n][c], lambda c: d["rrtmg"][n][str(c)]))
            say(f"{n}: 0 to 348 ppm, outgoing form {(o[-1] - o[0]).mean():.1f}, RRTMG {(q[-1] - q[0]).mean():.1f}; at the ground {(g[-1] - g[0]).mean():.1f}, {(h[-1] - h[0]).mean():.1f}; "
                f"columns where outgoing rises with CO2 in any step {int((np.diff(o, axis=0) > 1e-6).any(0).sum())}, RRTMG {int((np.diff(q, axis=0) > 0.02).any(0).sum())} of {len(groups[n])}")
        for (n, c), l in LBL.items():
            m = lambda src: -np.mean([low.heating(np.array(x[0]), y)[5] for x, y in zip(src, groups[n])])
            say(f"{n} sigma 0.053, {c} ppm: cooling form {m(got[n][c]):.2f}, RRTMG {m(d['rrtmg'][n][str(c)]):.2f}, line by line {l} K/day")
        if form == "54 terms":
            worst = 0.0
            for n in groups:
                for c in low.AMOUNTS:
                    p = low.run(a.program, groups[n], c, 'lw_form = "few_band"')
                    worst = max(worst, max(np.abs(np.array(x[0]) - np.array(y[0])).max() for x, y in zip(p, got[n][c])))
            say(f"the program's own 54 terms (lw_form = \"few_band\") against this: largest difference of a net flux {worst:.4f} W/m2")
    say("\nROWS ABOVE THE LIMIT, of", sum(map(len, lim.values())))
    say(f"{'':<16}" + " ".join(f"{c:>5}" for c in low.LOW))
    for k, v in {"today": low.FROZEN_COUNT | {348: 0}, "failed repair": CHORD, **counts}.items():
        say(f"{k:<16}" + " ".join(f"{v[c]:>5}" for c in low.LOW))
    if a.out and not a.trial:
        pathlib.Path(a.out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
