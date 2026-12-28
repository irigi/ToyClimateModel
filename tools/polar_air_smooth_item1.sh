#!/bin/bash
# Item 1, fast, T42, smoothing 12 h: docs/plans/investigation-polar-air.md, section 12 (question 328). Starts nothing without a word:
#   tools/polar_air_smooth_item1.sh copy   labelled copy of the control's restart of day 4000, smoothing time 12 h in the settings record
#   tools/polar_air_smooth_item1.sh test   dry run: one day from the copy, 2 threads, own folder, nothing in done.txt
#   tools/polar_air_smooth_item1.sh run    6 blocks of 100 days, 4 threads, nice 10
# Checksum of program, copy and case, and free disk (10 GB) before every block, stop rules after it, codes in out/polar_air/done.txt.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/polar_air; cd "$W" || exit 1
C=$W/cases/bench/merlis_schneider2010/ms10_fast_tau12_t42.toml; N=ms10_fast_tau12_t42
SRC=$W/out/item1_paper/ms10_fast_paper_t42/restart; CP=$O/tau12_item1/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ms10_fast_t42_day4000
BIN=$O/toyclim_polar; SHA=8f1fd4301abb0505427e113b0243f2922058ea433322eb7d6a6857555b8fd7c7  # the program of step 3 and of the control
CASE=4cdfcbc25b724f4ac5ac50aced7215fe668449c921268bf1a008c75bf1bce32c  # the case as committed
LIMIT=10800  # seconds per block, counted only while the computer is awake (the control took 1350 to 1990 per block)
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "smooth_item1: $* - STOPPED $(date '+%F %T')"; exit 1; }
sums() { [ "$(sha256sum "$BIN" | cut -c1-64)" = "$SHA" ] && [ "$(sha256sum "$C" | cut -c1-64)" = "$CASE" ]; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }

# the copy: every array equal to the original by checksum, only the smoothing time differs
check_copy() {
  python3 - "$SRC" "$CP" <<'P'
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
  p=$!; trap 'kill $p 2> /dev/null; say "smooth_item1: script ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; n=$((n + 5))
    [ $n -lt $LIMIT ] || { echo "time limit of $LIMIT s awake" >> "$5.log"; kill $p; break; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}

case $1 in
  copy)
    [ ! -e "$CP" ] || { echo "$CP exists" >&2; exit 1; }
    mkdir -p "$CP" && cp "$SRC"/*.npy "$SRC/restart.json" "$CP/" || exit 1
    python3 - "$SRC" "$CP" <<'P' || exit 1
import json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
x = json.loads((d / "restart.json").read_text())
assert x["config"]["diffusion"]["tau"] == 8640.0
x["config"]["diffusion"]["tau"] = 43200.0
(d / "restart.json").write_text(json.dumps(x, indent=2))
(d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged: config.diffusion.tau 8640 -> 43200 s in restart.json, nothing else.\n"
                                 "For the smoothing test of question 328 only. No benchmark run may start from it.\n")
P
    check_copy ;;
  test)
    sums || { echo "checksum of the program or the case" >&2; exit 1; }
    t=$O/smooth_item1_test; [ ! -e "$t" ] || { echo "$t exists" >&2; exit 1; }
    check_copy && mkdir -p "$t" || exit 1
    t0=$(date +%s); model 2 "$C" "$CP" 4001 "$t/fast"; rc=$?
    echo "dry run: rc=$rc, $(($(date +%s) - t0)) s for 144 steps on 2 threads"
    [ $rc = 0 ] && health "$t/fast" ;;
  run)
    exec 9> "$O/smooth_item1.lock"; flock -n 9 || { echo "already running" >&2; exit 1; }
    check_copy || fail "the copy is not in order"
    r=$CP; mkdir -p "$O/runs/$N"
    say "$N: program $BIN sha256 $(sha256sum "$BIN" | cut -c1-64)"
    for e in 4100 4200 4300 4400 4500 4600; do
      d=$O/runs/$N/b$e
      sums || fail "$N $e: checksum of the program or the case"
      disk || fail "$N $e: less than 10 GB free"
      [ ! -e "$d" ] || fail "$d exists"
      t0=$(date +%s)
      model 4 "$C" "$r" $e "$d"; rc=$?
      say "$N to day $e rc=$rc wall=$(($(date +%s) - t0))s end $(date '+%F %T')"
      [ $rc = 0 ] || fail "$N $e: the program ended with $rc"
      x=$(health "$d"); rc=$?; say "  $x"
      [ $rc = 0 ] || fail "$N $e: a stop rule of the plan"
      r=$d/restart
    done
    say "smooth_item1 done $(date '+%F %T')" ;;
  *) sed -n '2,6p' "$0"; exit 2 ;;
esac
