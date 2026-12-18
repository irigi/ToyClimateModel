"""Cloudy reference columns for the separate near-infrared cloud bands (`[radiation] cloud_nir_bands =
"separate"`; owner decision on questions 43, 46 and 47, ruling 1 and step 2). Writes the RRTMG fixture of the
column tests (`crates/toyclim-core/src/physics/radiation/testdata/cloud_bands_rrtmg.json`) and prints the model
beside RRTMG for both cloud keys and both shortwave forms.

Columns: moist adiabats on L26 under 200 K (`calibrate_radiation.moist_adiabat`), T_s 288 and 300 K, RH 0.8,
Earth air with 400 ppm CO2 and no ozone, cos zenith 0.5, 500 W m-2 on a horizontal surface, ocean albedo 0.06;
overcast layers (cover 1, so McICA has no sampling noise): a low liquid deck (LWP 50 or 150 g m-2 at sigma
0.85-0.92), a high ice cloud (IWP 20 g m-2 near sigma 0.3) and both together; r_liq 10 um, r_ice 30 um.

Reference, "with the same cloud": RRTMG_SW (climlab 0.9.2) given Slingo (1989) / Ebert & Curry (1992) optics
directly (inflgsw = 0), each RRTMG band the Slingo band it overlaps most (row R1 of
`tools/cloud_optics_cause.py`), under the Kurucz Sun or a blackbody imposed band by band (`redstar_sw.band_factors`).
Recorded beside it: RRTMG with its own cloud optics (R0). The quantity of the test is the cloud's change of the
reflected flux at the top, dR = R(cloudy) - R(clear) [W m-2].

    .rrtmg/bin/python -I tools/cloud_bands_columns.py [--procs 4] [--write-fixture]
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402
import cloud_optics_cause as co  # noqa: E402
import cloud_sw_sizing as cs  # noqa: E402
import redstar_sw as rs  # noqa: E402

FIXTURE = ROOT / "crates/toyclim-core/src/physics/radiation/testdata/cloud_bands_rrtmg.json"
STARS = [("Sun", None, 5772.0), ("3400 K", 3400.0, 3400.0), ("2600 K", 2600.0, 2600.0)]
CLOUDS = {
    "low liquid 50": {"low": 0.05},
    "low liquid 150": {"low": 0.15},
    "high ice 20": {"high": 0.02},
    "low 150 + high ice 20": {"low": 0.15, "high": 0.02},
}
CONFIGS = {
    # every key named: the defaults are "star_bands" and "separate" since 2026-12-18
    "two_term, combined": {"sw_form": "two_term", "cloud_nir_bands": "combined"},
    "two_term, separate": {"sw_form": "two_term", "cloud_nir_bands": "separate"},
    "star_bands, combined": {"sw_form": "star_bands", "cloud_nir_bands": "combined"},
    "star_bands, separate": {"sw_form": "star_bands", "cloud_nir_bands": "separate"},
}


def columns():
    half = cr.l26_half()
    out = []
    for ts in (288.0, 300.0):
        ps = 1e5 + 0.8 * 611.2 * np.exp(17.67 * (ts - 273.15) / (ts - 29.65))
        ph, t, q = cr.moist_adiabat(ts, ps, 0.8, half)
        sig = 0.5 * (ph[:-1] + ph[1:]) / ph[-1]
        n = len(t)
        low = [k for k in range(n) if 0.85 <= sig[k] <= 0.92]
        high = [int(np.argmin(abs(sig - 0.3)))]
        for name, cl in CLOUDS.items():
            frac, lwp, iwp = np.zeros(n), np.zeros(n), np.zeros(n)
            if "low" in cl:
                for k in low:
                    frac[k] = 1.0
                    lwp[k] = cl["low"] / len(low)
            if "high" in cl:
                for k in high:
                    frac[k] = 1.0
                    iwp[k] = cl["high"] / len(high)
            out.append({"p_half": ph.tolist(), "t": t.tolist(), "q": q.tolist(), "ts": ts, "albedo": [0.06, 0.06],
                        "s0": 500.0, "mu0": 0.5, "co2_ppm": 400.0, "frac": frac.tolist(), "lwp": lwp.tolist(),
                        "iwp": iwp.tolist(), "cloud": np.concatenate([frac, lwp, iwp]).tolist(),
                        "gases": "earth_no_o3", "name": f"T_s {ts:.0f} K, {name}"})
    return out


def model(cols, t_eff, knobs):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm", "cloud")
    cc = [{**{k: c[k] for k in keep}, "t_eff": t_eff} for c in cols]
    clear = [{**c, "cloud": None} for c in cc]
    with tempfile.TemporaryDirectory() as tmp:
        kf, cf = pathlib.Path(tmp) / "k.toml", pathlib.Path(tmp) / "c.json"
        kf.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in knobs.items()))
        res = []
        for x in (cc, clear):
            cf.write_text(json.dumps(x))
            r = subprocess.run([str(cr.BIN), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                               capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
            res.append(json.loads(r.stdout))
    return [(a["sw_up_top"], b["sw_up_top"]) for a, b in zip(*res)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--write-fixture", action="store_true")
    a = ap.parse_args()
    cols = columns()
    fixture = {"columns": [{k: c[k] for k in ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm", "cloud")}
                           | {"t_eff": 5772.0} for c in cols], "names": [c["name"] for c in cols], "stars": []}
    summary = {}
    with Pool(a.procs) as pool:
        for name, t_ref, t_eff in STARS:
            bnd = rs.band_factors(t_ref).tolist()
            sets = co.per_band_sets(t_eff, "R1")
            r1 = pool.map(co.rrtmg_direct, [{**c, "sets": sets, "bnd": bnd} for c in cols])
            r0 = pool.map(cs.rrtmg, [{**c, "bnds": {"all": bnd}} for c in cols])
            ref = [u - uc for u, uc in r1]
            ref0 = [x["all"][0] - x["all"][1] for x in r0]
            fixture["stars"].append([name, t_eff, [[uc, u] for u, uc in r1]])
            print(f"\n{name}: dR = R(cloudy) - R(clear) at the top [W m-2]; R1 = RRTMG with Slingo/E&C per band "
                  f"(the reference), R0 = RRTMG's own optics")
            head = "".join(f"{k:>22s}" for k in CONFIGS)
            print(f"  {'column':34s}{'R1':>8s}{'R0':>8s}{head}")
            mods = {k: model(cols, t_eff, kn) for k, kn in CONFIGS.items()}
            for i, c in enumerate(cols):
                row = "".join(f"{mods[k][i][0] - mods[k][i][1]:10.2f} ({mods[k][i][0] - mods[k][i][1] - ref[i]:+7.2f})"
                              for k in CONFIGS)
                print(f"  {c['name']:34s}{ref[i]:8.2f}{ref0[i]:8.2f}{row}")
            rms = {k: float(np.sqrt(np.mean([(m[0] - m[1] - r) ** 2 for m, r in zip(mods[k], ref)]))) for k in CONFIGS}
            print("  rms error against R1: " + ", ".join(f"{k} {v:.2f}" for k, v in rms.items()))
            summary[name] = {"R1": ref, "R0": ref0, "rms": rms,
                             "model": {k: [m[0] - m[1] for m in v] for k, v in mods.items()}}
    out = ROOT / "out/q46/columns"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps({"names": [c["name"] for c in cols], **summary}, indent=1))
    if a.write_fixture:
        FIXTURE.write_text(json.dumps(fixture))
        print(f"\nwrote {FIXTURE}")


if __name__ == "__main__":
    main()
