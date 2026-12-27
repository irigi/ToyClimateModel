#!/bin/bash
# TEST ONLY runs 1 to 5 of docs/plans/investigation-dry-planet.md, section H (question 327). T21, ONE thread, one after the other.
#   tools/made_energy_runs.sh check     every check of the runner, starts no program
#   tools/made_energy_runs.sh smoke     cases 1 and 2, 1 day each, in out/made_energy/smoke
#   tools/made_energy_runs.sh run       all five; approved by the advisor on 2026-12-27, 21:27
#   tools/made_energy_runs.sh copytest RESTART NEW sigma|nofixer     the labelled copy alone
# Before every piece: checksum of program and inputs, no existing folder, 10 GB free, restart there; stops at the first failure.
# Every piece takes the readers' lock by itself, so another reader can work between two pieces. Return codes in out/made_energy/done.txt.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/made_energy; K=$W/cases/bench/made_energy; cd "$W" || exit 1
B=$W/out/physfix/bin/toyclim_main_abfcd17
SHA=432b7c7cb397cd6e312d362df03f9e7a7444891be5f1f2bef16dd9affa62f8d3
LOCK=/home/blue-whale/Projects/tcm-mail/reader.lock
say() { echo "$(date '+%F %T') $*" | tee -a "$O/done.txt"; }
halt() { say "STOP: $*"; exit 1; }
case_of() { ls "$K"/TEST_ONLY_made_energy_"$1"_*.toml; }
guard() { # output folder, restart or "-"
  [ "$(sha256sum "$B" | cut -d' ' -f1)" = "$SHA" ] || halt "program checksum differs"
  sha256sum -c --quiet "$K/inputs.sha256" || halt "input checksum differs"
  [ ! -e "$1" ] || halt "$1 exists"
  [ "$(df -BG --output=avail "$O" | tail -1 | tr -dc 0-9)" -ge 10 ] || halt "less than 10 GB free"
  [ "$2" = - ] || [ -f "$2/restart.json" ] || halt "no restart in $2"
}
piece() { # case number, output folder, restart or "-", end day
  local c t0 rc r=(); c=$(case_of "$1"); guard "$2" "$3"
  [ "$3" = - ] || r=(--restart "$3")
  mkdir -p "$(dirname "$2")"
  t0=$(date +%s)
  flock "$LOCK" env RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 7200 nice -n 10 "$B" run --config "$c" "${r[@]}" --out "$2" --length "$4day" > "$2.log" 2>&1
  rc=$?
  say "run $1 to day $4 rc=$rc wall=$(($(date +%s) - t0))s (waiting for the lock included) threads=1"
  [ $rc = 0 ] || halt "run $1 to day $4 rc=$rc"
  [ -f "$2/run_health.json" ] && [ -f "$2/restart/restart.json" ] || halt "run $1 to day $4: no health record or restart"
  python3 - "$2/run_health.json" <<'P' | tee -a "$O/done.txt"
import json, sys
h = json.load(open(sys.argv[1]))
print("    Courant %.3f, made in the air %+.3f W/m2" % (h["courant_max"]["value"], h["closure"]["energy_atm_W_m2"]))
P
}
chain() { # case number, first restart, end days
  local n=$1 r=$2 e d; shift 2
  for e in "$@"; do d=$O/run$n/d$(printf %03d "$e"); piece "$n" "$d" "$r" "$e"; r=$d/restart; done
}
copy() { # restart, new folder, "sigma" or "nofixer": labelled copy, one setting changed in restart.json
  [ ! -e "$2" ] || halt "$2 exists"
  [ -f "$1/restart.json" ] || halt "no restart in $1"
  mkdir -p "$2" && cp "$1"/*.npy "$1/restart.json" "$2/" || halt "copy to $2"
  python3 - "$1" "$2" "$3" <<'P' | tee -a "$O/done.txt"
import hashlib, json, sys
from pathlib import Path
s, d, what = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
path, old, new = {"sigma": (("diffusion", "temperature"), "pressure", "sigma"), "nofixer": (("mass_fixer",), None, False)}[what]
read = lambda x: json.loads((x / "restart.json").read_text())
def swap(j, a, b):
    k = j["config"]
    for p in path[:-1]:
        k = k[p]
    assert k[path[-1]] == a and type(k[path[-1]]) is type(a), k[path[-1]]
    k[path[-1]] = b
    return j
(d / "restart.json").write_text(json.dumps(swap(read(d), old, new), indent=2))
name = ".".join(("config", *path))
(d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged: {name} {old} -> {new} in restart.json, nothing else.\nFor section H, question 327 only. No other run may start from it.\n")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
assert a and a == sorted(x.name for x in d.glob("*.npy")) and all(sha(s / x) == sha(d / x) for x in a), "arrays differ"
assert swap(read(d), new, old) == read(s), "more than one setting differs"
print(f"    {d.name}: {len(a)} arrays equal by sha256, only {name} differs")
P
  [ "${PIPESTATUS[0]}" = 0 ] || halt "check of the copy $2"
}
label() { echo "$O/copies/TEST_ONLY_$1_NOT_A_CASE_RESTART_day090"; }
ready() {
  local n x
  for n in 1 2 3 4 5; do [ -f "$(case_of $n)" ] || halt "no case $n"; guard "$O/run$n" -; done
  for x in sigma nofixer; do [ ! -e "$(label $x)" ] || halt "$(label $x) exists"; done
}
mkdir -p "$O"
case $1 in
  check) ready; say "check passed: program and inputs by sha256, run1 to run5 and copies do not exist, disk free" ;;
  smoke)
    piece 1 "$O/smoke/run1_day1" - 1
    piece 2 "$O/smoke/run2_day1" - 1 ;;
  run)
    ready; say "runs started, pid $$"
    chain 1 - 90 100 110 120 130 140 150 160 170 180
    chain 2 - 90 100 110 120 130 140 150 160 170 180
    copy "$O/run1/d090/restart" "$(label sigma)" sigma; chain 3 "$(label sigma)" 100 110 120
    copy "$O/run1/d090/restart" "$(label nofixer)" nofixer; chain 4 "$(label nofixer)" 100 110 120
    chain 5 - 90 100 110 120
    say "all done" ;;
  copytest) copy "$2" "$3" "$4" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
