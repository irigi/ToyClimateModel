#!/bin/bash
# Hab 1 prolonged: pieces 21 to 50 from the end of piece 20, beside the queue of the planet round and apart from it
# (docs/plans/planet-tests-january-result.md, "Hab 1 prolonged"). Reads nothing; writes only into out/planets_jan_hab1_long.
#   HAB1_THREADS=4 setsid nohup bash tools/hab1_long.sh start &    goes on where it stopped; at most the piece at work is lost
#   bash tools/hab1_long.sh stop | status
# A cut piece is kept under another name and made again. If the model stops itself, the file `failed` is written and nothing is tried again.
# Together with the 20 pieces of the round it stops before a piece when 24 h have been computed, unless the file owner_said_go_on is there.
ROOT=$(cd "$(dirname "$0")/.." && pwd) && cd "$ROOT" || exit 7
R=$ROOT/out/planets_jan_hab1_long/i3_hab1 OLD=$ROOT/out/planets_jan/i3_hab1 BIN=$ROOT/out/planets_jan/bin/toyclim
PY="env OMP_NUM_THREADS=1 /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python" T=${HAB1_THREADS:-4}
say() { echo "$(date '+%F %T') $*" >>"$R/done.txt"; }
free() { df --output=avail -BG "$ROOT/out" | tail -1 | tr -dc 0-9; }
seconds() { local f s=0; for f in "$OLD"/y??.seconds "$OLD"/y??.cut_*.seconds "$R"/y??.seconds "$R"/y??.cut_*.seconds; do [ -s "$f" ] && s=$((s + $(cat "$f"))); done; echo $s; }

start() {
  case $T in [1-4]) ;; *) echo "HAB1_THREADS: 1 to 4"; exit 7 ;; esac
  mkdir -p "$R"; exec 9>"$R/lock"
  flock -n 9 || { echo "at work already"; exit 8; }
  [ ! -e "$R/failed" ] || { echo "it has failed before: see $R/failed"; exit 1; }
  $PY tools/hab1_long.py prepare || exit 9
  echo $$ >"$R/pid"
  p= stopped=
  trap 'stopped=1; [ -z "$p" ] || kill "$p" 2>/dev/null' TERM INT HUP
  say "started, process $$, $T threads, $(free) GB free"
  before=$R/start
  for y in $(seq 21 50); do
    d=$R/y$y
    if [ -e "$d/finished" ]; then
      $PY tools/hab1_long.py piece "$y" >>"$R/checks.txt" 2>&1 || { say "piece $y is marked as finished but is not in order: checks.txt"; exit 1; }
      before=$d/restart
      continue
    fi
    [ -z "$stopped" ] || break
    [ "$(seconds)" -lt 86400 ] || [ -e "$R/owner_said_go_on" ] || { say "24 h computed before piece $y: ask"; exit 14; }
    [ "$(free)" -ge 15 ] || { say "$(free) GB free, 15 needed"; exit 10; }
    cut=$d.cut_$(date +%s)
    for x in "" .log .seconds; do [ ! -e "$d$x" ] || mv "$d$x" "$cut$x" || exit 7; done
    ( trap - TERM INT HUP
      RAYON_NUM_THREADS=$T exec nice -n 10 "$BIN" run --config cases/bench/planets_jan/i3_hab1_t21.toml --restart "$before" --length "$((y * 366))day" --out "$d" >"$d.log" 2>&1 ) &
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
    $PY tools/hab1_long.py piece "$y" >>"$R/checks.txt" 2>&1 || { say "piece $y: not in order, see checks.txt"; exit 1; }
    sync -f "$d" && echo "wall=$n" >"$d/finished.new" && sync "$d/finished.new" && mv "$d/finished.new" "$d/finished" || { say "could not write the end of piece $y"; exit 10; }
    say "piece $y of 50: done, $n s"
    before=$d/restart
  done
  rm -f "$R/pid"
  [ -z "$stopped" ] || { say "stopped by a signal; \`start\` goes on"; exit 13; }
  say "all 50 pieces done"
}

case $1 in
start) start ;;
stop)
  p=$(cat "$R/pid" 2>/dev/null)
  if [ -n "$p" ] && ! flock -n "$R/lock" true && tr '\0' ' ' <"/proc/$p/cmdline" 2>/dev/null | grep -q "hab1_long.sh start"; then kill "$p" && echo "stopping $p"; else echo "not at work"; fi ;;
status)
  echo "new pieces: $(find "$R" -maxdepth 2 -path '*/y[2-5][0-9]/finished' | wc -l) of 30; $(seconds) s computed with the first 20; $(free) GB free; $(flock -n "$R/lock" true && echo "NOT at work" || echo "at work")"
  tail -3 "$R/done.txt"; [ ! -e "$R/failed" ] || cat "$R/failed" ;;
*) sed -n 2,8p "$0"; exit 7 ;;
esac
