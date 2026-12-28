#!/bin/bash
# TEST ONLY: the Earth at T21 with a smoothing time of 2.4 h and of 12 h (docs/plans/earth-smoothing-t21.md).
#   TEST_ONLY_run.sh ARM      ARM = 2p4h or 12h: 12 years, one piece (own folder) a year, 1 thread, nice 10
# Started again after a break of the computer it goes on with the first year that is not finished; an unfinished folder is kept
# under another name. A year in which the MODEL stopped itself (its log names the step) gets yNN.done with the code and is never tried
# again: that is the result. Any other end (killed, disk, time limit) leaves no .done and can be started again.
# Return codes: 7 usage, 8 this arm is at work, 9 a checksum, 10 less than 10 GB free, 12 time limit of a year, 13 ended by a
# signal; else the program's own.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd) || exit 7
O=${TOYCLIM_SMOOTH:-$ROOT/out/smooth-t21}/$1
BIN=${LADDER_ROOT:-$ROOT/../tcm-wt-maps}/out/ladder/sea/bin/toyclim_ladder_sea
CASE=cases/bench/smooth_t21/TEST_ONLY_earth_t21_$1.toml
BIN_SHA=7762c585cbe85353f8472ddbe8cae5781e60106a7c47842548a7638ff1e6c133
case "$1" in
2p4h) CASE_SHA=aafa125929a97bd7fd336845864b0b2210b0fa1762f5d6eef2cd302ed28d4611 ;;
12h) CASE_SHA=84ef7ab3c9ae4e3e07a3c63b12387a55221b4445b940d921cdd024d95e0f77a8 ;;
*) sed -n 2,9p "$0"; exit 7 ;;
esac
LAST=${2:-12}
LIMIT=21600  # 6 h a year, counted only while the computer is awake; timed: 1.5 h
cd "$ROOT" && mkdir -p "$O" || exit 7
exec 9>"$O/lock"
flock -n 9 || { echo "$1 is at work"; exit 8; }
sum() { sha256sum "$1" 2>/dev/null | cut -c1-64; }
[ "$(sum "$BIN")" = "$BIN_SHA" ] && [ "$(sum "$CASE")" = "$CASE_SHA" ] || { echo "not the program or the case of the plan"; exit 9; }

before=
for y in $(seq -w 1 "$LAST" | sed 's/^.$/0&/'); do
  d=$O/y$y
  if [ -e "$d.done" ]; then
    [ "$(cat "$d.done")" = 0 ] || { echo "y$y ended with $(cat "$d.done"): not tried again"; exit 1; }
    before=$d
    continue
  fi
  [ ! -e "$d" ] || mv "$d" "$d.unfinished.$(date +%s)" || exit 7
  [ "$(df --output=avail -k "$O" | tail -1)" -ge $((10 * 1024 * 1024)) ] || { echo "less than 10 GB free"; exit 10; }
  days=$(python3 -c "print(365.25 * int('$y'))")
  echo "y$y start $(date -Is)"
  RAYON_NUM_THREADS=1 nice -n 10 "$BIN" run --config "$CASE" --length "${days}day" ${before:+--restart "$before/restart"} --out "$d" >"$d.log" 2>&1 9>&- &
  p=$! n=0 stopped=
  trap 'stopped=13; kill $p 2>/dev/null' TERM INT HUP
  while kill -0 $p 2>/dev/null; do
    sleep 5 9>&-
    n=$((n + 5))
    [ $n -lt $LIMIT ] || { stopped=12; kill $p; break; }
  done
  wait $p; rc=$?
  trap - TERM INT HUP
  rc=${stopped:-$rc}
  echo "y$y end rc=$rc $(date -Is)"
  if [ "$rc" != 0 ]; then
    [ -z "$stopped" ] && [ "$rc" -lt 128 ] && grep -qE 'step [0-9]+ \(t = ' "$d.log" && { echo "$rc" >"$d.done"; echo "the model stopped itself: a result"; }
    exit "$rc"
  fi
  echo 0 >"$d.done"
  before=$d
done
echo "$1: $LAST years done"
