#!/bin/bash
# Item 7 at 54 degrees with [clouds] low_cloud = "rh" (information only): docs/plans/investigation-dry-planet.md, section R.
#   tools/tilt_low_cloud.sh copy   labelled copy of the settled state of day 10800, the one changed key in its settings record
#   tools/tilt_low_cloud.sh test   five days from the copy in out/tilt_low/test, nothing in done.txt
#   tools/tilt_low_cloud.sh run    2 to 4 pieces of 3600 days until tools/equilibrium.py passes, then the control (years 21-30 again);
#                                  after an interruption the same command goes on behind the finished pieces; the unfinished one
#                                  is moved aside (*.unfinished_TIME), its time counts
# 4 threads, nice 10. Checksums (tools/tilt_low_cloud.sha256), free disk and time budget before every piece, stop rules after it.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/tilt_low; K=$W/cases/bench/linsenmeier2015; cd "$W" || exit 1
OLD=/home/blue-whale/Projects/tcm-wt-physfix/out
BIN=$OLD/physfix/bin/toyclim_main_abfcd17; C=$OLD/bench/lin15_def_o54_t21
N=lin15_rhlow_o54_t21; COPY=$O/TEST_ONLY_low_cloud_rh_NOT_A_CASE_RESTART_o54_day10800
CTL=$O/ctl/lin15_def_o54_t21_c2
LIMIT=28800    # seconds per piece, counted only while the computer is awake
TOTAL=86400    # the same for all pieces and the control together
LONGEST=14800  # longest piece so far (the old _c1 took 14751 s)
KEEP=14800     # always kept for the control
USED=0
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "tilt low cloud: $* - STOPPED $(date '+%F %T')"; exit 1; }
sums() { sha256sum -c --quiet tools/tilt_low_cloud.sha256; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }

# copy make|check: every array equal to the source by checksum, only low_cloud differs in the settings record
copy() {
  python3 - "$1" "$C"_c2/restart "$COPY" <<'P'
import hashlib, json, shutil, sys
from pathlib import Path
what, s, d = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
want = json.loads((s / "restart.json").read_text())
c = want["config"]["physics"]["clouds"]
assert c == {"scheme": "diagnostic"} and want["scalars"]["steps"] * want["config"]["dt"] == 10800 * 86400, "not the expected source"
c["low_cloud"] = "rh"
r = d / "restart"
if what == "make":
    r.mkdir(parents=True)
    for x in s.glob("*.npy"):
        shutil.copy2(x, r)
    (r / "restart.json").write_text(json.dumps(want, indent=2))
    (d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged in restart.json only: physics.clouds.low_cloud = rh.\n"
                                     "For questions 360 to 362 only. No benchmark run may start from it.\n")
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
if not (a and a == sorted(x.name for x in r.glob("*.npy")) and all(h(s / x) == h(r / x) for x in a)):
    sys.exit("arrays differ")
if json.loads((r / "restart.json").read_text()) != want:
    sys.exit("settings differ")
print(f"{d.name}: {len(a)} arrays equal by sha256, only low_cloud differs")
P
}
# stop rules of the plan after a piece: Courant number and energy closure
health() {
  python3 - "$1" <<'P'
import json, sys
h = json.load(open(sys.argv[1] + "/run_health.json"))
x = h["courant_max"]["value"], abs(h["closure"]["energy_atm_W_m2"])
print("Courant {:.3f} (0.8), energy closure {:.3f} W/m2 (0.3)".format(*x))
sys.exit(not (x[0] <= 0.8 and x[1] <= 0.3))
P
}
# the control repeats the old piece: state, daily rows and every map the old run saved
repeats() {
  local a b n=0
  cmp "$1/diagnostics.csv" "$2/diagnostics.csv" || return 1
  for a in "$1"/restart/*.npy "$1"/climatology/*.npy; do
    b=$2/${a#"$1"/}; cmp "$a" "$b" || return 1; n=$((n + 1))
  done
  [ $n -gt 100 ] && echo "control repeats _c2 byte for byte: diagnostics.csv and $n arrays"
}
# model CASE RESTART END_DAY OUT [LIMIT]: one run under the time limit; sleep does not advance while the computer is suspended. Sets AWAKE
model() {
  local p rc limit=${5:-$LIMIT}
  AWAKE=0
  RAYON_NUM_THREADS=4 nice -n 10 "$BIN" run --config "$1" --restart "$2" --length "${3}day" --out "$4" > "$4.log" 2>&1 &
  p=$!; trap 'kill $p 2> /dev/null; say "tilt low cloud: ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; AWAKE=$((AWAKE + 5)); echo $AWAKE > "$4.awake"
    [ $AWAKE -lt "$limit" ] || { echo "time limit of $limit s awake" >> "$4.log"; kill $p; break; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}
# piece NAME CASE RESTART END_DAY OUT KEPT_TIME: one piece with all checks; returns 2 if the time budget does not allow it
piece() {
  local rc x lim t
  if [ -e "$5" ] && ! grep -q "^$1 rc=" "$O/done.txt"; then  # interrupted: moved aside, nothing deleted
    t=$(date +%m%d_%H%M%S)
    mv "$5" "$5.unfinished_$t" && mv "$5.log" "$5.unfinished_$t.log" && mv "$5.awake" "$5.unfinished_$t.awake" || fail "$5 could not be moved aside"
    say "$1: an unfinished folder is moved to $5.unfinished_$t"
  fi
  for x in "$5".unfinished_*.awake; do [ ! -e "$x" ] || USED=$((USED + $(cat "$x"))); done
  if [ -e "$5" ]; then  # a finished, sound piece is kept, anything else stops
    x=$(grep "^$1 rc=0 " "$O/done.txt" | tail -1 | sed 's/.* awake=\([0-9]*\)s .*/\1/')
    [ -n "$x" ] && health "$5" > /dev/null || fail "$5 exists and is not a finished piece"
    say "$1: finished before, kept"
  else
    lim=$((TOTAL - USED - $6)); x=$LONGEST; [ "$6" != 0 ] || x=$KEEP
    [ $lim -ge "$x" ] || return 2
    [ $lim -le $LIMIT ] || lim=$LIMIT
    sums || fail "$1: checksum of the program, a case or the start state"
    disk || fail "$1: less than 10 GB free"
    model "$2" "$3" "$4" "$5" $lim; rc=$?; x=$AWAKE
    say "$1 rc=$rc awake=${x}s end $(date '+%F %T')"
    [ $rc = 0 ] || fail "$1: the program ended with $rc"
  fi
  USED=$((USED + x)); [ "$x" -le $LONGEST ] || LONGEST=$x
  x=$(health "$5"); rc=$?; say "  $1: $x"
  [ $rc = 0 ] || fail "$1: a stop rule of the plan"
}

case $1 in
  copy) mkdir -p "$O/ctl"; copy make && ln -s "$(basename "$COPY")" "$O/$N" && ln -s "${C}_c1" "$O/ctl/lin15_def_o54_t21_c1" ;;
  test)
    sums && copy check || exit 1
    [ ! -e "$O/test" ] || { echo "$O/test exists" >&2; exit 1; }
    model "$K/$N.toml" "$COPY/restart" 10805 "$O/test"; rc=$?
    tail -1 "$O/test.log"; [ $rc = 0 ] && health "$O/test" ;;
  run)
    exec 9> "$O/run.lock"; flock -n 9 || { echo "already running" >&2; exit 1; }
    say "tilt low cloud: pid $$, program sha256 $(sha256sum "$BIN" | cut -c1-64), $(date '+%F %T')"
    copy check || fail "the copy is not in order"
    r=$COPY/restart; settled=no
    for n in 1 2 3 4; do
      piece "${N}_c$n" "$K/$N.toml" "$r" $((10800 + 3600 * n)) "$O/${N}_c$n" $KEEP ||
        { say "tilt low cloud: no time left for piece $n beside the control"; break; }
      r=$O/${N}_c$n/restart
      x=$(python3 tools/equilibrium.py "$O/${N}_c$n" 2>&1); say "$x"
      case "$(echo "$x" | tail -1)" in
        EQUILIBRATED) [ $n -lt 2 ] || { settled=yes; break; } ;;
        "NOT EQUILIBRATED") ;;
        *) fail "settling test unreadable for piece $n" ;;
      esac
    done
    say "tilt low cloud: settled $settled"
    piece control "$K/lin15_def_o54_t21_more.toml" "${C}_c1/restart" 10800 "$CTL" 0 || fail "no time left for the control"
    x=$(repeats "${C}_c2" "$CTL" 2>&1); rc=$?; say "$x"
    [ $rc = 0 ] || fail "the control does not repeat _c2"
    say "tilt low cloud: all done, $USED s awake, $(date '+%F %T')" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
