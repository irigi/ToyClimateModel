#!/usr/bin/env python3
"""Heat budget by latitude and month of saved aquaplanet runs (P7 question 168 a; five obliquities).

  tools/tilt_budget.py EPS=RUN EPS=RUN ... --out DIR [--bin TOYCLIM] [--csv FILE] [--fig PNG]
  tools/tilt_budget.py --self-test

Reads a run's climatology/, meta.json, diagnostics.csv and restart/ (never writes there). `restart0`, the state at the
start of the window, is taken from the piece before (`_cN` -> `_cN-1`, `_c1` -> no suffix). With --bin the radiation is evaluated offline
(`toyclim radiation`, the binary the runs used). Definitions, the same for every run:
- N = ASR - OLR; bands take both hemispheres together, Gaussian weights;
- storage, annual, per row: change of slab, ice, air and vapour energy between the two restarts over the window;
  monthly: slab heat capacity x Fourier derivative of the monthly T_s (rows without ice), air cp ps/g d(T850)/dt + L d(pw)/dt;
- transport: integral from the south pole of N - storage - closure residual + ice-cap flux; the global ice-cap flux (diagnostics) is
  spread over the cells with ice at the cap in both restarts. Latent part L int(E - P), dry part the rest, eddy dry part from v*T*;
- account of the surface temperature: sigma Ts^4 = ASR + C + G, with C = -N and G = sigma Ts^4 - OLR.
"""
import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SB, L, LF, RHO_ICE = 5.670374419e-8, 2.5e6, 3.34e5, 917.0
RHO_C = 1000.0 * 4000.0  # surface/ocean_slab.rs
BANDS = [(0, 10), (10, 30), (30, 60), (60, 80), (80, 90)]
VARS = ["ts", "tas", "precip", "evap", "pw", "olr", "asr", "rsdt", "clt", "sic", "t850"]


def band(x, lat, w, lo, hi):
    """Area mean over lo <= |lat| < hi, latitude the last axis."""
    m = (abs(lat) >= lo) & (abs(lat) < hi)
    return (x[..., m] * w[m]).sum(-1) / w[m].sum()


def ddt(x, year):
    """Monthly-mean tendency of monthly means (12, ...): the Fourier derivative (the mean of a derivative is the
    derivative of the running mean, so it is exact for the harmonics 1-5; the 6th is dropped)."""
    c = np.fft.rfft(x, axis=0)
    k = np.arange(c.shape[0]).astype(float)
    k[-1] = 0.0
    return np.fft.irfft(c * (2j * np.pi / year * k).reshape((-1,) + (1,) * (x.ndim - 1)), n=x.shape[0], axis=0)


def transport(f, w, a):
    """Northward transport [W] at the row edges (south to north, first = south pole) for the source f [W m-2], rows
    north first."""
    return np.concatenate([[0.0], np.cumsum((2 * np.pi * a * a * f * w)[::-1])])


def qsat(t, p):
    return 287.04778 / 461.5 * 610.78 / p * np.exp(-(L / 461.5) * (1.0 / t - 1.0 / 273.16))


def legendre0(lmax, mu):
    """Normalised P_l0 (spectral/legendre.rs: P_00 = sqrt(1/2))."""
    return np.array([np.sqrt(l + 0.5) * np.polynomial.legendre.Legendre.basis(l)(mu) for l in range(lmax + 1)])


def synth(c, M, mu, nlon):
    """Grid field of the packed coefficients (m-major triangle, no Condon-Shortley phase)."""
    from math import factorial
    F = np.zeros((mu.size, nlon // 2 + 1), complex)
    o = 0
    for m in range(M + 1):
        for l in range(m, M + 1):
            p = np.polynomial.legendre.Legendre.basis(l)
            d = p.deriv(m)(mu) if m else p(mu)
            F[:, m] += c[o] * np.sqrt((l + 0.5) * factorial(l - m) / factorial(l + m)) * (1 - mu * mu) ** (m / 2) * d
            o += 1
    return np.fft.irfft(F, n=nlon, axis=1) * nlon


def before(path):
    """Folder of the piece before: X_c3 -> X_c2, X_c1 -> X, X -> X."""
    stem, _, n = path.name.rpartition("_c")
    if not (stem and n.isdigit()):
        return path
    return path.with_name(stem if n == "1" else f"{stem}_c{int(n) - 1}")


class Restart:
    def __init__(self, path, M, mu, nlon, nlev, t_ref):
        r = Path(path) / "restart"
        n, s = mu.size * nlon, (mu.size, nlon)

        j = json.loads((r / "restart.json").read_text())
        self.time = j["scalars"]["steps"] * j["config"]["dt"]

        def g(name, k=n):
            return np.load(r / f"{name}.npy").reshape(-1)[:k]

        def sp(name):
            a = np.load(r / f"{name}.npy")
            return synth(a[:, 0] + 1j * a[:, 1], M, mu, nlon)
        self.t = t_ref + np.array([sp(f"curr_tmp_{k:03}") for k in range(nlev)])  # stored as the deviation from t_ref
        self.q = np.array([g(f"curr_gtracer0_{k:03}").reshape(s) for k in range(nlev)]).clip(0)
        self.ps = np.exp(sp("curr_lnps"))
        self.tml, self.h = g("grid_t_ml").reshape(s), g("grid_ice_h").reshape(s)
        self.snow, self.tice = g("grid_ice_snow").reshape(s), g("grid_ice_ts").reshape(s)
        self.cloud = g("physics_memory", 3 * nlev * n).reshape(n, 3 * nlev)


class Run:
    def __init__(self, eps, path):
        self.eps, self.path = eps, Path(path)
        c = self.path / "climatology"
        m = self.meta = json.loads((self.path / "meta.json").read_text())
        p = m["planet"]
        self.cp, self.g, self.a, self.year = p["cp"], p["gravity"], p["radius"], m["calendar"]["year"]
        self.lat, self.w = np.degrees(np.array(m["grid"]["lat"])), np.array(m["grid"]["weights"])
        self.mu, self.nlon = np.array(m["grid"]["mu"]), m["grid"]["nlon"]
        self.half = np.array(m["config"]["sigma_half"])
        self.dsig = np.diff(self.half)
        self.sig = 0.5 * (self.half[1:] + self.half[:-1])
        self.cap = RHO_C * m["config"]["surface"]["mixed_layer_depth"]
        self.area = 4 * np.pi * self.a ** 2
        # north-first rows; the samples per month differ by 1 %, so the annual mean is the file mean_*, not the mean of months
        self.mon = {v: np.load(c / f"monthly_{v}.npy").astype(float).mean(-1) for v in VARS}
        self.ann = {v: np.load(c / f"mean_{v}.npy").astype(float).mean(-1) for v in VARS}
        b = SB * np.load(c / "monthly_ts.npy").astype(float) ** 4
        self.mon["b"], self.ann["b"] = b.mean(-1), np.average(b.mean(-1), axis=0, weights=json.loads(
            (c / "sums.json").read_text())["monthly_count"])
        for x in (self.mon, self.ann):
            x["n"], x["g"] = x["asr"] - x["olr"], x["b"] - x["olr"]
        self.ps, self.tz = np.load(c / "zonal_ps.npy").astype(float), np.load(c / "zonal_t.npy").astype(float)
        self.vt = np.load(c / "zonal_eddy_vt.npy").astype(float)
        self.diag = np.genfromtxt(self.path / "diagnostics.csv", delimiter=",", names=True)
        self.ice = (self.mon["sic"] > 1e-3).any(0)

    def gm(self, x):
        return (x * self.w).sum(-1) / self.w.sum()

    def load_restarts(self):
        M, nl, tr = self.meta["truncation"], self.dsig.size, self.meta["planet"]["t_ref"]
        self.r1 = Restart(self.path, M, self.mu, self.nlon, nl, tr)
        first = before(self.path)
        self.r0 = Restart(first, M, self.mu, self.nlon, nl, tr) if first != self.path else None

    def residual(self):
        """Global mean over the window [W m-2]: net TOA, closure residual (as tools/equilibrium.py), ice cap, storage."""
        d, x = self.diag, {}
        r0 = json.loads((before(self.path) / "restart/restart.json").read_text())["scalars"]
        t0 = r0["steps"] * self.meta["config"]["dt"]
        T = d["time_s"][-1] - t0
        x["toa"] = (d["cum_toa_net"][-1] - r0["budget_toa_net"]) / T / self.area
        x["cap"] = (d["cum_ice_cap"][-1] - r0["budget_ice_cap"]) / T / self.area
        return x, T

    def annual_budget(self):
        x, T = self.residual()
        a, b = self.r0, self.r1

        def col(r):
            air = (r.ps * (self.dsig[:, None, None] * (self.cp * r.t + L * r.q)).sum(0) / self.g).mean(-1)
            slab = (self.cap * r.tml - LF * (RHO_ICE * r.h + r.snow)).mean(-1)
            return air + slab
        self.sto = (col(b) - col(a)) / T
        capped = ((a.h >= 2.999) & (b.h >= 2.999)).mean(-1)
        self.capz = x["cap"] * capped / self.gm(capped) if capped.any() else 0 * capped
        n = self.gm(self.ann["n"])
        self.closure = x["toa"] + x["cap"] - self.gm(self.sto)
        self.glob = {"N_maps": n, "N_steps": x["toa"], "ice_cap": x["cap"], "storage": self.gm(self.sto), "closure": self.closure}
        self.conv = self.sto - self.ann["n"] - self.capz + self.closure  # heat brought in by the air
        self.F = transport(-self.conv, self.w, self.a)
        # E - P is not exactly zero in the samples: its global mean is removed (printed as eminusp)
        ep = L * (self.ann["evap"] - self.ann["precip"])
        self.glob["eminusp"] = self.gm(ep)
        self.latc = -(ep - self.gm(ep))
        self.FL = transport(-self.latc, self.w, self.a)
        self.Feddy = 2 * np.pi * self.a * np.cos(np.radians(self.lat)) * self.cp / self.g * self.ps * (
            self.dsig[:, None] * self.vt).sum(0)
        self.edge = np.degrees(np.arcsin(np.clip(np.concatenate([[-1.0], np.cumsum(self.w[::-1]) * 2 / self.w.sum() - 1.0]), -1, 1)))

    def monthly_budget(self):
        self.slab_m = self.cap * ddt(self.mon["ts"], self.year)
        self.slab_m[:, self.ice] = np.nan
        # T850 stands for the whole column: the true global storage (daily rows) is up to 9 W m-2 larger in a month
        self.air_m = self.cp * self.ps / self.g * ddt(self.mon["t850"], self.year) + L * ddt(self.mon["pw"], self.year)
        self.conv_m = self.slab_m + self.air_m - self.mon["n"]


# ------------------------------------------------------------------ offline radiation
def radiation(binary, cols):
    with tempfile.TemporaryDirectory() as tmp:
        k, c = Path(tmp) / "k.toml", Path(tmp) / "c.json"
        k.write_text("")
        c.write_text(json.dumps(cols))
        r = subprocess.run([str(binary), "radiation", "--knobs", str(k), "--columns", str(c)], capture_output=True,
                           text=True, check=True, env={"RUST_LOG": "error", "RAYON_NUM_THREADS": "1"})
    j = json.loads(r.stdout)
    return np.array([x["olr"] for x in j]), np.array([x["sw_up_top"] for x in j])


def column(run, ps, t, q, ts, alb, s0, mu, cloud=None):
    return {"p_half": (run.half * ps).tolist(), "t": list(map(float, t)), "q": list(map(float, q)), "ts": float(ts),
            "albedo": [float(alb)] * 2, "s0": float(s0), "mu0": float(mu), "t_eff": 5772.0,
            "co2_ppm": 1e6 * run.meta["config"]["system"]["composition"]["CO2"], "gravity": run.g, "mu_min": 0.05,
            "cloud": None if cloud is None else cloud.tolist()}


def surface_albedo(run, sic):
    s = run.meta["config"]["surface"]
    return (1 - sic) * s["ocean_albedo"] + sic * s["ice_snow_albedo"][0]


def sun(run, t):
    """Declination and substellar longitude [rad] at time t (system/orbit.rs; circular orbit from the spring equinox)."""
    eps, ls = np.radians(run.eps), 2 * np.pi * t / run.year
    ra = np.arctan2(np.cos(eps) * np.sin(ls), np.cos(ls))
    return np.arcsin(np.sin(eps) * np.sin(ls)), np.pi - run.meta["planet"]["rotation_rate"] * t + ls + (ra - ls + np.pi) % (2 * np.pi) - np.pi


def emit_t(run, r):
    """Emission temperature of a restart's cells (area mean of the fourth powers of water and ice) and the ice cover."""
    sic = np.clip(r.h / run.meta["config"]["surface"]["ice_h0"], 0, 1)
    return ((1 - sic) * r.tml ** 4 + sic * r.tice ** 4) ** 0.25, sic


def snapshot(run, r, binary):
    """All-sky and clear-sky fluxes of a restart state (spring equinox), the sun where the model's last step had it: zonal means."""
    lon, S = np.array(run.meta["grid"]["lon"]), run.meta["config"]["orbit"]["instellation"]
    ts, sic = emit_t(run, r)
    alb = surface_albedo(run, sic)
    dec, sub = sun(run, r.time - run.meta["config"]["dt"])
    la = np.radians(run.lat)[:, None]
    nlat, mu0 = run.lat.size, np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(lon - sub)[None, :]
    mu0 = np.clip(mu0, 0, None)
    out = []
    for cloudy in (True, False):
        cols = [column(run, r.ps[j, i], r.t[:, j, i], r.q[:, j, i], ts[j, i], alb[j, i], S * mu0[j, i], max(mu0[j, i], 1e-3),
                       r.cloud[j * run.nlon + i] if cloudy else None) for j in range(nlat) for i in range(run.nlon)]
        o, u = radiation(binary, cols)
        out += [o.reshape(nlat, -1).mean(-1), (S * mu0 - u.reshape(nlat, -1)).mean(-1)]
    x = dict(zip(("olr", "asr", "olr_cs", "asr_cs"), out))
    x["s"] = (S * mu0).mean(-1)
    x["b"], x["zcols"] = SB * (ts ** 4).mean(-1), (r.ps.mean(-1), r.t.mean(-1), r.q.mean(-1), ts.mean(-1))
    # the averaging used by the annual estimate, on this state: one column of zonal means per row
    x["olr_cs_zm"] = radiation(binary, [column(run, r.ps[j].mean(), r.t[:, j].mean(-1), r.q[:, j].mean(-1), ts[j].mean(), 0.07, 0, 0.5)
                                        for j in range(nlat)])[0]
    return x


def humidity(run, t, rh, ps, pw):
    """Specific humidity with the vapour column pw: the profile rh scaled by one factor at sigma > 0.1, never above saturation."""
    qs, lo, hi = qsat(t, run.sig * ps), 0.1, 10.0
    for _ in range(40):
        k = np.sqrt(lo * hi)
        q = np.where(run.sig > 0.1, np.minimum(k * rh, 1.0), rh) * qs
        lo, hi = (k, hi) if ps * (run.dsig * q).sum() / run.g < pw else (lo, k)
    return q


def clear_months(run, binary):
    """Estimate of the monthly clear-sky OLR and ASR per row, one column per row and month: T = the window's
    zonal mean plus the month's anomaly, the vapour column of the month, relative humidity shaped as in the restarts."""
    s, S, eps = run.sig, run.meta["config"]["orbit"]["instellation"], np.radians(run.eps)
    rh0 = np.mean([x.q.mean(-1) / qsat(x.t, s[:, None, None] * x.ps).mean(-1) for x in (run.r0, run.r1)], 0)
    rh0 = np.minimum(0.5 * (rh0 + rh0[:, ::-1]), 1.0)  # spring and autumn, both hemispheres
    lw, sw, idx = [], [], []
    for m in range(12):
        # anomaly: tas at the surface, T850 from 0.85 to 0.2, then to zero at the top
        da, d8 = run.mon["tas"][m] - run.ann["tas"], run.mon["t850"][m] - run.ann["t850"]
        for j in range(run.lat.size):
            t = run.tz[:, j] + np.interp(s, [0.05, 0.2, 0.85, 1.0], [0.0, d8[j], d8[j], da[j]])
            q = humidity(run, t, rh0[:, j], run.ps[j], run.mon["pw"][m, j])
            alb = surface_albedo(run, run.mon["sic"][m, j])
            ts = (run.mon["b"][m, j] / SB) ** 0.25
            lw.append(column(run, run.ps[j], t, q, ts, alb, 0.0, 0.5))
            for d in (0.25, 0.75):
                dec = np.arcsin(np.sin(eps) * np.sin(2 * np.pi * (m + d) / 12))
                x = -np.tan(np.radians(run.lat[j])) * np.tan(dec)
                h0 = np.arccos(np.clip(x, -1, 1))
                if h0 < 1e-6:
                    continue
                for h in (np.arange(8) + 0.5) / 8 * h0:
                    mu = np.sin(np.radians(run.lat[j])) * np.sin(dec) + np.cos(np.radians(run.lat[j])) * np.cos(dec) * np.cos(h)
                    if mu > 0:
                        sw.append(column(run, run.ps[j], t, q, ts, alb, S * mu, mu))
                        idx.append((m, j, S * mu * h0))
    olr = radiation(binary, lw)[0].reshape(12, -1)
    up = radiation(binary, sw)[1]
    num, den = np.zeros_like(olr), np.zeros_like(olr)
    for (m, j, wt), u, c in zip(idx, up, sw):
        num[m, j] += u / c["s0"] * wt
        den[m, j] += wt
    return olr, run.mon["rsdt"] * (1 - np.where(den > 0, num / np.where(den > 0, den, 1), 0))


def humidity_swap(run, binary):
    """Clear-sky OLR of the equator (0-10) and the poles (80-90) with the other's relative humidity at unchanged temperature:
    zonal-mean columns of the two restart states (equinoxes). Also the relative humidity of the column by row (sigma > 0.2)."""
    out, crh = [], []
    k = run.sig > 0.2
    for r in (run.r0, run.r1):
        ps, t, q = r.ps.mean(-1), r.t.mean(-1), r.q.mean(-1)
        qs = qsat(r.t, run.sig[:, None, None] * r.ps).mean(-1)
        rh = q / qs
        crh.append((q * run.dsig[:, None])[k].sum(0) / (qs * run.dsig[:, None])[k].sum(0))
        for b, o in ((BANDS[0], BANDS[-1]), (BANDS[-1], BANDS[0])):
            js = [j for j in range(run.lat.size) if b[0] <= abs(run.lat[j]) < b[1]]
            w = run.w[js] / run.w[js].sum()
            for x in (rh, np.repeat(band(rh, run.lat, run.w, *o)[:, None], run.lat.size, 1)):
                ts = emit_t(run, r)[0].mean(-1)
                out.append(radiation(binary, [column(run, ps[j], t[:, j], (x * qs)[:, j], ts[j], .07, 0, .5) for j in js])[0] @ w)
    a, b = np.array(out).reshape(2, 4).mean(0), np.mean(crh, 0)
    return {"eq": (a[0], a[1]), "pole": (a[2], a[3])}, b


# ------------------------------------------------------------------ report
def account(run, src, lo=(0, 10), hi=(80, 90)):
    """Pole - equator difference of sigma Ts^4 and its terms, exact (S and albedo with mid-point weights)."""
    x = {k: (band(v, run.lat, run.w, *lo), band(v, run.lat, run.w, *hi)) for k, v in src.items()}
    d = {k: v[1] - v[0] for k, v in x.items()}
    al = [1 - x["asr"][i] / x["rsdt"][i] for i in (0, 1)]
    out = {"dB": d["b"], "insolation": d["rsdt"] * (1 - np.mean(al)), "albedo": -np.mean(x["rsdt"]) * (al[1] - al[0]),
           "C": -d["n"], "G": d["g"]}
    t = [(x["b"][i] / SB) ** 0.25 for i in (0, 1)]
    out["K_per_Wm2"] = (t[1] - t[0]) / d["b"]
    return out


def fold(run, x, lo, hi):
    """Monthly band mean of both hemispheres in the local calendar (month 1 begins at the local spring equinox)."""
    m = (abs(run.lat) >= lo) & (abs(run.lat) < hi)
    n, s = m & (run.lat > 0), m & (run.lat < 0)
    return 0.5 * ((x[:, n] @ run.w[n]) / run.w[n].sum() + np.roll((x[:, s] @ run.w[s]) / run.w[s].sum(), -6))


def self_test():
    mu, w = np.polynomial.legendre.leggauss(32)
    mu, w = mu[::-1], w[::-1]
    F = transport(3 * mu * mu - 1, w, 1.0)  # source 3x^2 - 1 -> 2 pi (x^3 - x), max 2.4; 0.0056 is the 32-row error (falls as n^-2)
    e = np.concatenate([[-1], np.cumsum(w[::-1]) - 1])
    assert abs(F - 2 * np.pi * (e ** 3 - e)).max() < 6e-3 and abs(F[-1]) < 1e-12
    edges = np.arange(13) * 2 * np.pi / 12
    f = lambda t: np.sin(t) + 0.3 * np.cos(3 * t)  # noqa: E731
    fi = lambda t: -np.cos(t) + 0.1 * np.sin(3 * t)  # noqa: E731
    mean = np.diff(fi(edges)) / (np.pi / 6)
    assert abs(ddt(mean[:, None], 2 * np.pi)[:, 0] - np.diff(f(edges)) / (np.pi / 6)).max() < 1e-12
    lat = np.degrees(np.arcsin(mu))
    assert abs(sum(band(lat ** 2, lat, w, *b) * w[(abs(lat) >= b[0]) & (abs(lat) < b[1])].sum() for b in BANDS) - (lat ** 2 * w).sum()) < 1e-9
    c = np.zeros(253, complex)
    c[0], c[22] = np.sqrt(2) * 5, 0.5  # l = m = 0: the mean 5; l = m = 1: sqrt(3)/2 cos(lat) cos(lon)
    g = synth(c, 21, mu, 64)
    assert abs(g - (5 + np.sqrt(3) / 2 * np.cos(np.radians(lat))[:, None] * np.cos(np.arange(64) * np.pi / 32))).max() < 1e-12
    r = type("R", (), {"lat": lat, "w": w})()
    s = {"rsdt": 400 - 100 * mu ** 2, "asr": 250 - 50 * mu ** 2, "olr": 230 - 0 * mu, "b": 400 - 80 * mu ** 2}
    s.update(n=s["asr"] - s["olr"], g=s["b"] - s["olr"])
    a = account(r, s)
    assert abs(a["dB"] - a["insolation"] - a["albedo"] - a["C"] - a["G"]) < 1e-9
    assert [before(Path("a") / x).name for x in ("X", "X_c1", "X_c7", "X_c10")] == ["X", "X", "X_c6", "X_c9"]
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", metavar="EPS=RUN")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--bin")
    ap.add_argument("--csv", help="table of rows and bands, annual and monthly")
    ap.add_argument("--fig", help="four panels; needs --bin and runs above 45 deg")
    ap.add_argument("--unsettled", type=float, nargs="*", metavar="EPS",
                    help="runs that failed tools/equilibrium.py, labelled everywhere; without the option the state is given as unknown")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    runs = [Run(float(e), p) for e, p in (x.split("=", 1) for x in a.runs)]
    names = [f"{lo}-{hi}" for lo, hi in BANDS]
    rows = []
    for r in runs:
        B = lambda x: [band(x, r.lat, r.w, *b) for b in BANDS]  # noqa: E731
        line = lambda n, x, f="8.2f": print(f"  {n:<26}" + "".join(f"{v:{f}} " for v in x))  # noqa: E731
        r.label = " (EQUILIBRIUM UNKNOWN)" if a.unsettled is None else " (NOT EQUILIBRATED)" if r.eps in a.unsettled else ""
        print(f"\n=== obliquity {r.eps:g}{r.label}  {r.path}")
        print("  global means:", {v: round(float(r.gm(r.ann[v])), 3) for v in ("ts", "rsdt", "asr", "olr", "n", "b", "g", "clt", "pw")})
        r.load_restarts()
        A = r.ann
        cs = None
        if r.r0 is not None:
            r.annual_budget()
            print("  global budget [W m-2]:", {k: round(float(v), 4) for k, v in r.glob.items()},
                  f"| transport left at the north pole {r.F[-1] / 1e15:+.4f} PW")
            i, k = r.F.argmin(), r.F.argmax()
            print(f"  transport extremes {r.F[i] / 1e15:+.2f} PW at {r.edge[i]:.1f}, {r.F[k] / 1e15:+.2f} PW at {r.edge[k]:.1f}")
        r.monthly_budget()
        if r.diag["time_s"].size > 100:  # daily rows: the true global storage by month against the monthly formulas
            t, e = r.diag["time_s"], (r.diag["energy"] + r.diag["latent_energy"], r.diag["surface_energy"])
            te = np.arange(t[0] // r.year * r.year, t[-1] + 1, r.year / 12)[-109:]
            for n, x, y in (("air", e[0], r.gm(r.air_m)), ("slab", e[1], r.gm(r.slab_m))):
                z = (np.diff(np.interp(te, t, x)) / (r.year / 12) / r.area).reshape(-1, 12).mean(0)
                print(f"  global {n} storage by month, true / formula:", " ".join(f"{u:+.1f}/{v:+.1f}" for u, v in zip(z, y)))
        D = r.diag["time_s"] > 0
        print(f"  daily global means: olr {r.diag['olr'][D].mean():.2f} asr {r.diag['asr'][D].mean():.2f} olr_cs {r.diag['olr_cs'][D].mean():.2f}"
              f" asr_cs {r.diag['asr_cs'][D].mean():.2f} rlus {r.diag['rlus'][D].mean():.2f}" if r.diag["time_s"].size > 100 else "  (no daily rows)")
        snap = []
        if a.bin and r.r0 is not None:
            for x in (r.r0, r.r1):
                snap.append(snapshot(r, x, a.bin))
            d = r.diag[-1]
            print("  last state, offline / diagnostics.csv:", " ".join(f"{k} {r.gm(snap[1][k]):.2f}/{d[k]:.2f}" for k in ("olr", "asr", "olr_cs", "asr_cs")))
            olr_cs, asr_cs = clear_months(r, a.bin)
            cs = {"olr_cs": olr_cs.mean(0), "asr_cs": asr_cs.mean(0)}
            print(f"  clear-sky estimate, global: olr_cs {r.gm(cs['olr_cs']):.2f} asr_cs {r.gm(cs['asr_cs']):.2f}", end="")
            # one zonal-mean column emits less than the row's columns do: add the difference measured on the two restarts
            fix = 0.5 * sum(x["olr_cs"] - x["olr_cs_zm"] for x in snap)
            olr_cs = olr_cs + fix
            cs["olr_cs"] = cs["olr_cs"] + fix
            print(f"; olr_cs with the zonal-averaging correction {r.gm(cs['olr_cs']):.2f}")
            mm = ((r.diag["time_s"] - 1) % r.year / (r.year / 12)).astype(int)
            for k, x in (("olr_cs", olr_cs), ("asr_cs", asr_cs)):
                d = r.gm(x) - np.array([r.diag[k][mm == m].mean() for m in range(12)])
                print(f"    {k} by month against the daily rows: rms {np.sqrt((d ** 2).mean()):.2f}, largest {abs(d).max():.2f} W m-2")
        print("  " + " " * 26 + "".join(f"{n:>8} " for n in names))
        for n, v in (("T_s [K]", "ts"), ("insolation", "rsdt"), ("ASR", "asr"), ("OLR", "olr"), ("N", "n"), ("sigma Ts^4", "b"), ("G", "g"),
                     ("vapour [kg m-2]", "pw"), ("T850 [K]", "t850")):
            line(n, B(A[v]))
        line("albedo", [1 - x / y for x, y in zip(B(A["asr"]), B(A["rsdt"]))], "8.3f")
        line("cloud cover", B(A["clt"]), "8.3f")
        line("P [mm/day]", [86400 * x for x in B(A["precip"])])
        line("E [mm/day]", [86400 * x for x in B(A["evap"])])
        if r.r0 is not None:
            line("storage", B(r.sto))
            line("air brings (C, corrected)", B(r.conv))
            line("  latent part", B(r.latc))
            line("  dry part", B(r.conv - r.latc))
            line("edges [deg]", [np.interp(x, r.edge, r.edge) for x in (10, 30, 45, 60, 80)])
            for n, F in (("transport N edge [PW]", r.F), ("  latent", r.FL), ("  dry", r.F - r.FL)):
                sy = 0.5 * (F - F[::-1])
                line(n + " (N-S mean)", [np.interp(x, r.edge, sy) / 1e15 for x in (10, 30, 45, 60, 80)])
            sy = 0.5 * (r.Feddy - r.Feddy[::-1])
            line("  eddy dry", [np.interp(x, r.lat[::-1], sy[::-1]) / 1e15 for x in (10, 30, 45, 60, 80)])
        if cs:
            cs["cre_sw"], cs["cre_lw"] = A["asr"] - cs["asr_cs"], cs["olr_cs"] - A["olr"]
            cs["g_cs"] = A["b"] - cs["olr_cs"]
            for k in ("olr_cs", "asr_cs", "g_cs", "cre_sw", "cre_lw"):
                line(k + " (estimate)", B(cs[k]))
            line("clear albedo (estimate)", [1 - x / y for x, y in zip(B(cs["asr_cs"]), B(A["rsdt"]))], "8.3f")
            sw, crh = humidity_swap(r, a.bin)
            line("column RH, restarts", B(crh), "8.3f")
            print("  clear OLR own / other's rel. humidity:", {k: tuple(round(float(y), 1) for y in v) for k, v in sw.items()})
            for n, k in (("snapshot S", "s"), ("snapshot OLR", "olr"), ("snapshot OLR clear", "olr_cs"), ("  same, zonal-mean column", "olr_cs_zm"),
                         ("snapshot ASR", "asr"), ("snapshot ASR clear", "asr_cs"), ("snapshot sigma Ts^4", "b")):
                line(n, B(0.5 * (snap[0][k] + snap[1][k])))
            line("clear OLR est., months 12, 1", B(0.5 * (olr_cs[0] + olr_cs[11])))
        ac = account(r, A)
        print("  pole - equator, sigma Ts^4:", {k: round(float(v), 4 if k == "K_per_Wm2" else 2) for k, v in ac.items()})
        if cs:
            z = {k: band(cs[k], r.lat, r.w, 80, 90) - band(cs[k], r.lat, r.w, 0, 10) for k in ("g_cs", "cre_lw", "cre_sw", "asr_cs")}
            print("    of which:", {k: round(float(v), 2) for k, v in z.items()})
            # what the temperature difference has to balance: OLR changes by a temperature part, a humidity part (the swap,
            # both ways, equinox states) and the clouds' longwave part, and must equal ASR + C
            z["C"] = ac["C"]
            z["rh"] = 0.5 * ((sw["eq"][0] - sw["eq"][1]) + (sw["pole"][1] - sw["pole"][0]))
            r.push = [("sunlight, clear sky", z["asr_cs"]), ("clouds, shortwave", z["cre_sw"]), ("heat transport", z["C"]),
                      ("rel. humidity", z["rh"]), ("clouds, longwave", z["cre_lw"])]
            print("    pushes on the pole - equator difference [W m-2]:", ", ".join(f"{k} {v:+.1f}" for k, v in r.push),
                  f"; sum {sum(v for _, v in r.push):+.1f}; clear-sky OLR change by temperature alone at the equinoxes "
                  f"{sw['pole'][1] - sw['eq'][0]:+.1f} / {sw['pole'][0] - sw['eq'][1]:+.1f}")
        for b in ((0, 10), (80, 90)):
            print(f"  months from the local spring equinox, {b[0]}-{b[1]}:")
            M = r.mon
            for n, x, f in (("T_s", M["ts"], "7.1f"), ("insolation", M["rsdt"], "7.1f"), ("ASR", M["asr"], "7.1f"), ("OLR", M["olr"], "7.1f"),
                            ("slab storage", r.slab_m, "7.1f"), ("air storage", r.air_m, "7.1f"), ("air brings", r.conv_m, "7.1f"),
                            ("L(P-E)", L * (M["precip"] - M["evap"]), "7.1f"), ("G", M["g"], "7.1f"), ("vapour", M["pw"], "7.1f"),
                            ("cloud", M["clt"], "7.2f"), ("T_s - T850", M["ts"] - M["t850"], "7.1f")) + (
                                (("CRE LW est.", olr_cs - M["olr"], "7.1f"), ("CRE SW est.", M["asr"] - asr_cs, "7.1f")) if cs else ()):
                y = fold(r, x, *b)
                print(f"    {n:<14}" + "".join(f"{v:{f}}" for v in y) + f" | {y.mean():{f}}")
        if r.r0 is not None and not r.ice.any():
            Fm = np.array([transport(-(c - r.gm(c)), r.w, r.a) for c in r.conv_m])
            k = np.unravel_index(abs(Fm).argmax(), Fm.shape)
            print(f"  monthly transport: global mean left {np.round([r.gm(c) for c in r.conv_m], 1)} W m-2 (removed); largest {Fm[k] / 1e15:+.1f} PW, month {k[0] + 1}, {r.edge[k[1]]:.0f} deg")
            for m in (2, 3):
                print(f"    month {m + 1}: " + " ".join(f"{x}:{np.interp(x, r.edge, Fm[m]) / 1e15:+.1f}" for x in (-45, -20, 0, 8, 14, 20, 45, 64)))
        r.cs, r.csm = cs, (olr_cs, asr_cs) if cs else None
        if a.csv:
            f = {"insolation": "rsdt", "asr": "asr", "olr": "olr", "net": "n", "greenhouse": "g", "t_s": "ts", "vapour": "pw", "cloud": "clt", "precip": "precip",
                 "evap": "evap", "ice_cover": "sic"}
            zones = [("row %.2f" % r.lat[j], [j]) for j in range(r.lat.size)] + [("band %d-%d" % b, np.flatnonzero((abs(r.lat) >= b[0]) & (abs(r.lat) < b[1]))) for b in BANDS]
            for n, js in zones:
                b = None if len(js) == 1 else [z for z in BANDS if n == "band %d-%d" % z][0]

                def mean(x, m=None):
                    """Annual row (m None) or month m: rows in the calendar month, bands in the local month (fold)."""
                    if m is None:
                        return float((x[js] * r.w[js]).sum() / r.w[js].sum())
                    return float(x[m, js[0]] if b is None else fold(r, x, *b)[m])  # noqa: B023
                none = np.full(r.lat.size, np.nan)
                for m in range(13):
                    src, i = (A, None) if m == 0 else (r.mon, m - 1)
                    x = {k: mean(src[v], i) for k, v in f.items()}
                    x["precip"], x["evap"] = 86400 * x["precip"], 86400 * x["evap"]
                    x["albedo"] = 1 - x["asr"] / x["insolation"] if x["insolation"] > 1 else float("nan")
                    x["storage"] = mean(getattr(r, "sto", none), None) if m == 0 else mean(r.slab_m + r.air_m, i)
                    x["air_brings"] = mean(getattr(r, "conv", none), None) if m == 0 else mean(r.conv_m, i)
                    x["latent_brings"] = mean(getattr(r, "latc", none), None) if m == 0 else mean(L * (r.mon["precip"] - r.mon["evap"]), i)
                    x["edge_transport_PW"] = r.F[r.lat.size - js[0]] / 1e15 if m == 0 and b is None and r.r0 is not None else float("nan")
                    rows.append({"obliquity": r.eps, "equilibrated": "unknown" if a.unsettled is None else "no" if r.label else "yes", "zone": n, "month_from": "" if m == 0 else "northern spring equinox" if b is None else "local spring equinox", "month": m or "year", **{k: f"{v:.4g}" if abs(v) < 1 else f"{v:.2f}" for k, v in x.items()}})
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            wr = csv.DictWriter(fh, rows[0].keys(), lineterminator="\n")
            wr.writeheader()
            wr.writerows(rows)
    if a.fig:
        figure(runs, a.fig)


def figure(runs, png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, grey = "#191919", "#666666"
    plt.rcParams.update({"text.color": ink, "axes.labelcolor": ink, "xtick.color": grey, "ytick.color": grey, "axes.edgecolor": "#bbbbbb",
                         "axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left"})
    blues = ["#84b9f3", "#519ced", "#257de0", "#1757ac", "#0e3d7e"]
    tag = lambda r: f"{r.eps:g}°" + r.label.lower()  # noqa: E731
    f, ax = plt.subplots(2, 2, figsize=(12.5, 8.6), constrained_layout=True)
    p = ax[0, 0]
    for r, c, ls in zip(runs, blues, (":", (0, (6, 2)), "-", "-", "-")):
        p.plot(r.edge, r.F / 1e15, color=c, lw=2, ls=ls, label=tag(r))
    p.axhline(0, color="#bbbbbb", lw=0.8)
    p.set(title="a  Annual heat transport of the air", xlabel="latitude [°]", ylabel="northward [PW]", xticks=range(-90, 91, 30))
    p.legend(frameon=False, title="obliquity")
    p, hi = ax[0, 1], [r for r in runs if r.eps > 45]
    for i, (r, c) in enumerate(zip(hi, ("#84b9f3", "#257de0", "#0e3d7e"))):
        x = np.arange(5) + 0.27 * (i - 1)
        y = [v for _, v in r.push]
        p.bar(x, y, 0.24, color=c, label=tag(r))
        for u, v in zip(x, y):
            p.annotate(f"{v:+.0f}", (u, v), (0, 3 if v >= 0 else -11), textcoords="offset points", ha="center", fontsize=8)
    p.axhline(0, color="#bbbbbb", lw=0.8)
    p.set_xticks(range(5), [k.replace(", ", ",\n").replace(" ", "\n", 1) if k[0] in "hr" else k.replace(", ", ",\n") for k, _ in hi[0].push])
    p.margins(y=0.1)
    p.set(title="b  What favours warm poles (+) or a warm equator (−): poles minus equator", ylabel="W m⁻²")
    p.legend(frameon=False, title="obliquity")
    r = min(runs, key=lambda r: abs(r.eps - 54))
    for p, b, n in ((ax[1, 0], (0, 10), "c  Equator, 0–10°"), (ax[1, 1], (80, 90), "d  Poles, 80–90°")):
        for k, x, c in (("absorbed sunlight", r.mon["asr"], "#257de0"), ("emitted longwave", r.mon["olr"], "#f47230"),
                        ("clouds, longwave (estimate)", r.csm[0] - r.mon["olr"], "#00b894"), ("clouds, shortwave (estimate)", r.mon["asr"] - r.csm[1], "#f2a600")):
            p.plot(np.arange(12) + 0.5, fold(r, x, *b), "o-", color=c, lw=2, ms=4, label=k)
        p.axhline(0, color="#bbbbbb", lw=0.8)
        p.set(title=f"{n}, by month, obliquity {tag(r)}", xlabel="months after the local spring equinox", ylabel="W m⁻²", xticks=range(0, 13, 3), ylim=(-250, 820))
        p.legend(frameon=False)
    f.savefig(png, dpi=95)


if __name__ == "__main__":
    main()
