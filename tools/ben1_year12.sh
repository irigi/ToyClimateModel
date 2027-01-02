#!/bin/bash
# Ben 1, piece 12 from the end of piece 11, beside the queue of the planet round and apart from it
# (docs/plans/planet-tests-january-result.md, "Ben 1, one more year"). Reads nothing; writes only into out/planets_jan_ben1_y12.
#   BEN1_THREADS=2 setsid nohup bash tools/ben1_year12.sh start &    goes on where it stopped; at most the piece at work is lost
#   setsid nohup bash tools/ben1_year12.sh wait &      starts it with 2 threads when Hab 1 or a run of item 5 has ended and at most 10 threads are at work
#   bash tools/ben1_year12.sh stop | status
# A cut piece is kept under another name and made again. If the model stops itself, the file `failed` is written and nothing is tried again.
# Together with the 11 pieces of the round it stops before a piece when 24 h have been computed, unless the file owner_said_go_on is there.
ROOT=$(cd "$(dirname "$0")/.." && pwd) && cd "$ROOT" || exit 7
R=$ROOT/out/planets_jan_ben1_y12/i3_ben1 OLD=$ROOT/out/planets_jan/i3_ben1 BIN=$ROOT/out/planets_jan/bin/toyclim HAB=$ROOT/out/planets_jan_hab1_long/i3_hab1
PY="env OMP_NUM_THREADS=1 /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python" T=${BEN1_THREADS:-2}
say() { echo "$(date '+%F %T') $*" >>"$R/done.txt"; }
free() { df --output=avail -BG "$ROOT/out" | tail -1 | tr -dc 0-9; }
seconds() { local f s=0; for f in "$OLD"/y??.seconds "$OLD"/y??.cut_*.seconds "$R"/y??.seconds "$R"/y??.cut_*.seconds; do [ -s "$f" ] && s=$((s + $(cat "$f"))); done; echo $s; }

busy() {  # threads of all models at work, on any line; one that doesn't say its number counts as 12
  local p n s=0
  for p in $(pgrep '^toyclim'); do
    n=$(tr '\0' '\n' 2>/dev/null <"/proc/$p/environ" | sed -n 's/^RAYON_NUM_THREADS=//p')
    [ ! -d "/proc/$p" ] || s=$((s + ${n:-12}))
  done
  echo $s
}

ended() {  # by their own record, the 24 h and a failed check included: a run that was only stopped comes back and does not count
  grep -qE 'all 50 pieces done|24 h computed before|not in order' "$HAB/done.txt" 2>/dev/null || [ -e "$HAB/failed" ] ||
    grep -qE ' i5_(sun|adleo) (has ended$|piece [0-9]+: cut \(14|[0-9]+ s computed before)' "$ROOT/out/planets_jan/done.txt"
}

wait_for_room() {
  T=2 ok=0
  mkdir -p "$R"; exec 7>"$R/wait_lock"
  flock -w 10 7 || { echo "waiting already"; exit 8; }
  flock -w 10 "$R/lock" true || { echo "at work already"; exit 8; }
  echo $$ >"$R/wait_pid"; say "waiting, process $$"
  while [ $ok -lt 3 ]; do  # three looks in a row, so that the gap between two pieces of a run is not taken for room
    sleep "${NAP:-60}" 7>&-
    ended && [ "$(busy)" -le 10 ] && ok=$((ok + 1)) || ok=0
  done
  say "there is room: $(busy) threads at work"
  exec 7>&-
  start
}

start() {
  case $T in [1-4]) ;; *) echo "BEN1_THREADS: 1 to 4"; exit 7 ;; esac
  mkdir -p "$R"; exec 9>"$R/lock"
  flock -w 10 9 || { echo "at work already"; exit 8; }
  p= stopped=
  trap 'stopped=1; [ -z "$p" ] || kill "$p" 2>/dev/null' TERM INT HUP
  echo $$ >"$R/pid"; [ "$(cat "$R/wait_pid" 2>/dev/null)" != $$ ] || rm -f "$R/wait_pid"
  [ ! -e "$R/failed" ] || { echo "it has failed before: see $R/failed"; exit 1; }
  $PY tools/ben1_year12.py prepare || exit 9
  [ -z "$stopped" ] || { rm -f "$R/pid"; say "stopped by a signal before the model ran"; exit 13; }
  say "started, process $$, $T threads, $(free) GB free"
  before=$R/start
  for y in $(seq 12 12); do
    d=$R/y$y
    if [ -e "$d/finished" ]; then
      $PY tools/ben1_year12.py piece "$y" >>"$R/checks.txt" 2>&1 || { say "piece $y is marked as finished but is not in order: checks.txt"; exit 1; }
      before=$d/restart
      continue
    fi
    [ -z "$stopped" ] || break
    [ "$(seconds)" -lt 86400 ] || [ -e "$R/owner_said_go_on" ] || { say "24 h computed before piece $y: ask"; exit 14; }
    [ "$(free)" -ge 15 ] || { say "$(free) GB free, 15 needed"; exit 10; }
    cut=$d.cut_$(date +%s)
    for x in "" .log .seconds; do [ ! -e "$d$x" ] || mv "$d$x" "$cut$x" || exit 7; done
    ( trap - TERM INT HUP
      RAYON_NUM_THREADS=$T exec nice -n 10 "$BIN" run --config cases/bench/planets_jan/i3_ben1_t21.toml --restart "$before" --length "$((y * 366))day" --out "$d" >"$d.log" 2>&1 ) &
    p=$! n=0 full=
    while kill -0 "$p" 2>/dev/null; do
      sleep 5 9>&- &
      wait $!
      n=$((n + 5))
      [ $((n % 60)) != 0 ] || echo $n >"$d.seconds"
      [ "$(free)" -ge 10 ] || full=1
      [ -z "$full$stopped" ] || kill "$p" 2>/dev/null
    done
    wait "$p"; rc=$?; p=
    echo $n >"$d.seconds"
    if [ $rc != 0 ]; then
      [ -z "$stopped" ] || break
      [ -z "$full" ] || { say "piece $y: cut, disk below 10 GB"; exit 10; }
      if [ $rc -lt 128 ] && grep -qE 'step [0-9]+ \(t = ' "$d.log"; then
        echo "piece $y, code $rc: see its log" >"$R/failed"; say "piece $y: THE MODEL STOPPED ITSELF, code $rc"; exit 1
      fi
      say "piece $y: failed with code $rc, not by the model's own stop; \`start\` makes it again"; exit $rc
    fi
    $PY tools/ben1_year12.py piece "$y" >>"$R/checks.txt" 2>&1 || { say "piece $y: not in order, see checks.txt"; exit 1; }
    sync -f "$d" && echo "wall=$n" >"$d/finished.new" && sync "$d/finished.new" && mv "$d/finished.new" "$d/finished" || { say "could not write the end of piece $y"; exit 10; }
    say "piece $y of 12: done, $n s"
    before=$d/restart
  done
  rm -f "$R/pid"
  [ -z "$stopped" ] || { say "stopped by a signal; \`start\` goes on"; exit 13; }
  say "piece 12 done"
}

case $1 in
start) start ;;
wait) wait_for_room ;;
stop)
  w=$(cat "$R/wait_pid" 2>/dev/null)
  if [ -n "$w" ] && tr '\0' ' ' <"/proc/$w/cmdline" 2>/dev/null | grep -q "ben1_year12.sh wait"; then kill "$w" && echo "no longer waiting ($w)"; rm -f "$R/wait_pid"; fi
  p=$(cat "$R/pid" 2>/dev/null)
  if [ -n "$p" ] && ! flock -n "$R/lock" true && tr '\0' ' ' <"/proc/$p/cmdline" 2>/dev/null | grep -qE "ben1_year12.sh (start|wait)"; then kill "$p" && echo "stopping $p"; else echo "not at work"; fi ;;
status)
  echo "new pieces: $(find "$R" -maxdepth 2 -path '*/y12/finished' | wc -l) of 1; $(seconds) s computed with the first 11; $(free) GB free; $(flock -n "$R/lock" true && echo "NOT at work" || echo "at work")$(flock -n "$R/wait_lock" true || echo ", waiting for room"); $(busy) threads at work on all lines"
  tail -3 "$R/done.txt"; [ ! -e "$R/failed" ] || cat "$R/failed" ;;
*) sed -n 2,9p "$0"; exit 7 ;;
esac
