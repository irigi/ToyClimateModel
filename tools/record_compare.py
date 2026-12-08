"""Record runs of the owner decision of 2026-12-08 against the control over the same years.

    .venv/bin/python -I tools/record_compare.py --control out/humid/t21/budget out/humid/t21/<run> ... \
        --out <dir> [--fig <png>]

The control is t21_gate_a over years 1-3 (out/humid/t21/budget: gate A with the bitwise-neutral
moisture budget), so every run is compared over the same climatology window (years 2-3).
Per run, and its difference from the control:
- net TOA [W m-2] from the time integral `cum_toa_net` (diagnostics.csv) over years 2-3, and per year;
- the energy split of tools/energy_diag.py against CERES EBAF (insolation, clear-sky SW, SW cloud,
  clear-sky OLR, LW cloud; climatology maps of years 2-3);
- global means of the climatology maps: OLR, clear-sky OLR, ASR, precipitable water `pw`,
  precipitation, cloud cover, by band for pw;
- temperature [K] against NCEP/NCAR R1 1991-2020 at 300-10 hPa by latitude band: monthly means of
  the 5-day snapshots of years 2-3 interpolated in ln p to the R1 levels, nearest R1 point, every
  2nd longitude (the method of tools/state_bias.py);
- run health: Courant maximum, steps above 0.8, the abort count, and the energy / water closure.
"""

import argparse
import csv
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import radiation_attrib as ra  # noqa: E402
import clear_sky_reference as cr  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
YEAR = ra.YEAR
BANDS = ra.BANDS
G_AREA = 4.0 * np.pi * 6.371e6 ** 2
WIN = [2, 3]  # first and last model year compared (--years; default 2-3)


def net_toa(run):
    rows = list(csv.DictReader(open(pathlib.Path(run) / "diagnostics.csv")))
    t = np.array([float(r["time_s"]) for r in rows])
    c = np.array([float(r["cum_toa_net"]) for r in rows])
    meta = json.loads((pathlib.Path(run) / "meta.json").read_text())
    a = float(meta["config"].get("radius", 6.371e6)) if isinstance(meta.get("config"), dict) else 6.371e6
    area = 4.0 * np.pi * a * a

    def rate(t0, t1):
        i0, i1 = np.argmin(np.abs(t - t0)), np.argmin(np.abs(t - t1))
        return float((c[i1] - c[i0]) / (t[i1] - t[i0]) / area)

    a0, a1 = WIN
    out = {"window": rate((a0 - 1) * YEAR, a1 * YEAR)}
    for y in range(a0, a1 + 1):
        out[f"y{y}"] = rate((y - 1) * YEAR, y * YEAR)
    return out


def energy_split(run, tmp):
    j = tmp / (pathlib.Path(run).name + "_energy.json")
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/energy_diag.py"), str(run), "--json", str(j)],
                   check=True, capture_output=True)
    return json.loads(j.read_text())


def maps(run):
    run = pathlib.Path(run)
    r = ra.Run(run)
    w = r.w
    out = {}
    for f in ("olr", "olr_cs", "asr", "asr_cs", "pw", "precip", "clt", "evap"):
        p = run / "climatology" / f"mean_{f}.npy"
        if p.exists():
            z = np.load(p).reshape(len(r.lat), -1).mean(1)
            out[f] = float((z * w).sum() / w.sum()) * (86400.0 if f in ("precip", "evap") else 1.0)
            if f == "pw":
                out["pw_bands"] = {b: float((z * w)[(r.lat >= lo) & (r.lat < hi)].sum()
                                            / w[(r.lat >= lo) & (r.lat < hi)].sum()) for b, lo, hi in BANDS}
    return out


def t_bias(run, stride=2):
    r = ra.Run(run)
    steps = [s for s in r.steps if (WIN[0] - 1) * YEAR - 1 <= s * r.dt <= WIN[1] * YEAR + 1]
    t1, la1, lo1, lev = cr.load("ncep_air_p", "air", "air.mon.ltm.1991-2020.nc")
    t1 = cr.kelvin(t1)
    keep = lev <= 300.0
    lev_k = lev[keep]
    lons = list(range(0, len(r.lon), stride))
    sig = 0.5 * (r.half[1:] + r.half[:-1])
    acc = np.zeros((12, len(lev_k), len(r.lat), len(lons)))
    cnt = np.zeros(12)
    lt = np.log(lev_k * 100.0)
    for s in steps:
        mo = int(((s * r.dt) % YEAR) / (YEAR / 12.0))
        t = r.f("t", s)[:, :, lons].astype(float)
        ps = r.f("ps", s)[:, lons].astype(float)
        lp = np.log(sig[:, None, None] * ps[None])
        for j in range(len(r.lat)):
            for i in range(len(lons)):
                acc[mo, :, j, i] += np.interp(lt, lp[:, j, i], t[:, j, i])  # above the surface everywhere
        cnt[mo] += 1
    acc /= cnt[:, None, None, None]
    ref = np.zeros_like(acc)
    for j in range(len(r.lat)):
        for ii, i in enumerate(lons):
            jn, inn = cr.nearest(la1, lo1, r.lat[j], r.lon[i])
            ref[:, :, j, ii] = t1[:, keep, jn, inn]
    d = (acc - ref).mean(axis=(0, 3))  # (lev, lat)
    out = {}
    for b, lo, hi in [("global", -91, 91)] + BANDS:
        sel = (r.lat >= lo) & (r.lat < hi)
        out[b] = {f"{p:.0f}": float((d[k] * r.w)[sel].sum() / r.w[sel].sum()) for k, p in enumerate(lev_k)}
    return out


def health(run):
    h = json.loads((pathlib.Path(run) / "run_health.json").read_text())
    c = h.get("closure", {})
    return {"courant_max": h["courant_max"]["value"], "steps_above_0.8": h["steps_above_warn"],
            "steps_above_1.0": h["steps_above_limit"], "energy_atm_W_m2": c.get("energy_atm_W_m2"),
            "water_atm_mm_day": c.get("water_atm_mm_day")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--control", required=True)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--years", type=int, nargs=2, default=[2, 3],
                    help="first and last model year of the window (default 2 3; the T42 gate: 2 6); the "
                         "climatology maps are the run's own window")
    a = ap.parse_args()
    WIN[:] = a.years
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for run in [a.control] + a.runs:
        name = pathlib.Path(run).name
        e = energy_split(run, out)
        res[name] = {"run": run, "net_toa": net_toa(run), "energy": e["global"], "maps": maps(run),
                     "t_bias_r1": t_bias(run), "health": health(run)}
        print(f"{name}: done", flush=True)
    c = pathlib.Path(a.control).name
    lines = []
    for name, v in res.items():
        if name == c:
            continue
        cv = res[c]
        lines.append(f"## {name} − {c} (years {WIN[0]}-{WIN[1]})")
        per_year = ", ".join(f"year {y} Δ {v['net_toa'][f'y{y}'] - cv['net_toa'][f'y{y}']:+.2f}"
                             for y in range(WIN[0], WIN[1] + 1))
        lines.append(f"net TOA (cum) {v['net_toa']['window']:+.2f} vs {cv['net_toa']['window']:+.2f}: "
                     f"Δ {v['net_toa']['window'] - cv['net_toa']['window']:+.2f} ({per_year})")
        lines.append("energy split Δ (model − CERES terms): " + ", ".join(
            f"{k} {v['energy'][k] - cv['energy'][k]:+.2f}" for k in v["energy"] if isinstance(v["energy"][k], float)))
        lines.append("maps Δ: " + ", ".join(f"{k} {v['maps'][k] - cv['maps'][k]:+.3f}" for k in v["maps"]
                                           if isinstance(v["maps"][k], float)))
        lines.append("pw bands: " + ", ".join(f"{b} {v['maps']['pw_bands'][b]:.2f} ({v['maps']['pw_bands'][b] - cv['maps']['pw_bands'][b]:+.2f})"
                                             for b in v["maps"]["pw_bands"]))
        for b in ["global"] + [x for x, _, _ in BANDS]:
            lines.append(f"T − R1 {b}: " + ", ".join(
                f"{p} {v['t_bias_r1'][b][p]:+.1f} ({v['t_bias_r1'][b][p] - cv['t_bias_r1'][b][p]:+.1f})"
                for p in v["t_bias_r1"][b]))
        lines.append(f"health: {v['health']}")
    lines.append(f"## control {c}: net TOA {res[c]['net_toa']}, maps {res[c]['maps']}, health {res[c]['health']}")
    for b in ["global"] + [x for x, _, _ in BANDS]:
        lines.append(f"control T − R1 {b}: " + ", ".join(f"{p} {res[c]['t_bias_r1'][b][p]:+.1f}" for p in res[c]["t_bias_r1"][b]))
    (out / "record_compare.json").write_text(json.dumps(res, indent=1))
    (out / "record_compare.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
