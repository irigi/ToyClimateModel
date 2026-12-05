#!/usr/bin/env python3
"""Stage E of the joint P5 sweep: the T42 version of a T21 sweep case.

    python tools/p5_t42.py IN.toml OUT.toml --desc "..."

Takes the T21 case and changes only what the P4 T42 control (cases/bench/p4_q13cap/t42_r3.toml)
changes against its T21 sibling (a_cap320.toml): truncation 42, dt 15 min, the T42 snapshot
fields and the T42 SST / sea-ice files. Everything else (physics knobs, stations, climatology
window) is kept.
"""
import argparse
import pathlib
import re

T42 = pathlib.Path(__file__).resolve().parent.parent / "cases/bench/p4_q13cap/t42_r3.toml"


def top(text, key):
    return re.search(rf"^{key} = .*$", text, flags=re.M).group(0)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--desc", required=True)
    a = ap.parse_args()
    ref = T42.read_text()
    text = pathlib.Path(a.src).read_text()
    for key in ("truncation", "dt", "output_fields"):
        text = re.sub(rf"^{key} = .*$", top(ref, key), text, count=1, flags=re.M)
    text = text.replace("reference/derived/t21/", "reference/derived/t42/")
    text = re.sub(r'^description = ".*"$', f'description = "{a.desc}"', text, count=1, flags=re.M)
    text = (f"# P5 joint sweep stage E: T42 version of {a.src} (truncation, dt, snapshot fields and\n"
            f"# SST / sea-ice files as in {T42.relative_to(T42.parents[3])}; nothing else changed).\n"
            + text)
    pathlib.Path(a.out).write_text(text)


if __name__ == "__main__":
    main()
