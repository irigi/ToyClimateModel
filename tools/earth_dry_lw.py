"""How large the dry-air longwave error is on the model Earth and on the tilted planet of P7 item 7 (saved data only).

    .rrtmg/bin/python tools/earth_dry_lw.py globe  OUT.npz        12 snapshots of the gate Earth, every 4th longitude
    .rrtmg/bin/python tools/earth_dry_lw.py boxes  OUT.npz        every cell of the boxes and the winter caps, 12 snapshots
    .rrtmg/bin/python tools/earth_dry_lw.py nights OUT.npz ISD    the stations with a record, sun below the horizon, 74 snapshots
    .rrtmg/bin/python tools/earth_dry_lw.py tilt   OUT.npz RUN_C1 the two restarts of the 54 degree run and tilt_budget's monthly columns
    .rrtmg/bin/python tools/earth_dry_lw.py dry    GLOBE.npz      the same columns with the vapour removed, 250 per bin (prints)
    .rrtmg/bin/python tools/earth_dry_lw.py lines  COLS.npz TAB HITRAN OUT.npz [n per bin] [i/k]   line-by-line on a subset

Plan and limits: docs/progress.md, entry "2026-12-23 (2)". Fluxes per column: OLR, down at the ground and net up at the fixed
tropopause for ours (400, 800 ppm, and 400 ppm with the dry constants a = 0) and RRTMG (400, 800 ppm; without CH4 and N2O; with
climlab's ozone). RRTMG is called in batches with the arguments climlab prepares (checked against climlab itself)."""
import json, os, pathlib, subprocess, sys, tempfile, warnings
import numpy as np
warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ben1_lbl import TREF

ROOT = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel")
GATE = ROOT / "out/q56/gate_view"
BIN = os.environ.get("TOYCLIM_BIN", str(ROOT / "out/q56/toyclim_defaults"))
BINS = [0, 0.5, 1, 2, 5, 10, 20, 40, 1e3]
A0 = "lw_rest = [0.0, 24.6202, 518.083, 0.0]\nlw_rest_strong = [0.0, 30.9345, 19261.6, 3.83602]\n"


def ours(ph, t, q, ts, co2, g, knobs=""):
    """up and down at the half levels."""
    up, dn = [], []
    for a in range(0, len(ts), 3000):
        s = slice(a, a + 3000)
        cols = [dict(p_half=x.tolist(), t=y.tolist(), q=z.tolist(), ts=float(u), albedo=[0.1, 0.1], s0=0.0, mu0=0.5, t_eff=5772.0, co2_ppm=co2, gravity=g)
                for x, y, z, u in zip(ph[s], t[s], q[s], ts[s])]
        with tempfile.TemporaryDirectory() as d:
            k, c = pathlib.Path(d) / "k.toml", pathlib.Path(d) / "c.json"
            k.write_text(knobs)
            c.write_text(json.dumps(cols))
            r = json.loads(subprocess.run([BIN, "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True, text=True, check=True,
                                          env={"RUST_LOG": "error", "RAYON_NUM_THREADS": "1"}).stdout)
        up += [x["lw_up"] for x in r]
        dn += [x["lw_down"] for x in r]
    return np.array(up), np.array(dn)


def rrtmg(ph, t, q, ts, co2, trace=True, ozone=None):
    from climlab.radiation.rrtm.rrtmg_lw import _rrtmg_lw, nbndlw, ngptlw
    from climlab import constants as const
    f = lambda x: np.asfortranarray(x[:, ::-1])
    n, L = t.shape
    pl, pm = ph / 100.0, 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100.0
    w = (pl[:, 1:-1] - pm[:, :-1]) / (pm[:, 1:] - pm[:, :-1])
    tl = np.concatenate([t[:, :1], t[:, :-1] * (1 - w) + t[:, 1:] * w, ts[:, None]], 1)
    o = np.ones((n, L))
    v = q * 28.97 / 18.01528
    z, g3 = np.zeros((n, L)), np.zeros((ngptlw, n, L))
    o3 = z if ozone is None else ozone
    r = _rrtmg_lw.climlab_rrtmg_lw(n, L, 0, 0, 0, f(pm), f(pl), f(t), f(tl), ts, f(v), f(o3), f(o * co2 * 1e-6), f(o * (1.65e-6 if trace else 0)),
                                  f(o * (0.306e-6 if trace else 0)), f(o * 0.21), z, z, z, z, np.ones((n, nbndlw)), 0, 0, 0, g3, g3, g3, g3, z, z, np.zeros((n, L, nbndlw)))
    return r[1][:, ::-1], r[2][:, ::-1]


def inside(ph, t):
    p = 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100
    tr = np.interp(np.log(p), np.log(TREF[::-1, 0]), TREF[::-1, 1])
    return (np.diff(ph, axis=1) * (np.abs(t - tr) <= 30)).sum(1) / ph[:, -1]


def ozone_profile(ph):
    """climlab's default zonal-mean ozone (APE file), global mean, on the columns' pressures."""
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    h = np.concatenate([[0], np.geomspace(100, 101325, 40)])
    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=h / 100))
    st = {"Tatm": Field(np.full(40, 250.0), domain=atm), "Ts": Field([280.0], domain=SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])}))}
    o = np.ravel(climlab.radiation.RRTMG(state=st, specific_humidity=np.zeros(40)).absorber_vmr["O3"])
    return np.interp(np.log(0.5 * (ph[:, 1:] + ph[:, :-1])), np.log(0.5 * (h[1:] + h[:-1])), o)


def evaluate(ph, t, q, ts, lat, g, extra, out, co2=400.0):
    trop = (300 - 200 * np.cos(np.radians(lat))) * 100
    def pick(u, d):
        net = u - d
        tr = np.array([np.interp(x, p, n) for x, p, n in zip(trop, ph, net)])
        return np.stack([u[:, 0], d[:, -1], tr], 1)
    r = dict(ours=pick(*ours(ph, t, q, ts, co2, g)), ours2=pick(*ours(ph, t, q, ts, 2 * co2, g)), ours_a0=pick(*ours(ph, t, q, ts, co2, g, A0)))
    print("ours done", len(ts), flush=True)
    B = [slice(a, a + 512) for a in range(0, len(ts), 512)]
    run = lambda **k: np.concatenate([pick_s(rrtmg(ph[s], t[s], q[s], ts[s], k.get("co2", co2), k.get("trace", True), k["oz"][s] if "oz" in k else None), s) for s in B])
    def pick_s(ud, s):
        net = ud[0] - ud[1]
        tr = np.array([np.interp(x, p, n) for x, p, n in zip(trop[s], ph[s], net)])
        return np.stack([ud[0][:, 0], ud[1][:, -1], tr], 1)
    r.update(ref=run(), ref2=run(co2=2 * co2), ref_nt=run(trace=False), ref_nt2=run(trace=False, co2=2 * co2), ref_o3=run(oz=ozone_profile(ph)))
    pw = (q * np.diff(ph, axis=1)).sum(1) / g
    np.savez(out, ph=ph, t=t, q=q, ts=ts, lat=lat, pw=pw, inside=inside(ph, t), g=g, co2=co2, **r, **extra)
    print("saved", out, flush=True)


class Gate:
    def __init__(self):
        self.m = json.loads((GATE / "meta.json").read_text())
        self.half = np.asarray(self.m["config"]["sigma_half"])
        self.lat, self.lon = np.degrees(self.m["grid"]["lat"]), np.arange(128) * 360 / 128
        x, w = np.polynomial.legendre.leggauss(64)
        self.w = np.repeat(w[::-1][:, None], 128, 1)
        self.steps = sorted(int(p.stem.split("_")[1]) for p in (GATE / "fields").glob("t_*.npy"))
        self.day = {s: s * 900.0 / 86400 % 365.25 for s in self.steps}

    def mid(self):
        return [min(self.steps, key=lambda s: abs((self.day[s] - (m + 0.5) * 30.4375 + 182.6) % 365.25 - 182.6)) for m in range(12)]

    def f(self, n, s):
        return np.load(GATE / "fields" / f"{n}_{s:06d}.npy").astype(float)

    def cols(self, s, j, i):
        ps = self.f("ps", s)[j, i]
        return ps[:, None] * self.half, self.f("t", s)[:, j, i].T, np.maximum(self.f("q", s)[:, j, i].T, 0), self.f("ts", s)[j, i], self.f("olr_cs", s)[j, i]


def gather(G, sel):
    """sel: list of (step, j, i)"""
    P = [[], [], [], [], []]
    J, I, S = [], [], []
    for s, j, i in sel:
        for a, b in zip(P, G.cols(s, j, i)):
            a.append(b)
        J.append(j), I.append(i), S.append(np.full(len(j), s))
    return [np.concatenate(a) for a in P], np.concatenate(J), np.concatenate(I), np.concatenate(S)


if __name__ == "__main__":
    part, a = sys.argv[1], sys.argv[2:]
    if part in ("globe", "boxes", "nights"):
        G = Gate()
        la, lo = np.meshgrid(G.lat, G.lon, indexing="ij")
        land = np.load(ROOT / "reference/derived/t42/land.npy") >= 0.5
        name = np.array([""])
        if part == "globe":
            m = (np.arange(128)[None] + 3 * np.arange(64)[:, None]) % 4 == 0
            j, i = np.nonzero(m)
            sel = [(s, j, i) for s in G.mid()]
        elif part == "boxes":
            from dry_rain import BOXES
            l2 = (lo + 180) % 360 - 180
            m = np.zeros_like(land)
            for n, s, no, w, e in BOXES[:3] + [("Tibet", 30, 38, 78, 100)]:
                m |= land & (la >= s) & (la <= no) & (l2 >= w) & (l2 <= e)
            sel = []
            for k, s in enumerate(G.mid()):
                x = m | ((la < -70) & land & (k in (5, 6, 7))) | ((la > 70) & (k in (11, 0, 1)))
                sel.append((s, *np.nonzero(x)))
        else:
            import tomllib
            st = [x for x in tomllib.loads((HERE.parent / "docs/plans/p8_step9_isd.toml").read_text())["station"] if (pathlib.Path(a[1]) / (x["name"] + ".npz")).exists()]
            jj, ii = [], []
            for x in st:  # nearest land cell
                d = (la - x["lat"]) ** 2 + (((lo - x["lon"] + 180) % 360 - 180) * np.cos(np.radians(x["lat"]))) ** 2 + 1e6 * ~land
                u, v = np.unravel_index(d.argmin(), d.shape)
                jj.append(u), ii.append(v)
            jj, ii = np.array(jj), np.array(ii)
            sel = []
            for s in G.steps:
                noon = 180 + 360 * (s * 900.0 / 86400 - s * 900.0 / G.m["calendar"]["solar_day"])  # longitude of noon at 00 UTC: the run's own solar day
                dec = np.radians(-23.44) * np.cos(2 * np.pi * (G.day[s] + 10) / 365.25)
                mu = np.sin(np.radians(la[jj, ii])) * np.sin(dec) + np.cos(np.radians(la[jj, ii])) * np.cos(dec) * np.cos(np.radians(lo[jj, ii] - noon))
                k = mu < 0
                if k.any():
                    sel.append((s, jj[k], ii[k]))
            name = np.array([x["name"] for x in st])
            print(len(st), "stations", flush=True)
        (ph, t, q, ts, ocs), J, I, S = gather(G, sel)
        mon = np.array([int(G.day[s] / 30.4375) for s in S])
        evaluate(ph, t, q, ts, la[J, I], 9.80616, dict(lon=lo[J, I], w=G.w[J, I], land=land[J, I], month=mon, step=S, j=J, i=I, olr_cs=ocs, name=name,
                 **({"cell": jj * 128 + ii} if part == "nights" else {})), a[0])
    elif part == "dry":
        z = np.load(a[0])
        rng = np.random.default_rng(0)
        for lo_, hi in zip(BINS[:-1], BINS[1:]):
            x = np.nonzero((z["pw"] >= lo_) & (z["pw"] < hi))[0]
            x = rng.choice(x, min(250, len(x)), False)
            c = z["ph"][x], z["t"][x], 0 * z["q"][x], z["ts"][x], 400.0
            u, d = ours(*c, 9.80616)
            U, D = rrtmg(*c)
            print("%5g-%-5g vapour removed: ours-ref OLR %6.1f down %6.1f | with vapour %6.1f %6.1f" % (lo_, hi, (u - U)[:, 0].mean(), (d - D)[:, -1].mean(), *(z["ours"] - z["ref"])[x][:, :2].mean(0)))
    elif part == "tilt":
        import tilt_budget as tb
        r = tb.Run(54.0, a[1])
        r.load_restarts()
        C = []
        for n, x in enumerate((r.r0, r.r1)):
            ts, _ = tb.emit_t(r, x)
            for j in range(r.lat.size):
                for i in range(0, r.nlon, 4):
                    C.append((r.half * x.ps[j, i], x.t[:, j, i], np.maximum(x.q[:, j, i], 0), ts[j, i], r.lat[j], n, -1, r.w[j]))
        keep = []
        tb.radiation = lambda b, cols: (keep.append(cols), (np.zeros(len(cols)), np.zeros(len(cols))))[1]
        tb.clear_months(r, "")
        for k, c in enumerate(keep[0]):
            C.append((np.array(c["p_half"]), np.array(c["t"]), np.array(c["q"]), c["ts"], r.lat[k % r.lat.size], 2, k // r.lat.size, r.w[k % r.lat.size]))
        u = [np.array([c[k] for c in C]) for k in range(8)]
        evaluate(u[0], u[1], u[2], u[3], u[4], r.g, dict(kind=u[5], month=u[6], w=u[7]), a[0], co2=1e6 * r.meta["config"]["system"]["composition"]["CO2"])
    elif part == "lines":
        from lbl_moist import Moist
        z = np.load(a[0])
        n = int(a[4]) if len(a) > 4 else 8
        i, k = map(int, a[5].split("/")) if len(a) > 5 else (0, 1)
        pick = []
        if "kind" in z:  # the tilted run: poles and equator, both restarts and the months 3 and 9
            m = ((abs(z["lat"]) > 80) | (abs(z["lat"]) < 5)) & (z["kind"] < 2)
            pick = np.nonzero(m)[0][::4]
            pick = np.concatenate([pick, np.nonzero(((abs(z["lat"]) > 80) | (abs(z["lat"]) < 5)) & np.isin(z["month"], (2, 8)))[0]])
        else:
            for lo_, hi in zip(BINS[:-1], BINS[1:]):
                x = np.nonzero((z["pw"] >= lo_) & (z["pw"] < hi))[0]
                if len(x):
                    pick += list(x[np.linspace(0, len(x) - 1, min(n, len(x))).round().astype(int)])
        pick = np.array(pick)[i::k]
        M = Moist(a[1], a[2])
        out = []
        for c in pick:
            tr = (300 - 200 * np.cos(np.radians(z["lat"][c]))) * 100
            r = [c]
            for co2 in (float(z["co2"]), 2 * float(z["co2"])):
                u, d = M.fluxes(z["ph"][c], z["t"][c], z["q"][c], float(z["ts"][c]), co2 * 1e-6, float(z["g"]))
                r += [u[0], d[-1], np.interp(tr, z["ph"][c], u - d)]
            out.append(r)
        np.save(a[3], np.array(out))
