"""Sverdrup transport of a stress map, beside the interior transport of the wind-driven layer (owner decision
on question 33, 2026-12-13, step 2).

    .venv/bin/python -I tools/sverdrup.py RUN_DIR STRESS_DIR [LAYER_DIR] [--json OUT]

RUN_DIR gives the grid, land fraction, layer depth and planet (meta.json, fields/land_*.npy); STRESS_DIR holds
mean_tauu.npy, mean_tauv.npy [N m⁻², stress on the water]; LAYER_DIR the steady layer of
crates/toyclim-core/examples/ocean_steady.rs (vo_layer.npy [m s⁻¹]).

RULE "THE LAYER IS RIGHT" (stated 2026-12-13, before the first steady run of step 2):
- Boxes and basin runs as in tools/ocean_score.py (sea: land fraction <= 0.5; the five subtropical boxes at
  15-45 degrees, the two subpolar boxes at 48-65 N). Clockwise = southward interior flow = positive.
- Sverdrup transport of a row: the integral, from the eastern coast of the basin run westward, of
  V = curl(tau) / (rho beta), rho = 1000 kg m⁻³ (the layer's constant, ocean_wind.rs RHO), beta = 2 Omega cos(phi) / a,
  computed here independently of the model's code: the d(tau_y)/dx part as the difference of tau_y between the
  eastern face of the run (the easternmost cell's value) and the western face of the integration (the mean of
  the two cells beside it); the d(tau_x cos phi)/(a cos phi dphi) part centred between the rows north and south,
  one-sided where a neighbour is land.
- The integration stops 3 r/beta from the western coast (r the layer's friction, the Stommel formula of
  ocean_wind.rs with the case's stommel_cells; beta at the row), the distance at which criterion 1 was scored:
  west of it the boundary layer's own transport, e^-3 = 5 % at that point, is not Sverdrup flow. A row
  needs at least 2 cells east of that point.
- The layer's interior transport of the row: the same integral of -v_layer H dx over the same cells.
- Per box, the row with the largest |Sverdrup transport|. Where that is at least 2 Sv, the layer passes if
  |layer - Sverdrup| <= 20 % of |Sverdrup|. Below 2 Sv only the sense is reported, with no amplitude check.
  The 20 %: the grid error of criterion 1 (Stommel gyre T21 11.5 %, T42 6.2 %), the 5 % boundary-layer
  residual, and coasts of partial cells that the analytic test did not have.
- The layer is right at a resolution and stress if every box with at least 2 Sv passes. A box with no usable
  row is NOT EVALUATED, and then the layer is not called right (review of question 34, step 0).
- Each box also reports how many of its cells took the one-sided difference and their share of the Sverdrup
  transport (review of question 34, step 0: the row of largest |Sverdrup| could favour rows next to land). On
  the q33 steady layers the share is at most 6 % in the boxes of at least 2 Sv but the T21 ERA5 North Pacific
  subpolar row (34 %); with the centred value of the sea neighbours in the row in its place no box of at least
  2 Sv moves by more than 1.4 %, except the T21 model North Pacific subpolar row (2.61 -> 2.73 Sv). Applied to T21 and
  T42, each with the model's stress and the ERA5 stress. A miss stops the step (question 33 stop condition).
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ocean_score as osc  # noqa: E402

RHO = 1000.0
OMEGA_EARTH = 7.292e-5
BOXES = [(n, w, 15, 45, s) for n, (w, s) in osc.WINDOWS.items()] + [
    ("North Atlantic subpolar", (295, 360), 48, 65, -1),
    ("North Pacific subpolar", (140, 235), 48, 65, -1),
]


def load_grid(run):
    meta = json.loads((run / "meta.json").read_text())
    lat = np.asarray(meta["grid"]["lat"])
    lon = np.degrees(np.asarray(meta["grid"]["lon"]))
    nlat, nlon = len(lat), len(lon)
    land = np.load(sorted(run.glob("fields/land_*.npy"))[0]).reshape(nlat, nlon)
    planet = meta["planet"]
    a = planet["radius"]
    om = planet.get("rotation_rate", OMEGA_EARTH)
    wo = ((meta.get("config") or {}).get("surface") or {}).get("wind_ocean") or {}
    h = wo.get("layer_depth", 400.0)
    cells = wo.get("stommel_cells", 1.5)
    c30 = np.cos(np.radians(30))
    r = max(cells * (2 * abs(om) * c30 / a) * a * c30 * 2 * np.pi / nlon, wo.get("friction_min", 1e-6))
    return dict(lat=lat, latd=np.degrees(lat), lon=lon, land=land, sea=land <= 0.5, a=a, om=om, h=h, r=r,
                nlat=nlat, nlon=nlon, T=meta["truncation"])


def transports(g, tx, ty, v=None):
    """Per box: the row of largest |Sverdrup|, Sverdrup and layer interior transports [Sv]."""
    lat, a, sea, nlon = g["lat"], g["a"], g["sea"], g["nlon"]
    dlon = 2 * np.pi / nlon
    out = {}
    for name, win, la0, la1, sign in BOXES:
        sl = 1 if "subpolar" in name else sign
        best = None
        for j in np.where((g["latd"] * sl >= la0) & (g["latd"] * sl <= la1))[0]:
            run = osc.basin_run(sea[j], g["lon"], win)
            if len(run) < 4:
                continue
            c = np.cos(lat[j])
            dx = a * c * dlon
            beta = 2 * g["om"] * c / a
            delta = g["r"] / beta
            k0 = next((k for k in range(len(run)) if (k + 0.5) * dx > 3 * delta), None)
            if k0 is None or len(run) - k0 < 2:
                continue
            cells = run[k0:]
            # d(tau_y)/dx part, integrated: eastern face minus western face of the integration
            west = 0.5 * (ty[j, run[k0 - 1]] + ty[j, run[k0]]) if k0 > 0 else ty[j, run[0]]
            iy = ty[j, run[-1]] - west
            # d(tau_x cos phi)/(a cos phi dphi) per cell, centred, one-sided at land
            ix, one_n, one_ix = 0.0, 0, 0.0
            for i in cells:
                jn, js = j - 1, j + 1  # north, south (rows run north to south)
                okn = jn >= 0 and sea[jn, i]
                oks = js < g["nlat"] and sea[js, i]
                f = lambda jj: tx[jj, i] * np.cos(lat[jj])  # noqa: E731
                if okn and oks:
                    d = (f(jn) - f(js)) / (lat[jn] - lat[js])
                elif okn:
                    d = (f(jn) - f(j)) / (lat[jn] - lat[j])
                elif oks:
                    d = (f(j) - f(js)) / (lat[j] - lat[js])
                else:
                    d = 0.0
                ix += d / (a * c) * dx
                if not (okn and oks):
                    one_n += 1
                    one_ix += d / (a * c) * dx
            # northward transport [m3/s] = (iy - ix) / (rho beta); clockwise positive = minus that
            sv = -(iy - ix) / (RHO * beta) * 1e-6
            lay = None if v is None else float(-(v[j, cells] * g["h"] * dx).sum() * 1e-6)
            rec = dict(row=int(j), lat=float(g["latd"][j]), cells=len(cells), boundary_cells=k0,
                       sverdrup_Sv=float(sv), layer_Sv=lay, one_sided_cells=one_n,
                       one_sided_share_Sv=float(one_ix / (RHO * beta) * 1e-6))
            if best is None or abs(sv) > abs(best["sverdrup_Sv"]):
                best = rec
        if best is not None:
            best["right_sense_Sverdrup"] = bool(best["sverdrup_Sv"] * sign > 0) if "subpolar" not in name \
                else bool(best["sverdrup_Sv"] < 0)
            if v is not None:
                sv, lay = best["sverdrup_Sv"], best["layer_Sv"]
                best["checked"] = abs(sv) >= 2.0
                best["error"] = (lay - sv) / sv if sv else None
                best["pass"] = (abs(lay - sv) <= 0.2 * abs(sv)) if best["checked"] else None
        out[name] = best
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("stress")
    ap.add_argument("layer", nargs="?")
    ap.add_argument("--json")
    ap.add_argument("--friction-factor", type=float, default=1.0,
                    help="the layer's friction relative to the case's (ocean_steady FRICTION_FACTOR; "
                         "question 34 width scan: width / 1.5); moves the 3 r/beta point")
    p = ap.parse_args()
    g = load_grid(pathlib.Path(p.run))
    g["r"] *= p.friction_factor
    sh = (g["nlat"], g["nlon"])
    tx = np.load(pathlib.Path(p.stress) / "mean_tauu.npy").astype(float).reshape(sh)
    ty = np.load(pathlib.Path(p.stress) / "mean_tauv.npy").astype(float).reshape(sh)
    v = np.load(pathlib.Path(p.layer) / "vo_layer.npy").astype(float).reshape(sh) if p.layer else None
    res = transports(g, tx, ty, v)
    print(f"T{g['T']}  r = {g['r']:.3e} 1/s  H = {g['h']} m  stress {p.stress}")
    print(f"{'box':26s} {'lat':>6s} {'cells':>5s} {'Sverdrup':>9s} {'layer':>7s} {'error':>7s}  verdict")
    for n, b in res.items():
        if b is None:
            print(f"{n:26s}  no row with 2 cells beyond 3 r/beta")
            continue
        lay = "" if b["layer_Sv"] is None else f"{b['layer_Sv']:7.2f}"
        err = "" if b.get("error") is None else f"{100 * b['error']:+6.1f}%"
        verdict = {True: "pass", False: "MISS", None: "sense only"}[b.get("pass")] if v is not None else ""
        print(f"{n:26s} {b['lat']:6.1f} {b['cells']:5d} {b['sverdrup_Sv']:9.2f} {lay:>7s} {err:>7s}  {verdict}"
              f"  (one-sided {b['one_sided_cells']} cells, {b['one_sided_share_Sv']:+.2f} Sv)")
    if v is not None:
        missing = [n for n, b in res.items() if b is None]
        miss = any(b is not None and b["pass"] is False for b in res.values())
        if miss:
            print("THE LAYER MISSES ITS SVERDRUP TRANSPORT")
        elif missing:
            print("NOT EVALUATED: " + ", ".join(missing))
        else:
            print("THE LAYER IS RIGHT")
    if p.json:
        pathlib.Path(p.json).write_text(json.dumps(dict(T=g["T"], r=g["r"], stress=p.stress, layer=p.layer,
                                                        boxes=res), indent=1))


if __name__ == "__main__":
    main()
