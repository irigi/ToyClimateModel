#!/usr/bin/env python3
"""The atlas of a run (P8 guide step 8): every map product of the P8 tools for one run, in one folder,
with a list of every layer as written or "not available, why".

Usage:
    python tools/make_atlas.py <run> [--out out/atlas/<run name>] [--res DEG] [--data-root DIR]
                               [--rivers-res DEG] [--no-geotiff]

Runs, each in its own process (the machine is shared: each caps numpy at 2 threads):
1. `tools/downscale.py`: temperature, precipitation, relief, land and Köppen on the heightmap grid
   (statistical downscaling; worlds without a heightmap: on a `--res` grid, default 1°);
2. `tools/rivers.py`: discharge, lakes and basins (needs a heightmap);
3. `tools/layers.py`: Whittaker, biotemperature, Holdridge, glacier, snow line, glacier_possible, wind roses,
   ocean currents, P/PET;
4. `tools/export_layers.py`: 16-bit PNGs and GeoTIFFs of the fine layers.
A step that fails does not stop the others: its layers are listed with the step's own message.

Writes `<out>/atlas.json` (every layer of ATLAS_LAYERS: "written" with its files, or "not available"
with why), `<out>/atlas.png` (an overview of the main layers) and the folders of the steps.
Downscaled layers are statistical post-processing, not model output: each product carries the label.
The run is only read.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import time

import numpy as np

TOOLS = pathlib.Path(__file__).resolve().parent

# (layer, step, where it is recorded). Every layer of the guide's steps 2-7; the order is the atlas's.
ATLAS_LAYERS = [
    ("temp_annual", "export", "layers"), ("temp_warmest", "export", "layers"), ("temp_coldest", "export", "layers"),
    ("precip_annual", "export", "layers"), ("koppen", "export", "layers"), ("elevation", "export", "layers"),
    ("orographic_precip", None, "step 4"),
    ("whittaker", "layers", "further"), ("biotemperature", "layers", "further"), ("holdridge", "layers", "further"),
    ("p_pet", "layers", "further"), ("glacier", "layers", "further"), ("glacier_possible", "layers", "further"),
    ("snow_line", "layers", "further"), ("wind_rose", "layers", "further"), ("ocean_currents", "layers", "further"),
    ("river_discharge", "rivers", "rivers"), ("lake_depth", "rivers", "rivers"), ("water_class", "rivers", "rivers"),
    ("basins", "rivers", "rivers"),
]
LAND_ONLY = ("koppen", "whittaker", "biotemperature", "glacier", "glacier_possible")
# what the steps write into the atlas folder: removed before a new atlas, so nothing of an earlier one is
# listed as written
OWN_FILES = ("downscaled.json", "tas_monthly.npy", "precip_monthly.npy", "elev.npy", "land.npy", "koppen.npy",
             "koppen.png", "atlas.json", "atlas.png")
OWN_DIRS = ("further", "rivers", "layers")
NOT_BUILT = {"orographic_precip": "layer not available: orographic precipitation (Smith & Barstad 2004, guide step 4) "
                                  "is off by default (owner ruling on question 129): the term per weather step waits "
                                  "for the final Earth viewer year (question 190)"}


def run_step(name, args, log):
    """Run a tool; returns (ok, message): the last lines of its output (stderr first on failure)."""
    t0 = time.time()
    p = subprocess.run([sys.executable, "-I", str(TOOLS / args[0])] + [str(a) for a in args[1:]],
                       capture_output=True, text=True)
    out = (p.stdout or "").strip().splitlines()
    err = (p.stderr or "").strip().splitlines()
    if p.returncode == 0:
        msg = out[-1] if out else "done"
        log(f"{name}: {msg} ({time.time() - t0:.1f} s)")
        return True, msg
    last = err[-1] if err else (out[-1] if out else f"exit {p.returncode}")
    msg = last.split("SystemExit: ")[-1]
    log(f"{name}: FAILED: {msg} ({time.time() - t0:.1f} s)")
    return False, msg


def reason(msg):
    return msg if msg.startswith("layer not available") else f"layer not available: {msg}"


def make_atlas(run, out=None, res=None, data_root=None, rivers_res=None, geotiff=True, log=print):
    t0 = time.time()
    sys.path.insert(0, str(TOOLS))
    from world_data import open_run
    world = open_run(run, data_root)
    out = pathlib.Path(out or pathlib.Path("out/atlas") / world.run.name)
    if world.run.resolve() in out.resolve().parents or out.resolve() == world.run.resolve():
        raise SystemExit("--out inside the run folder: the run is only read")
    out.mkdir(parents=True, exist_ok=True)
    for f in OWN_FILES:
        (out / f).unlink(missing_ok=True)
    for d in OWN_DIRS:
        shutil.rmtree(out / d, ignore_errors=True)
    try:
        has_heightmap = world.heightmap_path() is not None
    except FileNotFoundError as e:
        log(str(e))
        has_heightmap = False
    if res is None and not has_heightmap:
        res = 1.0
    dr = ["--data-root", data_root] if data_root else []
    steps = {}
    steps["downscale"] = run_step("downscale", ["downscale.py", world.run, "--out", out] + dr
                                  + (["--res", res] if res else []), log)
    if has_heightmap and rivers_res is None:  # 0.25°, or the heightmap's own grid when it is coarser
        rivers_res = max(0.25, 180.0 / world.heightmap().shape[0])
    if has_heightmap:
        steps["rivers"] = run_step("rivers", ["rivers.py", world.run, "--out", out / "rivers", "--res", rivers_res] + dr, log)
    else:
        steps["rivers"] = (False, "layer not available: rivers need a heightmap (the run has none)")
    steps["layers"] = run_step("layers", ["layers.py", world.run, "--downscaled", out, "--out", out / "further", "--figures"], log)
    if steps["downscale"][0]:
        steps["export"] = run_step("export", ["export_layers.py", out] + ([] if geotiff else ["--no-geotiff"]), log)
    else:
        steps["export"] = (False, f"no downscaled fields ({reason(steps['downscale'][1])})")
    lay = _read(out / "layers" / "layers.json")
    fur = (_read(out / "further" / "further_layers.json") or {}).get("layers", {})
    riv = _read(out / "rivers" / "rivers.json")
    no_land = False
    if (out / "land.npy").exists() and steps["downscale"][0]:
        no_land = not (np.load(out / "land.npy", mmap_mode="r") >= 0.5).any()
    rec = {}
    for name, step, _ in ATLAS_LAYERS:
        if name in NOT_BUILT:
            rec[name] = {"status": "not available", "why": NOT_BUILT[name]}
            continue
        if no_land and name in LAND_ONLY:
            rec[name] = {"status": "not available", "why": "layer not available: the world has no land (every pixel "
                                                           "of the downscaled land mask is sea)"}
            continue
        ok, msg = steps[step]
        if not ok and not (step == "layers" and fur):
            rec[name] = {"status": "not available", "why": reason(f"{step} step: {msg}")}
            continue
        if step == "export":
            key = "koppen_codes" if name == "koppen" else name
            r = (lay or {}).get(key) or {}
            files = [f"layers/{r[k]}" for k in ("png", "geotiff") if k in r]
            if name == "koppen":
                files = ["layers/koppen.png"] + files
            if name == "elevation" and not files and (out / "elev.npy").exists():
                files = ["elev.npy"]  # no GeoTIFF asked (--no-geotiff); the relief has no PNG
            if files:
                rec[name] = {"status": "written", "files": files, "unit": r.get("unit")}
            else:
                rec[name] = {"status": "not available", "why": reason(r.get("status", f"{key} not in layers.json"))}
        elif step == "layers":
            r = fur.get(name)
            if r is None:
                rec[name] = {"status": "not available", "why": reason(f"layers step: {msg}")}
            elif r.get("status") == "written":
                f = r.get("file") or r.get("files")
                f = f if isinstance(f, list) else [f]
                rec[name] = {"status": "written", "files": [f"further/{x}" for x in f], "grid": r.get("grid")}
            else:
                rec[name] = {"status": "not available", "why": reason(r.get("why", "no reason given"))}
        else:  # rivers
            f = {"river_discharge": "discharge.npy", "lake_depth": "lake_depth.npy", "water_class": "water_class.npy",
                 "basins": "basin.npy"}[name]
            if riv and (out / "rivers" / f).exists():
                rec[name] = {"status": "written", "files": [f"rivers/{f}"], "grid": "rivers"}
                if name == "water_class":
                    sys.path.insert(0, str(TOOLS))
                    import rivers  # noqa: PLC0415
                    rec[name]["classes"] = {str(k): v for k, v in rivers.WATER_CLASSES.items()}
            else:
                rec[name] = {"status": "not available", "why": reason(f"rivers step: {msg}")}
    ds = _read(out / "downscaled.json") or {}
    atlas = {"run": str(world.run), "planet": world.meta.get("planet", {}).get("name"),
             "label": ds.get("label", "Statistical post-processing of model output, not model output."),
             "months": world.months, "heightmap": has_heightmap,
             "steps": {k: {"ok": v[0], "message": v[1]} for k, v in steps.items()},
             "layers": rec, "written": sum(r["status"] == "written" for r in rec.values()),
             "not_available": sum(r["status"] != "written" for r in rec.values()),
             "seconds": round(time.time() - t0, 1)}
    (out / "atlas.json").write_text(json.dumps(atlas, indent=2))
    try:
        overview(out, world, atlas)
    except Exception as e:  # noqa: BLE001 - the atlas is written; the figure is a convenience
        log(f"overview figure failed: {e!r}")
    for name, r in rec.items():
        log(f"  {name:<18} {r['status']:<14} {', '.join(r['files']) if r['status'] == 'written' else r['why']}")
    log(f"atlas of {world.run.name}: {atlas['written']} written, {atlas['not_available']} not available, "
        f"{atlas['seconds']} s -> {out}")
    return atlas


def _read(p):
    try:
        return json.loads(pathlib.Path(p).read_text())
    except (OSError, ValueError):
        return None


def _thin(a, n=720):
    a = np.asarray(a)
    s = max(1, a.shape[0] // n)
    return a[::s, ::s]


def overview(out, world, atlas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap, LogNorm
    panels = []
    ok = {k for k, r in atlas["layers"].items() if r["status"] == "written"}
    if (out / "tas_monthly.npy").exists() and "temp_annual" in ok:
        T = np.load(out / "tas_monthly.npy", mmap_mode="r")
        P = np.load(out / "precip_monthly.npy", mmap_mode="r")
        s = max(1, T.shape[1] // 720)
        panels.append(("annual temperature [°C]", np.asarray(T[:, ::s, ::s], float).mean(0) - 273.15,
                       dict(cmap="RdYlBu_r", vmin=-40, vmax=35)))
        panels.append(("precipitation [mm per 365.25 d]", np.asarray(P[:, ::s, ::s], float).mean(0) * 12,
                       dict(cmap="YlGnBu", norm=LogNorm(50, 5000))))
        panels.append(("relief [m]", _thin(np.load(out / "elev.npy", mmap_mode="r")), dict(cmap="terrain", vmin=-5000, vmax=6000)))
    if "koppen" in ok:
        sys.path.insert(0, str(TOOLS))
        import koppen
        k = _thin(np.load(out / "koppen.npy", mmap_mode="r")).astype(float)
        cmap = ListedColormap([c for _, c in koppen.CLASSES])
        panels.append(("Köppen–Geiger", np.where(k >= 0, k, np.nan), dict(cmap=cmap, vmin=-0.5, vmax=len(koppen.CLASSES) - 0.5,
                                                                         interpolation="nearest")))
    F = out / "further"
    if "whittaker" in ok:
        w = _thin(np.load(F / "whittaker.npy", mmap_mode="r")).astype(float)
        panels.append(("Whittaker biome code (0 outside)", np.where(w >= 0, w, np.nan), dict(cmap="tab10", vmin=-0.5, vmax=9.5,
                                                                                          interpolation="nearest")))
    if "snow_line" in ok:
        panels.append(("snow line [m] (model grid)", np.load(F / "snow_line.npy"), dict(cmap="viridis", vmin=0, vmax=6000)))
    if "ocean_currents" in ok:
        panels.append(("ocean current speed [m/s] (model grid)", np.load(F / "ocean_speed.npy"), dict(cmap="magma", vmin=0, vmax=0.5)))
    if "river_discharge" in ok:
        q = np.load(out / "rivers" / "discharge.npy")
        panels.append(("river discharge [m³/s] (≥ 100)", np.where(q >= 100, q, np.nan),
                       dict(cmap="viridis_r", norm=LogNorm(100, 2e5), interpolation="nearest")))
    if "water_class" in ok:
        wc = np.load(out / "rivers" / "water_class.npy").astype(float)
        panels.append(("1 lake, 2 filled depression (floodplain or wetland, not lakes)", np.where(wc > 0, wc, np.nan),
                       dict(cmap=ListedColormap(["#1f4fd1", "#d36ad6"]), vmin=0.5, vmax=2.5, interpolation="nearest")))
    n = len(panels)
    nc = 3 if n > 4 else 2
    nr = (n + nc - 1) // nc + 1
    fig = plt.figure(figsize=(6 * nc, 3.1 * (nr - 1) + 2.9), constrained_layout=True)
    gs = fig.add_gridspec(nr, nc, height_ratios=[1] * (nr - 1) + [0.9 if nr > 1 else 1])
    for i, (title, a, kw) in enumerate(panels):
        ax = fig.add_subplot(gs[i // nc, i % nc])
        im = ax.imshow(a, extent=[0, 360, -90, 90], aspect="auto", **kw)
        ax.set_title(title, fontsize=9)
        ax.set_xticks(range(0, 361, 90))
        ax.set_yticks(range(-90, 91, 45))
        ax.tick_params(labelsize=7)
        fig.colorbar(im, ax=ax, shrink=0.85).ax.tick_params(labelsize=7)
    ax = fig.add_subplot(gs[nr - 1, :])
    ax.axis("off")
    run = str(world.run)
    lines = [f"{'written' if r['status'] == 'written' else 'NOT AVAILABLE':<14} {k:<18} "
             + (", ".join(r["files"]) if r["status"] == "written" else r["why"].replace(run, "<run>"))[:150]
             for k, r in atlas["layers"].items()]
    lines.append(f"<run> = {run}")
    ax.text(0, 1, "\n".join(lines), family="monospace", fontsize=6.3, va="top")
    fig.suptitle(f"Atlas of {world.run.name}: {atlas['written']} layers written, {atlas['not_available']} not available. "
                 "Statistical post-processing of model output, not model output.", fontsize=10)
    fig.savefig(out / "atlas.png", dpi=80)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--out", default=None, help="output folder (default out/atlas/<run name>)")
    ap.add_argument("--res", type=float, default=None, help="grid of the downscaling in degrees (default: the "
                                                                 "heightmap's; 1° without a heightmap)")
    ap.add_argument("--rivers-res", type=float, default=None,
                    help="rivers grid in degrees (default 0.25, or the heightmap's grid when coarser)")
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--no-geotiff", action="store_true")
    a = ap.parse_args()
    make_atlas(a.run, a.out, a.res, a.data_root, a.rivers_res, not a.no_geotiff)


if __name__ == "__main__":
    main()
