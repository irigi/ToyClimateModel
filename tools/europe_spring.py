#!/usr/bin/env python3
"""Why does Europe evaporate so much in spring? (question 292, part 4; docs/plans/plant-resistance-year.md)
Saved gate year only. The wet-surface demand is split by the linear energy balance with the saved net radiation:
E_w = z/(1+z) Rn (energy) + the rest (what the dry and warm air adds). z = L/c_p dq_s/dT.

    europe_spring.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surface_heat_split as sh  # noqa: E402

LV, CP = 2.5e6, 1004.64


def main():
    ref, m = sh.land_ref(), sh.land_state("gate")
    lat, lon = sh.latlon()
    LA, LO = np.meshgrid(lat, (lon + 180) % 360 - 180, indexing="ij")
    A = sh.weights()
    _, s, n, w, e = next(b for b in sh.BOXES if b[0] == "Europe")
    k = (sh.static("gate", "land") >= 0.99) & (ref["cov"].mean(0) > 0.5) & np.isfinite(ref["le"].mean(0)) & (LA >= s) & (LA <= n) & (LO >= w) & (LO <= e)
    M = lambda x: (x[:, k] * A[k]).sum(1) / A[k].sum()
    ts, tas, ps, q = (sh.clim("gate", v) for v in ("ts", "tas", "ps", "huss"))
    z = (sh.qsat(ts + 0.5, ps) - sh.qsat(ts - 0.5, ps)) * LV / CP
    ft = [(d, np.load(f).astype(float)) for d, f in sh.field_times("gate", "mrso")]
    mo = np.minimum(np.searchsorted(np.cumsum([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]), np.array([d for d, _ in ft]) % 365.25, side="right"), 11)
    at = lambda f: np.array([np.mean([f(x) for (_, x), i in zip(ft, mo) if i == j], 0) for j in range(12)])
    beta, full = at(lambda x: np.clip(x / 112.5, 0, 1)), at(lambda x: x >= 112.5)
    f = beta * (1 + z) / (1 + z * beta)
    demand = np.where(f > 1e-4, m["le"] / np.maximum(f, 1e-4), 0)
    energy = z / (1 + z) * m["rn"]
    rows = [("evaporation, model", M(m["le"])), ("evaporation, X-BASE", M(ref["le"])), ("net radiation, model", M(m["rn"])), ("net radiation, CERES", M(ref["rn"])),
            ("sensible heat, model", M(m["h"])), ("  Rn - LE, reference", M(ref["rn"] - ref["le"])), ("wet demand E_w", M(demand)), ("  of it energy", M(energy)), ("  of it air", M(demand - energy)),
            ("rain + snow, model", M(m["p"])), ("rain + snow, GPCP", M(ref["p"])), ("snowfall, model", M(sh.clim("gate", "prsn") * LV)), ("runoff, model", M(sh.clim("gate", "mrro") * LV)),
            ("soil water kg m-2", M(m["w"])), ("beta x 100", 100 * M(beta)), ("% of samples beta=1", 100 * M(full)), ("snow kg m-2", M(m["snw"])),
            ("10 m wind x 10", 10 * M(sh.clim("gate", "sfcwind"))), ("ts - 273.15", M(ts) - 273.15), ("tas - 273.15", M(tas) - 273.15), ("rel. humidity 2 m %", 100 * M(q / sh.qsat(tas, ps)))]
    t = np.load("/home/blue-whale/Projects/ToyClimateModel/reference/derived/t42/tas.npy").astype(float)
    if t.shape == ts.shape:
        rows.append(("tas, reference file", M(t) - (273.15 if t.max() > 150 else 0)))
    print(f"Europe, {k.sum()} land cells, W m-2 unless named\n{'':22s} " + " ".join(f"{x:>6s}" for x in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()))
    for name, v in rows:
        print(f"{name:22s} " + " ".join(f"{x:6.1f}" for x in v))


if __name__ == "__main__":
    main()
