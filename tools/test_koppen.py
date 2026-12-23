"""Test of tools/koppen.py (owner, 2026-12-17): climate classes per 365.25 days.

RULE (written before the change to the tool):

1. the same climate (temperatures and precipitation rates) gets the same class on a 6.1-day, a
   365.25-day and a 700-day year, for rates from desert to wet;
2. a calendar of 24 months with the same climate gives the same class as 12 months;
3. a calendar of one month does not fail, and is classified from its annual values;
4. a planet without seasons (no obliquity, circular orbit) is classified from annual values
   (SPEC.md 9.4.9), and the tool says so;
5. an Earth calendar (365.25 days, 12 months) keeps the classes of the earlier rules (checked
   against the Rust port on a real run in `crates/toyclim-core/src/atlas/koppen.rs`);
6. a place meeting both the "s" and the "w" criteria is "w" if its summer half is the wetter, else
   "s" (Peel et al. 2007, p. 1637; their Table 2, Herberton Post Office, is Cw), in `classify` and
   `classify_codes` alike (coordinator ruling on question 195, 2026-12-21).

Usage: .venv/bin/python -I tools/test_koppen.py
Writes small fake runs to a temporary directory; exits non-zero on a failure.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

TOOL = pathlib.Path(__file__).resolve().parent / "koppen.py"
sys.path.insert(0, str(TOOL.parent))
import koppen  # noqa: E402

DAY = 86400.0


def fake_run(d, year_days, nmonths, tas, precip_rate, orbit=None):
    """A run folder with a uniform monthly climatology on an 4 x 8 grid."""
    d.mkdir(parents=True)
    (d / "climatology").mkdir()
    nlat, nlon = 4, 8
    meta = {
        "truncation": 2,
        "grid": {"nlat": nlat, "nlon": nlon, "lat": list(np.radians([-60, -20, 20, 60])),
                 "lon": list(np.radians(np.arange(nlon) * 45.0)), "weights": [0.25] * 4},
        "calendar": {"year": year_days * DAY, "months": [f"M{m}" for m in range(nmonths)]},
        "config": {"orbit": orbit or {}},
    }
    (d / "meta.json").write_text(json.dumps(meta))
    t = np.broadcast_to(np.asarray(tas, float)[:, None, None], (nmonths, nlat, nlon))
    p = np.broadcast_to(np.asarray(precip_rate, float)[:, None, None], (nmonths, nlat, nlon))
    np.save(d / "climatology/monthly_tas.npy", t + 273.15)
    np.save(d / "climatology/monthly_precip.npy", p)
    (d / "climatology/sums.json").write_text(json.dumps({"monthly_count": [1] * nmonths}))
    return d


def run_tool(d):
    r = subprocess.run([sys.executable, "-I", str(TOOL), str(d), "-o", str(d / "k.png")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"tool failed on {d.name}: {r.stderr[-800:]}")
    codes = np.load(d / "climatology/koppen.npy")
    assert (codes == codes.flat[0]).all()
    return koppen.CLASSES[int(codes.flat[0])][0], r.stdout


def main():
    fails = []

    def check(what, ok, detail=""):
        print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}")
        if not ok:
            fails.append(what)

    tas = [7, 8, 9, 10, 12, 14, 16, 18, 16, 13, 10, 8]  # °C, mild
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        # 1. per 365.25 days, whatever the year
        by_year = {}
        for days in (6.1, 365.25, 700.0):
            got = []
            for r in (3e-7, 1e-6, 3e-6, 1e-5, 1e-4):
                c, _ = run_tool(fake_run(tmp / f"y{days}_{r}", days, 12, tas, [r] * 12))
                got.append(c)
            by_year[days] = got
        check("1. same classes on a 6.1-day and a 365.25-day year", by_year[6.1] == by_year[365.25],
              f"{by_year[6.1]} vs {by_year[365.25]}")
        check("1. same classes on a 700-day and a 365.25-day year", by_year[700.0] == by_year[365.25],
              f"{by_year[700.0]} vs {by_year[365.25]}")
        check("1. desert to wet (the test can fail)", by_year[365.25][0] == "BWk" and by_year[365.25][-1] == "Cfb",
              str(by_year[365.25]))
        # 2. 24 months
        mm = 365.25 * DAY / 12
        pmed = [100, 90, 70, 50, 30, 10, 2, 5, 30, 80, 100, 110]
        tmed = [10, 11, 13, 15, 19, 23, 26, 26, 22, 18, 14, 11]
        rates = [x / mm for x in pmed]
        c12, _ = run_tool(fake_run(tmp / "m12", 365.25, 12, tmed, rates))
        c24, _ = run_tool(fake_run(tmp / "m24", 365.25, 24, np.repeat(tmed, 2), np.repeat(rates, 2)))
        check("2. 24 months = 12 months", c12 == c24 == "Csa", f"{c12} {c24}")
        # 3. one month
        ca, _ = run_tool(fake_run(tmp / "ma", 365.25, 12, [np.mean(tmed)] * 12, [np.mean(rates)] * 12))
        try:
            c1, _ = run_tool(fake_run(tmp / "m1", 6.1, 1, [np.mean(tmed)], [np.mean(rates)]))
            check("3. one-month calendar = annual values", c1 == ca, f"{c1} {ca}")
        except AssertionError as e:
            check("3. one-month calendar does not fail", False, str(e)[-300:])
        # 4. no seasons
        cs, out = run_tool(fake_run(tmp / "flat", 365.25, 12, tmed, rates,
                                    orbit={"obliquity": 0.0, "eccentricity": 0.0}))
        check("4. no seasons: annual values", cs == ca and cs != c12, f"{cs} (seasonal {c12}, annual {ca})")
        check("4. no seasons: the tool says so", "annual values" in out, out.splitlines()[0] if out else "")
    # 6. both dry seasons: Herberton Post Office (Peel et al. 2007, Table 2)
    hp = [238.4, 229.7, 214.4, 86.0, 46.9, 33.3, 22.0, 18.2, 16.5, 25.3, 77.3, 137.9]
    ht = [23.2, 22.8, 21.9, 20.0, 17.9, 16.0, 15.5, 16.5, 18.6, 21.0, 22.4, 23.3]
    hw = list(np.roll(hp, -6))
    one = (koppen.classify(ht, hp), koppen.classify(ht, hw))
    many = tuple(koppen.CLASSES[koppen.classify_codes(np.array(ht)[:, None], np.array(x)[:, None])[0]][0]
                 for x in (hp, hw))
    check("6. both s and w: the wetter half decides (Herberton Cwa; rain moved to winter Csa)",
          one == many == ("Cwa", "Csa"), f"{one} {many}")
    print(f"test_koppen: {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
