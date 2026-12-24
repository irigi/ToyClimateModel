#!/usr/bin/env python3
"""What the land's default roughness of 0.1 m means on bare ground (docs/plans/bare-ground-roughness.md, question 265).
Read-only: the gate Earth year, hourly stations and 5-daily snapshots, and the bare share of the T42 cells
(tools/bare_ground_share.py). Method and limits stand in the plan, written before the numbers.

    .venv/bin/python tools/bare_ground_roughness.py CLASS60.npz [--run RUN]
"""
import argparse
import glob
import json
import os
import pathlib

import numpy as np

import night_coupling as nc
from night_coupling_earth import ten_metre, weather
from surface_heat_split import frac, psi_h, psi_m

RUN = "/home/blue-whale/Projects/ToyClimateModel/out/q56/gate_view"
STATIONS = ("riyadh", "tamanrasset", "sahara")
Z0 = (0.1, 0.01, 0.001)
RATIO = 0.1  # z0h / z0m of the model over land
GROUND = np.sqrt(2.0e6 * 1.0) * np.sqrt(7.27e-5)  # W m-2 K-1, the model's soil at the daily period


class Law:
    """The model's exchange over dry ground (the surface has the humidity of the air)."""

    def __init__(self, meta):
        p = meta["planet"]
        self.rd, self.cp, self.g, self.sig = p["gas_constant"], p["cp"], p["gravity"], meta["sigma"][-1]

    def flux(self, ts, thl, q, ul, ps, z0):
        """H, C_H, C_D, Ri, z_a, 1/L for the lowest level's temperature `thl` (dry static, referred to the ground)."""
        tl = thl * np.ones_like(ts)
        for _ in range(4):  # height of the level from its own temperature
            za = self.rd * tl * (1 + 0.608 * q) / self.g * np.log(1 / self.sig)
            tl = thl - self.g * za / self.cp
        ri, za, rho, wind = nc.richardson(tl, q, ul, 0 * ul, ts, q, ps, self.sig, self.rd, self.cp, self.g)
        cd, ch = nc.coefficients("louis", za, z0, RATIO * z0, ri)
        us = np.maximum(np.sqrt(cd * wind * ul), 1e-3)
        il = -nc.KARMAN * self.g * ch * wind * (ts - thl) / (tl * us**3)
        return rho * self.cp * ch * wind * (ts - thl), ch, cd, ri, za, il

    def t2(self, ts, thl, za, il, z0):
        r = frac(2.0, za, RATIO * z0, il, psi_h)
        return ts + (thl - ts) * r - self.g * 2 / self.cp

    def invert(self, ts, tas, q, u10, ps, z0=0.1, n=400):
        """Lowest-level temperature and wind from the 2 m temperature and the 10 m wind."""
        th2 = tas + self.g * 2 / self.cp
        thl, ul = th2.copy(), 1.4 * u10
        for _ in range(n):
            _, _, _, _, za, il = self.flux(ts, thl, q, ul, ps, z0)
            rh = np.maximum(frac(2.0, za, RATIO * z0, il, psi_h), 0.05)
            rm = np.maximum(frac(10.0, za, z0, il, psi_m), 0.05)
            thl += 0.3 * (ts + (th2 - ts) / rh - thl)
            ul += 0.3 * (u10 / rm - ul)
        _, _, _, _, za, il = self.flux(ts, thl, q, ul, ps, z0)
        miss = np.abs(self.t2(ts, thl, za, il, z0) - tas)
        return thl, ul, miss

    def before_step(self, ts, q, ps, h, tau, thl, ul, n=1500):
        """Air at the lowest level with which the law (z0 = 0.1 m) gives the saved flux and stress; start: thl, ul."""
        thl, ul = thl.copy(), ul.copy()
        for _ in range(n):
            f, _, cd, _, za, _ = self.flux(ts, thl, q, ul, ps, 0.1)
            wind = np.hypot(ul, 1.0)
            rho = ps * self.sig / (self.rd * (thl - self.g * za / self.cp) * (1 + 0.608 * q))
            k = np.where(np.abs(ts - thl) > 1e-3, f / np.where(np.abs(ts - thl) > 1e-3, ts - thl, 1), rho * self.cp * 1e-3 * wind)
            thl += 0.05 * np.clip(ts - h / k - thl, -5, 5)
            ul += 0.05 * np.clip(tau / (rho * cd * wind) - ul, -5, 5)
        f, _, cd, _, _, _ = self.flux(ts, thl, q, ul, ps, 0.1)
        return thl, ul, (np.abs(f - h) < 1) & (np.abs(rho * cd * np.hypot(ul, 1.0) * ul / np.maximum(tau, 1e-4) - 1) < 0.02)

    def skin(self, ts, thl, q, ul, ps, z0, h0):
        """Skin temperature when the flux changes from h0 to the law with z0, air held (bisection)."""
        lo, hi = ts - 40, ts + 40
        for _ in range(45):
            x = 0.5 * (lo + hi)
            f = nc.SB * (x**4 - ts**4) + GROUND * (x - ts) + self.flux(x, thl, q, ul, ps, z0)[0] - h0
            lo, hi = np.where(f < 0, x, lo), np.where(f < 0, hi, x)
        return 0.5 * (lo + hi)


def daily_range(t, day):
    d = np.unique(day)
    r = [np.ptp(t[day == k]) for k in d if (day == k).sum() >= 20]
    return float(np.mean(r))


def stations(run, meta, law, second):
    st = [s["name"] for s in json.loads((run / "stations/stations.json").read_text())["stations"]]
    lon = {s["name"]: s["lon"] for s in json.loads((run / "stations/stations.json").read_text())["stations"]}
    tm = np.load(run / "stations/time.npy").astype(float)
    rows = {}
    for name in STATIONS:
        j = st.index(name)
        ts, tas, q, u10, ps, shf = (np.load(run / f"stations/{k}.npy")[:, j].astype(float) for k in ("ts", "tas", "huss", "sfcwind", "ps", "shf"))
        tau = np.hypot(*(np.load(run / f"stations/{k}.npy")[:, j].astype(float) for k in ("tauu", "tauv")))
        lt = nc.solar_hours(tm, lon[name], meta)
        day, night = (lt % 24 >= 10) & (lt % 24 < 16), (lt % 24 >= 21) | (lt % 24 < 5)
        k = np.floor(lt / 24).astype(int)
        thl, ul, miss = law.invert(ts, tas, q, u10, ps)
        good = miss < 0.05
        if second:
            t1, u1 = thl, ul
            thl, ul, good = law.before_step(ts, q, ps, shf, tau, thl, ul)
            dt, du = np.median(np.abs(thl - t1)[good]), np.median(np.abs(ul / np.maximum(u1, 0.1) - 1)[good])
        h0, ch, cd, ri, za, il = law.flux(ts, thl, q, ul, ps, 0.1)
        m = lambda x, s: float(x[s & good].mean())
        a, b, c, d = m(h0, day), m(shf, day), m(h0, night), m(shf, night)
        ok = abs(a / b - 1) <= 0.10 and abs(c - d) <= 3
        if second:
            ok = dt <= 1.5 and du <= 0.25 and good.mean() > 0.9
            print(f"{name}: against the first way: {dt:.2f} K, wind {100 * du:.0f} %")
        print(f"{name}: hours inverted {good.mean():.3f}; H day rebuilt {a:.1f}, saved {b:.1f}; night {c:.1f}, {d:.1f}; closure {'met' if ok else 'MISSED'}; "
              f"range of 2 m: saved {daily_range(tas, k):.2f} K; Ri median day {np.median(ri[day & good]):.3f}, night {np.median(ri[night & good]):.3f}; "
              f"lowest level {za.mean():.0f} m, wind there {m(ul, day):.1f} / {m(ul, night):.1f}")
        r0 = daily_range(np.where(good, law.t2(ts, thl, za, il, 0.1), tas), k)
        rows[name] = dict(ok=ok, ri=(np.median(ri[day & good]), np.median(ri[night & good])), za=za.mean())
        for z0 in Z0[1:]:
            h1, ch1, _, _, _, il1 = law.flux(ts, thl, q, ul, ps, z0)
            held = daily_range(np.where(good, law.t2(ts, thl, za, il1, z0), tas), k)
            x = law.skin(ts, thl, q, ul, ps, z0, h0)
            h2, _, _, _, za2, il2 = law.flux(x, thl, q, ul, ps, z0)
            t2 = law.t2(x, thl, za2, il2, z0)
            t0 = law.t2(ts, thl, za, il, 0.1)
            free = daily_range(np.where(good, t2, tas), k)
            v = dict(dh=(m(h1 - h0, day), m(h1 - h0, night), m(h1 - h0, day | ~day)), held=held - r0, free=free - r0,
                     ts=(m(x - ts, day), m(x - ts, night)), t2=(m(t2 - t0, day), m(t2 - t0, night)), dh2=(m(h2 - h0, day), m(h2 - h0, night), m(h2 - h0, day | ~day)))
            rows[name][z0] = v
            print(f"   {1000 * z0:3.0f} mm: (i) dH day {v['dh'][0]:+.1f}, night {v['dh'][1]:+.1f}, all hours {v['dh'][2]:+.1f} W/m2; (ii) range {v['held']:+.2f} K; "
                  f"(iii) skin day {v['ts'][0]:+.2f}, night {v['ts'][1]:+.2f} K, 2 m {v['t2'][0]:+.2f}, {v['t2'][1]:+.2f} K, dH {v['dh2'][0]:+.1f}, {v['dh2'][1]:+.1f}, all hours {v['dh2'][2]:+.1f}, range {v['free']:+.2f} K")
    return rows


def coefficients(rows):
    ri = np.mean([r["ri"] for r in rows.values()], 0)
    za = np.mean([r["za"] for r in rows.values()])
    print(f"\nC_D, C_H in 1e-3; Ri at the lowest level ({za:.0f} m): day {ri[0]:.3f}, night {ri[1]:.3f}")
    for z in (za, 10.0):
        for z0 in Z0:
            c = [nc.coefficients("louis", z, z0, RATIO * z0, np.array(x * (z / za))) for x in (0.0, *ri)]
            print(f"  {z:4.0f} m, z0 {1000 * z0:3.0f} mm: " + "; ".join(f"{n} C_D {1e3 * a[0]:.2f} C_H {1e3 * a[1]:.2f}" for n, a in zip(("neutral", "day", "night"), c)))


def cells(run, meta, law, share):
    lat, lon, w = (np.asarray(meta["grid"][k]) for k in ("lat", "lon", "weights"))
    start = float(meta["config"]["climatology"]["start"]) / 900
    hs = sorted(int(os.path.basename(f)[2:-4]) for f in glob.glob(str(run / "fields/t_*.npy")))
    acc = {(n, z0): [] for n in ("night", "day") for z0 in Z0}
    for h in [h for h in hs if h >= start]:
        f = lambda n: np.asarray(np.load(run / f"fields/{n}_{h}.npy", mmap_mode="r"), float)
        t, q = f("t")[-1], f("q")[-1]
        ts, ps, land, snw = f("ts"), f("ps"), f("land"), f("snw")
        try:
            u10 = np.hypot(weather(run, "uas", h / 4), weather(run, "vas", h / 4))
        except IndexError:  # the last snapshot lies behind the hourly record
            continue
        ul = 1.4 * u10
        for _ in range(80):
            ul = 0.5 * ul + 0.5 * u10 / ten_metre(ul, t, q, ts, ps, law.sig, law.rd, law.cp, law.g, 0.1, 0.01)
        thl = t + law.g * nc.lowest(t, q, ps, law.sig, law.rd, law.g)[0] / law.cp
        loc = np.broadcast_to(nc.solar_hours(h * 900.0, np.degrees(lon), meta) % 24, ts.shape)
        bare = (land > 0.99) & (np.nan_to_num(share) >= 0.8) & (snw < 1)
        for n, s in (("night", (loc >= 21) | (loc < 5)), ("day", (loc >= 10) & (loc < 16))):
            s = s & bare
            for z0 in Z0:
                acc[n, z0].append(np.c_[law.flux(ts, thl, q, ul, ps, z0)[0][s], np.broadcast_to(w[:, None], ts.shape)[s]])
    print("\nall-land cells at least 80 % bare, no snow, 5-daily snapshots at 00 UTC: H [W/m2]")
    for n in ("night", "day"):
        x = {z0: np.concatenate(acc[n, z0]) for z0 in Z0}
        print(f"  {n}: {len(x[0.1])} values; " + ", ".join(f"{1000 * z0:.0f} mm {np.average(x[z0][:, 0], weights=x[z0][:, 1]):+.1f}" for z0 in Z0 if len(x[z0])))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("share")
    p.add_argument("--run", default=RUN)
    a = p.parse_args()
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    law, z = Law(meta), np.load(a.share)
    n = z["counts"].sum((0, 1))
    land = np.load(sorted(glob.glob(str(run / "fields/land_*.npy")))[0])
    w = np.repeat(np.asarray(meta["grid"]["weights"])[:, None], land.shape[1], 1) * land
    ice = np.nan_to_num(z["counts"][..., 2] / np.maximum(z["counts"].sum(-1), 1e-9)) >= 0.5
    ice |= np.asarray(meta["grid"]["lat"])[:, None] < np.radians(-60)
    s = np.nan_to_num(z["share"])
    b = float((w * s)[~ice].sum() / w[~ice].sum())
    whole = float((w * s * ~ice).sum() / w.sum())  # share of all land, as the land mean of 14.0 W/m2 counts it
    print(f"bare or sparse: {n[0] / (n[0] + n[1]):.3f} of the ice-free land in the map, {b:.3f} in the model's land cells (ice sheets apart), {whole:.3f} of all land; "
          f"cells >= 80 %: {int(((s >= 0.8) & (land > 0.5) & ~ice).sum())}, 50-80 %: {int(((s >= 0.5) & (s < 0.8) & (land > 0.5) & ~ice).sum())} of {int(((land > 0.5) & ~ice).sum())}")
    for second in (False, True):
        print("\n## " + ("second way: air before the step, from the saved flux and stress" if second else "first way: air from the 2 m temperature and 10 m wind"))
        rows = stations(run, meta, law, second)
        print(f"reading ({'check' if second else 'closure'} met at {sum(r['ok'] for r in rows.values())} of {len(rows)})")
        for z0 in Z0[1:]:
            d, h, k = (np.mean([f(r[z0]) for r in rows.values()]) for f in (lambda v: v["free"], lambda v: v["dh"][2], lambda v: v["dh2"][2]))
            print(f"  {1000 * z0:.0f} mm: day-night range {d:+.2f} K (limit 0.3); 24-hour dH {h:+.1f} W/m2, times {whole:.3f} = {h * whole:+.2f} (limit 1.4); with the skin answering {k:+.1f}, {k * whole:+.2f}")
    print()
    coefficients(rows)
    cells(run, meta, law, s)


if __name__ == "__main__":
    main()
