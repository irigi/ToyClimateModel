#!/usr/bin/env python3
"""Sunlight heating by ozone, offline against RRTMG: is the place wrong, or the strength? (docs/plans/longwave-ozone.md, section 3). No fit, no verdict.

    PY tools/ozone_sunlight.py saved RUN COLUMNS.npz    2048 columns of question 25 (tools/heating_rates.py) with RRTMG's saved heating
    PY tools/ozone_sunlight.py year RUN N               the high air of a run with the 54-term longwave: what does ozone change there? (N dates; slow)
    PY tools/ozone_sunlight.py stars CROSS_SECTIONS     band strengths under a blackbody of 5772 and 3000 K

PY = .rrtmg/bin/python of the main folder. Clear sky; the direct beam and light sent back by the ground only.
CROSS_SECTIONS: Serdyuchenko et al. 2014, doi:10.5194/amt-7-625-2014, file serdyuchenkogorshelev5digits.dat (IUP Bremen, molspec); not in git."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

# Chou & Suarez 1999, NASA/TM-1999-104606 vol. 15, Table 3 (p. 9), bands 1-8: share of the sunlight, strength [1/(cm-atm)]; limits [nm]: Table 1 (p. 2)
CS = np.array([[0.00057, 30.47], [0.00367, 187.24], [0.00083, 301.92], [0.00417, 42.83], [0.00600, 7.09], [0.00556, 1.25], [0.05913, 0.0345], [0.39081, 0.0572]])
LIMITS = [[(175, 225)], [(225, 245), (260, 280)], [(245, 260)], [(280, 295)], [(295, 310)], [(310, 320)], [(320, 400)], [(400, 700)]]
TAU, P0 = 0.02425, 6429.6  # today's scheme: optical depth of the column, middle of its one layer [Pa]
VISIBLE = 0.525  # share of the light the one strength acts on: chosen so that "one strength, one layer" repeats the column heating saved from the model (9.71 W/m2)
LOSCHMIDT, RAYLEIGH_ALBEDO, SLANT = 2.6868e19, 0.15, 1.66  # molecules per cm3 at 0 C and 1 atm; light sent back by the clear air (guess); slant of diffuse light


def heat(bands, u, c, g, cp):
    """Heating [K/day] by layer for the ozone u (per layer; in the units of the strengths)."""
    if c["s0"] <= 0:
        return np.zeros(len(u))
    back = 1 - (1 - RAYLEIGH_ALBEDO) * (1 - c["albedo"][0])
    q, cu = np.zeros(len(u)), np.concatenate([[0], np.cumsum(u)])
    for share, k in bands:
        down = np.exp(-k * cu / c["mu0"])
        up = back * down[-1] * np.exp(-SLANT * k * (cu[-1] - cu))
        q += share * (down[:-1] - down[1:] + up[1:] - up[:-1])
    return q * c["s0"] * g / cp / np.diff(c["ph"]) * 86400


def real(c, g):
    """Ozone by layer [cm-atm] from the climatology of RRTMG's comparison (radiation_attrib.ozone_profile)."""
    from radiation_attrib import ozone_profile
    x = ozone_profile(c["lat"], 0.5 * (c["ph"][1:] + c["ph"][:-1]) / 100)
    return x * np.diff(c["ph"]) / g * 6.02214e23 / 28.965e-3 / 1e4 / LOSCHMIDT


def one_layer(c, total):
    """The same amount in the one layer of today's scheme."""
    p = 0.5 * (c["ph"][1:] + c["ph"][:-1])
    x = np.exp(-0.5 * np.log(p / P0) ** 2) * np.diff(c["ph"]) / p
    return total * x / x.sum()


def table(rows, mean, p, high, width=38, form="%8.3f"):
    keep = [k for k in range(len(p)) if p[k] < high]
    print("%-*s" % (width, "p hPa") + "".join("%8.1f" % p[k] for k in keep))
    for n, x in rows.items():
        print("%-*s" % (width, n) + "".join((form if n[0] != "T" else "%8.1f") % mean(x)[k] for k in keep))


def saved(run, columns):
    import heating_rates as hr, radiation_attrib as ra
    run, z = ra.Run(run), np.load(columns)
    g, cp = (float(run.meta["planet"][k]) for k in ("gravity", "cp"))
    cols, lat, w = hr.build_columns(run, 8, 8)
    p = np.array([0.5 * (c["ph"][1:] + c["ph"][:-1]) for c in cols])
    assert np.allclose(p, z["p"]) and np.allclose(lat, z["lat"]), "not the saved columns"
    w, one = w / w.sum(), [[VISIBLE, TAU]]
    U = [real(c, g) for c in cols]
    rows = {"one strength, one layer (as today)": [heat(one, one_layer(c, 1.0), c, g, cp) for c in cols],
            "one strength, real place": [heat(one, u / u.sum(), c, g, cp) for c, u in zip(cols, U)],
            "8 bands, one layer": [heat(CS, one_layer(c, u.sum()), c, g, cp) for c, u in zip(cols, U)],
            "8 bands, real place": [heat(CS, u, c, g, cp) for c, u in zip(cols, U)],
            "today, saved": z["S_sw"] - z["S_sw0"], "RRTMG, saved": z["R_sw"] - z["R_sw_noO3"], "RRTMG longwave by ozone": z["R_lw"] - z["R_lw_noO3"]}
    rows = {n: np.array(x) for n, x in rows.items()}
    print("ozone column, mean [DU]", 1000 * (np.array([u.sum() for u in U]) * w).sum())
    pm, dp = (p * w[:, None]).sum(0) / 100, np.array([np.diff(c["ph"]) for c in cols])
    table(rows, lambda x: (x * w[:, None]).sum(0), pm, 110, form="%8.2f")
    print("column [W/m2]:", ", ".join("%s %.2f" % (n, ((x * dp * cp / g / 86400).sum(1) * w).sum()) for n, x in rows.items()))
    for name, lo, hi in (("20S-20N", -20, 20), ("65-90N", 65, 90), ("90-65S", -90, -65)):
        s = (lat >= lo) & (lat <= hi)
        print(name)
        table({n: rows[n][s] for n in ("8 bands, real place", "RRTMG, saved", "today, saved")}, lambda x: (x * w[s, None]).sum(0) / w[s].sum(), pm, 110, form="%8.2f")


def year(run, dates):
    import heating_rates as hr, radiation_attrib as ra
    from lw_fewband import cooling
    from lw_vapour_full import Full
    run = ra.Run(run)
    g, cp = (float(run.meta["planet"][k]) for k in ("gravity", "cp"))
    run.steps = [s for s in run.steps if s * run.dt >= run.steps[-1] * run.dt - 365 * 86400]
    last = run.steps[-1] * run.dt  # N dates evenly spaced, the first of them not repeated a year later
    run.steps = [min(run.steps, key=lambda s: abs(s * run.dt - last + 365 * 86400 * i / dates)) for i in range(dates)][::-1]
    print("days", [round(s * run.dt / 86400) for s in run.steps])
    cols, _, w = hr.build_columns(run, dates, 16)
    w = w / w.sum()
    print(len(cols), "columns", flush=True)
    A = {k: np.array([c[k] for c in cols]) for k in ("ph", "t", "q", "ts")}
    G, p = np.full(len(cols), g), 0.5 * (A["ph"][:, 1:] + A["ph"][:, :-1])
    form = lambda t: -cooling(Full(A["ph"], t, A["q"], A["ts"], G, "lw_strengths_full54.json").fluxes(None, 4e-4, ch4=1.65e-6, n2o=0.306e-6), A["ph"], G)
    # CH4 and N2O of the form: the amounts climlab gives RRTMG by default, 1.65 and 0.306 ppm
    r = [hr.rrtmg(c) for c in cols]
    R = {k: np.array([x[k] for x in r]) for k in r[0]}
    f, f1 = form(A["t"]), form(A["t"] + np.where(p < 1e4, 1.0, 0.0))
    new = np.array([heat(CS, real(c, 9.80616), c, g, cp) for c in cols])
    old = np.array([heat([[VISIBLE, TAU]], one_layer(c, 1.0), c, g, cp) for c in cols])
    lw3, damp = R["R_lw"] - R["R_lw_noO3"], R["R_lw"] + R["R_sw"] - R["R_lw_t1"] - R["R_sw_t1"]
    mean = lambda x: (x * w[:, None]).sum(0)
    table({"T [K]": A["t"], "RRTMG total": R["R_lw"] + R["R_sw"], "  longwave, no ozone": R["R_lw_noO3"], "  longwave by ozone": lw3,
           "  sunlight by ozone": R["R_sw"] - R["R_sw_noO3"], "  sunlight, other gases": R["R_sw_noO3"], "form longwave, no ozone": f,
           "form less RRTMG, no ozone": f - R["R_lw_noO3"], "ozone sunlight today": old, "ozone sunlight 8 bands": new,
           "damping, form [1/day]": f - f1, "damping, RRTMG": damp, "change, sunlight only": new - old, "change, with lw ozone": new - old + lw3}, mean, mean(p) / 100, 210, 28)
    print("change with longwave ozone over damping, each layer by itself [K]:", np.round(mean(new - old + lw3) / mean(damp), 1)[mean(p) < 1e4])


def stars(file):
    d = [s.split() for s in open(file, errors="replace")]
    a = np.array([[float(x) for x in r] for r in d if len(r) == 12 and r[0][0].isdigit()])
    lam, sigma = a[:, 0], np.maximum(a[:, 7], 0) * LOSCHMIDT  # column 8 of the file: 233 K
    black = lambda x, t: x**-5.0 / np.expm1(1.4387769e7 / (x * t))
    print("band, share and strength of the table | share under 5772, 3000 K | mean strength at 233 K under 5772, 3000 K; the same at the path of depth one")
    for n, (share, k) in enumerate(CS):
        m, got = np.zeros(lam.size, bool), []
        for lo, hi in LIMITS[n]:
            m |= (lam >= lo) & (lam < hi)
        for t in (5772, 3000):
            x = [np.linspace(lo, hi, 2000) for lo, hi in LIMITS[n]]
            part = sum(np.trapezoid(black(y, t), y) for y in x) / (np.pi**4 / 15 * (t / 1.4387769e7) ** 4)
            w = black(lam[m], t)
            w /= w.sum()
            mean = eff = (w * sigma[m]).sum()
            for _ in range(60):
                eff = -np.log((w * np.exp(-sigma[m] / eff)).sum()) * eff
            got.append((part, mean, eff))
        (s1, m1, e1), (s2, m2, e2) = got
        print(n + 1, share, k, "| %.5f %.2e | %.4g %.4g ; %.4g %.4g" % (s1, s2, m1, m2, e1, e2))


if __name__ == "__main__":
    what, a = sys.argv[1], sys.argv[2:]
    {"saved": lambda: saved(*a), "year": lambda: year(a[0], int(a[1])), "stars": lambda: stars(*a)}[what]()
