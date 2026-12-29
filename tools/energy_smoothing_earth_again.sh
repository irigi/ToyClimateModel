#!/bin/bash
# Mended copy of energy_smoothing_earth.sh (which was running when it was reviewed and may not be edited): to be used if that one has to be
# started again. Three changes in `year`: see the comments there.
# Stage C of docs/plans/energy-smoothing-repair.md: Earth years 7, 8 and 9 at T42, one run a year, each from the restart of the one before.
#   tools/energy_smoothing_earth_again.sh proof     key off, 3 days on 1 thread: bit for bit the program of step 1 of the Earth ladder? (code 11: no)
#   tools/energy_smoothing_earth_again.sh copy      the labelled copy of the gate's restart, the key added in its settings record
#   tools/energy_smoothing_earth_again.sh test      the years with the key on; first waits for the end of tcm-wt-maps/out/hab1/run.sh
# 4 threads, nice 10, no time limit: it may sleep or be paused. After an interruption the same command goes on behind the finished years;
# an unfinished year is moved aside (*.unfinished_TIME). Return code of a year in <year>.done, all of them in done.txt; stops at the first
# code that is not 0. Checksums before every year.
main() {
W=$(cd "$(dirname "$0")/.." && pwd); cd "$W" || exit 7
P=$W/..; O=$W/out/energy_smoothing/earth; MAPS=$P/tcm-wt-maps/out
GATE=$P/ToyClimateModel/out/q56/t42_gate_x81/restart
STEP1=$MAPS/ladder/sea/bin/toyclim_ladder_sea
BIN=$W/out/energy_smoothing/bin/toyclim_1f372f342b52
COPY=$W/out/energy_smoothing/copies/TEST_ONLY_C_flux_form_NOT_A_CASE_RESTART_gate_day2191.5
L=cases/bench/ladder; K=cases/bench/energy_smoothing
mkdir -p "$O"
case $1 in proof|compare|copy|test) ;; *) sed -n 2,12p "$0"; exit 7 ;; esac
exec 9>"$O/$1.lock"; flock -n 9 || { echo "another start of this script is at work"; exit 8; }
"do_$1"
exit 0
}
say() { echo "$(date '+%F %T') $*" | tee -a "$O/done.txt"; }
halt() { say "STOP ($1): $2"; exit "$1"; }
sums() { sha256sum -c --quiet tools/energy_smoothing_earth.sha256 >&2; }

do_proof() { # step 1's own case with its windows moved to the start, so that all output is written
  local x n s files
  sums || halt 9 "a checksum differs"
  [ ! -e "$O/proof_step1" ] || halt 8 "$O/proof_step1 exists"
  sed 's/start = "2556.75day"/start = "2191.5day"/' $L/gate_sea_t42.toml >"$O/proof.toml"
  [ "$(grep -c 'start = "2191.5day"' "$O/proof.toml")" = 2 ] || halt 7 "windows not moved"
  for x in step1:$STEP1 off:$BIN; do
    n=proof_${x%%:*}; s=$(date +%s)
    RAYON_NUM_THREADS=1 nice -n 10 "${x#*:}" run --config "$O/proof.toml" --out "$O/$n" --restart "$GATE" --length 2194.5day >"$O/$n.log" 2>&1 9>&- || halt 11 "$n failed"
    say "$n: $(($(date +%s) - s)) s"
  done
  do_compare
}
do_compare() { # the second half of `proof` alone
  local files d x
  for x in step1 off; do [ -f "$O/proof_$x/run_health.json" ] || halt 7 "proof_$x has not ended: nothing compared"; done
  files=$(cd "$O/proof_step1" && find . -type f | wc -l)
  [ "$files" -ge 600 ] || halt 11 "only $files files"
  d=$(diff -rq "$O/proof_step1" "$O/proof_off" | grep -v '/meta.json differ$')
  [ -z "$d" ] || { echo "$d" >"$O/proof.diff"; halt 11 "PROOF FAILED: $(echo "$d" | wc -l) of $files files differ, list in proof.diff"; }
  say "proof: $files files equal; meta.json apart from the commit: $(diff "$O/proof_step1/meta.json" "$O/proof_off/meta.json" | grep '^[<>]' | grep -v '"git_hash"' | tr -s ' ' | tr '\n' ';' | sed 's/^$/equal/')"
}

do_copy() {
  [ ! -e "$COPY" ] || halt 8 "$COPY exists"
  mkdir -p "$COPY" && cp "$GATE"/* "$COPY/" && python3 -I - "$GATE" "$COPY" <<'P' || halt 9 "the copy"
import json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
x = json.loads((d / "restart.json").read_text())
assert "conserve_energy" not in x["config"]["diffusion"]
x["config"]["diffusion"]["conserve_energy"] = True
(d / "restart.json").write_text(json.dumps(x, indent=2))
(d / "TEST_ONLY.txt").write_text("Copy of the restart of the gate Earth (out/q56/t42_gate_x81, day 2191.5).\nchanged: config.diffusion.conserve_energy = true added in restart.json, "
                                 "nothing else.\nStage C of docs/plans/energy-smoothing-repair.md only. No other run may start from it.\n")
P
  check_copy || halt 9 "the copy"
}
check_copy() {
  python3 -I - "$GATE" "$COPY" <<'P'
import hashlib, json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.iterdir() if x.name != "restart.json")
if not a or a != sorted(x.name for x in d.iterdir() if x.name not in ("restart.json", "TEST_ONLY.txt")) or any(h(s / x) != h(d / x) for x in a):
    sys.exit("the arrays differ")
old, new = (json.loads((x / "restart.json").read_text()) for x in (s, d))
if new["config"]["diffusion"].pop("conserve_energy") is not True or old != new:
    sys.exit("the settings differ in more than the key")
print(f"{d.name}: {len(a)} files equal by sha256, only the key differs")
P
}

stopped() { case $1 in 129|130|137|143) return 0 ;; esac; return 1; }  # hang-up, interrupt, kill, terminate
whole() { [ -f "$1/run_health.json" ] && [ -f "$1/restart/restart.json" ]; }
year() { # folder, name, case, restart, end day
  local d=$1/$2 s rc
  [ "$(cat "$d.done" 2>/dev/null)" = 0 ] && whole "$d" && { say "$d is there"; return; }  # 1. a finished year must also be whole
  ! stopped "$(cat "$d.done" 2>/dev/null)" || mv "$d.done" "$d.done_signal_$(date +%s)"  # 3. left by the first script
  [ ! -e "$d.done" ] || halt 8 "$d ended with code $(cat "$d.done")"
  # 2. a model whose script was killed may still write here; from now on the model also holds the lock (no 9>&- below)
  ! pgrep -f -- "--out [^ ]*energy_on/$2( |\$)" >/dev/null || halt 8 "a model still writes into $d"
  [ ! -e "$d" ] || { mv "$d" "$d.unfinished_$(date +%s)" && say "$d was not finished, moved aside"; }
  sums || halt 9 "a checksum differs"
  [ -f "$4/restart.json" ] || halt 7 "no restart in $4"
  [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 18 ] || halt 10 "less than 18 GB free: 10 GB and the 6 GB of a year"
  mkdir -p "$1"; s=$(date +%s); say "$d: start, 4 threads"
  RAYON_NUM_THREADS=4 nice -n 10 "$BIN" run --config "$3" --out "$d" --restart "$4" --length "$5day" >"$d.log" 2>&1
  rc=$?
  ! stopped $rc || halt $rc "$d: stopped from outside; the same command makes this year again"  # 3. no .done then; a crash (134, 139, ...) gets one
  echo $rc >"$d.done"
  say "$d: rc=$rc, $(($(date +%s) - s)) s"
  [ $rc = 0 ] || halt $rc "the model ended with code $rc"
  whole "$d" || halt 12 "$d: no health record or no restart"
}
do_test() {
  check_copy || halt 9 "the copy"
  say "test: waits for the hab1 run"
  while [ ! -e "$MAPS/hab1/info.done" ] && pgrep -f 'out/hab1/run\.sh|thai/hab1_info_t21\.toml' >/dev/null; do sleep 20 9>&-; done
  local d=$O/energy_on
  year "$d" y7 $K/TEST_ONLY_C_years.toml "$COPY" 2556.75
  year "$d" y8 $K/TEST_ONLY_C_years.toml "$d/y7/restart" 2922
  year "$d" y9 $K/TEST_ONLY_C_year9.toml "$d/y8/restart" 3287.25
  say "all done"
}
main "$@"
