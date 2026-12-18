"""P10 plan §7 records: an imported world and the test world, side by side.

    .venv/bin/python -I tools/p10_records.py --run NAME=RUN_DIR [--run ...] --fig PNG [--json OUT]

Each RUN_DIR is a model output directory with a climatology (climatology/mean_*.npy) and the
land fraction and orography in fields/. Per run: global, land and ocean means of surface
temperature, 2 m temperature, precipitation, cloud cover, planetary albedo, net TOA and sea ice;
the land fraction and mean land height. Figure: one row per run with surface temperature,
precipitation and the land line, then zonal means of the same.
"""

import argparse
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def last(run, name):
    fs = sorted((run / "fields").glob(f"{name}_*.npy"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    return np.load(fs[-1]).astype(float)


def load(run):
    meta = json.loads((run / "meta.json").read_text())
    g = meta["grid"]
    lat, lon = np.degrees(np.array(g["lat"])), np.degrees(np.array(g["lon"]))
    w = np.array(g["weights"])[:, None] * np.ones((1, len(lon)))
    w /= w.sum()
    c = lambda k: np.load(run / "climatology" / f"mean_{k}.npy").astype(float)  # noqa: E731
    land, orog = last(run, "land"), last(run, "orog")
    asr, rsdt, olr = c("asr"), c("rsdt"), c("olr")
    f = dict(
        ts=c("ts"), tas=c("tas"), precip=c("precip") * 86400.0, clt=c("clt"), sic=c("sic"),
        net=asr - olr, asr=asr, rsdt=rsdt,
    )
    return dict(lat=lat, lon=lon, w=w, land=land, orog=orog, f=f, truncation=meta["truncation"])


def means(d):
    w, land, f = d["w"], d["land"], d["f"]
    out = {}
    for part, m in (("global", np.ones_like(land)), ("land", land), ("ocean", 1.0 - land)):
        ww = w * m
        out[part] = {k: float((ww * v).sum() / ww.sum()) for k, v in f.items() if k not in ("asr", "rsdt")}
    out["global"]["albedo"] = float(1.0 - (w * f["asr"]).sum() / (w * f["rsdt"]).sum())
    out["land_fraction"] = float((w * land).sum())
    out["mean_land_height_m"] = float((w * land * np.maximum(d["orog"], 0)).sum() / (w * land).sum())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True, help="NAME=RUN_DIR")
    ap.add_argument("--fig", required=True)
    ap.add_argument("--json")
    a = ap.parse_args()
    runs = [(s.split("=", 1)[0], pathlib.Path(s.split("=", 1)[1])) for s in a.run]
    data = {n: load(p) for n, p in runs}
    table = {n: means(d) for n, d in data.items()}
    for n, t in table.items():
        g, la, oc = t["global"], t["land"], t["ocean"]
        print(f"{n}: land {t['land_fraction']:.3f}, land height {t['mean_land_height_m']:.0f} m; "
              f"Ts {g['ts']:.2f} (land {la['ts']:.2f}, ocean {oc['ts']:.2f}) K; "
              f"P {g['precip']:.2f} (land {la['precip']:.2f}, ocean {oc['precip']:.2f}) mm/day; "
              f"clt {g['clt']:.3f}; albedo {g['albedo']:.3f}; net TOA {g['net']:+.2f} W/m2; sea ice {oc['sic']:.3f}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(table, indent=1))

    n = len(data)
    fig = plt.figure(figsize=(15, 3.3 * (n + 1)))
    gs = fig.add_gridspec(n + 1, 2)
    tk = dict(cmap="RdYlBu_r", vmin=230, vmax=310)
    pk = dict(cmap="YlGnBu", vmin=0, vmax=12)
    for i, (name, d) in enumerate(data.items()):
        ext = (0, 360, d["lat"][-1], d["lat"][0])
        for j, (k, kw, lab) in enumerate((("ts", tk, "surface temperature [K]"), ("precip", pk, "precipitation [mm/day]"))):
            ax = fig.add_subplot(gs[i, j])
            im = ax.imshow(d["f"][k], extent=ext, aspect="auto", origin="upper", **kw)
            lon = np.append(d["lon"], 360.0)
            land = np.concatenate([d["land"], d["land"][:, :1]], axis=1)
            ax.contour(lon, d["lat"], land, levels=[0.5], colors="k", linewidths=0.8)
            ax.set_title(f"{name} (T{d['truncation']}): {lab}", fontsize=10)
            ax.set_xticks(range(0, 361, 60))
            ax.set_yticks(range(-60, 61, 30))
            fig.colorbar(im, ax=ax, fraction=0.03)
    for j, (k, lab) in enumerate((("ts", "zonal mean surface temperature [K]"), ("precip", "zonal mean precipitation [mm/day]"))):
        ax = fig.add_subplot(gs[n, j])
        for name, d in data.items():
            ax.plot(d["lat"], d["f"][k].mean(1), lw=2, label=f"{name} T{d['truncation']}")
        ax.set_xlabel("latitude [°]")
        ax.set_title(lab, fontsize=10)
        ax.set_xticks(range(-90, 91, 30))
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(a.fig, dpi=110)


if __name__ == "__main__":
    main()
