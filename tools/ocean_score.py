"""The `earth_coupled` suite of tools/scorecard.py: P6b criterion 2 (SPEC.md §9.6).

RULES (written 2026-12-12, before the first coupled run). SPEC.md gives the thresholds; the boxes and
the way each number is taken are fixed here.

- Sea cells: sea fraction >= 0.5. A basin is, per row, the longest unbroken run of sea cells inside
  its longitude window (WINDOWS).
- Gyre transport of a row: the northward transport of the layer (vo_layer x H x cell width) summed
  from the eastern coast westward; its value of largest magnitude, west of which the boundary
  current returns the flow [Sv]. Positive = clockwise. Subtropical gyre: the largest over the rows
  at 15-45 degrees latitude; subpolar gyre (North Atlantic, North Pacific: the only basins closed
  on the poleward side): over 48-65 N with the opposite sense looked for. "Right sense": the
  subtropical gyres clockwise in the north, anticlockwise in the south; the subpolar gyres
  anticlockwise. Each must exceed the largest transport of the other sense. (For the subpolar gyres the
  code first asked only for more than 0 Sv, which passed a reversed North Pacific; made stricter on
  2026-12-12 after the first 10-year run.)
- Western boundary current: in the row of the subtropical gyre's maximum, the fastest poleward flow
  lies in the western quarter of the basin.
- Circumpolar flow: the eastward transport of the layer through 67 W between 52 S and 72 S is
  positive.
- tos, east against west: per row between 20 and 30 degrees, the mean of the two sea cells next to
  each coast; difference averaged over the rows; annual mean.
- Cold tongue: 5 S-5 N, 240-280 E against 140-170 E.
- tos RMSE: annual mean against OISST 1991-2020, 60 S-60 N, sea cells. Sea-ice extent: sea area with
  concentration >= 0.15, mean of the months, against OISST.
- Koeppen, G and the closures as in `earth_amip`; equilibrium by tools/equilibrium.py.
"""
import pathlib
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent

# longitude windows [deg E], latitude sign of the subtropical gyre
WINDOWS = {
    "North Atlantic": ((279, 345), 1), "North Pacific": ((118, 248), 1),
    "South Atlantic": ((308, 18), -1), "South Pacific": ((148, 292), -1),
    "South Indian": ((30, 116), -1),
}


def basin_run(sea, lond, window):
    """Column indices, west to east, of the longest unbroken run of sea cells in the window."""
    lo, hi = window
    span = (hi - lo) % 360
    n = len(lond)
    i0 = int(np.argmin((lond - lo) % 360))
    cols = [(i0 + k) % n for k in range(n) if (lond[(i0 + k) % n] - lo) % 360 <= span]
    best, cur = [], []
    for i in cols:
        cur = cur + [i] if sea[i] else []
        if len(cur) > len(best):
            best = cur
    return best


def gyre(rows, v, width, sea, lond, window, want):
    """Largest transport [Sv] of the sense `want` (+1 clockwise) over the rows, and the largest of
    the other sense; with the row of the first."""
    out = {"Sv": 0.0, "row": None, "opposite_Sv": 0.0}
    for j in rows:
        run = basin_run(sea[j], lond, window)
        if len(run) < 4:
            continue
        # from the east: southward interior flow (clockwise) counts positive
        t = -np.cumsum((v[j, run] * width[j])[::-1]) * 1e-6
        a, b = float((want * t).max()), float((-want * t).max())
        if a > out["Sv"]:
            out.update(Sv=a, row=int(j))
        out["opposite_Sv"] = max(out["opposite_Sv"], b)
    return out


def east_west(tos, sea, latd, lond, window, sign):
    d = []
    for j in np.where((latd * sign >= 20) & (latd * sign <= 30))[0]:
        run = basin_run(sea[j], lond, window)
        if len(run) >= 6:
            d.append(tos[j, run[-2:]].mean() - tos[j, run[:2]].mean())
    return float(np.mean(d)) if d else float("nan")


def box_mean(x, w, latd, lond, la, lo):
    s = ((latd >= la[0]) & (latd <= la[1]))[:, None] & ((lond >= lo[0]) & (lond <= lo[1]))[None, :]
    s = s & np.isfinite(x) & (w > 0)
    return float((x * w)[s].sum() / w[s].sum())


def earth_coupled(run, meta, c, info, diag, m):
    from scorecard import area_weights, earth_amip

    earth_amip(run, meta, c, info, diag, m)  # fills m["earth_amip"] (Koeppen, precipitation, ...)
    amip = m["earth_amip"]
    lat = np.asarray(meta["grid"]["lat"])
    latd = np.degrees(lat)
    lond = np.degrees(np.asarray(meta["grid"]["lon"]))
    nlat, nlon = len(lat), len(lond)
    a = meta["planet"]["radius"]
    w = area_weights(lat, nlon)
    area = w / w.sum() * 4 * np.pi * a * a
    land = np.load(sorted(run.glob("fields/land_*.npy"))[0]).reshape(nlat, nlon)
    sea = land <= 0.5
    ref = ROOT / "reference" / "derived" / f"t{meta['truncation']}"
    obs = np.load(ref / "tos.npy").astype(float)
    obs_sic = np.nan_to_num(np.load(ref / "sic.npy").astype(float))
    if np.nanmax(obs_sic) > 1.5:
        obs_sic = obs_sic / 100
    if np.nanmean(obs) < 100:
        obs = obs + 273.15
    tosm = np.load(c / "monthly_tos.npy")
    sicm = np.load(c / "monthly_sic.npy")
    tos, obs_a = tosm.mean(0), obs.mean(0)
    rec = {}

    # flow (absent in a slab run: those rows then fail by construction and are marked n/a)
    wc = ((meta.get("config") or {}).get("surface") or {}).get("wind_ocean")
    flow = wc is not None and (c / "mean_vo_layer.npy").exists()
    if flow:
        h = wc["layer_depth"]
        v = np.load(c / "mean_vo_layer.npy")
        u = np.load(c / "mean_uo_layer.npy")
        dlon = 2 * np.pi / nlon
        width = h * a * np.cos(lat) * dlon
        gy = {}
        for name, (win, sign) in WINDOWS.items():
            rows = np.where((latd * sign >= 15) & (latd * sign <= 45))[0]
            g = gyre(rows, v, width, sea, lond, win, sign)
            if g["row"] is not None:
                r = basin_run(sea[g["row"]], lond, win)
                k = int(np.argmax(sign * v[g["row"], r]))
                g.update(lat=float(latd[g["row"]]), boundary_current_at=k / (len(r) - 1),
                         boundary_current_lon=float(lond[r[k]]),
                         boundary_current_m_s=float(v[g["row"], r[k]]))
            gy[name] = g
        for name, win in (("North Atlantic", (295, 360)), ("North Pacific", (140, 235))):
            rows = np.where((latd >= 48) & (latd <= 65))[0]
            gy[f"{name} subpolar"] = gyre(rows, v, width, sea, lond, win, -1)
        rec["gyres"] = gy
        i = int(np.argmin(np.abs(lond - 293)))
        rows = np.where((latd <= -52) & (latd >= -72))[0]
        mu = 1 - np.concatenate([[0], np.cumsum(w[:, 0] / w[:, 0].sum() * 2)])
        edge = np.arcsin(np.clip(mu, -1, 1))
        dy = a * (edge[:-1] - edge[1:])
        rec["circumpolar_Sv"] = float((u[rows, i] * dy[rows]).sum() * h * 1e-6)

    ew = {n: {"model": east_west(tos, sea, latd, lond, win, s),
              "observed": east_west(obs_a, sea & np.isfinite(obs_a), latd, lond, win, s)}
          for n, (win, s) in WINDOWS.items()}
    rec["tos_east_minus_west_K"] = ew
    ws = w * sea
    ct = lambda x: (box_mean(x, ws, latd, lond, (-5, 5), (240, 280))  # noqa: E731
                    - box_mean(x, ws, latd, lond, (-5, 5), (140, 170)))
    rec["equatorial_pacific_east_minus_west_K"] = {"model": ct(tos), "observed": ct(obs_a)}
    s = sea & np.isfinite(obs_a) & (np.abs(latd) <= 60)[:, None]
    d = (tos - obs_a)[s]
    rec["tos_rmse_K"] = float(np.sqrt(np.average(d * d, weights=w[s])))
    rec["tos_bias_K"] = float(np.average(d, weights=w[s]))
    seafrac = 1 - land
    ice = {}
    for nm, sel in (("NH", latd > 0), ("SH", latd < 0)):
        e = [float(((x >= 0.15) * area * seafrac)[sel].sum() / 1e12) for x in sicm]
        o = [float(((x >= 0.15) * area * seafrac)[sel].sum() / 1e12) for x in obs_sic]
        ice[nm] = {"model": float(np.mean(e)), "observed": float(np.mean(o)),
                   "model_min_max": [min(e), max(e)], "observed_min_max": [min(o), max(o)]}
    rec["ice_extent_Mkm2"] = ice
    rec["ts_K"] = m["global_ts_K"]  # over the climatology window
    eq = subprocess.run([sys.executable, str(ROOT / "tools" / "equilibrium.py"), str(run)],
                        capture_output=True, text=True)
    rec["equilibrium"] = (eq.stdout + eq.stderr).strip().splitlines()[-3:]
    m["earth_coupled"] = rec

    gy = rec.get("gyres", {})
    main = [gy[n] for n in WINDOWS if n in gy]
    sub = [gy[f"{n} subpolar"] for n in ("North Atlantic", "North Pacific")] if gy else []
    factor = lambda x: max(x["model"], 1e-9) / x["observed"]  # noqa: E731
    return [
        ("subtropical gyres of the right sense in all 5 basins",
         bool(main) and all(g["Sv"] > g["opposite_Sv"] for g in main)),
        ("subpolar gyres anticlockwise, North Atlantic and North Pacific",
         bool(sub) and all(g["Sv"] > g["opposite_Sv"] for g in sub)),
        ("boundary currents on the western sides",
         bool(main) and all(g.get("boundary_current_at", 1) <= 0.25 for g in main)),
        ("eastward circumpolar flow through Drake Passage", rec.get("circumpolar_Sv", -1) > 0),
        ("North Atlantic and North Pacific subtropical gyres 15–70 Sv",
         bool(gy) and all(15 <= gy[n]["Sv"] <= 70 for n in ("North Atlantic", "North Pacific"))),
        ("20–30°: east ≥ 2 K colder than west in ≥ 4 of 5 basins",
         sum(x["model"] <= -2 for x in ew.values()) >= 4),
        ("equatorial Pacific: east ≥ 2 K colder than west",
         rec["equatorial_pacific_east_minus_west_K"]["model"] <= -2),
        ("tos RMSE 60°S–60°N ≤ 3.5 K", rec["tos_rmse_K"] <= 3.5),
        ("sea-ice extent within a factor 1.6 in each hemisphere",
         all(1 / 1.6 <= factor(x) <= 1.6 for x in ice.values())),
        ("Köppen main group ≥ 50 % of land", amip["koppen_main_group_agreement"] >= 0.50),
        ("G ≤ 2.0", m.get("storm_index_G", 99) <= 2.0),
        ("energy closure within 0.5 W/m² (atmosphere and system)",
         max(m.get("energy_closure_atm_W_m2", 99), m.get("energy_closure_system_W_m2", 99)) < 0.5),
        ("water closure within 1e-3 mm/day", m.get("water_closure_system_mm_day", 99) < 1e-3),
        ("global-mean T_s 284–292 K", 284 <= rec["ts_K"] <= 292),
        ("equilibrated (tools/equilibrium.py)", eq.returncode == 0),
    ]
