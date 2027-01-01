#!/bin/bash
# The queue of the planet round of January 2027 at T21 (docs/plans/planet-tests-january.md). INFORMATION, no verdict. NOT before the winner of the
# Earth tuning is fixed and the coordinator has given the word.
#   bash tools/planet_round.sh start     (nohup ... &)  all runs in the order of the plan, together at most 12 threads; `start` again goes on
#                                        PLANET_THREADS=6 (2 to 12) in front: fewer, beside other runs; without it the number given last
#   bash tools/planet_round.sh threads N  while it works: N threads from now on. More is used at once by new runs and by a run at its next piece; fewer
#                                        as soon as the pieces at work are done (the youngest runs then wait between two pieces if need be). The results do not depend on the number (measured with 1 to 4).
#   bash tools/planet_round.sh prepare   after the word and with winner.toml.txt filled in: write, commit, states, freeze, commit, push, first
#   bash tools/planet_round.sh stop      ends all; an unfinished piece is lost, finished ones stay
#   bash tools/planet_round.sh status    pieces and computing time, no result of any run
# Before the first start: OUT/bin/toyclim, winner.toml.txt filled, tools/planet_cases.py write, tools/planet_round.py states and freeze, commit, push.
# The last group (items 4, 6 at 1600 and 2000) waits for the line "last group: go" in the coordinator's file DOOR; the queue ends before it, and
# `start` goes on with it once the line is there.
# A run is a folder OUT/NAME with one folder yNN a piece. A cut piece is kept under another name and made again. A run in which the MODEL stopped
# itself gets the file `failed` and is not tried again: that is a result; the other runs go on. Names in OUT/skip (one a line) are passed over.
# Computing time is counted awake only; a run that has computed 24 h stops until OUT/NAME/owner_said_go_on exists.
# The results of items 3 and 5 are closed (question 431 C): this script says only that a run has ended. Nobody opens their logs.
# Return codes of a run: 0 done, 1 the model stopped itself or a check failed, 7 usage, 8 at work already, 9 not the frozen files, 10 disk,
# 13 a signal, 14 the 24 h are reached; else the program's own.
ROOT=$(cd "$(dirname "$0")/.." && pwd) && cd "$ROOT" || exit 7
export PLANET_OUT=${PLANET_OUT:-$ROOT/out/planets_jan}
O=$PLANET_OUT SELF=tools/planet_round.sh BIN=$PLANET_OUT/bin/toyclim
PY="env OMP_NUM_THREADS=1 /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python"
# only for the trial with a stand-in for the model (PLANET_TRIAL=1: no check of the frozen files, and never into the real folder)
DOOR=${PLANET_DOOR:-/home/blue-whale/Projects/tcm-mail/planet-round-open.txt}
START=${PLANET_START_FREE:-15} FREE=12 LOW=10 DAY=${PLANET_DAY:-86400} NAP=${PLANET_NAP:-5} ALL=${PLANET_THREADS:-$(cat "${PLANET_OUT}/threads" 2>/dev/null || echo 12)}
[ -z "$PLANET_TRIAL" ] || [ "$O" != "$ROOT/out/planets_jan" ] || { echo "a trial needs its own PLANET_OUT"; exit 7; }
[ -n "$PLANET_TRIAL" ] || { DAY=86400 NAP=5 START=15; case $ALL in [2-9]|1[0-2]) ;; *) echo "PLANET_THREADS: 2 to 12"; exit 7 ;; esac; }
say() { echo "$(date '+%F %T') ${name:-queue} $*" | tee -a "$O/done.txt"; }
free() { df --output=avail -BG "$O" | tail -1 | tr -dc 0-9; }
note() { printf "%s\n" "$1" >"$2.new" && sync "$2.new" && mv "$2.new" "$2"; }  # whole or not at all
computed() { local f s=0; for f in "$1"/y??.seconds "$1"/y??.cut_*.seconds; do [ -s "$f" ] && s=$((s + $(cat "$f"))); done; echo $s; }  # all attempts

closed() { case $name in i3_* | i5_*) true ;; *) false ;; esac; }  # items 3 and 5: how a run ended is not said (question 431 C)

run_one() {  # NAME THREADS DAYS FIRST PIECES
  name=$1; local threads=$2 what days=$3 first=$4 pieces=$5 r=$O/$1
  mkdir -p "$r"; exec 9>"$r/lock"
  flock -n 9 || { say "is at work already"; exit 8; }
  [ ! -e "$r/failed" ] || { closed && { say "has ended"; exit 0; }; say "has failed before, not tried again"; exit 1; }
  before=() p= stopped=
  trap 'stopped=13; [ -z "$p" ] || kill "$p" 2>/dev/null' TERM INT HUP
  if [ "$first" -gt 0 ]; then
    [ -f "$r/state/restart.json" ] || { say "its start state is missing"; exit 9; }
    before=(--restart "$r/state")
  fi
  for y in $(seq 1 "$pieces"); do
    d=$r/y$(printf %02d "$y")
    if [ -e "$d/finished" ]; then
      $PY tools/planet_round.py piece "$name" "$y" >>"$r/checks.txt" 2>&1 || { say "piece $y is marked as finished but is not whole or not the plan's: see checks.txt"; exit 1; }
    else
      [ -z "$stopped" ] || { say "ended by a signal"; exit 13; }
      n0=$(computed "$r")
      [ "$n0" -lt "$DAY" ] || [ -e "$r/owner_said_go_on" ] || { say "$n0 s computed before piece $y of $pieces: ask the owner"; exit 14; }
      [ "$(free)" -ge $FREE ] || { say "$(free) GB free, $FREE needed"; exit 10; }
      old=$d.cut_$(date +%s%N)
      [ ! -e "$d" ] || mv "$d" "$old" || exit 7
      [ ! -e "$d.seconds" ] || mv "$d.seconds" "$old.seconds" || exit 7
      [ ! -e "$d.log" ] || mv "$d.log" "$old.log" || exit 7
      while [ -s "$r/width" ]; do  # what the queue gives this run now; 0: wait
        threads=$(cat "$r/width")
        [ "$threads" = 0 ] && [ -z "$stopped" ] || break
        note 0 "$r/at_work"
        sleep "$NAP" 9>&- &
        wait $!
      done
      [ -z "$stopped" ] || { say "ended by a signal"; exit 13; }
      note "$threads" "$r/at_work"
      (
        trap - TERM INT HUP
        # the model shares the lock: if this script alone is killed, a new one cannot start beside the orphan
        RAYON_NUM_THREADS=$threads exec nice -n 10 "$BIN" run --config "cases/bench/planets_jan/${name}_t21.toml" "${before[@]}" --length "$((first + y * days))day" --out "$d" >"$d.log" 2>&1
      ) &
      p=$! n=0 cut=
      while kill -0 "$p" 2>/dev/null; do
        sleep "$NAP" 9>&- &
        wait $!  # so that a signal is answered at once
        n=$((n + NAP))
        [ $((n % 60)) -ge "$NAP" ] || note $n "$d.seconds"  # once a minute, so that a lost attempt counts too
        [ -z "$cut$stopped" ] || { kill "$p" 2>/dev/null; continue; }  # again, if the signal came before the model was there
        [ "$(free)" -ge $LOW ] || cut=10
        [ $((n0 + n)) -lt "$DAY" ] || [ -e "$r/owner_said_go_on" ] || cut=14
        [ -z "$cut" ] || kill "$p" 2>/dev/null
      done
      wait "$p"; rc=$?
      p=
      note $n "$d.seconds"
      if [ $rc != 0 ]; then
        [ -z "$stopped" ] || { say "piece $y: ended by a signal; \`start\` makes it again"; exit 13; }
        [ -z "$cut" ] || { say "piece $y: cut ($cut: 10 disk, 14 the 24 h); \`start\` makes it again"; exit "$cut"; }
        if [ $rc -lt 128 ] && grep -qE 'step [0-9]+ \(t = ' "$d.log"; then
          what='step [0-9]+ \(t = .*'
          case $name in i4_*) what='step [0-9]+ \(t = [^)]*\)' ;; esac  # the rest of the line tells of the winds, which are held
          note "piece $y, code $rc: $(grep -m1 -oE "$what" "$d.log")" "$r/failed"
          case $name in i3_* | i5_*) say "has ended"; exit 0 ;; *) say "piece $y: THE MODEL STOPPED ITSELF, code $rc; the reason is in the run's file failed, a result" ;; esac
          exit 1
        fi
        say "piece $y: failed with code $rc, not by the model's own stop; see its log"
        exit $rc
      fi
      $PY tools/planet_round.py piece "$name" "$y" >>"$r/checks.txt" 2>&1 || { say "piece $y: not as planned, see checks.txt"; exit 1; }
      sync -f "$d" && note "wall=$n" "$d/finished" || { say "could not write the end of piece $y"; exit 10; }
      say "piece $y of $pieces: done, $n s of computing"
    fi
    before=(--restart "$d/restart")
    case $name in i5_*)
      $PY tools/planet_round.py ended "$name" >>"$r/checks.txt" 2>&1; rc=$?
      [ $rc != 10 ] || { say "has ended"; exit 0; }
      [ $rc = 0 ] || { say "the test for the end failed, code $rc: see checks.txt"; exit 1; } ;;
    esac
  done
  closed && say "has ended" || say "all pieces done"
}

least() { case $1 in i5_*) echo 3 ;; *) echo 2 ;; esac; }  # threads below which a run isn't made: item 5 could pass the 24 h on 2

start_all() {
  mkdir -p "$O"; exec 8>"$O/lock"
  flock -n 8 || { echo "at work already"; exit 8; }
  [ -n "$PLANET_TRIAL" ] || $PY tools/planet_round.py ready || exit 9
  [ -x "$BIN" ] || { echo "no program $BIN"; exit 9; }
  ! pgrep -f -- "--out $O/i" >/dev/null || { echo "a model of an earlier start is still at work"; exit 8; }
  mapfile -t jobs < <($PY tools/planet_round.py queue)
  [ ${#jobs[@]} -gt 0 ] || { echo "no queue"; exit 7; }
  declare -A width=() full=() of=()  # by process: threads given, threads wanted, name of the run
  note "$ALL" "$O/threads"
  stopped=
  trap 'stopped=1; kill "${!width[@]}" 2>/dev/null' TERM INT HUP
  note $$ "$O/pid"
  say "started, process $$, $(free) GB free"
  bad=0
  while :; do
    ALL=$(cat "$O/threads"); used=0
    for k in "${!width[@]}"; do
      if kill -0 "$k" 2>/dev/null; then
        w=$(cat "$O/${of[$k]}/at_work" 2>/dev/null || echo 0)  # a piece at work keeps its number to its end
        [ "$w" -ge "${width[$k]}" ] || w=${width[$k]}
        used=$((used + w))
      else
        wait "$k" || bad=$?
        unset "width[$k]" "full[$k]" "of[$k]"
      fi
    done
    for k in $(printf '%s\n' "${!width[@]}" | sort -n); do  # the oldest run first: more, if there is room; fewer, if there are too many
      w=${width[$k]} new=${width[$k]}
      [ "$used" -ge "$ALL" ] || { new=$((w + ALL - used)); [ "$new" -le "${full[$k]}" ] || new=${full[$k]}; [ "$new" -ge "$(least "${of[$k]}")" ] || new=$w; }
      [ "$new" = "$w" ] || { used=$((used + new - w)); width[$k]=$new; note "$new" "$O/${of[$k]}/width"; }
    done
    sum=0; for k in "${!width[@]}"; do sum=$((sum + ${width[$k]})); done
    for floor in least 0; do  # the youngest gives back first, at its next piece: down to its least, and if that isn't enough it waits
      for k in $(printf '%s\n' "${!width[@]}" | sort -rn); do
        [ "$sum" -gt "$ALL" ] || break 2
        w=${width[$k]} new=$((${width[$k]} - sum + ALL)) low=$(least "${of[$k]}")
        [ "$new" -ge "$low" ] || { new=0; [ "$floor" = 0 ] || new=$low; }
        [ "$new" -lt "$w" ] || continue
        sum=$((sum - w + new)); width[$k]=$new; note "$new" "$O/${of[$k]}/width"
      done
    done
    left=() held= full_disk=
    for job in "${jobs[@]}"; do  # in the order of the plan, with what is left if that is enough
      read -r n t days first pieces group <<<"$job"
      grep -qx "$n" "$O/skip" 2>/dev/null && { say "$n is passed over (skip)"; continue; }
      if [ "$group" = last ] && ! grep -qxE '[[:space:]]*last group: go[[:space:]]*' "$DOOR" 2>/dev/null; then held=1; left+=("$job"); continue; fi
      free_now=$((ALL - used)); [ "$free_now" -le "$t" ] || free_now=$t
      if [ "$(free)" -lt $START ]; then full_disk=1; left+=("$job"); continue; fi
      if [ -z "$stopped" ] && [ "$free_now" -ge "$(least "$n")" ]; then
        mkdir -p "$O/$n"; rm -f "$O/$n/at_work"; note "$free_now" "$O/$n/width"
        bash $SELF run "$n" "$free_now" "$days" "$first" "$pieces" 8>&- &
        width[$!]=$free_now full[$!]=$t of[$!]=$n
        used=$((used + free_now))
      else
        left+=("$job")
      fi
    done
    jobs=("${left[@]}")
    [ ${#width[@]} -gt 0 ] || break
    [ -z "$stopped" ] || kill "${!width[@]}" 2>/dev/null
    sleep "$NAP" 8>&- &
    wait $!
  done
  rm -f "$O/pid"
  [ -z "$full_disk" ] || say "less than $START GB free: no new run was started"
  [ -z "$held" ] || say "the last group waits for the word"
  say "ended, code $bad"
  exit $bad
}

commit_if() {  # MESSAGE: commits what is staged, if anything is
  git diff --cached --quiet || git commit -qm "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
}

prepare() {  # stops at the first thing that fails and can be given again; nothing is started
  set -e -o pipefail
  local t0=$SECONDS R=cases/bench/planets_jan/round.sha256
  if [ ! -e "$R" ]; then
    [ -z "$(git status --porcelain | grep -v ' cases/bench/planets_jan/')" ] || { echo "something else is not committed"; exit 7; }
    $PY tools/planet_cases.py write
    $PY tools/planet_cases.py check
    CARGO_BUILD_JOBS=2 nice -n 10 cargo test -q --release -p toyclim-godot cases_of_the_repository >/dev/null
    git add cases/bench/planets_jan
    commit_if "Planet round: the answers filled in, cases written"
    $PY tools/planet_round.py states
    $PY tools/planet_round.py freeze
  fi
  git add "$R"
  commit_if "Planet round frozen: program, cases, spectra, start states"
  timeout 60 git push -q
  $PY tools/planet_round.py first
  $PY tools/planet_round.py ready && echo "ready to start, $((SECONDS - t0)) s"
}

case "$1" in
threads)
  case $2 in [2-9]|1[0-2]) note "$2" "$O/threads"; echo "$2 threads" ;; *) echo "threads: 2 to 12"; exit 7 ;; esac ;;
prepare) prepare ;;
run) [ $# = 6 ] || exit 7; shift; run_one "$@" ;;
start) start_all ;;
stop)
  p=$(cat "$O/pid" 2>/dev/null)
  if [ -n "$p" ] && ! flock -n "$O/lock" true && tr '\0' ' ' <"/proc/$p/cmdline" 2>/dev/null | grep -q "planet_round.sh start"; then kill "$p" && echo "stopping $p; wait for \"ended\" in $O/done.txt"; else echo "not at work"; fi ;;
status)
  $PY tools/planet_round.py queue | while read -r n _ _ _ pieces _; do
    [ -d "$O/$n" ] && echo "$n: $(find "$O/$n" -maxdepth 2 -name finished | wc -l) pieces of at most $pieces, $(computed "$O/$n") s$([ -e "$O/$n/failed" ] && ! name=$n closed && echo ', failed'); $(python3 - "$O/$n" <<'E2'
import json, pathlib, sys
c = [json.loads(f.read_text())["courant_max"]["value"] for f in pathlib.Path(sys.argv[1]).glob("y??/run_health.json") if (f.parent / "finished").exists()]
print("no piece yet" if not c else "Courant number ABOVE 0.8" if max(c) > 0.8 else "Courant number below 0.8")
E2
)"
  done
  tail -3 "$O/done.txt" 2>/dev/null
  echo "$(free) GB free" ;;
*) sed -n 2,25p "$0"; exit 7 ;;
esac
