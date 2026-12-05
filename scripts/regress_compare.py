#!/usr/bin/env python3
"""Compare two toyclim run directories for `scripts/regress --against` (SPEC.md §9.5.4).

Every file must exist on both sides and be byte-identical, except JSON sidecars
(`meta.json`, `restart.json`), which are compared after dropping the keys that legitimately
differ between builds and schema versions: the git hash, the version string and the config
echo. Scalars, grids, σ levels, planet constants and calendars in them must still agree
exactly. The run-health record (`run_health.json` and the `run_health` key of `meta.json`,
added 2026-12-04) is a diagnostic that the reference build may not write; it is left out
(its result-neutrality is checked separately: the 2026-12-04/05 entry of docs/progress.md).

Usage: regress_compare.py <ref_run_dir> <new_run_dir>     (exit 0 = identical)
"""
import json
import pathlib
import sys

VOLATILE = {"git_hash", "toyclim_version", "config"}
# top-level meta.json keys and whole files of the run-health record (diagnostic only)
DIAGNOSTIC_KEYS = {"run_health"}
DIAGNOSTIC_FILES = {"run_health.json"}


def files(root):
    return sorted(p.relative_to(root) for p in root.rglob("*")
                  if p.is_file() and p.name not in DIAGNOSTIC_FILES)


def strip(v):
    if isinstance(v, dict):
        return {k: strip(x) for k, x in v.items() if k not in VOLATILE}
    return v


def main():
    ref, new = (pathlib.Path(a) for a in sys.argv[1:3])
    fr, fn = files(ref), files(new)
    bad = []
    for p in sorted(set(fr) ^ set(fn)):
        bad.append(f"only in {'ref' if p in fr else 'new'}: {p}")
    for p in sorted(set(fr) & set(fn)):
        a, b = (ref / p).read_bytes(), (new / p).read_bytes()
        if p.suffix == ".json":
            ja, jb = json.loads(a), json.loads(b)
            for j in (ja, jb):
                if isinstance(j, dict):
                    for k in DIAGNOSTIC_KEYS:
                        j.pop(k, None)
            if strip(ja) != strip(jb):
                bad.append(f"json differs: {p}")
        elif a != b:
            bad.append(f"bytes differ: {p}")
    n = len(set(fr) & set(fn))
    if bad:
        print(f"DIFFER ({len(bad)} of {n} files):")
        for line in bad[:20]:
            print("  " + line)
        if len(bad) > 20:
            print(f"  ... {len(bad) - 20} more")
        sys.exit(1)
    print(f"identical ({n} files)")


if __name__ == "__main__":
    main()
