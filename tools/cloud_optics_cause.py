"""Cause of the weak near-infrared cloud reflection under red stars (owner decision on questions 43-45 of
2026-12-16, ruling 1, first part: "state the cause in the code"). Diagnosis only; nothing here changes the model.

The model's cloud optics (`physics/radiation/cloud_optics.rs`) give each model shortwave band one set of cloud
properties (tau, omega, g): the visible band Slingo (1989) band 1, and *both* near-infrared pseudo-bands one set
combined from Slingo bands 2-4 (0.69-1.19, 1.19-2.38, 2.38-4.0 um) with the star's flux in each as weights
(tau, tau*omega, tau*omega*g averaged). The question is which step loses the reflection. RRTMG_SW (climlab
0.9.2; the reference of questions 39 and 44) is given the cloud optics directly (inflgsw = 0, a value per RRTMG
band), on the same sunlit columns and with the same cloud memory as `tools/cloud_sw_sizing.py`:

  R0  RRTMG's own optics (Hu & Stamnes liquid, Ebert & Curry ice; as in question 44);
  R1  Slingo (1989) liquid and Ebert & Curry (1992) ice, coefficients as in the model (transcribed from the
      NCAR CAM source), each RRTMG band given the Slingo band it overlaps most: per-band optics;
  R2  the model's two sets: RRTMG bands below 0.78 um the model's visible set, every other band the model's
      single combined near-infrared set (weights from the star, as in the model);
  M   the model's own scheme offline (`toyclim radiation`).

R1 - R0: the published parameterization against RRTMG's; R2 - R1: what the combination into one near-infrared
set costs, inside the same radiative transfer; M - R2: the model's gas and two-stream structure with the same
cloud optics. fsfc = g^2 (delta-Eddington scaling inside RRTMG).

    .rrtmg/bin/python -I tools/cloud_optics_cause.py <run> --case hab1|yang|earth --out <dir> [--procs 8]
"""
import argparse
import json
import pathlib
import sys
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cloud_sw_sizing as cs  # noqa: E402
import redstar_sw as rs  # noqa: E402

# the model's constants (cloud_optics.rs), [a, b, c, d, e, f] per Slingo band
SLINGO = np.array([[2.817e-2, 1.305, -5.62e-8, 1.63e-7, 0.829, 2.482e-3],
                   [2.682e-2, 1.346, -6.94e-6, 2.35e-5, 0.794, 4.226e-3],
                   [2.264e-2, 1.454, 4.64e-4, 1.24e-3, 0.754, 6.560e-3],
                   [1.281e-2, 1.641, 0.201, 7.56e-3, 0.826, 4.353e-3]])
EBERT_CURRY = np.array([[3.448e-3, 2.431, 1.00e-5, 0.0, 0.7661, 5.851e-4],
                        [3.448e-3, 2.431, 1.10e-4, 1.405e-5, 0.7730, 5.665e-4],
                        [3.448e-3, 2.431, 1.861e-2, 8.328e-4, 0.794, 7.267e-4],
                        [3.448e-3, 2.431, 0.46658, 2.05e-5, 0.9595, 1.076e-4]])
EDGES_UM = [0.25, 0.69, 1.19, 2.38, 4.0]
R_LIQ, R_ICE = 10.0, 30.0


def band(c, r):
    """(k_ext [m2 kg-1], omega, g) of one band, as `band` in cloud_optics.rs."""
    return 1000.0 * (c[0] + c[1] / r), min(1.0 - c[2] - c[3] * r, 1.0 - 1e-9), c[4] + c[5] * r


def combine(bands, w):
    t = sum(x * b[0] for b, x in zip(bands, w))
    ws = sum(x * b[0] * b[1] for b, x in zip(bands, w))
    wsg = sum(x * b[0] * b[1] * b[2] for b, x in zip(bands, w))
    s = sum(w)
    return t / s, ws / t, wsg / ws


def slingo_band_of(nu_lo, nu_hi):
    """Slingo band (0-3) with the largest overlap with an RRTMG band [cm-1]; beyond 4 um: band 4."""
    lo, hi = 1e4 / nu_hi, 1e4 / nu_lo
    ov = [max(0.0, min(hi, EDGES_UM[i + 1]) - max(lo, EDGES_UM[i])) for i in range(4)]
    return int(np.argmax(ov)) if max(ov) > 0 else 3


def per_band_sets(t_eff, mode):
    """Per RRTMG band: ((k, w, g) liquid, (k, w, g) ice)."""
    liq = [band(SLINGO[i], R_LIQ) for i in range(4)]
    ice = [band(EBERT_CURRY[i], R_ICE) for i in range(4)]
    if mode == "R1":
        return [(liq[slingo_band_of(*b)], ice[slingo_band_of(*b)]) for b in rs.BANDS]
    w = [rs.planck_fraction(1e4 / EDGES_UM[i + 1], 1e4 / EDGES_UM[i], t_eff) for i in (1, 2, 3)]
    nir = (combine(liq[1:], w), combine(ice[1:], w))
    return [((liq[0], ice[0]) if b[0] >= 12850 else nir) for b in rs.BANDS]


def rrtmg_direct(c):
    """RRTMG_SW all-sky and clear-sky reflected flux with in-cloud optics given per band."""
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    ph = np.asarray(c["p_half"])
    lev = Axis(axis_type="lev", bounds=ph / 100.0)
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(np.asarray(c["t"]).copy(), domain=atm), "Ts": Field([c["ts"]], domain=sfc)}
    lwp, iwp = np.asarray(c["lwp"]), np.asarray(c["iwp"])
    sets = c["sets"]
    nl = len(lwp)
    tau, ssa, asm = (np.zeros((14, 1, nl)) for _ in range(3))
    for b, ((kl, wl, gl), (ki, wi, gi)) in enumerate(sets):
        tl, ti = lwp * kl, iwp * ki
        t = tl + ti
        s = tl * wl + ti * wi
        sg = tl * wl * gl + ti * wi * gi
        ok = t > 0
        # RRTM order: surface first
        tau[b, 0] = t[::-1]
        ssa[b, 0] = np.where(ok, s / np.where(ok, t, 1), 0.0)[::-1]
        asm[b, 0] = np.where(ok, sg / np.where(s > 0, s, 1), 0.0)[::-1]
    r = climlab.radiation.RRTMG(state=st, specific_humidity=np.asarray(c["q"]).copy(), albedo=c["albedo"][0],
                                insolation=c["s0"], coszen=c["mu0"], isolvar=-1,
                                bndsolvar=np.asarray(c["bnd"], float), icld=2, inflgsw=0,
                                cldfrac=np.asarray(c["frac"]), clwp=1e3 * lwp, ciwp=1e3 * iwp,
                                r_liq=R_LIQ + 0 * lwp, r_ice=R_ICE + 0 * lwp)
    for k, v in cs.GASES[c["gases"]].items():
        r.absorber_vmr[k] = v
    r.absorber_vmr["O3"] = 0.0 * r.absorber_vmr["O3"]
    sw = r.subprocess["SW"]
    orig = sw._prepare_sw_arguments

    def patched():
        a = orig()
        a[37], a[38], a[39], a[40] = tau, ssa, asm, asm ** 2  # tauc, ssac, asmc, fsfc
        return a

    sw._prepare_sw_arguments = patched
    r.compute_diagnostics()
    d = r.diagnostics
    return float(np.asarray(d["SW_flux_up"]).ravel()[0]), float(np.asarray(d["SW_flux_up_clr"]).ravel()[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--case", choices=list(cs.CASES), required=True)
    ap.add_argument("--snapshots", type=int, default=4)
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    run = pathlib.Path(a.run)
    cols, wts, tags, skipped = cs.columns(run, a.case, a.snapshots, a.stride)
    cs.invert_albedo(cols)
    cols = [cs.with_cloud(c) for c in cols]
    t_eff = cs.CASES[a.case]["t_eff"] or 5772.0
    bnd = rs.band_factors(cs.CASES[a.case]["t_eff"]).tolist()
    s_in = np.array([c["s0"] for c in cols])

    def mean_flux(x):
        return float(np.sum(wts * np.asarray(x)) / np.sum(wts))

    res = {"run": str(run), "case": a.case, "n": len(cols), "tags": tags, "incident": mean_flux(s_in), "rows": {}}
    print(f"{run} ({a.case}): {len(cols)} sunlit columns, incident {res['incident']:.1f} W m-2")
    with Pool(a.procs) as pool:
        ref = pool.map(cs.rrtmg, cols)
        up0 = [x["all"][0] for x in ref]
        upc = [x["all"][1] for x in ref]
        rows = {"R0 RRTMG own optics": (up0, upc)}
        for mode in ("R1", "R2"):
            sets = per_band_sets(t_eff, mode)
            out = pool.map(rrtmg_direct, [{**c, "sets": sets, "bnd": bnd} for c in cols])
            name = {"R1": "R1 Slingo/E&C per band", "R2": "R2 model's two sets"}[mode]
            rows[name] = ([x[0] for x in out], [x[1] for x in out])
    m = cs.model(cols)
    mc = cs.model([{**c, "cloud": None} for c in cols])
    rows["M model offline"] = ([x["sw_up_top"] for x in m], [x["sw_up_top"] for x in mc])
    for name, (up, uc) in rows.items():
        cre = mean_flux(np.subtract(uc, up))
        res["rows"][name] = {"cre_sw": cre, "up": mean_flux(up), "up_clear": mean_flux(uc),
                             "albedo": float(np.sum(wts * np.asarray(up)) / np.sum(wts * s_in))}
        print(f"  {name:26s} CRE_SW {cre:8.2f}  albedo {res['rows'][name]['albedo']:.4f}  "
              f"(clear reflected {mean_flux(uc):6.2f})")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / f"cause_{a.case}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
