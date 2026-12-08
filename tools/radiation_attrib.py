"""Clear-sky attribution of a run's TOA bias against CERES: radiation scheme or model state
(owner decision of 2026-12-06, steps 1a and 1b). Diagnosis only; nothing is fitted.

    .rrtmg/bin/python -I tools/radiation_attrib.py lw    out/<run> --out <dir> [--snapshots 24] [--lon-stride 8] [--procs 8]
    .rrtmg/bin/python -I tools/radiation_attrib.py state out/<run> --out <dir> [--lon-stride 8] [--procs 8]
    .rrtmg/bin/python -I tools/radiation_attrib.py sw    out/<run> --out <dir> [--snapshots 24] [--lon-stride 8] [--procs 8]
    .rrtmg/bin/python -I tools/radiation_attrib.py fig   out/<run> --out <dir> --fig <png>

Needs the RRTMG environment (`.rrtmg/`, as `tools/calibrate_radiation.py`) and a release build of
`toyclim` (the model's own scheme through `toyclim radiation`, the gate case's `[radiation]` knobs).
The run must have 3-D snapshots of t, q, ps, ts (and olr_cs, asr_cs, land, sic, snw for checks and
the shortwave albedo). Columns: years 2 onward (model time ≥ 365.25 days), `--snapshots` snapshots
evenly spaced over them, every `--lon-stride`-th longitude, every latitude; area weight = Gaussian
weight of the row. The fixed-UTC snapshots sample local time through the longitudes.

RRTMG reference (climlab, as in `tools/calibrate_radiation.py`): CO2 400 ppm, the other gases at
climlab's defaults (APE protocol: CH4 1650 ppb, N2O 306 ppb, O2 0.21, no CFCs), emissivity 1.
Two ozone settings: none (the calibration reference of the longwave fit, P3) and the APE ozone
climatology of climlab (`apeozone_cam3_5_54.nc`, zonal and time mean) interpolated to each column's
latitude and pressures (the Earth composition CERES sees; the semi-gray longwave has no ozone).

- `lw`: clear-sky OLR and surface LW↓ of the model scheme and of RRTMG (both ozone settings) on
  the instantaneous columns; the model's offline OLR is checked against the snapshot `olr_cs`.
- `state`: monthly-mean columns of the run (snapshots of years 2 on, grouped by calendar month)
  against the NCEP/NCAR reanalysis 1991–2020 monthly long-term means (`reference/raw/ncep_air_p`,
  `ncep_shum_p`; T at 1000–10 hPa, q at 1000–300 hPa; the model's values where NCEP has none),
  interpolated in ln p to the model's levels (nearest NCEP grid point). RRTMG with ozone on four
  states: model T and q; NCEP T; NCEP q; both. Surface temperature: the model's (AMIP SST).
- `sw`: sunlit instantaneous columns, cos zenith and flux from the model's orbit
  (`system/orbit.rs`, transcribed), two-band surface albedo rebuilt from the snapshot tiles
  (`surface/albedo.rs` rules: ocean 0.06; land 0.15 / 0.30 under snow cover S/(S + 8.8 kg m⁻²);
  sea ice bare 0.73 / 0.33, snow on sea ice not saved, so bare: a lower bound; melt darkening
  from the cell T_s). Reflected clear-sky SW at the top of the model scheme (the gate's
  `ozone_tau`, `ozone_p`) and of RRTMG with ozone; the rebuilt albedo is checked against the
  snapshot `asr_cs`; the reflection change for +0.05 surface albedo (model scheme) gives the
  albedo change that would close a band's term.
- `terms`: offline sizes of surface terms (owner decision of 2026-12-07, step 3a–c), the model
  scheme only, on the sunlit columns of `sw`: reflected SW at the top for the rebuilt albedo and
  for (a) snow on the prescribed sea ice at the CAM 3.0 cap depth (Collins et al. 2004,
  NCAR/TN-464+STR §6.1, §6.3: snow on prescribed ice is prognostic, at most 0.5 m; snow albedo
  0.96 / 0.68 dry, −0.10 / −0.15 per K of melt above −1 °C; cover h_s / (h_s + 0.02 m)); (b) bare
  land from a background-albedo map: CERES EBAF Ed4.1 clear-sky surface albedo
  (sfc_sw_up_clr_t / sfc_sw_down_clr_t, 2001–2020), the median of the snow-free months (albedo
  < 0.45) of each 1° cell (`--soil-stat min`: the darkest month), averaged onto the model cell,
  split into two bands with the model's vis : nir ratio 1 : 2; (c) ocean from the broadband form of Jin, Charlock & Rutledge (AMS 2006
  preprint 5.5, "A parameterization of spectral and broadband ocean surface albedo", eqs. 1–4,
  10): α = f_dir α_dir(1.34, μ, σ) + f_dif α_dif(1.34, σ) + 0.006, σ² = 0.003 + 0.00512 w (Cox &
  Munk), clear-sky diffuse fraction `--fdif` and wind `--wind`. Clear-sky TOA changes; the
  all-sky change is bracketed by the clear-sky value × (1 − the snapshot's cloud cover) (clouds
  mask fully) and the clear-sky value (clouds transparent).
"""

import argparse
import json
import multiprocessing as mp
import os
import pathlib
import subprocess
import sys
import tempfile
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("TOYCLIM_BIN", ROOT / "target" / "release" / "toyclim"))  # a copy for long fits
BANDS = [("90-65S", -90, -65), ("65-40S", -65, -40), ("40-20S", -40, -20), ("20S-20N", -20, 20),
         ("20-40N", 20, 40), ("40-65N", 40, 65), ("65-90N", 65, 90)]
YEAR = 365.25 * 86400.0
CO2 = 400.0

# ---------------------------------------------------------------- RRTMG (worker side)
_OZ = None


def _ozone():
    """APE ozone (climlab's default file), zonal and time mean: (lat [deg], lev [hPa], vmr[lat, lev])."""
    global _OZ
    if _OZ is None:
        import pooch
        import xarray as xr
        import climlab.radiation.radiation as rr
        f = pooch.retrieve(url=rr._datapath_http + "ozone/apeozone_cam3_5_54.nc",
                           known_hash="bc659bfa129fafa4ed9368bb19278ae15724a5a66599affd317c143ba511ff84")
        d = xr.open_dataset(f)
        z = d.OZONE.mean(dim=("time", "lon")).transpose("lat", "lev")
        _OZ = (np.asarray(d.lat, float), np.asarray(d.lev, float), np.asarray(z, float))
    return _OZ


def ozone_profile(lat_deg, p_hpa):
    la, lev, z = _ozone()
    zl = np.array([np.interp(lat_deg, la, z[:, k]) for k in range(len(lev))])
    return np.interp(np.log(p_hpa), np.log(lev), zl)  # constant beyond the file's levels


def _domain(ph, t, ts):
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    return {"Tatm": Field(t.copy(), domain=atm), "Ts": Field([ts], domain=sfc)}


def rrtmg_lw(c):
    """Clear-sky OLR and surface LW↓ for column dict c (ph, t, q, ts, lat, ozone).

    Optional keys (default: the attribution set-up of 2026-12-07): `gases`, a dict of volume mixing
    ratios that replaces climlab's defaults and the 400 ppm CO2 (keys as climlab's `absorber_vmr`);
    `q_exact`: hand climlab q/(1 − q), because climlab reads `specific_humidity` as a mixing ratio
    (vmr = q·M_d/M_w), which understates the vapour of a specific humidity q by the factor 1 − q."""
    import climlab
    q = c["q"] / (1.0 - c["q"]) if c.get("q_exact") else c["q"].copy()
    r = climlab.radiation.RRTMG_LW(state=_domain(c["ph"], c["t"], c["ts"]), specific_humidity=q)
    r.absorber_vmr["CO2"] = CO2 * 1e-6
    for k, v in c.get("gases", {}).items():
        r.absorber_vmr[k] = v
    p = 0.5 * (c["ph"][1:] + c["ph"][:-1]) / 100.0
    r.absorber_vmr["O3"] = ozone_profile(c["lat"], p) if c["ozone"] else 0.0 * p
    r.compute_diagnostics()
    d = r.diagnostics
    return float(np.asarray(d["OLRclr"]).ravel()[0]), float(np.asarray(d["LW_flux_down_clr"]).ravel()[-1])


def rrtmg_sw(c):
    """Clear-sky reflected SW at the top and atmospheric absorption for column dict c."""
    import climlab
    av, an = c["albedo"]
    r = climlab.radiation.RRTMG_SW(state=_domain(c["ph"], c["t"], c["ts"]), specific_humidity=c["q"].copy(),
                                   insolation=c["s0"], coszen=c["mu0"], asdir=av, asdif=av, aldir=an, aldif=an)
    r.absorber_vmr["CO2"] = CO2 * 1e-6
    p = 0.5 * (c["ph"][1:] + c["ph"][:-1]) / 100.0
    r.absorber_vmr["O3"] = ozone_profile(c["lat"], p)
    r.compute_diagnostics()
    d = r.diagnostics
    net = np.asarray(d["SW_flux_net_clr"]).ravel()
    return float(np.asarray(d["SW_flux_up_clr"]).ravel()[0]), float(net[0] - net[-1])


def _pool_map(fn, cols, procs):
    with mp.get_context("fork").Pool(procs) as pool:
        return pool.map(fn, cols, chunksize=max(1, len(cols) // (procs * 8)))


# ---------------------------------------------------------------- model scheme
def toyclim(cols, knobs):
    """The model's semi-gray scheme on `cols` (offline evaluator, `toyclim radiation`)."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="toyclim_attrib_"))
    (tmp / "knobs.toml").write_text("".join(f"{k} = {v!r}\n" for k, v in knobs.items()))
    js = [{"p_half": c["ph"].tolist(), "t": c["t"].tolist(), "q": c["q"].tolist(), "ts": float(c["ts"]),
           "albedo": list(map(float, c.get("albedo", (0.06, 0.06)))), "s0": float(c.get("s0", 0.0)),
           "mu0": float(c.get("mu0", 0.5)), "t_eff": 5772.0, "co2_ppm": CO2, "mu_min": 0.05} for c in cols]
    (tmp / "cols.json").write_text(json.dumps(js))
    r = subprocess.run([str(BIN), "radiation", "--knobs", str(tmp / "knobs.toml"), "--columns", str(tmp / "cols.json")],
                       capture_output=True, text=True, check=True, env={"RUST_LOG": "error"})
    return json.loads(r.stdout)


def sw_knobs(meta):
    rad = meta["config"]["physics"]["radiation"]
    return {k: rad[k] for k in ("ozone_tau", "ozone_p") if k in rad}


# ---------------------------------------------------------------- run access
class Run:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.meta = json.loads((self.path / "meta.json").read_text())
        c = self.meta["config"]
        self.half = np.asarray(c["sigma_half"], float)
        self.dt = float(c["dt"])
        self.lat = np.degrees(np.asarray(self.meta["grid"]["lat"], float))
        self.lon = np.degrees(np.asarray(self.meta["grid"]["lon"], float))
        _, w = np.polynomial.legendre.leggauss(len(self.lat))
        self.w = w[::-1] / 2.0  # rows north to south, sums to 1
        steps = sorted(int(p.stem.split("_")[1]) for p in (self.path / "fields").glob("t_*.npy"))
        self.steps = [s for s in steps if s * self.dt >= YEAR - 1.0]

    def f(self, name, step):
        return np.load(self.path / "fields" / f"{name}_{step:06d}.npy")

    def pick(self, n):
        idx = np.unique(np.linspace(0, len(self.steps) - 1, n).round().astype(int))
        return [self.steps[i] for i in idx]


def band_stats(x, lat, w):
    """Area-weighted means of per-column x: global, and contributions/means per band."""
    out = {"global": float((x * w).sum() / w.sum())}
    for n, lo, hi in BANDS:
        s = (lat >= lo) & (lat < hi)
        out[n] = {"contrib": float((x * w)[s].sum() / w.sum()), "mean": float((x * w)[s].sum() / w[s].sum())}
    return out


def energy_terms(run):
    """The run's step 3a split (tools/energy_diag.py JSON) if it is at hand, for the fractions."""
    for f in [ROOT / "out/p6a/energy_gate_a_t42.json", ROOT / "out/p6a/energy_gate_a_t21.json"]:
        if f.exists():
            e = json.loads(f.read_text())
            if pathlib.Path(e["run"]).resolve() == run.path.resolve():
                return e
    return None


# ---------------------------------------------------------------- lw
def cmd_lw(a):
    run = Run(a.run)
    cols, lat, w, olr_snap = [], [], [], []
    for s in run.pick(a.snapshots):
        t, q, ps, ts, oc = (run.f(n, s).astype(float) for n in ("t", "q", "ps", "ts", "olr_cs"))
        for j in range(len(run.lat)):
            for i in range(0, len(run.lon), a.lon_stride):
                cols.append({"ph": run.half * ps[j, i], "t": t[:, j, i], "q": np.maximum(q[:, j, i], 0.0),
                             "ts": ts[j, i], "lat": run.lat[j]})
                lat.append(run.lat[j])
                w.append(run.w[j])
                olr_snap.append(oc[j, i])
    lat, w, olr_snap = np.array(lat), np.array(w), np.array(olr_snap)
    print(f"lw: {len(cols)} columns from {len(run.pick(a.snapshots))} snapshots", flush=True)
    m = toyclim(cols, {})
    olr_m = np.array([r["olr"] for r in m])
    dn_m = np.array([r["lw_down_sfc"] for r in m])
    res = {}
    for oz in (False, True):
        r = np.array(_pool_map(rrtmg_lw, [{**c, "ozone": oz} for c in cols], a.procs))
        res[oz] = r
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "lw_columns.npz", lat=lat, w=w, olr_model=olr_m, lw_dn_model=dn_m, olr_snap=olr_snap,
             olr_rrtmg=res[False][:, 0], lw_dn_rrtmg=res[False][:, 1],
             olr_rrtmg_o3=res[True][:, 0], lw_dn_rrtmg_o3=res[True][:, 1])
    e = energy_terms(run)
    term = e["global"]["clear_olr"] if e else None
    summ = {"run": str(run.path), "columns": len(cols), "snapshots": run.pick(a.snapshots),
            "check_offline_minus_snapshot_olr": band_stats(olr_m - olr_snap, lat, w),
            "olr_model": band_stats(olr_m, lat, w),
            "olr_rrtmg": band_stats(res[False][:, 0], lat, w), "olr_rrtmg_o3": band_stats(res[True][:, 0], lat, w),
            # scheme part of the 3a term (CERES - model): RRTMG(state) - scheme(state)
            "scheme_part_no_o3": band_stats(res[False][:, 0] - olr_m, lat, w),
            "scheme_part_o3": band_stats(res[True][:, 0] - olr_m, lat, w),
            "lw_dn_model_minus_rrtmg": band_stats(dn_m - res[False][:, 1], lat, w),
            "lw_dn_model_minus_rrtmg_o3": band_stats(dn_m - res[True][:, 1], lat, w),
            "term_3a_clear_olr": term, "term_3a_bands": ({n: e["bands"][n]["contrib"]["clear_olr"] for n, _, _ in BANDS}
                                                        if e else None)}
    (out / "lw_summary.json").write_text(json.dumps(summ, indent=1))
    g = lambda k: summ[k]["global"]  # noqa: E731
    print(f"offline - snapshot olr_cs: {g('check_offline_minus_snapshot_olr'):+.3f}")
    print(f"OLR model {g('olr_model'):.2f}, RRTMG no O3 {g('olr_rrtmg'):.2f}, RRTMG O3 {g('olr_rrtmg_o3'):.2f}")
    if term:
        print(f"3a clear-sky OLR term {term:+.2f}: scheme part no O3 {g('scheme_part_no_o3'):+.2f} "
              f"({g('scheme_part_no_o3') / term:.0%}), with O3 {g('scheme_part_o3'):+.2f} ({g('scheme_part_o3') / term:.0%})")
    print(f"LW↓sfc model - RRTMG: no O3 {g('lw_dn_model_minus_rrtmg'):+.2f}, O3 {g('lw_dn_model_minus_rrtmg_o3'):+.2f}")
    print("| band | 3a term (contrib.) | scheme part no O3 | with O3 | LW↓ model−RRTMG (mean) |")
    print("|---|---|---|---|---|")
    for n, _, _ in BANDS:
        tb = summ["term_3a_bands"][n] if term else float("nan")
        print(f"| {n} | {tb:+.2f} | {summ['scheme_part_no_o3'][n]['contrib']:+.2f} | "
              f"{summ['scheme_part_o3'][n]['contrib']:+.2f} | {summ['lw_dn_model_minus_rrtmg'][n]['mean']:+.2f} |")


# ---------------------------------------------------------------- state
def ncep(name, var):
    import netCDF4
    with netCDF4.Dataset(ROOT / "reference/raw" / name / f"{var}.mon.ltm.1991-2020.nc") as d:
        v = d.variables[var]
        v.set_auto_maskandscale(True)
        x = np.ma.filled(v[:].astype(float), np.nan)
        return x, np.asarray(d.variables["lat"][:], float), np.asarray(d.variables["lon"][:], float), \
            np.asarray(d.variables["level"][:], float)


def to_levels(prof, lev_hpa, p_hpa, fallback):
    """NCEP profile (levels high pressure first) in ln p to p_hpa; outside its range: fallback."""
    ok = np.isfinite(prof)
    lv, pr = np.log(lev_hpa[ok][::-1]), prof[ok][::-1]
    y = np.interp(np.log(p_hpa), lv, pr)
    top = p_hpa < lev_hpa[ok].min()
    y[top] = fallback[top]
    bot = p_hpa > lev_hpa[ok].max()
    y[bot] = prof[ok][0]  # below 1000 hPa: the 1000 hPa value
    return y


def cmd_state(a):
    run = Run(a.run)
    nl, nlat, nlon = len(run.half) - 1, len(run.lat), len(run.lon)
    lons = list(range(0, nlon, a.lon_stride))
    acc = {k: np.zeros((12, nl if k in "tq" else 1, nlat, len(lons))) for k in ("t", "q", "ps", "ts")}
    cnt = np.zeros(12)
    for s in run.steps:
        mo = int(((s * run.dt) % YEAR) / (YEAR / 12.0))
        for k in acc:
            x = run.f(k, s).astype(float)
            acc[k][mo] += (x[..., lons] if x.ndim == 3 else x[None, :, lons])
        cnt[mo] += 1
    for k in acc:
        acc[k] /= cnt[:, None, None, None]
    print(f"state: {int(cnt.sum())} snapshots, {cnt.min():.0f}-{cnt.max():.0f} per month", flush=True)
    ta, la, lo, lev_t = ncep("ncep_air_p", "air")
    qa, la2, lo2, lev_q = ncep("ncep_shum_p", "shum")
    ta = ta + (273.15 if np.nanmean(ta) < 100 else 0.0)
    qa = qa / 1000.0 if np.nanmean(qa) > 0.1 else qa  # g/kg -> kg/kg
    cols, lat, w, mon = [], [], [], []
    for mo in range(12):
        for j in range(nlat):
            jn = int(np.argmin(np.abs(la - run.lat[j])))
            for ii, i in enumerate(lons):
                inn = int(np.argmin(np.abs(((lo - run.lon[i] + 180) % 360) - 180)))
                ps = acc["ps"][mo, 0, j, ii]
                ph = run.half * ps
                p = 0.5 * (ph[1:] + ph[:-1]) / 100.0
                tm, qm = acc["t"][mo, :, j, ii], np.maximum(acc["q"][mo, :, j, ii], 0.0)
                tn = to_levels(ta[mo, :, jn, inn], lev_t, p, tm)
                qn = np.maximum(to_levels(qa[mo, :, jn, inn], lev_q, p, qm), 0.0)
                base = {"ph": ph, "ts": acc["ts"][mo, 0, j, ii], "lat": run.lat[j], "ozone": True}
                cols.append({"mm": {**base, "t": tm, "q": qm}, "nm": {**base, "t": tn, "q": qm},
                             "mn": {**base, "t": tm, "q": qn}, "nn": {**base, "t": tn, "q": qn},
                             "diff_t": float(((tn - tm) * np.diff(ph))[p > 100].sum() / np.diff(ph)[p > 100].sum()),
                             "q_ratio_low": float(((qn / np.maximum(qm, 1e-12)))[(p > 300) & (p < 900)].mean())})
                lat.append(run.lat[j])
                w.append(run.w[j])
                mon.append(mo)
    lat, w = np.array(lat), np.array(w)
    print(f"state: {len(cols)} monthly-mean columns x 4 states", flush=True)
    res = {}
    for k in ("mm", "nm", "mn", "nn"):
        res[k] = np.array(_pool_map(rrtmg_lw, [c[k] for c in cols], a.procs))
    msch = toyclim([c["mm"] for c in cols], {})
    olr_s = np.array([r["olr"] for r in msch])
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "state_columns.npz", lat=lat, w=w, month=np.array(mon), olr_scheme_mm=olr_s,
             **{f"olr_{k}": v[:, 0] for k, v in res.items()}, **{f"lw_dn_{k}": v[:, 1] for k, v in res.items()})
    e = energy_terms(run)
    ceres = None
    t = run.meta["truncation"]
    rl = ROOT / f"reference/derived/t{t}/rlutcs_ceres.npy"
    if rl.exists():
        cz = np.load(rl).mean(axis=0)  # annual mean map
        ceres = float((cz.mean(axis=1) * run.w).sum() / run.w.sum())
    summ = {"run": str(run.path), "columns": len(cols),
            "olr": {k: band_stats(v[:, 0], lat, w) for k, v in res.items()},
            "olr_scheme_mm": band_stats(olr_s, lat, w),
            # contributions to (CERES - model) clear-sky OLR: NCEP state minus model state, RRTMG with O3
            "state_t": band_stats(res["nm"][:, 0] - res["mm"][:, 0], lat, w),
            "state_q": band_stats(res["mn"][:, 0] - res["mm"][:, 0], lat, w),
            "state_tq": band_stats(res["nn"][:, 0] - res["mm"][:, 0], lat, w),
            "scheme_mm_o3": band_stats(res["mm"][:, 0] - olr_s, lat, w),
            "ncep_minus_model_T_mass_weighted_p_gt_100hPa": band_stats(np.array([c["diff_t"] for c in cols]), lat, w),
            "ncep_over_model_q_300_900hPa": band_stats(np.array([c["q_ratio_low"] for c in cols]), lat, w),
            "ceres_clear_olr": ceres, "term_3a_clear_olr": e["global"]["clear_olr"] if e else None}
    (out / "state_summary.json").write_text(json.dumps(summ, indent=1))
    g = lambda k: summ[k]["global"]  # noqa: E731
    print(f"RRTMG (O3) clear-sky OLR: model state {summ['olr']['mm']['global']:.2f}, NCEP T {summ['olr']['nm']['global']:.2f}, "
          f"NCEP q {summ['olr']['mn']['global']:.2f}, NCEP T and q {summ['olr']['nn']['global']:.2f}; scheme on model state "
          f"{g('olr_scheme_mm'):.2f}; CERES {ceres}")
    print(f"state parts (RRTMG O3, NCEP - model): T {g('state_t'):+.2f}, q {g('state_q'):+.2f}, both {g('state_tq'):+.2f}")
    print("| band | T part | q part | both | scheme part (O3, monthly means) | NCEP−model T (p>100 hPa) | NCEP/model q (300–900 hPa) |")
    print("|---|---|---|---|---|---|---|")
    for n, _, _ in BANDS:
        print(f"| {n} | {summ['state_t'][n]['contrib']:+.2f} | {summ['state_q'][n]['contrib']:+.2f} | "
              f"{summ['state_tq'][n]['contrib']:+.2f} | {summ['scheme_mm_o3'][n]['contrib']:+.2f} | "
              f"{summ['ncep_minus_model_T_mass_weighted_p_gt_100hPa'][n]['mean']:+.2f} | "
              f"{summ['ncep_over_model_q_300_900hPa'][n]['mean']:.3f} |")


# ---------------------------------------------------------------- sw
def sun(orbit, t, omega):
    """Solar longitude, declination, flux and substellar longitude [rad] at model time t
    (transcribed from crates/toyclim-core/src/system/orbit.rs)."""
    e = orbit["eccentricity"]
    obl, per = np.radians(orbit["obliquity"]), np.radians(orbit["perihelion_longitude"])
    ls0 = np.radians(orbit["start_solar_longitude"])
    nu0 = ls0 - per
    ecc0 = 2.0 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu0 / 2.0))
    m = ecc0 - e * np.sin(ecc0) + 2 * np.pi * t / orbit["year"]
    ecc = m
    for _ in range(30):
        d = (ecc - e * np.sin(ecc) - m) / (1 - e * np.cos(ecc))
        ecc -= d
        if abs(d) < 1e-14:
            break
    nu = 2.0 * np.arctan2(np.sqrt(1 + e) * np.sin(ecc / 2), np.sqrt(1 - e) * np.cos(ecc / 2))
    ls = (nu + per) % (2 * np.pi)
    r = 1 - e * np.cos(ecc)
    dec = np.arcsin(np.sin(obl) * np.sin(ls))
    sub = (np.radians(orbit["substellar_lon"]) - omega * t + (ls - ls0)) % (2 * np.pi)
    return dec, orbit["instellation"] / r ** 2, sub


def melt(dry, loss, ts, tm=273.15):
    d = np.clip(ts - (tm - 1.0), 0.0, 1.0)
    return np.array(dry) - np.array(loss) * d


def rebuilt_albedo(land, sic, snw, ts):
    """Two-band albedo of a cell from its tiles (surface/albedo.rs defaults; bare sea ice)."""
    fs = snw / (snw + 8.8)
    a_land = (1 - fs) * np.array([0.15, 0.30]) + fs * melt([0.96, 0.68], [0.10, 0.15], ts)
    a_ice = melt([0.73, 0.33], [0.075, 0.075], ts)
    fo = 1.0 - land
    return land * a_land + fo * (1 - sic) * np.array([0.06, 0.06]) + fo * sic * a_ice


def cmd_sw(a):
    run = Run(a.run)
    orbit = run.meta["config"]["orbit"]
    omega = 7.292e-5  # Planet::earth rotation rate
    pre = run.meta["config"]["planet"]
    if pre.get("rotation_rate"):
        omega = float(pre["rotation_rate"])
    cols, lat, w, asr_snap, kind = [], [], [], [], []
    lat_r = np.radians(run.lat)
    for s in run.pick(a.snapshots):
        t, q, ps, ts, acs, land, sic, snw = (run.f(n, s).astype(float) for n in
                                              ("t", "q", "ps", "ts", "asr_cs", "land", "sic", "snw"))
        # the snapshot of step s holds the radiation computed in the step that ended at s, at
        # model time (s - 1) dt: the terminator of asr_cs matches that time exactly
        dec, flux, sub = sun(orbit, (s - 1) * run.dt, omega)
        for j in range(len(run.lat)):
            for i in range(0, len(run.lon), a.lon_stride):
                mu = np.sin(lat_r[j]) * np.sin(dec) + np.cos(lat_r[j]) * np.cos(dec) * np.cos(np.radians(run.lon[i]) - sub)
                lat.append(run.lat[j])
                w.append(run.w[j])
                if mu <= 0.0:
                    cols.append(None)
                    asr_snap.append(acs[j, i])
                    kind.append(-1)
                    continue
                alb = rebuilt_albedo(land[j, i], sic[j, i], max(snw[j, i], 0.0), ts[j, i])
                k = 0 if land[j, i] > 0.5 else (1 if sic[j, i] > 0.15 else 2)
                kind.append(k)
                asr_snap.append(acs[j, i])
                cols.append({"ph": run.half * ps[j, i], "t": t[:, j, i], "q": np.maximum(q[:, j, i], 0.0),
                             "ts": ts[j, i], "lat": run.lat[j], "albedo": alb, "s0": flux * mu,
                             "mu0": max(mu, 0.05)})
    lat, w, asr_snap, kind = np.array(lat), np.array(w), np.array(asr_snap), np.array(kind)
    day = np.array([c is not None for c in cols])
    dc = [c for c in cols if c is not None]
    print(f"sw: {len(cols)} columns, {day.sum()} sunlit", flush=True)
    kn = sw_knobs(run.meta)
    m = toyclim(dc, kn)
    mp_ = toyclim([{**c, "albedo": np.minimum(np.asarray(c["albedo"]) + 0.05, 1.0)} for c in dc], kn)
    r = np.array(_pool_map(rrtmg_sw, dc, a.procs))
    n = len(cols)
    up_m, up_p, up_r, asr_m, s0 = (np.zeros(n) for _ in range(5))
    up_m[day] = [x["sw_up_top"] for x in m]
    up_p[day] = [x["sw_up_top"] for x in mp_]
    up_r[day] = r[:, 0]
    s0[day] = [c["s0"] for c in dc]
    asr_m[day] = s0[day] - up_m[day]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "sw_columns.npz", lat=lat, w=w, kind=kind, s0=s0, up_model=up_m, up_model_alb05=up_p,
             up_rrtmg_o3=up_r, asr_snap=asr_snap)
    e = energy_terms(run)
    summ = {"run": str(run.path), "columns": n, "sunlit": int(day.sum()),
            "check_offline_minus_snapshot_asr_cs": band_stats(np.where(day, asr_m - asr_snap, 0.0), lat, w),
            "insolation_sampled": band_stats(s0, lat, w),
            # scheme part of the 3a clear-sky SW term (model reflects too little > 0): RRTMG - scheme
            "scheme_part_o3": band_stats(up_r - up_m, lat, w),
            "reflection_per_0.05_albedo": band_stats(up_p - up_m, lat, w),
            "by_kind": {}, "term_3a_clear_sw": e["global"]["clear_sw_refl"] if e else None,
            "term_3a_bands": {b: e["bands"][b]["contrib"]["clear_sw_refl"] for b, _, _ in BANDS} if e else None}
    for k, name in [(0, "land"), (1, "sea_ice"), (2, "open_ocean")]:
        sel = kind == k
        summ["by_kind"][name] = {
            "scheme_part_contrib": band_stats(np.where(sel, up_r - up_m, 0.0), lat, w),
            "per_0.05_contrib": band_stats(np.where(sel, up_p - up_m, 0.0), lat, w),
            "check_contrib": band_stats(np.where(sel & day, asr_m - asr_snap, 0.0), lat, w)}
    (out / "sw_summary.json").write_text(json.dumps(summ, indent=1))
    g = lambda k: summ[k]["global"]  # noqa: E731
    print(f"sampled insolation {g('insolation_sampled'):.2f}; offline - snapshot asr_cs {g('check_offline_minus_snapshot_asr_cs'):+.2f}")
    if e:
        print(f"3a clear-sky SW term {summ['term_3a_clear_sw']:+.2f}: scheme part {g('scheme_part_o3'):+.2f}")
    print("| band | 3a term | scheme part | offline − snapshot ASR_cs | reflection per +0.05 albedo | albedo change to close the term |")
    print("|---|---|---|---|---|---|")
    for b, _, _ in BANDS:
        tb = summ["term_3a_bands"][b] if e else float("nan")
        sp, rp = summ["scheme_part_o3"][b]["contrib"], summ["reflection_per_0.05_albedo"][b]["contrib"]
        print(f"| {b} | {tb:+.2f} | {sp:+.2f} | {summ['check_offline_minus_snapshot_asr_cs'][b]['contrib']:+.2f} | "
              f"{rp:+.2f} | {0.05 * (tb - sp) / rp if rp > 0 else float('nan'):+.3f} |")


# ---------------------------------------------------------------- fig
def zonal(lat, w, x):
    la = np.unique(lat)
    return la, np.array([np.average(x[lat == v], weights=w[lat == v]) for v in la])


def cmd_fig(a):
    """Zonal means of the 3a terms and their attribution (needs lw, state and sw outputs in --out)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(ROOT / "tools"))
    import energy_diag as ed
    run = Run(a.run)
    d = pathlib.Path(a.out)
    c = run.path / "climatology"
    t = run.meta["truncation"]
    pz = ed.parts(ed.fields_model(c), ed.fields_ceres(t))
    lw, stt, sw = (np.load(d / f) for f in ("lw_columns.npz", "state_columns.npz", "sw_columns.npz"))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    a0 = ax[0]
    a0.plot(run.lat, pz["clear_olr"].mean(axis=1), "k", lw=2, label="3a term: CERES − model clear-sky OLR")
    a0.plot(*zonal(lw["lat"], lw["w"], lw["olr_rrtmg"] - lw["olr_model"]), label="scheme part, RRTMG without O₃ (P3 reference)")
    a0.plot(*zonal(lw["lat"], lw["w"], lw["olr_rrtmg_o3"] - lw["olr_model"]), label="scheme part, RRTMG with O₃ (Earth)")
    a0.plot(*zonal(stt["lat"], stt["w"], stt["olr_mn"] - stt["olr_mm"]), "--", label="state part: NCEP q (RRTMG, O₃)")
    a0.plot(*zonal(stt["lat"], stt["w"], stt["olr_nm"] - stt["olr_mm"]), ":", label="state part: NCEP T (RRTMG, O₃)")
    a0.set(title="Clear-sky OLR term and its attribution, T42 gate A", xlabel="latitude [°]", ylabel="W m⁻² (zonal mean)")
    a1 = ax[1]
    a1.plot(run.lat, pz["clear_sw_refl"].mean(axis=1), "k", lw=2, label="3a term: clear-sky SW reflection (CERES − model)")
    a1.plot(*zonal(sw["lat"], sw["w"], sw["up_rrtmg_o3"] - sw["up_model"]), label="scheme part (RRTMG − scheme reflection)")
    a1.set(title="Clear-sky SW reflection term, T42 gate A", xlabel="latitude [°]", ylabel="W m⁻² (zonal mean)")
    for x in ax:
        x.axhline(0, color="0.6", lw=0.6)
        x.grid(alpha=0.3)
        x.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(a.fig, dpi=120)


# ---------------------------------------------------------------- terms (step 3a-c)
JIN_P = [0.0088445, -1.03884, 4.008862, -4.98572, 2.366114, -4.4432, 0.70689245, -7.840964, -3.5638735,
         -2.358853, 10.05397]


def fresnel(n, mu):
    """Flat-surface Fresnel reflectance, unpolarised, incidence cos mu."""
    mu = np.clip(mu, 1e-6, 1.0)
    si = np.sqrt(1 - mu ** 2)
    st = si / n
    ct = np.sqrt(1 - st ** 2)
    rs = ((mu - n * ct) / (mu + n * ct)) ** 2
    rp = ((ct - n * mu) / (ct + n * mu)) ** 2
    return 0.5 * (rs + rp)


def jin_ocean(mu, wind, fdif, n=1.34):
    """Broadband ocean albedo, Jin et al. (2006) eqs. 1, 2, 4, 10."""
    sg = np.sqrt(0.003 + 0.00512 * wind)
    p = JIN_P
    f = (p[0] + p[1] * mu + p[2] * mu ** 2 + p[3] * mu ** 3 + p[4] * sg + p[5] * mu * sg) * \
        np.exp(p[6] + p[7] * mu + p[8] * mu ** 2 + p[9] * sg + p[10] * mu * sg)
    a_dir = fresnel(n, mu) - f  # n = 1.34: r_f(n)/r_f(1.34) = 1
    a_dif = -0.1479 - 0.0161 * sg + 0.1609 * n - 0.0193 * n * sg
    return (1 - fdif) * a_dir + fdif * a_dif + 0.006, a_dif + 0.006


def ceres_background_albedo(run, stat="median"):
    """CERES clear-sky surface albedo of the snow-free months (albedo < 0.45) of each 1° cell, their
    median (`stat` = "median") or the darkest month ("min"); NaN where no month is snow-free; mean
    onto the model grid."""
    import netCDF4
    d = netCDF4.Dataset(ROOT / "reference/raw/ceres_ebaf/CERES_EBAF_Ed4.1_2001-2020.nc")
    up, dn = (np.asarray(d.variables[v][:], float) for v in ("sfc_sw_up_clr_t_mon", "sfc_sw_down_clr_t_mon"))
    la, lo = np.asarray(d.variables["lat"][:], float), np.asarray(d.variables["lon"][:], float)
    alb = np.where(dn > 20.0, up / np.maximum(dn, 1e-9), np.nan)
    free = np.where(alb < 0.45, alb, np.nan)
    amin = np.nanmin(free, axis=0) if stat == "min" else np.nanmedian(free, axis=0)
    out = np.full((len(run.lat), len(run.lon)), np.nan)
    dla, dlo = abs(run.lat[0] - run.lat[1]) / 2, (run.lon[1] - run.lon[0]) / 2
    for j, y in enumerate(run.lat):
        sj = np.abs(la - y) <= dla
        for i, x in enumerate(run.lon):
            si = np.abs(((lo - x + 180) % 360) - 180) <= dlo
            b = amin[np.ix_(sj, si)]
            if np.isfinite(b).mean() > 0.5:
                out[j, i] = np.nanmean(b)
    return out


def cmd_terms(a):
    run = Run(a.run)
    orbit = run.meta["config"]["orbit"]
    omega = float(run.meta["config"]["planet"].get("rotation_rate") or 7.292e-5)
    lat_r = np.radians(run.lat)
    fv = 0.48815  # visible_fraction(5772 K) of surface/albedo.rs
    soil = ceres_background_albedo(run, a.soil_stat)
    cols, w, lat, kind, clt, var = [], [], [], [], [], {k: [] for k in ("snow_ice", "soil", "ocean", "ocean_dif")}
    for s in run.pick(a.snapshots):
        ts, land, sic, snw, cl = (run.f(n, s).astype(float) for n in ("ts", "land", "sic", "snw", "clt"))
        t, q, ps = (run.f(n, s).astype(float) for n in ("t", "q", "ps"))
        dec, flux, sub = sun(orbit, (s - 1) * run.dt, omega)
        for j in range(len(run.lat)):
            for i in range(0, len(run.lon), a.lon_stride):
                mu = np.sin(lat_r[j]) * np.sin(dec) + np.cos(lat_r[j]) * np.cos(dec) * np.cos(np.radians(run.lon[i]) - sub)
                if mu <= 0.0:
                    continue
                L, A, S, T = land[j, i], sic[j, i], max(snw[j, i], 0.0), ts[j, i]
                base = rebuilt_albedo(L, A, S, T)
                fo = 1.0 - L
                # (a) snow at 0.5 m on the prescribed ice (cover 0.5 / 0.52)
                fs = 0.5 / 0.52
                ice_snow = (1 - fs) * melt([0.73, 0.33], [0.075, 0.075], T) + fs * melt([0.96, 0.68], [0.10, 0.15], T)
                a_ice = base + fo * A * (ice_snow - melt([0.73, 0.33], [0.075, 0.075], T))
                # (b) background albedo map for the snow-free land part
                ab = soil[j, i]
                if np.isfinite(ab) and L > 0:
                    v = ab / (fv + 2 * (1 - fv))
                    fsn = S / (S + 8.8)
                    a_soil = base + L * (1 - fsn) * (np.array([v, 2 * v]) - np.array([0.15, 0.30]))
                else:
                    a_soil = base
                # (c) ocean, Jin et al. form
                oc, ocd = jin_ocean(max(mu, 0.05), a.wind, a.fdif)
                a_oc = base + fo * (1 - A) * (oc - 0.06)
                a_ocd = base + fo * (1 - A) * (ocd - 0.06)
                c = {"ph": run.half * ps[j, i], "t": t[:, j, i], "q": np.maximum(q[:, j, i], 0.0), "ts": T,
                     "lat": run.lat[j], "albedo": base, "s0": flux * mu, "mu0": max(mu, 0.05)}
                cols.append(c)
                for k, x in (("snow_ice", a_ice), ("soil", a_soil), ("ocean", a_oc), ("ocean_dif", a_ocd)):
                    var[k].append(np.clip(x, 0.0, 1.0))
                w.append(run.w[j])
                lat.append(run.lat[j])
                kind.append(0 if L > 0.5 else (1 if A > 0.15 else 2))
                clt.append(cl[j, i])
    # all columns (incl. night) count in the area mean: weight sum over all sampled columns
    nall = len(run.pick(a.snapshots)) * len(range(0, len(run.lon), a.lon_stride))
    wsum = nall * run.w.sum()
    w, lat, clt = np.array(w), np.array(lat), np.array(clt)
    kn = sw_knobs(run.meta)
    up0 = np.array([x["sw_up_top"] for x in toyclim(cols, kn)])
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {"run": str(run.path), "wind": a.wind, "fdif": a.fdif, "soil_stat": a.soil_stat, "sunlit_columns": len(cols),
           "soil_map_cells": int(np.isfinite(soil).sum())}
    arrs = {"lat": lat, "w": w, "clt": clt, "kind": np.array(kind), "up_base": up0}
    for k, alb in var.items():
        up = np.array([x["sw_up_top"] for x in toyclim([{**c, "albedo": al} for c, al in zip(cols, alb)], kn)])
        d = -(up - up0)  # net TOA change [W m-2], positive = more absorbed
        arrs[f"up_{k}"] = up
        g = lambda x: float((x * w).sum() / wsum)  # noqa: E731
        res[k] = {"clear": g(d), "masked": g(d * (1 - clt)),
                  "bands_clear": {n: float((d * w)[(lat >= lo) & (lat < hi)].sum() / wsum) for n, lo, hi in BANDS}}
        print(f"{k}: net TOA change clear-sky {res[k]['clear']:+.3f}, cloud-masked {res[k]['masked']:+.3f} W m-2",
              flush=True)
    # sun-weighted ocean albedo of the Jin form over the sampled open-ocean columns
    oc = np.array(kind) == 2
    s0 = np.array([c["s0"] for c in cols])
    a_j = np.array([jin_ocean(c["mu0"], a.wind, a.fdif)[0] for c in cols])
    res["jin_sun_weighted_open_ocean"] = float((a_j * s0 * w)[oc].sum() / (s0 * w)[oc].sum())
    res["jin_diffuse"] = float(jin_ocean(0.5, a.wind, a.fdif)[1])
    np.savez(out / "terms_columns.npz", **arrs)
    np.save(out / "soil_map.npy", soil)
    (out / "terms_summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if not isinstance(v, dict)}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["lw", "state", "sw", "fig", "terms"])
    ap.add_argument("run")
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshots", type=int, default=24)
    ap.add_argument("--lon-stride", type=int, default=8)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--fig", help="fig: output PNG")
    ap.add_argument("--wind", type=float, default=7.0, help="terms: 10 m wind for the ocean albedo [m s-1]")
    ap.add_argument("--soil-stat", choices=["median", "min"], default="median",
                    help="terms: statistic of the snow-free months for the land map")
    ap.add_argument("--fdif", type=float, default=0.15, help="terms: clear-sky diffuse fraction at the surface")
    a = ap.parse_args()
    if not BIN.exists():
        sys.exit(f"{BIN} missing: cargo build --release")
    {"lw": cmd_lw, "state": cmd_state, "sw": cmd_sw, "fig": cmd_fig, "terms": cmd_terms}[a.cmd](a)


if __name__ == "__main__":
    main()
