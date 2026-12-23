#!/usr/bin/env python3
"""One loader for the map tools of P8 (SPEC.md 9.4.9): a run folder, its grid, calendar, units,
climatology maps, model orography and land fraction, and the world's fine heightmap.

Usage as a tool (prints what a run has, and what the map tools would miss):
    python tools/world_data.py out/<run> [--data-root DIR]

Used as a module by `tools/downscale.py` and the other map tools:

    from world_data import open_run
    w = open_run("out/q56/t42_gate_x81")
    tas = w.monthly("tas")          # [month][lat][lon], K
    h = w.heightmap()              # fine heightmap, metres, row 0 north, column 0 at 0°E; None for an aquaplanet
    j, k = w.cells_of(*h.shape)    # the model cell of every fine pixel, as the model bins the heightmap

Conventions (SPEC.md §3, §6): the Gaussian grid's row 0 is the northernmost latitude, longitude
starts at 0 and runs east; fine maps are equirectangular with pixel centres, row 0 at the north
edge, column 0 starting at 0°E (as `GaussianGrid::box_average` reads a heightmap).

Read only: nothing here writes into the run folder.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib

import numpy as np

# Units of the fields the map tools read (SPEC.md 9.3.4); others are reported as "?".
UNITS = {
    "tas": "K", "ts": "K", "tos": "K", "t850": "K", "t250": "K",
    "precip": "kg m-2 s-1", "precip_conv": "kg m-2 s-1", "precip_ls": "kg m-2 s-1", "precip_evap": "kg m-2 s-1",
    "prsn": "kg m-2 s-1", "evap": "kg m-2 s-1", "mrro": "kg m-2 s-1",
    "u850": "m s-1", "v850": "m s-1", "uas": "m s-1", "vas": "m s-1", "sfcwind": "m s-1",
    "u250": "m s-1", "v250": "m s-1", "uo": "m s-1", "vo": "m s-1",
    "uo_layer": "m s-1", "vo_layer": "m s-1",
    "ps": "Pa", "psl": "Pa", "snw": "kg m-2", "mrso": "kg m-2", "sic": "1", "clt": "1",
    "pw": "kg m-2", "cape": "J kg-1", "huss": "kg kg-1", "orog": "m", "land": "1",
}


class MissingField(LookupError):
    """A map tool needs a field the run did not save. The message names the field and the run."""


class World:
    """A run folder opened for reading. Attributes:

    - `run`: the folder; `meta`: its meta.json; `config`: the config echo;
    - `lat`, `lon` (radians, Gaussian grid, row 0 north), `weights` (Gaussian weights, sum 2),
      `nlat`, `nlon`;
    - `months` (names), `year_s` (the planet's year [s]), `radius`, `gravity`.
    """

    def __init__(self, run, data_root=None):
        self.run = pathlib.Path(run)
        mp = self.run / "meta.json"
        if not mp.exists():
            raise FileNotFoundError(f"{mp}: not a run folder (no meta.json)")
        self.meta = json.loads(mp.read_text())
        self.config = self.meta.get("config") or {}
        g = self.meta.get("grid")
        if not g or "lat" not in g:
            raise ValueError(f"{mp}: no Gaussian grid in meta.json")
        self.lat = np.asarray(g["lat"], float)
        self.lon = np.asarray(g["lon"], float)
        self.weights = np.asarray(g["weights"], float)
        self.nlat, self.nlon = self.lat.size, self.lon.size
        cal = self.meta.get("calendar") or {}
        self.months = list(cal.get("months") or ["all"])
        self.year_s = float(cal.get("year", 0.0))
        p = self.meta.get("planet") or {}
        self.radius = float(p.get("radius", 6.37122e6))
        self.gravity = float(p.get("gravity", 9.80616))
        self.data_root = pathlib.Path(data_root) if data_root else None
        self.clim = self.run / "climatology"

    # ---- climatology ------------------------------------------------------------------------
    def has(self, name, kind="monthly"):
        return (self.clim / f"{kind}_{name}.npy").exists()

    def monthly(self, name):
        """Monthly climatology [month][lat][lon] (float64). Raises MissingField if the run did not
        save it, and ValueError if a month has no samples. A one-month calendar (`months = ["all"]`,
        the tidally locked and seasonless cases) saves no monthly maps: its one month is the
        whole-run mean, returned as [1][lat][lon]."""
        if len(self.months) == 1 and not self.has(name):
            if self.has(name, "mean"):
                return self._load(name, "mean")[None]
            raise MissingField(f"field {name} missing: {self.run} has neither climatology/mean_{name}.npy nor "
                               f"monthly_{name}.npy (one-month calendar)")
        a = self._load(name, "monthly")
        if np.isnan(a).any():
            raise ValueError(f"{self.run}: monthly_{name} has months without samples; the run must "
                             "cover a full year after the climatology start")
        return a

    def mean(self, name):
        """Whole-run time-mean map [lat][lon] (float64)."""
        return self._load(name, "mean")

    def _load(self, name, kind):
        f = self.clim / f"{kind}_{name}.npy"
        if not f.exists():
            raise MissingField(f"field {name} missing: {self.run} has no climatology/{kind}_{name}.npy")
        return np.load(f).astype(float)

    # ---- surface ----------------------------------------------------------------------------
    def _snapshot(self, name):
        files = sorted((self.run / "fields").glob(f"{name}_*.npy"))
        if not files:
            raise MissingField(f"field {name} missing: {self.run}/fields has no {name}_*.npy snapshot")
        # any snapshot: a run continued from a restart has no step 0 (the field is constant)
        return np.load(files[-1]).astype(float)

    def orography(self):
        """The model's (spectrally filtered) orography [m] on the Gaussian grid. A run without a
        heightmap that saved no snapshot is flat (`primitive/setup.rs`: Φ_s stays the aquaplanet's)."""
        try:
            return self._snapshot("orog")
        except MissingField:
            if self._flat():
                return np.zeros((self.nlat, self.nlon))
            raise

    def land_fraction(self):
        """The model's land fraction on the Gaussian grid. A run without a heightmap that saved no
        snapshot: 1 for `all_land`, 0 for an aquaplanet (`primitive/setup.rs`)."""
        try:
            return self._snapshot("land")
        except MissingField:
            if self._flat():
                return np.full((self.nlat, self.nlon), 1.0 if self.all_land() else 0.0)
            raise

    def _flat(self):
        s = self.config.get("surface") or {}
        return not (s.get("heightmap") or s.get("geography") not in (None, "aquaplanet", "all_land"))

    def heightmap_path(self):
        """The world's heightmap file, or None for an aquaplanet. A relative path in the config is
        relative to the repository root where the runner started: it is looked for in --data-root,
        then in the run folder and its ancestors (as the viewer's `resolve_input`)."""
        s = self.config.get("surface") or {}
        rel = s.get("heightmap") or s.get("geography")
        if not rel or rel in ("aquaplanet", "all_land"):
            return None
        p = pathlib.Path(rel)
        if p.is_absolute():
            cands = [p]
        else:
            roots = ([self.data_root] if self.data_root else []) + list(self.run.resolve().parents)
            cands = [r / p for r in roots]
        for c in cands:
            if c.exists():
                return c
        raise FileNotFoundError(f"{self.run}: the heightmap {rel} named by the run was not found "
                                f"(looked in {', '.join(str(c.parent) for c in cands[:4])}, ...); "
                                "give --data-root")

    def all_land(self):
        """A run without a heightmap whose surface is land everywhere (`geography = "all_land"`,
        echoed as `all_land = true`)."""
        s = self.config.get("surface") or {}
        return bool(s.get("all_land")) or s.get("geography") == "all_land"

    def heightmap(self, mmap=True):
        """The fine heightmap [m] (row 0 north, column 0 at 0°E; ≤ 0 is ocean), float32, memory
        mapped; None for an aquaplanet."""
        p = self.heightmap_path()
        if p is None:
            return None
        return np.load(p, mmap_mode="r" if mmap else None)

    # ---- orbit ------------------------------------------------------------------------------
    def seasonless(self):
        """No obliquity and a circular orbit (Earth-like defaults where the run names no orbit,
        as the model): every month has the same insolation (as tools/koppen.py)."""
        orbit = self.config.get("orbit") or {}
        return (abs(orbit.get("obliquity", 23.44)) < 1e-9
                and abs(orbit.get("eccentricity", 0.0167)) < 1e-9)

    # ---- cell membership --------------------------------------------------------------------
    def mu_edges(self):
        """Cell edges in μ = sin φ, north to south (as `GaussianGrid::mu_edges`)."""
        e = np.concatenate([[1.0], 1.0 - np.cumsum(self.weights)])
        e[-1] = -1.0
        return e

    def cells_of(self, nlat_f, nlon_f):
        """Model cell row j (per fine row) and column k (per fine column) of an equirectangular
        map of nlat_f × nlon_f pixel centres, exactly as `GaussianGrid::box_average` bins a
        heightmap (grid.rs), so that fine means over a cell are the model's own boxes."""
        r = np.arange(nlat_f, dtype=float)
        lat = np.pi / 2 - np.pi * (r + 0.5) / nlat_f
        mu = np.sin(lat)
        e = self.mu_edges()
        # partition_point(e > mu) - 1, clamped: e is descending
        j = np.searchsorted(-e, -mu, side="left") - 1
        j = np.clip(j, 0, self.nlat - 1)
        c = np.arange(nlon_f, dtype=float)
        lon = 2 * np.pi * (c + 0.5) / nlon_f
        dl = 2 * np.pi / self.nlon
        k = np.floor((lon + 0.5 * dl) / dl).astype(np.int64) % self.nlon
        return j.astype(np.int64), k

    def describe(self):
        """Lines: what the run has for the map tools."""
        out = [f"run {self.run}: T{self.meta.get('truncation')} {self.nlat}x{self.nlon}, "
               f"{len(self.months)} months, year {self.year_s / 86400:.3f} d, radius {self.radius:.6g} m"]
        try:
            hp = self.heightmap_path()
            if hp is None:
                out.append("heightmap: none (" + ("all land" if self.all_land() else "aquaplanet") + ")")
            else:
                h = np.load(hp, mmap_mode="r")
                out.append(f"heightmap: {hp} {h.shape[0]}x{h.shape[1]}")
        except FileNotFoundError as e:
            out.append(f"heightmap: {e}")
        for name in ["tas", "precip", "t850", "ps", "psl", "u850", "v850", "mrro", "evap", "snw",
                     "uas", "vas", "uo", "vo", "precip_conv", "cape", "pw", "sfcwind"]:
            out.append(f"  monthly {name:<12} {'yes' if self.has(name) else 'MISSING'}  [{UNITS.get(name, '?')}]")
        for name in ["orog", "land"]:
            try:
                self._snapshot(name)
                out.append(f"  snapshot {name:<11} yes")
            except MissingField:
                out.append(f"  snapshot {name:<11} MISSING")
        if self.seasonless():
            out.append("no seasons (no obliquity, circular orbit): classes from annual values")
        return out


def open_run(run, data_root=None):
    return World(run, data_root)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--data-root", default=None)
    a = ap.parse_args()
    for line in open_run(a.run, a.data_root).describe():
        print(line)


if __name__ == "__main__":
    main()
