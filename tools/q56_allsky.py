"""Question 56, step 3: the same cloudy columns through the default, the present star_bands table and the new one,
and RRTMG_SW with the same clouds (owner decision on question 56; radiation only, nothing is fitted or tuned).

Columns: the sunlit columns of the both-keys baseline run (`out/q53/t42_base_both`, model year 2, every
--snap-stride-th 5-day snapshot, every --lon-stride-th longitude), with the clouds the offline screen rediagnoses
for the present cloud knobs (`tools/q53_screen.py`, set 0, dumped by its `do_snapshot`; the screen's own check
against the online run is in docs/progress.md, checkpoint 2), the screen's surface albedos and its insolation.

Configurations (radiation knobs as the cases; `ozone_tau` of the case unless --no-ozone):
  default      the present default (`cases/bench/q53/t42_default.toml`): two-term shortwave, 5772 K blackbody Sun
  present      both keys (`sw_form = "star_bands"`, `cloud_nir_bands = "separate"`), TSIS-1 Sun, the run's binary
  new          the same with the new table (--new-exe)
  new+aerosol  new, plus the MACv2 aerosol knobs (information only; not adopted)

Outputs, global means [W m-2] over all columns (night ones count zero; rows weighted by area):
  ASR, the surface's absorbed SW, the atmosphere's absorbed SW (ASR - surface), clear and all-sky.
And on the sunlit open-ocean columns (no land, no sea ice; one surface albedo 0.06), ozone off in the model and in
RRTMG, all-sky and clear-sky: the same three quantities minus RRTMG's. RRTMG as in `tools/cloud_sw_sizing.py`
(climlab 0.9.2, McICA maximum-random overlap, r_e 10 / 30 um, Hu & Stamnes liquid, Ebert & Curry ice), the Sun
put into its bands as TSIS-1 (`bndsolvar` = TSIS-1 band share / Kurucz band share).

Prediction for the new baseline (no climate response, clouds held): Δ rain = −Δ(SW absorbed in the atmosphere) /
28.9 W m⁻² per mm/day and Δ net TOA = Δ ASR, new minus present, on these columns. The screen with --ref-exe gives
the same correction on its own snapshots (`table_correction`), which is the one used for the candidates.

    .rrtmg/bin/python -I tools/q56_allsky.py --new-exe <bin> --ref-exe out/q53/toyclim --out out/q56/allsky [--procs 8]
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "archive"))
import fit_sw_star_bands as fsb  # noqa: E402
import q53_screen as qs  # noqa: E402
import redstar_sw as rs  # noqa: E402

AER = ("aerosol_tau = [0.1346, 0.0809]\naerosol_ssa = [0.9176, 0.9566]\naerosol_g = [0.7136, 0.6942]\n"
       "aerosol_exp = 3.19\naerosol_lw_tau = 0.02\n")  # tools/macv2_aerosol.py, as PR #55 used them
LV_RHO = 28.9
R_LIQ, R_ICE = 10.0, 30.0


def model(exe, knobs, cols, spectrum, cloud=True):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "co2_ppm", "mu_min")
    cs = []
    for c in cols:
        d = {k: c[k] for k in keep}
        d["t_eff"] = 5772.0
        if spectrum:
            d["spectrum"] = spectrum
        if cloud:
            d["cloud"] = c["cloud"]
        cs.append(d)
    with tempfile.TemporaryDirectory() as t:
        kf, cf = pathlib.Path(t) / "k.toml", pathlib.Path(t) / "c.json"
        kf.write_text(knobs)
        cf.write_text(json.dumps(cs))
        r = json.loads(subprocess.run([str(exe), "radiation", "--knobs", str(kf), "--columns", str(cf)],
                                      capture_output=True, text=True, check=True,
                                      env={"RUST_LOG": "error", "RAYON_NUM_THREADS": "1"}).stdout)
    # absorbed at the top, at the surface, in the atmosphere
    return np.array([(c["s0"] - x["sw_up_top"], x["sw_net"][-1], c["s0"] - x["sw_up_top"] - x["sw_net"][-1])
                     for x, c in zip(r, cs)])


def rrtmg(args):
    c, bnd, cloudy = args
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    ph = np.asarray(c["p_half"])
    L = len(c["t"])
    cl = np.asarray(c["cloud"])
    frac, lwp, iwp = cl[:L], cl[L:2 * L], cl[2 * L:]
    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=ph / 100.0))
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(np.asarray(c["t"]).copy(), domain=atm), "Ts": Field([c["ts"]], domain=sfc)}
    k = 1.0 if cloudy else 0.0
    r = climlab.radiation.RRTMG(state=st, specific_humidity=np.maximum(np.asarray(c["q"]), 0.0),
                                albedo=c["albedo"][0], insolation=c["s0"], coszen=c["mu0"], isolvar=-1,
                                bndsolvar=np.asarray(bnd, float), icld=2, cldfrac=k * frac,
                                clwp=1e3 * lwp, ciwp=1e3 * iwp, r_liq=R_LIQ + 0 * frac, r_ice=R_ICE + 0 * frac)
    r.absorber_vmr["CO2"] = 400e-6
    r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
    r.compute_diagnostics()
    n = np.asarray(r.diagnostics["SW_flux_net" if cloudy else "SW_flux_net_clr"]).ravel()
    return n[0], n[-1], n[0] - n[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", default="out/q53/t42_base_both")
    ap.add_argument("--case", default="cases/bench/q53/t42_base_both.toml")
    ap.add_argument("--ref-exe", required=True)
    ap.add_argument("--new-exe", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--snap-stride", type=int, default=4)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    dump = out / "cols"
    knobs, spectrum, t_eff = qs.case_radiation(a.case)
    spec = {"knobs": knobs, "spectrum": spectrum, "t_eff": t_eff, "exe": str(pathlib.Path(a.ref_exe).resolve()),
            "dump": str(dump)}
    run = qs.Run(ROOT / a.run)
    steps = [int(f.stem.split("_")[-1]) for t, f in run.snaps("cl") if run.year <= t < 2 * run.year][::a.snap_stride]
    if not dump.exists():
        with Pool(a.procs) as pool:
            pool.map(qs.do_snapshot, [(str(run.path), s, a.lon_stride, [qs.PRESENT], qs.PRESENT[4], spec)
                                      for s in steps])
    cols, rows, ocean = [], [], []
    for s in steps:
        d = json.loads((dump / f"cols_{s:06d}.json").read_text())
        for c, j, fo, la, si in zip(d["cols"], d["row"], d["f_ocn"], d["land"], d["sic"]):
            cols.append(c)
            rows.append(j)
            ocean.append(la < 0.01 and si < 0.01)
    rows = np.array(rows)
    wrow = np.asarray(run.w)[rows]
    W = wrow.sum()
    day = np.array([c["mu0"] > 0.0 and c["s0"] > 0.0 for c in cols])
    C = [c for c, d in zip(cols, day) if d]
    wd = wrow[day]
    oc = np.array(ocean)[day]
    print(f"{len(steps)} snapshots, {len(cols)} columns, {len(C)} sunlit, {oc.sum()} sunlit open ocean; insolation "
          f"{(wd * np.array([c['s0'] for c in C])).sum() / W:.1f} W m-2")
    ref_exe, new_exe = pathlib.Path(a.ref_exe).resolve(), pathlib.Path(a.new_exe).resolve()
    base = "".join(line + "\n" for line in knobs.splitlines() if not line.startswith(("sw_form", "cloud_nir_bands")))
    both = base + 'sw_form = "star_bands"\ncloud_nir_bands = "separate"\n'
    # "default" = the defaults before 2026-12-18, named (two_term and combined are no longer the defaults)
    old = base + 'sw_form = "two_term"\ncloud_nir_bands = "combined"\n'
    conf = {"default": (ref_exe, old, None), "present": (ref_exe, both, spectrum), "new": (new_exe, both, spectrum),
            "new+aerosol": (new_exe, both + AER, spectrum)}
    res = {"snapshots": len(steps), "columns": len(cols), "sunlit": len(C), "open_ocean": int(oc.sum()),
           "global": {}, "ocean_vs_rrtmg": {}}
    print("global mean [W m-2]: absorbed top / surface / atmosphere (ozone as the case)")
    for cloudy in (True, False):
        for name, (exe, kn, sp) in conf.items():
            g = (model(exe, kn, C, sp, cloudy) * wd[:, None]).sum(0) / W
            res["global"][f"{name}|{'all' if cloudy else 'clear'}"] = g.tolist()
            print(f"  {'all-sky' if cloudy else 'clear  '} {name:12s} {g.round(2)}")
    G = res["global"]
    for sky in ("all", "clear"):
        d = np.array(G[f"new|{sky}"]) - np.array(G[f"present|{sky}"])
        res[f"new_minus_present|{sky}"] = d.tolist()
    d = np.array(res["new_minus_present|all"])
    res["prediction"] = {"d_net_toa": float(d[0]), "d_sw_atm": float(d[2]), "d_rain": float(-d[2] / LV_RHO)}
    print(f"new - present, all-sky: ASR {d[0]:+.2f}, surface {d[1]:+.2f}, atmosphere {d[2]:+.2f} W m-2 -> rain "
          f"{-d[2] / LV_RHO:+.3f} mm/day, net TOA {d[0]:+.2f} W m-2 (clouds and temperatures held)")
    idx = np.where(oc)[0]
    wo = wd[idx]
    O = [C[i] for i in idx]
    for c in O:
        c["albedo"] = [0.06, 0.06]
    tsis = fsb.tsis_shares()
    bnd = (tsis / (rs.KURUCZ / rs.KURUCZ.sum())).tolist()
    nrm = lambda x: (x * wo[:, None]).sum(0) / wo.sum()  # noqa: E731
    print("sunlit open ocean (albedo 0.06), ozone off in both, mean over those columns [W m-2]: model - RRTMG")
    no_o3 = lambda kn: "".join(x + "\n" for x in kn.splitlines() if not x.startswith("ozone_"))  # noqa: E731
    with Pool(a.procs) as pool:
        for cloudy in (True, False):
            sky = "all" if cloudy else "clear"
            cache = out / f"rrtmg_{sky}.npy"  # RRTMG does not depend on the table: computed once
            if cache.exists():
                ref = np.load(cache)
            else:
                ref = np.array(pool.map(rrtmg, [(c, bnd, cloudy) for c in O], chunksize=4))
                np.save(cache, ref)
            res["ocean_vs_rrtmg"][f"RRTMG|{sky}"] = nrm(ref).tolist()
            print(f"  {sky:5s} RRTMG {nrm(ref).round(2)}")
            for name, (exe, kn, sp) in conf.items():
                d = nrm(model(exe, no_o3(kn), O, sp, cloudy) - ref)
                res["ocean_vs_rrtmg"][f"{name}|{sky}"] = d.tolist()
                print(f"        {name:12s} {d.round(2)}")
    (out / "allsky.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
