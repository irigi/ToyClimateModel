"""Land evaporation with the vegetation off and on, from saved climatologies (question 290; docs/plans/vegetation-tuning-reading.md).

Reads only. Pure land cells (land fraction >= 0.99, north of 60 S, X-BASE coverage), W m-2, year means. The runs did
not save the sensible heat, so no evaporative fraction can be formed; latent heat over rain is printed instead.
Usage: vegetation_evaporation.py SURFACE_HEAT_SPLIT_DIR (the folder that holds tools/surface_heat_split.py)
"""
import sys

import numpy as np

sys.path.insert(0, f"{sys.argv[1]}/tools")
import surface_heat_split as s  # noqa: E402

PV = "/home/blue-whale/Projects/tcm-wt-veg/out/pv"
RUNS = {
    "off, gate years 2-6": "/home/blue-whale/Projects/ToyClimateModel/out/q56/t42_gate_x81",
    "on, year 5 (after jump 1)": f"{PV}/t42_veg_year5",
    "on, years 11-14 (jumps 4, 5)": f"{PV}/t42_acc_s4",
}


def main():
    ref = s.land_ref()
    lat, lon = s.latlon()
    lon = (lon + 180) % 360 - 180
    A = s.weights()
    ok = (s.static("gate", "land") >= 0.99) & (ref["cov"].mean(0) > 0.5) & (lat > -60)[:, None] & np.isfinite(ref["le"].mean(0))
    box = {n: ok & ((lat >= a) & (lat <= b))[:, None] & ((lon >= w) & (lon <= e))[None] for n, a, b, w, e in s.BOXES}
    get = lambda d, v: np.load(f"{d}/climatology/monthly_{v}.npy").astype(float)
    on = RUNS["on, years 11-14 (jumps 4, 5)"]
    f, v = (get(on, x).mean(0) for x in ("treefrac", "vegfrac"))
    reg = {"all land": ok, "north of 50 N": ok & (lat > 50)[:, None], "forest (f >= 0.5)": ok & (f >= 0.5), "grass": ok & (f < 0.5) & (v >= 0.2), "bare (v < 0.2)": ok & (f < 0.5) & (v < 0.2), **box}
    M = lambda q, k: float(np.average(q[k], weights=A[k])) if k.any() else np.nan
    le = np.minimum(ref["le"].mean(0), ref["p"].mean(0))
    print(f"{'reference':32s} " + " ".join(f"{n[:13]:>13s}" for n in reg))
    print(f"{'cells':32s} " + " ".join(f"{k.sum():13d}" for k in reg.values()))
    print(f"{'X-BASE LE':32s} " + " ".join(f"{M(le, k):13.1f}" for k in reg.values()))
    print(f"{'GPCP rain':32s} " + " ".join(f"{M(ref['p'].mean(0), k):13.1f}" for k in reg.values()))
    for name, d in RUNS.items():
        e, p, w = get(d, "lhf").mean(0), get(d, "precip").mean(0) * s.LV, get(d, "mrso").mean(0)
        asr, olr = get(d, "asr").mean(0), get(d, "olr").mean(0)
        for t, q in (("LE", e), ("rain", p), ("soil water", w), ("absorbed sun, top", asr), ("outgoing longwave", olr)):
            print(f"{name[:14]:14s} {t:17s} " + " ".join(f"{M(q, k):13.1f}" for k in reg.values()))
        print(f"{name[:14]:14s} {'LE / rain':17s} " + " ".join(f"{M(e, k) / M(p, k):13.2f}" for k in reg.values()))


main()
