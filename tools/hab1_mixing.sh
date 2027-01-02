#!/bin/bash
# Hab 1 with weaker mixing in stable air: five pieces of 366 days from day 7320 (docs/plans/hab1-columns.md, "Is mixing a part?"). Information only.
#   MIX_THREADS=4 setsid nohup bash tools/hab1_mixing.sh start &     only with the line "hab1 mixing: start" in the coordinator's file
#   bash tools/hab1_mixing.sh trial     one day from day 6954, unchanged and changed, and one day from day 7320 changed; prints no climate number
# Cut pieces as in tools/hab1_long.sh, so that only one key differs. A cut piece is kept under another name and made again.
cd "$(dirname "$0")/.." || exit 7
J=/home/blue-whale/Projects/tcm-wt-prices/out/planets_jan BIN=$J/bin/toyclim OUT=out/hab1_mixing CASE=cases/bench/hab1_mixing/ric025_t21.toml
SAME=/home/blue-whale/Projects/tcm-wt-prices/cases/bench/planets_jan/i3_hab1_t21.toml
DOOR=${PLANET_DOOR:-/home/blue-whale/Projects/tcm-mail/planet-round-open.txt} T=${MIX_THREADS:-4}
case $T in [1-4]) ;; *) echo "MIX_THREADS: 1 to 4"; exit 7 ;; esac
free() { df --output=avail -BG out | tail -1 | tr -dc 0-9; }
check() {
  echo "73f657c9133fc45acb17132a4fb6c7358bcd0e15925de02522490f64d521138b  $BIN
e40f69ad4b769f5a759c672b7e7d58ef4c27286985c907f7b8ab20814550593b  $SAME
b5b770b4ae198124c3acabb27367600d87ea5fa0f328a962d1ce9c07e1721278  reference/spectra/trappist1_btsettl_2600.txt" | sha256sum -c --quiet || { echo "a checksum differs"; exit 9; }
  # one key and the description may differ, nothing else
  [ "$(diff <(grep -v '^#\|^description' "$SAME") <(grep -v '^#\|^description' "$CASE") | grep -c '^[<>]')" = 1 ] || { echo "the case differs in more than one line"; exit 9; }
  grep -q '^ri_crit = 0.25 ' "$CASE" || { echo "the key is not there"; exit 9; }
  [ "$(free)" -ge 15 ] || { echo "$(free) GB free, 15 needed"; exit 10; }
}
run() { RAYON_NUM_THREADS=$T nice -n "$N" timeout "$1" "$BIN" run --config "$2" --restart "$3" --length "$4day" --out "$5" >"$5.log" 2>&1; }

case $1 in
trial)
  check; N=19; mkdir -p $OUT/trial
  exec 9>$OUT/lock; flock -n 9 || { echo "at work already"; exit 8; }
  for x in same:"$SAME":19 weak:"$CASE":19 start:"$CASE":20; do
    IFS=: read -r name c from <<<"$x"
    [ ! -e "$OUT/trial/$name" ] || { echo "$OUT/trial/$name is there already"; exit 8; }
    run 600 "$c" "$J/i3_hab1/y$from/restart" $((from * 366 + 1)) "$OUT/trial/$name"; echo "$name: code $?"
  done ;;
start)
  grep -qx '[[:space:]]*hab1 mixing: start[[:space:]]*' "$DOOR" 2>/dev/null || { echo "CLOSED: $DOOR has no line \"hab1 mixing: start\""; exit 12; }
  check; N=10; mkdir -p $OUT
  for f in docs/plans/hab1-mixing-limits.json docs/plans/hab1-columns.md; do git diff --quiet HEAD -- "$f" && git ls-files --error-unmatch "$f" >/dev/null || { echo "$f is not committed"; exit 9; }; done
  exec 9>$OUT/lock; flock -n 9 || { echo "at work already"; exit 8; }
  before=$J/i3_hab1/y20/restart
  for y in 21 22 23 24 25; do
    d=$OUT/y$y
    if [ ! -e "$d/finished" ]; then
      [ "$(free)" -ge 15 ] || { echo "$(free) GB free, 15 needed" >>$OUT/done.txt; exit 10; }
      for x in "" .log; do [ ! -e "$d$x" ] || mv "$d$x" "$d.cut_$(date +%s)$x" || exit 7; done
      s=$(date +%s); run 14400 "$CASE" "$before" $((y * 366)) "$d"; rc=$?
      echo "$(date '+%F %T') piece $y: code $rc, $(($(date +%s) - s)) s" >>$OUT/done.txt
      [ $rc = 0 ] || exit $rc
      OMP_NUM_THREADS=1 /home/blue-whale/Projects/ToyClimateModel/.venv/bin/python tools/hab1_mixing.py piece "$y" >>$OUT/checks.txt 2>&1 || { echo "piece $y: not in order, see checks.txt" >>$OUT/done.txt; exit 1; }
      touch "$d/finished"
    fi
    before=$d/restart
  done ;;
*) sed -n 2,5p "$0"; exit 7 ;;
esac
