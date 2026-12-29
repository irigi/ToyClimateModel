#!/usr/bin/env python3
"""The published RRTMGP longwave table read as it stands, for offline comparison (stage A of docs/plans/longwave-table-design.md).

    PY -B tools/rrtmgp_table.py selftest --data DIR          made-up air; and the table's own published example fluxes, if DIR/rfmip is there
    PY -B tools/rrtmgp_table.py read     --data DIR --forms DIR --low DIR --out DIR     # once; stops if the files are there

Table: RRTMGP data v1.9.3 (github.com/earth-system-radiation/rrtmgp-data, BSD 3-clause; Pincus, Mlawer, Delamere 2019, doi:10.1029/2019MS001621).
It is downloaded, checked by sha256 and only read; no table, whole or shrunk, is written. Own reader, by the formulas of the paper and of rte-rrtmgp
(BSD 3-clause, commit dc7f0d9, mo_gas_optics_rrtmgp_kernels.F90): linear in ln p, T and eta = v1 / (v1 + r v2), r the ratio of the reference amounts.
Nothing is fitted, shrunk or chosen. --forms: checkout of branch longwave-ozone with the judging tools, read only. The unseen columns have no path here.

Outside the table (its own program refuses: T 160 to 355 K, p up to 1096.6 hPa) two ways: `held` = absorption of the edge, emission of the true
temperature (main reading); `straight` = the table's straight lines carried on, as its kernels do with the check switched off, negative values set to 0."""
import argparse, contextlib, hashlib, io, json, os, pathlib, sys
import numpy as np
SB, NA = 5.670374419e-8, 6.02214076e23
SHA = {"rrtmgp-gas-lw-g128.nc": "70ad65d116531122660318e5da2a2af9db74b425916202860e9527ef2375b8f6",
       "rrtmgp-gas-lw-g256.nc": "4048360199d1917ed8f2ccaae2ec097d0f990da3bbad9830337b739b4fa01be7"}
MU = {"one": (np.array([1 / 1.66]), np.array([0.5]))}
_x, _g = np.polynomial.legendre.leggauss(4)
MU["four"] = (0.5 * (_x + 1), 0.25 * _g * (_x + 1))


def planck_band(lo, hi, t):
    """pi B between two wavenumbers [W m-2]."""
    nu = np.linspace(lo, hi, 400)
    x = 1.438776877 * nu / np.asarray(t, float)[..., None]
    return np.trapezoid(3.741771852e-8 * nu**3 / np.expm1(x), nu, axis=-1)


class Table:
    def __init__(self, path):
        import netCDF4
        path = pathlib.Path(path)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA[path.name], "not the named file"
        d = netCDF4.Dataset(path)
        a = lambda n: np.ma.filled(d[n][:], np.nan)
        s = lambda n: [b"".join(np.ma.filled(x, b" ")).decode().strip() for x in d[n][:]]
        self.gas = ["dry"] + s("gas_names")
        self.T, self.lnp, self.ptrop = a("temp_ref").astype(float), np.log(a("press_ref").astype(float)), float(a("press_ref_trop"))
        self.k, self.f, self.vref = a("kmajor").astype(float), a("plank_fraction").astype(float), a("vmr_ref").astype(float)
        self.gpt, self.nu = a("bnd_limits_gpt").astype(int), a("bnd_limits_wavenumber").astype(float)
        self.key = np.where((a("key_species") == 0).all(-1, keepdims=True), 2, a("key_species")).astype(int)  # (band, lower/upper, pair)
        self.plk = a("totplnk").astype(float) * np.pi
        self.minor = []
        for u, w in enumerate(("lower", "upper")):
            self.minor.append([dict(gas=self.gas.index(g.split("_")[0]), g0=l[0] - 1, g1=l[1], dens=bool(x), by=self.gas.index(b) if b else 0, rest=bool(c), k=a("kminor_" + w)[:, :, i - 1:i + l[1] - l[0]].astype(float))
                               for g, l, x, b, c, i in zip(s("minor_gases_" + w), a("minor_limits_gpt_" + w).astype(int), a("minor_scales_with_density_" + w), s("scaling_gas_" + w), a("scale_by_complement_" + w), a("kminor_start_" + w).astype(int))])


def optics(b, ph, p, t, v, dry, way):
    """Optical depth and share of the band's emission (cells, terms); p, t, dry (molecules cm-2) flat; v: gas index -> amount per dry air."""
    n, G, nT = p.size, b.k.shape[-1], len(b.T)
    dT, dp = b.T[1] - b.T[0], b.lnp[1] - b.lnp[0]
    x, y = (t - b.T[0]) / dT, (np.log(p) - b.lnp[0]) / dp
    if way == "held":
        x, y = np.clip(x, 0, nT - 1), np.clip(y, 0, len(b.lnp) - 1)
    jt, jp = np.clip(x.astype(int), 0, nT - 2), np.clip(np.floor(y).astype(int), 0, len(b.lnp) - 2)
    ft, fp, up = x - jt, y - jp, (p <= b.ptrop).astype(int)
    amount = lambda i: np.broadcast_to(v.get(i, 0.0) if i else 1.0, (n,)) * dry
    tau, share, neg, eta = np.zeros((n, G)), np.zeros((n, G)), 0, {}
    for u in (0, 1):
        c = np.nonzero(up == u)[0]
        if not c.size:
            continue
        for band, (g0, g1) in enumerate(b.gpt):
            pair = tuple(b.key[band, u])
            if (u, pair) not in eta:
                A, B, e = amount(pair[0])[c], amount(pair[1])[c], []
                for m in (0, 1):
                    r = b.vref[jt[c] + m, pair[0], u] / b.vref[jt[c] + m, pair[1], u]
                    mix = A + r * B
                    z = 8 * np.where(mix > 0, A / np.where(mix > 0, mix, 1), 0.5)
                    j = np.minimum(z.astype(int), 7)
                    e.append((mix, j, z - j))
                eta[u, pair] = e
            s = slice(g0 - 1, g1)
            for m, (mix, j, fe) in enumerate(eta[u, pair]):
                wt = ft[c] if m else 1 - ft[c]
                for a in (0, 1):
                    for q in (0, 1):
                        w = (wt * (fp[c] if q else 1 - fp[c]) * (fe if a else 1 - fe))[:, None]
                        at = (jt[c] + m, jp[c] + q + u, j + a)
                        tau[c, s] += w * mix[:, None] * b.k[at][:, s]
                        share[c, s] += w * b.f[at][:, s]
        for o in b.minor[u]:
            x = amount(o["gas"])[c].copy()
            if not x.any():
                continue
            if o["dens"]:
                x *= 0.01 * p[c] / t[c]
                if o["by"]:
                    part = amount(o["by"])[c] / dry[c] / (1 + amount(1)[c] / dry[c])
                    x *= 1 - part if o["rest"] else part
            band = int(np.nonzero((b.gpt[:, 0] <= o["g0"] + 1) & (b.gpt[:, 1] > o["g0"]))[0][0])
            for m, (_, j, fe) in enumerate(eta[u, tuple(b.key[band, u])]):
                wt = ft[c] if m else 1 - ft[c]
                for a in (0, 1):
                    tau[c, o["g0"]:o["g1"]] += (x * wt * (fe if a else 1 - fe))[:, None] * o["k"][jt[c] + m, j + a]
    neg = int((tau < 0).sum())
    return np.maximum(tau, 0), np.maximum(share, 0), neg


def emission(b, t, way):
    """Band emission (.., bands)."""
    if way == "held":
        return np.stack([planck_band(lo, hi, t) for lo, hi in b.nu], -1)
    x = np.asarray(t, float) - 160.0
    j = np.clip(x.astype(int), 0, b.plk.shape[1] - 2)
    y = b.plk[:, j] + (x - j) * (b.plk[:, j + 1] - b.plk[:, j])
    return np.maximum(np.moveaxis(y, 0, -1), 0)


def solve(tau, B, bs, rays, lev=None):
    """Up and down (columns, 2, L + 1). B (columns, L, terms). One temperature per layer; with lev (columns, L + 1, terms) linear inside."""
    n, L, _ = tau.shape
    out = np.zeros((n, 2, L + 1))
    for mu, w in zip(*MU[rays]) if isinstance(rays, str) else [rays]:
        y = tau / mu
        tr = np.exp(-y)
        f = None if lev is None else np.where(y > 1e-4, (1 - tr) / np.maximum(y, 1e-9) - tr, y * (0.5 - y / 3))
        i = np.zeros_like(bs)
        for l in range(L):
            e = B[:, l] * (1 - tr[:, l]) if lev is None else (1 - tr[:, l]) * lev[:, l + 1] + 2 * f[:, l] * (B[:, l] - lev[:, l + 1])
            i = i * tr[:, l] + e
            out[:, 1, l + 1] += 2 * w * i.sum(1)
        i = bs.copy()
        out[:, 0, L] += 2 * w * i.sum(1)
        for l in range(L - 1, -1, -1):
            e = B[:, l] * (1 - tr[:, l]) if lev is None else (1 - tr[:, l]) * lev[:, l] + 2 * f[:, l] * (B[:, l] - lev[:, l])
            i = i * tr[:, l] + e
            out[:, 0, l] += 2 * w * i.sum(1)
    return out


class Published:
    """The interface of the judging tools' forms. Dry air: nitrogen (as the line-by-line reference takes it), CO2 and what is asked for."""
    needs = ()

    def __init__(self, table, way="held", rays="one", ozone=None, air=28.965e-3):
        self.b, self.way, self.rays, self.ozone, self.air = table, way, rays, ozone, air
        self.name = f"RRTMGP {table.k.shape[-1]} terms, {way}, {rays}"

    def fluxes(self, z, co2, h2o=1.0, n2=1.0, o3=None, ch4=0.0, n2o=0.0):
        ph, t, q, ts = (np.asarray(z[k], float) for k in ("ph", "t", "q", "ts"))
        return np.concatenate([self._some(ph[s], t[s], q[s] * h2o, ts[s], np.broadcast_to(np.asarray(z["g"], float), ts.shape)[s], co2, n2, None if o3 is None or o3 is False else self.ozone(o3, ph)[s], ch4, n2o)
                               for s in (slice(a, a + 128) for a in range(0, len(ts), 128))])

    def _some(self, ph, t, q, ts, g, co2, n2, o3, ch4, n2o):
        b, (n, L) = self.b, t.shape
        p = 0.5 * (ph[:, 1:] + ph[:, :-1])
        dry = np.diff(ph, axis=1) / g[:, None] * (1 - q) / ((1 - co2) * self.air + co2 * 44.0095e-3) * NA / 1e4
        name = {x: i for i, x in enumerate(b.gas)}
        v = {name["h2o"]: (q / (1 - q) * self.air / 18.015e-3).ravel(), name["co2"]: co2, name["n2"]: n2 * (1 - co2), name["ch4"]: ch4, name["n2o"]: n2o}
        if o3 is not None:
            v[name["o3"]] = o3.ravel()
        tau, share, _ = optics(b, None, p.ravel(), t.ravel(), v, dry.ravel(), self.way)
        tau, share = tau.reshape(n, L, -1), share.reshape(n, L, -1)
        of = np.repeat(np.arange(len(b.gpt)), b.gpt[:, 1] - b.gpt[:, 0] + 1)
        B, bs = emission(b, t, self.way)[..., of] * share, emission(b, ts, self.way)[..., of] * share[:, -1]
        out = solve(tau, B, bs, self.rays)
        out[:, 0] += (SB * ts**4 - bs.sum(1))[:, None]  # what lies outside the bands goes straight out, as in the other forms
        return out


def beyond(b, ph, t, ts):
    """Where the published program would refuse: text."""
    p, dp = 0.5 * (ph[:, 1:] + ph[:, :-1]), np.diff(ph, axis=1)
    cold, hot, thick = t < b.T[0], t > b.T[-1], p > np.exp(b.lnp[0])
    s = lambda m: ((m * dp).sum(1) / dp.sum(1))
    return "%d of %d columns outside: layers colder than 160 K %d (coldest %.1f, at most %.1f %% of a column's air), hotter than 355 K %d (hottest %.1f), thicker than 1096.6 hPa %d (at most %.0f %%); ground above 355 K %d" % (
        ((cold | hot | thick).any(1) | (ts > 355) | (ts < 160)).sum(), len(ts), cold.sum(), t.min(), 100 * s(cold).max(), hot.sum(), t.max(), thick.sum(), 100 * s(thick).max(), (ts > 355).sum())


# --------------------------------------------------------------------------------------------------------------------------------------
def rfmip(b, d):
    """The table's own example: 100 profiles, present day, against its published fluxes. The formulas of its solver, one ray (secant 1.6402), linear source."""
    import netCDF4
    z = netCDF4.Dataset(d / "atmos.nc")
    v = lambda n: np.ma.filled(z[n][:], np.nan).astype(float)
    names = dict(h2o="water_vapor", o3="ozone", co2="carbon_dioxide_GM", ch4="methane_GM", n2o="nitrous_oxide_GM", co="carbon_monoxide_GM", o2="oxygen_GM", n2="nitrogen_GM", ccl4="carbon_tetrachloride_GM", cfc11="cfc11_GM", cfc12="cfc12_GM",
                 cfc22="hcfc22_GM", hfc143a="hfc143a_GM", hfc125="hfc125_GM", hfc23="hfc23_GM", hfc32="hfc32_GM", hfc134a="hfc134a_GM", cf4="cf4_GM")
    p, pl, t, tl, ts = v("pres_layer"), v("pres_level").copy(), v("temp_layer")[0], v("temp_level")[0], v("surface_temperature")[0]
    assert p[0, 0] < p[0, -1]
    pl[:, 0] = np.exp(b.lnp[-1])
    n, L = p.shape
    amount = {}
    for g, x in names.items():
        y, unit = v(x), float(z[x].units)
        amount[b.gas.index(g)] = (y[0] if y.ndim == 3 else np.full((n, L), y[0])).ravel() * unit
    h = amount[1].reshape(n, L)
    # molecules of dry air: get_col_dry of the published program with one gravity per latitude (Helmert)
    grav = 9.80665 - 0.02586 * np.cos(2 * np.pi * v("lat") / 180)
    dry = np.diff(pl, axis=1) / grav[:, None] / (0.028964 + 0.018016 * h) * NA / 1e4
    tau, share, neg = optics(b, None, p.ravel(), t.ravel(), amount, dry.ravel(), "straight")
    tau, share = tau.reshape(n, L, -1), share.reshape(n, L, -1)
    of = np.repeat(np.arange(16), b.gpt[:, 1] - b.gpt[:, 0] + 1)
    E = lambda x: emission(b, x, "straight")[..., of]
    mid = np.concatenate([share[:, :1], np.sqrt(share[:, 1:] * share[:, :-1]), share[:, -1:]], 1)
    eps = v("surface_emissivity")
    out = solve(tau, E(t) * share, np.zeros((n, tau.shape[2])), (0.6096748751, 0.5), E(tl) * mid)
    down = out[:, 1]
    # the ground: emissivity below 1, the rest reflected; upward by one more pass with that source, ray by ray
    y = np.exp(-tau / 0.6096748751)
    i = np.zeros((n, tau.shape[2]))
    lev, B, f = E(tl) * mid, E(t) * share, np.where(tau / 0.6096748751 > 1e-4, (1 - y) / np.maximum(tau / 0.6096748751, 1e-9) - y, tau / 0.6096748751 * (0.5 - tau / 0.6096748751 / 3))
    for l in range(L):
        i = i * y[:, l] + (1 - y[:, l]) * lev[:, l + 1] + 2 * f[:, l] * (B[:, l] - lev[:, l + 1])
    i = eps[:, None] * E(ts) * share[:, -1] + (1 - eps)[:, None] * i
    up = np.zeros((n, L + 1))
    up[:, L] = i.sum(1)
    for l in range(L - 1, -1, -1):
        i = i * y[:, l] + (1 - y[:, l]) * lev[:, l] + 2 * f[:, l] * (B[:, l] - lev[:, l])
        up[:, l] = i.sum(1)
    ru, rd = (np.ma.filled(netCDF4.Dataset(d / f"{x}.nc")[x][0], np.nan) for x in ("rlu", "rld"))
    m = (t.min(1) >= 160) & (t.max(1) <= 355)
    print("published example, %d profiles inside the table: largest difference up %.3f, down %.3f W/m2; at the top %.3f, at the ground %.3f; negative depths %d" % (m.sum(), *(np.nanmax(np.abs(x[m])) for x in (up - ru, down - rd, (up - ru)[:, 0], (down - rd)[:, -1])), neg))
    return max(np.nanmax(np.abs((up - ru)[m])), np.nanmax(np.abs((down - rd)[m])))


def selftest(data):
    for name in SHA:
        b = Table(data / name)
        assert np.allclose(b.plk.sum(0)[[0, 130]], [planck_band(10, 3250, 160.0), planck_band(10, 3250, 290.0)], rtol=2e-3), "Planck"
        assert abs(sum(b.f[5, 30, 3, g0 - 1:g1].sum() for g0, g1 in b.gpt) - 16) < 1e-3
        ph = np.geomspace(100, 1e5, 27)[None] * np.ones((3, 1))
        p = 0.5 * (ph[:, 1:] + ph[:, :-1])
        t = np.maximum(290 * (p / 1e5) ** 0.19, 200)
        z = dict(ph=ph, t=t, q=np.array([0, 1e-3, 8e-3])[:, None] * (p / 1e5) ** 3, ts=np.full(3, 292.0), g=np.full(3, 9.81))
        a, c = (Published(b, w).fluxes(z, 4e-4) for w in ("held", "straight"))
        assert np.abs(a - c).max() < 0.1, np.abs(a - c).max()  # inside the table both ways are one but for the tabulated emission
        x = Published(b).fluxes(z, 0.0, h2o=0.0, n2=0.0)
        print(name, "no absorber at all: outgoing less that of the ground %+.2f, down %.2f W/m2 (the table keeps a rest of absorption in air without vapour)" % (x[0, 0, 0] - SB * 292.0**4, x[0, 1, -1]))
        assert np.abs(x[:, 1]).max() < 3
        o = [Published(b).fluxes(z, c)[:, 0, 0] for c in (0.0, 1e-12, 1e-7, 1e-5, 1e-4, 4e-4)]
        assert np.all(np.diff(o, axis=0) < 1e-3) and np.abs(o[1] - o[0]).max() < 0.01, "outgoing falls with CO2, and joins zero"
        print(name, "made-up air: outgoing at 0 | 400 ppm", np.round(o[0], 1), np.round(o[-1], 1), "down", np.round(a[:, 1, -1], 1))
        if (data / "rfmip").exists():
            rfmip(b, data / "rfmip")


# --------------------------------------------------------------------------------------------------------------------------------------
def low_co2(forms, folder, say):
    """Rows of docs/plans/longwave-low-co2.md (branch lw-low-co2), the seven amounts, as lw_low_co2_few_band.py counts them."""
    d = json.loads((folder / "reference.json").read_text())
    lim, groups, amounts = json.loads((folder / "limits.json").read_text()), d["columns"], (0, 10, 50, 100, 180, 280, 348)
    bands = (("<0.05", 0, .05), ("0.05-0.2", .05, .2), ("0.2-0.5", .2, .5), (">0.5", .5, 1.0))
    heat = lambda net, c: -np.diff(net) * c["gravity"] / 1039.68 / np.diff(c["p_half"]) * 86400
    lbl, table = {("i4", 0): 10.6, ("i6", 0): 7.5, ("i4", 348): 17.6, ("i6", 348): 12.8}, {}
    for name, f in forms.items():
        say(f"\n===== {name}: rms/largest error against RRTMG; * above the limit")
        got, over = {}, {c: [] for c in amounts}
        for n, cols in groups.items():
            z = {a: np.array([c[k] for c in cols], float) for a, k in (("ph", "p_half"), ("t", "t"), ("q", "q"), ("ts", "ts"), ("g", "gravity"))}
            lines = {}
            for c in amounts:
                F, R = f.fluxes(z, c * 1e-6), d["rrtmg"][n][str(c)]
                net = F[:, 1] - F[:, 0]
                dh = np.array([heat(a - np.array(r[0]), x) for a, r, x in zip(net, R, cols)])
                s = 0.5 * (z["ph"][:, 1:] + z["ph"][:, :-1]) / z["ph"][:, -1:]
                e = {"OLR": F[:, 0, 0] - [r[1] for r in R], "down": F[:, 1, -1] - [r[2] for r in R]} | {"heat " + a: dh[(s >= x) & (s < y)] for a, x, y in bands}
                for r, x in e.items():
                    v = float(np.sqrt(np.mean(x**2))), float(np.abs(x).max())
                    bad = any(a > l + 1e-9 for a, l in zip(v, lim[n][r]))
                    lines.setdefault(r, []).append("%5.2f/%5.2f%s" % (*v, "*" if bad else " "))
                    if bad:
                        over[c].append((n, r))
                got[n, c] = F, -np.mean([heat(a, x)[5] for a, x in zip(net, cols)]), -np.mean([heat(np.array(r[0]), x)[5] for r, x in zip(R, cols)])
            say(f"{n} ({len(cols)})   {beyond(f.b, z['ph'], z['t'], z['ts'])}\n" + "\n".join("   %-14s limit %5.2f/%5.2f   " % (r, *lim[n][r]) + " ".join(x) for r, x in lines.items()))
        for (n, c), l in lbl.items():
            say(f"{n} sigma 0.053, {c} ppm: cooling {got[n, c][1]:.2f}, RRTMG {got[n, c][2]:.2f}, line by line {l} K/day")
        table[name] = [len(over[c]) for c in amounts]
    say("\nROWS ABOVE THE LIMIT, of 42            " + " ".join("%4d" % c for c in amounts))
    for n, x in ({"today": (36, 28, 22, 19, 19, 16, 0), "54 terms": (13, 13, 15, 14, 15, 16, 17)} | table).items():
        say("%-40s" % n + " ".join("%4d" % y for y in x))


def read(a):
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(pathlib.Path(a.forms) / "tools"))
    import lw_b_form
    import lw_entry as en
    import lw_fewband as fb
    import lw_judge as j
    import lw_practice as lp
    import lw_redraw as rd
    T = {n: Table(pathlib.Path(a.data) / f"rrtmgp-gas-lw-g{n}.nc") for n in (128, 256)}

    class P(Published):
        def fluxes(self, *x, **k):
            self.air = fb.MA  # row E5's reference counts the molecules of a nitrogen air
            return super().fluxes(*x, **k)
    make = lambda n, way, rays: P(T[n], way, rays, lw_b_form.of_case)
    main = make(128, "held", "one")
    forms = {f.name: f for f in (main, make(128, "held", "four"), make(128, "straight", "one"), make(256, "held", "one"), make(256, "held", "four"))}

    def block(file, f):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            try:
                f()
            except Exception:
                import traceback
                print("BROKE OFF, a fault of the tool")
                traceback.print_exc(file=sys.stdout)
        (out / file).write_text(s.getvalue())
        print(file, "written", flush=True)

    def e1():
        z, R, m = lp.seen()
        for s in ("held", "earth"):
            print("outside the table,", s, "|", beyond(main.b, *(z[k][z["set"] == s] for k in ("ph", "t", "ts"))))
        for name, f in forms.items():
            r = j.run(f, j.Today(), z, R, (lp.FIX / "columns/limit.npz", lp.FIX / "ref"))
            own = [x for x in r.r if x["own"]]
            bad = [x for x in own if x["state"] in ("MISS", "missing")]
            print(f"\n===== E1, {name}: {len(own)} counting rows, beyond the limit or without a number {len(bad)}")
            for x in own if f is main else bad:
                print("  %-26s %-84s %+8.3f  limit %7.3f  %s" % (x["part"][:26], x["name"][:84], x["value"], x["limit"], x["state"]))
            if f is main:
                print("\n".join(r.lines()), file=open(out / "e1_all_rows.txt", "w"))

    def e2(f):
        S = rd.Seen(f)
        full = S.check()
        skip = {n for n, x in full.items() if x[2]}
        g, rng = rd.groups(S.z["set"], S.z["pw"]), np.random.default_rng(rd.SEED)
        broken, share, lenient = rd.count(S.rows, lambda: rd.draw(rng, g), rd.DRAWS, skip)
        print(f"E2, {f.name}: any row broken in {100 * share:.1f} % of {rd.DRAWS} draws (closed attempt: limit 15 %; 54 terms, B1 in B1_redraw.txt)")
        print("  on the set itself:", ", ".join(n for n, (v, l, _) in full.items() if n not in skip and not v <= l) or "none")
        for n, c in sorted(broken.items(), key=lambda x: -x[1])[:25]:
            print("  %-62s broken in %5.1f %% | on the set %.3f of %.3f" % (n, 100 * c / rd.DRAWS, *full[n][:2]))

    def rest():
        for f in (main, make(128, "held", "four"), make(128, "straight", "one")):
            print(f"\n===== {f.name}")
            z = np.load(en.OUT / "tilt_lw/cols.npz")
            for n, m in (("poles, 80 to 90 degrees", np.abs(z["lat"]) >= 80), ("all", np.ones(len(z["ts"]), bool))):
                print("54 degree planet,", n, "|", beyond(f.b, z["ph"][m], z["t"][m], z["ts"][m]))
            en.e4(f)
            z = np.load(en.OUT / "ben1fb/ours_run.npz")
            print("Ben 1, last state |", beyond(f.b, z["all_ph"], z["all_t"], z["all_ts"]))
            en.e5(f), en.t_cold(f)
            if f is main:
                en.o2(f)
    jobs = {"low_co2.txt": lambda: low_co2(forms, pathlib.Path(a.low), print), "e1.txt": e1, "e4_e5_t_o2.txt": rest, "e2.txt": lambda: [e2(f) for f in (main, make(256, "held", "four"))]}
    for n, f in jobs.items():
        block(n, f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["selftest", "read"])
    for x in ("data", "forms", "low", "out"):
        ap.add_argument("--" + x)
    a = ap.parse_args()
    selftest(pathlib.Path(a.data)) if a.cmd == "selftest" else read(a)
