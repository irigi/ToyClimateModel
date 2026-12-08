"""Validation of the climlab RRTMG longwave set-up of `tools/radiation_attrib.py` on a published
clear-sky benchmark (owner decision of 2026-12-07, step 1a). Diagnosis only; nothing is fitted.

    .rrtmg/bin/python -I tools/rrtmg_benchmark.py reference/raw/circ/x [--out out/lwo3/bench]

Benchmark: CIRC Phase I (Continual Intercomparison of Radiation Codes), clear-sky cases 1–5, with
LBLRTM reference fluxes. Oreopoulos, L., Mlawer, E., Delamere, J., et al. (2012), "The Continual
Intercomparison of Radiation Codes: Results from Phase I", J. Geophys. Res. 117, D06118,
doi:10.1029/2011JD016821. Inputs and results from https://earth.gsfc.nasa.gov/climate/models/circ
(`case<N>_input.zip`, `case<N>_output.zip`, fetched 2026-12-07). Transcribed (from
`LW_lblrtm_bb_case<N>.txt`, top and bottom level; the site's summary table gives the same numbers):

    case  site / date            T_s [K]   LBLRTM OLR   LBLRTM LW↓ sfc  [W m⁻²]
    1     SGP 2000-09-25         297.67    304.27       288.22   low PW
    2     SGP 2000-07-19         308.71    292.65       439.25   high PW
    3     SGP 2000-05-04         299.86    280.77       333.03   moderate PW
    4     NSA 2004-05-03         266.63    230.51       192.37   very low PW
    5     as 4, CO2 doubled      266.63    229.18       195.69

Surface emissivity: the LBLRTM surface upward flux equals σT_s⁴ to within 0.1 W m⁻² in every
case, i.e. emissivity 1, as in the attribution set-up. Pass criterion (owner): |RRTMG − LBLRTM| OLR
≤ 2 W m⁻² in every case.

Set-ups, all through climlab's RRTMG_LW exactly as `radiation_attrib.rrtmg_lw` builds it (layers
from the half-level pressures, `Tatm` = layer temperatures, `Ts`, emissivity 1, top = the
benchmark's top level, 0.07 / 0.10 hPa):
- `as_used`: climlab's interface temperatures (linear in p between layer midpoints, the top
  interface = top layer, the bottom interface = T_s; this is what the attribution columns get);
  all CIRC gases that RRTMG has (H2O, CO2, O3, N2O, CH4, O2, CFC11, CFC12, CCl4; CO is dropped,
  RRTMG has none); H2O handed over in climlab's convention (`specific_humidity` read as q·M_d/M_w,
  so q = vmr·M_w/M_d reproduces the CIRC volume mixing ratio exactly).
- `levels`: the same with the benchmark's own level temperatures at the interfaces (climlab's
  `interface_temperature` replaced), to size the level placement.
- `ape_gases`: `as_used` with the attribution's minor gases (climlab APE defaults: CH4 1650 ppb,
  N2O 306 ppb, O2 0.21, no CFCs or CCl4), the case's CO2, O3 and H2O.
"""

import argparse
import json
import pathlib
import warnings

import numpy as np

warnings.filterwarnings("ignore")
SIGMA = 5.670374419e-8
M_W, M_D = 18.016, 28.97  # climlab.utils.constants molecular weights (checked at run time)


def read_case(d, n):
    d = pathlib.Path(d)
    hdr = (d / f"case{n}_input" / f"Tsfc_sza_nlev_case{n}.txt").read_text().split()
    nums = [float(x) for x in hdr if x.replace(".", "", 1).isdigit()]
    nlev, ts = int(nums[0]), nums[1]
    lev = np.loadtxt(d / f"case{n}_input" / f"level_input_case{n}.txt", skiprows=1)
    lines = (d / f"case{n}_input" / f"layer_input_case{n}.txt").read_text().splitlines()
    names = [w.split("(")[0] for w in lines[2].split()[2:]]
    lay = np.array([[float(x) for x in l.split()] for l in lines[3:] if l.strip()])
    assert lev.shape[0] == nlev and lay.shape[0] == nlev - 1
    out = np.loadtxt(d / f"case{n}_output" / f"LW_lblrtm_bb_case{n}.txt", skiprows=5)
    out = out[np.argsort(out[:, 1])]  # top first
    return {"n": n, "ts": ts, "p_lev": lev[:, 2][::-1], "t_lev": lev[:, 3][::-1],  # top first
            "p_lay": lay[:, 1][::-1], "t_lay": lay[:, 2][::-1],
            "vmr": {nm: lay[:, 3 + k][::-1] for k, nm in enumerate(names)},
            "olr_lbl": float(out[0, 2]), "lwd_lbl": float(out[-1, 3]), "lwu_sfc_lbl": float(out[-1, 2])}


def run_rrtmg(c, setup):
    import climlab
    import climlab.radiation.rrtm.utils as ru
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    from climlab.utils.constants import molecular_weight as mw
    assert abs(mw["H2O"] - M_W) < 0.01 and abs(mw["dry air"] - M_D) < 0.01
    lev = Axis(axis_type="lev", bounds=c["p_lev"])
    atm = Atmosphere(axes=lev)
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    state = {"Tatm": Field(c["t_lay"].copy(), domain=atm), "Ts": Field([c["ts"]], domain=sfc)}
    v = c["vmr"]
    q = v["H2O"] * mw["H2O"] / mw["dry air"]  # inverse of climlab's mmr_to_vmr
    r = climlab.radiation.RRTMG_LW(state=state, specific_humidity=q)
    gases = {"CO2": v["CO2"], "O3": v["O3"]}
    if setup != "ape_gases":
        gases.update({"CH4": v["CH4"], "N2O": v["N2O"], "O2": v["O2"], "CFC11": v["CFC11"],
                      "CFC12": v["CFC12"], "CCL4": v["CCL4"], "CFC22": 0.0 * v["CO2"]})
    for k, x in gases.items():
        r.absorber_vmr[k] = x
    orig = ru.interface_temperature
    if setup == "levels":
        ru.interface_temperature = lambda **kw: np.asarray(c["t_lev"], float)
    try:
        r.compute_diagnostics()
    finally:
        ru.interface_temperature = orig
    d = r.diagnostics
    return {"olr": float(np.asarray(d["OLRclr"]).ravel()[0]),
            "lwd": float(np.asarray(d["LW_flux_down_clr"]).ravel()[-1])}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("circ_dir")
    a.add_argument("--out", default="out/lwo3/bench")
    args = a.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in range(1, 6):
        c = read_case(args.circ_dir, n)
        pw = float(np.sum(c["vmr"]["H2O"] * M_W / M_D * np.diff(c["p_lev"]) * 100.0 / 9.80665))
        row = {"case": n, "ts": c["ts"], "p_top_hpa": float(c["p_lev"][0]), "p_sfc_hpa": float(c["p_lev"][-1]),
               "n_layers": len(c["p_lay"]), "pw_kg_m2": pw,
               "t_bottom_level": float(c["t_lev"][-1]),
               "co2_ppm": float(c["vmr"]["CO2"][-1] * 1e6),  # lowest layer
               "ch4_ppb": float(c["vmr"]["CH4"][-1] * 1e9), "n2o_ppb": float(c["vmr"]["N2O"][-1] * 1e9),
               "cfc11_ppt": float(c["vmr"]["CFC11"][-1] * 1e12), "cfc12_ppt": float(c["vmr"]["CFC12"][-1] * 1e12),
               "ccl4_ppt": float(c["vmr"]["CCL4"][-1] * 1e12),
               # molecules m⁻² = vmr Δp / (g M_d) N_A; 1 DU = 2.6867e20 m⁻²
               "o3_column_du": float(np.sum(c["vmr"]["O3"] * np.diff(c["p_lev"]) * 100.0 / 9.80665 / (M_D * 1e-3))
                                     * 6.02214e23 / 2.6867e20),
               "olr_lbl": c["olr_lbl"], "lwd_lbl": c["lwd_lbl"],
               "lwu_sfc_minus_sigmaT4": c["lwu_sfc_lbl"] - SIGMA * c["ts"] ** 4}
        for s in ("as_used", "levels", "ape_gases"):
            r = run_rrtmg(c, s)
            row[s] = {**r, "d_olr": r["olr"] - c["olr_lbl"], "d_lwd": r["lwd"] - c["lwd_lbl"]}
        rows.append(row)
    ok = all(abs(r["as_used"]["d_olr"]) <= 2.0 for r in rows)
    (out / "circ.json").write_text(json.dumps({"rows": rows, "pass": ok}, indent=1))
    lines = ["case | T_s | PW kg/m² | LBL OLR | as_used OLR (Δ) | levels OLR (Δ) | ape_gases OLR (Δ) | "
             "LBL LW↓ | as_used LW↓ (Δ) | levels LW↓ (Δ)"]
    for r in rows:
        u, l, g = r["as_used"], r["levels"], r["ape_gases"]
        lines.append(f"{r['case']} | {r['ts']:.2f} | {r['pw_kg_m2']:.1f} | {r['olr_lbl']:.2f} | {u['olr']:.2f} ({u['d_olr']:+.2f}) | "
                     f"{l['olr']:.2f} ({l['d_olr']:+.2f}) | {g['olr']:.2f} ({g['d_olr']:+.2f}) | {r['lwd_lbl']:.2f} | "
                     f"{u['lwd']:.2f} ({u['d_lwd']:+.2f}) | {l['lwd']:.2f} ({l['d_lwd']:+.2f})")
    lines.append("gases (lowest layer): " + "; ".join(f"case {r['case']}: CO2 {r['co2_ppm']:.1f} ppm, CH4 {r['ch4_ppb']:.0f}, "
                                       f"N2O {r['n2o_ppb']:.0f} ppb, CFC11 {r['cfc11_ppt']:.0f}, CFC12 "
                                       f"{r['cfc12_ppt']:.0f}, CCl4 {r['ccl4_ppt']:.0f} ppt, O3 {r['o3_column_du']:.0f} DU, "
                                       f"top {r['p_top_hpa']:.2f} hPa, {r['n_layers']} layers, T_bottom level "
                                       f"{r['t_bottom_level']:.2f} K, LWup−σT⁴ {r['lwu_sfc_minus_sigmaT4']:+.2f}" for r in rows))
    lines.append(f"PASS (|ΔOLR| ≤ 2 W m⁻², as_used, every case): {ok}")
    (out / "circ.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
