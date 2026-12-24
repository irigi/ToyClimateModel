#!/usr/bin/env python3
"""Does shallower mixing cool the lowest air and warm the air above it over the open sea 60-40 S? A reading of saved T21 runs.
Plan with all rules: docs/plans/mixing-depth-reading.md.

    P=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
    $P tools/mixing_depth.py pairs      # do the runs of a pair differ in ri_crit only? (configurations and bytes, no temperatures)
    $P tools/mixing_depth.py unchanged  # step 1: runs with ri_crit 1 only: the pattern against ERA5, the noise, the trial of the rows
    $P tools/mixing_depth.py changed    # step 2: the change; needs step 1

ri_crit sets the depth and the strength of the mixing together; nothing here separates them. Output: out/mixing-depth/.
"""
import filecmp
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import water_budget as wb  # noqa: E402  first: it limits the threads
import numpy as np  # noqa: E402

OUT = wb.ROOT / "out/mixing-depth"
P4, P5 = wb.DATA / "out/p4", wb.DATA / "out/p5/B"
ERA5 = wb.ROOT / "out/southern-ocean-air/era5_surface.npz", wb.ROOT.parent / "tcm-wt-physfix3/out/sea-air/era5_monthly.npz"
SETS = ["h07_t085_pf", "h07_t085_pt", "h07_t0_pf", "h07_t0_pt", "h08_t085_pf", "h08_t085_pt", "h08_t0_pf", "h08_t0_pt"]
R10 = {s: P5 / f"r10_{s}" for s in SETS} | {"h07_t0_pf": P5.parent / "A/a1"}  # the sweep did not repeat its own starting point
GROUPS = {"L26": [(P4 / "q13bl/a_ref", P4 / "q13bl/d_ric025")], "L30": [(P4 / "q13res/v2_l30", P4 / "q13res/v3_l30ric025")],
          "L32": [(P4 / "q13res/v4_l32", P4 / "q13res/v5_l32ric025")], "P5": [(R10[s], P5 / f"r025_{s}") for s in SETS]}
YEAR, SIGMA_L = 365.25, 0.9925468
ROWS = ["60 m", "925 hPa", "850 hPa", "700 hPa"]
WANT = np.array([-1, -1, 1, 1])  # the expected direction of the change
PARTS = {"year": list(range(12)), "May-Oct": list(range(4, 10)), "Nov-Apr": [10, 11, 0, 1, 2, 3]}
LATE = range(3, 12)  # April to December: the months of year 1 after the start-up
T95 = 2.228  # Student's t, two-sided 95 %, 10 degrees of freedom


# ---- pure functions (tested) ------------------------------------------------------------------------------------------------
def interp(p, nodes, x):
    """x [level, cell] on the pressures nodes [level, cell], rising downward, at p [row, cell], linear in ln p; the end values outside."""
    p, nodes = np.log(p), np.log(nodes)
    k = np.clip((nodes[None] < p[:, None]).sum(1), 1, len(nodes) - 1)
    lo, hi = np.take_along_axis(nodes, k - 1, 0), np.take_along_axis(nodes, k, 0)
    f = np.clip((p - lo) / (hi - lo), 0, 1)
    return (1 - f) * np.take_along_axis(x, k - 1, 0) + f * np.take_along_axis(x, k, 0)


def when(step, dt):
    """(year from 0, month from 0) of the state after `step` steps; a year's last state belongs to it."""
    day = step * dt / 86400
    y = int(np.ceil(day / YEAR - 1e-9)) - 1
    return y, min(int((day - y * YEAR) / (YEAR / 12) - 1e-9), 11)


def noise(d):
    return T95 * np.sqrt(np.mean(np.square(d), axis=0))


def word(e, n, b, same=None):
    """The plan's table. e: change in the expected direction, n: noise, b: difference from ERA5, same: signs in a group of pairs."""
    if e > n and e > 0.2 * abs(b):
        return "yes" if same is None or same else "undecided"
    if e < -n:
        return "opposite"
    return "no" if e + n < 0.2 * abs(b) else "undecided"


def pattern(b):
    """(warm below, cold above) of the four differences from ERA5."""
    return bool(b[0] >= 0.5 and b[1] >= 0.5), bool(b[3] <= -1.0 and b[2] <= b[1] - 1.0)


def above(w850, w700):
    w = (w850, w700)
    if "opposite" in w:
        return "undecided" if "yes" in w else "opposite"
    return "yes" if "yes" in w else "no" if w == ("no", "no") else "undecided"


def verdict(used, pattern=True):
    """used: {group: (word below, word above)}, None for a half that is not used; pattern: does any group show either half?"""
    if not pattern:
        return "these runs cannot judge: the pattern is absent at T21"
    b, a = ([x[h] for x in used.values() if x[h]] for h in (0, 1))
    yes_b, yes_a = (len(x) >= 2 and set(x) == {"yes"} for x in (b, a))
    if len(b) >= 2 and set(b) <= {"no", "opposite"}:
        return "speaks against" + (", though the air above warms" if yes_a else "")
    if yes_b and yes_a:
        both = sum(all(x) for x in used.values())
        return "supports the candidate" if both >= 2 else "undecided: both halves say yes, but not in the same groups"
    if yes_b:
        return "only below" if len(a) >= 2 else "undecided: below yes, above cannot be judged"
    if yes_a:
        return "only above" if len(b) >= 2 else "undecided: above yes, below cannot be judged"
    return "undecided"


# ---- runs ---------------------------------------------------------------------------------------------------------------------
class Run:
    def __init__(self, path):
        self.path = path
        self.meta = json.loads((path / "meta.json").read_text())
        g = self.meta["grid"]
        self.lat, self.lon, self.sig = np.degrees(g["lat"]), np.degrees(g["lon"]), np.array(self.meta["sigma"])
        self.w = np.repeat(np.array(g["weights"])[:, None], g["nlon"], 1)
        self.dt = 1200.0  # all cases: dt = "20min"; checked against the last file, which is the end of year 2
        every = round(self.meta["output_interval_s"] / self.dt)
        steps = sorted(int(f.stem[2:]) for f in (path / "fields").glob("t_[0-9]*.npy"))
        if abs(steps[-1] * self.dt / 86400 - 2 * YEAR) > 1e-6:
            raise SystemExit(f"{path}: the last field is not the end of year 2")
        self.steps = [s for s in steps[1:] if s % every == 0]

    def field(self, name, step):
        return np.load(self.path / f"fields/{name}_{step:06d}.npy").astype(float)

    def monthly(self, name):
        return np.load(self.path / f"climatology/monthly_{name}.npy").astype(float)

    def sea(self):
        return (self.field("land", self.steps[0]) == 0) & (self.monthly("sic") < 0.01)

    def air(self):
        """Air minus sea surface [year, month, row, lat, lon], monthly means of the 5-day snapshots."""
        s, n = np.zeros((2, 12, 4) + self.w.shape), np.zeros((2, 12))
        for step in self.steps:
            y, m = when(step, self.dt)
            ps, ts = (self.field(k, step).ravel() for k in ("ps", "ts"))
            p = np.stack([SIGMA_L * ps] + [np.full_like(ps, x) for x in (92500, 85000, 70000)])
            x = interp(p, self.sig[:, None] * ps, self.field("t", step).reshape(len(self.sig), -1)) - ts
            s[y, m] += x.reshape((4,) + self.w.shape)
            n[y, m] += 1
        if n.min() < 5:
            raise SystemExit(f"{self.path}: a month with fewer than 5 snapshots")
        return s / n[:, :, None, None, None]


def band(x, mask, r, months=range(12), rows=None):
    """Mean of [month, ..., lat, lon] over the open sea 60-40 S (or the given rows), every month with the same weight."""
    j = ((r.lat >= -60) & (r.lat <= -40)) if rows is None else np.isin(np.arange(len(r.lat)), rows)
    v = []
    for m in months:
        w = mask[m] * r.w * j[:, None]
        v.append((np.where(w > 0, x[m], 0) * w).sum((-2, -1)) / w.sum())
    return np.mean(v, axis=0)


def bilinear(a, la, lo, lat, lon):
    """[..., la, lo] at the points of lat x lon; missing where a neighbour is missing."""
    if la[0] > la[-1]:
        a, la = a[..., ::-1, :], la[::-1]
    i = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    f = ((lat - la[i]) / (la[i + 1] - la[i]))[:, None]
    x = ((lon - lo[0]) % 360) / (lo[1] - lo[0])
    j = np.floor(x).astype(int) % len(lo)
    g, k = x - np.floor(x), (j + 1) % len(lo)
    y = (1 - f) * a[..., i, :] + f * a[..., i + 1, :]
    return (1 - g) * y[..., j] + g * y[..., k]


def era5(r):
    """Air minus sea surface [month, row, lat, lon] and at 2 m [month, lat, lon]; levels within 15 hPa of the ground or below it left out."""
    s, a = (np.load(f) for f in ERA5)
    f = lambda d, k: bilinear(d[k].astype(float), d["lat"], d["lon"], r.lat, r.lon)  # noqa: E731
    sst, t2, ps, t, lev = f(s, "sst"), f(s, "t2"), f(a, "sp"), f(a, "t"), 100.0 * a["level"]
    o = np.argsort(lev)
    lev, t = lev[o], t[:, o]
    out = np.full((12, 4) + r.w.shape, np.nan)
    for m in range(12):
        for j in range(len(r.lat)):
            for i in range(len(r.lon)):
                p0 = ps[m, j, i]
                ok = lev < p0 - 1500
                nodes = np.append(lev[ok], p0)[:, None]
                x = np.append(t[m, ok, j, i], t2[m, j, i])[:, None]
                out[m, :, j, i] = interp(np.array([[SIGMA_L * p0], [92500], [85000], [70000]]), nodes, x)[:, 0] - sst[m, j, i]
    return out, t2 - sst


def rules():
    """Fingerprint of the plan and the tool: step 2 only reads a step 1 made with the same rules."""
    h = hashlib.sha256()
    for f in (wb.ROOT / "docs/plans/mixing-depth-reading.md", pathlib.Path(__file__)):
        h.update(f.read_bytes())
    return h.hexdigest()


def tell(lines, *a):
    print(*a)
    lines.append(" ".join(str(x) for x in a))


def show(x):
    return " ".join(f"{v:+7.2f}" for v in np.atleast_1d(x))


# ---- the steps ------------------------------------------------------------------------------------------------------------------
def flat(d, at=""):
    if isinstance(d, dict):
        return {k: v for a, b in d.items() for k, v in flat(b, f"{at}.{a}").items()}
    return {at: d}


FREE = ("output_fields", "description")  # what may differ besides ri_crit


def pairs():
    bad = 0
    for g, ps in GROUPS.items():
        for a, b in ps:
            ma, mb = (json.loads((x / "meta.json").read_text()) for x in (a, b))
            fa, fb = flat(ma["config"]), flat(mb["config"])
            d = {k: (fa.get(k), fb.get(k)) for k in fa.keys() | fb.keys() if fa.get(k) != fb.get(k) and k.rsplit(".", 1)[-1] not in FREE}
            ok = [(k.rsplit(".", 1)[-1], v[1]) for k, v in d.items()] == [("ri_crit", 0.25)] and all(v[0] in (None, 1.0) for v in d.values())
            ok = ok and ma["git_hash"] == mb["git_hash"] and ma["sigma"] == mb["sigma"]
            bad += not ok
            print(f"{g:4s} {a.name:18s} {b.name:18s} commit {ma['git_hash']} {mb['git_hash']} differ in {d} -> {'clean' if ok else 'NOT CLEAN'}")
    a, s = P4 / "q13bl/a_ref/fields", P4 / "q13scr/s1_ref/fields"
    names = sorted(f.name for f in a.glob("*.npy"))
    _, other, miss = filecmp.cmpfiles(a, s, names, shallow=False)
    print(f"a_ref and s1_ref: {len(names)} fields of a_ref, {len(other)} differ, {len(miss)} not in s1_ref")
    return 1 if bad or other else 0


def unchanged():
    say = []
    first = Run(GROUPS["L26"][0][0])
    ref, ref2 = era5(first)
    data = {g: [(r := Run(a), r.air(), r.sea()) for a, _ in ps] for g, ps in GROUPS.items()}
    ok = np.isfinite(ref).all(1) & np.isfinite(ref2)
    sea = np.all([s for v in data.values() for _, _, s in v], axis=0) & ok
    tell(say, "open-sea cell-months in the band:", int((sea * ((first.lat >= -60) & (first.lat <= -40))[:, None]).sum()))
    tell(say, "ERA5, air minus sea:", show(band(ref, sea, first)), "| 2 m", show(band(ref2, sea, first)))
    tell(say, "\nmodel minus ERA5, ri_crit 1, year 2, K:", *ROWS, "2 m")
    res = {"rules": rules(), "bias": {}, "pattern": {}, "noise": {}, "trial": {}}
    for g, v in data.items():
        b = np.mean([band(x[1], sea, r) for r, x, _ in v], axis=0) - band(ref, sea, first)
        b2 = np.mean([band(r.monthly("tas") - r.monthly("tos"), sea, r) for r, _, _ in v]) - band(ref2, sea, first)
        w, c = pattern(b)
        res["bias"][g], res["pattern"][g] = b.tolist(), [w, c]
        tell(say, f"  {g:4s} {show(b)} | {b2:+.2f} | warm below: {w}, cold above: {c}")
    b = np.mean(list(res["bias"].values()), axis=0)
    for part, months in PARTS.items():
        mm = [m for m in months if m in LATE]
        d = np.array([band(x[1], sea, r, mm) - band(x[0], sea, r, mm) for v in data.values() for r, x, _ in v])
        n = noise(d)
        res["noise"][part] = n.tolist()
        tell(say, f"\n{part}: year 2 minus year 1, {len(d)} runs, mean {show(d.mean(0))}, N {show(n)}")
        if part == "year":
            hits = np.zeros(4, int)
            for i in range(len(d)):
                rest = noise(np.delete(d, i, 0))
                hits += [word(WANT[h] * d[i, h], rest[h], b[h]) in ("yes", "opposite") for h in range(4)]
                tell(say, f"  {show(d[i])}")
            res["trial"] = hits.tolist()
            tell(say, f"false alarms of {len(d)}:", *hits, "-> not used:", *[r for r, h in zip(ROWS, hits) if h > 2] or ["none"])
    if not any(any(x) for x in res["pattern"].values()):
        tell(say, "VERDICT:", verdict({}, False))
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(OUT / "sea.npy", sea)
    (OUT / "unchanged.json").write_text(json.dumps(res, indent=1))
    (OUT / "unchanged.txt").write_text("\n".join(say) + "\n")


def group_words(d, d2, halves, res, g):
    """Words of the four heights. d: changes [pair, row], d2: change at 2 m, halves: {part: changes [row]}."""
    n, b, out = np.array(res["noise"]["year"]), res["bias"][g], []
    for h in range(4):
        e = WANT[h] * d[:, h]
        same = None if len(d) == 1 else (e > 0).sum() >= 7
        w = word(e.mean(), n[h], b[h], same)
        if w == "yes" and any(WANT[h] * x[h] < -res["noise"][p][h] for p, x in halves.items()):
            w = "undecided"
        if w == "yes" and h == 0 and d2 > n[0]:
            w = "undecided"
        out.append(w if res["trial"][h] <= 2 else "not used")
    return out


def changed():
    res = json.loads((OUT / "unchanged.json").read_text())
    if res["rules"] != rules():
        raise SystemExit("step 1 was made with another plan or tool: run it again, and say so in the record")
    if not any(any(x) for x in res["pattern"].values()):
        raise SystemExit("VERDICT: " + verdict({}, False) + " (step 2 is not read)")
    sea, say, used = np.load(OUT / "sea.npy"), [], {}
    tell(say, "change, ri_crit 0.25 minus 1, year 2, K:", *ROWS, "| 2 m")
    tell(say, "noise N", show(res["noise"]["year"]))
    for g, ps in GROUPS.items():
        d, dt2, half, extra, rows = [], [], {p: [] for p in list(PARTS)[1:]}, [], []
        for a, b in ps:
            ra, rb = Run(a), Run(b)
            x = rb.air()[1] - ra.air()[1]
            d.append(band(x, sea, ra))
            dt2.append(band(rb.monthly("tas") - ra.monthly("tas"), sea, ra))
            for p in half:
                half[p].append(band(x, sea, ra, PARTS[p]))
            js = [j for j in range(len(ra.lat)) if -60 <= ra.lat[j] <= -40]
            rows.append([band(x, sea, ra, rows=[j]) for j in js])
            extra.append([(band(ra.monthly(k), sea, ra), band(rb.monthly(k), sea, rb)) for k in ("pblh", "huss", "lhf")])
        d, h2, half, ex = np.array(d), float(np.mean(dt2)), {p: np.mean(v, 0) for p, v in half.items()}, np.mean(extra, 0)
        words = group_words(d, h2, half, res, g)
        acted = bool(ex[0, 1] <= 0.8 * ex[0, 0])
        hi = above(words[2], words[3]) if "not used" not in words[2:] else next((w for w in words[2:] if w != "not used"), "not used")
        w, c = res["pattern"][g]
        use = (w and acted and words[0] != "not used", c and acted and hi != "not used")
        used[g] = (words[0] if use[0] else None, hi if use[1] else None)
        tell(say, f"\n{g}: {show(d.mean(0))} | {h2:+.2f}\n   words: " + "; ".join(f"{r} {x}" for r, x in zip(ROWS, words)))
        tell(say, "   share of the difference from ERA5: " + " ".join(f"{q:+.2f}" for q in WANT * d.mean(0) / np.abs(res["bias"][g])))
        tell(say, f"   below: {words[0]} ({'used' if use[0] else 'not used'}), above: {hi} ({'used' if use[1] else 'not used'})")
        for p, v in half.items():
            tell(say, f"   {p} {show(v)} (N {show(res['noise'][p])})")
        for j, v in zip(js, np.mean(rows, 0)):
            tell(say, f"   {ra.lat[j]:.1f} {show(v)}")
        tell(say, f"   mixed layer {ex[0, 0]:.0f} -> {ex[0, 1]:.0f} m (acted: {acted}); humidity 2 m {1e3 * ex[1, 0]:.2f} -> {1e3 * ex[1, 1]:.2f} g/kg; latent heat {ex[2, 0]:.1f} -> {ex[2, 1]:.1f} W m-2")
        if len(d) > 1:
            for s, v in zip(SETS, d):
                tell(say, f"     {s:12s} {show(v)}")
    tell(say, "\nVERDICT:", verdict(used), f"((below, above) by group: {used}). Depth and strength of the mixing are not separated.")
    tell(say, "\nbeside, no verdict: ri_crit 0.5 minus 1")
    for n, ps in (("P5", [(R10[s], P5 / f"r05_{s}") for s in SETS]), ("v1, other program", [(P4 / "q13bl/a_ref", P4 / "q13res/v1_ric05")])):
        tell(say, f"  {n}: {show(np.mean([band(Run(b).air()[1] - Run(a).air()[1], sea, Run(a)) for a, b in ps], 0))}")
    (OUT / "changed.txt").write_text("\n".join(say) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("pairs", "unchanged", "changed"):
        raise SystemExit(__doc__)
    sys.exit({"pairs": pairs, "unchanged": unchanged, "changed": changed}[sys.argv[1]]())
