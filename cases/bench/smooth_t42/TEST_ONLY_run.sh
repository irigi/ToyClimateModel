#!/bin/bash
# TEST ONLY: the long Earth test at T42, 12 h smoothing against 2.4 h, step 10 min (docs/plans/earth-smoothing-t21.md, sections 5 and 7).
#   cases/bench/smooth_t42/TEST_ONLY_run.sh LAST      LAST = the last model year; 7 is the first, 7 and 8 are left out
# Both runs side by side, 4 threads each, nice 10, one piece (own folder) a year; the next year starts when both have ended and the stop
# rule (tools/earth_smoothing_long.py check) is silent. After a break of the computer, a kill or a full disk the same command goes on with
# the years that are not finished; an unfinished folder is kept under another name. A year in which the MODEL stopped itself gets a .done
# with its code and is never tried again; a test that has "not held" (file NOT_HELD) never goes on.
# 24 h (question 405): computing time, summed over the finished years of each run; time paused, asleep or switched off is not counted.
# Once it is reached no new year starts, unless the file owner_said_go_on lies in the output folder.
# Return codes: 0 all years, 3 NOT HELD, 5 the stop rule could not be read, 7 usage, 8 at work already, 9 a checksum, 10 disk,
# 12 time limit of a year, 13 ended by a signal, 14 a run has computed 24 h and years are left; 1 the model stopped itself in the control or failed otherwise.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd) && cd "$ROOT" || exit 7
O=${TOYCLIM_LONG:-$ROOT/out/smooth-t42}  # another folder: trial with a stand-in for the model, no checksums
PY=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
BIN=$O/bin/toyclim_1f372f342b52
LAST=$1 FIRST=7 FREE=20 YEAR=4 LIMIT=${LONG_LIMIT:-28800} DAY=${LONG_DAY:-86400}  # GB that stay free, GB one year of both runs takes at most, s a year, s in all
case "$LAST" in 9|1[0-4]) ;; *) sed -n 2,13p "$0"; exit 7 ;; esac
exec 9>"$O/lock"
flock -n 9 || { echo "at work already"; exit 8; }
say() { echo "$(date '+%F %T') $*" | tee -a "$O/done.txt"; }
declare -A pid=()  # the models at work, by run; a finished one is taken out, so that no foreign process can be hit
end_models() { [ ${#pid[@]} = 0 ] || { kill "${pid[@]}" 2>/dev/null; wait "${pid[@]}" 2>/dev/null; }; }
halt() { end_models; say "STOP ($1): $2"; exit "$1"; }
free() { df --output=avail -BG "$O" | tail -1 | tr -dc 0-9; }
note() { printf "%s\n" "$1" >"$2.new" && sync "$2.new" && mv "$2.new" "$2" || halt 10 "could not write $2"; }  # whole or not at all
ended() { grep -qxE "[0-9]+" "$1.done" 2>/dev/null; }  # an empty or broken .done is no end of a year
computed() {  # s of the finished years of a run
  local f s=0
  for f in "$O/$1"/y*.seconds; do [ "$(cat "${f%.seconds}.done" 2>/dev/null)" = 0 ] && s=$((s + $(cat "$f"))); done
  echo $s
}
whole() { [ -f "$1/run_health.json" ] && [ -f "$1/restart/restart.json" ]; }
stopped_itself() { [ "$1" -lt 128 ] && grep -qE 'step [0-9]+ \(t = ' "$2"; }
[ ! -e "$O/LAST" ] || [ "$(cat "$O/LAST")" = "$LAST" ] || halt 7 "the number of years was fixed as $(cat "$O/LAST")"
[ ! -e "$O/NOT_HELD" ] || halt 3 "this test has not held: $(cat "$O/NOT_HELD")"
# no model of an earlier start may still write here
! pgrep -f -- "--out $O/(2p4h|12h)/y" >/dev/null || halt 8 "a model of an earlier start is still at work"

trap 'trap "" TERM INT HUP; halt 13 "ended by a signal"' TERM INT HUP

for y in $(seq $FIRST "$LAST"); do
  [ -n "$TOYCLIM_LONG" ] || sha256sum -c --quiet cases/bench/smooth_t42/TEST_ONLY_run.sha256 || halt 9 "a checksum differs"
  arms=()
  for a in 2p4h 12h; do
    d=$O/$a/y$y
    [ "$(cat "$d.done" 2>/dev/null)" = 0 ] && { whole "$d" || halt 1 "$d is marked as done but is not whole"; continue; }
    ended "$d" && continue  # the model stopped itself: the check names it
    arms+=("$a")
  done
  if [ ${#arms[@]} = 2 ] && [ ! -e "$O/owner_said_go_on" ]; then  # a year of which one run is finished is finished first
    for a in 2p4h 12h; do
      [ "$(computed $a)" -lt "$DAY" ] || halt 14 "$a has computed $(computed $a) s, years $y to $LAST are left: ask the owner (then: touch $O/owner_said_go_on)"
    done
  fi
  if [ ${#arms[@]} -gt 0 ]; then
    [ "$(free)" -ge $((FREE + YEAR)) ] || halt 10 "$(free) GB free; one more year must leave $FREE"
    for a in "${arms[@]}"; do
      d=$O/$a/y$y before=$O/$a/y$((y - 1))/restart
      [ "$y" != $FIRST ] || before=$O/start/$a
      [ -f "$before/restart.json" ] || halt 1 "no restart in $before"
      [ ! -e "$d" ] || mv "$d" "$d.unfinished_$(date +%s)" || exit 7
      mkdir -p "$O/$a" && "$PY" tools/earth_smoothing_long.py case "$a" "$y" "$d.toml" || halt 1 "the case of $a, year $y"
    done
    [ -e "$O/LAST" ] || note "$LAST" "$O/LAST"
    say "year $y: start (${arms[*]}), $(free) GB free"
    n=0 last=$SECONDS cut=  # n: s of computing
    for a in "${arms[@]}"; do
      d=$O/$a/y$y before=$O/$a/y$((y - 1))/restart
      [ "$y" != $FIRST ] || before=$O/start/$a
      (
        trap - TERM INT HUP
        exec 9>&-
        RAYON_NUM_THREADS=4 exec nice -n 10 "$BIN" run --config "$d.toml" --restart "$before" --length "$(python3 -c "print($y * 365.25)")day" --out "$d" >"$d.log" 2>&1
      ) &
      pid[$a]=$!
    done
    left=("${arms[@]}") bad=0
    while [ ${#left[@]} -gt 0 ]; do
      sleep "${LONG_SLEEP:-10}" 9>&- &
      wait $!  # so that a signal is answered at once
      step=$((SECONDS - last)) last=$SECONDS
      n=$((n + (step < 0 || step > 30 ? 10 : step)))  # such a step was a pause, sleep or a new time of the clock
      still=()
      for a in "${left[@]}"; do
        d=$O/$a/y$y
        if kill -0 "${pid[$a]}" 2>/dev/null; then still+=("$a"); continue; fi
        wait "${pid[$a]}"; rc=$?
        unset "pid[$a]"
        say "$a y$y: rc=$rc, $n s of computing"
        if [ $rc = 0 ] && whole "$d"; then note $n "$d.seconds"; note 0 "$d.done"
        elif [ $rc != 0 ] && stopped_itself $rc "$d.log"; then note $rc "$d.done"; say "$a: the model stopped itself in year $y, a result"
        else [ -n "$cut" ] || bad=$((rc ? rc : 1)); fi
      done
      left=("${still[@]}")
      if [ ${#left[@]} -gt 0 ] && [ -z "$cut" ]; then
        [ "$(free)" -ge $FREE ] || cut=10
        [ $n -lt "$LIMIT" ] || cut=12
        [ -z "$cut" ] || kill "${pid[@]}" 2>/dev/null
      fi
    done
    [ -z "$cut" ] || halt "$cut" "year $y cut (10: less than $FREE GB free, 12: time limit); the same command makes it again"
    [ $bad = 0 ] || halt 1 "a run of year $y failed with code $bad, not by the model's own stop; see its log"
  fi
  OMP_NUM_THREADS=1 "$PY" tools/earth_smoothing_long.py check "$y" >"$O/check_y$y.txt" 2>&1
  rc=$?
  say "$(tail -1 "$O/check_y$y.txt")"
  [ $rc != 3 ] || halt 3 "NOT HELD"
  [ $rc = 0 ] || halt 5 "the stop rule could not be read, code $rc, check_y$y.txt"
done
say "all years to $LAST done; nothing is read yet"
