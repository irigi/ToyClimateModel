"""Tables for the dry-air longwave error on Earth and item 7 (files of tools/earth_dry_lw.py).
    .venv/bin/python tools/earth_dry_lw_report.py DIR [--fig OUT.png]      limits: docs/progress.md, entry "2026-12-23 (2)" """
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dry_rain import BOXES, DATA, MLEN, regions
from earth_dry_lw import BINS

D = pathlib.Path(sys.argv[1])
z = dict(np.load(D / "globe.npz"))
L = np.concatenate([np.load(D / f"globe_l{i}.npy") for i in (0, 1)])
nb = len(BINS) - 1
b = np.digitize(z["pw"], BINS) - 1
lb = b[L[:, 0].astype(int)]
c = L[:, 0].astype(int)
lr = L[:, 1:4] - z["ref_nt"][c]  # line-by-line minus RRTMG, the same gases
err, cor, ins = np.zeros((nb, 2)), np.zeros((nb, 3)), np.zeros(nb)
w = z["w"]
W = w / w.sum()
print("vapour bin [kg/m2]  area  inside | L-R: OLR down (n) rms | error OLR down | ours-ref OLR down trop | with L-R added everywhere OLR down")
for k in range(nb):
    m, s = b == k, lb == k
    ins[k] = np.average(z["inside"][m], weights=w[m])
    cor[k] = lr[s].mean(0)
    err[k] = np.maximum(np.abs(lr[s, :2]).mean(0), (2.0, 3.0))
adj = np.where((ins < 0.9)[:, None], cor, 0.0)
d = z["ours"] - z["ref"]
dc = d - adj[b]
for k in range(nb):
    m, s = b == k, lb == k
    a = np.average(dc[m], axis=0, weights=w[m])
    r = np.average(d[m], axis=0, weights=w[m]) - cor[k]
    print("%5g-%-5g %6.3f %6.2f | %5.1f %5.1f (%d) rms %4.1f %4.1f | %4.1f %4.1f | %6.1f %6.1f %6.1f | %6.1f %6.1f" % (BINS[k], BINS[k + 1], W[m].sum(), ins[k], *cor[k, :2], s.sum(),
          *np.sqrt((lr[s, :2] ** 2).mean(0)), *err[k], *a, *r[:2]))
E_ = lambda m, x, ww: np.average(x[m], axis=0, weights=ww[m])
print("\nglobal mean ours-ref [OLR down trop]", E_(w > 0, dc, w).round(2), " uncorrected RRTMG", E_(w > 0, d, w).round(2))
dry = z["pw"] < 5
con = (W[dry, None] * dc[dry]).sum(0)
ce = (W[dry, None] * err[b[dry]]).sum(0)
print("contribution of columns < 5 kg/m2 to the global mean [OLR down]", con[:2].round(2), "reference error's share", ce.round(2), "area", W[dry].sum().round(3))
pr = np.load(DATA / "reference/derived/t42/pr.npy").astype(float)
land = np.load(DATA / "reference/derived/t42/land.npy").astype(float)
py = (pr * MLEN[:, None, None]).sum(0) if pr.ndim == 3 else pr * 365.25
print("GPCP annual rain, global mean [mm/yr]", np.average(py, weights=np.repeat(np.polynomial.legendre.leggauss(64)[1][:, None], 128, 1)).round(0))
x, _ = np.polynomial.legendre.leggauss(64)
R = regions(py, land, np.degrees(np.arcsin(x[::-1])), np.arange(128) * 360 / 128)


def show(n, m, q, qd, qb):
    ww = q["w"]
    e = E_(m, err[qb], ww)
    print("%-26s n%5d vapour %5.1f | ours-ref OLR %6.1f down %6.1f | error %4.1f %4.1f | inside %.2f | down ours %6.1f" % (n, m.sum(), E_(m, q["pw"], ww), *E_(m, qd, ww)[:2], *e, E_(m, q["inside"], ww), E_(m, q["ours"], ww)[1]))


def prep(f):
    q = dict(np.load(D / f))
    k = np.digitize(q["pw"], BINS) - 1
    return q, q["ours"] - q["ref"] - adj[k], k


print("\nregions")
show("globe", w > 0, z, dc, b)
show("all land", z["land"], z, dc, b)
show("sea", ~z["land"], z, dc, b)
show("driest land < 60", R["driest <60°"][z["j"], z["i"]], z, dc, b)
show("land, 500 mm and more", R["rest"][z["j"], z["i"]], z, dc, b)
B, bd, bb = prep("boxes.npz")
l2 = (B["lon"] + 180) % 360 - 180
box = lambda s, n, ww, e: B["land"] & (B["lat"] >= s) & (B["lat"] <= n) & (l2 >= ww) & (l2 <= e)
show("Antarctic winter (JJA)", B["land"] & (B["lat"] < -70), B, bd, bb)
show("Arctic winter (DJF)", B["lat"] > 70, B, bd, bb)
show("Tibet, year", box(30, 38, 78, 100), B, bd, bb)
show("Tibet, DJF", box(30, 38, 78, 100) & np.isin(B["month"], (11, 0, 1)), B, bd, bb)
for n, *q in BOXES[:3]:
    show(n, box(*q), B, bd, bb)
    show(n + ", DJF", box(*q) & np.isin(B["month"], (11, 0, 1)), B, bd, bb)
N, nd, ndb = prep("nights.npz")
k0 = N["step"] % 96 == 0  # the last snapshot is not at 00 UTC: its night cells were chosen for the wrong hour
nd, ndb = nd[k0], ndb[k0]
N = {k: v[k0] if len(v.shape) and len(v) == len(k0) else v for k, v in N.items()}
N["w"] = np.ones(len(N["ts"]))
cid = N["j"] * 128 + N["i"]
per = np.array([[nd[cid == k][:, 1].mean(), N["pw"][cid == k].mean(), err[ndb[cid == k]][:, 1].mean()] for k in N["cell"] if (cid == k).any()])
print("\nstation cells at night: %d stations, %d snapshots; ours-ref down: mean %.1f median %.1f min %.1f max %.1f, vapour %.1f, error %.1f; stations above +5: %d, below 0: %d" %
      (len(per), len(cid), per[:, 0].mean(), np.median(per[:, 0]), per[:, 0].min(), per[:, 0].max(), per[:, 1].mean(), per[:, 2].mean(), (per[:, 0] > 5).sum(), (per[:, 0] < 0).sum()))
o = np.argsort(per[:, 1])
print("  driest to wettest station: " + "  ".join("%s %.0f:%+.1f" % (np.array([n for n, k in zip(N["name"], N["cell"]) if (cid == k).any()])[k], per[k, 1], per[k, 0]) for k in o))

print("\nother gases [OLR down] global: CH4+N2O", E_(w > 0, z["ref"] - z["ref_nt"], w)[:2].round(2), "ozone", E_(w > 0, z["ref_o3"] - z["ref"], w)[:2].round(2))
print("\nswitching the dry constants off (a = 0) by bin: ours(a=0)-ours OLR, down")
for k in range(nb):
    m = b == k
    print("  %5g-%-5g %6.1f %6.1f" % (BINS[k], BINS[k + 1], *E_(m, z["ours_a0"] - z["ours"], w)[:2]))
print("  globe %.1f %.1f" % tuple(E_(w > 0, z["ours_a0"] - z["ours"], w)[:2]))

print("\ndoubled CO2: change of net down [top, tropopause]")
fo = z["ours"] - z["ours2"]
fr, fn = z["ref"] - z["ref2"], z["ref_nt"] - z["ref_nt2"]
fl = L[:, 1:4] - L[:, 4:7]
g = lambda x: E_(w > 0, x, w)[[0, 2]].round(2)
print("globe ours", g(fo), "RRTMG", g(fr), "RRTMG without CH4, N2O", g(fn), "ours-RRTMG", g(fo - fr))
dl = (fl - fn[c])[:, [0, 2]]
wl = np.array([W[b == k].sum() / (lb == k).sum() for k in lb])
print("line-by-line - RRTMG on %d columns: area-weighted" % len(c), np.average(dl, axis=0, weights=wl).round(2), "rms", np.sqrt((dl**2).mean(0)).round(2))
for k in range(nb):
    print("  %5g-%-5g ours" % (BINS[k], BINS[k + 1]), E_(b == k, fo, w)[[0, 2]].round(2), "RRTMG", E_(b == k, fr, w)[[0, 2]].round(2), "L-R", dl[lb == k].mean(0).round(2))

T = dict(np.load(D / "tilt.npz"))
tl = np.load(D / "tilt_l.npy")
tc = tl[:, 0].astype(int)
tb_ = np.digitize(T["pw"], BINS) - 1
td = T["ours"] - T["ref"]
tlr = tl[:, 1:4] - T["ref_nt"][tc]
print("\n54 degree run: ours - reference, clear sky [OLR, down]; raw RRTMG and corrected by the line-by-line of the same class")
def cls(q, sel):
    s = sel[tc]
    return tlr[s].mean(0) if s.any() else np.full(3, np.nan)
P = {}
for n, kk in (("end of winter/summer (restarts)", T["kind"] < 2),) + tuple((f"estimate, month {m + 1}", T["month"] == m) for m in (2, 5, 8, 11)):
    for q, reg in (("north pole", T["lat"] > 80), ("south pole", T["lat"] < -80), ("equator", abs(T["lat"]) < 10)):
        m = kk & reg
        co = cls(q, m)
        P[n, q] = E_(m, td, T["w"]) - co  # nan where no line-by-line column of that month exists
        print("%-32s %-10s vapour %5.1f Ts %5.1f inside %.2f | OLR %6.1f down %6.1f | L-R %5.1f %5.1f (n %d) | corrected OLR %6.1f down %6.1f" % (n, q, E_(m, T["pw"], T["w"]), E_(m, T["ts"], T["w"]), E_(m, T["inside"], T["w"]),
              *E_(m, td, T["w"])[:2], *co[:2], m[tc].sum(), *P[n, q][:2]))
    c0 = P[n, "equator"]
    raw = [E_(kk & g_, td, T["w"])[0] for g_ in (T["lat"] > 80, T["lat"] < -80, abs(T["lat"]) < 10)]
    print("   contrast against RRTMG alone: greenhouse (-OLR) %.1f" % -(0.5 * (raw[0] + raw[1]) - raw[2]))
    print("   contrast poles - equator, corrected: greenhouse (-OLR) %.1f, down %.1f" % (-(0.5 * (P[n, "north pole"] + P[n, "south pole"]) - c0)[0], (0.5 * (P[n, "north pole"] + P[n, "south pole"]) - c0)[1]))
m12 = T["kind"] == 2
yr = {q: E_(m12 & reg, td, T["w"]) for q, reg in (("p", abs(T["lat"]) > 80), ("e", abs(T["lat"]) < 10))}
print("estimate, year, RRTMG only: poles", yr["p"][:2].round(1), "equator", yr["e"][:2].round(1), "contrast greenhouse %.1f down %.1f" % (-(yr["p"] - yr["e"])[0], (yr["p"] - yr["e"])[1]))

if "--fig" in sys.argv:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    lab = ["<0.5", "0.5-1", "1-2", "2-5", "5-10", "10-20", "20-40", ">40"]
    for i, (a, t) in enumerate(zip(ax, ("Outgoing at the top", "Down at the ground"))):
        q = [[np.quantile(np.repeat(dc[b == k, i], 1), p) for p in (0.1, 0.9)] for k in range(nb)]
        y = [E_(b == k, dc, w)[i] for k in range(nb)]
        a.fill_between(range(nb), -err[:, i], err[:, i], color="#dddcd6", label="error of the reference")
        a.vlines(range(nb), *np.array(q).T, color="#2a78d6", lw=2, alpha=0.5, label="80 % of the columns")
        a.plot(range(nb), y, "o", color="#2a78d6", ms=8, label="mean")
        for k in range(nb):
            a.annotate("%+.0f" % y[k], (k, y[k]), xytext=(8, 4), textcoords="offset points", fontsize=9)
        a.axhline(0, color="#8a8983", lw=0.8)
        a.set(xticks=range(nb), xticklabels=[f"{l}\n{100 * W[b == k].sum():.0f} %" for k, l in enumerate(lab)], xlabel="water vapour in the column [kg m$^{-2}$], share of the globe", title=t)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    ax[0].set_ylabel("ours minus reference, clear sky [W m$^{-2}$]")
    ax[1].legend(frameon=False, fontsize=9)
    f.suptitle("Model Earth: error of our clear-sky longwave by water vapour")
    f.tight_layout()
    f.savefig(sys.argv[sys.argv.index("--fig") + 1], dpi=130)
