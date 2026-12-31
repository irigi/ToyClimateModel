#!/bin/bash
# Item 1, fast, with p1 = 98 Pa (question 425, information only): docs/plans/investigation-item1.md, section 6.1.
#   tools/item1_p98_run.sh prepare   program and the two restarts of day 4000 as copies, checksums, case files compared
#   tools/item1_p98_run.sh trial     3 h of model time at T21 and 1 h at T42 from the copies, 1 thread, nice 19, own folder
#   tools/item1_p98_run.sh all       T21 (2 threads) and T42 (4 threads) side by side, 10 blocks of 100 days each; the same command resumes;
#                                    T42 goes on once by 5 blocks if only the 0.3 K limit of section 6.1 fails
#   tools/item1_p98_run.sh t21|t42   one of them
# A block counts when it carries the file OK (settings, restart and stop rules checked). After a stop the unfinished block is set aside as
# NAME.partN and run again from the block before it. A block that broke a stop rule, or whose program ended by itself with an error,
# carries BROKEN: that grid is not continued. If only the check could not run, the finished block is kept (file RAN) and checked again.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/item1_p98; P=$W/../tcm-wt-physfix3/out; cd "$W" || exit 1
K=cases/bench/merlis_schneider2010; BIN=$O/toyclim_polar
SHA=8f1fd4301abb0505427e113b0243f2922058ea433322eb7d6a6857555b8fd7c7  # program of the controls (main aa0e175)
LIMIT=10800  # seconds per block, counted while the computer is awake; the T42 control took 1350 to 1990
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "$* - STOPPED $(date '+%F %T')"; exit 1; }
ctl() { [ "$1" = t21 ] && echo "$P/item1_paper/ms10_fast_paper_t21" || echo "$P/polar_air/runs/ms10_fast_polar_t42/b4500"; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }
sums() { (cd "$O" && sha256sum -c --quiet SHA256) && [ "$(sha256sum "$BIN" | cut -c1-64)" = $SHA ]; }
cases() { for g in t21 t42; do python3 tools/item1_p98_check.py case $K/ms10_fast_p98_$g.toml $K/ms10_fast_paper_980pa_$g.toml || return 1; done; }

# model THREADS NICE CASE RESTART LENGTH OUT: one run; a signal to the script ends the program too
model() {
  local p n=0 rc
  RAYON_NUM_THREADS=$1 nice -n "$2" "$BIN" run --config "$3" --restart "$4" --length "$5" --out "$6" > "$6.log" 2>&1 &
  p=$!; trap 'kill $p 2> /dev/null; wait $p; say "$(basename "$3" .toml): ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; n=$((n + 5))
    [ $n -lt $LIMIT ] || { echo "time limit of $LIMIT s awake" >> "$6.log"; kill $p; wait $p; return 200; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}

# block: one block of 100 days to day $e with the variables of grid(); sets r to its restart
block() {
  d=$R/b$e
  [ ! -e "$d/BROKEN" ] || fail "$g $e is marked BROKEN; not continued"
  if [ -e "$d/OK" ]; then r=$d/restart; return; fi
  if [ ! -e "$d/RAN" ]; then
    if [ -e "$d" ]; then i=1; while [ -e "$d.part$i" ]; do i=$((i + 1)); done; mv "$d" "$d.part$i"; mv "$d.log" "$d.part$i.log" 2> /dev/null; fi
    sums || fail "$g $e: a checksum (program, copy or case)"
    disk || fail "$g $e: less than 10 GB free"
    t0=$(date +%s); model $th 10 "$c" "$r" ${e}day "$d"; rc=$?
    say "$g to day $e rc=$rc wall=$(($(date +%s) - t0))s end $(date '+%F %T')"
    [ $rc -lt 128 ] || fail "$g $e: ended from outside or by the time limit (200); the same command runs this block again"
    [ $rc = 0 ] || { mkdir -p "$d"; echo "program ended with $rc" > "$d/BROKEN"; fail "$g $e: the program ended by itself with $rc, not read (section 6.1)"; }
    touch "$d/RAN"
  fi
  x=$(python3 tools/item1_p98_check.py run "$d" "$(ctl "$g")" 2>&1); rc=$?; say "$x"
  [ $rc != 3 ] || { echo "$x" > "$d/BROKEN"; fail "$g $e: a setting or stop rule of section 6.1"; }
  [ $rc = 0 ] || fail "$g $e: the check could not run ($rc); the same command repeats it"
  echo "$x" > "$d/OK"; r=$d/restart
}

# five DAYS: the 0.3 K limit over five blocks; rc 0 or 4
five() {
  x=$(python3 tools/item1_p98_check.py steady "${@/#/$R/b}" 2>&1); rc=$?; say "$g $x"
  [ $rc = 0 ] || [ $rc = 4 ] || fail "$g: the 0.3 K check could not run ($rc); the same command repeats it"
}

grid() {
  local g=$1 c=$K/ms10_fast_p98_$1.toml th=4 r=$O/start_$1 d e i x rc t0 R=$O/ms10_fast_p98_$1
  [ "$g" = t21 ] && th=2
  mkdir -p "$R"; exec 9> "$R/lock"; flock -n 9 || { echo "$g is already running" >&2; return 1; }
  say "$g: start or resume $(date '+%F %T'), program sha256 $SHA, $th threads"
  for e in 4100 4200 4300 4400 4500 4600 4700 4800 4900 5000; do block; done
  if [ "$g" = t42 ]; then
    five 4600 4700 4800 4900 5000
    if [ $rc = 4 ]; then
      say "$g: only the 0.3 K limit fails; 500 days more, once (section 6.1)"
      for e in 5100 5200 5300 5400 5500; do block; done
      five 5100 5200 5300 5400 5500
      [ $rc != 4 ] || say "$g: the 0.3 K limit fails again: not read (section 6.1)"
    fi
  fi
  say "$g done $(date '+%F %T')"
}

case $1 in
  prepare)
    [ ! -e "$O/SHA256" ] || { echo "already prepared: $O" >&2; exit 1; }
    mkdir -p "$O"; cases || exit 1
    cp "$P/polar_air/toyclim_polar" "$BIN" || exit 1
    [ "$(sha256sum "$BIN" | cut -c1-64)" = $SHA ] || { echo "the program is not the one of the controls" >&2; exit 1; }
    for g in t21 t42; do
      s=$P/item1_paper/ms10_fast_paper_$g/restart
      mkdir -p "$O/start_$g" && cp "$s"/*.npy "$s/restart.json" "$O/start_$g/" || exit 1
      diff -r "$s" "$O/start_$g" > /dev/null || { echo "the copy of $s differs" >&2; exit 1; }
      echo "start_$g: $(ls "$O/start_$g" | wc -l) files, equal to $s"
    done
    (cd "$O" && sha256sum toyclim_polar start_*/* ../../$K/ms10_fast_p98_t{21,42}.toml > SHA256.tmp && mv SHA256.tmp SHA256) && echo "prepared" ;;
  trial)
    sums && cases || exit 1
    t=$O/trial; [ ! -e "$t" ] || { echo "$t exists" >&2; exit 1; }; mkdir "$t"
    model 1 19 $K/ms10_fast_p98_t21.toml "$O/start_t21" 96003h "$t/t21" && python3 tools/item1_p98_check.py run "$t/t21" "$(ctl t21)" short || exit 1
    model 1 19 $K/ms10_fast_p98_t42.toml "$O/start_t42" 96001h "$t/t42" && python3 tools/item1_p98_check.py run "$t/t42" "$(ctl t42)" short ;;
  t21 | t42)
    [ -e "$O/SHA256" ] || { echo "prepare first" >&2; exit 1; }
    cases || exit 1; grid "$1" ;;
  all)
    [ -e "$O/SHA256" ] || { echo "prepare first" >&2; exit 1; }
    bash tools/item1_p98_run.sh t21 & a=$!; bash tools/item1_p98_run.sh t42 & b=$!
    trap 'kill $a $b 2> /dev/null; wait; exit 143' TERM INT HUP
    wait $a; x=$?; wait $b; y=$?; say "both ended, codes t21 $x, t42 $y $(date '+%F %T')"; [ $x = 0 ] && [ $y = 0 ] ;;
  *) sed -n '2,10p' "$0"; exit 2 ;;
esac
