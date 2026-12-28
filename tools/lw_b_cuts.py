#!/usr/bin/env python3
"""Cuts of the CO2 classes for the last longwave attempt (candidates B1 and B2, docs/plans/longwave-ozone.md, section 2), from SPECTRA ALONE.

    PY tools/lw_b_cuts.py TAB OUT.json

TAB: tables of tools/lbl_ref.py (the CO2 spectra of 500-850); lines and CO2 continuum as there. No column set is read or can be named here.
Error of a layout: transmission of CO2 alone over paths of 0.25 to 16 times 400 ppm at three states, weighted with the Planck function at 260 K,
rms over the 21 numbers [W m-2]. The layout with the smallest error is taken; candidate cuts and paths as in tools/lw_variants.py.
850-1250: classes of the whole interval. 500-580, 760-850: the frozen classes ("r8") stay, the largest is cut in two.
The vapour classes are those of docs/plans/lw-vapour-choice.txt (three classes; found there from spectra of made-up airs), copied and checked here."""
import datetime, itertools, json, pathlib, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lw_vapour_full as v
from lbl_ref import planck
from lw_fewband import BANDS
from lw_strengths import Spectra
from lw_variants import AER, CUTS, FIX, PATHS, STATES, bounds, gas, grid, split_error

WINDOW = {(850, 980): 3, (980, 1080): 3, (1080, 1250): 2}  # number of CO2 classes; section 2, point 1
INSIDE = ((500, 580), (760, 850))  # point 2


def flux(lo, hi):
    x = np.linspace(lo, hi, 400)
    return np.trapezoid(planck(x, v.TW), x)


def best(errors):
    r = {c: float(np.sqrt((e**2).mean())) for c, e in errors.items()}
    c = min(r, key=r.get)
    return c, r[c], errors[c]


def vapour_cuts():
    """Three-class cuts by interval from the committed list; both kinds of average must agree."""
    out = {}
    for s in (v.HERE.parent / "docs/plans/lw-vapour-choice.txt").read_text().splitlines():
        m = re.match(r"(own|mean)\s+(\d+)-\s*(\d+) .*\| 3: K \S+ e1 \S+ e2 \S+ cuts \[([^\]]*)\]", s)
        if m and (int(m[2]), int(m[3])) in WINDOW:
            out.setdefault((int(m[2]), int(m[3])), []).append([float(x) for x in m[4].split(",")])
    assert set(out) == set(WINDOW) and all(len(x) == 2 and x[0] == x[1] for x in out.values()), "the two kinds differ"
    return {k: x[0] for k, x in out.items()}


def main(tab, out):
    res, G, V3 = [], gas(), vapour_cuts()
    old = {(x["lo"], x["hi"]): x["cuts"] for x in json.load(open(v.HERE / "lw_strengths_full54.json")) if x["gas"] == "h2o"}
    for (lo, hi), n in WINDOW.items():
        nu = grid(lo, hi)
        w = planck(nu, v.TW)
        sp = [np.maximum(G.k(nu, t, p, 0.0).astype(float), 1e-40) for p, t in STATES]
        E = {m: best({c: split_error(sp, w / w.sum(), flux(lo, hi), c) for c in itertools.combinations(CUTS, m - 1)}) for m in (1, n)}
        res.append(dict(lo=lo, hi=hi, co2=list(E[n][0]), vapour_B1=V3[lo, hi], vapour_B2=old[lo, hi]))
        print("%4d-%d: CO2 in 1 class: rms %.3f W/m2; in %d: %.3f, cuts %s; vapour cuts B1 %s, B2 %s" % (lo, hi, E[1][1], n, E[n][1], E[n][0], V3[lo, hi], old[lo, hi]), flush=True)
    S = Spectra(tab, FIX / "hitran", AER)
    for lo, hi in INSIDE:
        share = [x["share"] for x in v.co2_classes(BANDS.index((lo, hi)))]
        big, start = int(np.argmax(share)), np.cumsum([0.0, *share])
        assert big == len(share) - 1, "the largest class is not the weakest"
        nu = S.R.nu[2][slice(*np.searchsorted(S.R.nu[2], [lo, hi]))]
        w = planck(nu, v.TW)
        sp = [S(lo, hi, p, t) for p, t in STATES]
        frozen = tuple(start[1:-1])
        E = {(): split_error(sp, w / w.sum(), flux(lo, hi), frozen)} | {(c,): split_error(sp, w / w.sum(), flux(lo, hi), (*frozen, start[big] + c * share[big])) for c in CUTS}
        c, r, e = best({k: x for k, x in E.items() if k})
        res.append(dict(lo=lo, hi=hi, largest_class=big, share=share[big], cut_of_largest=c[0]))
        print("%4d-%d: as frozen, %d classes: rms %.3f W/m2; largest (share %.3f) cut at %.2f of it: %.3f; error at 900 hPa by path %s -> %s" % (lo, hi, len(share), np.sqrt((E[()] ** 2).mean()), share[big], c[0], r, np.round(E[()][0], 2), np.round(e[0], 2)), flush=True)
    now = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    json.dump(dict(note="tools/lw_b_cuts.py; from spectra alone, no column read; docs/plans/longwave-ozone.md, section 2", written=now, cuts=res), open(out, "w"), indent=1)
    print("written", out, now)


if __name__ == "__main__":
    main(*sys.argv[1:3])
