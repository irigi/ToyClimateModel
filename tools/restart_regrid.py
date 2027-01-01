"""Carry a primitive-model restart to another truncation (P10 plan §7 record: one year at T42 from the
T21 slab equilibrium; owner decision on questions 48-52, step 8).

    .venv/bin/python -I tools/restart_regrid.py SRC_RUN TEMPLATE_RUN OUT_RESTART [--dt-src 20min --dt-dst 15min]

SRC_RUN: the finished run (its restart/, meta.json and last `land`, `orog` fields).
TEMPLATE_RUN: a run of the target case (the same case at the new truncation) for one step from its own start;
  it gives every array name and size, the config echo (so the restart's numerics check passes) and the
  physics memory (the clouds of its one step, used by the first radiation call only).
OUT_RESTART: the new restart directory.

What is carried and how (a tool, no physics):
- spectral vorticity, divergence, temperature and ln p_s: the coefficients of every (l, m) with l <= the
  source truncation, copied (exact; the higher ones are zero);
- ln p_s then moved hydrostatically onto the target orography: ln p_s -= g (z_target - z_source) / (R T_1),
  z_source the source orography synthesised on the target grid, T_1 the lowest level's temperature there;
- humidity (grid tracer): bilinear in latitude and longitude;
- surface: ocean and sea-ice fields from the nearest source cell with ocean, land fields (bucket, snow, soil
  temperatures) from the nearest source cell with land, u* bilinear;
- the previous time level is put at t - dt_new by linear interpolation in time between the source's two levels,
  x_prev = x_curr + (dt_new / dt_src) (x_prev_src - x_curr_src), so the leapfrog continues with the new step
  (the model takes its forward first step only at step 0; code review);
- steps scaled by the step-length ratio (the calendar time is kept), the mass target kept, the energy and
  water budgets set to zero (closure counted from the restart).
The transforms follow the model's conventions (spectral/legendre.rs, fft.rs, packing.rs: normalised P without
Condon-Shortley phase, m-major triangular packing, rows north first, longitudes from 0); checked against a model
restart and its ps output to 4e-8 (float32 output).
"""
import argparse
import glob
import json
import pathlib
import re
import shutil

import numpy as np


def gauss(nlat):
    mu, w = np.polynomial.legendre.leggauss(nlat)
    return mu[::-1], w[::-1]


def eps(l, m):
    return np.sqrt((l * l - m * m) / (4.0 * l * l - 1.0)) if l > 0 else 0.0


def legendre(M, mu):
    s = np.sqrt(1 - mu * mu)
    pmm = np.full_like(mu, np.sqrt(0.5))
    out = []
    for m in range(M + 1):
        if m > 0:
            pmm = pmm * np.sqrt((2 * m + 1) / (2.0 * m)) * s
        P = np.zeros((M - m + 1, mu.size))
        P[0] = pmm
        if M > m:
            P[1] = np.sqrt(2 * m + 3.0) * mu * pmm
        for l in range(m + 2, M + 1):
            P[l - m] = (mu * P[l - m - 1] - eps(l - 1, m) * P[l - m - 2]) / eps(l, m)
        out.append(P)
    return out


def offsets(M):
    o, k = [], 0
    for m in range(M + 1):
        o.append(k)
        k += M - m + 1
    return o, k


def synth(c, M, nlat, nlon):
    mu, _ = gauss(nlat)
    P = legendre(M, mu)
    o, _ = offsets(M)
    F = np.zeros((nlat, nlon // 2 + 1), complex)
    for m in range(M + 1):
        F[:, m] = c[o[m]:o[m] + M - m + 1] @ P[m]
    return np.fft.irfft(F, n=nlon, axis=1) * nlon


def analyse(f, M):
    nlat, nlon = f.shape
    mu, w = gauss(nlat)
    P = legendre(M, mu)
    o, n = offsets(M)
    F = np.fft.rfft(f, axis=1) / nlon
    c = np.zeros(n, complex)
    for m in range(M + 1):
        c[o[m]:o[m] + M - m + 1] = P[m] @ (w * F[:, m])
    return c


def embed(c, M1, M2):
    o1, _ = offsets(M1)
    o2, n2 = offsets(M2)
    out = np.zeros(n2, complex)
    for m in range(min(M1, M2) + 1):
        k = min(M1, M2) - m + 1
        out[o2[m]:o2[m] + k] = c[o1[m]:o1[m] + k]
    return out


def read_spec(p):
    a = np.load(p)
    return a[:, 0] + 1j * a[:, 1]


def write_spec(p, c):
    np.save(p, np.stack([c.real, c.imag], axis=1).astype(np.float64))


def unpack(p, n):
    return np.load(p).reshape(-1)[:n].astype(np.float64)


def pack(p, x):
    x = np.asarray(x, np.float64).reshape(-1)
    if x.size % 2:
        x = np.append(x, 0.0)
    np.save(p, x.reshape(-1, 2))


def grid(meta):
    g = meta["grid"]
    return np.asarray(g["lat"]), np.asarray(g["lon"])


def bilinear(f, lat1, lon1, lat2, lon2):
    """f on (lat1 north first, lon1 from 0) to the points of (lat2, lon2)."""
    nlon = lon1.size
    d = lon1[1] - lon1[0]
    x = lon2 / d
    i0 = np.floor(x).astype(int) % nlon
    i1 = (i0 + 1) % nlon
    fx = x - np.floor(x)
    la = lat1[::-1]  # increasing
    j = np.clip(np.searchsorted(la, lat2) - 1, 0, la.size - 2)
    fy = np.clip((lat2 - la[j]) / (la[j + 1] - la[j]), 0.0, 1.0)
    fr = f[::-1]
    a = fr[j][:, i0] * (1 - fx) + fr[j][:, i1] * fx
    b = fr[j + 1][:, i0] * (1 - fx) + fr[j + 1][:, i1] * fx
    return a * (1 - fy)[:, None] + b * fy[:, None]


def unit(lat, lon):
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1).reshape(-1, 3)


def nearest_where(f, ok, x1, x2):
    """For every target point, f at the nearest source point where ok."""
    src = x1[ok.reshape(-1)]
    val = f.reshape(-1)[ok.reshape(-1)]
    out = np.empty(x2.shape[0])
    for s in range(0, x2.shape[0], 2048):
        out[s:s + 2048] = val[np.argmax(x2[s:s + 2048] @ src.T, axis=1)]
    return out


def last_field(run, name):
    fs = sorted(glob.glob(str(run / "fields" / f"{name}_*.npy")))
    if not fs:
        raise SystemExit(f"{run}: no {name} field output (the case must write {name})")
    return np.load(fs[-1]).astype(np.float64)


def dt_seconds(s):
    if isinstance(s, (int, float)):
        return float(s)
    m = re.fullmatch(r"([0-9.]+)\s*(min|h|s)", s)
    return float(m.group(1)) * {"min": 60, "h": 3600, "s": 1}[m.group(2)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src_run")
    ap.add_argument("template_run")
    ap.add_argument("out")
    a = ap.parse_args()
    src, tpl, out = pathlib.Path(a.src_run), pathlib.Path(a.template_run), pathlib.Path(a.out)
    ms, mt = json.load(open(src / "meta.json")), json.load(open(tpl / "meta.json"))
    M1, M2 = ms["truncation"], mt["truncation"]
    lat1, lon1 = grid(ms)
    lat2, lon2 = grid(mt)
    n1, n2 = (lat1.size, lon1.size), (lat2.size, lon2.size)
    pl = mt["planet"]
    rs, rt = src / "restart", tpl / "restart"
    js, jt = json.load(open(rs / "restart.json")), json.load(open(rt / "restart.json"))
    if out.exists():
        raise SystemExit(f"{out} exists")
    out.mkdir(parents=True)
    names = jt["arrays"]
    nlev = sum(1 for n in names if n.startswith("curr_tmp_"))
    done = set()
    dt1 = dt_seconds(js["config"]["dt"])
    dt2 = dt_seconds(jt["config"]["dt"])
    r = dt2 / dt1  # the previous level at t - dt2, linear in time between the source's levels

    # spectral fields
    for kind in ("vor", "div", "tmp"):
        for k in range(nlev):
            c = embed(read_spec(rs / f"curr_{kind}_{k:03d}.npy"), M1, M2)
            p = embed(read_spec(rs / f"prev_{kind}_{k:03d}.npy"), M1, M2)
            write_spec(out / f"curr_{kind}_{k:03d}.npy", c)
            write_spec(out / f"prev_{kind}_{k:03d}.npy", c + r * (p - c))
            done.update({f"curr_{kind}_{k:03d}", f"prev_{kind}_{k:03d}"})
    # ln ps onto the target orography (the same shift for both levels)
    lnps_c = embed(read_spec(rs / "curr_lnps.npy"), M1, M2)
    lnps_p = embed(read_spec(rs / "prev_lnps.npy"), M1, M2)
    lnps = synth(lnps_c, M2, *n2)
    z_src = synth(embed(analyse(last_field(src, "orog"), M1), M1, M2), M2, *n2)
    z_tgt = last_field(tpl, "orog")
    t1 = synth(embed(read_spec(rs / f"curr_tmp_{nlev - 1:03d}.npy"), M1, M2), M2, *n2) + pl["t_ref"]
    lnps_new = lnps - pl["gravity"] * (z_tgt - z_src) / (pl["gas_constant"] * t1)
    c = analyse(lnps_new, M2)
    write_spec(out / "curr_lnps.npy", c)
    write_spec(out / "prev_lnps.npy", c + r * (lnps_p - lnps_c))
    done.update({"curr_lnps", "prev_lnps"})
    # grid tracers
    for n in names:
        mm = re.fullmatch(r"(curr|prev)_gtracer(\d+)_(\d+)", n)
        if mm:
            g = {}
            for lvl in ("curr", "prev"):
                f = unpack(rs / f"{lvl}_gtracer{mm.group(2)}_{mm.group(3)}.npy", n1[0] * n1[1]).reshape(n1)
                g[lvl] = bilinear(f, lat1, lon1, lat2, lon2)
            x = g["curr"] if mm.group(1) == "curr" else g["curr"] + r * (g["prev"] - g["curr"])
            pack(out / f"{n}.npy", np.maximum(x, 0.0))
            done.add(n)
    # surface
    land1, land2 = last_field(src, "land"), last_field(tpl, "land")
    x1, x2 = unit(lat1, lon1), unit(lat2, lon2)
    ocean_f = {"grid_t_ml", "grid_ice_h", "grid_ice_snow", "grid_ice_ts"}
    land_f = {"grid_bucket", "grid_snow"} | {f"grid_soil_t{k}" for k in range(5)}
    for n in names:
        if n in ocean_f or n in land_f or n == "grid_ustar":
            f = unpack(rs / f"{n}.npy", n1[0] * n1[1]).reshape(n1)
            if n == "grid_ustar":
                g = bilinear(f, lat1, lon1, lat2, lon2).reshape(-1)
            else:
                g = nearest_where(f, (land1 < 1.0) if n in ocean_f else (land1 > 0.0), x1, x2)
            pack(out / f"{n}.npy", g)
            done.add(n)
    # physics memory and anything not carried: from the template
    # (what a one-step template keeps of its first step belongs to the template alone)
    names = [n for n in names if n != "first_step"]
    rest = [n for n in names if n not in done]
    for n in rest:
        shutil.copy(rt / f"{n}.npy", out / f"{n}.npy")
    if any(n != "physics_memory" for n in rest):
        print("copied from the template (not carried):", [n for n in rest if n != "physics_memory"])
    # scalars
    sc = dict(js["scalars"])
    steps = sc["steps"] * dt1 / dt2
    if abs(steps - round(steps)) > 1e-9:
        raise SystemExit(f"steps {sc['steps']} x {dt1}/{dt2} is not whole: the calendar time cannot be kept")
    sc["steps"] = float(round(steps))
    for k in list(sc):
        if k.startswith("budget_"):
            sc[k] = 0.0
    json.dump({"arrays": names, "scalars": sc, "config": jt["config"]}, open(out / "restart.json", "w"), indent=2)
    w2 = np.repeat(gauss(n2[0])[1][:, None], n2[1], 1)
    print(f"T{M1} -> T{M2}: {len(names)} arrays; steps {js['scalars']['steps']:.0f} -> {sc['steps']:.0f} "
          f"(day {sc['steps'] * dt2 / 86400:.2f}); orography change rms {np.sqrt(np.mean((z_tgt - z_src) ** 2)):.0f} m, "
          f"max {np.abs(z_tgt - z_src).max():.0f} m; mean p_s {np.sum(w2 * np.exp(lnps)) / w2.sum():.1f} -> "
          f"{np.sum(w2 * np.exp(lnps_new)) / w2.sum():.1f} Pa (mass target kept)")


if __name__ == "__main__":
    main()
