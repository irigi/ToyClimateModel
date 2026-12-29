#!/bin/bash
# Stage B runs of docs/plans/energy-smoothing-repair.md with [diffusion] conserve_energy = true. T21, ONE thread, one after the other.
#   tools/energy_smoothing_runs.sh old PROGRAM      the program of this branch, key off, continues a restart from before the key: bit for bit?
#   tools/energy_smoothing_runs.sh run PROGRAM      B3, B4 (days 90 to 180 in pieces of 10), B5 (500 days), B6 (1 year)
# Stops at the first failure; return codes in out/energy_smoothing/done.txt. Program noted by sha256.
W=$(cd "$(dirname "$0")/.." && pwd); cd "$W" || exit 1
O=$W/out/energy_smoothing; K=cases/bench/energy_smoothing; M=out/made_energy; Q=/home/blue-whale/Projects/ToyClimateModel/out
B=$2; mkdir -p "$O"
say() { echo "$(date '+%F %T') $*" | tee -a "$O/done.txt"; }
halt() { say "STOP: $*"; exit 1; }
piece() { # case, restart, output folder, end day
  local t0 rc
  [ ! -e "$3" ] || halt "$3 exists"; [ -f "$2/restart.json" ] || halt "no restart in $2"
  [ "$(df -BG --output=avail "$O" | tail -1 | tr -dc 0-9)" -ge 10 ] || halt "less than 10 GB free"
  mkdir -p "$(dirname "$3")"; t0=$(date +%s)
  RAYON_NUM_THREADS=1 timeout 14400 nice -n 10 "$B" run --config "$1" --restart "$2" --out "$3" --length "$4day" > "$3.log" 2>&1
  rc=$?
  say "$3 to day $4 rc=$rc wall=$(($(date +%s) - t0))s"
  [ $rc = 0 ] || halt "rc=$rc"
  [ -f "$3/run_health.json" ] && [ -f "$3/restart/restart.json" ] || halt "no health record or restart"
}
copy() { # restart, new folder: labelled copy with the key on in restart.json, nothing else
  [ ! -e "$2" ] || halt "$2 exists"
  mkdir -p "$2" && cp "$1"/*.npy "$1/restart.json" "$2/" || halt "copy to $2"
  python3 -I - "$1" "$2" <<'P' || halt "check of the copy $2"
import hashlib, json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
j = json.loads((d / "restart.json").read_text())
assert "conserve_energy" not in j["config"]["diffusion"]
j["config"]["diffusion"]["conserve_energy"] = True
(d / "restart.json").write_text(json.dumps(j, indent=2))
(d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged: config.diffusion.conserve_energy = true added in restart.json, nothing else.\nStage B of docs/plans/energy-smoothing-repair.md only. No other run may start from it.\n")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
assert a and a == sorted(x.name for x in d.glob("*.npy")) and all(sha(s / x) == sha(d / x) for x in a)
del j["config"]["diffusion"]["conserve_energy"]
assert j == json.loads((s / "restart.json").read_text())
P
}
label() { echo "$O/copies/TEST_ONLY_$1_flux_form_NOT_A_CASE_RESTART"; }
[ -x "$B" ] || halt "no program $B"
say "program $B sha256 $(sha256sum "$B" | cut -c1-64), sum of the maps $(cat $M/map/*.npy | sha256sum | cut -c1-16)"
case $1 in
  old)
    grep -v conserve_energy $K/TEST_ONLY_B3.toml > "$O/old_key_off.toml"
    piece "$O/old_key_off.toml" $M/run1/d170/restart "$O/old/d180" 180
    n=0; for f in $M/run1/d180/restart/*.npy $M/run1/d180/fields/*.npy; do cmp -s "$f" "$O/old/d180/${f#$M/run1/d180/}" || { n=$((n + 1)); echo "differs: $f"; }; done
    cmp $M/run1/d180/diagnostics.csv "$O/old/d180/diagnostics.csv" || n=$((n + 1))
    say "older restart accepted with the key off; files that differ from the old program's day 170 to 180: $n"
    [ $n = 0 ] || halt "$n files differ with the key off" ;;
  run)
    for c in 3 4; do
      copy $M/run$((c - 2))/d090/restart "$(label B$c)"; r=$(label B$c)
      for e in 100 110 120 130 140 150 160 170 180; do piece $K/TEST_ONLY_B$c.toml "$r" "$O/B$c/d$e" $e; r=$O/B$c/d$e/restart; done
    done
    copy $Q/q39b/runs/ks15_rot1_p2/restart "$(label B5)"; piece $K/TEST_ONLY_B5.toml "$(label B5)" "$O/B5" 3500
    copy $Q/q31/runs/earth_slab_s3/restart "$(label B6)"; piece $K/TEST_ONLY_B6.toml "$(label B6)" "$O/B6" 11322.75
    say "all done" ;;
  *) sed -n '2,5p' "$0"; exit 2 ;;
esac
