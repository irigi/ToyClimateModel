#!/bin/bash
# Item 7 at 54 degrees with the wind-driven ocean (information only): docs/plans/investigation-dry-planet.md, section S.
#   tools/tilt_wind_ocean.sh copy   labelled start state: the settled slab state of day 10800 plus the ocean computed beforehand
#   tools/tilt_wind_ocean.sh test   five days from the copy in out/tilt_ocean/test, nothing in done.txt
#   tools/tilt_wind_ocean.sh run    years of 360 days: 30 of spin-up, 10 read if settled (tools/equilibrium.py), else 10 more, once;
#                                   after a stop or a restart of the computer the same command goes on behind the last finished
#                                   year; an unfinished one is moved aside (*.unfinished_TIME), its time counts
# THREADS (default 4), nice 10. Checksums (tools/tilt_wind_ocean.sha256), free disk and time before every year, stop rules after it.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/tilt_ocean; cd "$W" || exit 1
BIN=/home/blue-whale/Projects/tcm-wt-physfix/out/physfix/bin/toyclim_main_abfcd17
SRC=$W/out/tilt_low/ctl/lin15_def_o54_t21_c2; N=lin15_wind_o54_t21; CASE=$W/cases/bench/linsenmeier2015/$N.toml
COPY=$O/TEST_ONLY_wind_ocean_added_NOT_A_CASE_RESTART_o54_day10800; OCEAN=$O/ocean_start
PY=/home/blue-whale/Projects/ToyClimateModel/.venv/bin/python
SPIN=30        # years not read
LIMIT=7200     # seconds per year, counted only while the computer is awake
TOTAL=86400    # the same for all years together
LONGEST=1500   # longest year so far (first guess)
USED=0
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "tilt wind ocean: $* - STOPPED $(date '+%F %T')"; exit 1; }
sums() { sha256sum -c --quiet tools/tilt_wind_ocean.sha256; }
disk() { [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ]; }
tool() { OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "$PY" tools/tilt_wind_ocean.py "$@"; }
year() { printf '%s/%s_y%02d' "$O" "$N" "$1"; }

# model RESTART END_DAY OUT LIMIT: one run under the time limit; sleep does not advance while the computer is suspended. Sets AWAKE
model() {
  local p rc
  AWAKE=0
  RAYON_NUM_THREADS=${THREADS:-4} nice -n 10 "$BIN" run --config "$CASE" --restart "$1" --length "${2}day" --out "$3" > "$3.log" 2>&1 &
  p=$!; trap 'kill $p 2> /dev/null; say "tilt wind ocean: ended by a signal, program stopped $(date "+%F %T")"; exit 143' TERM INT HUP
  while kill -0 $p 2> /dev/null; do
    sleep 5; AWAKE=$((AWAKE + 5)); echo $AWAKE > "$3.awake"
    [ $AWAKE -lt "$4" ] || { echo "time limit of $4 s awake" >> "$3.log"; kill $p; break; }
  done
  wait $p; rc=$?; trap - TERM INT HUP; return $rc
}
# piece YEAR: one year with all checks
piece() {
  local n rc x d t r lim
  d=$(year "$1"); n=$(basename "$d"); r=$COPY/restart; [ "$1" = 1 ] || r=$(year $(($1 - 1)))/restart
  if [ -e "$d" ] && ! grep -q "^$n rc=" "$O/done.txt"; then  # interrupted: moved aside, nothing deleted
    t=$(date +%m%d_%H%M%S)
    [ -e "$d.awake" ] || echo 5 > "$d.awake"
    mv "$d" "$d.unfinished_$t" && mv "$d.log" "$d.unfinished_$t.log" && mv "$d.awake" "$d.unfinished_$t.awake" || fail "$d could not be moved aside"
    say "$n: an unfinished folder is moved to $d.unfinished_$t"
  fi
  for x in "$d".unfinished_*.awake; do [ ! -e "$x" ] || USED=$((USED + $(tail -1 "$x" | tr -dc 0-9) + 0)); done
  if [ -e "$d" ]; then  # a finished, sound year is kept, anything else stops
    x=$(grep "^$n rc=0 " "$O/done.txt" | tail -1 | sed 's/.* awake=\([0-9]*\)s .*/\1/')
    [ -n "$x" ] && tool health "$d" > /dev/null || fail "$d exists and is not a finished, sound year"
  else
    lim=$((TOTAL - USED)); [ $lim -ge $LONGEST ] || fail "$n: 24 h used up ($USED s)"
    [ $lim -le $LIMIT ] || lim=$LIMIT
    sums || fail "$n: checksum of the program, the case, the start state or a tool"
    disk || fail "$n: less than 10 GB free"
    model "$r" $((10800 + 360 * $1)) "$d" $lim; rc=$?; x=$AWAKE
    say "$n rc=$rc awake=${x}s end $(date '+%F %T')"
    [ $rc = 0 ] || fail "$n: the program ended with $rc"
    t=$(tool health "$d"); rc=$?; say "  $n: $t"
    [ $rc = 0 ] || fail "$n: a stop rule of the plan"
  fi
  USED=$((USED + x)); [ "$x" -le $LONGEST ] || LONGEST=$x
}
# window FIRST LAST: the ten years as one folder and the settling test; returns 0 if settled
window() {
  local w y=() i x
  w=$O/window_y$1; for i in $(seq "$1" "$2"); do y+=("$(year "$i")"); done
  [ -e "${w}_c1/diagnostics.csv" ] || tool merge "${w}_c1" "$(year $(($1 - 1)))" "${y[@]}" || fail "years $1 to $2 could not be joined"
  x=$("$PY" tools/equilibrium.py "${w}_c1" 2>&1); say "$x"
  case "$(echo "$x" | tail -1)" in EQUILIBRATED) return 0 ;; "NOT EQUILIBRATED") return 1 ;; *) fail "settling test unreadable" ;; esac
}

case $1 in
  copy) tool start make "$SRC" "$OCEAN" "$COPY" ;;
  test)
    sums && tool start check "$SRC" "$OCEAN" "$COPY" || exit 1
    [ ! -e "$O/test" ] || { echo "$O/test exists" >&2; exit 1; }
    model "$COPY/restart" 10805 "$O/test" $LIMIT; rc=$?
    tail -1 "$O/test.log"; [ $rc = 0 ] && tool health "$O/test" ;;
  run)
    exec 9> "$O/run.lock"; flock -n 9 || { echo "already running" >&2; exit 1; }
    say "tilt wind ocean: pid $$, program sha256 $(sha256sum "$BIN" | cut -c1-64), $(date '+%F %T')"
    tool start check "$SRC" "$OCEAN" "$COPY" || fail "the start state is not in order"
    for n in $(seq 1 $((SPIN + 10))); do piece "$n"; done
    if window $((SPIN + 1)) $((SPIN + 10)); then s="settled in years $((SPIN + 1)) to $((SPIN + 10))"
    else
      for n in $(seq $((SPIN + 11)) $((SPIN + 20))); do piece "$n"; done
      if window $((SPIN + 11)) $((SPIN + 20)); then s="settled in years $((SPIN + 11)) to $((SPIN + 20))"; else s="not settled"; fi
    fi
    say "tilt wind ocean: all done, $s, $USED s awake, $(date '+%F %T')" ;;
  *) sed -n '2,9p' "$0"; exit 2 ;;
esac
