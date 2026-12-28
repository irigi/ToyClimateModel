#!/bin/bash
# THAI Ben 1 with 12 h smoothing, information (docs/plans/investigation-dry-planet.md, section J; question 328). 3 threads, nice 10.
#   tools/ben1_tau12_run.sh check    every check, starts no program
#   tools/ben1_tau12_run.sh run      61 days as judged, compared bitwise with the judged run; then the run of 1098 days
# Stops on: checksum, existing folder, < 10 GB free, return code, a start that differs, a missing record. The program itself stops as in the
# judged run (spectral Courant number above 1.0 for 24 steps, values that are not finite).
W=$(cd "$(dirname "$0")/.." && pwd); cd "$W" || exit 1; O=out/ben1tau12; C=cases/bench/thai; J=out/bench/thai_ben1_accept
B=out/physfix/bin/toyclim_main_9938585
say() { echo "$(date '+%F %T') $*" | tee -a $O/done.txt; }
halt() { say "STOP: $*"; exit 1; }
guard() { # output folder
  sha256sum -c --quiet $C/TEST_ONLY_ben1_tau12.sha256 || halt "checksum of program, cases or judged run differs"
  [ ! -e "$1" ] || halt "$1 exists"
  [ "$(df -BG --output=avail out | tail -1 | tr -dc 0-9)" -ge 10 ] || halt "less than 10 GB free"
}
go() { # case, output folder, days
  guard "$2"; local t0 rc; t0=$(date +%s)
  RAYON_NUM_THREADS=3 OMP_NUM_THREADS=1 timeout 36000 nice -n 10 $B run --config "$1" --out "$2" --length "$3day" > "$2.log" 2>&1
  rc=$?; say "$2 to day $3 rc=$rc wall=$(($(date +%s) - t0))s threads=3"
  [ $rc = 0 ] || halt "$2 rc=$rc"
  [ -f "$2/run_health.json" ] || halt "$2: no health record"
}
mkdir -p $O
case $1 in
  check) guard $O/start; guard $O/run; say "check passed" ;;
  run)
    guard $O/start; guard $O/run; say "started, pid $$, $(git rev-parse --short HEAD)"
    go $C/TEST_ONLY_ben1_start_t21.toml $O/start 61
    python3 - $J $O/start <<'P' | tee -a $O/done.txt
import sys
from pathlib import Path
j, s = map(Path, sys.argv[1:])
new = sorted(f for f in (s / "fields").glob("*.npy") if not f.name.startswith("t_"))
assert len(new) == 8, [f.name for f in new]
assert all(f.read_bytes() == (j / "fields" / f.name).read_bytes() for f in new), "fields differ"
a, b = ((x / "diagnostics.csv").read_text().splitlines()[:3] for x in (j, s))
assert len(b) == 3 and a == b, "diagnostics differ"
print("    start: 8 fields and the first rows bitwise as in the judged run")
P
    [ "${PIPESTATUS[0]}" = 0 ] || halt "the start is not the judged run's"
    go $C/TEST_ONLY_ben1_tau12_t21.toml $O/run 1098
    say "all done" ;;
  *) sed -n '2,6p' "$0"; exit 2 ;;
esac
