#!/usr/bin/env python3
"""Case files for the joint P5 sweep (owner decision on the P5 sweep proposal, 2026-12-01).

    python tools/p5_sweep.py case BASE.toml OUT.toml --desc "..." [--set section.key=value ...]

Copies a base case and sets keys in its sections, as text (comments kept): a key that
exists in the section is replaced, a missing one is added after the section header, a
missing section is appended. Values are TOML literals (strings in quotes).
"""
import argparse
import pathlib
import re


def set_key(text, section, key, value):
    lines = text.split("\n")
    head = f"[{section}]"
    try:
        i = next(n for n, l in enumerate(lines) if l.strip() == head)
    except StopIteration:
        return text.rstrip("\n") + f"\n\n{head}\n{key} = {value}\n"
    j = i + 1
    while j < len(lines) and not lines[j].lstrip().startswith("["):
        if re.match(rf"\s*{re.escape(key)}\s*=", lines[j]):
            lines[j] = f"{key} = {value}"
            return "\n".join(lines)
        j += 1
    lines.insert(i + 1, f"{key} = {value}")
    return "\n".join(lines)


def make_case(base, out, desc, sets, note=""):
    text = pathlib.Path(base).read_text()
    text = re.sub(r'^description = ".*"$', f'description = "{desc}"', text, count=1, flags=re.M)
    for s in sets:
        k, v = s.split("=", 1)
        section, key = k.strip().rsplit(".", 1)
        text = set_key(text, section, key, v.strip())
    # drop the old header comments (before "schema"), write ours
    body = text[text.index("schema"):]
    hdr = (f"# P5 joint sweep (owner decision of 2026-12-01). {note}\n"
           f"# Base: {base}. Overrides: {', '.join(sets) if sets else 'none'}.\n"
           f"# Run: toyclim run --config <this> --out out/p5/<stage>/<name>\n")
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out).write_text(hdr + body)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("case")
    c.add_argument("base")
    c.add_argument("out")
    c.add_argument("--desc", required=True)
    c.add_argument("--note", default="")
    c.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    make_case(a.base, a.out, a.desc, a.set, a.note)


if __name__ == "__main__":
    main()
