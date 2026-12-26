#!/usr/bin/env bash
# All runs of docs/plans/stable-column.md, section 6, once.   usage: tools/gabls1_runs.sh PROGRAM OUT LES_PROFILE
# Only if the scorer finds F and F3 too far apart: tools/gabls1_runs.sh --finer OUT   (F1, the check of F3)
set -euo pipefail
failed=0
one() { # name, options; a failed run is listed and the others still run
  local name=$1 rc=0
  shift
  nice -n 10 timeout 3600 "$prog" "$out/$name" "$@" >"$out/$name.log" 2>&1 || rc=$?
  echo "$name rc $rc options: $*" >>"$out/runs.txt"
  [ "$rc" = 0 ] || failed=1
}
if [ "$1" = --finer ]; then
  out=$2 prog=$2/gabls1_program
  [ -e "$out/F1" ] && { echo "F1 is there already" >&2; exit 1; }
  one F1 --dz 1.5625 --dt 2.5
  tail -n 1 "$out/runs.txt"
  exit "$failed"
fi
prog=$1 out=$2 les=$3
[ -e "$out" ] && { echo "$out exists: every run is made once" >&2; exit 1; }
mkdir -p "$out"
cp "$prog" "$out/gabls1_program"
prog=$out/gabls1_program
sha256sum "$prog" >"$out/program.sha256"
one F --dz 6.25 --dt 10
one F3 --dz 3.125 --dt 5
one F-g0 --dz 6.25 --dt 10 --keys "gustiness = 0.0"
one F-h0 --dz 6.25 --dt 10 --keys "frictional_heating = false"
one G25 --dz 25 --dt 10
one G50 --dz 50 --dt 10
one G100 --dz 100 --dt 10
one O --dt 10
one O15 --dt 900
one O30 --dt 1800
one S.csv --surface-law "$les"
cat "$out/runs.txt"
exit "$failed"
