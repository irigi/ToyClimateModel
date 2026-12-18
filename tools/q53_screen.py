#!/usr/bin/env python3
"""Offline cloud screen of the Earth retuning with both shortwave keys (owner decision on
questions 53-55; the rule is in docs/tuning.md, "Earth retuning with both shortwave keys").

    .venv/bin/python -I tools/q53_screen.py out/q53/t42_base_both --case cases/bench/q53/t42_base_both.toml \
        --score <p5_score json> --name NAME --energy <energy_diag json of the run> \
        --energy-default <energy_diag json of the present default> --exe <toyclim binary> [--sets 1024] \
        [--workers 12] [--json out.json] [--max-snaps N] [--check]

The physics and the bookkeeping are those of P5 step 2b (`tools/archive/p5_dense.py`), with:
- the model's radiation offline with the case's shortwave keys and star spectrum (`toyclim radiation`
  of the binary given by --exe, whose SHA-256 goes into the output; `sw_form`, `cloud_nir_bands` in the knobs, `spectrum` on every column);
- the present cloud set from the code (`physics/clouds/mod.rs`, P5 frozen), not the pre-P5 defaults;
- year 2 only (every second 5-day snapshot: 37), every 8th longitude at T42 by default;
- per set, beside the stage-C outputs: the SW cloud part of the error against CERES, D_SW, globally
  and for 20°S-20°N (the run's own `tools/energy_diag.py` value plus the offline change of the SW
  cloud effect), the offline change of the atmosphere's net radiative cooling,
  ΔQ = ΔOLR + ΔLW↓(surface) − ΔSW(absorbed in the atmosphere), T_s held, and from it the estimated
  precipitation P_est = P_run + ΔQ / 28.9 W m⁻² per mm/day (L_v ρ_w · 1 mm/day; sensible heat and
  storage held fixed: an approximation, ruled by the owner as the offline H1 precipitation value);
- offline eligibility: H1 (P4 criteria 1-2, cover ≥ 0.51, closures and map correlation from the run,
  2.4 ≤ P_est ≤ 3.4), H2 (|D_SW| ≤ the default's), the shape test; N1 (net TOA within ±3 of CERES
  +1.02) and the candidate choice of the rule (section 6).

`--check`: the run's own set only, absolute offline values against the online climatology (the rule's
check: albedo within 0.005, SW and LW cloud effect within 2 W m⁻²).
"""

import argparse
import hashlib
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
import tomllib
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "archive"))
import p5_dense as pd  # noqa: E402
import p5_offline as po  # noqa: E402
from q13_step1 import SEAS, Run  # noqa: E402
from q13_v4 import insolation, low_cover, rh_cloud, sigma_half, total_cover  # noqa: E402

G, RD = po.G, po.RD
KEYS = pd.KEYS
# The "present knobs" of questions 53-56: the P5 freeze (2026-12-03), the defaults until 2026-12-18 (now x81,
# DEFAULTS_X81 below); low_thickness 320 m on
PRESENT = (0.8236, 0.7941, 0.0233, 1.1655e-4, 0.1619, 0.4404, -0.3655, True)
# physics/clouds/mod.rs, DiagnosticClouds::new since 2026-12-18 (question 56; x81)
DEFAULTS_X81 = (0.9473738955755964, 0.8761819654197203, 0.04057426202681413, 0.00011013853443072603,
                0.18579130170456581, 0.5243114218124721, -0.5976315328184689, True)
DEFAULTS_X81_COMMIT = "c7d21f0"
CERES_NET = 1.02
LV_RHO = 28.9  # W m-2 per mm/day
SPEC = {}  # filled from the case in main(): knobs text and spectrum path


def case_radiation(case):
    c = tomllib.loads(pathlib.Path(case).read_text())
    r, st = c.get("radiation", {}), c.get("star", {})
    knobs = "".join(f"{k} = {json.dumps(r[k])}\n" for k in
                    ("ozone_tau", "ozone_p", "sw_form", "cloud_nir_bands") if k in r)
    return knobs, st.get("spectrum"), float(st.get("t_eff", 5772.0))


def radiate(cols, ref=False):
    """The model's radiation offline; ref: the binary and knobs the run itself had (--ref-exe, no --extra-knobs)."""
    with tempfile.TemporaryDirectory() as d:
        kf, cf = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
        kf.write_text(SPEC["knobs"] + ("" if ref else SPEC.get("extra", "")))
        cf.write_text(json.dumps(cols))
        env = dict(os.environ, RAYON_NUM_THREADS="1")
        r = subprocess.run([SPEC["ref_exe"] if ref else SPEC["exe"], "radiation", "--knobs", str(kf), "--columns", str(cf)],
                           capture_output=True, text=True, check=True, env=env, cwd=ROOT)
    return [(x["olr"], x["sw_up_top"], x["lw_down_sfc"], x["sw_atm"]) for x in json.loads(r.stdout)]


def do_snapshot(args):
    """`p5_dense.do_snapshot` with the case's radiation and two more outputs per set."""
    path, step, lon_stride, sets, cc0, spec = args
    SPEC.update(spec)
    run = Run(path)
    sh = sigma_half(run)
    month = run.month_of(step * run.dt)

    def ld(n):
        return np.load(run.path / "fields" / f"{n}_{step:06d}.npy").astype(float).reshape(
            -1, run.nlat, run.nlon)

    lons = np.arange(0, run.nlon, lon_stride)
    sel = lambda a: a[:, :, lons].reshape(a.shape[0], -1)  # noqa: E731
    cl, cls, T, q, rh, om = (sel(ld(n)) for n in ("cl", "cl_split", "t", "q", "rh", "omega"))
    ps, ts, land, sic = (sel(ld(n))[0] for n in ("ps", "ts", "land", "sic"))
    N = ps.size
    irow = np.repeat(np.arange(run.nlat), len(lons))
    p_half = sh[:, None] * ps[None, :]
    dp = np.diff(p_half, axis=0)
    p = run.sigma[:, None] * ps[None, :]
    qs = q / np.maximum(rh, 1e-9)
    cs_run = np.minimum(cls, cl)
    cv_run = np.clip(np.where(cs_run < 1, 1 - (1 - cl) / np.maximum(1 - cs_run, 1e-12), 0.0),
                     0, 1)
    fi = np.clip((273.15 - T) / 20.0, 0, 1)
    dz = RD * T / G * np.log(p_half[1:] / np.maximum(p_half[:-1], 1e-6))
    f_ocn = (1 - land) * (1 - sic)
    snow = np.clip((273.0 - ts) / 10.0, 0, 1)
    a_land = [0.15 * (1 - snow) + 0.96 * snow, 0.30 * (1 - snow) + 0.68 * snow]
    a_ocn = [0.06 * (1 - sic) + 0.73 * sic, 0.06 * (1 - sic) + 0.33 * sic]
    alb = [a_ocn[b] * (1 - land) + a_land[b] * land for b in range(2)]
    s0, mu = insolation(step * run.dt, run.lat)
    valid, kb, lts, rcap = pd.stratus_parts(T, rh, p, ps, ts, f_ocn)
    win = np.zeros((2, N), bool)
    for w, lo, hi, s in [(0, 40, 60, "DJF"), (1, -60, -40, "JJA")]:
        if month in SEAS[s]:
            win[w] = (run.lat[irow] >= lo) & (run.lat[irow] <= hi) & (land < 0.5)
    wrow = np.asarray(run.w)[irow]
    nk = len(sets)
    cols = []
    for n in range(N):
        c = {"p_half": list(p_half[:, n]), "t": list(T[:, n]), "q": list(q[:, n]),
             "ts": float(ts[n]), "albedo": [float(alb[0][n]), float(alb[1][n])],
             "s0": float(s0[irow[n]]), "mu0": float(mu[irow[n]]), "t_eff": spec["t_eff"],
             "co2_ppm": 400.0, "mu_min": 0.05}
        if spec["spectrum"]:
            c["spectrum"] = spec["spectrum"]
        cols.append(c)
    has_ref = bool(spec.get("ref_exe"))
    # olr, sw_up_top, lw_down_sfc, sw_atm; slot nk clear sky; with a reference binary, nk + 1 its clear sky and nk + 2
    # its set 0 (the run's own radiation)
    rad = np.zeros((run.nlat, nk + (3 if has_ref else 1), 4))

    def add(res, iv):
        for n, r in enumerate(res):
            rad[irow[n], iv] += r

    add(radiate(cols), nk)
    if has_ref:
        add(radiate(cols, ref=True), nk + 1)
    cov = np.zeros((run.nlat, nk))
    lwp = np.zeros((run.nlat, nk))
    wl = np.zeros((nk, 2))
    sig = run.sigma[:, None]
    batch, bidx = [], []
    for ik, (s, u, beta, rmax, cc, cm, icpt, cap) in enumerate(sets):
        cs = rh_cloud(rh, q, om, p, sig, s, u, 4.0, 0.8)
        strat = np.clip(f_ocn * (0.057 * lts + icpt), 0, 1)
        val = np.maximum(0.0, np.minimum(strat, rcap))
        cur = cs[kb, np.arange(N)]
        cs[kb, np.arange(N)] = np.where(valid, np.maximum(cur, val), cur)
        cv = np.where(cv_run > 0, np.minimum(cm, cv_run * cc / cc0), 0.0)
        c = 1 - (1 - cs) * (1 - cv)
        w = np.where(c > 0, np.minimum(beta * qs, rmax) * dp / G, 0.0)
        if cap:
            w = w * pd.cap_factors(c, cs, cv, dz, p)
        wl_ = (1 - fi) * w
        wi_ = fi * w
        for n in range(N):
            col = dict(cols[n])
            col["cloud"] = list(c[:, n]) + list(wl_[:, n]) + list(wi_[:, n])
            batch.append(col)
        if has_ref and ik == 0:
            add(radiate(batch[-N:], ref=True), nk + 2)
        if ik == 0 and spec.get("dump"):  # set 0's cloudy columns, for tools/q56_allsky.py
            pathlib.Path(spec["dump"]).mkdir(parents=True, exist_ok=True)
            (pathlib.Path(spec["dump"]) / f"cols_{step:06d}.json").write_text(json.dumps(
                {"cols": batch[-N:], "row": irow.tolist(), "f_ocn": f_ocn.tolist(), "land": land.tolist(),
                 "sic": sic.tolist()}))
        bidx.append(ik)
        np.add.at(cov[:, ik], irow, total_cover(c))
        np.add.at(lwp[:, ik], irow, np.sum(c * wl_, axis=0))
        lc = low_cover(c, p)
        for x in range(2):
            wl[ik, x] += float(np.sum(wrow[win[x]] * lc[win[x]]))
        if len(bidx) * N >= 8192 or ik == nk - 1:
            res = radiate(batch)
            for j, iv in enumerate(bidx):
                add(res[j * N:(j + 1) * N], iv)
            batch, bidx = [], []
    wlw = np.array([float(np.sum(wrow[win[x]])) for x in range(2)])
    cnt = np.bincount(irow, minlength=run.nlat).astype(float)
    ins = np.bincount(irow, weights=np.array([c["s0"] for c in cols]), minlength=run.nlat)
    return rad, cov, lwp, cnt, wl, wlw, ins


def table_correction(rad, sc, cnt, ins, nk, lat):
    """Correct the screen for a change of radiation between the run (--ref-exe) and the sets (--exe).

    Every quantity of the screen is the run's online value plus an offline difference set k - set 0 on the run's own
    snapshots, clouds rediagnosed per set. With a new gas table the sets are radiated by the new binary, set 0 (the
    run's own knobs) and a clear-sky copy by the run's binary. Set 0's slot then holds the run's own radiation: OLR,
    LW down and SW absorbed in the atmosphere directly, and its reflected flux shifted so that its SW cloud effect
    (clear - all-sky reflected, the screen's d_sw) is the run's. Then for each set
      - SW cloud effect, D_SW and the CERES band errors: CRE_k(new) - CRE_own(run), as before;
      - ΔQ and P_est = P_run + ΔQ / 28.9: ΔQ = cool_k(new) - cool_own(run), so the table's change of the atmosphere's
        cooling (mostly its SW absorption) is in P_est;
      - net TOA and albedo: the summary adds only cloud-effect changes, so the run's score is shifted by the table's
        change of the clear-sky reflected flux (same snapshots), and set k gets ASR_k(new) - ASR_own(run).
    Cloud fields are held at the run's (no climate response), as for the cloud knobs themselves."""
    r = rad / cnt[:, None, None]
    glob = lambda z: pd.band_mean(lat, z, -90, 90)  # noqa: E731
    out = rad[:, :nk + 1].copy()
    clear_new, clear_ref, own_ref = rad[:, nk], rad[:, nk + 1], rad[:, nk + 2]
    out[:, 0] = own_ref
    out[:, 0, 1] = clear_new[:, 1] - (clear_ref[:, 1] - own_ref[:, 1])
    d_clear_up = glob(r[:, nk, 1] - r[:, nk + 1, 1])
    cool = lambda x: x[:, 0] + x[:, 2] - x[:, 3]  # noqa: E731
    sc = json.loads(json.dumps(sc))
    p4 = sc["p4"]
    insol = (p4["olr"] + p4["net_toa"]) / (1 - p4["albedo"])
    p4["net_toa"] -= d_clear_up
    p4["albedo"] += d_clear_up / insol
    own_new = r[:, 1]  # set 1 = the run's knobs under the new radiation
    table = {"clear_reflected": d_clear_up,
             "allsky_reflected": glob(own_new[:, 1] - r[:, nk + 2, 1]),
             "sw_atm": glob(own_new[:, 3] - r[:, nk + 2, 3]),
             "olr": glob(own_new[:, 0] - r[:, nk + 2, 0]),
             "dq": glob(cool(own_new) - cool(r[:, nk + 2])),
             "insolation_offline": glob(ins / cnt)}
    table["p_shift"] = table["dq"] / LV_RHO
    print("table correction (new - run, present knobs, same snapshots) [W m-2]: " +
          ", ".join(f"{k} {v:+.3f}" for k, v in table.items()))
    return out, sc, table


def scaled(ks):
    """Knobs scaled to their ranges (water_max in log, as the screen samples it)."""
    v = list(ks[:7])
    v[3] = math.log(v[3])
    return np.array([(x - lo) / (hi - lo) for x, (lo, hi) in zip(v, po.RANGES)])


def choose(res, n_best=3, gap=0.05):
    """Section 6 of the rule: candidates from the eligible sets meeting N1."""
    # the run's own set is the baseline itself, already run beside the candidates: never a candidate
    elig = [e for e in res if e["eligible_q53"] and e["name"] not in ("own", "own_new")]
    n1 = [e for e in elig if e["n1"]]
    pool = sorted(n1, key=lambda e: e["J"])
    note = None
    if len(n1) < 3:
        note = f"only {len(n1)} eligible sets meet N1; filled up by net TOA nearest +1.02"
        pool = n1 + sorted([e for e in elig if not e["n1"]],
                           key=lambda e: abs(e["net_toa"] - CERES_NET))
    picked = []
    for e in pool:
        if len(picked) == n_best:
            break
        if all(np.max(np.abs(e["_x"] - f["_x"])) >= gap for f in picked):
            picked.append(e)
    why = {e["name"]: "lowest J" if e in n1 else "net TOA nearest +1.02" for e in picked}
    # the next two picks come from the eligible sets that meet N1 only (section 6); the fill-up above is the only
    # place where a set failing N1 may enter (code review of 2026-12-17)
    src = n1
    x0 = scaled(PRESENT)
    for lab, key in (("nearest the present knobs", lambda e: np.max(np.abs(e["_x"] - x0))),
                     ("smallest |D_SW|", lambda e: abs(e["d_sw"]))):
        if src:
            e = min(src, key=key)
            if e not in picked:
                picked.append(e)
                why[e["name"]] = lab
    return [(e["name"], why[e["name"]]) for e in picked], note, len(elig), len(n1)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--case", required=True)
    ap.add_argument("--score", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--energy", required=True)
    ap.add_argument("--energy-default", required=True)
    ap.add_argument("--sets", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=20261217)
    ap.add_argument("--snap-stride", type=int, default=2)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--max-snaps", type=int, default=0, help="timing tests only")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--ref-exe", help="the binary the run itself used: the screen is then corrected for the change of "
                    "gas table (or of --extra-knobs) between it and --exe; see `table_correction`")
    ap.add_argument("--extra-knobs", default="", help="TOML lines added to the radiation knobs of --exe only "
                    "(e.g. the MACv2 aerosol, for information)")
    ap.add_argument("--own", help="JSON of the run's own cloud knobs (keys as KEYS), when the run is not at the present "
                    "knobs (section 8 second screen)")
    ap.add_argument("--p-offset", type=float, default=0.0, help="added to every P_est: the screen's rain error measured "
                    "on the T42 runs (section 8: the estimate corrected by the error measured online)")
    ap.add_argument("--exe", required=True,
                    help="the toyclim binary whose `radiation` command runs the sets (its SHA-256 is recorded)")
    a = ap.parse_args()
    if a.extra_knobs and not a.ref_exe:
        # without a reference the extra knobs act on set 0 and the clear sky too and cancel in every difference
        ap.error("--extra-knobs needs --ref-exe (the run's own radiation as set 0)")
    knobs, spectrum, t_eff = case_radiation(a.case)
    exe = pathlib.Path(a.exe).resolve()
    exe_sha = hashlib.sha256(exe.read_bytes()).hexdigest()
    print(f"binary {exe} sha256 {exe_sha[:16]}")
    spec = {"knobs": knobs, "spectrum": spectrum, "t_eff": t_eff, "exe": str(exe),
            "extra": pathlib.Path(a.extra_knobs).read_text() if a.extra_knobs else ""}
    ref_sha = None
    if a.ref_exe:
        spec["ref_exe"] = str(pathlib.Path(a.ref_exe).resolve())
        ref_sha = hashlib.sha256(pathlib.Path(spec["ref_exe"]).read_bytes()).hexdigest()
        print(f"reference binary {spec['ref_exe']} sha256 {ref_sha[:16]}")
    if spec["extra"]:
        print("extra knobs (new binary only):\n" + spec["extra"])
    SPEC.update(spec)
    run = Run(ROOT / a.run)
    sc = json.loads(pathlib.Path(a.score).read_text())[a.name]
    en = json.loads(pathlib.Path(a.energy).read_text())
    en0 = json.loads(pathlib.Path(a.energy_default).read_text())
    own = PRESENT
    if a.own:  # section 8, second screen: the run is a candidate; set 0 is its own cloud knobs
        ok = json.loads(pathlib.Path(a.own).read_text())
        own = tuple(float(ok[k]) for k in KEYS) + (True,)
        print("own knobs (set 0): " + ", ".join(f"{k} {ok[k]:.4g}" for k in KEYS))
    if a.check:
        sets, names = [own], ["own"]
    else:
        d4 = json.loads((ROOT / "out/p5/C/r10_h07_t0_pt.json").read_text())
        d4 = d4["sets"][d4["best"]]["knobs"]
        d4 = tuple(d4[k] for k in KEYS) + (True,)
        named = [tuple(x[:7]) + (True,) for x in (pd.A1, pd.D7, d4)]  # low_thickness fixed at 320 m
        sets = [own] + named + [tuple(x[:7]) + (True,) for x in pd.lhs(a.sets, a.seed)]
        names = ["own", "a1", "d7", "d4"] + [f"x{i}" for i in range(a.sets)]
        if a.ref_exe:  # the present knobs under the new radiation: the new baseline, reported, never a candidate
            sets.insert(1, own)
            names.insert(1, "own_new")
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if run.year <= t < 2 * run.year]
    steps = steps[::a.snap_stride]
    if a.max_snaps:
        steps = steps[:a.max_snaps]
    jobs = [(str(run.path), s, a.lon_stride, sets, own[4], spec) for s in steps]
    tot = None
    with Pool(a.workers) as pool:
        for r in pool.imap_unordered(do_snapshot, jobs):
            tot = list(r) if tot is None else [x + y for x, y in zip(tot, r)]
    rad, cov, lwp, cnt, wl, wlw, ins = tot
    table = None
    if a.ref_exe:
        rad, sc, table = table_correction(rad, sc, cnt, ins, len(sets), np.asarray(run.lat))
    lat = np.asarray(run.lat)
    nk = len(sets)
    if a.check:
        r = rad / cnt[:, None, None]
        glob = lambda z: pd.band_mean(lat, z, -90, 90)  # noqa: E731
        sw_cre = glob(r[:, 1, 1] - r[:, 0, 1])
        lw_cre = glob(r[:, 1, 0] - r[:, 0, 0])
        p4 = sc["p4"]
        alb = glob(r[:, 0, 1]) / glob(ins / cnt)
        print(json.dumps({"snapshots": len(steps), "offline_albedo": alb, "online_albedo": p4["albedo"],
                          "d_albedo": alb - p4["albedo"], "offline_sw_cre": sw_cre, "online_sw_cre": p4["sw_cre"],
                          "offline_lw_cre": lw_cre, "online_lw_cre": p4["lw_cre"],
                          "d_sw_cre": sw_cre - p4["sw_cre"], "d_lw_cre": lw_cre - p4["lw_cre"]}, indent=1))
        return
    res = pd.summarise(run, sc, sets, [rad[..., :2], cov, lwp, cnt, wl, wlw], names)
    r = rad / cnt[:, None, None]
    glob = lambda z: pd.band_mean(lat, z, -90, 90)  # noqa: E731
    trop = lambda z: pd.band_mean(lat, z, -20, 20)  # noqa: E731
    sw = r[:, nk, 1][:, None] - r[:, :nk, 1]  # SW cloud effect per set
    cool = r[:, :nk, 0] + r[:, :nk, 2] - r[:, :nk, 3]  # OLR + LW down at the surface - SW in the atmosphere
    d0 = abs(en0["global"]["cre_sw"])
    for ik, e in enumerate(res):
        dq = glob(cool[:, ik] - cool[:, 0])
        e["dq_rad"] = dq
        e["p_est"] = sc["precip"] + dq / LV_RHO + a.p_offset
        e["d_sw"] = en["global"]["cre_sw"] + glob(sw[:, ik] - sw[:, 0])
        e["d_sw_trop"] = en["bands"]["20S-20N"]["mean"]["cre_sw"] + trop(sw[:, ik] - sw[:, 0])
        e["h2"] = bool(abs(e["d_sw"]) <= d0)
        e["n1"] = bool(abs(e["net_toa"] - CERES_NET) <= 3.0)
        f = sc["filters"]
        e["eligible_q53"] = bool(e["crit12"] and e["cover"] >= 0.51 and f["closure"] and f["map_corr"]
                                 and 2.4 <= e["p_est"] <= 3.4 and e["h2"] and e["shape"])
        e["_x"] = scaled(sets[ik])
    if table:  # set 0 is the run itself under its own radiation: the clear-sky shift of the score is not its own
        own_e = res[0]
        insol0 = (sc["p4"]["olr"] + sc["p4"]["net_toa"]) / (1 - sc["p4"]["albedo"])
        own_e["net_toa"] += table["clear_reflected"]
        own_e["albedo"] -= table["clear_reflected"] / insol0
    picks, note, n_elig, n_n1 = choose(res)
    n_p = sum(e["p_est"] <= 3.4 for e in res)
    print(f"{a.name}: {len(steps)} snapshots, {len(res)} sets; P_est <= 3.4: {n_p}; eligible {n_elig}; "
          f"eligible and N1 {n_n1}" + (f"; {note}" if note else ""))
    for n, why in picks:
        e = next(x for x in res if x["name"] == n)
        print(f"  {n} ({why}): J {e['J']:.2f}, net TOA {e['net_toa']:+.2f}, albedo {e['albedo']:.3f}, "
              f"SW/LW CRE {e['sw_cre']:.1f}/{e['lw_cre']:.1f}, D_SW {e['d_sw']:+.2f} (tropics "
              f"{e['d_sw_trop']:+.2f}), P_est {e['p_est']:.2f}, knobs "
              + ", ".join(f"{k} {v:.4g}" for k, v in e["knobs"].items()))
    if a.json:
        for e in res:
            e.pop("_x")
        out = {"run": a.run, "name": a.name, "exe": str(exe), "exe_sha256": exe_sha, "snapshots": len(steps), "lon_stride": a.lon_stride,
               "seed": a.seed, "default_d_sw": en0["global"]["cre_sw"], "picks": picks, "note": note,
               "n_eligible": n_elig, "n_n1": n_n1, "n_p_ok": int(n_p), "sets": res,
               "ref_exe": a.ref_exe, "ref_exe_sha256": ref_sha, "extra_knobs": spec["extra"], "table_correction": table}
        pathlib.Path(a.json).write_text(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
