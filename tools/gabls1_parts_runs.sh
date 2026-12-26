#!/usr/bin/env bash
# All runs of docs/plans/stable-column.md, section 9, once.   usage: tools/gabls1_parts_runs.sh PROGRAM OUT
# Only for a rule whose fine runs are too far apart: tools/gabls1_parts_runs.sh --finer OUT RULE   (RULE-F1)
set -euo pipefail
failed=0
declare -A options=([C]='--keys;ri_crit = 0.25' [H]='--rule;depth' [B]='--rule;height' [L]='--rule;local')
one() { # rule, grid, options of the grid; a failed run is listed and the others still run
  local name=$1-$2 rc=0 IFS=';' rule
  rule=(${options[$1]})
  shift 2
  nice -n 10 timeout 3600 "$prog" "$out/$name" "${rule[@]}" "$@" >"$out/$name.log" 2>&1 || rc=$?
  IFS=' '
  echo "$name rc $rc options: ${rule[*]} $*" >>"$out/runs.txt"
  [ "$rc" = 0 ] || failed=1
}
if [ "$1" = --finer ]; then
  out=$2 prog=$2/gabls1_program
  [ -e "$out/$3-F1" ] && { echo "$3-F1 is there already" >&2; exit 1; }
  one "$3" F1 --dz 1.5625 --dt 2.5
  tail -n 1 "$out/runs.txt"
  exit "$failed"
fi
prog=$1 out=$2
[ -e "$out" ] && { echo "$out exists: every run is made once" >&2; exit 1; }
mkdir -p "$out"
cp "$prog" "$out/gabls1_program"
prog=$out/gabls1_program
sha256sum "$prog" >"$out/program.sha256"
for r in C H B L; do
  one "$r" F --dz 6.25 --dt 10
  one "$r" F3 --dz 3.125 --dt 5
  one "$r" O --dt 10
  one "$r" O30 --dt 1800
done
cat "$out/runs.txt"
exit "$failed"
