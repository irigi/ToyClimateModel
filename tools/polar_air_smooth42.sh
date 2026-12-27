#!/bin/bash
# T42 smoothing pair of docs/plans/investigation-polar-air.md, section 10 (question 325). Starts nothing without a word:
#   tools/polar_air_smooth42.sh copies   labelled copies of the T42 pair's restarts of day 3000, smoothing time 12 h in the settings record
#   tools/polar_air_smooth42.sh test     start test: one day from each copy, 2 threads, own folder, nothing in done.txt
#   tools/polar_air_smooth42.sh run      the pair, 3 bar then 1 bar, 5 blocks of 300 days each (on the coordinator's word)
# 4 threads, nice 10; checksum and free disk (10 GB) before every block, stop rules after it, codes in out/polar_air/done.txt.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/polar_air; K=$W/cases/bench/kaspi_showman2015; cd "$W" || exit 1
BIN=$O/toyclim_polar; SHA=8f1fd4301abb0505427e113b0243f2922058ea433322eb7d6a6857555b8fd7c7  # the program of step 3 and of the control
LIMIT=14400  # seconds per block, counted only while the computer is awake (a block takes 2000 to 2700)
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "smooth42: $* - STOPPED $(date '+%F %T')"; exit 1; }
copy_name() { echo "$O/tau12_t42/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ks15_p$1_t42_day3000"; }
program() { [ "$(sha256sum "$BIN" | cut -c1-64)" = "$SHA" ]; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }

# the copy: every array equal to the original by checksum, only the smoothing time differs
check_copy() {
  python3 - "$O/runs/ks15_p$1_polar_t42/b3000/restart" "$(copy_name "$1")" <<'P'
import hashlib, json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
assert a and a == sorted(x.name for x in d.glob("*.npy")) and all(h(s / x) == h(d / x) for x in a), "arrays differ"
old, new = (json.loads((x / "restart.json").read_text()) for x in (s, d))
assert old["config"]["diffusion"].pop("tau") == 8640.0 and new["config"]["diffusion"].pop("tau") == 43200.0 and old == new, "settings differ"
print(f"{d.name}: {len(a)} arrays equal by sha256, only the smoothing time differs")
P
}
# stop rules of the plan after a block: Courant number, budget residual, energy closure
health() {
  python3 - "$1" <<'P'
import json, sys
from pathlib import Path
import numpy as np
d = Path(sys.argv[1])
h = json.loads((d / "run_health.json").read_text())
c = d / "climatology"
t = np.load(c / "heat_terms.npy", mmap_mode="r").sum(axis=0, dtype=float)
x = (h["courant_max"]["value"], np.abs(np.load(c / "heat_storage.npy") - t).max() * 86400, abs(h["closure"]["energy_atm_W_m2"]))
print("Courant {:.3f} (0.8), residual {:.1e} K/day (0.01), energy closure {:.3f} W/m2 (0.3)".format(*x))
sys.exit(not (x[0] <= 0.8 and x[1] <= 0.01 and x[2] <= 0.3))
P
}
# model THREADS CASE RESTART END_DAY OUT: one run under the time limit; sleep does not advance while the computer is suspended
model() {
  local p n=0 rc
  RAYON_NUM_THREADS=$1 nice -n 10 "$BIN" run --config "$2" --restart "$3" --length "${4}day" --out "$5" > "$5.log" 2>&1 &
  p=$!; trap 'kill $p 2> /dev/null; say "smooth42: script ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; n=$((n + 5))
    [ $n -lt $LIMIT ] || { echo "time limit of $LIMIT s awake" >> "$5.log"; kill $p; break; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}

case $1 in
  copies)
    for b in 1 3; do
      s=$O/runs/ks15_p${b}_polar_t42/b3000/restart; d=$(copy_name $b)
      [ ! -e "$d" ] || fail "$d exists"
      mkdir -p "$d" && cp "$s"/*.npy "$s/restart.json" "$d/" || fail "copy of $b bar"
      python3 - "$s" "$d" <<'P' || fail "settings of the copy of $b bar"
import json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
x = json.loads((d / "restart.json").read_text())
assert x["config"]["diffusion"]["tau"] == 8640.0
x["config"]["diffusion"]["tau"] = 43200.0
(d / "restart.json").write_text(json.dumps(x, indent=2))
(d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged: config.diffusion.tau 8640 -> 43200 s in restart.json, nothing else.\n"
                                 "For the smoothing test of question 325 only. No benchmark run may start from it.\n")
P
      check_copy $b || fail "check of the copy of $b bar"
    done ;;
  test)
    program || { echo "not the program of step 3" >&2; exit 1; }
    t=$O/smooth42_test; [ ! -e "$t" ] || { echo "$t exists" >&2; exit 1; }
    mkdir -p "$t"
    for b in 3 1; do
      check_copy $b || exit 1
      t0=$(date +%s)
      model 2 "$K/ks15_p${b}_tau12_t42.toml" "$(copy_name $b)" 3001 "$t/p$b"; rc=$?
      echo "start test $b bar: rc=$rc, $(($(date +%s) - t0)) s for 96 steps on 2 threads"
      [ $rc = 0 ] && health "$t/p$b" || exit 1
    done ;;
  run)
    exec 9> "$O/smooth42.lock"; flock -n 9 || { echo "already running" >&2; exit 1; }
    for b in 3 1; do
      n=ks15_p${b}_tau12_t42; c=$K/$n.toml; r=$(copy_name $b); mkdir -p "$O/runs/$n"
      [ -f "$c" ] && check_copy $b || fail "$n: no case, or the copy is not in order"
      say "$n: program $BIN sha256 $(sha256sum "$BIN" | cut -c1-64)"
      for e in 3300 3600 3900 4200 4500; do
        d=$O/runs/$n/b$e
        program || fail "$n $e: not the program of step 3"
        disk || fail "$n $e: less than 10 GB free"
        [ ! -e "$d" ] || fail "$d exists"
        t0=$(date +%s)
        model 4 "$c" "$r" $e "$d"; rc=$?
        say "$n to day $e rc=$rc wall=$(($(date +%s) - t0))s end $(date '+%F %T')"
        [ $rc = 0 ] || fail "$n $e: the program ended with $rc"
        x=$(health "$d"); rc=$?; say "  $x"
        [ $rc = 0 ] || fail "$n $e: a stop rule of the plan"
        r=$d/restart
      done
    done
    say "smooth42 done $(date '+%F %T')" ;;
  *) sed -n '2,6p' "$0"; exit 2 ;;
esac
