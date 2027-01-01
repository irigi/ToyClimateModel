#!/bin/bash
# The start runs of the Earth tuning (docs/plans/earth-tuning.md, sections 1 and 6, branch tuning-plan). NOT before the coordinator's word.
#   run.sh start [LANE ...]   the lanes side by side; without a name: t42_12h (4 threads), t21_12h and t21_2p4h (1 thread each)
#   run.sh stop               ends all lanes; a year that is not finished is lost, finished years stay
#   run.sh status             finished years, computing time, disk
# With TUNING_SET=r1, r2 or more in front: the lanes that tools/tuning_rounds.py planned (candidates; winner and start), in out/tuning/SET;
# `start` without a name then starts all of them.
# TUNING_TOOL: another tool than tuning_rounds.py for the cases and checks (tools/tuning_coupled.py: the coupled run and the 400/800 ppm pair).
# LANE: t42_12h, t42_2p4h (the fallback: only if 12 h does not hold), t21_12h, t21_2p4h. One piece (own folder yNN) a year, the first is
# left out. After a stop, a kill or a break of the computer the same `start` goes on with the first year that is not finished; its folder is
# kept under another name. A year in which the MODEL stopped itself gets yNN.done with its code and is never tried again: that is a result.
# Computing time is counted awake only (paused, asleep and switched off are not); a lane that has computed 24 h stops: ask the owner, then
# touch LANE/owner_said_go_on in the output folder.
# Return codes: 0 all years, 1 the model stopped itself or a check failed, 7 usage, 8 at work already, 9 a checksum, 10 disk, 13 ended by a
# signal, 14 the 24 h are reached; else the program's own.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd) && cd "$ROOT" || exit 7
SET=${TUNING_SET:-start}
O=${TUNING_START:-$ROOT/out/tuning/$SET}  # another folder: trial with a stand-in for the model, no checksums
SELF=cases/bench/tuning/run.sh
PY=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
BIN=$O/bin/toyclim_0e78bc8
LANES="t42_12h t42_2p4h t21_12h t21_2p4h" ALL="t42_12h t21_12h t21_2p4h" TOOL=tools/tuning_start.py SUMS=cases/bench/tuning/run.sha256
if [ "$SET" != start ]; then
  TOOL=${TUNING_TOOL:-tools/tuning_rounds.py} SUMS=$O/run.sha256
  PLAN=$("$PY" $TOOL lanes) && [ -n "$PLAN" ] || { echo "no plan for the set $SET"; exit 7; }  # lines: lane, first year, last year, threads
  LANES=$(awk '{printf "%s ", $1}' <<<"$PLAN") ALL=$LANES
fi
FREE=12 DAY=${TUNING_DAY:-86400} NAP=${TUNING_NAP:-5}
say() { echo "$(date '+%F %T') $lane $*" | tee -a "$O/$lane/done.txt"; }
free() { df --output=avail -BG "$O" | tail -1 | tr -dc 0-9; }
note() { printf "%s\n" "$1" >"$2.new" && sync "$2.new" && mv "$2.new" "$2"; }  # whole or not at all
code() { grep -xE '[0-9]+' "$1.done" 2>/dev/null; }                              # an empty or broken .done is no end of a year
computed() { local f s=0; for f in "$O/$lane"/y*.seconds; do [ -s "$f" ] && s=$((s + $(cat "$f"))); done; echo $s; }  # all attempts
threads() { [ "$SET" = start ] || { awk -v l="$1" '$1 == l {print $4}' <<<"$PLAN"; return; }; case $1 in t42_*) echo 4 ;; *) echo 1 ;; esac; }
years() { [ "$SET" = start ] || { awk -v l="$1" '$1 == l {print $2, $3}' <<<"$PLAN"; return; }; case $1 in t42_12h) echo 14 16 ;; t42_2p4h) echo 12 14 ;; *) echo 13 18 ;; esac; }  # the first is left out

run_lane() {
  exec 9>"$O/$lane/lock"
  flock -n 9 || { echo "$lane is at work already"; exit 8; }
  ! pgrep -f -- "--out $O/$lane/y" >/dev/null || { say "a model of an earlier start is still at work"; exit 8; }
  [ -n "$TUNING_START" ] || sha256sum -c --quiet "$SUMS" || { say "a checksum differs"; exit 9; }
  read -r first last <<<"$(years "$lane")"
  before=$O/$lane/state p= stopped=
  trap 'stopped=13; [ -z "$p" ] || kill "$p" 2>/dev/null' TERM INT HUP
  for y in $(seq "$first" "$last"); do
    d=$O/$lane/y$y c=$(code "$O/$lane/y$y")
    if [ -n "$c" ]; then
      [ "$c" = 0 ] || { say "y$y: the model stopped itself, or a stop of the plan (3), with code $c; not tried again"; exit 1; }
      "$PY" $TOOL after "$d" "$lane" "$y" || { say "y$y is marked as done but is not whole"; exit 1; }
      before=$d/restart
      continue
    fi
    [ -z "$stopped" ] || { say "ended by a signal"; exit 13; }
    [ -f "$before/restart.json" ] || { say "no restart in $before"; exit 1; }
    n0=$(computed)
    [ "$n0" -lt "$DAY" ] || [ -e "$O/$lane/owner_said_go_on" ] || { say "$n0 s computed, years $y to $last are left: ask the owner"; exit 14; }
    [ "$(free)" -ge $FREE ] || { say "$(free) GB free, $FREE needed"; exit 10; }
    [ -n "$TUNING_START" ] || sha256sum -c --quiet "$SUMS" || { say "a checksum differs before y$y"; exit 9; }  # a case or tool changed meanwhile
    old=$d.unfinished_$(date +%s)
    [ ! -e "$d" ] || mv "$d" "$old" || exit 7
    [ ! -e "$d.seconds" ] || mv "$d.seconds" "$old.seconds" || exit 7
    "$PY" $TOOL case "$lane" "$y" "$d.toml" || { say "the case of y$y"; exit 1; }
    [ -z "$stopped" ] || { say "ended by a signal"; exit 13; }
    say "y$y: start, $(free) GB free"
    (
      trap - TERM INT HUP
      exec 9>&-
      RAYON_NUM_THREADS=$(threads "$lane") exec nice -n 10 "$BIN" run --config "$d.toml" --restart "$before" --length "$(python3 -c "print($y * 365.25)")day" --out "$d" >"$d.log" 2>&1
    ) &
    p=$! n=0 cut=
    while kill -0 "$p" 2>/dev/null; do
      sleep "$NAP" 9>&- &
      wait $!  # so that a signal is answered at once
      n=$((n + NAP))
      [ $((n % 60)) -ge "$NAP" ] || note $n "$d.seconds"  # once a minute, so that a lost attempt counts too
      [ -z "$cut$stopped" ] || { kill "$p" 2>/dev/null; continue; }  # again, if the signal came before the model was there
      [ "$(free)" -ge 10 ] || cut=10
      [ $((n0 + n)) -lt "$DAY" ] || [ -e "$O/$lane/owner_said_go_on" ] || cut=14
      [ -z "$cut" ] || kill "$p" 2>/dev/null
    done
    wait "$p"; rc=$?
    p=
    note $n "$d.seconds"
    if [ $rc = 0 ]; then  # finished, also if a signal came in the last seconds
      "$PY" $TOOL after "$d" "$lane" "$y" 2>&1 | tee -a "$O/$lane/done.txt"
      ok=${PIPESTATUS[0]}
      [ "$ok" != 3 ] || { sync -f "$d" && note 3 "$d.done" || { say "could not write the end of y$y"; exit 10; }; say "y$y: a stop of the plan, see above: a result, not tried again"; exit 1; }  # 3: tuning_coupled.py
      [ "$ok" = 0 ] || { say "y$y: not as planned"; exit 1; }
      sync -f "$d" && note 0 "$d.done" || { say "could not write the end of y$y"; exit 10; }
      say "y$y: done, $n s of computing"
    else
      [ -z "$stopped" ] || { say "y$y: ended by a signal; the same command makes it again"; exit 13; }
      [ -z "$cut" ] || { say "y$y: cut ($cut: 10 disk, 14 the 24 h); the same command makes it again"; exit "$cut"; }
      [ $rc -ge 128 ] || ! grep -qE 'step [0-9]+ \(t = ' "$d.log" || { note $rc "$d.done"; say "y$y: THE MODEL STOPPED ITSELF, code $rc: a result"; exit 1; }
      say "y$y: failed with code $rc, not by the model's own stop; see its log"
      exit $rc
    fi
    before=$d/restart
  done
  say "all years done; nothing is read yet"
}

case "$1" in
lane)
  lane=$2
  case " $LANES " in *" $lane "*) ;; *) exit 7 ;; esac
  mkdir -p "$O/$lane" && run_lane ;;
start)
  shift
  [ $# -gt 0 ] || set -- $ALL
  for lane; do case " $LANES " in *" $lane "*) ;; *) echo "no lane $lane"; exit 7 ;; esac; done
  exec 8>"$O/lock"
  flock -n 8 || { echo "at work already"; exit 8; }
  kids=()
  trap 'kill "${kids[@]}" 2>/dev/null' TERM INT HUP
  for lane; do bash $SELF lane "$lane" 8>&- & kids+=($!); done
  note $$ "$O/pid"
  bad=0
  for k in "${kids[@]}"; do
    while kill -0 "$k" 2>/dev/null; do wait "$k"; done
    wait "$k" || bad=$?
  done
  rm -f "$O/pid"
  echo "$(date '+%F %T') all lanes ended, code $bad"
  exit $bad ;;
stop)
  p=$(cat "$O/pid" 2>/dev/null)
  if [ -n "$p" ] && ! flock -n "$O/lock" true && tr '\0' ' ' <"/proc/$p/cmdline" 2>/dev/null | grep -q "run.sh start"; then kill "$p" && echo "stopping $p; wait for \"all lanes ended\""; else echo "not at work"; fi ;;
status)
  for lane in $LANES; do
    [ -e "$O/$lane/done.txt" ] || continue
    echo "$lane: $(computed) s computed, unfinished attempts included; $(du -sh "$O/$lane" | cut -f1); $(tail -1 "$O/$lane/done.txt")"
    for f in "$O/$lane"/y*.log; do [ -e "${f%.log}.done" ] || grep -a "  day " "$f" | tail -1 | cut -c1-90; done
  done
  echo "$(free) GB free" ;;
*) sed -n 2,17p "$0"; exit 7 ;;
esac
