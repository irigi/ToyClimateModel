#!/usr/bin/env python3
"""Radiative heating by level in columns of saved states: the model's own scheme (`toyclim radiation`) beside RRTMG. Offline only.

    .rrtmg/bin/python -I tools/hot_top_columns.py --bin BINARY --out DIR

Global means over every 4th longitude and 2nd latitude, instantaneous sunlight of a planet that always turns the same side to its
star (star over 180 E), clear sky unless named "cloud". RRTMG is only run, nothing is fitted; no table of it is copied.
Variants of the model's scheme (one thing each):
  now        as it is
  sw_nodry   shortwave without the dry (well-mixed gas) near-infrared absorption
  lw_noco2t  longwave with the CO2 term switched off (what 360 ppm would give), so vapour keeps its own opacity
  lw_old     longwave with the CO2 term as before commit ee441d1 (the parabola at zero CO2)
  bb         shortwave with a blackbody star
  two_term   the shortwave form before 2026-12-18, blackbody
"""
import argparse, json, pathlib, subprocess, sys, tempfile, warnings
import numpy as np
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OLD = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel/out/archived-worktrees/p7/p7")
BANDS = [(2600, 3250), (3250, 4000), (4000, 4650), (4650, 5150), (5150, 6150), (6150, 7700), (7700, 8050), (8050, 12850),
         (12850, 16000), (16000, 22650), (22650, 29000), (29000, 38000), (38000, 50000), (820, 2600)]
KURUCZ = np.array([12.11, 20.36, 23.73, 22.43, 55.63, 102.93, 24.29, 345.74, 218.19, 347.20, 129.49, 50.15, 3.08, 12.89]) / 1368.22
N2 = 1039.68
# state: folder, sunlight, star temperature, spectrum, gravity, CO2 ppm, cp
STATES = {
    "i4_3000k": (ROOT / "out/info46_crash/b/restart", 1298.8, 3000.0, "reference/spectra/btsettl_3000.txt", 9.80616, 0.0, N2),
    "i6_s1200": (ROOT / "out/info46/i6_s1200/y05/restart", 1200.0, 3400.0, None, 13.73, 0.0, N2),
    "hab1": (ROOT / "out/hab1/info/restart", 900.0, 2600.0, "reference/spectra/trappist1_btsettl_2600.txt", 9.12, 400.0, N2),
    "old_3000k": (OLD / "hm18_fix/restart", 1299.74, 3000.0, None, 9.80616, 0.0, N2),
}
M = 21


def legendre(mu):
    p, s = {(0, 0): np.full_like(mu, 0.5**0.5)}, np.sqrt(1 - mu * mu)
    e = lambda l, m: np.sqrt((l * l - m * m) / (4 * l * l - 1.0))
    for m in range(M + 1):
        if m:
            p[m, m] = np.sqrt((2 * m + 1) / (2 * m)) * s * p[m - 1, m - 1]
        if m < M:
            p[m + 1, m] = np.sqrt(2 * m + 3) * mu * p[m, m]
        for l in range(m + 2, M + 1):
            p[l, m] = (mu * p[l - 1, m] - e(l - 1, m) * p[l - 2, m]) / e(l, m)
    return p


def columns(name):
    d, s0, teff, spec, g, co2, cp = STATES[name]
    mu, w = np.polynomial.legendre.leggauss(32)
    mu, w = mu[::-1], w[::-1]
    p, lon = legendre(mu), 2 * np.pi * np.arange(64) / 64

    def grid(f):
        x = np.load(d / f"{f}.npy")
        c, n, out = x[:, 0] + 1j * x[:, 1], 0, np.zeros((32, 64))
        for m in range(M + 1):
            a = sum(c[n + l - m] * p[l, m] for l in range(m, M + 1))
            n += M + 1 - m
            out += (1 if m == 0 else 2) * np.real(np.outer(a, np.exp(1j * m * lon)))
        return out
    t = np.array([300.0 + grid(f"curr_tmp_{k:03d}") for k in range(26)])
    ps = np.exp(grid("curr_lnps"))
    ps = ps if ps.mean() > 1e3 else ps * 1e5
    q = np.array([np.load(d / f"curr_gtracer0_{k:03d}.npy").reshape(-1)[:2048].reshape(32, 64) for k in range(26)]).clip(0)
    ice = np.load(d / "grid_ice_h.npy").reshape(-1)[:2048].reshape(32, 64)
    ts = np.where(ice > 0, np.load(d / "grid_ice_ts.npy").reshape(-1)[:2048].reshape(32, 64), np.load(d / "grid_t_ml.npy").reshape(-1)[:2048].reshape(32, 64))
    mem = np.load(d / "physics_memory.npy")
    half = np.array(json.loads((d / "restart.json").read_text())["config"]["sigma_half"])
    cz = np.outer(np.sqrt(1 - mu * mu), np.cos(lon - np.pi))
    out, wt = [], []
    for j in range(0, 32, 2):
        for i in range(0, 64, 4):
            z = cz[j, i]
            c = {"p_half": (half * ps[j, i]).tolist(), "t": t[:, j, i].tolist(), "q": q[:, j, i].tolist(), "ts": float(ts[j, i]),
                 "albedo": [0.06, 0.06], "s0": float(max(z, 0) * s0), "mu0": float(max(z, 0.05)), "t_eff": teff, "co2_ppm": co2,
                 "gravity": g, "mu_min": 0.05}
            if spec:
                c["spectrum"] = spec
            c["_mem"] = mem.reshape(2048, -1)[j * 64 + i][:78].tolist()
            out.append(c)
            wt.append(w[j])
    return out, np.array(wt) / np.sum(wt), g, cp


def model(binary, cols, knobs="", cloud=False, **over):
    cs = []
    for c in cols:
        c = {k: v for k, v in c.items() if k != "_mem"} | ({"cloud": c["_mem"]} if cloud else {}) | over
        cs.append({k: v for k, v in c.items() if v is not None})
    with tempfile.TemporaryDirectory() as td:
        k, c = pathlib.Path(td) / "k.toml", pathlib.Path(td) / "c.json"
        k.write_text(knobs)
        c.write_text(json.dumps(cs))
        r = subprocess.run([str(binary), "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        sys.exit(r.stderr)
    r = json.loads(r.stdout)
    return [np.array(x["sw_net"]) for x in r], [np.array(x["lw_down"]) - np.array(x["lw_up"]) for x in r], [x["olr"] for x in r]


def rrtmg(c, shares, co2):
    # RRTMG turns pressure into mass with Earth's gravity; scaling the gases gives the planet's own vapour and CO2 mass per layer
    # (the air between them, which only broadens and scatters, stays at Earth's)
    mass = 9.80665 / c["gravity"]
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=np.array(c["p_half"]) / 100.0))
    st = {"Tatm": Field(np.array(c["t"]), domain=atm),
          "Ts": Field([c["ts"]], domain=SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])}))}
    r = climlab.radiation.RRTMG(state=st, specific_humidity=np.array(c["q"]) * mass, albedo=0.06, insolation=c["s0"], coszen=c["mu0"],
                                isolvar=-1, bndsolvar=shares / KURUCZ, emissivity=1.0)
    for k in list(r.absorber_vmr):
        r.absorber_vmr[k] = 0.0 * np.asarray(r.absorber_vmr[k])
    r.absorber_vmr["CO2"] = co2 * 1e-6 * mass
    r.compute_diagnostics()
    f = lambda n: np.asarray(r.diagnostics[n]).ravel()
    return f("SW_flux_net_clr"), f("LW_flux_down_clr") - f("LW_flux_up_clr"), float(f("LW_flux_up_clr")[0])


def shares_of(spec, teff):
    if spec is None:
        c2, out = 1.438777e-2, []
        for a, b in BANDS:
            nu = np.linspace(a, b, 2001) * 100
            out.append(np.trapezoid(nu**3 / np.expm1(c2 * nu / teff), nu))
    else:
        lo, hi, f = np.loadtxt(ROOT / spec, comments="#").T  # bin edges [um] and the mean in the bin
        out = [np.sum(f * np.clip(np.minimum(hi, 1e4 / a) - np.maximum(lo, 1e4 / b), 0, None)) for a, b in BANDS]
    return np.array(out) / np.sum(out)


def equilibrium(a, nodry, noco2):
    """The global-mean column of a state: everything below sigma 0.2 and all vapour held, temperature above it stepped until heating
    and cooling balance. Sunlight: five sun heights that together give a quarter of the full flux. No motion, no mixing, no cloud."""
    x, wx = np.polynomial.legendre.leggauss(5)
    mus, wmu = 0.5 * (x + 1), 0.25 * wx  # integral over the lit half, half the planet
    y = np.log(1e-9 / 360)
    v = y + 0.223756 * y * y
    old = float(360 * np.exp((-1 + np.sqrt(1 + 4 * 0.223756 * v)) / (2 * 0.223756)))
    two = 'sw_form = "two_term"\ncloud_nir_bands = "combined"\n'
    for n in a.states:
        cols, w, g, cp = columns(n)
        _, s0, teff, spec, _, co2, _ = STATES[n]
        mean = lambda k: (w[:, None] * [c[k] for c in cols]).sum(0)
        ph, t0, q = mean("p_half"), mean("t"), mean("q")
        base = {k: cols[0][k] for k in cols[0] if k not in ("_mem",)} | {"p_half": ph.tolist(), "q": q.tolist(), "ts": float(np.dot(w, [c["ts"] for c in cols]))}
        free = 0.5 * (ph[1:] + ph[:-1]) / ph[-1] < 0.2
        ways = {"now": ("", {}), "nodry": (nodry, {}), "bb": ("", {"spectrum": None}), "noco2t": (noco2, {}), "rrtmg": None}
        if co2 == 0:
            ways |= {"lw old": ("", {"co2_ppm": old}), "two_term": (two, {"spectrum": None}), "lw old+two_term": (two, {"spectrum": None, "co2_ppm": old})}
        sh = shares_of(spec, teff)
        print(f"\n{n}: temperature above sigma 0.2 at equilibrium, vapour held at the state's", flush=True)
        print("sigma     " + " ".join(f"{0.5 * (ph[k] + ph[k + 1]) / ph[-1]:6.3f}" for k in range(int(free.sum()))) + "   left over K/day")
        print("state     " + " ".join(f"{t0[k]:6.0f}" for k in range(int(free.sum()))))
        for name, way in ways.items():
            t, step = t0.copy(), np.full(26, 3.0)
            last = np.zeros(26)
            for it in range(60 if way is None else 250):
                cs = [base | {"t": t.tolist(), "s0": float(m * s0), "mu0": float(m)} for m in mus]
                if way is None:
                    r = [rrtmg(c, sh, co2) for c in cs]
                    sw, lw = [z[0] for z in r], r[0][1]
                else:
                    sw, lws, _ = model(a.bin, cs, way[0], **way[1])
                    lw = lws[0]
                net = sum(m * z for m, z in zip(wmu, sw)) + lw
                h = -np.diff(net) * g / cp / np.diff(ph) * 86400
                step = np.where(h * last < 0, step * 0.5, np.minimum(step * 1.15, 8.0))
                last = h
                t = np.clip(t + np.where(free, np.sign(h) * np.minimum(step, np.abs(h) * 30), 0), 90, 420)
            print(f"{name:<10}" + " ".join(f"{t[k]:6.0f}" for k in range(int(free.sum()))) + f"   {np.abs(h[free]).max():.2f}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--equilibrium", action="store_true", help="one-column equilibrium above sigma 0.2, vapour held")
    ap.add_argument("--states", nargs="*", default=list(STATES))
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = (ROOT / "crates/toyclim-core/src/physics/radiation/star_bands_table.rs").read_text()
    body = src[src.index("pub const TERMS"):src.index("pub const WEIGHTS")]
    terms = [[float(x) for x in l.strip().strip("[],").split(",")] for l in body.splitlines()[1:] if l.strip().startswith("[")]
    nodry = "sw_terms = " + json.dumps([[*x[:3], 0.0] for x in terms]) + "\n"
    wtxt = src[src.index("pub const WEIGHTS"):]
    wtxt = wtxt[wtxt.index("= [") + 2:wtxt.rindex("]") + 1]
    nodry += "sw_term_weights = " + json.dumps(eval(wtxt)) + "\n"
    noco2 = "lw_rest_strong = [7.83502, 30.9345, 19261.6, 0.0]\nlw_window = [0.0, 346.427, 2046.88, 0.0]\n"
    if a.equilibrium:
        return equilibrium(a, nodry, noco2)
    res = {}
    for n in a.states:
        cols, w, g, cp = columns(n)
        _, _, teff, spec, _, co2, _ = STATES[n]
        dp = np.diff([c["p_half"] for c in cols], axis=1)
        h = lambda net: (w[:, None] * (-np.diff(np.array(net), axis=1)) * g / cp / dp * 86400).sum(0)
        r = {"t": (w[:, None] * [c["t"] for c in cols]).sum(0), "q": (w[:, None] * [c["q"] for c in cols]).sum(0)}
        sw, lw, olr = model(a.bin, cols)
        r["sw now"], r["lw now"], r["olr now"] = h(sw), h(lw), np.dot(w, olr)
        sw, lw, _ = model(a.bin, cols, cloud=True)
        r["sw cloud"], r["lw cloud"] = h(sw), h(lw)
        r["sw nodry"] = h(model(a.bin, cols, nodry)[0])
        x = model(a.bin, cols, noco2)
        r["lw noco2t"], r["olr noco2t"] = h(x[1]), np.dot(w, x[2])
        if co2 == 0:
            # the parabola L + 0.223756 L^2 at 1e-9 ppm, reached on the fitted side
            y = np.log(1e-9 / 360)
            v = y + 0.223756 * y * y
            L = (-1 + np.sqrt(1 + 4 * 0.223756 * v)) / (2 * 0.223756)
            x = model(a.bin, cols, co2_ppm=float(360 * np.exp(L)))
            r["lw old"], r["olr old"] = h(x[1]), np.dot(w, x[2])
        r["sw bb"] = h(model(a.bin, cols, spectrum=None)[0])
        r["sw two_term"] = h(model(a.bin, cols, 'sw_form = "two_term"\ncloud_nir_bands = "combined"\n', spectrum=None)[0])
        x = [rrtmg(c, shares_of(spec, teff), co2) for c in cols]
        r["sw rrtmg"], r["lw rrtmg"], r["olr rrtmg"] = h([y[0] for y in x]), h([y[1] for y in x]), np.dot(w, [y[2] for y in x])
        res[n] = {k: np.asarray(v).tolist() for k, v in r.items()}
        half = np.array(cols[0]["p_half"])
        print(f"\n{n}: global means, K/day; OLR", {k[4:]: round(float(v), 1) for k, v in r.items() if k.startswith("olr")})
        ks = [k for k in r if not k.startswith("olr")]
        print("sigma    T   q_mgkg " + " ".join(f"{k:>11}" for k in ks[2:]))
        for k in range(26):
            print(f"{0.5 * (half[k] + half[k + 1]) / half[-1]:.3f} {r['t'][k]:5.0f} {1e6 * r['q'][k]:8.1f} " + " ".join(f"{r[x][k]:11.2f}" for x in ks[2:]))
    (out / "heating.json").write_text(json.dumps(res))


if __name__ == "__main__":
    main()
