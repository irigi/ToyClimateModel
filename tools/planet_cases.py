#!/usr/bin/env python3
"""The cases of the planet round of January 2027 (docs/plans/planet-tests-january.md, sections 2 and 3), from the papers' cases.

    python3 tools/planet_cases.py write     writes cases/bench/planets_jan/*.toml
    python3 tools/planet_cases.py check     stops (1) if a file differs from what this program writes; prints the open places

Each case is an older case of ours with only the changes of its row here; the header of the new file names both. The smoothing time and the
cloud constants come from cases/bench/planets_jan/winner.toml.txt. The runs go in pieces (PIECES, tools/planet_round.sh), each with its own
means, so `start` of the means is day 0 in every file and the piece is what the means cover.
"""
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HERE = "cases/bench/planets_jan"
KS, MS, LIN = "cases/bench/kaspi_showman2015/ks15", "cases/bench/merlis_schneider2010/ms10", "cases/bench/linsenmeier2015/lin15_def"
PUB98 = ("radiation", "tau_q", "0.1001  # 98 Pa: published paper (J. Adv. Model. Earth Syst. 2, 13, p. 3); question 425")
KS_PAPER = [("radiation", "sw_path", '"vertical"'), ("moisture", "phases", '"vapour_liquid"')]
SHIELDS = [("surface", "ice_albedo", "[0.67, 0.30]  # visible, near-infrared; Shields et al. (2013), p. 719: cold bare ice"),
           ("surface", "snow_albedo", "[0.80, 0.68]  # same place: cold dry snow")]
SEA = ("boundary_layer", "ocean_scalar_roughness", '"smooth"  # repair 1')
RAIN = ("condensation", "reevaporation", "true  # repair 2")
FULL = [SEA, RAIN]
BTSETTL = ("star", "spectrum", '"reference/spectra/trappist1_btsettl_2600.txt"  # BT-Settl 2600 K, Fe/H 0: Fauchez et al. (2020), Table 1')
CO2_355 = ("atmosphere", "composition", "{ N2 = 0.999645, CO2 = 0.000355 }  # Yang et al. (2013), Table 1, group 6")
S0 = ("orbit", "allow_inconsistent", "true  # the sunlight is what is varied; star and orbit are Earth's")

# name: (old case, days of a piece, first day, pieces, {grid: step in minutes}, changes, winner's clouds?, other smoothing?)
CASES = {}
for speed in ("fast", "slow"):
    for pa, more in (("980", []), ("98", [PUB98])):
        CASES[f"i1_{speed}_{pa}"] = (f"{MS}_{speed}_paper_t21", 500, 0, 8, {21: 20, 42: 10}, more, False, False)
CASES["i1_fast_98_other"] = (f"{MS}_fast_paper_t21", 500, 0, 8, {21: 20}, [PUB98], False, True)
for name, old, t21, t42, more in (("rot1", "rot1_p2_t21", 20, 15, []), ("rot2", "rot2_p2_t21", 20, 10, []), ("rot4", "rot4_dt10_p2_t21", 10, 7.5, []),
                                  ("g16", "g16_p2_t21", 20, 15, []), ("s600", "s600_p2_t21", 20, 15, [S0]), ("s1000", "s1000_p2_t21", 20, 15, [S0])):
    CASES[f"i2_{name}"] = (f"{KS}_{old}", 365, 0, 11, {21: t21, 42: t42}, KS_PAPER + more, False, False)
for bar in (1, 3):
    CASES[f"i9_{bar}bar"] = (f"{KS}_p{bar}_iso_p2_t21", 365, 0, 11, {21: 20, 42: 15}, KS_PAPER, False, False)
CASES["i3_ben1"] = ("cases/bench/thai/ben1_land_t21", 366, 0, 11, {21: 20}, [BTSETTL], False, False)
CASES["i3_hab1"] = ("cases/bench/thai/hab1_info_t21", 366, 0, 20, {21: 20}, [RAIN], True, False)
for sun in (1200, 1600, 2000):
    CASES[f"i6_s{sun}"] = (f"cases/bench/info46/i6_s{sun}_t21", 360, 0, 20, {21: 20}, FULL, True, False)
CASES["i6_s1200_355"] = ("cases/bench/info46/i6_s1200_t21", 360, 0, 20, {21: 20}, FULL + [CO2_355], True, False)
for planet, days in (("2600k", 366), ("3000k", 363), ("3700k", 355)):
    CASES[f"i4_{planet}"] = (f"cases/bench/info46/i4_{planet}_t21", days, 0, 20, {21: 20}, FULL, True, False)
for star in ("sun", "adleo"):
    CASES[f"i5_{star}"] = (f"cases/bench/info46/i5_{star}_t21", 365, 0, 49, {21: 20}, FULL + SHIELDS, True, False)
for tilt, day, step in (("o00", 18000, 20), ("o23p5", 28800, 20), ("o54", 10800, 20), ("o60", 7200, 20), ("o90", 7200, 15)):
    CASES[f"i7_{tilt}"] = (f"{LIN}_{tilt}_t21_cont", 360, day, 20, {21: step}, FULL, True, False)
CASES["i7_o54_other"] = (f"{LIN}_o54_t21_cont", 360, 10800, 20, {21: 20}, FULL, True, True)
PAPER = {"i1": "Merlis & Schneider (2010)", "i2": "Kaspi & Showman (2015)", "i9": "Kaspi & Showman (2015)", "i3": "THAI, Fauchez et al. (2020)",
         "i4": "Kopparapu et al. (2017)", "i6": "Yang et al. (2013)",
         "i5": "Shields et al. (2013)", "i7": "Linsenmeier et al. (2015)"}


def repairs(name, win):
    """The changes of a case that the tuning's winner has kept."""
    keep = {SEA: win["repairs"]["smooth_sea"], RAIN: win["repairs"]["drying_rain"]}
    return [c for c in CASES[name][5] if keep.get(c, True)]


def winner():
    return tomllib.loads((ROOT / HERE / "winner.toml.txt").read_text())


def put(text, section, key, value):
    """Sets one key; adds the key, or the section at the end, if it is not there. `section` None: above the first section."""
    head, sep = ("", "") if section is None else (rf"(?m)^\[{re.escape(section)}\]\n", f"[{section}]\n")
    m = re.search(head, text) if section else re.match("", text)
    if m is None:
        return f"{text.rstrip()}\n\n{sep}{key} = {value}\n"
    end = re.compile(r"(?m)^\[").search(text, m.end())
    a, b = m.end(), end.start() if end else len(text)
    body, n = re.subn(rf"(?m)^{re.escape(key)} = .*$", lambda _: f"{key} = {value}", text[a:b])
    if not n:
        body = f"{body.rstrip()}\n{key} = {value}\n" + ("\n" if end else "")
    return text[:a] + body + text[b:]


def make(name, grid, win):
    old, days, first, pieces, steps, _, clouds, other = CASES[name]
    changes = repairs(name, win)
    # the old case without its remarks on lines of their own; its header stays the place for the paper's constants
    t = "\n".join(x for x in (ROOT / f"{old}.toml").read_text().splitlines() if not x.startswith("#")) + "\n"
    what = f"Planet tests of January 2027, {name}: {PAPER[name[:2]]}, T{grid} L26, {pieces} pieces of {days} d from day {first}"
    top = [("description", f'"{what}"'), ("truncation", grid), ("dt", f'"{steps[grid] * 60:g}s"'), ("length", f'"{first + pieces * days}day"'), ("diagnostics_every", '"1day"')]
    if name[:2] in ("i2", "i9"):
        top.append(("output_every", f'"{days}day"'))
    for k, v in top:
        t = put(t, None, k, v)
    for c in changes:
        t = put(t, *c)
    if clouds:
        for k, v in win["clouds"].items():
            t = put(t, "clouds", k, repr(v))
    for k, v in (("order", "4"), ("tau", f'"{win["smoothing_other" if other else "smoothing"]}"'), ("conserve_energy", "true  # repair 3" if win["repairs"]["energy_smoothing"] else "false")):
        t = put(t, "diffusion", k, v)
    t = put(t, "climatology", "start", '"0day"')
    done = sorted({f"{s}.{k}" for s, k, _ in changes})
    head = [f"# {what}.", "# WRITTEN BY tools/planet_cases.py, do not edit. Rules, rows and limits: docs/plans/planet-tests-january.md.",
            f"# From {old}.toml, where the paper's constants and what we do otherwise are named. Changed: grid, step, length, output;",
            f"#   {', '.join(done) + '; ' if done else ''}[diffusion]{'; [clouds]' if clouds else ''}."]
    if first:
        head.append(f"# Starts from a labelled copy of an old end state, day {first} (question 431 A), its first ten years are left out.")
    if name == "i3_ben1":
        head.append("# The star is the protocol's BT-Settl spectrum; the judged case of 19 December has a blackbody (decided on 1 January 2027: judged anew).")
    if name[:2] in ("i4", "i6") and name != "i6_s1200_355":
        head.append("# KNOWN FAULT: without CO2 our longwave can hardly cool the vapour high up (question 394); every row of this case is touched by it.")
    if name == "i6_s1200_355":
        head.append("# Information beside the sweep without CO2: the paper's own sensitivity run with 355 ppm (T_s 237.5 K against 230.0, albedo 0.45 in both).")
    if other:
        head.append("# Twin: the smoothing time that was not chosen.")
    if win["open"]:
        head.append("# OPEN PLACES (smoothing time" + (", cloud constants" if clouds else "") + "): today's values stand in until the winner is there. Not to be run.")
    return "\n".join(head) + "\n" + t.strip() + "\n"


def files(win):
    return {f"{n}_t{g}.toml": make(n, g, win) for n, c in CASES.items() for g in c[4]}


def main():
    if sys.argv[1:] not in (["write"], ["check"]):
        raise SystemExit(__doc__)
    win = winner()
    want, folder = files(win), ROOT / HERE
    if sys.argv[1] == "write":
        for n, t in want.items():
            (folder / n).write_text(t)
    have = {f.name: f.read_text() for f in folder.glob("*.toml")}
    bad = sorted(n for n in want.keys() | have.keys() if want.get(n) != have.get(n))
    if bad:
        raise SystemExit(f"not as this program writes them: {', '.join(bad)}")
    print(f"{len(want)} cases as planned; " + ("the winner's values are OPEN" if win["open"] else f"values from {win['source']}"))


if __name__ == "__main__":
    main()
