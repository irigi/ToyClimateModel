#!/usr/bin/env python3
"""The model's radiation against RRTMG on columns of the item 5 planets, clear and cloudy, light and heat. Offline; information only.
What is compared, the checks and what each outcome means were written first: docs/plans/red-star-warmth.md, last part.

  .rrtmg/bin/python tools/red_star_columns.py --bin PROGRAM --runs out/info46 --out DIR checks     # checks 1 to 3, whole planet
  .rrtmg/bin/python tools/red_star_columns.py --bin PROGRAM --runs out/info46 --out DIR score      # refuses to run before the checks held
  ... figure                                                                                       # from the errors saved by score

RRTMG is run, nothing is fitted; only fluxes are printed.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys
import tempfile
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import hot_top_columns as h  # noqa: E402
from cloud_optics_cause import EBERT_CURRY, R_ICE, R_LIQ, SLINGO, band, slingo_band_of  # noqa: E402

NLAT, NLON, NLEV = 32, 64, 26
SUN_FILE = "cases/data/spectra/sun_tsis1_hsrs.txt"
K_LIQ, K_ICE = 90.361, 1000.0 * (0.005 + 1.0 / R_ICE)  # heat, gray absorption of the model's clouds [m2/kg] (cloud_optics.rs)
GASES = {"P": {"CH4": 1650e-9, "N2O": 0.0}, "S": {"CH4": 0.0, "N2O": 0.0}, "E": {"CH4": 1650e-9, "N2O": 306e-9}}
SETS = [([band(SLINGO[i], R_LIQ), band(EBERT_CURRY[i], R_ICE)]) for i in (slingo_band_of(*b) for b in h.BANDS)]
SEEDS = [150 + 1000 * i for i in range(8)]
TERMS = ("light, clear", "light, clouds", "heat, clear", "heat, clouds")


# ---- columns of a saved year end ------------------------------------------------------------------------------------------
def sun(orbit, rate, time):
    """Declination and longitude under the sun for a circular orbit that starts at longitude 0 (system/orbit.rs)."""
    if orbit["tidally_locked"]:
        if orbit["eccentricity"] or orbit["obliquity"]:
            raise SystemExit("a locked planet only with a circular orbit and no tilt")
        return 0.0, math.radians(orbit["substellar_lon"])
    if orbit["eccentricity"] or orbit["start_solar_longitude"]:
        raise SystemExit("only a circular orbit from longitude 0")
    eps, ls = math.radians(orbit["obliquity"]), 2 * math.pi * time / orbit["year"]
    ra = (math.atan2(math.cos(eps) * math.sin(ls), math.cos(ls)) - ls + math.pi) % (2 * math.pi) - math.pi
    return math.asin(math.sin(eps) * math.sin(ls)), math.radians(orbit["substellar_lon"]) - rate * time + ls + ra


def year_end(folder):
    """All 2048 columns of a restart, the sun of the step before it, and the area weights."""
    folder = pathlib.Path(folder)
    meta, d = json.loads((folder / "meta.json").read_text()), folder / "restart"
    cfg = meta["config"]
    mu, w = np.polynomial.legendre.leggauss(NLAT)
    mu, w = mu[::-1], w[::-1]
    if not np.allclose(np.sin(meta["grid"]["lat"]), mu, atol=1e-6):
        raise SystemExit("the grid's rows are not the ones expected")
    p, lon = h.legendre(mu), np.array(meta["grid"]["lon"], float)

    def grid(f):
        x, n, out = np.load(d / f"{f}.npy"), 0, np.zeros((NLAT, NLON))
        c = x[:, 0] + 1j * x[:, 1]
        for m in range(h.M + 1):
            a = sum(c[n + l - m] * p[l, m] for l in range(m, h.M + 1))
            n += h.M + 1 - m
            out += (1 if m == 0 else 2) * np.real(np.outer(a, np.exp(1j * m * lon)))
        return out

    def flat(f):
        return np.load(d / f"{f}.npy").reshape(-1)[: NLAT * NLON].reshape(NLAT, NLON)

    t = np.array([300.0 + grid(f"curr_tmp_{k:03d}") for k in range(NLEV)])
    ps = np.exp(grid("curr_lnps"))
    q = np.array([flat(f"curr_gtracer0_{k:03d}") for k in range(NLEV)]).clip(0)
    if not 9e4 < ps.mean() < 1.1e5:
        raise SystemExit(f"surface pressure not understood: {ps.mean()}")
    ice_h, snow, t_ice, t_sea = (flat(f"grid_{n}") for n in ("ice_h", "ice_snow", "ice_ts", "t_ml"))
    sic = np.where(ice_h > 0, np.minimum(ice_h / cfg["surface"]["ice_h0"], 1.0), 0.0)
    floe_snow = np.where(sic > 0, snow / np.where(sic > 0, sic, 1.0), 0.0)
    cover = floe_snow / (floe_snow + 6.6)
    warm = np.clip(t_ice - 272.15, 0.0, 1.0)  # albedo.rs: loss per kelvin above one below melting
    alb, fixed = [], cfg["surface"].get("ice_snow_albedo")
    for ice, ice_loss, sn, sn_loss in [(a, 0.0, a, 0.0) for a in fixed] if fixed else ((0.73, 0.075, 0.96, 0.10), (0.33, 0.075, 0.68, 0.15)):
        a = (1 - cover) * (ice - ice_loss * warm) + cover * (sn - sn_loss * warm)
        alb.append((1 - sic) * 0.06 + sic * a)
    ts = ((1 - sic) * t_sea**4 + sic * np.where(sic > 0, t_ice, 0.0) ** 4) ** 0.25  # one temperature with the tiles' emission
    mem = np.load(d / "physics_memory.npy").reshape(NLAT * NLON, -1)[:, : 3 * NLEV]
    last = np.genfromtxt(folder / "diagnostics.csv", delimiter=",", names=True)[-1]
    dec, sub = sun(cfg["orbit"], meta["planet"]["rotation_rate"], float(last["time_s"]) - cfg["dt"])
    la = np.array(meta["grid"]["lat"], float)  # radians, as lon
    cz = np.maximum(np.sin(la)[:, None] * math.sin(dec) + np.cos(la)[:, None] * math.cos(dec) * np.cos(lon[None, :] - sub), 0.0)
    half = np.array(cfg["sigma_half"])
    star = cfg["system"]["star"]
    cols = []
    for j in range(NLAT):
        for i in range(NLON):
            cols.append({"p_half": (half * ps[j, i]).tolist(), "t": t[:, j, i].tolist(), "q": q[:, j, i].tolist(), "ts": float(ts[j, i]),
                         "albedo": [float(alb[0][j, i]), float(alb[1][j, i])], "s0": float(cfg["orbit"]["instellation"] * cz[j, i]),
                         "mu0": float(max(cz[j, i], 0.05)), "t_eff": star["t_eff"], "co2_ppm": 400.0, "mu_min": 0.05, "gravity": meta["planet"]["gravity"],
                         "spectrum": star["spectrum"], "cloud": mem[j * NLON + i].tolist()})
    return cols, np.repeat(w, NLON) / (w.sum() * NLON), last


def chosen():
    """Indices of the 128 columns: 4 longitudes a quarter turn apart in every row, shifted by the golden ratio from row to row."""
    return [j * NLON + (int((j * 0.6180339887 % 1) * NLON / 4) + k * NLON // 4) % NLON for j in range(NLAT) for k in range(4)]


def total_cover(c):
    clear, before = 1.0, 0.0
    for x in np.clip(c, 0, 1):
        clear = clear * (1 - max(before, x)) / (1 - before) if before < 1 - 1e-12 else 0.0
        before = x
    return min(max(1 - clear, 0.0), 1.0)


# ---- the two codes: a row = (light up at the top, light taken by the ground, heat lost at the top, heat down at the ground) ---------------
def ours(binary, cols, cloud):
    cs = [{k: v for k, v in c.items() if cloud or k != "cloud"} for c in cols]
    with tempfile.TemporaryDirectory() as td:
        k, f = pathlib.Path(td) / "k.toml", pathlib.Path(td) / "c.json"
        k.write_text("")
        f.write_text(json.dumps(cs))
        r = subprocess.run([str(binary), "radiation", "--knobs", str(k), "--columns", str(f)], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        raise SystemExit(r.stderr)
    return np.array([[x["sw_up_top"], x["sw_net_sfc"], x["olr"], x["lw_down_sfc"]] for x in json.loads(r.stdout)])


def red_share(spec, cache={}):  # noqa: B006
    """Light between 0.625 and 0.7 um as a share of all light beyond 0.625 um."""
    if spec not in cache:
        lo, hi, f = np.loadtxt(ROOT / spec, comments="#").T
        part = lambda a, b: np.sum(f * np.clip(np.minimum(hi, b) - np.maximum(lo, a), 0, None))  # noqa: E731
        cache[spec] = part(0.625, 0.7) / part(0.625, 1e4 / 820)
    return cache[spec]


def untouched(c, gases):
    """Clear-sky light by climlab's shortwave class alone with its own Sun: nothing of the band factors is handed over."""
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    from climlab.radiation.rrtm import RRTMG_SW

    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=np.array(c["p_half"]) / 100.0))
    st = {"Tatm": Field(np.array(c["t"]), domain=atm), "Ts": Field([c["ts"]], domain=SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])}))}
    r = RRTMG_SW(state=st, specific_humidity=np.array(c["q"]), albedo=c["albedo"][0], insolation=c["s0"], coszen=c["mu0"], icld=0)
    for k in list(r.absorber_vmr):
        r.absorber_vmr[k] = 0.0 * np.asarray(r.absorber_vmr[k])
    for k, v in ({"CO2": c["co2_ppm"] * 1e-6, "O2": 0.21} | gases).items():
        r.absorber_vmr[k] = v
    r.compute_diagnostics()
    return np.array([np.asarray(r.SW_flux_up_clr).ravel()[0], np.asarray(r.SW_flux_net_clr).ravel()[-1]])


def one_call(c, factor, gases, frac, liq, ice, optics, seed):
    """One RRTMG call. liq, ice: in-cloud paths [kg/m2]. optics 'ours' or 'rrtmg'. Returns clear and all-sky rows and the light arriving."""
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field

    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=np.array(c["p_half"]) / 100.0))
    st = {"Tatm": Field(np.array(c["t"]), domain=atm), "Ts": Field([c["ts"]], domain=SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])}))}
    own = optics == "ours"
    vis, nir = c["albedo"]
    nir = nir + (vis - nir) * red_share(c["spectrum"])  # RRTMG changes from one ground value to the other at 0.625 um, the model at 0.7
    r = climlab.radiation.RRTMG(state=st, specific_humidity=np.array(c["q"]), asdir=vis, asdif=vis, aldir=nir, aldif=nir, insolation=c["s0"], coszen=c["mu0"],
                                emissivity=1.0, icld=2, inflgsw=0 if own else 2, inflglw=0 if own else 2, permuteseed_sw=seed, permuteseed_lw=seed + 150,
                                cldfrac=frac, clwp=1e3 * liq, ciwp=1e3 * ice, r_liq=R_LIQ + 0 * liq, r_ice=R_ICE + 0 * liq, isolvar=-1, bndsolvar=np.asarray(factor, float))
    r.subprocess["SW"].permuteseed = seed  # climlab 0.9.2 loses permuteseed_sw on the way
    for k in list(r.absorber_vmr):
        r.absorber_vmr[k] = 0.0 * np.asarray(r.absorber_vmr[k])
    for k, v in ({"CO2": c["co2_ppm"] * 1e-6, "O2": 0.21} | gases).items():
        r.absorber_vmr[k] = v
    if own:
        tau, ssa, asm = (np.zeros((14, 1, NLEV)) for _ in range(3))
        for b, ((kl, wl, gl), (ki, wi, gi)) in enumerate(SETS):
            tl, ti = liq * kl, ice * ki
            s = tl * wl + ti * wi
            tau[b, 0] = (tl + ti)[::-1]  # RRTMG counts from the ground
            ssa[b, 0] = np.divide(s, tl + ti, out=np.zeros(NLEV), where=tl + ti > 0)[::-1]
            asm[b, 0] = np.divide(tl * wl * gl + ti * wi * gi, s, out=np.zeros(NLEV), where=s > 0)[::-1]
        heat = np.repeat((K_LIQ * liq + K_ICE * ice)[None, None, ::-1], 16, axis=0)
        sw, lw = r.subprocess["SW"], r.subprocess["LW"]
        sw_args, lw_args = sw._prepare_sw_arguments, lw._prepare_lw_arguments

        def light():
            a = sw_args()
            if np.shape(a[37]) != tau.shape or len(a) != 45:
                raise RuntimeError("climlab's list of arguments (light) is not the one expected")
            a[37:41] = tau, ssa, asm, asm**2
            return a

        def warmth():
            a = lw_args()
            if np.shape(a[-2]) != heat.shape:
                raise RuntimeError("climlab's list of arguments (heat) is not the one expected")
            a[-2] = heat
            return a

        sw._prepare_sw_arguments, lw._prepare_lw_arguments = light, warmth
    r.compute_diagnostics()

    def f(n):
        return np.asarray(r.diagnostics[n]).ravel()

    dark = c["s0"] <= 0
    rows = []
    for x in ("_clr", ""):
        up, net = (0.0, 0.0) if dark else (f("SW_flux_up" + x)[0], f("SW_flux_net" + x)[-1])
        rows.append((up, net, f("LW_flux_up" + x)[0], f("LW_flux_down" + x)[-1]))
    rows = np.array(rows, float)
    if not np.isfinite(rows).all():
        raise RuntimeError("RRTMG: not finite")
    return rows[0], rows[1], 0.0 if dark else f("SW_flux_down_clr")[0]


def reference(cols, factor, gases, way):
    """Clear and all-sky rows of all columns. way: 'same' = the model's two parts; 'overlap' = RRTMG's own overlap, our optics;
    'own' = its overlap and its optics."""
    clear, cloudy = [], []
    for c in cols:
        frac, liq, ice = np.array(c["cloud"]).reshape(3, NLEV)
        frac = np.clip(frac, 0, 1)
        cc = total_cover(frac)
        if way == "same":
            thin = frac / cc if cc > 0 else 0 * frac
            full = ((liq + ice) * thin > 0).astype(float)
            a, b, _ = one_call(c, factor, gases, full, liq * thin, ice * thin, "ours", SEEDS[0])
            clear.append(a)
            cloudy.append((1 - cc) * a + cc * b)
        else:
            r = [one_call(c, factor, gases, frac, liq, ice, "ours" if way == "overlap" else "rrtmg", s) for s in SEEDS]
            clear.append(r[0][0])
            cloudy.append(np.mean([x[1] for x in r], axis=0))
    return np.array(clear), np.array(cloudy)


def kept(clear, cloudy, w):
    """Heat the planet keeps, by term, at the top; then the same terms at the ground (light taken, heat coming down)."""
    top = np.stack([-clear[:, 0], clear[:, 0] - cloudy[:, 0], -clear[:, 2], clear[:, 2] - cloudy[:, 2]])
    low = np.stack([clear[:, 1], cloudy[:, 1] - clear[:, 1], clear[:, 3], cloudy[:, 3] - clear[:, 3]])
    return top @ w, low @ w


# ---- the two steps --------------------------------------------------------------------------------------------------------
def factors(spec):
    return h.shares_of(spec, None) / h.KURUCZ


def checks(a):
    ok = a.out / "checks_held"
    ok.unlink(missing_ok=True)
    bad = []

    def test(name, value, limit):
        print(f"  {name:74} {value:8.3f}  limit {limit}  {'ok' if abs(value) <= limit else 'MISSED'}")
        if not abs(value) <= limit:
            bad.append(name)

    red, w, _ = year_end(a.runs / "i5_adleo/y25")
    pick = chosen()
    some = [red[i] | {"s0": 340.0, "mu0": 0.5, "albedo": [0.06, 0.06]} for i in pick[::8]]
    none = np.zeros(NLEV)
    call = lambda c, f: one_call(c, f, GASES["P"], none, none, none, "ours", 150)  # noqa: E731
    plain = [untouched(c, GASES["P"]) for c in some]
    ones, tsis, leo = ([call(c, f) for c in some] for f in (np.ones(14), factors(SUN_FILE), factors("reference/spectra/adleo.txt")))
    print("Checks of the light, 16 columns, 340 W/m2 at cos 0.5, clear sky")
    test("1. factors 1 less untouched, largest", max(abs(x[0][:2] - y).max() for x, y in zip(ones, plain)), 0.01)
    test("2. Sun's file less untouched, light up at the top, mean", float(np.mean([x[0][0] - y[0] for x, y in zip(tsis, plain)])), 2.0)
    test("2. Sun's file less untouched, light taken by the ground, mean", float(np.mean([x[0][1] - y[1] for x, y in zip(tsis, plain)])), 3.0)
    test("3. light arriving less 340, Sun's file, largest", max(abs(x[2] - 340.0) for x in tsis), 0.1)
    test("3. light arriving less 340, AD Leo, largest", max(abs(x[2] - 340.0) for x in leo), 0.1)
    for name, y in (("i5_adleo", 25), ("i5_sun", 1)):
        cols, w, last = year_end(a.runs / f"{name}/y{y:02d}")
        x, z = ours(a.bin, cols, False), ours(a.bin, cols, True)
        s0 = np.array([c["s0"] for c in cols]) @ w
        print(f"{name}, all 2048 columns with our own radiation less the run's last row")
        test("light arriving", s0 - last["rsdt"], 0.5)
        test("light taken up, clear", s0 - x[:, 0] @ w - last["asr_cs"], 1.5)
        test("light taken up", s0 - z[:, 0] @ w - last["asr"], 1.5)
        test("heat lost, clear", x[:, 2] @ w - last["olr_cs"], 1.5)
        test("heat lost", z[:, 2] @ w - last["olr"], 1.5)
        test("heat down at the ground", z[:, 3] @ w - last["rlds"], 1.5)
    if bad:
        raise SystemExit(f"{len(bad)} missed: STOP, no comparison")
    ok.write_text("checks 1 to 3 and the whole planet held\n")
    print("all held")


def table(title, rows):
    print(f"\n{title}\n{'':44}" + "".join(f"{t:>15}" for t in TERMS) + f"{'sum':>9}")
    for name, v in rows:
        print(f"{name:44}" + "".join(f"{x:+15.2f}" for x in v) + f"{sum(v):+9.2f}")


def score(a):
    if not (a.out / "checks_held").exists():
        raise SystemExit("run the checks first")
    pick = chosen()
    out = {}
    for name, last in (("i5_adleo", 25), ("i5_sun", 1)):
        years = list(range(16, 26)) if name == "i5_adleo" else [1]
        spec = json.loads((a.runs / name / f"y{last:02d}" / "meta.json").read_text())["config"]["system"]["star"]["spectrum"]
        fac, errors, lows = factors(spec), [], []
        for y in years:
            cols, w, _ = year_end(a.runs / name / f"y{y:02d}")
            cols, w4 = [cols[i] for i in pick], w[pick] / w[pick].sum()
            us = kept(ours(a.bin, cols, False), ours(a.bin, cols, True), w4)
            it = kept(*reference(cols, fac, GASES["P"], "same"), w4)
            errors.append(us[0] - it[0])
            lows.append(us[1] - it[1])
            if y != last:
                continue
            table(f"{name}, end of year {y}, 128 columns: AT THE TOP, heat the planet keeps [W/m2]", [("ours", us[0]), ("RRTMG, same cloud, gases P", it[0]), ("ERROR, ours less RRTMG", us[0] - it[0])])
            table("AT THE GROUND, light taken and heat coming down", [("ours", us[1]), ("RRTMG", it[1]), ("ERROR, ours less RRTMG", us[1] - it[1])])
            more = [(f"gases {g}: ours less RRTMG", us[0] - kept(*reference(cols, fac, GASES[g], "same"), w4)[0]) for g in ("S", "E")]
            b, c = (kept(*reference(cols, fac, GASES["P"], way), w4)[0] for way in ("overlap", "own"))
            table("beside it, at the top (not added to the error)", [*more, ("b) our two parts less RRTMG's overlap", it[0] - b), ("c) our drops less RRTMG's drops", b - c)])
        e = np.array(errors)
        out[name] = {"years": years, "top": e.tolist(), "ground": np.array(lows).tolist()}
        if len(years) > 1:
            n = len(years)
            table(f"{name}, ten year ends, at the top", [("mean error", e.mean(0)), ("twice the chance error", 2 * e.std(0, ddof=1) / math.sqrt(n))])
            s = e.sum(1)
            print(f"  sum of the four: {s.mean():+.2f} +/- {2 * s.std(ddof=1) / math.sqrt(n):.2f}; single years {s.min():+.2f} to {s.max():+.2f}")
            table(f"{name}, ten year ends, at the ground", [("mean error", np.array(lows).mean(0))])
    (a.out / "errors.json").write_text(json.dumps(out, indent=1))


def figure(a):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = json.loads((a.out / "errors.json").read_text())
    ink, soft, grid = "#191919", "#666666", "#e7e7e7"
    plt.rcParams.update({"font.size": 9, "text.color": ink, "xtick.color": soft, "ytick.color": ink, "axes.edgecolor": soft})
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), constrained_layout=True, sharey=True)
    for x, place, title in ((ax[0], "top", "At the top: heat the planet keeps"), (ax[1], "ground", "At the ground: light taken, heat coming down")):
        for name, colour, mark, off, label in (("i5_adleo", "#dc3c3d", "o", -0.13, "red star, mean of ten year ends"), ("i5_sun", "#257de0", "D", 0.13, "Sun, year 1")):
            e = np.array(d[name][place]).mean(0)
            x.plot([*e, e.sum()], np.arange(5) + off, mark, color=colour, ms=8, mec="white", label=label)
        x.axvline(0, color=soft, lw=0.8)
        x.axhline(3.5, color=grid, lw=1)
        x.set(title=title, xlabel="ours less RRTMG [W/m²]", xlim=(-6, 6))
        x.set_yticks(range(5), [*TERMS, "sum"])
        x.spines[["top", "right"]].set_visible(False)
        x.grid(axis="x", color=grid, lw=0.6)
        x.set_axisbelow(True)
    ax[0].invert_yaxis()
    fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, loc="outside lower center", ncols=2)
    fig.savefig(a.out / "red_star_columns.png", dpi=110)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bin", type=pathlib.Path, required=True)
    ap.add_argument("--runs", type=pathlib.Path, required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("step", choices=("checks", "score", "figure"))
    a = ap.parse_args()
    a.bin, a.runs = a.bin.resolve(), a.runs.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    {"checks": checks, "score": score, "figure": figure}[a.step](a)


if __name__ == "__main__":
    main()
