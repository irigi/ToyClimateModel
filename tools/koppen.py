#!/usr/bin/env python3
"""Köppen–Geiger climate classification from a run's monthly climatology.

Usage:
    python tools/koppen.py out/<run> [-o map.png] [--temp tas] [--precip precip]
        [--land-only]

Needs `[climatology] monthly = true` with maps of near-surface air temperature (`tas`,
K) and precipitation (`precip`, kg m-2 s-1). Rules follow Peel, Finlayson & McMahon
(2007, HESS 11, 1633–1644), with one generalisation for other planets: "summer" is the
half of the calendar year (consecutive months) with the highest mean temperature at
each grid cell, instead of fixed Earth months. The limits of Peel et al. are amounts per
Earth year and Earth month, so precipitation is converted to mm per twelfth of 365.25 days
in each month of the planet's calendar, and annual and half-year sums are taken per 365.25
days, whatever the year length and number of months (owner, 2026-12-17; the Rust port in
crates/toyclim-core/src/atlas/koppen.rs follows the same rules). A calendar of one month,
and a planet without seasons (no obliquity, circular orbit), are classified from annual
values (SPEC.md 9.4.9), and the tool says so.

Writes the class map (PNG) and `climatology/koppen.npy` (int codes, see CLASSES) and
prints the area fraction of each class.
"""
import argparse
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

# Codes and the usual colours (Peel et al. 2007 Fig.)
CLASSES = [
    ("Af", "#0000ff"), ("Am", "#0078ff"), ("Aw", "#46aafa"),
    ("BWh", "#ff0000"), ("BWk", "#ff9696"), ("BSh", "#f5a500"), ("BSk", "#ffdc64"),
    ("Csa", "#ffff00"), ("Csb", "#c8c800"), ("Csc", "#969600"),
    ("Cwa", "#96ff96"), ("Cwb", "#64c864"), ("Cwc", "#329632"),
    ("Cfa", "#c8ff50"), ("Cfb", "#64ff50"), ("Cfc", "#32c800"),
    ("Dsa", "#ff00ff"), ("Dsb", "#c800c8"), ("Dsc", "#963296"), ("Dsd", "#966496"),
    ("Dwa", "#aaafff"), ("Dwb", "#5a78dc"), ("Dwc", "#4b50b4"), ("Dwd", "#320087"),
    ("Dfa", "#00ffff"), ("Dfb", "#37c8ff"), ("Dfc", "#007d7d"), ("Dfd", "#00465f"),
    ("ET", "#b2b2b2"), ("EF", "#666666"),
]
CODE = {c: i for i, (c, _) in enumerate(CLASSES)}


EARTH_YEAR_S = 365.25 * 86400.0
EARTH_MONTH_S = EARTH_YEAR_S / 12.0


def classify(T, P):
    """T: monthly mean temperature [°C], P: precipitation [mm per twelfth of 365.25 days] in
    each month of the calendar (any number of months; one month = an even year)."""
    T, P = np.asarray(T, float), np.asarray(P, float)
    nm = len(T)
    if nm < 2:
        return classify(np.full(12, T[0]), np.full(12, P[0]))
    per_year = 12.0 / nm  # sums per 365.25 days (exactly 1 for 12 months)
    half = nm // 2
    # summer = the `half` consecutive months with the highest mean temperature
    best, start = -1e9, 0
    for s in range(nm):
        idx = [(s + i) % nm for i in range(half)]
        m = T[idx].mean()
        if m > best:
            best, start = m, s
    summer = np.zeros(nm, bool)
    summer[[(start + i) % nm for i in range(half)]] = True
    winter = ~summer
    MAT, MAP = T.mean(), P.sum() * per_year
    Thot, Tcold = T.max(), T.min()
    Tmon10 = int((T > 10).sum()) * per_year  # in twelfths of the year
    Pdry = P.min()
    Psdry, Pswet = P[summer].min(), P[summer].max()
    Pwdry, Pwwet = P[winter].min(), P[winter].max()
    Psum, Pwin = P[summer].sum() * per_year, P[winter].sum() * per_year
    if Pwin >= 0.7 * MAP:
        Pth = 2 * MAT
    elif Psum >= 0.7 * MAP:
        Pth = 2 * MAT + 28
    else:
        Pth = 2 * MAT + 14
    if Thot < 10:
        return "ET" if Thot > 0 else "EF"
    if MAP < 10 * Pth:
        return ("BW" if MAP < 5 * Pth else "BS") + ("h" if MAT >= 18 else "k")
    if Tcold >= 18:
        if Pdry >= 60:
            return "Af"
        return "Am" if Pdry >= 100 - MAP / 25 else "Aw"
    first = "C" if Tcold > 0 else "D"
    dry_s = Psdry < 40 and Psdry < Pwwet / 3
    dry_w = Pwdry < Pswet / 10
    if dry_s and dry_w:
        # both: Peel et al. (2007) p. 1637, "Cw assigned if the summer precipitation was greater
        # than the winter precipitation" (also Ds/Dw); summer as above
        second = "w" if Psum > Pwin else "s"
    elif dry_s:
        second = "s"
    elif dry_w:
        second = "w"
    else:
        second = "f"
    if Thot >= 22:
        third = "a"
    elif Tmon10 >= 4:
        third = "b"
    elif first == "D" and Tcold < -38:
        third = "d"
    else:
        third = "c"
    return first + second + third


def classify_codes(T, P):
    """`classify` for many places at once: T, P with months first (any shape after it); returns
    the class index (CODE) per place. The same rules and the same months as `classify`; numpy
    sums a batch of rows in another order than one row, so the two can differ only where two
    candidate summer halves have the same mean to rounding (a tie broken by the last bit).
    Tested in `tools/test_downscale.py`: 0 differences on Earth-like 12-month climates and on
    every model cell of an Earth run; differences on a calendar only at such ties."""
    T, P = np.asarray(T, float), np.asarray(P, float)
    shape = T.shape[1:]
    nm = T.shape[0]
    T = np.ascontiguousarray(T.reshape(nm, -1).T)  # (N, nm): sums over the contiguous axis
    P = np.ascontiguousarray(P.reshape(nm, -1).T)
    if nm < 2:
        T, P, nm = np.repeat(T, 12, axis=1), np.repeat(P, 12, axis=1), 12
    per_year = 12.0 / nm
    half = nm // 2
    starts = [np.array([(s + i) % nm for i in range(half)]) for s in range(nm)]
    means = np.stack([T[:, idx].mean(axis=1) for idx in starts], axis=1)
    start = np.argmax(means, axis=1)  # first maximum, as the strict ">" of `classify`
    # the summer and winter months in calendar order (as P[summer] in `classify`)
    s_idx = np.sort((start[:, None] + np.arange(half)[None, :]) % nm, axis=1)
    w_idx = np.sort((start[:, None] + np.arange(half, nm)[None, :]) % nm, axis=1)
    Ps, Pw = np.take_along_axis(P, s_idx, 1), np.take_along_axis(P, w_idx, 1)
    MAT, MAP = T.mean(axis=1), P.sum(axis=1) * per_year
    Thot, Tcold = T.max(axis=1), T.min(axis=1)
    Tmon10 = (T > 10).sum(axis=1) * per_year
    Pdry = P.min(axis=1)
    Psdry, Pswet = Ps.min(axis=1), Ps.max(axis=1)
    Pwdry, Pwwet = Pw.min(axis=1), Pw.max(axis=1)
    Psum, Pwin = Ps.sum(axis=1) * per_year, Pw.sum(axis=1) * per_year
    Pth = np.where(Pwin >= 0.7 * MAP, 2 * MAT, np.where(Psum >= 0.7 * MAP, 2 * MAT + 28, 2 * MAT + 14))
    code = np.full(T.shape[0], -1, np.int64)
    todo = np.ones(T.shape[0], bool)

    def put(mask, names):
        nonlocal todo
        m = mask & todo
        code[m] = names[m] if isinstance(names, np.ndarray) else CODE[names]
        todo &= ~m

    cd = np.vectorize(CODE.get, otypes=[np.int64])
    put(Thot < 10, np.where(Thot > 0, CODE["ET"], CODE["EF"]))
    b = np.char.add(np.where(MAP < 5 * Pth, "BW", "BS"), np.where(MAT >= 18, "h", "k"))
    put(MAP < 10 * Pth, cd(b))
    a = np.where(Pdry >= 60, "Af", np.where(Pdry >= 100 - MAP / 25, "Am", "Aw"))
    put(Tcold >= 18, cd(a))
    first = np.where(Tcold > 0, "C", "D")
    dry_s = (Psdry < 40) & (Psdry < Pwwet / 3)
    dry_w = Pwdry < Pswet / 10
    # both: Peel et al. (2007) p. 1637, w if the summer half is the wetter (as `classify`)
    second = np.where(dry_s & dry_w, np.where(Psum > Pwin, "w", "s"),
                      np.where(dry_s, "s", np.where(dry_w, "w", "f")))
    third = np.where(Thot >= 22, "a", np.where(Tmon10 >= 4, "b",
                     np.where((first == "D") & (Tcold < -38), "d", "c")))
    put(todo, cd(np.char.add(np.char.add(first, second), third)))
    return code.reshape(shape)


def seasonless(meta):
    """No obliquity and a circular orbit (Earth-like defaults where the run names no orbit,
    as the model): every month has the same insolation."""
    orbit = (meta.get("config") or {}).get("orbit") or {}
    return abs(orbit.get("obliquity", 23.44)) < 1e-9 and abs(orbit.get("eccentricity", 0.0167)) < 1e-9


def annual_if_needed(meta, T, P):
    """T, P with months first; for a planet without seasons or a one-month calendar, every
    month replaced by the annual mean (12 of them), with the reason; else unchanged."""
    nm = T.shape[0]
    if not (seasonless(meta) or nm < 2):
        return T, P, ""
    why = ("the planet has no seasons (no obliquity, circular orbit)" if seasonless(meta)
           else "the calendar has one month")
    shape = (12,) + T.shape[1:]
    return (np.broadcast_to(T.mean(axis=0), shape), np.broadcast_to(P.mean(axis=0), shape),
            "classified from annual values: " + why)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("--temp", default="tas")
    ap.add_argument("--precip", default="precip")
    ap.add_argument("--mask", default=None, help=".npy land mask on the model grid (1 = land) to grey out oceans")
    a = ap.parse_args()
    run = pathlib.Path(a.run)
    meta = json.loads((run / "meta.json").read_text())
    c = run / "climatology"
    cal = meta["calendar"]
    # in float64, as the Rust port (float32 put one gate-year cell at Thot 22.000 instead of 21.99999)
    T = np.load(c / f"monthly_{a.temp}.npy").astype(np.float64) - 273.15
    P = np.load(c / f"monthly_{a.precip}.npy").astype(np.float64) * EARTH_MONTH_S  # mm per twelfth of 365.25 days
    nm, nlat, nlon = T.shape
    info = json.loads((c / "sums.json").read_text())
    counts = info.get("monthly_count") or []
    empty = [m for m, n in zip(cal["months"], counts) if n == 0]
    if empty or np.isnan(T).any():
        raise SystemExit(f"monthly climatology incomplete (no samples in {empty}); run at least one full year after the climatology start")
    T, P, note = annual_if_needed(meta, T, P)
    if note:
        print(note)
    codes = np.zeros((nlat, nlon), int)
    for j in range(nlat):
        for i in range(nlon):
            codes[j, i] = CODE[classify(T[:, j, i], P[:, j, i])]
    np.save(c / "koppen.npy", codes)
    w = np.asarray(meta["grid"]["weights"])[:, None] * np.ones((1, nlon))
    mask = np.ones_like(codes, bool) if a.mask is None else np.load(a.mask) > 0.5
    tot = (w * mask).sum()
    print("class  area fraction")
    for k, (name, _) in enumerate(CLASSES):
        f = (w * (codes == k) * mask).sum() / tot
        if f > 0:
            print(f"{name:<5}  {f:.3f}")
    lat = np.degrees(np.asarray(meta["grid"]["lat"]))
    lon = np.degrees(np.asarray(meta["grid"]["lon"]))
    cmap = ListedColormap([col for _, col in CLASSES])
    fig, ax = plt.subplots(figsize=(11, 5.2), constrained_layout=True)
    shown = np.where(mask, codes, np.nan)
    ax.pcolormesh(lon, lat, shown, cmap=cmap, vmin=-0.5, vmax=len(CLASSES) - 0.5, shading="nearest")
    present = sorted(set(codes[mask].ravel()))
    handles = [plt.Rectangle((0, 0), 1, 1, color=CLASSES[k][1]) for k in present]
    ax.legend(handles, [CLASSES[k][0] for k in present], loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8)
    ax.set_xlabel("longitude [°E]")
    ax.set_ylabel("latitude [°]")
    ax.set_title(f"Köppen–Geiger classes: {run.name} (T{meta['truncation']})", fontsize=10)
    out = a.output or str(run / "koppen.png")
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    main()
