#!/usr/bin/env python3
"""The second form of the evaporation of falling rain (`reevaporation_form = "ifs_cy41r2"`, question 146; equations, constants and
page numbers in crates/toyclim-core/src/physics/rain_evaporation_ifs.rs): expected loss and score of its three years, by the
method, rule, limits and control of tools/rain_evap_pair.py, which is called and not changed.

    python tools/rain_evap_general.py offline        # expected loss of falling rain, from the control year only
    python tools/rain_evap_general.py score RUN      # the rule of question 142 (ii) on years 2 and 3 of the test run

Output: out/water_budget/general_*.json (the files of the finished pair stay). Self-test: tools/test_rain_evap_general.py.
"""
import argparse
import math

import rain_evap_pair as pair  # first: it limits the threads
import water_budget as wb
import numpy as np

RD, RV, EPS = 287.04, 461.5, 287.04 / 461.5
GV, GF = math.gamma(2.835), math.gamma(4.67)


def sat(t, p, ice):
    """(e_sat, q_sat, dq_sat/dT) over liquid, or over ice below 273.16 K (IFS Cy41r2 eqs. 7.4, 7.5)."""
    a3, a4 = np.where(ice & (t < 273.16), 22.587, 17.502), np.where(ice & (t < 273.16), -0.7, 32.19)
    e = 611.21 * np.exp(a3 * (t - 273.16) / (t - a4))
    c = np.minimum(e, .5 * p)
    q = EPS * c / (p - (1 - EPS) * c)
    return e, q, np.where(e < .5 * p, q * a3 * (273.16 - a4) / (t - a4) ** 2 * (1 + (1 - EPS) * q / EPS), 0)


def rain_rate(flux, sw, esw, t, p):
    """Evaporation [kg/kg/s] of a local rain flux [kg m-2 s-1]: the integral of eq. 7.71 over the drops of eqs. 7.14-7.20."""
    rho, s = p / (RD * t), (t / 273) ** 1.5 * 393 / (t + 120)
    ab = pair.LV / (.024 * s * t) * (pair.LV / (RV * t) - 1) + RV * t * p / (2.21 * esw)
    lam = (.22 * math.pi / 6 * 1000 * 386.8 * rho ** -.5 * GF / np.maximum(flux, 1e-300)) ** (1 / 2.47)
    drops = .78 * lam ** .2 + .31 * .6 ** (1 / 3) * (386.8 / (1.717e-5 * s)) ** .5 * rho ** .25 * GV * lam ** -.635
    return np.where(flux > 0, 2 * math.pi * .22 * np.clip(1 - sw, 0, None) / (rho * ab) * drops, 0)


def fall(formed, t, q, p, dp, cloud, dt=pair.STEP, cover=None):
    """As pair.fall, for the second form. `cover`: a fixed precipitation fraction in place of eq. 7.65 (to see its weight)."""
    rain, snow, out = np.zeros(formed.shape[1:]), np.zeros(formed.shape[1:]), np.zeros(formed.shape)
    ps = dp.sum(0)
    frac, above = np.zeros(formed.shape[1:]), np.zeros(formed.shape[1:])
    for k in range(len(formed)):
        rain, snow = np.maximum(rain, 0), np.maximum(snow, 0)
        f, a, tk, pk, qk = rain + snow, np.clip(cloud[k], 0, 1), t[k], p[k], np.maximum(q[k], 0)
        ap = np.maximum(1 - (1 - frac) * (1 - np.maximum(a, above)) / (1 - np.minimum(above, 1 - 1e-6)), .1)
        if cover is not None:
            ap = np.maximum(a, cover)
        clear, open_ = np.maximum(ap - a, 0), np.maximum(1 - a, 1e-12)
        crit = np.minimum(.7 + .3 * clear / open_, 1)
        (ew, qw, dw), (_, qi, di) = sat(tk, pk, False), sat(tk, pk, True)
        room = lambda qs, d, l: np.clip((crit * qs - qk) / (dt * (1 + crit * l / wb.CP * d)), 0, None)  # noqa: E731
        rw, ri = np.where(rain > 0, room(qw, dw, pair.LV), 0), np.where(snow > 0, room(qi, di, pair.LV + pair.LF), 0)
        er = np.where(rw > 0, clear * rain_rate(rain / ap, qk * pk / (EPS + (1 - EPS) * qk) / ew, ew, tk, pk), 0)
        env = np.clip((qk - a * qi) / open_, 0, None)
        es = clear * 5.44e-4 * np.clip(qi - env, 0, None) * ((pk / ps) ** .5 * snow / ap / 5.09e-3) ** .5777
        es = np.where(ri > 0, np.minimum(es, ri), 0)
        tot = np.where(er + es > 0, er + es, 1)
        qs = wb.qsat(tk, pk)
        slope = (pair.LV + es / tot * pair.LF) / wb.CP * (wb.qsat(tk + .05, pk) - wb.qsat(tk - .05, pk)) / .1
        bound = np.minimum(np.maximum(rw, ri), np.clip(qs - qk, 0, None) / (dt * (1 + slope)))
        m = np.minimum(bound / tot, 1) * dp[k] / wb.G
        er, es = np.minimum(er * m, rain), np.minimum(es * m, snow)
        out[k] = er + es
        lost = np.where(f > 0, (er + es) / np.where(f > 0, f, 1), 0)
        frac, above = np.where(f > 0, np.maximum(ap - clear * lost, .1), np.maximum(a, .1)), a
        new = np.clip((273.15 - tk) / 20, 0, 1)
        rain, snow = rain - er + (1 - new) * formed[k], snow - es + new * formed[k]
        warm = tk > 273.15
        rain, snow = np.where(warm, rain + snow, rain), np.where(warm, 0, snow)
    return out


def under_own_name(run):
    """Calls the pair's code with its JSON written as general_*.json."""
    dump = wb.dump
    wb.dump = lambda d, name: dump(d, name.replace("pair_", "general_"))
    try:
        run()
    finally:
        wb.dump = dump


def offline():
    first = pair.fall
    try:
        print('second form; "no cloud factor" here: no cloud at all, so rain in a tenth of each cell')
        pair.fall = fall
        under_own_name(pair.offline)
        print("\nfor its weight only: rain over the whole cell in place of eq. 7.65")
        pair.fall = lambda *a: fall(*a, cover=1.0)
        dump, wb.dump = wb.dump, lambda d, name: None
        try:
            pair.offline()
        finally:
            wb.dump = dump
    finally:
        pair.fall = first


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("offline")
    s.add_parser("score").add_argument("run")
    o = a.parse_args()
    if o.cmd == "offline":
        offline()
    else:
        under_own_name(lambda: pair.score(o.run, [8, 9]))


if __name__ == "__main__":
    main()
