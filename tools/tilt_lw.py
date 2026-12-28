#!/usr/bin/env python3
"""Item 7, 54 degrees: clear-sky longwave of today's form and the 54-term form against line by line on saved columns.

    PY tools/tilt_lw.py columns OUT.npz RUN_C1 RUN_C2       saved states (every 8th longitude) and tilt_budget's monthly columns
    PY tools/tilt_lw.py lines COLS.npz TAB HITRAN DIR i/n   reference, one file per column, resumable
    PY tools/tilt_lw.py report COLS.npz DIR
    PY tools/tilt_lw.py known OURS.npz PLANET.npy TAB HITRAN  one Ben 1 column with a known answer

PY = .rrtmg/bin/python of the main folder. Plan and limits: docs/plans/investigation-dry-planet.md, section Q.
$TODAY_BIN: program of the 54 degree runs; $FORM_BIN: a program that knows `lw_form = "few_band"`."""
import json, os, pathlib, subprocess, sys, tempfile, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CO2 = 380.0
ERR = {"olr": 1.0, "down": 1.5}  # of the reference by the repair plan, moist air at 1 bar


def forms(ph, t, q, ts, co2, g, binary, knobs="", rgas=None):
    extra = {} if rgas is None else {"gas_constant": rgas}
    cols = [dict(p_half=a.tolist(), t=b.tolist(), q=c.tolist(), ts=float(d), albedo=[0.1, 0.1], s0=0.0, mu0=0.5, t_eff=5772.0, co2_ppm=co2, gravity=g, **extra)
            for a, b, c, d in zip(ph, t, q, ts)]
    with tempfile.TemporaryDirectory() as d:
        k, c = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        k.write_text(knobs)
        c.write_text(json.dumps(cols))
        r = json.loads(subprocess.run([binary, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, check=True,
                                      env={"RUST_LOG": "error", "RAYON_NUM_THREADS": "1"}).stdout)
    return np.array([[x["lw_up"][0], x["lw_down"][-1]] for x in r])


def columns(out, c1, c2):
    import tilt_budget as tb
    run = tb.Run(54.0, c2)
    run.load_restarts()
    rows = [j for j, x in enumerate(run.lat) if abs(x) >= 80 or abs(x) < 10]
    P = {k: [] for k in ("ph", "t", "q", "ts", "lat", "w", "kind", "month", "sample")}

    def put(ph, t, q, ts, j, kind, month, sample):
        for k, v in zip(P, (ph, t, q, ts, run.lat[j], run.w[j], kind, month, sample)):
            P[k].append(v)
    for s, r in enumerate((run.r0, run.r1)):
        ts = tb.emit_t(run, r)[0]
        for n, j in enumerate(rows):
            for i in range(run.nlon):
                put(run.half * r.ps[j, i], r.t[:, j, i], r.q[:, j, i], ts[j, i], j, s, 0, i % 8 == (3 * n + 4 * s) % 8)
    got = []

    def catch(_, cols):
        got.append(cols)
        return np.zeros(len(cols)), np.zeros(len(cols))
    real, tb.radiation = tb.radiation, catch
    tb.clear_months(run, None)
    tb.radiation = real
    for k, c in enumerate(got[0]):
        m, j = divmod(k, run.lat.size)
        if j in rows:
            local = (m + (6 if run.lat[j] < 0 else 0)) % 12 + 1
            put(np.array(c["p_half"]), np.array(c["t"]), np.array(c["q"]), c["ts"], j, 2, local, True)
    np.savez(out, g=run.g, **{k: np.array(v) for k, v in P.items()})
    print("columns", len(P["ts"]), "of them for the reference", int(np.sum(P["sample"])))


def lines(cols, tab, hitran, out, part):
    from lbl_columns2 import Columns
    i, n = map(int, part.split("/"))
    z = np.load(cols)
    z = {k: z[k] for k in z.files}
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R = Columns(tab, hitran)
    for k in np.nonzero(z["sample"])[0][i::n]:
        f = out / f"{k}.npz"
        if not f.exists():
            t0 = time.time()
            r = R.run(z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"]), {"a": dict(co2=CO2 * 1e-6)})
            np.savez(out / f"{k}.part.npz", iso=r["a_iso"], lev=r["a_lev"])
            (out / f"{k}.part.npz").rename(f)
            print(k, "%.0f s" % (time.time() - t0), flush=True)


def report(cols, out):
    from earth_dry_lw import inside, rrtmg
    z = np.load(cols)
    z = {k: z[k] for k in z.files}
    g, a = float(z["g"]), (z["ph"], z["t"], z["q"], z["ts"])
    today, new = os.environ["TODAY_BIN"], os.environ["FORM_BIN"]
    F = {"today": forms(*a, CO2, g, today), "54 terms": forms(*a, CO2, g, new, 'lw_form = "few_band"')}
    print("today's form, the two programs: largest difference %.4f W m-2" % np.abs(forms(*a, CO2, g, new) - F["today"]).max())
    u, d = rrtmg(*a, CO2, trace=False)
    F["RRTMG"] = np.stack([u[:, 0], d[:, -1]], 1)
    s = z["sample"].astype(bool)
    L = {x: np.full((len(s), 2), np.nan) for x in ("iso", "lev")}
    for k in np.nonzero(s)[0]:
        with np.load(pathlib.Path(out) / f"{k}.npz") as r:
            for x in L:
                L[x][k] = r[x][0, 0], r[x][1, -1]
    pw = (z["q"] * np.diff(z["ph"], axis=1)).sum(1) / g
    lat, kind, mon = z["lat"], z["kind"], z["month"]
    pole, eq, real = np.abs(lat) >= 80, np.abs(lat) < 10, kind < 2

    def mean(x, m):
        return np.average(x[m], axis=0, weights=z["w"][m])
    for n, m in (("saved columns", real & s), ("monthly estimates", ~real)):
        print(f"\nrange, {n}: T {z['t'][m].min():.1f} to {z['t'][m].max():.1f} K, ground {z['ts'][m].min():.1f} to {z['ts'][m].max():.1f} K; vapour {pw[m].min():.1f} to {pw[m].max():.1f} kg m-2, largest q {z['q'][m].max():.4f}; "
              f"layers below 150 K {(z['t'][m] < 150).sum()}, above 320 K {(z['t'][m] > 320).sum()} of {z['t'][m].size}; ps {z['ph'][m][:, -1].min() / 100:.0f} to {z['ph'][m][:, -1].max() / 100:.0f} hPa; mass inside RRTMG's tables, least {inside(z['ph'][m], z['t'][m]).min():.2f}")
    groups = [("saved: pole, north (end of winter)", real & s & pole & (lat > 0)), ("saved: pole, south (end of summer)", real & s & pole & (lat < 0)), ("saved: POLE, both", real & s & pole), ("saved: EQUATOR", real & s & eq),
              ("estimate: pole, summer (months 4, 5)", ~real & pole & np.isin(mon, (4, 5))), ("estimate: pole, winter (months 10, 11)", ~real & pole & np.isin(mon, (10, 11))),
              ("estimate: POLE, year", ~real & pole), ("estimate: EQUATOR, year", ~real & eq)]
    for q, name in enumerate(("OUTGOING LONGWAVE", "DOWN AT THE GROUND")):
        print(f"\n{name}, W m-2                    n  T_s     vapour | line by line (iso) | errors against it: today  54 terms  RRTMG  line by line with sloping layers")
        for n, m in groups:
            print(f"  {n:40s}{m.sum():4d} {mean(z['ts'], m):6.1f} {mean(pw, m):7.1f} | {mean(L['iso'], m)[q]:7.2f} | " + "  ".join("%+6.2f" % mean(F[f] - L["iso"], m)[q] for f in F) + "  %+6.2f" % mean(L["lev"] - L["iso"], m)[q])
        for n, x in (("saved", real & s), ("estimate, year", ~real)):
            P, E = x & pole, x & eq
            c = lambda v: mean(v, P)[q] - mean(v, E)[q]
            print(f"  POLE LESS EQUATOR, {n}: line by line {c(L['iso']):+.2f}; error of " + ", ".join(f"{f} {c(F[f] - L['iso']):+.2f} (against sloping layers {c(F[f] - L['lev']):+.2f}, against RRTMG {c(F[f] - F['RRTMG']):+.2f})" for f in ("today", "54 terms")))
            if n == "saved":
                for st in (0, 1):
                    k = kind == st
                    print(f"    state {st + 1}: today {mean(F['today'] - L['iso'], P & k)[q] - mean(F['today'] - L['iso'], E & k)[q]:+.2f}, 54 terms {mean(F['54 terms'] - L['iso'], P & k)[q] - mean(F['54 terms'] - L['iso'], E & k)[q]:+.2f}")
                full = lambda v: (mean(v, real & pole) - mean(v, real & eq))[q]
                print(f"    sampling: today's flux, pole less equator, sampled {c(F['today']):+.2f}, all longitudes {full(F['today']):+.2f}; today less RRTMG sampled {c(F['today'] - F['RRTMG']):+.2f}, all {full(F['today'] - F['RRTMG']):+.2f}")


def known(ours, planet, tab, hitran):
    from lbl_columns2 import Columns
    z, x = np.load(ours), np.load(planet)[0]
    c, f = int(x[0]), x[4:].reshape(7, 27)
    ph, t, ts = z["all_ph"][c], z["all_t"][c], z["all_ts"][c]
    assert abs(ts - x[1]) < 1e-6
    r = Columns(tab, hitran).run(ph, t, 0 * t, float(ts), 9.12, {"a": dict(co2=4e-4)})["a_iso"]
    print(f"Ben 1, cell {c}, T_s {ts:.1f} K. Recorded reference: OLR {f[3][0]:.2f}, down {f[4][-1]:.2f}; this one: {r[0, 0]:.2f}, {r[1, -1]:.2f}")
    for n, b, k in (("today, run's program", os.environ["TODAY_BIN"], ""), ("today", os.environ["FORM_BIN"], ""), ("54 terms", os.environ["FORM_BIN"], 'lw_form = "few_band"')):
        v = forms([ph], [t], [0 * t], [ts], 400.0, 9.12, b, k, 296.73527580164847)[0]
        print(f"  {n:22s} error OLR {v[0] - f[3][0]:+.2f}, down {v[1] - f[4][-1]:+.2f}")


if __name__ == "__main__":
    {"columns": columns, "lines": lines, "report": report, "known": known}[sys.argv[1]](*sys.argv[2:])
