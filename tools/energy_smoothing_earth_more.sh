#!/bin/bash
# Years 10 and 11 of docs/plans/energy-smoothing-repair.md, section 6g (question 396): T42, one run a year, each from the restart of the one before.
#   tools/energy_smoothing_earth_more.sh key       key on, from energy_on/y9; starts at once
#   tools/energy_smoothing_earth_more.sh control   key off, step 1's program, from year 9 of step 1, into energy_off; first waits for the end
#                                                  of the T21 pair (tcm-wt-veg, smooth_t21/TEST_ONLY_run.sh)
#   tools/energy_smoothing_earth_more.sh trial     six hours of each year-10 case on one thread into trial_more/: the same output files as year 9?
# 4 threads each, nice 10, no time limit: it may sleep or be paused. After an interruption the same command goes on behind the finished years;
# an unfinished year is moved aside (*.unfinished_TIME). Return code of a year in <year>.done; stops at the first code that is not 0, and below
# 25 GB of free disk. Checksums before every year.
main() {
W=$(cd "$(dirname "$0")/.." && pwd); cd "$W" || exit 7
O=$W/out/energy_smoothing/earth; SEA=$W/../tcm-wt-maps/out/ladder/sea; K=cases/bench/energy_smoothing
NEW=$W/out/energy_smoothing/bin/toyclim_1f372f342b52; OLD=$SEA/bin/toyclim_ladder_sea
case $1 in key|control|trial) ;; *) sed -n 2,10p "$0"; exit 7 ;; esac
exec 9>"$O/more_$1.lock"; flock -n 9 || { echo "another start of this script is at work"; exit 8; }
"do_$1"
exit 0
}
say() { echo "$(date '+%F %T') $*" | tee -a "$O/done.txt"; }
halt() { say "STOP ($1): $2"; exit "$1"; }
sums() { sha256sum -c --quiet tools/energy_smoothing_earth_more.sha256 >&2; }
whole() { [ -f "$1/run_health.json" ] && [ -f "$1/restart/restart.json" ]; }
stopped() { case $1 in 129|130|137|143) return 0 ;; esac; return 1; }  # hang-up, interrupt, kill, terminate
year() { # folder, name, program, case, restart, end day
  local d=$O/$1/$2 s rc
  [ "$(cat "$d.done" 2>/dev/null)" = 0 ] && whole "$d" && { say "$d is there"; return; }
  [ ! -e "$d.done" ] || halt 8 "$d ended with code $(cat "$d.done")"
  # a model whose script was killed may still write here; the model also holds the lock
  ! pgrep -f -- "--out [^ ]*$1/$2( |\$)" >/dev/null || halt 8 "a model still writes into $d"
  [ ! -e "$d" ] || { mv "$d" "$d.unfinished_$(date +%s)" && say "$d was not finished, moved aside"; }
  sums || halt 9 "a checksum differs"
  [ -f "$5/restart.json" ] || halt 7 "no restart in $5"
  [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 25 ] || halt 10 "less than 25 GB free"
  mkdir -p "$O/$1"; s=$(date +%s); say "$d: start, 4 threads"
  RAYON_NUM_THREADS=4 nice -n 10 "$3" run --config "$4" --out "$d" --restart "$5" --length "$6day" >"$d.log" 2>&1
  rc=$?
  ! stopped $rc || halt $rc "$d: stopped from outside; the same command makes this year again"
  echo $rc >"$d.done"
  say "$d: rc=$rc, $(($(date +%s) - s)) s"
  [ $rc = 0 ] || halt $rc "the model ended with code $rc"
  whole "$d" || halt 12 "$d: no health record or no restart"
}
do_key() {
  year energy_on y10 "$NEW" $K/TEST_ONLY_C_year10.toml "$O/energy_on/y9/restart" 3652.5
  year energy_on y11 "$NEW" $K/TEST_ONLY_C_year11.toml "$O/energy_on/y10/restart" 4017.75
  say "energy_on: years 10 and 11 done"
}
do_control() {
  say "energy_off: waits for the T21 pair"
  while pgrep -f 'smooth_t21/TEST_ONLY_run\.sh|smooth_t21/TEST_ONLY_earth_t21_' >/dev/null; do sleep 20 9>&-; done
  year energy_off y10 "$OLD" $K/TEST_ONLY_C_control_year10.toml "$SEA/year9/restart" 3652.5
  year energy_off y11 "$OLD" $K/TEST_ONLY_C_control_year11.toml "$O/energy_off/y10/restart" 4017.75
  say "energy_off: years 10 and 11 done"
}
names() { (cd "$1" && find . -type f | sed 's/_[0-9]\{6\}\.npy$//; s#/[0-9]\{8\}\.npy$##; s#budget_[0-9]*#budget#; s/m[0-9][0-9]*_/m_/' | grep -v '^./restart/' | sort -u); }
do_trial() {
  local t=$O/trial_more; sums || halt 9 "a checksum differs"
  [ ! -e "$t" ] || halt 8 "$t exists"
  mkdir -p "$t"
  RAYON_NUM_THREADS=1 nice -n 10 "$NEW" run --config $K/TEST_ONLY_C_year10.toml --out "$t/on" --restart "$O/energy_on/y9/restart" --length 3287.5day >"$t/on.log" 2>&1 || halt 12 "trial, key on"
  RAYON_NUM_THREADS=1 nice -n 10 "$OLD" run --config $K/TEST_ONLY_C_control_year10.toml --out "$t/off" --restart "$SEA/year9/restart" --length 3287.5day >"$t/off.log" 2>&1 || halt 12 "trial, control"
  names "$SEA/year9" >"$t/names_9"; names "$t/on" >"$t/names_on"; names "$t/off" >"$t/names_off"
  echo "$(wc -l <"$t/names_9") kinds of files in year 9"; diff "$t/names_9" "$t/names_on"; diff "$t/names_9" "$t/names_off"
}
main "$@"
