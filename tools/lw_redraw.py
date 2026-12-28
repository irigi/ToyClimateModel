#!/usr/bin/env python3
"""Row E2 of docs/plans/longwave-ozone.md, section 6: how often would another sample like the seen columns break any row of the owner's four parts?

    PY tools/lw_redraw.py selftest                 made-up rows, no column
    PY tools/lw_redraw.py run CONSTANTS.json       the seen `earth` + `held` columns redrawn 2000 times

The rows are those of the judging, computed by the judging tool's own functions (lw_judge.part1, part3, part4; part 2 by lw_practice.part2_rows, which
is checked against lw_judge.part2 there and here). Drawn with repetition inside groups, so that every draw has as many columns of each kind as the
judging's set: `earth` by vapour bin, `held` dry (below 0.01 kg m-2), between, moist (3 and more). In moist air that is the draw of lw_practice.
A row is broken where its size is beyond its limit; limits that hang on today's scheme are drawn too. Rows the reference cannot carry on the
full set are left out, as in the verdict; no other row is excused in a draw. Counted: the share of draws with at least one broken row; at most 15 %.
Printed beside it: the same if a draw also excuses a row whose drawn limit falls below the reference's error, as the judging tool would."""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lw_judge as j
import lw_practice as lp

DRAWS, SEED, LIMIT = 2000, lp.SEED, 0.15


def groups(kind, pw):
    """Index lists of the kinds of columns, `earth` first and in the order of its vapour bins (lw_practice.draw)."""
    earth = kind == "earth"
    out = [earth & (pw >= lo) & (pw < hi) for lo, hi in lp.BINS] + [~earth & (pw >= 3)]
    out += [s & a for s in (earth, ~earth) for a in (pw < 0.01, (pw >= 0.01) & (pw < 3))]
    assert (np.sum(out, 0) == 1).all(), "a column in no group or in two"
    return [np.nonzero(a)[0] for a in out if a.any()]


def draw(rng, g):
    return np.concatenate([rng.choice(x, len(x)) for x in g])


class Seen:
    """All numbers the four parts need, once; `rows(k)` gives the rows of the columns k."""
    def __init__(self, form):
        z, R, m = lp.seen()
        _, E = lp.errors(z, R, m, {"new": form})
        moist = np.nonzero(m & (z["pw"] >= 3))[0]
        self.new, self.today = (np.full((len(m), 3), np.nan) for _ in range(2))
        self.new[moist], self.today[moist] = E["new"], E["today"]
        F = {c: form.fluxes(z, c * 1e-6) for c in (0, 400, 800, 1600)}
        keep = np.nonzero(m)[0]
        cut = lambda y: {a: v[keep] for a, v in y.items()}
        self.z, self.F, self.new, self.today = cut(z), cut(F), self.new[keep], self.today[keep]
        self.ref, self.lev = ({c: R[f"c{c}_{s}"][keep] for c in F} for s in ("iso", "lev"))
        self.full, self.args = np.arange(len(keep)), (z, R, form, m)

    def rows(self, k):
        """name -> (size of the value, limit, reference cannot carry it)."""
        z, one = {a: v[k] for a, v in self.z.items()}, np.ones(len(k), bool)
        F, r, l = ({c: v[k] for c, v in y.items()} for y in (self.F, self.ref, self.lev))
        got = j.Rows()
        j.part1(got, z, {c: F[c] - r[c] for c in F}, {c: r[c] - l[c] for c in F}, r, one)
        j.part3(got, z, F, r, {c: r[c] - l[c] for c in F}, one)
        j.part4(got, z, F[400], r[400], one)
        out = {}
        for x in got.r:
            if not x["own"] or not x["part"].startswith(j.OWNER):
                continue
            assert x["state"] != "missing", x["name"]
            ratio = "ratio to the reference" in x["name"]
            name = x["part"][:2] + lp.plain(x["name"]) + (" low" if ratio else "")
            out[name] = (abs(x["value"]), x["limit"], x["state"] == "cannot be judged")
            if ratio:  # 0.7 to 1.4: as a second row, how far it may fall
                out[name] = (abs(np.log(x["value"] / np.sqrt(0.7 * 1.4))) if x["value"] > 0 else np.inf, np.log(np.sqrt(1.4 / 0.7)), False)
        a = k[self.z["pw"][k] >= 3]
        err, earth = j.ref_error(self.z), self.z["set"] == "earth"
        for n, (v, lim) in lp.part2_rows(self.z["pw"], earth, self.new, self.today, a).items():
            b = a[earth[a] == n.startswith("earth")]
            if ", vapour " in n:
                lo, hi = next(x for x in lp.BINS if n.endswith("vapour " + lp.label(*x)))
                b = b[(self.z["pw"][b] >= lo) & (self.z["pw"][b] < hi)]
            e = 0.0 if "+1 K" in n else j.rms(err["olr" if "OLR" in n else "down"][b])
            out["2 " + n] = (abs(v), lim, e > lim)
        return out

    def check(self):
        """On the full set: the same rows, values and states as the judging tool."""
        z, R, form, m = self.args
        want = {}
        for x in j.run(form, j.Today(), z, R).r:
            if x["own"] and x["part"].startswith(j.OWNER):
                want[x["part"][:2] + lp.plain(x["name"])] = x
        got = self.rows(self.full)
        assert {n.removesuffix(" low") for n in got} == set(want), set(want) ^ {n.removesuffix(" low") for n in got}
        for n, (v, l, off) in got.items():
            x = want[n.removesuffix(" low")]
            assert ("ratio" in n or abs(v - abs(x["value"])) < 1e-9 and abs(l - x["limit"]) < 1e-9) and off == (x["state"] == "cannot be judged") and (off or (v <= l) == (x["state"] == "ok")), (n, v, l, x)
        return got


def count(rows, k_of, draws, skip):
    """Per row the draws broken; draws with any; the same with the drawn excuse."""
    broken, any_, lenient = {}, 0, 0
    for _ in range(draws):
        r = {n: x for n, x in rows(k_of()).items() if n not in skip}
        bad = [n for n, (v, l, _) in r.items() if not v <= l]
        for n in bad:
            broken[n] = broken.get(n, 0) + 1
        any_ += bool(bad)
        lenient += any(not r[n][2] for n in bad)
    return broken, any_ / draws, lenient / draws


def run(path):
    import lw_b_form
    lw_b_form.use()
    S = Seen(lp.form(path))
    full = S.check()
    skip = {n for n, x in full.items() if x[2]}
    g, rng = groups(S.z["set"], S.z["pw"]), np.random.default_rng(SEED)
    broken, share, lenient = count(S.rows, lambda: draw(rng, g), DRAWS, skip)
    print("E2, seen columns:", path, "|", len(S.full), "columns in", len(g), "groups of", [len(x) for x in g], "|", DRAWS, "draws,", len(full), "rows of the owner's four parts")
    print("  left out, the reference cannot carry them:", ", ".join(sorted(skip)) or "none")
    print("  on the set itself broken:", ", ".join(n for n, (v, l, _) in full.items() if n not in skip and not v <= l) or "none")
    for n, c in sorted(broken.items(), key=lambda x: -x[1]):
        print("  %-62s broken in %5.1f %% | on the set %.3f of %.3f" % (n, 100 * c / DRAWS, *full[n][:2]))
    for p in "1234":
        r, rng = {n for n in full if n[0] != p}, np.random.default_rng(SEED)
        print("  part %s alone: %.1f %%" % (p, 100 * count(S.rows, lambda: draw(rng, g), DRAWS // 4, skip | r)[1]), "(500 draws)", flush=True)
    print("ANY ROW BROKEN IN %.1f %% OF THE DRAWS, limit 15 %%: %s | with the drawn excuse %.1f %%" % (100 * share, "met" if share <= LIMIT else "MISSED", 100 * lenient))


def selftest():
    kind = np.array(["earth"] * 12 + ["held"] * 9)
    pw = np.array([4, 4, 7, 7, 15, 15, 30, 30, 50, 50, 0.0, 1, 0, 0, 0, 1, 1, 9, 9, 9, 90.0])
    g, rng = groups(kind, pw), np.random.default_rng(1)
    assert sorted(np.concatenate(g).tolist()) == list(range(21)) and [len(x) for x in g] == [2, 2, 2, 2, 2, 4, 1, 1, 3, 2]
    for _ in range(20):
        k = draw(rng, g)
        assert all(np.isin(k, x).sum() == len(x) for x in g)
    y = np.array([0.0] * 9 + [1.0])  # one column in ten is bad: a draw of ten misses it with 0.9^10 = 0.349
    f = lambda k: {"a": (y[k].max(), 0.5, False), "b": (y[k].max(), 0.5, True), "c": (9.0, 1.0, False)}
    b, s, t = count(f, lambda: rng.integers(0, 10, 10), 4000, {"c"})
    assert abs(s - 0.651) < 0.03 and s == t and abs(b["a"] / 4000 - s) < 1e-12 and "c" not in b
    b, s, t = count(lambda k: {"b": f(k)["b"]}, lambda: rng.integers(0, 10, 10), 400, set())
    assert s > 0.5 and t == 0
    assert count(lambda k: {"a": (np.nan, 1.0, False)}, lambda: 0, 3, set())[1] == 1.0  # no number is a broken row
    print("groups, draws, counting: as expected")


if __name__ == "__main__":
    {"run": run, "selftest": selftest}[sys.argv[1]](*sys.argv[2:])
