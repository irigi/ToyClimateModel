"""How much of the clear sky's missing outgoing longwave on the 3a Earth is the formula, how much missing gases and state.
Plan, rows and words: docs/plans/clear-sky-split.md (frozen before the first number).

    .rrtmg/bin/python tools/clear_sky_split.py known  GLOBE.npz          known case: repeats a published row on old columns
    .rrtmg/bin/python tools/clear_sky_split.py cols   RUN OUT.npz        rows A to C: instantaneous columns of the run's climatology years
    .rrtmg/bin/python tools/clear_sky_split.py state  RUN OUT.npz        row D: monthly-mean columns, model against reanalysis
    .rrtmg/bin/python tools/clear_sky_split.py report COLS.npz STATE.npz LINES.npy[,LINES.npy] ENERGY.json

Line by line: tools/earth_dry_lw.py lines COLS.npz TAB HITRAN LINES.npy 8 i/n. TOYCLIM_BIN = the run's own program.
RRTMG is called in batches as in tools/earth_dry_lw.py; ozone by latitude and the reanalysis columns as in
tools/radiation_attrib.py and tools/clear_sky_reference.py."""
import json, sys
import numpy as np
import earth_dry_lw as dl
import radiation_attrib as ra
import clear_sky_reference as cs

G = 9.80616
FIT = dict(CO2=400e-6, CH4=1.65e-6, N2O=0.306e-6)   # the gases of the formula's fit
BANDS = ra.BANDS


def olr(ph, t, q, ts, gas, o3=None):
    """RRTMG clear-sky outgoing longwave; gas = volume mixing ratios, missing ones are zero."""
    from climlab.radiation.rrtm.rrtmg_lw import _rrtmg_lw, nbndlw, ngptlw
    f = lambda x: np.asfortranarray(x[:, ::-1])
    out = []
    for a in range(0, len(ts), 512):
        s = slice(a, a + 512)
        P, T, Q, TS = ph[s], t[s], q[s], ts[s]
        n, L = T.shape
        pl, pm = P / 100.0, 0.5 * (P[:, 1:] + P[:, :-1]) / 100.0
        w = (pl[:, 1:-1] - pm[:, :-1]) / (pm[:, 1:] - pm[:, :-1])
        tl = np.concatenate([T[:, :1], T[:, :-1] * (1 - w) + T[:, 1:] * w, TS[:, None]], 1)
        z, one, g3 = np.zeros((n, L)), np.ones((n, L)), np.zeros((ngptlw, n, L))
        g = lambda k: one * gas.get(k, 0.0)
        r = _rrtmg_lw.climlab_rrtmg_lw(n, L, 0, 0, 0, f(pm), f(pl), f(T), f(tl), TS, f(Q * 28.97 / 18.01528),
                                      f(z if o3 is None else o3[s]), f(g("CO2")), f(g("CH4")), f(g("N2O")), f(one * 0.21),
                                      f(g("CFC11")), f(g("CFC12")), z, f(g("CCL4")), np.ones((n, nbndlw)), 0, 0, 0, g3, g3, g3, g3, z, z,
                                      np.zeros((n, L, nbndlw)))
        out.append(r[1][:, -1])
    return np.concatenate(out)


def ozone(lat, ph):
    p = 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100
    return np.array([ra.ozone_profile(a, b) for a, b in zip(lat, p)])


def judged_steps(run):
    t0 = run.meta["config"]["climatology"]["start"]
    return [s for s in run.steps if s * run.dt > t0 + 1]


def known(path):
    z = np.load(path)
    w = z["w"] / z["w"].sum()
    k = np.random.default_rng(0).choice(len(w), 3000, False)
    c = [z[n][k] for n in ("ph", "t", "q", "ts")]
    r = olr(*c, FIT)
    print("batch call against the stored RRTMG: largest difference %.2e" % np.abs(r - z["ref"][k, 0]).max())
    u, _ = dl.ours(*c, 400.0, G)
    print("our formula against the stored one: largest difference %.2e" % np.abs(u[:, 0] - z["ours"][k, 0]).max())
    print("all stored columns, ours - RRTMG: %.2f (record without line by line: -3.43); ozone's effect, stored %.2f (record: -7.1)"
          % (((z["ours"] - z["ref"])[:, 0] * w).sum(), ((z["ref_o3"] - z["ref"])[:, 0] * w).sum()))
    k = np.arange(len(w))[::4]
    c = [z[n][k] for n in ("ph", "t", "q", "ts")]
    v = w[k] / w[k].sum()
    import calibrate_radiation as cal
    ph, tt, q = cal.moist_adiabat(290.0, 1e5, 0.75, cal.l26_half())
    x = ph[None], tt[None], q[None], np.array([290.0])
    print("290 K, 400 ppm: ours %.1f, RRTMG %.1f (record 250.0 and 255.1)" % (dl.ours(*x, 400.0, G)[0][0, 0], olr(*x, FIT)[0]))
    print("ozone by latitude (this tool), every 4th column: %.2f (the stored one has one profile for the whole globe)" % ((olr(*c, FIT, ozone(z["lat"][k], c[0])) - olr(*c, FIT)) * v).sum())


def cols(path, out):
    run = ra.Run(path)
    st = judged_steps(run)
    day = np.array([s * run.dt / 86400 % 365.25 for s in st])
    yr = np.array([int(s * run.dt / 86400 / 365.25 - 1e-6) for s in st])
    sel = sorted({st[i] for y in np.unique(yr) for m in range(12)
                  for i in [min(np.nonzero(yr == y)[0], key=lambda i: abs((day[i] - (m + .5) * 30.4375 + 182.6) % 365.25 - 182.6))]})
    mask = (np.arange(len(run.lon))[None] + 3 * np.arange(len(run.lat))[:, None]) % 4 == 0
    j, i = np.nonzero(mask)
    P = {k: [] for k in ("ph", "t", "q", "ts", "olr_cs", "land", "step")}
    for s in sel:
        ps = run.f("ps", s).astype(float)[j, i]
        P["ph"].append(ps[:, None] * run.half)
        P["t"].append(run.f("t", s).astype(float)[:, j, i].T)
        P["q"].append(np.maximum(run.f("q", s).astype(float)[:, j, i].T, 0))
        for k in ("ts", "olr_cs", "land"):
            P[k].append(run.f(k, s).astype(float)[j, i])
        P["step"].append(np.full(len(j), s))
    P = {k: np.concatenate(v) for k, v in P.items()}
    lat, w = np.tile(run.lat[j], len(sel)), np.tile(run.w[j], len(sel))
    c = P["ph"], P["t"], P["q"], P["ts"]
    o3, real = ozone(lat, P["ph"]), cs.gml_means()
    r = dict(ours=dl.ours(*c, 400.0, G)[0][:, 0], fit=olr(*c, FIT), fit_o3=olr(*c, FIT, o3), real_o3=olr(*c, real, o3),
             no_trace=olr(*c, dict(CO2=400e-6)))
    np.savez(out, lat=lat, w=w, lon=np.tile(run.lon[i], len(sel)), pw=(P["q"] * np.diff(P["ph"], axis=1)).sum(1) / G, g=G, co2=400.0,
             **P, **r)
    print(len(lat), "columns,", len(sel), "snapshots; no flux printed")


def state(path, out):
    run = ra.Run(path)
    run.steps = judged_steps(run)
    lons = list(range(0, len(run.lon), 8))
    m = cs.model_monthly(run, lons, dl.pathlib.Path(out).with_suffix(".months.npz"))
    t1, la, lo, lt1 = cs.load("ncep_air_p", "air", "air.mon.ltm.1991-2020.nc")
    q1, _, _, lq1 = cs.load("ncep_shum_p", "shum", "shum.mon.ltm.1991-2020.nc")
    t2, _, _, lt2 = cs.load("ncep2_air_p", "air", "air.mon.ltm.1991-2020.nc")
    r2, _, _, lr2 = cs.load("ncep2_rhum_p", "rhum", "rhum.mon.ltm.1991-2020.nc")
    t1, q1, t2 = cs.kelvin(t1), cs.kgkg(q1), cs.kelvin(t2)
    hi = lr2 >= 100
    C = {k: [] for k in ("ph", "ts", "lat", "w", "month", "tm", "qm", "ta", "qa", "tb", "qb")}
    for mo in range(12):
        for j in range(len(run.lat)):
            for ii, i in enumerate(lons):
                jn, i_n = cs.nearest(la, lo, run.lat[j], run.lon[i])
                ph = run.half * m["ps"][mo, 0, j, ii]
                p = 0.5 * (ph[1:] + ph[:-1]) / 100
                tm, qm = m["t"][mo, :, j, ii], np.maximum(m["q"][mo, :, j, ii], 0)
                q2 = r2[mo, :, jn, i_n] / 100 * cs.qsat(t2[mo, :, jn, i_n], lr2, True)
                qb = np.maximum(ra.to_levels(q2[hi], lr2[hi], p, qm), 0)
                qa = np.maximum(ra.to_levels(q1[mo, :, jn, i_n], lq1, p, qm), 0)
                for k, v in dict(ph=ph, ts=m["ts"][mo, 0, j, ii], lat=run.lat[j], w=run.w[j], month=mo, tm=tm, qm=qm,
                                 ta=ra.to_levels(t1[mo, :, jn, i_n], lt1, p, tm), qa=np.where(p < 300, qb, qa),
                                 tb=ra.to_levels(t2[mo, :, jn, i_n], lt2, p, tm), qb=qb).items():
                    C[k].append(v)
    C = {k: np.array(v) for k, v in C.items()}
    o3, real = ozone(C["lat"], C["ph"]), cs.gml_means()
    up = 0.5 * (C["ph"][:, 1:] + C["ph"][:, :-1]) < 3e4
    f = lambda t, q: olr(C["ph"], t, q, C["ts"], real, o3)
    r = dict(mm=f(C["tm"], C["qm"]))
    for a, t, q in (("1", C["ta"], C["qa"]), ("2", C["tb"], C["qb"])):
        r["both" + a] = f(t, q)
        r["t" + a] = f(t, C["qm"])
        r["q" + a] = f(C["tm"], q)
        r["qup" + a] = f(C["tm"], np.where(up, q, C["qm"]))
    np.savez(out, **C, **r)
    print(len(C["ts"]), "monthly columns; no flux printed")


def report(colf, statef, lines, energy):
    z, s, e = np.load(colf), np.load(statef), json.loads(open(energy).read())["global"]
    X = np.concatenate([np.load(f) for f in lines.split(",")])
    lat, w, pw = z["lat"], z["w"], z["pw"]
    steps = np.unique(z["step"])

    def mean(x):
        """area mean; error of the mean from the snapshots after the mean season (12 months, 2 years) is taken out"""
        g = np.array([np.average(x[z["step"] == k], weights=w[z["step"] == k]) for k in steps]).reshape(2, 12)
        return g.mean(), np.sqrt(((g[0] - g[1]) ** 2 / 2).sum() / 12 / 24)
    term = e["clear_olr"]
    c = X[:, 0].astype(int)
    d = X[:, 1] - z["no_trace"][c]
    ref, err, area = 0.0, 0.0, w / w.sum()
    print("line by line - RRTMG (vapour and CO2 only) by vapour path, kg m-2")
    for lo, hi in zip(dl.BINS[:-1], dl.BINS[1:]):
        k, a = (pw[c] >= lo) & (pw[c] < hi), area[(pw >= lo) & (pw < hi)].sum()
        if k.any():
            print("  %5g-%-5g area %.3f  n %2d  %+5.2f  sd %.2f" % (lo, hi, a, k.sum(), d[k].mean(), d[k].std(ddof=1)))
            ref += a * d[k].mean()
            err += a * np.abs(d[k]).mean()
    print("  globe %+.2f, mean size %.2f" % (ref, err))
    A = {}
    print("A saved - offline formula, sample: %+.3f +- %.3f, rms %.2f" % (*mean(z["olr_cs"] - z["ours"]), np.sqrt(np.average((z["olr_cs"] - z["ours"]) ** 2, weights=w))))
    print("A CERES - model, clear sky (maps, every 6 h): %+.2f; model sample %.2f +- %.2f" % (term, *mean(z["olr_cs"])))
    for n, x in (("B formula: RRTMG same gases - ours", z["fit"] - z["ours"]), ("C1 ozone", z["fit_o3"] - z["fit"]),
                 ("C2 real gas amounts, CFCs", z["real_o3"] - z["fit_o3"]), ("B+C formula with the Earth's gases", z["real_o3"] - z["ours"])):
        A[n.split()[0]] = mean(x)[0]
        print("%-38s %+6.2f +- %.2f  share %4.0f %% |" % (n, *mean(x), 100 * mean(x)[0] / term),
              " ".join("%s %+.2f" % (b, np.average(x[(lat >= l) & (lat < h)], weights=w[(lat >= l) & (lat < h)])) for b, l, h in BANDS))
    sw = s["w"] / s["w"].sum()
    for a, nm in (("1", "R1, above 300 hPa R2"), ("2", "R2")):
        g = {k: ((s[k + a] - s["mm"]) * sw).sum() for k in ("both", "t", "q", "qup")}
        print("D state, observed - model, %-22s both %+.2f | temperature %+.2f, vapour %+.2f (of it above 300 hPa %+.2f) | " % (nm, g["both"], g["t"], g["q"], g["qup"])
              + " ".join("%s %+.2f" % (b, np.average((s["both" + a] - s["mm"])[(s["lat"] >= l) & (s["lat"] < h)], weights=s["w"][(s["lat"] >= l) & (s["lat"] < h)])) for b, l, h in BANDS))
        print("E rest = A - (B+C) - D: %+.2f" % (term - A["B+C"] - g["both"]))
    f, tot = A["B"], ref
    for n, v in (("rule as asked, same gases", f), ("same gases, corrected by line by line", f + tot), ("with the Earth's gases", A["B+C"]), ("with the Earth's gases, corrected", A["B+C"] + tot)):
        r = v / term
        print("WORD, %-40s %+.2f of %+.2f: %s" % (n, v, term, "mostly the formula" if r >= 2 / 3 else "both" if r > 1 / 3 else "not the formula"))


if __name__ == "__main__":
    dict(known=known, cols=cols, state=state, report=report)[sys.argv[1]](*sys.argv[2:])
