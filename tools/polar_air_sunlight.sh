#!/bin/bash
# Item 9 with the paper's sunlight: docs/plans/investigation-polar-air.md, section 14 (question 330). Starts nothing without a word:
#   tools/polar_air_sunlight.sh copies   labelled copies of the four start states of day 3000, the changed keys in the settings record
#   tools/polar_air_sunlight.sh test     three days from each copy, 4 threads, own folder, nothing in done.txt
#   tools/polar_air_sunlight.sh run      pair R1 (T21, 1 and 3 bar side by side), then pair R2 (T42), 5 blocks of 300 days each;
#                                        after an interruption the same command goes on behind the finished blocks
# At most 8 threads (4 per run), nice 10. Checksums of program and cases (tools/polar_air_sunlight.sha256) and free disk (10 GB)
# before every block, stop rules after it, codes in out/polar_air/done.txt. A run that stops lets its partner end; the next pair is not started.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/polar_air; K=$W/cases/bench/kaspi_showman2015; cd "$W" || exit 1
BIN=$O/toyclim_polar
LIMIT=14400  # seconds per block, counted only while the computer is awake (T21 took 430 to 610 s, T42 2400 to 3000 s with less beside it)
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "sunlight: $* - STOPPED $(date '+%F %T')"; exit 1; }
sums() { sha256sum -c --quiet tools/polar_air_sunlight.sha256; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }
# name of the run for a pair and a pressure, its source of the start state, its copy
name() { case $1 in R1) echo "ks15_p$2_sun_t21" ;; R2) echo "ks15_p$2_sunliq_t42" ;; esac; }
source_of() {
  case $1 in
    R1) echo "$W/out/item9/ks15_p$2_flux_t21/restart" ;;
    R2) echo "$O/tau12_t42/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ks15_p$2_t42_day3000" ;;
  esac
}
copy_name() { echo "$O/sunlight/TEST_ONLY_$1_paper_sunlight_NOT_A_CASE_RESTART_$(name "$1" "$2")_day3000"; }

# copy PAIR make|check SOURCE COPY: every array equal to the source by checksum, only the named keys differ in the settings record,
# and no frozen water in the state
copy() {
  python3 - "$@" <<'P'
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np
pair, what, s, d = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
want = json.loads((s / "restart.json").read_text())
c = want["config"]
assert "sw_path" not in c["physics"]["radiation"] and "phases" not in c["moisture"], "the source has a changed key already"
c["physics"]["radiation"]["sw_path"] = "vertical"
if pair == "R2":
    assert c["diffusion"]["tau"] == 43200.0, "not the 12 h state"
    c["moisture"]["phases"] = "vapour_liquid"
if what == "make":
    d.mkdir(parents=True)
    for x in s.glob("*.npy"):
        shutil.copy2(x, d)
    (d / "restart.json").write_text(json.dumps(want, indent=2))
    (d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged in restart.json only: physics.radiation.sw_path = vertical"
                                     + ("; moisture.phases = vapour_liquid" if pair == "R2" else "")
                                     + ".\nFor question 330 only. No benchmark run may start from it.\n")
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
assert a and a == sorted(x.name for x in d.glob("*.npy")) and all(h(s / x) == h(d / x) for x in a), "arrays differ"
assert json.loads((d / "restart.json").read_text()) == want, "settings differ"
for n in ("ice_h", "ice_snow", "snow"):
    assert not np.load(d / f"grid_{n}.npy").any(), f"{n} in the start state"
print(f"{d.name}: {len(a)} arrays equal by sha256, only the named keys differ, no ice or snow in the state")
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
# model CASE RESTART END_DAY OUT: one run under the time limit; sleep does not advance while the computer is suspended
model() {
  local p n=0 rc
  RAYON_NUM_THREADS=4 nice -n 10 "$BIN" run --config "$1" --restart "$2" --length "${3}day" --out "$4" > "$4.log" 2>&1 &
  p=$!; trap 'kill $p 2> /dev/null; say "sunlight: ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; n=$((n + 5))
    [ $n -lt $LIMIT ] || { echo "time limit of $LIMIT s awake" >> "$4.log"; kill $p; break; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}
# chain PAIR BAR: the five blocks of one run
chain() {
  local n c r e d t0 rc x
  n=$(name "$1" "$2"); c=$K/$n.toml; r=$(copy_name "$1" "$2"); mkdir -p "$O/runs/$n"
  copy "$1" check "$(source_of "$1" "$2")" "$r" || fail "$n: the copy is not in order"
  say "$n: program $BIN sha256 $(sha256sum "$BIN" | cut -c1-64)"
  for e in 3300 3600 3900 4200 4500; do
    d=$O/runs/$n/b$e
    sums || fail "$n $e: checksum of the program or a case"
    disk || fail "$n $e: less than 10 GB free"
    if [ -e "$d" ]; then  # started again after an interruption: a finished, sound block is kept, anything else stops
      grep -q "^$n to day $e rc=0 " "$O/done.txt" && health "$d" > /dev/null || fail "$d exists and is not a finished block"
      say "$n to day $e: finished before, kept"; r=$d/restart; continue
    fi
    t0=$(date +%s)
    model "$c" "$r" $e "$d"; rc=$?
    say "$n to day $e rc=$rc wall=$(($(date +%s) - t0))s end $(date '+%F %T')"
    [ $rc = 0 ] || fail "$n $e: the program ended with $rc"
    x=$(health "$d"); rc=$?; say "  $n $e: $x"
    [ $rc = 0 ] || fail "$n $e: a stop rule of the plan"
    r=$d/restart
  done
}

case $1 in
  copies)
    for q in R1 R2; do for b in 1 3; do copy $q make "$(source_of $q $b)" "$(copy_name $q $b)" || exit 1; done; done ;;
  test)
    sums || exit 1
    t=$O/sunlight_test; [ ! -e "$t" ] || { echo "$t exists" >&2; exit 1; }
    mkdir -p "$t"
    for q in R1 R2; do for b in 1 3; do
      copy $q check "$(source_of $q $b)" "$(copy_name $q $b)" || exit 1
      n=$(name $q $b); t0=$(date +%s)
      model "$K/$n.toml" "$(copy_name $q $b)" 3003 "$t/$n"; rc=$?
      echo "start test $n: rc=$rc, $(($(date +%s) - t0)) s for 3 days on 4 threads"
      [ $rc = 0 ] && health "$t/$n" || exit 1
    done; done ;;
  run)
    exec 9> "$O/sunlight.lock"; flock -n 9 || { echo "already running" >&2; exit 1; }
    for q in R1 R2; do
      chain $q 1 & p1=$!
      chain $q 3 & p3=$!
      trap 'kill $p1 $p3 2> /dev/null; wait; exit 143' TERM INT HUP
      wait $p1; a=$?; wait $p3; b=$?
      [ $a = 0 ] && [ $b = 0 ] || fail "pair $q not complete (1 bar $a, 3 bar $b), nothing further is started"
      say "sunlight pair $q done $(date '+%F %T')"
    done
    say "sunlight done $(date '+%F %T')" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
