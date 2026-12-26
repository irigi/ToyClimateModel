#!/usr/bin/env bash
# All runs of docs/plans/stable-column.md, section 6, once.   usage: tools/gabls1_runs.sh PROGRAM OUT LES_PROFILE
set -euo pipefail
prog=$1 out=$2 les=$3
[ -e "$out" ] && { echo "$out exists: every run is made once" >&2; exit 1; }
mkdir -p "$out"
cp "$prog" "$out/gabls1_program"
prog=$out/gabls1_program
sha256sum "$prog" >"$out/program.sha256"
one() { # name, options
  local name=$1 rc=0
  shift
  nice -n 10 timeout 3600 "$prog" "$out/$name" "$@" >"$out/$name.log" 2>&1 || rc=$?
  echo "$name rc $rc options: $*" >>"$out/runs.txt"
  return "$rc"
}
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
