"""Error of the line-by-line reference (tools/lbl_ref.py; plan: docs/plans/lw-dry-repair.md, section 9). Opens neither `held` nor `earth`.

    .rrtmg/bin/python tools/lbl_check.py rrtmg  TAB HITRAN AFGL FIT.npz OUT.pkl    std, std-dry, p3: line-by-line and RRTMG, 400/800/1600 ppm, split layers, bands
    .rrtmg/bin/python tools/lbl_check.py self   TAB HITRAN AFGL FIT.npz OUT.pkl i/n   checks of the code against itself (cut, grid, layers, tables)
    .rrtmg/bin/python tools/lbl_check.py circ   TAB HITRAN CIRC OUT.pkl [CKD.nc]   CIRC cases 1-5 (LBLRTM, Oreopoulos et al. 2012)
    .rrtmg/bin/python tools/lbl_check.py ckd    TAB HITRAN AFGL OUT.pkl CKD.nc     the moist ones again with another version of the vapour continuum
    .rrtmg/bin/python tools/lbl_check.py again  TAB HITRAN AFGL OLD.pkl OUT.pkl i/n   the columns of `rrtmg` with new tables (RRTMG's numbers taken from OLD.pkl)
    .rrtmg/bin/python tools/lbl_check.py rfmip  TAB HITRAN IN.nc OUT.pkl i/n       100 RFMIP columns (Pincus et al. 2020)
"""
import pathlib, pickle, re, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import calibrate_radiation as cal
from earth_dry_lw import inside, rrtmg
from lbl_ref import EDGES, Ref, planck
from lw_repair_columns import HALF, wmo

G, CP = cal.G, cal.CP


def afgl(d, n):
    s = (pathlib.Path(d) / f"{n}.atm").read_text()
    g = {}
    for k, b in re.findall(r"^\*(\w+)[^\n]*\n([^*]*)", s, re.M):
        g[k] = np.array([float(x) for x in re.findall(r"[-+]?\d+\.\d*(?:[eE][-+]?\d+)?", re.sub(r"!.*", "", b))])
    x = g["H2O"] * 1e-6
    return g["PRE"] * 100, g["TEM"], 0.622 * x / (1 - x + 0.622 * x)


def split(ph, n):
    if n == 1:
        return ph
    return np.append(np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b in zip(ph[:-1], ph[1:])]), ph[-1])


def on(prof, ph):
    """The continuous profile (p rising, T, q) at the layers' mid pressures."""
    p = np.log(0.5 * (ph[1:] + ph[:-1]))
    return np.interp(p, np.log(prof[0]), prof[1]), np.exp(np.interp(p, np.log(prof[0]), np.log(np.maximum(prof[2], 1e-12))))


def edges(ph, t, ts):
    """Edge temperatures as climlab hands them to RRTMG: linear in p between the layers, the ground's at the bottom."""
    p = 0.5 * (ph[1:] + ph[:-1])
    w = (ph[1:-1] - p[:-1]) / (p[1:] - p[:-1])
    return np.concatenate([t[:1], t[:-1] * (1 - w) + t[1:] * w, [ts]])


def columns(d):
    """name, half levels, continuous profile (p, T, q), ts, tropopause half level"""
    out = []
    for n in ("tro", "mls", "mlw", "sas", "saw"):
        p, t, q = afgl(d, n)
        prof = (p[::-1], t[::-1], q[::-1])
        for dry in (0, 1):
            ph = HALF * p[0]
            pr = (prof[0], prof[1], prof[2] * (1 - dry))
            a, b = on(pr, ph)
            out.append((("dry-" if dry else "") + n, ph, pr, t[0], wmo(ph, a, b * (1 - dry), G)))
    for ps, ts, rh in [(1e5, t, r) for t in (280.0, 290.0, 300.0) for r in (0.5, 1.0)] + [(0.5e5, 260.0, 0.75), (0.5e5, 280.0, 0.75), (0.3e5, 250.0, 0.75)]:
        ph, t, q = cal.moist_adiabat(ts, ps, rh, HALF)
        p = 0.5 * (ph[1:] + ph[:-1])
        out.append((f"p3-{ps / 1e5:g}-{ts:g}-{rh:g}", ph, (np.append(p, ps), np.append(t, ts), np.append(q, rh * cal.qsat(ts, ps))), ts, int((t <= 200 + 1e-9).sum())))
    return out


def rrtmg_bands(ph, t, q, ts, co2):
    """OLR and downward flux at the ground by band, without CH4 and N2O: OLR from RRTMG's own output, the downward flux by making one band
    opaque in the lowest layer: that band then sends down the Planck flux of the ground's temperature."""
    from climlab.radiation.rrtm.rrtmg_lw import _rrtmg_lw, nbndlw, ngptlw
    f = lambda x: np.asfortranarray(np.asarray(x)[None, ::-1])
    L = len(t)
    p, tl = 0.5 * (ph[1:] + ph[:-1]), edges(ph, t, ts)
    z, o, g3 = np.zeros((1, L)), np.ones(L), np.zeros((ngptlw, 1, L))
    def run(b):
        aer = np.zeros((1, L, nbndlw))
        if b is not None:
            aer[0, 0, b] = 1e4
        return _rrtmg_lw.climlab_rrtmg_lw(1, L, 0, 1, 0, f(p / 100), f(ph / 100), f(t), f(tl), np.array([ts]), f(q * 28.97 / 18.01528), z, f(o * co2 * 1e-6), z, z, f(o * 0.21),
                                          z, z, z, z, np.ones((1, nbndlw)), 0, 0, 0, g3, g3, g3, g3, z, z, aer)
    r = run(None)
    B = [np.trapezoid(planck(x, ts), x) for x in (np.linspace(a, b, 2000) for a, b in zip(EDGES[:-1], EDGES[1:]))]
    return np.ravel(r[0]), np.array([B[b] - (run(b)[2][0, 0] - r[2][0, 0]) for b in range(16)])


def part_ckd(tab, hit, atm, out, ckd):
    """The rrtmg columns at 400 ppm with another version of the vapour continuum."""
    R, res = Ref(tab, hit, ckd=ckd), []
    for n, ph, prof, ts, tr in columns(atm):
        if prof[2].max() < 1e-9:
            continue
        t, q = on(prof, ph)
        f = R.fluxes(ph, t, q, ts, 4e-4, source="lev", tl=edges(ph, t, ts))
        res.append(dict(name=n, lev=(f["up"], f["dn"], f["olr"], f["dns"])))
        print(n, "OLR %.2f down %.2f" % (f["up"][0], f["dn"][-1]), flush=True)
    pickle.dump(res, open(out, "wb"))


def part_again(tab, hit, atm, old, out, i, n):
    from lbl_columns import Columns
    R = Columns(tab, hit, pathlib.Path(hit).parent / "judge/ckd411/a.nc")
    res = []
    for r in pickle.load(open(old, "rb"))[i::n]:
        v = {f"c{x}": dict(co2=x * 1e-6) for x in (400, 800, 1600)} | {"c400_411": dict(co2=4e-4, ckd="411")}
        f = R.run(r["ph"], r["t"], r["q"], r["ts"], G, v, tl=edges(r["ph"], r["t"], r["ts"]))
        for s in ("iso", "lev"):
            for x in (400, 800, 1600):
                r["old", s, x] = r[s, x]
                r[s, x] = f[f"c{x}_{s}"][0], f[f"c{x}_{s}"][1]
            r[s + "411"] = f[f"c400_411_{s}"][0], f[f"c400_411_{s}"][1]
        res.append(r)
        pickle.dump(res, open(out, "wb"))
        print(r["name"], *("%s OLR %+.2f down %+.2f" % (s, r["lev", 400][0][0] - o[0][0], r["lev", 400][1][-1] - o[1][-1]) for s, o in (("new-old", r["old", "lev", 400]), ("new-RRTMG", r["rr", 400]))), flush=True)


def heat(ph, net):
    return G / CP * np.diff(net) / np.diff(ph) * 86400


def part_rrtmg(tab, hit, atm, out):
    R = Ref(tab, hit)
    res = []
    for n, ph, prof, ts, tr in columns(atm):
        r = dict(name=n, ph=ph, ts=ts, trop=tr)
        t, q = on(prof, ph)
        q = q * (prof[2].max() > 1e-9)
        r.update(t=t, q=q, pw=(q * np.diff(ph)).sum() / G, inside=inside(ph[None], t[None])[0])
        for co2 in (400, 800, 1600):
            for src in ("iso", "lev"):
                f = R.fluxes(ph, t, q, ts, co2 * 1e-6, source=src, tl=edges(ph, t, ts))
                r[src, co2] = (f["up"], f["dn"], f["olr"], f["dns"])
            u, d = rrtmg(ph[None], t[None], q[None], np.array([ts]), co2, trace=False)
            r["rr", co2] = (u[0], d[0]) + rrtmg_bands(ph, t, q, ts, co2)
        p4 = split(ph, 4)
        t4, q4 = on(prof, p4)
        q4 = q4 * (prof[2].max() > 1e-9)
        for src in ("iso", "lev"):
            f = R.fluxes(p4, t4, q4, ts, 4e-4, source=src, tl=edges(p4, t4, ts))
            r[src + "4"] = (f["up"][::4], f["dn"][::4], f["olr"], f["dns"])
        u, d = rrtmg(p4[None], t4[None], q4[None], np.array([ts]), 400, trace=False)
        r["rr4"] = (u[0][::4], d[0][::4]) + rrtmg_bands(p4, t4, q4, ts, 400)
        res.append(r)
        print(n, "pw %.2f inside %.2f | OLR iso %.2f lev %.2f rr %.2f | split %.2f %.2f %.2f | down %.2f %.2f %.2f | split %.2f %.2f %.2f" % (
            r["pw"], r["inside"], *(r[k][0][0] for k in (("iso", 400), ("lev", 400), ("rr", 400), "iso4", "lev4", "rr4")),
            *(r[k][1][-1] for k in (("iso", 400), ("lev", 400), ("rr", 400), "iso4", "lev4", "rr4"))), flush=True)
    pickle.dump(res, open(out, "wb"))


def part_self(tab, hit, atm, fit, out, i, n):
    z = np.load(fit)
    C = [(f"fit{k}", z["ph"][k], z["t"][k], z["q"][k], float(z["ts"][k]), float(z["g"][k]), int(z["trop"][k])) for k in range(0, len(z["ts"]), 5)]
    for nm, ph, prof, ts, tr in columns(atm)[:10]:
        t, q = on(prof, ph)
        C.append((nm, ph, t, q * (prof[2].max() > 1e-9), ts, G, tr))
    few = [c[0] for c in C[::3]]  # the direct computation takes minutes a column: every third only
    T = Ref(tab, hit)
    N = Ref(tab, hit, cut_co2=500.0)
    D = {"direct": Ref(None, hit, True), "half": Ref(None, hit, True, fine=0.5)}
    res = []
    for nm, ph, t, q, ts, g, tr in sorted(C, key=lambda c: c[0] not in few)[i::n]:
        r = dict(name=nm, ph=ph, t=t, q=q, ts=ts, g=g, trop=tr, pw=(q * np.diff(ph)).sum() / g)
        p2 = split(ph, 2)
        x, x2 = np.log(0.5 * (ph[1:] + ph[:-1])), np.log(0.5 * (p2[1:] + p2[:-1]))
        def ext(y):  # linear in ln p, extrapolated at both ends
            v = np.interp(x2, x, y)
            v[0], v[-1] = y[0] + (y[1] - y[0]) * (x2[0] - x[0]) / (x[1] - x[0]) * (x2[0] > x[0] - 1), y[-1] + (y[-1] - y[-2]) * (x2[-1] - x[-1]) / (x[-1] - x[-2])
            return v
        t2, q2 = ext(t), np.maximum(ext(q), 0)
        for co2 in (400, 800):
            f = T.fluxes(ph, t, q, ts, co2 * 1e-6, g)
            r["table", co2] = f["up"], f["dn"]
            f = T.fluxes(p2, t2, q2, ts, co2 * 1e-6, g)
            r["layers", co2] = f["up"][::2], f["dn"][::2]
            f = N.fluxes(ph, t, q, ts, co2 * 1e-6, g)
            r["nocut", co2] = f["up"], f["dn"]
        for k, R in D.items() if nm in few else ():
            for co2 in (400, 800):
                f = R.fluxes(ph, t, q, ts, co2 * 1e-6, g)
                r[k, co2] = f["up"], f["dn"]
            R.memo.clear()
        res.append(r)
        pickle.dump(res, open(out, "wb"))
        print(nm, " ".join("%s %.2f %.2f |" % (k, r[k, 400][0][0] - r["table", 400][0][0], r[k, 400][1][-1] - r["table", 400][1][-1]) for k in ("layers", "direct", "nocut", "half") if (k, 400) in r), flush=True)


def rr_gas(ph, tl, t, q, ts, vmr, emis=1.0):
    """RRTMG (surface first inside) with the given volume mixing ratios per dry air; columns top first."""
    from climlab.radiation.rrtm.rrtmg_lw import _rrtmg_lw, nbndlw, ngptlw
    f = lambda x: np.asfortranarray((np.asarray(x) * np.ones(len(t) + (len(x) > len(t) if np.ndim(x) else 0)))[None, ::-1])
    L = len(t)
    g3, z = np.zeros((ngptlw, 1, L)), np.zeros((1, L))
    p = 0.5 * (ph[1:] + ph[:-1])
    v = lambda k: f(vmr.get(k, 0.0))
    r = _rrtmg_lw.climlab_rrtmg_lw(1, L, 0, 0, 0, f(p / 100), f(ph / 100), f(t), f(tl), np.array([ts]), f(q / (1 - q) * 28.966 / 18.015), v("o3"), v("co2"), v("ch4"), v("n2o"), v("o2"),
                                  v("cfc11"), v("cfc12"), v("cfc22"), v("ccl4"), np.full((1, nbndlw), emis), 0, 0, 0, g3, g3, g3, g3, z, z, np.zeros((1, L, nbndlw)))
    return r[1][0, ::-1], r[2][0, ::-1]


def part_circ(tab, hit, d, out, ckd=None):
    R = Ref(tab, hit, ckd=ckd)
    res = []
    num = lambda f, n: np.array([[float(x) for x in s.split()] for s in open(f) if len(s.split()) == n and re.match(r"^[\s\d.eE+-]+$", s)])
    for c in range(1, 6):
        D = pathlib.Path(d) / f"c{c}"
        lev, lay = num(D / f"level_input_case{c}.txt", 4), num(D / f"layer_input_case{c}.txt", 13)
        ts = float([s for s in open(D / f"Tsfc_sza_nlev_case{c}.txt") if re.match(r"^\s*[\d.]+\s*$", s)][1])
        bb, sp = num(D / f"LW_lblrtm_bb_case{c}.txt", 5), num(D / f"LW_lblrtm_1cm-1_case{c}.txt", 3)
        o = np.argsort(lev[:, 2])
        ph, tl = lev[o, 2] * 100, lev[o, 3]
        lay = lay[np.argsort(lay[:, 1])]
        t, x = lay[:, 2], lay[:, 3]
        q = x * 0.622 / (1 + x * 0.622)
        co2 = float(np.average(lay[:, 4], weights=np.diff(ph)))
        f = R.fluxes(ph, t, q, ts, co2, source="lev", tl=tl)
        gas = dict(o3=lay[:, 5], n2o=lay[:, 6], ch4=lay[:, 8], o2=lay[:, 9], ccl4=lay[:, 10], cfc11=lay[:, 11], cfc12=lay[:, 12], co2=lay[:, 4])
        a, b = rr_gas(ph, tl, t, q, ts, gas), rr_gas(ph, tl, t, q, ts, dict(co2=lay[:, 4], o2=lay[:, 9]))
        j = np.searchsorted(EDGES, sp[:, 0])
        bb = bb[np.argsort(bb[:, 1])]
        r = dict(case=c, ts=ts, co2=co2, pw=(q * np.diff(ph)).sum() / G, ph=ph, up=f["up"], dn=f["dn"], olr=f["olr"], dns=f["dns"], up_b=bb[:, 2], dn_b=bb[:, 3], hr_b=bb[:, 4],
                 olr_b=np.bincount(j, sp[:, 1], 18)[1:17], dns_b=np.bincount(j, sp[:, 2], 18)[1:17], rr_all=a, rr_few=b)
        res.append(r)
        print(c, "pw %.1f co2 %.0f | OLR ours %.2f + other gases (RRTMG) %.2f = %.2f, LBLRTM %.2f, RRTMG %.2f | down %.2f + %.2f = %.2f, LBLRTM %.2f, RRTMG %.2f" % (
            r["pw"], co2 * 1e6, f["up"][0], a[0][0] - b[0][0], f["up"][0] + a[0][0] - b[0][0], bb[0, 2], a[0][0], f["dn"][-1], a[1][-1] - b[1][-1], f["dn"][-1] + a[1][-1] - b[1][-1], bb[-1, 3], a[1][-1]))
        print("   band         ", " ".join("%6.0f" % e for e in EDGES[:-1]))
        print("   OLR  ours-LBLRTM", " ".join("%6.2f" % v for v in r["olr"] - r["olr_b"]))
        print("   down ours-LBLRTM", " ".join("%6.2f" % v for v in r["dns"] - r["dns_b"]), flush=True)
    pickle.dump(res, open(out, "wb"))


def part_rfmip(tab, hit, f, out, i, n):
    import netCDF4
    R, d = Ref(tab, hit), netCDF4.Dataset(f)
    v = lambda k: np.asarray(d[k][:], float)
    ph, w, em = v("pres_level"), v("profile_weight"), v("surface_emissivity")
    X = [0, 5, 2]  # present day, 2 and 4 x CO2
    T, TL, TS, H, O = (v(k) for k in ("temp_layer", "temp_level", "surface_temperature", "water_vapor", "ozone"))
    gm = {k: v(a + "_GM") * s for k, a, s in (("co2", "carbon_dioxide", 1e-6), ("ch4", "methane", 1e-9), ("n2o", "nitrous_oxide", 1e-9), ("cfc11", "cfc11eq", 1e-12), ("cfc12", "cfc12", 1e-12))}
    res = []
    few = np.random.default_rng(20261224).permutation(100)[:36]  # ours takes a minute a flux: 36 columns drawn at random; RRTMG does all 100
    for s in [k for k in few][i::n] + ([k for k in range(100) if k not in few] if i == 0 else []):
        r = dict(site=s, w=w[s], ph=ph[s])
        for e in X:
            t, tl, ts, x = T[e, s], TL[e, s], TS[e, s], H[e, s]
            q = x * 0.622 / (1 + x * 0.622)
            g = {k: a[e] for k, a in gm.items()} | dict(o3=O[e, s], o2=0.21)
            a = rr_gas(ph[s], tl, t, q, ts, g, em[s])
            b = rr_gas(ph[s], tl, t, q, ts, dict(co2=g["co2"], o2=0.21), em[s])
            r[e] = dict(all=a, few=b)
            if s in few:
                l = R.fluxes(ph[s], t, q, ts, g["co2"], source="lev", tl=tl, emis=em[s])
                r[e]["lbl"] = l["up"], l["dn"]
            r["trop"] = wmo(ph[s], t, q, G)
            r["pw"] = (q * np.diff(ph[s])).sum() / G
        res.append(r)
        pickle.dump(res, open(out, "wb"))
        print(s, flush=True)


if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "rrtmg":
        part_rrtmg(a[0], a[1], a[2], a[4])
    elif sys.argv[1] == "again":
        part_again(*a[:5], *map(int, a[5].split("/")))
    elif sys.argv[1] == "ckd":
        part_ckd(*a)
    elif sys.argv[1] == "circ":
        part_circ(*a)
    elif sys.argv[1] == "self":
        part_self(*a[:5], *map(int, a[5].split("/")))
    else:
        part_rfmip(*a[:4], *map(int, a[4].split("/")))
