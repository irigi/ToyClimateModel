#!/usr/bin/env python3
"""What the plan's roughness of 1 mm on snow-covered land would do in the gate Earth year (docs/plans/snow-roughness.md, question 275).
Read-only, offline: hourly stations and 5-daily snapshots; the air is held. Method, options and limits stand in the plan, written first.

    .venv/bin/python tools/snow_roughness.py FOREST.npz ROWS.json [--run RUN] [--closed] [--trees MAP.npy]

FOREST.npz from tools/forest_share.py; ROWS.json: the 35 stations of the day-night entries (tools/dtr_causes.py stations --out).
--closed: closed forest only counts as forest.
--trees: the map a run would read as `[surface.land] forest`: the prediction for the option `snow_roughness = "smooth"`
(docs/plans/snow-smooth-option.md, section 4) is then option (b), from the saved air of RUN; beside it (d) the mean of the
coefficients in place of the logarithms and (e) burial by depth in place of the albedo's snow cover.
"""
import argparse
import glob
import json
import os
import pathlib

import numpy as np

import night_coupling as nc
from bare_ground_roughness import RUN, Law, daily_range
from night_coupling_earth import ten_metre, weather
from surface_heat_split import qsat

LV, LF, SCALE, MELT = 2.5e6, 3.34e5, 8.8, 273.15
DAY_GROUND, SEASON_GROUND = 12.1, 0.6  # W m-2 K-1, I sqrt(omega) of the model's soil at one day, one year
ROUGH, SMOOTH = 0.1, 0.001
RHO_SNOW = 330.0  # kg m-3, the model's
AFTER_STEP = 1.13  # dH at the stations, from the air before the step over the air after it (printed by `stations`)


def mix(share):
    """Roughness when `share` of the tile is smooth (mean of the logarithms)."""
    return np.exp(share * np.log(SMOOTH) + (1 - share) * np.log(ROUGH))


class Snow(Law):
    """The exchange of the model over partly snow-covered land: sensible heat, latent heat (L_v E), and L_v + L_f x snow share."""

    def both(self, ts, thl, q, ul, ps, z0, beta):
        dq = beta * (qsat(ts, ps) - q)
        tl = np.array(thl, float)
        for _ in range(4):
            za = self.rd * tl * (1 + 0.608 * q) / self.g * np.log(1 / self.sig)
            tl = thl - self.g * za / self.cp
        rho = ps * self.sig / (self.rd * tl * (1 + 0.608 * q))
        wind = np.hypot(ul, 1.0)
        sa, ss = self.cp * tl * (1 + 0.608 * q) + self.g * za, self.cp * ts * (1 + 0.608 * (q + dq))
        ri = self.g * za * (sa - ss) / (ss * wind**2)
        cd, ch = nc.coefficients("louis", za, z0, 0.1 * z0, ri)
        us = np.maximum(np.sqrt(cd * wind * ul), 1e-3)
        il = -nc.KARMAN * self.g * ch * wind * (ts - thl) / (tl * us**3)
        c = rho * ch * wind
        return c * self.cp * (ts - thl), c * LV * dq, ri, za, il, c, rho * cd * wind * ul

    def all_three(self, ts, q, ps, h, e, tau, beta, thl, ul, n=1500):
        """Lowest-level air (temperature, humidity, wind) with which the law gives the saved sensible and latent heat and stress."""
        thl, ul, q = thl.copy(), ul.copy(), q.copy()
        for _ in range(n):
            _, _, _, _, _, c, s = self.both(ts, thl, q, ul, ps, ROUGH, beta)
            thl += 0.05 * np.clip(ts - h / (c * self.cp) - thl, -5, 5)
            q = np.maximum(q + 0.05 * np.clip(qsat(ts, ps) - e / (c * LV * beta) - q, -2e-3, 2e-3), 0)
            ul += 0.05 * np.clip(tau * ul / np.maximum(s, 1e-9) - ul, -5, 5)
        h1, e1, _, _, _, _, s = self.both(ts, thl, q, ul, ps, ROUGH, beta)
        return thl, q, ul, (np.abs(h1 - h) < 1) & (np.abs(e1 - e) < 1) & (np.abs(s / np.maximum(tau, 1e-4) - 1) < 0.02)

    def fluxes(self, ts, thl, q, ul, ps, z0, beta, area=None):
        """Sensible and latent heat; with `area` the smooth share of the tile carries its own coefficients (mean of the fluxes)."""
        if area is None:
            return self.both(ts, thl, q, ul, ps, z0, beta)[:2]
        r, s = (self.both(ts, thl, q, ul, ps, x, beta)[:2] for x in (ROUGH, SMOOTH))
        return tuple((1 - area) * a + area * b for a, b in zip(r, s))

    def answer(self, ts, thl, q, ul, ps, z0, beta, lost, ground, snow, area=None):
        """Skin temperature with the new z0 (air held); at most the melting point where there is snow.
        Snow that is melting stays at the melting point: the loss of heat makes it melt less (the saved surplus is not known)."""
        h0, e0 = self.both(ts, thl, q, ul, ps, ROUGH, beta)[:2]
        lo, hi = ts - 40, ts + 40
        for _ in range(45):
            x = 0.5 * (lo + hi)
            h, e = self.fluxes(x, thl, q, ul, ps, z0, beta, area)
            f = nc.SB * (x**4 - ts**4) + ground * (x - ts) + h - h0 + lost * (e - e0)
            lo, hi = np.where(f < 0, x, lo), np.where(f < 0, hi, x)
        x = 0.5 * (lo + hi)
        x = np.where(snow & (ts > MELT - 0.05), np.maximum(x, ts), x)
        return np.where(snow & (x > MELT), np.maximum(ts, MELT), x)


def wetness(snw, mrso):
    fs = snw / (snw + SCALE)
    dry = np.clip(mrso / 112.5, 0, 1)
    beta = fs + (1 - fs) * dry
    return fs, beta, 1 + LF / LV * fs / np.maximum(beta, 1e-9)


def stations(run, meta, law, names, forest, ice, lat, lon):
    st = json.loads((run / "stations/stations.json").read_text())["stations"]
    tm = np.load(run / "stations/time.npy").astype(float)
    get = lambda k, j: np.load(run / f"stations/{k}.npy")[:, j].astype(float)
    total = {o: np.zeros(3) for o in "bc"}
    ratios = []
    print("\nstations: snow hours; option: dH held, dH answering, skin, 2 m (nights in snow hours), night 2 m and range over the whole year")
    for j, s in enumerate(st):
        snw = get("snw", j)
        if get("land", j)[0] < 0.9 or (snw > 1).mean() < 0.1:
            continue
        ts, tas, q, u10, ps, shf, mrso = (get(k, j) for k in ("ts", "tas", "huss", "sfcwind", "ps", "shf", "mrso"))
        tau = np.hypot(get("tauu", j), get("tauv", j))
        fs, beta, lost = wetness(snw, mrso)
        lt = nc.solar_hours(tm, s["lon"], meta)
        night = (lt % 24 >= 21) | (lt % 24 < 5)
        t1, u1, miss = law.invert(ts, tas, q, u10, ps)
        q1, evap = q, get("lhf", j)
        thl, q, ul, good = law.all_three(ts, q, ps, shf, evap, tau, np.maximum(beta, 1e-3), t1, u1)
        on = snw > 1
        a = on & good
        dt, du = np.median(np.abs(thl - t1)[a]), np.median(np.abs(ul / np.maximum(u1, 0.1) - 1)[a])
        ok = dt <= 1.5 and du <= 0.25 and good[on].mean() >= 0.9
        jj, ii = np.abs(lat - s["lat"]).argmin(), int(np.abs((lon - s["lon"] + 180) % 360 - 180).argmin())
        f = forest[jj, ii]
        kind = "ice sheet" if ice[jj, ii] else f"forest {f:.2f}"
        h0, e0, _, za, il = law.both(ts, thl, q, ul, ps, ROUGH, beta)[:5]
        old = law.t2(ts, thl, za, il, ROUGH)
        text = f"  {s['name']:12s} {kind:12s} snow {on.mean():.2f}, check {dt:.2f} K, {100 * du:.0f} %, solved {good[on].mean():.2f} {'met' if ok else 'MISSED'}; H rebuilt / saved {h0[a].mean():+.1f} / {shf[a].mean():+.1f}, LE {e0[a].mean():+.1f} / {evap[a].mean():+.1f}; melting {(ts[a] > MELT - 0.05).mean():.2f}"
        for o, share in (("b", fs * (1 - f)), ("c", fs)):
            z0 = np.where(on, mix(share), ROUGH)
            h1 = law.both(ts, thl, q, ul, ps, z0, beta)[0]
            x = law.answer(ts, thl, q, ul, ps, z0, beta, lost, DAY_GROUND, on)
            h2, _, _, za2, il2 = law.both(x, thl, q, ul, ps, z0, beta)[:5]
            new = law.t2(x, thl, za2, il2, z0)
            d = np.where(a, new - old, 0.0)
            r = daily_range(tas + d, np.floor(lt / 24).astype(int)) - daily_range(tas, np.floor(lt / 24).astype(int))
            n = a & night
            text += (f"\n      ({o}) dH {(h1 - h0)[a].mean():+.1f}, {(h2 - h0)[a].mean():+.1f} W/m2; skin all {(x - ts)[a].mean():+.2f}, night {(x - ts)[n].mean():+.2f} K; "
                     f"2 m night {d[n].mean():+.2f} K; year: night {d[night].mean():+.2f}, range {r:+.2f} K")
            if s["name"] in names and ok:
                total[o] += [d[night].mean(), r, 1]
            if o == "c":
                first = law.both(ts, t1, q1, u1, ps, z0, beta)[0] - law.both(ts, t1, q1, u1, ps, ROUGH, beta)[0]
                ratios.append(((h1 - h0)[a].mean(), first[a].mean()))
        print(text)
    r = np.array(ratios)
    print(f"  dH (c) held, second way over first way (the map's): {r[:, 0].mean():+.1f} / {r[:, 1].mean():+.1f} = {r[:, 0].mean() / r[:, 1].mean():.2f}")
    for o, v in total.items():
        print(f"  ({o}) mean of the {len(names)} stations of the record ({v[2]:.0f} with snow): nights {v[0] / len(names):+.3f} K = {-v[0] / len(names) / 0.9:+.1%} of 0.9 K; range {v[1] / len(names):+.3f} K = {v[1] / len(names) / 3:+.1%} of 3 K")


def cells(run, meta, law, forest, ice, lat, lon):
    w1 = np.repeat(np.asarray(meta["grid"]["weights"])[:, None], lon.size, 1)
    start, year = float(meta["config"]["climatology"]["start"]) / 900, float(meta["calendar"]["year"])
    hs = sorted(int(os.path.basename(f)[2:-4]) for f in glob.glob(str(run / "fields/t_*.npy")))
    names = ("H0", "E0", *(o + k for o in "bcde" for k in ("H", "E", "H2", "E2", "T")), "mH", "mE", "fs")
    acc = {k: np.zeros((12, *w1.shape)) for k in names}
    num = np.zeros(12)
    ri_all = {k: [] for k in ("ice", "open", "forest")}
    for h in [h for h in hs if h >= start]:
        f = lambda n: np.asarray(np.load(run / f"fields/{n}_{h}.npy", mmap_mode="r"), float)
        t, q = f("t")[-1], f("q")[-1]
        ts, ps, land, snw, mrso = (f(n) for n in ("ts", "ps", "land", "snw", "mrso"))
        try:
            u10 = np.hypot(weather(run, "uas", h / 4), weather(run, "vas", h / 4))
        except IndexError:
            continue
        ul = 1.4 * u10
        for _ in range(80):
            ul = 0.5 * ul + 0.5 * u10 / ten_metre(ul, t, q, ts, ps, law.sig, law.rd, law.cp, law.g, 0.1, 0.01)
        thl = t + law.g * nc.lowest(t, q, ps, law.sig, law.rd, law.g)[0] / law.cp
        m = min(int((h * 900.0 / year) % 1.0 * 12), 11)
        fs, beta, lost = wetness(snw, mrso)
        on = snw > 1
        num[m] += 1
        h0, e0, ri, za = law.both(ts, thl, q, ul, ps, ROUGH, beta)[:4]
        acc["H0"][m] += h0
        acc["E0"][m] += e0
        acc["fs"][m] += np.where(on, fs, 0)
        depth = snw / RHO_SNOW
        for o, share in (("b", fs * (1 - forest)), ("c", fs), ("d", fs * (1 - forest)), ("e", depth / (10 * ROUGH + depth) * (1 - forest))):
            z0, area = np.where(on, mix(share), ROUGH), np.where(on, share, 0) if o == "d" else None
            h1, e1 = law.fluxes(ts, thl, q, ul, ps, z0, beta, area)
            x = law.answer(ts, thl, q, ul, ps, z0, beta, lost, SEASON_GROUND, on, area)
            h2, e2 = law.fluxes(x, thl, q, ul, ps, z0, beta, area)
            for k, v in ((o + "H", h1 - h0), (o + "E", e1 - e0), (o + "H2", h2 - h0), (o + "E2", e2 - e0), (o + "T", x - ts)):
                acc[k][m] += np.where(on, v, 0)
        h1, e1 = law.both(ts, thl, q, ul, ps, SMOOTH, beta)[:2]
        acc["mH"][m] += np.where(on, fs * (h1 - h0), 0)
        acc["mE"][m] += np.where(on, fs * (e1 - e0), 0)
        winter = np.where(lat[:, None] > 0, m in (11, 0, 1), m in (5, 6, 7)) & on & (land > 0.99) & (fs > 0.5)
        for k, s in (("ice", ice), ("open", ~ice & (forest < 0.2)), ("forest", ~ice & (forest >= 0.5))):
            s = s & winter
            ri_all[k].append(np.c_[ri[s], za[s], w1[s]])
    for k in acc:
        acc[k] /= num[:, None, None]
    dry = np.load(sorted(glob.glob(str(run / "fields/land_*.npy")))[0]) > 0.99
    saved = {k: np.load(run / f"climatology/monthly_{n}.npy").astype(float) for k, n in (("H", "shf"), ("E", "lhf"))}
    la, lo = lat[:, None] * np.ones(lon.size), lon[None] * np.ones((lat.size, 1))
    south = la < -60
    regions = {"land north of 50 N without Greenland": dry & (la > 50) & ~ice, "Greenland": dry & ice & ~south & (lo > 280) & (lo < 350),
               "Antarctica": dry & south, "open land north of 50 N": dry & (la > 50) & ~ice & (forest < 0.2),
               "forest north of 50 N": dry & (la > 50) & ~ice & (forest >= 0.5), "all land": dry}
    print(f"\nmap: {num.sum():.0f} snapshots; W/m2 and K")
    for n, s in regions.items():
        wm = lambda x: float((x * w1)[s].sum() / w1[s].sum())
        y = {k: wm(v.mean(0)) for k, v in acc.items()}
        c = {k: wm(v.mean(0)) for k, v in saved.items()}
        ok = abs(y["H0"] - c["H"]) <= 5 and abs(y["E0"] - c["E"]) <= 10
        print(f"\n{n}: {int(s.sum())} cells, forest {wm(np.where(ice, 0, forest)):.2f}, ice sheet {wm(ice.astype(float)):.2f}, mean snow cover {y['fs']:.2f}; rebuilt / saved H {y['H0']:+.1f} / {c['H']:+.1f}, LE {y['E0']:+.1f} / {c['E']:+.1f}: closure {'met' if ok else 'MISSED'}")
        k = (acc["fs"] > 0.5) & s
        wk = lambda x: float((x * w1)[k].sum() / (np.broadcast_to(w1, k.shape))[k].sum())
        v = AFTER_STEP * wk(acc["H0"]), wk(saved["H"]), wk(acc["E0"]), wk(saved["E"])
        print(f"  second check, {int(k.sum())} cell-months with cover > 0.5: H x {AFTER_STEP} / saved {v[0]:+.1f} / {v[1]:+.1f}, LE {v[2]:+.1f} / {v[3]:+.1f}: {'met' if abs(v[0] - v[1]) <= 5 and abs(v[2] - v[3]) <= 10 else 'MISSED'}")
        for o, l in (("b", "(b) ice and open snow"), ("c", "(c) all snow"), ("d", "(d) as (b), coefficients"), ("e", "(e) as (b), burial by depth"), ("m", "upper limit (c), areas mixed")):
            print(f"  {l:28s} held dH {y[o + 'H']:+.1f}, dLE {y[o + 'E']:+.1f}" + (f"; skin answers dH {y[o + 'H2']:+.1f}, dLE {y[o + 'E2']:+.1f}, skin {y[o + 'T']:+.2f} K" if o != "m" else ""))
        sheet = lambda k: (wm(np.where(ice, acc["b" + k].mean(0), 0)), wm(np.where(ice, 0, acc["b" + k].mean(0))), wm(np.where(ice, 0, acc["c" + k].mean(0) - acc["b" + k].mean(0))))
        print("  split, ice sheets / open snow / snow on forest: " + "; ".join(f"{l} " + " / ".join(f"{v:+.2f}" for v in sheet(k)) for l, k in (("held dH", "H"), ("dLE", "E"), ("answering dH", "H2"), ("dLE", "E2"), ("skin", "T"))))
        if n.startswith("land north"):
            for l, v in (("ice sheets", 0), ("open snow", 1), ("snow on forest", 2)):
                best = max(sheet("H")[v], sheet("H2")[v])
                print(f"    share of the 45 W/m2, {l}: {AFTER_STEP * best / 45:+.1%}")
            print(f"    share of the 45 W/m2: (b) {AFTER_STEP * max(y['bH'], y['bH2']) / 45:+.1%}, (c) {AFTER_STEP * max(y['cH'], y['cH2']) / 45:+.1%} (all with the factor {AFTER_STEP})")
        for l, k in (("saved H", None), ("snow cover", "fs"), ("(b) dH held", "bH"), ("(b) dH answers", "bH2"), ("(b) dLE answers", "bE2"), ("(b) skin", "bT"), ("(c) dH held", "cH"), ("(c) dH answers", "cH2"), ("(c) dLE answers", "cE2"), ("(c) skin", "cT")):
            v = saved["H"] if k is None else acc[k]
            print(f"    {l:16s} " + " ".join(f"{wm(v[m]):6.2f}" for m in range(12)))
    print("\nwinter states with snow cover > 0.5: C_D, C_H in 1e-3 at the lowest level; neutral, then at the quartiles of Ri")
    for k, v in ri_all.items():
        v = np.concatenate(v)
        o = np.argsort(v[:, 0])
        c = np.cumsum(v[o, 2]) / v[:, 2].sum()
        qs = [float(np.interp(p, c, v[o, 0])) for p in (0.25, 0.5, 0.75)]
        za = np.average(v[:, 1], weights=v[:, 2])
        print(f"  {k}: {len(v)} states, level {za:.0f} m, stable {np.average(v[:, 0] > 0, weights=v[:, 2]):.2f}, Ri " + " / ".join(f"{x:.3f}" for x in qs))
        for z0 in (ROUGH, SMOOTH):
            print(f"    {1000 * z0:3.0f} mm: " + "; ".join("C_D {:.2f} C_H {:.2f}".format(*(1e3 * float(x) for x in nc.coefficients("louis", za, z0, 0.1 * z0, np.array(r)))) for r in [0.0, *qs]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("forest")
    p.add_argument("rows")
    p.add_argument("--run", default=RUN)
    p.add_argument("--closed", action="store_true")
    p.add_argument("--trees")
    a = p.parse_args()
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    c = np.load(a.forest)["counts"]
    lat, lon = np.degrees(meta["grid"]["lat"]), np.degrees(meta["grid"]["lon"])
    total = np.maximum(c.sum(-1), 1e-9)
    forest = (c[..., 0] if a.closed else c[..., 0] + c[..., 1]) / total
    # the map ends at 80 N: the cells without data there and between 60 and 10 W are the north of Greenland
    north = (c.sum(-1) == 0) & (lat[:, None] > 79) & (lon[None] > 290) & (lon[None] < 350)
    ice = (c[..., 2] / total >= 0.5) | (lat[:, None] < -60) | north
    forest = np.load(a.trees).astype(float) if a.trees else np.where(ice, 0.0, forest)
    names = {r["name"] for r in json.loads(pathlib.Path(a.rows).read_text())}
    law = Snow(meta)
    stations(run, meta, law, names, forest, ice, lat, lon)
    cells(run, meta, law, forest, ice, lat, lon)


if __name__ == "__main__":
    main()
