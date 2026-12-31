#!/usr/bin/env python3
"""PV item 3 (guide docs/plans/guides/vegetation-3d.md, step 7): the model's vegetation classes
against Ramankutty & Foley (1999) potential vegetation.

    .venv/bin/python -I tools/veg_compare.py RUN [--trunc 21] [--fig out.png] [--json out.json]
    .venv/bin/python -I tools/veg_compare.py --self-test

Rules fixed before any model vegetation map (owner, question 130 (b), 2026-12-18;
docs/papers/potveg_rf99.md):

- model cell: forest if f >= 0.5; else desert if v < 0.2; else grass (both thresholds are
  assumptions, no source);
- reference: the majority class of the cell's classified area (`potveg_class.npy`, written by
  tools/fetch_reference.py --potveg); polar desert/rock/ice and cells without data are left out
  of the main score ("ice left out");
- weight: cell area (Gaussian weight) x model land fraction (trap T6);
- agreement = weighted share of the compared land where model class == reference class.

Also printed: the score with ice (model land on cells the reference leaves unclassified counted
against "desert"), the score with open shrubland as desert, the 3 x 3 table (rows reference,
columns model, % of compared land), agreement by continent (latitude-longitude boxes, rough,
fixed here: see CONTINENTS), the land-mean bucket capacity against 150 kg m-2, and the score
against Claussen (1998, Table 1)'s grouping (savanna and xerophytic woods/shrub as forest; R&F's
dense shrubland taken for the latter), added 2026-12-18 before any model vegetation map
(owner): **reported only, never the judged score**, which uses the accepted table (savanna as
grass).

The state is the last snapshot of `treefrac`, `vegfrac`, `land` and `mrsofc` in RUN/fields (the
fractions after the last jump of the asynchronous coupling).
"""
import argparse
import glob
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = ["forest", "grass", "desert"]
F_FOREST = 0.5
V_DESERT = 0.2

# (name, lat_min, lat_max, lon_min, lon_max) in degrees, lon in [0, 360); first match wins.
# Fixed 2026-12-18 before any model vegetation map; rough boxes, not coastlines.
CONTINENTS = [
    ("Australia", -45.0, -10.0, 110.0, 156.0),
    ("South America", -57.0, 13.0, 275.0, 330.0),
    ("North America", 13.0, 84.0, 190.0, 310.0),
    ("Africa", -36.0, 37.0, 340.0, 52.0),
    ("Europe", 37.0, 72.0, 350.0, 45.0),
    ("Asia", 0.0, 78.0, 45.0, 190.0),
]


def classify(f, v):
    """1 forest, 2 grass, 3 desert."""
    return np.where(f >= F_FOREST, 1, np.where(v < V_DESERT, 3, 2))


def gaussian_weights(nlat, nlon):
    _, w = np.polynomial.legendre.leggauss(nlat)
    return np.broadcast_to(w[::-1][:, None], (nlat, nlon))


def continent_of(nlat, nlon):
    x, _ = np.polynomial.legendre.leggauss(nlat)
    lat = np.degrees(np.arcsin(x[::-1]))
    lon = 360.0 * np.arange(nlon) / nlon
    out = np.full((nlat, nlon), "", dtype=object)
    for name, a, b, lo, hi in reversed(CONTINENTS):
        inlat = (lat >= a) & (lat <= b)
        inlon = (lon >= lo) & (lon <= hi) if lo <= hi else (lon >= lo) | (lon <= hi)
        out[np.ix_(inlat, inlon)] = name
    return out


def score(model, ref, w):
    """Agreement (%), the 3 x 3 table (% of compared land) and the compared land weight."""
    m = ref > 0
    tot = w[m].sum()
    table = np.zeros((3, 3))
    for i in range(3):
        for j in range(3):
            table[i, j] = w[m & (ref == i + 1) & (model == j + 1)].sum() / tot * 100
    return float(np.trace(table)), table, float(tot)


def compare(f, v, land, ref, ref_open, cap=None, ref_claussen=None):
    nlat, nlon = land.shape
    w = gaussian_weights(nlat, nlon) * land
    model = classify(f, v)
    model = np.where(land > 0, model, 0)
    ref = np.where(land > 0, ref, 0)
    ref_open = np.where(land > 0, ref_open, 0)
    agree, table, tot = score(model, ref, w)
    ref_ice = np.where((land > 0) & (ref == 0), 3, ref)
    agree_ice, _, _ = score(model, ref_ice, w)
    agree_open, _, _ = score(model, ref_open, w)
    agree_claussen = None
    if ref_claussen is not None:
        agree_claussen, _, _ = score(model, np.where(land > 0, ref_claussen, 0), w)
    cont = continent_of(nlat, nlon)
    by = {}
    for name, *_ in CONTINENTS:
        sel = cont == name
        if (w * sel * (ref > 0)).sum() > 0:
            a, _, t = score(np.where(sel, model, 0), np.where(sel, ref, 0), w)
            by[name] = {"agreement": a, "land_share": t / tot * 100}
    shares = {n: float(w[(ref > 0) & (model == i + 1)].sum() / tot * 100)
              for i, n in enumerate(NAMES)}
    ref_shares = {n: float(w[ref == i + 1].sum() / tot * 100) for i, n in enumerate(NAMES)}
    out = {
        "agreement": agree,
        "agreement_with_ice": agree_ice,
        "agreement_open_shrubland_as_desert": agree_open,
        "agreement_claussen1998_grouping_reported_only": agree_claussen,
        "table_ref_rows_model_cols_pct": table.tolist(),
        "model_shares_pct": shares,
        "reference_shares_pct": ref_shares,
        "by_continent": by,
        "rules": {"forest": f"f >= {F_FOREST}", "desert": f"v < {V_DESERT} (else grass)"},
    }
    if cap is not None:
        wl = gaussian_weights(nlat, nlon) * land
        out["land_mean_bucket_capacity"] = float((cap * wl).sum() / wl.sum())
    return out, model


def last(run, name):
    files = sorted(glob.glob(str(pathlib.Path(run) / "fields" / f"{name}_*.npy")))
    if not files:
        sys.exit(f"{run}: no fields/{name}_*.npy")
    return np.load(files[-1]).astype(np.float64), files[-1]


def report(out):
    print(f"agreement {out['agreement']:.1f} % of land (ice left out); with ice "
          f"{out['agreement_with_ice']:.1f} %; open shrubland as desert "
          f"{out['agreement_open_shrubland_as_desert']:.1f} %")
    if out["agreement_claussen1998_grouping_reported_only"] is not None:
        print(f"Claussen (1998) grouping, savanna and dense shrubland as forest (reported only, "
              f"not judged): {out['agreement_claussen1998_grouping_reported_only']:.1f} %")
    print("rows reference, columns model (% of compared land):")
    print("            " + "".join(f"{n:>9}" for n in NAMES))
    for n, row in zip(NAMES, out["table_ref_rows_model_cols_pct"]):
        print(f"  {n:>9} " + "".join(f"{x:9.1f}" for x in row))
    print("shares model / reference: " + ", ".join(
        f"{n} {out['model_shares_pct'][n]:.1f} / {out['reference_shares_pct'][n]:.1f}"
        for n in NAMES))
    for k, b in out["by_continent"].items():
        print(f"  {k:>14}: {b['agreement']:5.1f} % ({b['land_share']:.1f} % of compared land)")
    if "land_mean_bucket_capacity" in out:
        print(f"land-mean bucket capacity {out['land_mean_bucket_capacity']:.1f} kg m-2 "
              f"(fixed capacity 150)")


def figure(path, model, ref, land, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    nlat, nlon = land.shape
    cm = ListedColormap(["#ffffff", "#1b7837", "#c2a83e", "#e0c9a6"])
    agree = np.where(ref > 0, (model == ref).astype(float), np.nan)
    agree = np.where(land > 0, agree, np.nan)
    fig, axs = plt.subplots(1, 3, figsize=(16, 3.6), constrained_layout=True)
    roll = lambda a: np.roll(a, nlon // 2, axis=1)
    for ax, a, t in [(axs[0], np.where(land > 0, model, 0), "model (f >= 0.5 forest, v < 0.2 desert)"),
                     (axs[1], np.where(land > 0, ref, 0), "Ramankutty & Foley (1999)")]:
        ax.imshow(roll(a), cmap=cm, vmin=-0.5, vmax=3.5, extent=[-180, 180, -90, 90],
                  aspect="auto", interpolation="nearest")
        ax.set_title(t)
    axs[2].imshow(roll(agree), cmap=ListedColormap(["#d6604d", "#4393c3"]), vmin=0, vmax=1,
                  extent=[-180, 180, -90, 90], aspect="auto", interpolation="nearest")
    axs[2].set_title("agree (blue) / differ (red); white: sea or left out")
    h = [plt.Rectangle((0, 0), 1, 1, color=cm(i)) for i in (1, 2, 3)]
    fig.legend(h, NAMES, loc="outside lower center", ncol=3)
    fig.suptitle(title + " (equilibrium of the asynchronous coupling, not a transient)")
    fig.savefig(path, dpi=90)


def self_test():
    rng = np.random.default_rng(1)
    nlat, nlon = 32, 64
    land = (rng.random((nlat, nlon)) < 0.3) * rng.random((nlat, nlon))
    ref = rng.integers(0, 4, (nlat, nlon))
    # model fractions that classify exactly as the reference
    f = np.where(ref == 1, 0.9, 0.1)
    v = np.where(ref == 3, 0.1, 0.8)
    out, model = compare(f, v, land, ref, ref, ref_claussen=ref)
    assert abs(out["agreement"] - 100) < 1e-9, out["agreement"]
    assert abs(out["agreement_claussen1998_grouping_reported_only"] - 100) < 1e-9
    assert abs(np.trace(np.array(out["table_ref_rows_model_cols_pct"])) - 100) < 1e-9
    # thresholds: on the line counts as forest / not desert
    assert classify(np.array(0.5), np.array(0.5)) == 1
    assert classify(np.array(0.49), np.array(0.2)) == 2
    assert classify(np.array(0.0), np.array(0.199)) == 3
    # all desert against a reference of all forest: 0 %
    out, _ = compare(np.zeros_like(f), np.zeros_like(v), land, np.where(ref > 0, 1, 0), ref)
    assert out["agreement"] == 0.0
    # weights: a cell with twice the land fraction counts twice
    land2 = np.zeros((nlat, nlon)); land2[10, 5] = 1.0; land2[10, 6] = 0.5
    r2 = np.zeros((nlat, nlon), int); r2[10, 5] = 1; r2[10, 6] = 1
    f2 = np.zeros((nlat, nlon)); f2[10, 5] = 1.0
    out, _ = compare(f2, np.ones_like(f2), land2, r2, r2)
    assert abs(out["agreement"] - 100 * 2 / 3) < 1e-9, out["agreement"]
    print("self-test: OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", nargs="?")
    ap.add_argument("--trunc", type=int, default=21)
    ap.add_argument("--fig")
    ap.add_argument("--cover", help="score this [2, lat, lon] array (tree and vegetated share, tools/veg_steps.py) in place of the "
                    "run's last snapshot, which under the rule of the mean climate holds the model's own last jump")
    ap.add_argument("--json")
    ap.add_argument("--title", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    d = ROOT / "reference" / "derived" / f"t{a.trunc}"
    ref = np.load(d / "potveg_class.npy").astype(int)
    ref_open = np.load(d / "potveg_class_open_desert.npy").astype(int)
    ref_cl = np.load(d / "potveg_class_claussen.npy").astype(int)
    f, ff = last(a.run, "treefrac")
    v, _ = last(a.run, "vegfrac")
    land, _ = last(a.run, "land")
    cap, _ = last(a.run, "mrsofc")
    if a.cover:
        f, v = np.load(a.cover).astype(np.float64)
        ff, cap = a.cover, None
    print(f"state: {ff}")
    out, model = compare(f, v, land, ref, ref_open, cap, ref_cl)
    out["state"] = ff
    report(out)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    if a.fig:
        figure(a.fig, model, ref, land, a.title or str(a.run))


if __name__ == "__main__":
    main()
