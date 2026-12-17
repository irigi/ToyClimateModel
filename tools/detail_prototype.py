"""Prototype of drawn fine detail that keeps the model's numbers (docs/plans/fine-detail.md).

Takes one moment of a run's weather stream (total cloud cover, precipitation, 850 hPa wind) and
draws clouds and rain on a grid `--sub` times finer, so that
  - the area mean of the drawn cloud and rain over every model cell is the model's value,
  - rain falls only where cloud is drawn (both come from one hidden pattern),
  - the pattern drifts with the model's wind and changes smoothly in time,
  - the same world, seed and time always give the same picture.
The detail is invented. It carries no information that the model does not have.

Usage: python3 tools/detail_prototype.py <run> --step 1086 [--sub 8] [--png out.png]
       [--box lat0 lat1 lon0 lon1] [--check]
"""
import argparse
import json
import pathlib

import numpy as np

A_EARTH = 6.371e6
DAY = 86400.0
H = 0.6  # amplitude ~ L^H; 1/3 (a k^(-5/3) spectrum) looks too grainy (illustration)
L0 = 4.0  # longest drawn wavelength, in model cells
TAU0 = 1.0 * DAY  # lifetime of a pattern 1000 km across; shorter ~ L^(2/3)
RAIN_SHARE = 0.4  # largest share of the cloudy area that rains (illustration, not calibrated)
THICK = 80.0  # ASSUMED in-cloud water [g/m2]: the weather stream has no cloud water yet
RAIN_FULL = 20.0  # cell-mean rain [mm/day] at which that share is reached


class Weather:
    """The weather stream of a run (SPEC.md P9 V1): fields at 6-hour steps."""

    def __init__(self, run):
        self.dir = pathlib.Path(run) / "weather"
        meta = json.loads((self.dir / "weather.json").read_text())
        self.fields = {f["name"]: f for f in meta["fields"]}
        self.every, self.nlat, self.nlon = meta["every_s"], meta["nlat"], meta["nlon"]
        self.files = sorted(p.name for p in (self.dir / "clt").iterdir())
        sizes = [np.load(self.dir / "clt" / f, mmap_mode="r").shape[0] for f in self.files]
        self.start = np.concatenate([[0], np.cumsum(sizes)])

    def at(self, name, time):
        """Field at `time` [s from the start of the stream], linear between stored steps."""
        x = np.clip(time / self.every, 0, self.start[-1] - 1)
        i = min(int(x), self.start[-1] - 2)
        a, b = self._step(name, i), self._step(name, i + 1)
        return a + (b - a) * (x - i)

    def _step(self, name, i):
        k = np.searchsorted(self.start, i, side="right") - 1
        raw = np.load(self.dir / name / self.files[k], mmap_mode="r")[i - self.start[k]]
        f = self.fields[name]
        return raw.astype("f8") / f["scale"] + f["offset"]


class Grid:
    """Model cells (rows north to south) and equal-area points inside them."""

    def __init__(self, nlat, nlon, sub):
        x, w = np.polynomial.legendre.leggauss(nlat)
        self.mu, self.nlat, self.nlon, self.sub = x[::-1], nlat, nlon, sub
        edges = np.concatenate([[1.0], 1.0 - np.cumsum(w[::-1])])
        s = (np.arange(sub) + 0.5) / sub
        self.fine_mu = np.concatenate([edges[j] + (edges[j + 1] - edges[j]) * s for j in range(nlat)])
        self.fine_lon = (np.arange(nlon * sub) + 0.5) / sub * (2 * np.pi / nlon) - np.pi / nlon
        # interpolation in row index and longitude
        rows = np.interp(-self.fine_mu, -self.mu, np.arange(nlat))
        self.j0 = np.minimum(rows.astype(int), nlat - 2)
        self.wj = (rows - self.j0)[:, None]
        col = self.fine_lon / (2 * np.pi / nlon)
        self.i0 = np.floor(col).astype(int)
        self.wi = (col - self.i0)[None, :]

    def smooth(self, f):
        a, b = self.i0 % self.nlon, (self.i0 + 1) % self.nlon
        g = f[:, a] * (1 - self.wi) + f[:, b] * self.wi
        return g[self.j0] * (1 - self.wj) + g[self.j0 + 1] * self.wj

    def mean(self, f):
        return f.reshape(self.nlat, self.sub, self.nlon, self.sub).mean((1, 3))

    def spread(self, f):
        return np.repeat(np.repeat(f, self.sub, 0), self.sub, 1)


def noise3(p, seed):
    """Value noise on an integer lattice, about zero mean; deterministic in (p, seed)."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        q = i + d
        h = (q[..., 0] * 73856093 ^ q[..., 1] * 19349663 ^ q[..., 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
        h = ((h ^ h >> 15) * 0x2C1B3C6D) & 0xFFFFFFFF
        h = ((h ^ h >> 12) * 0x297A2D39) & 0xFFFFFFFF
        h ^= h >> 15
        out = out + np.prod(np.where(d == 1, f, 1 - f), -1) * (h / 2**31 - 1.0)
    return out


def pattern(grid, u, v, time, seed):
    """The hidden pattern g(x, t): octaves of noise, each carried by the wind for its lifetime.

    Each octave is the sum of two copies half a lifetime apart. A copy is carried by the wind
    from its birth and faded in and out by sin(pi a), a = age / lifetime; the weights of the two
    are sin and cos, so the variance is constant and no copy is sheared for long.
    """
    mu, lon = np.meshgrid(grid.fine_mu, grid.fine_lon, indexing="ij")
    cos = np.sqrt(1 - mu**2)
    r = np.stack([cos * np.cos(lon), cos * np.sin(lon), mu], -1)
    east = np.stack([-np.sin(lon), np.cos(lon), 0 * lon], -1)
    north = np.cross(r, east)
    vel = (grid.smooth(u)[..., None] * east + grid.smooth(v)[..., None] * north) / A_EARTH
    cell = np.pi / grid.nlat
    g, var, wave = 0.0, 0.0, L0 * cell
    octave = 0
    while wave > 1.9 * cell / grid.sub:
        amp = wave**H
        tau = TAU0 * (wave * A_EARTH / 1e6) ** (2 / 3)
        for copy in (0, 1):
            x = time / tau + 0.5 * copy
            birth, age = np.floor(x), x - np.floor(x)
            p = r - vel * ((age - 0.5) * tau)
            p /= np.linalg.norm(p, axis=-1, keepdims=True)
            s = int(birth) * 4 + copy + 1009 * octave + seed
            g = g + amp * np.sin(np.pi * age) * noise3(p * (2 / wave) + 17.3 * octave, s)
        var += amp**2
        wave /= 2
        octave += 1
    return g / np.sqrt(var)


def storms(grid, w, time):
    """The model's own warm-core tropical lows: (lat mu, lon, depth [hPa], radius [rad], spin)."""
    psl, t, u, v = (w.at(n, time) for n in ("psl", "t250", "u850", "v850"))
    box = lambda f, n: sum(np.roll(np.roll(f, i, 0), j, 1) for i in range(-n, n + 1) for j in range(-n, n + 1)) / (2 * n + 1) ** 2
    low, warm = (box(psl, 3) - psl) / 100, t - box(t, 3)
    out = []
    dlon = 2 * np.pi / grid.nlon
    for j, i in zip(*np.nonzero((low > 8) & (abs(grid.mu)[:, None] < 0.5) & (abs(grid.mu)[:, None] > 0.07))):
        jj, ii = np.arange(j - 1, j + 2), np.arange(i - 1, i + 2) % grid.nlon
        if psl[j, i] > psl[np.ix_(jj, ii)].min() or warm[np.ix_(jj, ii)].max() < 2:
            continue
        # centre: mean position weighted by the depth, so that it moves smoothly between cells
        k = np.maximum(low[np.ix_(jj, ii)], 0) ** 2
        mu = (k * grid.mu[jj][:, None]).sum() / k.sum()
        lon = (k * (np.arange(i - 1, i + 2) * dlon)[None, :]).sum() / k.sum()
        spin = np.sign((v[j, (i + 1) % grid.nlon] - v[j, i - 1]) - (u[j - 1, i] - u[j + 1, i]))
        out.append((mu, lon, low[j, i], 1.6 * np.pi / grid.nlat, spin))
    return out


def swirl(grid, g, found, time):
    """Replace the pattern near each storm by a spiral with an eye, turning with the storm."""
    mu, lon = np.meshgrid(grid.fine_mu, grid.fine_lon, indexing="ij")
    phi = np.arcsin(mu)
    for m0, l0, depth, size, spin in found:
        p0 = np.arcsin(m0)
        dx = (np.mod(lon - l0 + np.pi, 2 * np.pi) - np.pi) * np.cos(p0)
        dy = phi - p0
        r, th = np.hypot(dx, dy) / size + 1e-9, np.arctan2(dy, dx)
        arms = np.cos(2 * (th * spin + 2.2 * np.log(r + 0.05) - 2 * np.pi * time / DAY))
        s = 0.9 * np.exp(-r**2) + 0.55 * arms * np.exp(-((r - 0.9) / 0.6) ** 2) - 2.5 * np.exp(-((r / 0.07) ** 2))
        k = np.clip(depth / 15, 0, 1) * np.exp(-((r / 1.5) ** 4))
        g = g * (1 - 0.65 * k) + s * k
    return g


def fit_shift(grid, shape, target, lo=-2.0, hi=2.0, n=40, gain=0.8):
    """Cell shifts d with mean(shape(smooth(d))) close to target (damped fixed-point steps; the
    shifts are interpolated, so neighbours interact). What remains is closed by `close`."""
    d = np.zeros_like(target)
    for _ in range(n):
        d = np.clip(d + gain * (target - grid.mean(shape(grid.smooth(d)))), lo, hi)
    return d


def fit_factor(grid, f, target, n=40):
    """f times a factor that varies smoothly between cells, with cell means close to target."""
    k = np.where(target > 0, 1.0, 0.0)
    for _ in range(n):
        m = grid.mean(f * grid.smooth(k))
        k = np.clip(k * np.where(m > 0, target / np.where(m > 0, m, 1), 1), 0, 1e6)
    return f * grid.smooth(k)


def close(grid, f, target, upper=None):
    """Make cell means exact: scale down, or fill towards `upper` (1 for cover)."""
    m = grid.mean(f)
    if upper is None:
        k = np.where(m > 0, target / np.where(m > 0, m, 1), 0)
        return np.where(grid.spread(m > 0), f * grid.spread(k), grid.spread(target))
    down = np.where(m > 0, np.minimum(target / np.where(m > 0, m, 1), 1), 0)
    up = np.where(m < upper, np.maximum((target - m) / np.where(m < upper, upper - m, 1), 0), 0)
    return f * grid.spread(down) + (upper - f * grid.spread(down)) * grid.spread(up)


def draw(grid, w, time, seed=1):
    clt = np.clip(w.at("clt", time), 0, 1)
    rain = np.maximum(w.at("precip", time) * DAY, 0)  # mm/day
    g = pattern(grid, w.at("u850", time), w.at("v850", time), time, seed)

    found = storms(grid, w, time)
    g = swirl(grid, g, found, time)

    def cloud(d, soft=0.25):
        return np.clip((g + d) / soft + 0.5, 0, 1)

    d = fit_shift(grid, cloud, clt)
    c_first = cloud(grid.smooth(d))
    c = close(grid, c_first, clt, upper=1.0)
    # rain: the same pattern above a higher threshold, so always inside the cloud; the share of
    # the cloudy area that rains grows with the cell's rain rate; a weak drizzle term follows
    # the pattern, so that every cloudy cell can carry its rain without falling back to a block
    share = clt * RAIN_SHARE * np.clip(rain / RAIN_FULL, 0.05, 1) ** 0.5
    e = np.minimum(fit_shift(grid, lambda x: cloud(x, 0.1), share), d - 0.1)
    core = (np.maximum(g + grid.smooth(e), 0) + 0.01 * np.exp(3 * g)) * c
    r_first = fit_factor(grid, core, rain)
    r = close(grid, r_first, rain)
    # cloud water: thicker where the pattern is strong, same mean over the cell
    water = close(grid, fit_factor(grid, c * np.exp(2.0 * g), clt * THICK), clt * THICK)
    tau = 0.15 * water  # 3 LWP / (2 rho r_e), r_e = 10 um
    bright = c * tau / (tau + 7.7)
    return {"clt": clt, "rain": rain, "g": g, "c": c, "c_first": c_first, "r": r, "r_first": r_first, "bright": bright,
            "storms": found}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--step", type=float, default=1086)
    ap.add_argument("--sub", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--png")
    ap.add_argument("--box", type=float, nargs=4)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    w = Weather(a.run)
    grid = Grid(w.nlat, w.nlon, a.sub)
    f = draw(grid, w, a.step * w.every, a.seed)
    ec = abs(grid.mean(f["c"]) - f["clt"])
    er = abs(grid.mean(f["r"]) - f["rain"]) / np.maximum(f["rain"], 1e-3)
    print(f"cloud: cell-mean error, before closing rms {np.sqrt(((grid.mean(f['c_first'])-f['clt'])**2).mean()):.4f}"
          f", after max {ec.max():.1e}; rain: largest relative error {er.max():.1e}")
    print(f"rain: cell-mean error before closing {abs(grid.mean(f['r_first']) - f['rain']).mean() / f['rain'].mean():.3f} of the mean")
    wet, bare = f["r"] > 0.1, f["c"] < 0.01
    print(f"rain above 0.1 mm/day where cloud < 0.01: {(wet & bare & grid.spread(f['clt'] > 0)).sum()} points in cells "
          f"with cloud, {(wet & bare & grid.spread(f['clt'] <= 0)).sum()} in cells where the model rains without cloud")
    for m0, l0, depth, _, spin in f["storms"]:
        print(f"storm at {np.degrees(np.arcsin(m0)):.1f} N {np.degrees(l0):.1f} E, {depth:.0f} hPa deep, spin {spin:+.0f}")
    print(f"largest rain: cell {f['rain'].max():.0f}, drawn {f['r'].max():.0f} mm/day; pattern mean {f['g'].mean():.3f} sd {f['g'].std():.3f}")
    if a.check:
        again = draw(grid, w, a.step * w.every, a.seed)
        print("repeat identical:", all(np.array_equal(f[k], again[k]) for k in ("c", "r", "bright")))
        for h in (0.05, 0.25, 1, 3, 6, 24):
            b = draw(grid, w, a.step * w.every + h * 3600, a.seed)
            print(f"after {h:5.2f} h: correlation of drawn cloud {np.corrcoef(b['c'].ravel(), f['c'].ravel())[0,1]:.3f}, "
                  f"of model cloud {np.corrcoef(b['clt'].ravel(), f['clt'].ravel())[0,1]:.3f}")
    if a.png:
        figure(grid, f, a)


def figure(grid, f, a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lat, lon = np.degrees(np.arcsin(grid.fine_mu)), np.degrees(grid.fine_lon)
    fig, ax = plt.subplots(3, 3, figsize=(18, 14), constrained_layout=True)
    rain_c = lambda r: np.log10(np.maximum(r, 0.1))
    grid_b = lambda c: c * 0.15 * THICK / (0.15 * THICK + 7.7)
    rows = (("Cloud cover", grid.spread(f["clt"]), grid.smooth(f["clt"]), f["c"], "gray", 0, 1),
            ("Rain (0.1 to 300 mm/day, log)", rain_c(grid.spread(f["rain"])), rain_c(grid.smooth(f["rain"])),
             rain_c(f["r"]), "turbo", -1, 2.5),
            ("Cloud brightness, ASSUMED water", *(grid_b(x) for x in (grid.spread(f["clt"]), grid.smooth(f["clt"]))),
             f["bright"], "gray", 0, 0.9))
    for i, (name, *maps, cmap, lo, hi) in enumerate(rows):
        for j, (kind, m) in enumerate(zip(("model grid", "smoothed", "with drawn detail (invented)"), maps)):
            ax[i, j].pcolormesh(lon, lat, m, cmap=cmap, vmin=lo, vmax=hi, rasterized=True)
            ax[i, j].set_title(f"{name}: {kind}")
            if a.box:
                ax[i, j].set(ylim=a.box[:2], xlim=a.box[2:])
    fig.savefig(a.png, dpi=90)


if __name__ == "__main__":
    main()
