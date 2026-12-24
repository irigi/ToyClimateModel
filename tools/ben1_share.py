#!/usr/bin/env python3
"""THAI Ben 1: our longwave against the line-by-line one on the sampled cells of our last state, and in kelvin.

    python tools/ben1_share.py OURS.npz PLANET.npy ... [--fig OUT.png]      (files of `ben1_lbl.py planet`)

(ii) of the plan: one common shift dT of all temperatures at which the reference OLR equals our own OLR;
(iii) the ground: change of the downward flux over 4 sigma Ts^3, an upper limit (air and ground held apart)."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ben1_columns import heating
SB = 5.670374419e-8

a = [x for x in sys.argv[1:] if not x.startswith("--")]
fig = a.pop() if "--fig" in sys.argv else None
z = np.load(a[0])
x = np.concatenate([np.load(f) for f in a[1:]])
c = x[:, 0].astype(int)
w, day, ts = z["all_w"][c], z["all_day"][c], x[:, 1]
W = np.stack([w, w * day, w * (1 - day)])
W /= W.sum(1, keepdims=True)
n = 27
f = x[:, 4:].reshape(len(x), 7, n)  # ours net, lbl up, down, +N2N2 up, down, the same at -10 K
r = lambda v: np.round(W @ v, 2)
print("cells", len(x), " sample Ts [globe day night]", r(ts), " all cells", np.round([(z["all_w"] * z["all_ts"]).sum()], 2))
print("OLR  ours", r(x[:, 2]), " lbl", r(f[:, 1, 0]), " lbl+N2N2", r(f[:, 3, 0]), " ours-ref", r(x[:, 2] - f[:, 3, 0]))
print("down ours", r(x[:, 3]), " lbl", r(f[:, 2, -1]), " lbl+N2N2", r(f[:, 4, -1]), " ours-ref", r(x[:, 3] - f[:, 4, -1]))
gh = SB * ts**4
print("greenhouse sigma Ts4 - OLR: ours", r(gh - x[:, 2]), "ref", r(gh - f[:, 3, 0]))
for name, sel in (("globe", 0), ("day", 1), ("night", 2)):
    o, r0, r1 = W[sel] @ x[:, 2], W[sel] @ f[:, 3, 0], W[sel] @ f[:, 5, 0]
    print("(ii) %-6s reference OLR %.2f, at -10 K %.2f; shift for ours %.2f: %.2f K" % (name, r0, r1, o, 10 * np.log(o / r0) / np.log(r0 / r1)))
for name, sel in (("day", 1), ("night", 2)):
    d = W[sel] @ (x[:, 3] - f[:, 4, -1])
    print("(iii) %-6s ground: %.1f W/m2 less, over 4 sigma Ts^3 = %.2f: %.1f K" % (name, d, W[sel] @ (4 * SB * ts**3), -d / (W[sel] @ (4 * SB * ts**3))))
ph = z["all_ph"][c]
H = [heating(ph, v) for v in (f[:, 0], f[:, 1] - f[:, 2], f[:, 3] - f[:, 4])]
p = 0.5 * (ph[:, 1:] + ph[:, :-1]) / 100
for name, sel in (("day", 1), ("night", 2)):
    print("heating K/day,", name, "\n  hPa ours lbl lbl+N2N2")
    for k in range(0, 26, 2):
        print("  %6.1f" % (W[sel] @ p[:, k]) + "".join("%8.2f" % (W[sel] @ h[:, k]) for h in H))
if fig:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = ("#d95926", "#8a8983", "#2a78d6")
    g, ax = plt.subplots(1, 3, figsize=(13, 5), sharey=True)
    for s, l in ((1, "day half"), (2, "night half")):
        ax[0].plot(W[s] @ z["all_t"][c], W[s] @ p, "-" if s == 1 else "--", color="k", label=l + " (air)")
        ax[0].plot([W[s] @ ts], [1000], "o" if s == 1 else "s", color="k", mfc="none", label=l + " (ground)")
    ax[0].set(xlabel="temperature [K]", ylabel="pressure [hPa]", yscale="log", ylim=(1050, 2), title="our last state")
    for k, (s, l) in enumerate(((1, "day half"), (2, "night half"))):
        for h, q, m in zip(H, col, ("ours", "line by line, CO2 lines only", "line by line with N2-N2 (reference)")):
            ax[k + 1].plot(W[s] @ h, W[s] @ p, color=q, label=m)
        ax[k + 1].axvline(0, color="#cccccc", lw=0.8)
        ax[k + 1].set(xlabel="longwave heating [K/day]", title=l)
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].legend(frameon=False, fontsize=8)
    g.suptitle("THAI Ben 1: longwave heating of our columns, our scheme against the line-by-line reference")
    g.tight_layout()
    g.savefig(fig, dpi=130)
