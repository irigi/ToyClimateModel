#!/bin/bash
# Information runs of P7 items 4, 5 and 6 (question 376): the whole queue, one run at a time, 4 threads. NOT the gate.
#   cd <worktree>; nohup bash tools/info46_queue.sh > /dev/null 2>&1 &        (or: ... TRIAL_DAYS OUT for a trial)
# Every run goes in pieces of one "year", each in its own folder with its own means and a restart. After a stop of any
# kind (pause, sleep, power cut, kill) start the script again: finished pieces are kept, a cut piece is moved aside
# (never deleted) and done anew from the restart before it. No time limit on purpose: a sleeping computer is no fault.
# It stops at the first non-zero exit, at a changed binary, case or spectrum, and below 30 GB of free disk.
# To stop it for good, kill the run (toyclim_aa0e175 ... info46); the script then ends by itself.
# A run that failed (for example too much water vapour) stops the queue for good: write its name into OUT/skip to pass it over.
cd "$(dirname "$0")/.." || exit 1
TRIAL=${1:-0}; O=${2:-out/info46}; BIN=out/hab1/toyclim_aa0e175
SHA=2ba95882a3aac2c47d1abea81523e3004b7e14fba031c34177e962e6214ad8a4
PY=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
# order of question 380; name, days of a "year", years at most
QUEUE="i4_3000k 363 10
i6_s1200 360 10
i6_s2000 360 10
i6_s1600 360 10
i4_2600k 366 10
i4_3700k 355 10
i5_sun 365 40
i5_adleo 365 40"
[ "$TRIAL" -gt 0 ] && [ -z "$2" ] && { echo "a trial needs its own folder"; exit 1; }
mkdir -p "$O"; exec 9> "$O/lock"; flock -n 9 || { echo "already running"; exit 1; }
say() { echo "$(date '+%F %T') $*" >> "$O/done.txt"; }
stop() { say "STOPPED: $*"; exit 1; }
export RAYON_NUM_THREADS=${INFO46_THREADS:-4} OMP_NUM_THREADS=1
say "queue started, process $$"
while read -r name days years; do
  grep -qx "$name" "$O/skip" 2>/dev/null && { say "$name skipped by hand"; continue; }
  case=cases/bench/info46/${name}_t21.toml; run=$O/$name; mkdir -p "$run"
  spec=$(sed -n 's/^spectrum = "\(.*\)"/\1/p' "$case")
  # the inputs are fixed at the first start of a run and checked before every piece
  [ -e "$run/inputs.sha256" ] || { sha256sum "$case" $spec > "$run/inputs.tmp" && mv "$run/inputs.tmp" "$run/inputs.sha256"; } || stop "$name: an input is missing"
  [ -e "$run/failed" ] && stop "$name has failed before: $(cat "$run/failed")"
  [ "$TRIAL" -gt 0 ] && { days=$TRIAL; years=7; }
  # finished pieces are used again only if they have the length asked for now
  [ -e "$run/piece_days" ] || echo "$days" > "$run/piece_days"
  [ "$(cat "$run/piece_days")" = "$days" ] || stop "$name: the folder holds pieces of $(cat "$run/piece_days") days, not $days"
  before=()
  for y in $(seq 1 "$years"); do
    d=$run/y$(printf %02d "$y")
    if ! [ -e "$d/finished" ]; then
      echo "$SHA  $BIN" | sha256sum -c --quiet - >/dev/null 2>&1 || stop "the binary has changed"
      sha256sum -c --quiet "$run/inputs.sha256" >/dev/null 2>&1 || stop "$name: case or spectrum has changed"
      free=$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)
      [ "$free" -ge 30 ] || stop "$name y$y not started: $free GB free, 30 are asked"
      [ -e "$d" ] && { mv "$d" "$d.cut_$(date +%Y%m%d_%H%M%S)" || stop "$d cannot be moved aside"; say "$name y$y was cut: done anew"; }
      t0=$(date +%s)
      # the run shares the queue's lock: if only this script is killed, a new queue cannot start beside the orphan
      nice -n 10 "$BIN" run --config "$case" "${before[@]}" --length "$((y * days))day" --out "$d" > "$run/log_y$(printf %02d "$y").txt" 2>&1
      rc=$?
      if [ $rc -gt 128 ]; then stop "$name y$y killed, rc=$rc: start the queue again to do this piece anew"; fi
      [ $rc = 0 ] || { echo "y$y rc=$rc, see log" > "$run/failed"; stop "$name y$y rc=$rc"; }
      [ -e "$d/restart/restart.json" ] || stop "$name y$y wrote no restart"
      echo "wall=$(( $(date +%s) - t0 ))" > "$d/finished.tmp"; sync; mv "$d/finished.tmp" "$d/finished"; sync
      say "$name y$y to day $((y * days)) rc=0 $(cat "$d/finished")s"
    fi
    before=(--restart "$d/restart")
    case $name in i5_*)
      # item 5 ends when the rule's "frozen" or "open" is reached
      $PY tools/planet_items.py stop "$run" >> "$run/stop.txt" 2>&1 9>&-; rc=$?
      [ $rc = 10 ] && { say "$name ends after y$y: $(tail -1 "$run/stop.txt")"; break; }
      [ $rc = 0 ] || stop "$name: the stop test failed, rc=$rc";;
    esac
  done
done <<< "$QUEUE"
say "queue finished"
