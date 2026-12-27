#!/bin/bash
# TEST ONLY: three Earth years with a smoothing time of 12 h in place of 2.4 h (docs/plans/earth-smoothing.md, question 326).
#   TEST_ONLY_smoothing_run.sh copy   the labelled copy of the gate's restart, smoothing time 12 h in its settings record
#   TEST_ONLY_smoothing_run.sh test   start test: one day from the copy, 2 threads, own folder
#   TEST_ONLY_smoothing_run.sh run    years 7 to 9, once. 4 threads, nice 10. NOT to be started before the coordinator's word.
# Return codes: 7 usage or folder, 8 the output exists or another start is at work, 9 a checksum or the copy, 10 less than 22 GB
# free, 11 the start test broke Courant 0.8, 12 time limit, 13 ended by a signal; else the program's own. That of the years goes
# to years.done.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd) || exit 7
O=$ROOT/out/earth-smoothing
GATE=${TOYCLIM_DATA:-$ROOT/../ToyClimateModel}/out/q56/t42_gate_x81/restart
BIN=${LADDER_ROOT:-$ROOT/../tcm-wt-maps}/out/ladder/sea/bin/toyclim_ladder_sea
CASE=cases/bench/ladder/TEST_ONLY_gate_sea_smooth12h_t42.toml
COPY=$O/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_gate_day2191.5
BIN_SHA=7762c585cbe85353f8472ddbe8cae5781e60106a7c47842548a7638ff1e6c133  # step 1's own program
CASE_SHA=a6fdfa0043577b5e5beea3834a735dff7ce8e7b4ad385cea022be75e281cb79f
LIMIT=50400  # 14 h, counted only while the computer is awake
case "$1" in copy|test|run) ;; *) sed -n '2,5p' "$0"; exit 7 ;; esac
cd "$ROOT" && mkdir -p "$O" && [ -d "$GATE" ] || { echo "a folder is missing"; exit 7; }
exec 9>"$O/lock"
flock -n 9 || { echo "another start of this script is at work"; exit 8; }

sum() { sha256sum "$1" 2>/dev/null | cut -c1-64; }
inputs() {
  [ "$(sum "$BIN")" = "$BIN_SHA" ] || { echo "not step 1's program"; return 1; }
  [ "$(sum "$CASE")" = "$CASE_SHA" ] || { echo "the case is not the one of the plan"; return 1; }
}
# every array equal to the gate's by checksum, only the smoothing time differs
check_copy() {
  python3 - "$GATE" "$COPY" <<'P'
import hashlib, json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.iterdir() if x.name != "restart.json")
b = sorted(x.name for x in d.iterdir() if x.name not in ("restart.json", "TEST_ONLY.txt"))
if not a or a != b or any(h(s / x) != h(d / x) for x in a):
    sys.exit("the arrays differ")
old, new = (json.loads((x / "restart.json").read_text()) for x in (s, d))
if (old["config"]["diffusion"].pop("tau"), new["config"]["diffusion"].pop("tau")) != (8640.0, 43200.0) or old != new:
    sys.exit("the settings differ in more than the smoothing time")
print(f"{d.name}: {len(a)} files equal by sha256, only the smoothing time differs")
P
}
# model THREADS END_DAY OUT: `sleep` does not advance while the computer is suspended, so the limit counts awake time only
model() {
  local p n=0 rc
  RAYON_NUM_THREADS=$1 nice -n 10 "$BIN" run --config "$CASE" --restart "$COPY" --length "$2day" --out "$3" >"$3.log" 2>&1 9>&- &
  p=$!
  trap 'kill $p 2>/dev/null; wait $p 2>/dev/null; stopped=13' TERM INT HUP
  while kill -0 $p 2>/dev/null; do
    sleep 5 9>&-
    n=$((n + 5))
    [ $n -lt "$LIMIT" ] || { echo "time limit of $LIMIT s awake" >>"$3.log"; stopped=12; kill $p; break; }
  done
  wait $p; rc=$?
  trap - TERM INT HUP
  return "${stopped:-$rc}"
}

case "$1" in
copy)
  [ ! -e "$COPY" ] || { echo "$COPY exists"; exit 8; }
  mkdir "$COPY" && cp "$GATE"/* "$COPY/" && python3 - "$GATE" "$COPY" <<'P' || exit 9
import json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
x = json.loads((d / "restart.json").read_text())
x["config"]["diffusion"]["tau"] = 43200.0
(d / "restart.json").write_text(json.dumps(x, indent=2))
(d / "TEST_ONLY.txt").write_text("Copy of the restart of the gate Earth (out/q56/t42_gate_x81, day 2191.5).\nchanged: config.diffusion.tau 8640 -> 43200 s in "
                                 "restart.json, nothing else.\nFor the smoothing test of question 326 only. No case and no benchmark run may start from it.\n")
P
  check_copy || exit 9 ;;
test)
  [ ! -e "$O/start_test" ] || { echo "$O/start_test exists"; exit 8; }
  inputs && check_copy || exit 9
  s=$SECONDS
  model 2 2192.5 "$O/start_test"; rc=$?
  echo "start test: rc=$rc, $((SECONDS - s)) s for one day on 2 threads"
  [ $rc = 0 ] || exit $rc
  python3 -c "
import json, sys
h = json.load(open(sys.argv[1]))
c = h['courant_max']['value']
print(f\"Courant {c:.3f} (0.8), vertical {h['vertical_courant_max']['value']:.3f}, energy closure {h['closure']['energy_atm_W_m2']:.3f} W/m2\")
sys.exit(not c <= 0.8)" "$O/start_test/run_health.json" || exit 11 ;;
run)
  [ ! -e "$O/years" ] || { echo "$O/years exists: one run only"; exit 8; }  # leaves its .done alone
  end() { echo "$1" >"$O/years.done"; echo "years: end rc=$1 $(date -Is)${2:+; $2}"; exit "$1"; }
  inputs && check_copy || end 9 "a checksum or the copy"
  [ "$(df --output=avail -k "$O" | tail -1)" -ge $((22 * 1024 * 1024)) ] || end 10 "less than 22 GB free"
  rm -f "$O/years.done"
  echo "years: start $(date -Is), 4 threads"
  model 4 3287.25 "$O/years"
  end $? ;;
esac
