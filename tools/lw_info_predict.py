"""What the 54-term longwave would change in the Earth year, from columns only (docs/plans/lw-info-year.md). No model run.

    .rrtmg/bin/python tools/lw_info_predict.py held RUN OUT.json      both longwave forms on the saved state of RUN's year, clouds as saved; nothing answers
    .rrtmg/bin/python tools/lw_info_predict.py high RUN OUT.json      the air above the tropopause answers alone: temperature against time
    .rrtmg/bin/python tools/lw_info_predict.py predict HELD.json HIGH.json docs/plans/lw-info-prediction.json
    .rrtmg/bin/python tools/lw_info_predict.py selftest

`held`: 12 snapshots of the last year (one per month), every fourth longitude (another one each month), all 64 latitudes; both forms by `toyclim radiation`
(the model's own code, clouds with the model's phase rule and overlap). new - today at the same state.
`high`: monthly-mean columns averaged along the latitude circle, clear sky, year mean. Above the tropopause every other heating is held
(sunlight and motion = today's longwave cooling at the old temperature); the temperature answers to the new cooling, day by day for two years."""
import json, os, pathlib, subprocess, sys, tempfile
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
BIN = ROOT / "target/release/toyclim"
DATA = pathlib.Path("/home/blue-whale/Projects/ToyClimateModel/reference/derived/t42")
NEW, OLD = 'lw_form = "few_band"\nch4_ppm = 1.9\nn2o_ppm = 0.33\n', ""
BARE = 'lw_form = "few_band"\n'
CP, G, YEAR = 1004.64, 9.80616, 365.25
BANDS = [(-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90)]
name = lambda a, b: "%g%s-%g%s" % (abs(a), "S" if a < 0 else "N" if a else "", abs(b), "S" if b < 0 else "N" if b else "")


def radiate(cols, knobs, chunk=2048):
    out = []
    env = dict(os.environ, RAYON_NUM_THREADS="1")
    jobs = [cols[i:i + chunk] for i in range(0, len(cols), chunk)]
    from concurrent.futures import ThreadPoolExecutor

    def one(c):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "k.toml").write_text(knobs)
            (d / "c.json").write_text(json.dumps(c))
            r = subprocess.run([str(BIN), "radiation", "--knobs", str(d / "k.toml"), "--columns", str(d / "c.json")], capture_output=True, text=True, env=env)
            if r.returncode:
                raise SystemExit(r.stderr)
            return np.array([[x["lw_up"], x["lw_down"]] for x in json.loads(r.stdout)])
    with ThreadPoolExecutor(int(os.environ.get("LW_JOBS", 4))) as ex:
        out = list(ex.map(one, jobs))
    return np.concatenate(out)


def halves(sigma):
    """Half levels from the full ones as the model's L26 file has them (tools/calibrate_radiation.py)."""
    import calibrate_radiation as cal
    h = np.array(cal.l26_half())
    assert len(h) == len(sigma) + 1 and h[-1] == 1 and (h[:-1] < sigma).all() and (sigma < h[1:]).all()
    return h


def column(ph, t, q, ts, cloud=None):
    c = dict(p_half=ph.tolist(), t=t.tolist(), q=np.maximum(q, 0).tolist(), ts=float(ts), albedo=[0.1, 0.1], s0=0.0, mu0=0.5, t_eff=5772.0, co2_ppm=400.0, gravity=G, gas_constant=287.04, vapour_gas_constant=461.5)
    return c | ({} if cloud is None else dict(cloud=cloud.ravel().tolist()))


def cooling(f, ph):
    """K/day, positive = cooling."""
    return G / CP * np.diff(f[:, 1] - f[:, 0], axis=1) / np.diff(ph, axis=1) * 86400


def held(run, out):
    run = pathlib.Path(run)
    meta = json.loads((run / "meta.json").read_text())
    sig, lat = np.array(meta["sigma"]), np.degrees(np.arcsin(np.polynomial.legendre.leggauss(64)[0]))[::-1]
    wg = np.polynomial.legendre.leggauss(64)[1][::-1]
    lat_run = np.load(DATA / "land.npy").shape
    assert lat_run == (64, 128)
    land, h = np.load(DATA / "land.npy"), halves(sig)
    steps = sorted(int(f.stem.split("_")[1]) for f in (run / "fields").glob("ts_[0-9]*.npy"))
    steps = [s for s in steps if s > steps[-1] - 96 * YEAR]
    pick = [steps[int((m + 0.5) * len(steps) / 12)] for m in range(12)]
    cols, W, J, I, own = [], [], [], [], []
    for m, s in enumerate(pick):
        f = {n: np.load(run / f"fields/{n}_{s:06d}.npy").astype(float) for n in ("t", "q", "ps", "ts", "cl", "cldwp", "olr", "olr_cs")}
        ice = np.clip((273.15 - f["t"]) / 20, 0, 1)
        for j in range(64):
            for i in range(m % 4, 128, 4):
                cloud = np.stack([f["cl"][:, j, i], f["cldwp"][:, j, i] * (1 - ice[:, j, i]), f["cldwp"][:, j, i] * ice[:, j, i]])
                cols.append(column(h * f["ps"][j, i], f["t"][:, j, i], f["q"][:, j, i], f["ts"][j, i], cloud))
                W.append(wg[j]), J.append(j), I.append(i), own.append((f["olr"][j, i], f["olr_cs"][j, i]))
    W, J, I, own = np.array(W), np.array(J), np.array(I), np.array(own)
    clear = [{k: v for k, v in c.items() if k != "cloud"} for c in cols]
    F = {(n, k): radiate(c, kn) for n, c in (("all sky", cols), ("clear", clear)) for k, kn in (("today", OLD), ("new", NEW), ("bare", BARE))}
    L, y = land[J, I], lat[J]
    ph = np.array([c["p_half"] for c in cols])
    regions = {"globe": W > 0, "land": L >= 0.99, "sea": L <= 0.01, "20S-20N": abs(y) < 20, "land 20S-20N": (L >= 0.99) & (abs(y) < 20), "sea 20S-20N": (L <= 0.01) & (abs(y) < 20), "30S-30N": abs(y) < 30} | {name(a, b): (y > a) & (y < b) for a, b in BANDS}
    mean = lambda x, r: float((x[r] * W[r]).sum() / W[r].sum())
    parts = lambda f: dict(olr=f[:, 0, 0], down=f[:, 1, -1], net_ground=f[:, 1, -1] - f[:, 0, -1], air=f[:, 0, 0] - f[:, 0, -1] + f[:, 1, -1])
    res = dict(run=str(run), snapshots=pick, columns=len(cols), check=dict(olr=mean(parts(F["all sky", "today"])["olr"] - own[:, 0], W > 0), olr_cs=mean(parts(F["clear", "today"])["olr"] - own[:, 1], W > 0)), rows={}, cooling={})
    print("offline - saved, today's form: OLR %+.2f, clear %+.2f W m-2 (saved at the last radiation step)" % (res["check"]["olr"], res["check"]["olr_cs"]))
    print("new - today at the same state, W m-2; `air` = loss of the air (+ = cools more). In brackets without CH4 and N2O")
    for sky in ("all sky", "clear"):
        for n, r in regions.items():
            d = {k: (mean(v, r) - mean(parts(F[sky, "today"])[k], r)) for k, v in parts(F[sky, "new"]).items()}
            b = {k: (mean(v, r) - mean(parts(F[sky, "today"])[k], r)) for k, v in parts(F[sky, "bare"]).items()}
            res["rows"][f"{sky}, {n}"] = d
            print("  %-8s %-14s" % (sky, n), "  ".join("%s %+6.2f (%+6.2f)" % (k, d[k], b[k]) for k in d))
    dc = cooling(F["all sky", "new"], ph) - cooling(F["all sky", "today"], ph)
    print("cooling, new - today, K/day, by sigma level: globe, 20S-20N")
    for k, s in enumerate(sig):
        res["cooling"]["%.4f" % s] = [mean(dc[:, k], regions[r]) for r in ("globe", "20S-20N")]
        print("  %.4f %+.3f %+.3f" % (s, *res["cooling"]["%.4f" % s]))
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


def tropopause(p, t):
    """Lowest level (index) above which, from 500 hPa up, the air cools by less than 2 K/km to the next one; for 26 layers."""
    z = np.concatenate([[0], np.cumsum(287.04 * 0.5 * (t[1:] + t[:-1]) / G * np.log(p[1:] / p[:-1]))])  # downward from the top [m]
    g = np.diff(t) / np.diff(z) * 1e3  # K per km downward
    k = [i for i in range(len(p) - 1, 0, -1) if p[i] < 500e2 and g[i - 1] < 2.0]
    return k[0]


def relax(ph, t, q, ts, k0, days, step=1.0):
    """Temperature against time where only layers up to k0 (included) answer; other heating held."""
    n, L = t.shape
    f = lambda T, kn: cooling(radiate([column(ph[i], T[i], q[i], ts[i]) for i in range(n)], kn), ph)
    c0, T, hist = f(t, OLD), t.copy(), [t.copy()]
    free = np.arange(L)[None] <= k0[:, None]
    for d in range(int(days / step)):
        a = f(T, NEW) - c0
        T = T - step * np.where(free, a, 0)
        hist.append(T.copy())
    return np.array(hist)


def high(run, out):
    c = pathlib.Path(run) / "climatology"
    meta = json.loads((pathlib.Path(run) / "meta.json").read_text())
    sig = np.array(meta["sigma"])
    h = halves(sig)
    t, q, ps, ts = (np.load(c / f"monthly_{n}.npy").astype(float).mean(0).mean(-1) for n in ("t", "q", "ps", "ts"))
    t, q = t.T, q.T
    ph = ps[:, None] * h[None]
    p = 0.5 * (ph[:, 1:] + ph[:, :-1])
    k0 = np.array([tropopause(p[i], t[i]) for i in range(64)])
    H = relax(ph, t, q, ts, k0, 730)
    x, w = np.polynomial.legendre.leggauss(64)
    lat, w = np.degrees(np.arcsin(x[::-1])), w[::-1]
    at = lambda T, P: np.array([np.interp(np.log(P), np.log(p[i]), T[i]) for i in range(64)])
    m = lambda v, r: float((v[r] * w[r]).sum() / w[r].sum())
    globe, trop = np.ones(64, bool), abs(lat) < 20
    res = dict(tropopause_hPa=dict(globe=m(p[np.arange(64), k0] / 100, globe), tropics=m(p[np.arange(64), k0] / 100, trop)), rows={})
    print("tropopause [hPa]:", res["tropopause_hPa"])
    print("change of temperature, K, after days: 30 90 180 365 547 (middle of the year read) 730; old value")
    for P in (200, 100, 50, 20):
        for n, r in (("globe", globe), ("20S-20N", trop)):
            v = [m(at(H[d], P * 100.0) - at(H[0], P * 100.0), r) for d in (30, 90, 180, 365, 547, 730)]
            res["rows"][f"{P} hPa {n}"] = v
            print("  %3d hPa %-8s" % (P, n), " ".join("%+6.2f" % x for x in v), "  %.1f" % m(at(H[0], P * 100.0), r))
    inside = (p >= 40e2) & (p <= 300e2)
    cold = lambda T: m(np.where(inside, T, np.inf).min(1), trop)  # noqa: E731
    v = [cold(H[d]) - cold(H[0]) for d in (30, 90, 180, 365, 547, 730)]
    res["rows"]["coldest layer 40-300 hPa 20S-20N"] = v
    print("  coldest layer 40-300 hPa 20S-20N", " ".join("%+6.2f" % x for x in v), "  %.1f" % cold(H[0]))
    fl = lambda T, kn: radiate([column(ph[i], T[i], q[i], ts[i]) for i in range(64)], kn)
    A, i = fl(H[0], OLD), np.arange(64)
    print("clear sky, new - today, W m-2: outgoing; loss of the air below the tropopause; down at the ground; loss of the air above")
    for label, T in (("at the old temperature", H[0]), ("when the high air has answered", H[-1])):
        d = fl(T, NEW) - A
        net = d[:, 0] - d[:, 1]
        at_t = net[i, k0 + 1]
        for n, r in [("globe", globe), ("20S-20N", trop)] + [(name(a, b), (lat > a) & (lat < b)) for a, b in BANDS]:
            v = [m(d[:, 0, 0], r), m(at_t - net[:, -1], r), m(d[:, 1, -1], r), m(net[:, 0] - at_t, r)]
            res["rows"][f"fluxes, {label}, {n}"] = v
            print("  %-32s %-8s" % (label, n), " ".join("%+6.2f" % x for x in v))
    # where the temperature of the high air ends, by level
    res["levels"] = {"%.4f" % x: [m(H[d][:, k], r) for d in (0, 730) for r in (globe, trop)] for k, x in enumerate(sig[:14])}
    for k, v in res["levels"].items():
        print("  sigma %s: globe %.1f -> %.1f, 20S-20N %.1f -> %.1f K" % (k, v[0], v[2], v[1], v[3]))
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


def predict(held_file, high_file, out):
    """The predicted changes of docs/plans/lw-info-year.md, section 4: the saved state (all sky) plus the answer of the high air (clear sky)."""
    a, b = (json.loads(pathlib.Path(x).read_text())["rows"] for x in (held_file, high_file))
    high_part = lambda r: b[f"fluxes, when the high air has answered, {r}"][0] - b[f"fluxes, at the old temperature, {r}"][0]
    P, num = {}, lambda x, n=1: "%+.*f" % (n, x)
    for r, k in (("globe", "globe"), ("tropics", "20S-20N")):
        h = high_part(k)
        P[f"outgoing longwave, {r}"] = [num(a[f"all sky, {k}"]["olr"] + h), "saved state %+.1f, high air %+.1f" % (a[f"all sky, {k}"]["olr"], h)]
        P[f"net at the top, down, {r}"] = [num(-a[f"all sky, {k}"]["olr"] - h), "the same; clouds and sunlight held"]
        P[f"clear-sky outgoing longwave, {r}"] = [num(a[f"clear, {k}"]["olr"] + h), "saved state %+.1f, high air %+.1f" % (a[f"clear, {k}"]["olr"], h)]
        P[f"longwave cloud effect, {r}"] = [num(a[f"clear, {k}"]["olr"] - a[f"all sky, {k}"]["olr"]), "saved state, clouds held"]
        P[f"longwave loss of the air, {r}"] = [num(a[f"all sky, {k}"]["air"] + h), "saved state %+.1f, high air %+.1f" % (a[f"all sky, {k}"]["air"], h)]
        loss = a[f"all sky, {k}"]["air"] + h
        if r == "globe":
            P["rain, globe"] = P["evaporation, globe"] = [num(loss / 28.9, 2), "if condensation pays all of the air's loss (28.9 W m-2 per mm/day); less if sensible heat pays part"]
    for lo, hi in BANDS:
        k = name(lo, hi)
        h = high_part(k)
        P[f"clear-sky outgoing longwave, {k}"] = [num(a[f"clear, {k}"]["olr"] + h), "saved state %+.1f, high air %+.1f" % (a[f"clear, {k}"]["olr"], h)]
    for r, k in (("globe", "globe"), ("land", "land"), ("sea", "sea"), ("tropics", "20S-20N"), ("tropical land", "land 20S-20N"), ("tropical sea", "sea 20S-20N")):
        x = a[f"all sky, {k}"]["down"]
        P[f"longwave down at the ground, {r}"] = [num(x), "saved state; colder air over land makes it larger" if "land" in r else "saved state"]
        P[f"net longwave loss of the ground, {r}"] = [num(-x), "saved state; a colder ground makes it smaller" if "land" in r else "saved state"]
    for r, k in (("sea", "sea"), ("tropical sea", "sea 20S-20N")):
        P[f"net heat into the ground, {r}"] = [num(a[f"all sky, {k}"]["down"]), "longwave only; more evaporation makes it more negative"]
    P["heat into the open sea"], P["heat into the open sea, 20S-20N"] = P["net heat into the ground, sea"], P["net heat into the ground, tropical sea"]
    for q in (20, 50, 100, 200):
        for r, k in (("globe", "globe"), ("tropics", "20S-20N")):
            x = b[f"{q} hPa {k}"][4]
            if abs(x) > 0.05:
                P[f"T {q} hPa, {r}"] = [num(x), "column, high air answers alone, other heating held"]
    x = b["coldest layer 40-300 hPa 20S-20N"][4]
    P["coldest layer 40-300 hPa, tropics"] = [num(x), "column, high air answers alone, other heating held"]
    for k, why in (("evaporation, land", "less net radiation"), ("sensible heat, land", "less net radiation"), ("2 m temperature, land", "less radiation down"), ("2 m temperature, tropical land", "less radiation down"),
                   ("T 850 hPa, open sea", "the air near 850 hPa cools 0.1 K/day more")):
        P[k] = ["- (sign only)", why]
    P["evaporation, sea"] = ["+ (sign only)", "the air loses more heat"]
    pathlib.Path(out).write_text(json.dumps(dict(about="tools/lw_info_predict.py predict; W m-2, mm/day, K; fixed before any 3-D number", rows=P), indent=1) + "\n")
    print(len(P), "predictions ->", out)


def selftest():
    sys.path.insert(0, str(ROOT / "tools"))
    ph = np.array([[0.0, 1e4, 3e4, 1e5]])
    f = np.zeros((1, 2, 4))
    f[0, 0] = [240, 250, 300, 400]
    f[0, 1] = [0, 20, 100, 350]
    # layer 1: net loss = (up - down) at the top less that at the bottom = 240 - 230 = 10 W m-2 in 1e4 Pa
    assert np.allclose(cooling(f, ph)[0], [10 * G / CP / 1e4 * 86400, 30 * G / CP / 2e4 * 86400, 150 * G / CP / 7e4 * 86400])
    p = np.array([10e2, 50e2, 100e2, 200e2, 400e2, 800e2])
    assert tropopause(p, np.array([230.0, 215, 205, 220, 250, 285])) == 2
    c = column(np.linspace(1e2, 1e5, 27), np.linspace(210, 288, 26), np.linspace(3e-6, 1e-2, 26), 290.0)
    a = radiate([c] * 3, OLD)
    assert a.shape == (3, 2, 27) and (a[0] == a[2]).all() and radiate([c], NEW)[0, 0, 0] != a[0, 0, 0]
    print("selftest: as expected")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools"))
    dict(held=held, high=high, predict=predict, selftest=selftest)[sys.argv[1]](*sys.argv[2:])
