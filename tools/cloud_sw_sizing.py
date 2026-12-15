"""Offline sizing of the shortwave cloud effect under red stars (owner decision on questions 39 and 42 of
2026-12-15, ruling 4 and step 2). Nothing here changes the model or tunes anything.

On the sunlit columns of a saved run, the model's own clouds (the cloud memory the radiation reads: fraction,
in-cloud liquid and ice path per layer) are given to two codes under the run's star:
  - the model's scheme, through `toyclim radiation` (the same code as in the model, cloud optics of the
    `[clouds]` defaults: r_e 10 / 30 um, two-column maximum-random overlap);
  - RRTMG_SW (climlab 0.9.2), the reference of question 39, with the star imposed band by band through
    `bndsolvar` (tools/redstar_sw.py), the same fraction and in-cloud paths, the same effective radii, and
    maximum-random overlap (icld = 2, McICA). Liquid optics Hu & Stamnes (liqflgsw 1), ice Ebert & Curry
    (iceflgsw 1); the model uses Slingo (1989) and Ebert & Curry (1992), four bands combined by the star's flux.

    .rrtmg/bin/python -I tools/cloud_sw_sizing.py <run> --case yang|hab1|earth --out <dir> [--procs 8]

What it reports (weighted by the incident flux over the selected columns, so a ratio is an albedo of the
sunlit hemisphere; the night side reflects nothing, so it is the planetary albedo of those columns):
  - reflected flux (all-sky and clear-sky) and the shortwave cloud effect CRE_SW = up_clear - up_all (sign: <0
    cools), model against RRTMG, and RRTMG's cloud effect split into the visible (> 12850 cm-1, < 0.78 um)
    and the near-infrared bands;
  - (a) cloud optics: RRTMG minus model for the identical cloud;
  - (b) too little cloud: RRTMG with the day-side cover raised to a stated cover, the model's in-cloud water
    kept, and with the in-cloud water scaled by factors; the factor that would reach a stated albedo.

Cloud memory from the snapshots: `cl` (fraction) and `cldwp` (in-cloud liquid + ice path per layer). The
ice share is not saved; it is rebuilt with the model's own ramp f_ice = clamp((273.15 K - T) / 20 K, 0, 1)
on the snapshot T (checked on the THAI Hab 1 restart memory: 0.554 rebuilt against 0.547 exact).
Gravity: Earth's in both codes (RRTMG has no other); the cloud paths are absolute, the gas columns follow dp.

Surface: ice-free ocean 0.06 in both bands. Columns with sea ice (Hab 1 only): one broadband albedo per
column, inverted from the run's own clear-sky reflected flux (rsdt - asr_cs) with the model's offline scheme,
used in both codes. Yang: columns with ice are left out (their share of the incident flux is printed).
Earth (control): the run's ice-free ocean columns (land 0, sic 0) under the Sun placed at an equinox noon
geometry (sub-solar point 0 N, 180 E; 1361 W m-2): the run saved no rsdt and has a diurnal cycle.
"""
import argparse
import json
import pathlib
import sys
import tempfile
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_radiation as cr  # noqa: E402
import redstar_sw as rs  # noqa: E402

T_FREEZE, ICE_RAMP = 273.15, 20.0
R_LIQ, R_ICE = 10.0, 30.0
VIS = np.array([b[0] >= 12850 for b in rs.BANDS])  # RRTMG bands wholly below 0.78 um

CASES = {
    # star T_eff (None = RRTMG's Kurucz Sun), gases of the RRTMG column, CO2 of the model column [ppm]
    "yang": {"t_eff": 3400.0, "gases": "n2", "co2": 0.0, "s0": 1600.0},
    "hab1": {"t_eff": 2600.0, "gases": "thai", "co2": 400.0, "s0": 900.0},
    "earth": {"t_eff": None, "gases": "earth_no_o3", "co2": 400.0, "s0": 1361.0},
}
GASES = dict(rs.GASES)
GASES["thai"] = {**rs.GASES["n2"], "CO2": 400e-6}
GASES["earth_no_o3"] = {"CO2": 400e-6}


def rrtmg(c):
    """RRTMG_SW all-sky and clear-sky fluxes of one column; c['bnd'] the band factors of the star."""
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    ph = np.asarray(c["p_half"])
    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(np.asarray(c["t"]).copy(), domain=atm), "Ts": Field([c["ts"]], domain=sfc)}
    out = {}
    for tag, bnd in c["bnds"].items():
        r = climlab.radiation.RRTMG(state=st, specific_humidity=np.asarray(c["q"]).copy(), albedo=c["albedo"][0],
                                    insolation=c["s0"], coszen=c["mu0"], isolvar=-1,
                                    bndsolvar=np.asarray(bnd, float), icld=2,
                                    cldfrac=np.asarray(c["frac"]), clwp=1e3 * np.asarray(c["lwp"]),
                                    ciwp=1e3 * np.asarray(c["iwp"]), r_liq=R_LIQ + 0 * np.asarray(c["frac"]),
                                    r_ice=R_ICE + 0 * np.asarray(c["frac"]))
        for k, v in GASES[c["gases"]].items():
            r.absorber_vmr[k] = v
        r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
        r.compute_diagnostics()
        d = r.diagnostics
        out[tag] = (float(np.asarray(d["SW_flux_up"]).ravel()[0]), float(np.asarray(d["SW_flux_up_clr"]).ravel()[0]))
    return out


def model(cols, knobs=None):
    keep = ("p_half", "t", "q", "ts", "albedo", "s0", "mu0", "t_eff", "co2_ppm", "cloud", "mu_min")
    with tempfile.TemporaryDirectory() as tmp:
        return cr.toyclim(knobs or {}, [{k: v for k, v in c.items() if k in keep} for c in cols], pathlib.Path(tmp))


def snapshots(run, case, n_snap):
    names = sorted((run / "fields").glob("cldwp_*.npy"), key=lambda p: int(p.stem.split("_")[1]))
    if case == "earth":  # one per season of the last year (snapshots every 5 days)
        return [names[-1 - 18 * i].stem.split("_", 1)[1] for i in range(n_snap)]
    return [p.stem.split("_", 1)[1] for p in names[-n_snap:]]  # the last n_snap (after the spin-up)


def columns(run, case, n_snap, stride):
    cfg = CASES[case]
    meta = json.loads((run / "meta.json").read_text())
    lat, lon, w = (np.asarray(meta["grid"][k]) for k in ("lat", "lon", "weights"))
    half = cr.l26_half()
    t_eff = cfg["t_eff"] or 5772.0
    bnd_all = rs.band_factors(cfg["t_eff"])
    bnds = {"all": bnd_all.tolist(), "vis": np.where(VIS, bnd_all, 0.0).tolist()}
    cols, wts, skipped = [], [], [0.0, 0.0]
    tags = snapshots(run, case, n_snap)
    for tag in tags:
        f = lambda n: np.load(run / "fields" / f"{n}_{tag}.npy").astype(float)  # noqa: E731
        t, q, ts, ps, cl, wp = f("t"), f("q"), f("ts"), f("ps"), f("cl"), f("cldwp")
        sic = f("sic")
        land = f("land") if case == "earth" else np.zeros_like(ts)
        rsdt = f("rsdt") if (run / "fields" / f"rsdt_{tag}.npy").exists() else None
        up_cs = rsdt - f("asr_cs") if rsdt is not None else None
        fi = np.clip((T_FREEZE - t) / ICE_RAMP, 0.0, 1.0)
        for j in range(len(lat)):
            for i in range(0, len(lon), stride):
                if rsdt is not None:
                    sw = rsdt[j, i]
                    mu = sw / cfg["s0"]
                else:
                    mu = np.cos(lat[j]) * np.cos(lon[i] - np.pi)
                    sw = cfg["s0"] * mu
                if mu <= 0.05:
                    continue
                if land[j, i] > 0 or (case != "hab1" and sic[j, i] > 0.01):
                    skipped[0] += w[j] * sw
                    continue
                skipped[1] += w[j] * sw
                c = {"p_half": (half * ps[j, i]).tolist(), "t": t[:, j, i].tolist(),
                     "q": np.maximum(q[:, j, i], 0).tolist(), "ts": float(ts[j, i]), "albedo": [0.06, 0.06],
                     "s0": float(sw), "mu0": float(mu), "t_eff": t_eff, "co2_ppm": cfg["co2"], "mu_min": 0.05,
                     "frac": np.clip(cl[:, j, i], 0, 1).tolist(), "lwp": ((1 - fi[:, j, i]) * wp[:, j, i]).tolist(),
                     "iwp": (fi[:, j, i] * wp[:, j, i]).tolist(), "gases": cfg["gases"], "bnds": bnds,
                     "sic": float(sic[j, i]), "up_cs_run": None if up_cs is None else float(up_cs[j, i]),
                     "up_run": None if rsdt is None else float(rsdt[j, i] - f("asr")[j, i])}
                cols.append(c)
                wts.append(w[j])
    return cols, np.asarray(wts), tags, skipped


def with_cloud(c, frac=None, scale=1.0):
    f = np.asarray(c["frac"] if frac is None else frac)
    lwp, iwp = scale * np.asarray(c["lwp"]), scale * np.asarray(c["iwp"])
    return {**c, "frac": f.tolist(), "lwp": lwp.tolist(), "iwp": iwp.tolist(),
            "cloud": np.concatenate([f, lwp, iwp]).tolist()}


def invert_albedo(cols):
    """Broadband surface albedo of the columns with sea ice, from the run's clear-sky reflected flux."""
    ice = [i for i, c in enumerate(cols) if c["sic"] > 0.01 and c["up_cs_run"] is not None]
    if not ice:
        return 0
    grid = [0.06, 0.3, 0.55, 0.8]
    ups = []
    for a in grid:
        r = model([{**cols[i], "albedo": [a, a]} for i in ice])
        ups.append([x["sw_up_top"] for x in r])
    ups = np.asarray(ups)
    for n, i in enumerate(ice):
        a = float(np.interp(cols[i]["up_cs_run"], ups[:, n], grid, left=0.06, right=0.8))
        cols[i]["albedo"] = [a, a]
    return len(ice)


def deck(c, low, high):
    """Cover raised to at least `low` below sigma 0.68 and `high` above sigma 0.44 where the model has cloud
    water capacity (the in-cloud water of a layer is kept; layers the model leaves at zero water get the
    in-cloud water of the model's formula, r = min(beta q_sat, r_max), from the stored path of a neighbour is
    not attempted: they stay clear)."""
    ph = np.asarray(c["p_half"])
    sig = 0.5 * (ph[:-1] + ph[1:]) / ph[-1]
    f = np.asarray(c["frac"]).copy()
    has = (np.asarray(c["lwp"]) + np.asarray(c["iwp"])) > 0
    f = np.where(has & (sig >= 0.68), np.maximum(f, low), f)
    f = np.where(has & (sig <= 0.44), np.maximum(f, high), f)
    return f


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--case", choices=list(CASES), required=True)
    ap.add_argument("--snapshots", type=int, default=4)
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--deck", type=float, nargs=2, default=[0.8, 0.6], help="low and high cover of the deck test")
    ap.add_argument("--scales", type=float, nargs="*", default=[2.0, 4.0, 8.0])
    ap.add_argument("--reach", type=float, default=None,
                    help="an albedo (a published comparison value, never a target) for the water factor of the scaling test")
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    run = pathlib.Path(a.run)
    cols, wts, tags, skipped = columns(run, a.case, a.snapshots, a.stride)
    n_ice = invert_albedo(cols)
    cols = [with_cloud(c) for c in cols]
    print(f"{run} ({a.case}): snapshots {tags}; {len(cols)} sunlit columns ({n_ice} with sea ice, albedo inverted); "
          f"incident flux left out (land or ice): {skipped[0] / max(sum(skipped), 1e-30):.3f}")
    s_in = np.array([c["s0"] for c in cols])
    W = np.sum(wts * s_in)

    def frac_of(x):
        return float(np.sum(wts * np.asarray(x)) / W)

    def mean_flux(x):  # day-side mean flux of the selected columns [W m-2]
        return float(np.sum(wts * np.asarray(x)) / np.sum(wts))

    variants = {"model cloud": cols,
                f"deck {a.deck[0]:.2f}/{a.deck[1]:.2f}": [with_cloud(c, frac=deck(c, *a.deck)) for c in cols]}
    for s in a.scales:
        variants[f"deck, water x{s:g}"] = [with_cloud(c, frac=deck(c, *a.deck), scale=s) for c in cols]
        variants[f"model cover, water x{s:g}"] = [with_cloud(c, scale=s) for c in cols]
    res = {"n": len(cols), "tags": tags, "skipped": skipped, "rows": {}}
    m_clr = model([{**c, "cloud": None} for c in cols])
    with Pool(a.procs) as pool:
        for name, cs in variants.items():
            m = model(cs)
            ref = pool.map(rrtmg, cs)
            up_m = [x["sw_up_top"] for x in m]
            up_r = [x["all"][0] for x in ref]
            upc_r = [x["all"][1] for x in ref]
            vis_r = [x["vis"][0] for x in ref]
            visc_r = [x["vis"][1] for x in ref]
            upc_m = [x["sw_up_top"] for x in m_clr]
            row = {"albedo_model": frac_of(up_m), "albedo_rrtmg": frac_of(up_r),
                   "albedo_clear_model": frac_of(upc_m), "albedo_clear_rrtmg": frac_of(upc_r),
                   "up_model": mean_flux(up_m), "up_rrtmg": mean_flux(up_r),
                   "cre_model": mean_flux(np.subtract(upc_m, up_m)), "cre_rrtmg": mean_flux(np.subtract(upc_r, up_r)),
                   "cre_rrtmg_vis": mean_flux(np.subtract(visc_r, vis_r)),  # CRE_SW = up_clear - up_all (< 0)
                   "incident": mean_flux(s_in),
                   "cover_mr": mean_flux([cr_cover(c["frac"]) for c in cs])}
            row["cre_rrtmg_nir"] = row["cre_rrtmg"] - row["cre_rrtmg_vis"]
            res["rows"][name] = row
            print(f"  {name:26s} albedo model {row['albedo_model']:.4f} RRTMG {row['albedo_rrtmg']:.4f} "
                  f"(clear {row['albedo_clear_model']:.4f} / {row['albedo_clear_rrtmg']:.4f}); CRE_SW model "
                  f"{row['cre_model']:7.2f} RRTMG {row['cre_rrtmg']:7.2f} (vis {row['cre_rrtmg_vis']:7.2f}, "
                  f"NIR {row['cre_rrtmg_nir']:7.2f}) W m-2 of {row['incident']:.1f}; cover {row['cover_mr']:.3f}")
    run_up = [c["up_run"] for c in cols]
    if all(x is not None for x in run_up):
        res["albedo_run"] = frac_of(run_up)
        print(f"  the run's own all-sky albedo of these columns: {res['albedo_run']:.4f}")
    if a.reach is not None:
        for kind in ("deck", "model cover"):
            pts = sorted([(1.0, res["rows"]["model cloud" if kind == "model cover" else
                                            f"deck {a.deck[0]:.2f}/{a.deck[1]:.2f}"]["albedo_rrtmg"])]
                         + [(s, res["rows"][f"{kind}, water x{s:g}"]["albedo_rrtmg"]) for s in a.scales])
            xs, ys = zip(*pts)
            k = float(np.interp(a.reach, ys, xs, left=np.nan, right=np.nan)) if np.all(np.diff(ys) > 0) else np.nan
            res[f"scale_to_reach_{kind}"] = k
            print(f"  RRTMG, {kind}: water factor reaching albedo {a.reach}: {k:.2f} (nan = outside x1..x{max(xs):g})")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / f"cloud_sw_{a.case}.json").write_text(json.dumps(res, indent=1))


def cr_cover(frac):
    clear, prev = 1.0, 0.0
    for ck in np.clip(frac, 0, 1):
        clear = clear * (1 - max(prev, ck)) / (1 - prev) if prev < 1 - 1e-12 else 0.0
        prev = ck
    return 1 - clear


if __name__ == "__main__":
    main()
