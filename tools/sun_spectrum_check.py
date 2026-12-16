"""Ruling 3 of the owner decision on questions 48-52: the Sun's errors with a tabulated spectrum, table unchanged.

The model (`toyclim radiation`, the present `star_bands` table, no refit) runs the reference columns of
tools/fit_sw_star_bands.py (RRTMG_SW per band, Kurucz Sun; T_s 250-330 K, 108 columns) twice: the Sun as a 5772 K
blackbody and the Sun given by `[star] spectrum` (a column key, as the 3-D model's). rms against RRTMG of the
reflected flux at the top, the downward flux at the surface and the flux absorbed above 500 hPa [W m-2].

Pass rule (owner, fixed before the measurement): reflected rms <= 4.52 and surface / aloft rms no more than 1.0
above the present 3.52 / 6.34.

    .rrtmg/bin/python -I tools/sun_spectrum_check.py [--spectrum cases/data/spectra/sun_tsis1_hsrs.txt] [--json out]
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402
import sw_hot_proposal as hp  # noqa: E402

RULE = {"reflected": 4.52, "surface": 3.52 + 1.0, "aloft": 6.34 + 1.0}


def run(cols, spectrum):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm")
    cs = [{**{k: v for k, v in c.items() if k in keep}, "t_eff": 5772.0} for c in cols]
    if spectrum:
        for c in cs:
            c["spectrum"] = str(spectrum)
    with tempfile.TemporaryDirectory() as tmp:
        kf, cf = pathlib.Path(tmp) / "knobs.toml", pathlib.Path(tmp) / "cols.json"
        kf.write_text('sw_form = "star_bands"\n')
        cf.write_text(json.dumps(cs))
        p = subprocess.run([str(cr.BIN), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                           capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
    return np.array([hp.triple(x, c) for x, c in zip(json.loads(p.stdout), cols)])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--spectrum", default=str(ROOT / "cases/data/spectra/sun_tsis1_hsrs.txt"))
    ap.add_argument("--cache", default=str(ROOT / "out/q39b/hot/per_band.npy"))
    ap.add_argument("--json")
    a = ap.parse_args()
    cols = hp.columns()
    pb = np.load(a.cache)
    sel = np.array([c["ts"] <= 330 for c in cols])
    cols = [c for c, s in zip(cols, sel) if s]
    pb = pb[:, sel, :]
    ref = np.einsum("b,bcx->cx", hp.star_shares(None), pb)  # Kurucz Sun, per unit flux
    s0 = np.array([c["s0"] for c in cols])[:, None]
    out = {"columns": len(cols), "rule": RULE}
    for name, spec in [("blackbody 5772 K", None), ("spectrum", a.spectrum)]:
        d = (run(cols, spec) - ref) * s0
        rms = np.sqrt(np.mean(d ** 2, axis=0))
        out[name] = {"rms": dict(zip(RULE, rms.round(4).tolist())), "mean": dict(zip(RULE, d.mean(0).round(4).tolist()))}
        print(f"{name:17s} rms reflected / surface / aloft {rms.round(2)}  mean {d.mean(0).round(2)}")
    r = out["spectrum"]["rms"]
    out["pass"] = {k: bool(r[k] <= RULE[k]) for k in RULE}
    print(f"pass rule ({len(cols)} columns): " + ", ".join(f"{k} {r[k]:.2f} <= {RULE[k]:.2f}: {out['pass'][k]}"
                                                         for k in RULE))
    print("PASS" if all(out["pass"].values()) else "FAIL")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
