"""Köppen classes of a region's land cells: model runs against observations through the same code
(tools/koppen.py, Peel et al. 2007), with the precipitation and temperature parts swapped to say which
makes a difference (owner's complaint of 2026-12-21, "Europe is fully Mediterranean"; docs/progress.md entry
of that date). Read only.

Usage: python tools/koppen_region.py <reference/derived/t42> <figure.png> name=<run> [name=<run> ...]
(box: Europe, 36-71 N, 10 W-40 E, land fraction > 0.5)
"""
import sys, json, ast, numpy as np  # noqa: E401
import koppen
sys.path.insert(0, __import__("pathlib").Path(__file__).parent.as_posix())
REF = sys.argv[1]
FIG = sys.argv[2]
RUNS = dict(a.split("=", 1) for a in sys.argv[3:])
MS = koppen.EARTH_MONTH_S
meta = json.load(open(next(iter(RUNS.values())) + "/meta.json"))
g = meta["grid"]; g = ast.literal_eval(g) if isinstance(g, str) else g
lat = np.degrees(g["lat"]); lon = np.degrees(g["lon"])
land = np.load(REF + "/land.npy")
LON = np.where(lon > 180, lon - 360, lon)
J = np.nonzero((lat >= 36) & (lat <= 71))[0]
K = np.nonzero((LON >= -10) & (LON <= 40))[0]
cells = [(j, k) for j in J for k in K if land[j, k] > 0.5]
print(f"Europe box 36-71N, 10W-40E, land > 0.5: {len(cells)} cells")
def load(run):
    T = np.load(run + "/climatology/monthly_tas.npy").astype(float) - 273.15
    P = np.load(run + "/climatology/monthly_precip.npy") * MS
    return T.reshape(12, 64, 128), P.reshape(12, 64, 128)
Tr = np.load(REF + "/tas.npy") - 273.15
Pr = np.load(REF + "/pr.npy") * 365.25 / 12
beck = np.load(REF + "/koppen_beck.npy").astype(int)
sets = {k: load(v) for k, v in RUNS.items()}
sets["obs (ref tas + GPCP)"] = (Tr, Pr)
def peel_strict(T, P):
    """Peel et al. 2007 as printed: fixed halves ONDJFM/AMJJAS, and the Cs/Cw tie rule."""
    c = koppen.classify(T, P)
    if c[0] in "CD" and c[1] in "sfw":
        nh = T[3:9].mean() > np.r_[T[9:], T[:3]].mean()
        sm = np.zeros(12, bool); sm[3:9] = nh; sm[[9, 10, 11, 0, 1, 2]] = not nh
        s = P[sm].min() < 40 and P[sm].min() < P[~sm].max() / 3
        w = P[~sm].min() < P[sm].max() / 10
        sec = ("w" if P[sm].sum() > P[~sm].sum() else "s") if (s and w) else ("s" if s else ("w" if w else "f"))
        return c[0] + sec + c[2:]
    return c
from collections import Counter
out = {}
for nm, (T, P) in sets.items():
    cls = [koppen.classify(T[:, j, k], P[:, j, k]) for j, k in cells]
    ps = [peel_strict(T[:, j, k], P[:, j, k]) for j, k in cells]
    out[nm] = cls
    cnt = Counter(cls)
    cs = sum(v for c, v in cnt.items() if c[:2] in ("Cs", "Ds"))
    print(f"{nm}: Cs/Ds {cs}/{len(cells)}; classes {dict(cnt.most_common(8))}; "
          f"differs under Peel's fixed halves + tie rule: {sum(a != b for a, b in zip(cls, ps))}")
bk = Counter(koppen.CLASSES[b - 1][0] if b > 0 else "-" for b in [beck[j, k] for j, k in cells])
print(f"Beck et al. 2018 (1 km, mode per T42 cell): Cs/Ds {sum(v for c,v in bk.items() if c[:2] in ('Cs','Ds'))}; {dict(bk.most_common(8))}")
# summer driest month, winter wettest month at sample cells
def near(la, lo):
    j = np.argmin(abs(lat - la)); k = np.argmin(abs(((lon - lo) + 180) % 360 - 180)); return j, k
print("\nplace: class model gate / c4 / obs; JJA mean P (mm/month) gate / c4 / GPCP; Psdry, Pwwet gate | GPCP; JJA T gate/obs")
for name, la, lo in [("Paris", 48.9, 2.3), ("London", 51.5, -0.1), ("Berlin", 52.5, 13.4), ("Warsaw", 52.2, 21.0),
                     ("Vienna", 48.2, 16.4), ("Munich", 48.1, 11.6), ("Kyiv", 50.4, 30.5), ("Stockholm", 59.3, 18.1),
                     ("Madrid", 40.4, -3.7), ("Rome", 41.9, 12.5), ("Budapest", 47.5, 19.0), ("Bordeaux", 44.8, -0.6)]:
    j, k = near(la, lo)
    row = []
    for nm, (T, P) in sets.items():
        row.append(koppen.classify(T[:, j, k], P[:, j, k]))
    names = list(RUNS)
    Tg, Pg = sets[names[0]]; Tc, Pc = sets[names[-1]]
    jja = slice(5, 8)
    def sw(T, P):
        sm = np.zeros(12, bool); sm[3:9] = True
        return P[sm, j, k].min(), P[~sm, j, k].max()
    a, b = sw(Tg, Pg); c, d = sw(Tr, Pr)
    print(f"{name:9s} {'/'.join(row):16s} JJA P {Pg[jja, j, k].mean():5.0f} / {Pc[jja, j, k].mean():5.0f} / {Pr[jja, j, k].mean():5.0f}; "
          f"Psdry {a:4.0f} Pwwet {b:4.0f} | {c:4.0f} {d:4.0f}; JJA T {Tg[jja, j, k].mean():5.1f}/{Tr[jja, j, k].mean():5.1f}; "
          f"annual P {Pg[:, j, k].sum():5.0f}/{Pr[:, j, k].sum():5.0f}")
# area-wide JJA/DJF precipitation, model vs GPCP over the box
w = np.array([np.cos(np.radians(lat[j])) for j, k in cells])
for nm, (T, P) in sets.items():
    jja = np.array([P[5:8, j, k].mean() for j, k in cells]); djf = np.array([P[[11, 0, 1], j, k].mean() for j, k in cells])
    ann = np.array([P[:, j, k].sum() for j, k in cells])
    print(f"{nm}: box mean JJA {np.sum(w*jja)/w.sum():.0f} mm/month, DJF {np.sum(w*djf)/w.sum():.0f}, annual {np.sum(w*ann)/w.sum():.0f} mm; "
          f"JJA/DJF {np.sum(w*jja)/np.sum(w*djf):.2f}; cells with driest summer month < 40 mm: {sum(P[3:9, j, k].min() < 40 for j, k in cells)}")

# temperatures: coldest month, and the C/D split
for nm, (T, P) in sets.items():
    tc = np.array([T[:, j, k].min() for j, k in cells]); th = np.array([T[:, j, k].max() for j, k in cells])
    print(f"{nm}: box mean coldest month {np.sum(w*tc)/w.sum():.1f} C, warmest {np.sum(w*th)/w.sum():.1f} C; cells with Tcold > 0: {int((tc>0).sum())}")
# Mediterranean (plain class) share and figure
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
jj = np.nonzero((lat >= 30) & (lat <= 72))[0]; kk = np.r_[np.nonzero(LON >= -15)[0][LON[LON >= -15] <= 45]]
kk = np.nonzero((LON >= -15) & (LON <= 45))[0]
ordk = kk[np.argsort(LON[kk])]
cmap = ListedColormap([c for _, c in koppen.CLASSES])
fig, ax = plt.subplots(1, len(sets) + 1, figsize=(18, 4.6))
panels = []
for nm, (T, P) in sets.items():
    m = np.full((len(jj), len(ordk)), np.nan)
    for a, j in enumerate(jj):
        for b, k in enumerate(ordk):
            if land[j, k] > 0.5:
                m[a, b] = koppen.CODE[koppen.classify(T[:, j, k], P[:, j, k])]
    panels.append((nm, m))
bm = np.full((len(jj), len(ordk)), np.nan)
for a, j in enumerate(jj):
    for b, k in enumerate(ordk):
        if land[j, k] > 0.5 and beck[j, k] > 0:
            bm[a, b] = beck[j, k] - 1
panels.append(("Beck et al. 2018 (observed, 1 km → T42 mode)", bm))
ext = [LON[ordk].min(), LON[ordk].max(), lat[jj].min(), lat[jj].max()]
for a, (nm, m) in zip(ax, panels):
    a.imshow(m, cmap=cmap, vmin=-0.5, vmax=29.5, extent=ext, aspect="auto", interpolation="nearest")
    a.set_title(nm, fontsize=10)
    meds = np.isin(m, [koppen.CODE["Csa"], koppen.CODE["Csb"], koppen.CODE["Csc"]]).sum()
    a.text(0.02, 0.02, f"Cs cells (30-72 N): {meds}", transform=a.transAxes, fontsize=9, bbox=dict(fc="w"))
fig.suptitle("Köppen classes over Europe (land > 0.5, T42 cells), tools/koppen.py rules (Peel et al. 2007); obs = reference tas + GPCP v2.3 through the same code")
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in koppen.CLASSES]
fig.legend(handles, [n for n, _ in koppen.CLASSES], ncol=15, fontsize=7, loc="lower center")
fig.subplots_adjust(bottom=0.2)
fig.savefig(FIG, dpi=110)
print("figure written")

def med(T, P):
    c = [koppen.classify(T[:, j, k], P[:, j, k]) for j, k in cells]
    return sum(x[:2] == "Cs" for x in c), sum(x[1] == "s" for x in c)
for nm in ("gate", "c4"):
    T, P = sets[nm]
    print(f"{nm}: Cs, any s: model T+P {med(T,P)}; model T + GPCP {med(T,Pr)}; obs T + model P {med(Tr,P)}; obs {med(Tr,Pr)}")
    # which half of the s rule the model meets and GPCP does not
    a = b = both = 0
    for j, k in cells:
        cm = koppen.classify(T[:, j, k], P[:, j, k]); co = koppen.classify(Tr[:, j, k], Pr[:, j, k])
        if cm[1] == "s" and co[1:2] != "s":
            sm = np.zeros(12, bool); sm[3:9] = True
            dry40 = Pr[sm, j, k].min() < 40
            third = Pr[sm, j, k].min() < Pr[~sm, j, k].max() / 3
            a += (not dry40) and third; b += dry40 and (not third); both += (not dry40) and (not third)
    print(f"  cells 's' in model, not in obs: GPCP fails only <40 mm: {a}; only < Pwwet/3: {b}; both: {both}")
