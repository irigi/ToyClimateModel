#!/bin/bash
# The Earth years with the resistance of plants (docs/plans/plant-resistance.md, section 11): years 7 to 9, once. 4 threads, nice 10,
# limit 14 h (the rain forms took 6.5 h for the same three years). NOT to be started before the coordinator's word.
#   gate_sea_plants_run.sh proof    only the proof: key off, 3 days, bit for bit step 1's program (THREADS=1 for one thread)
#   gate_sea_plants_run.sh year     the proof unless it is on record for this program, then the years
# Return codes: 7 usage or folder, 8 the years exist already or another start is at work, 9 a checksum, 10 less than 10 GB free, 11 the proof failed; else the
# model's own. The code of the years goes to year/years.done, that of the proof to year/proof.done.
ROOT=$(cd "$(dirname "$0")/../../.." && pwd) || exit 7
D=$ROOT/out/plant-resistance/year
GATE=${TOYCLIM_DATA:-$ROOT/../ToyClimateModel}/out/q56/t42_gate_x81
STEP1=${LADDER_ROOT:-$ROOT/../tcm-wt-maps}/out/ladder/sea/bin/toyclim_ladder_sea
NEW=$D/bin/toyclim_plants
CASE=cases/bench/ladder/gate_sea_plants_t42.toml
MAP=out/plant-resistance/maps/t42/plant_cover_lc100.npy
N=${THREADS:-4}
case "$1" in proof|year) ;; *) echo "gate_sea_plants_run.sh proof|year"; exit 7 ;; esac
cd "$ROOT" && [ -d "$D" ] && [ -d "$GATE/restart" ] || { echo "a folder is missing"; exit 7; }
end() { echo "$2" >"$D/$1.done"; echo "$1: end rc=$2 $(date -Is)${3:+; $3}"; exit "$2"; }

exec 9>"$D/lock"
flock -n 9 || { echo "another start of this script is at work"; exit 8; }
[ "$1" = year ] && [ -e "$D/years" ] && { echo "$D/years exists: one run only"; exit 8; }  # leaves its .done alone
what=proof; [ "$1" = year ] && what=years
sha256sum -c "$D/sha256" || end $what 9 "a checksum differs"
for f in "$STEP1" "$NEW" "$CASE" cases/bench/ladder/gate_sea_t42.toml "$MAP"; do
  sum=$(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)
  [ -n "$sum" ] && grep -qF "$sum" "$D/sha256" || end $what 9 "$f is missing or not on the list"
done
free=$(df --output=avail -k "$D" | tail -1)
[ "$free" -ge $((10 * 1024 * 1024 + 12 * 1024 * 1024)) ] || end $what 10 "less than 22 GB free: 10 GB and the 12 GB of the run"

proof() {
  # step 1's own case, its windows moved to the start so that all output is written; both programs, 3 days
  rm -rf "$D/proof_step1" "$D/proof_off" "$D/proof.ok"
  sed 's/start = "2556.75day"/start = "2191.5day"/' cases/bench/ladder/gate_sea_t42.toml >"$D/proof.toml"
  [ "$(grep -c 'start = "2191.5day"' "$D/proof.toml")" = 2 ] || return 11
  for x in step1:"$STEP1" off:"$NEW"; do
    n=proof_${x%%:*}
    RAYON_NUM_THREADS=$N timeout 60m nice -n 10 "${x#*:}" run --config "$D/proof.toml" --out "$D/$n" --restart "$GATE/restart" --length 2194.5day >"$D/$n.log" 2>&1
    rc=$?; echo "$n rc=$rc"; [ $rc = 0 ] || return 11
  done
  files=$(cd "$D/proof_step1" && find . -type f | wc -l)
  [ "$files" -ge 600 ] || { echo "only $files files"; return 11; }
  diff -rq "$D/proof_step1" "$D/proof_off" >"$D/proof.diff"
  echo "$files files; different:"; cat "$D/proof.diff"
  # meta.json may differ in the commit and nothing else
  grep -v '/meta.json differ$' "$D/proof.diff" && return 11
  [ "$(diff "$D/proof_step1/meta.json" "$D/proof_off/meta.json" | grep '^[<>]' | grep -vc '"git_hash"')" = 0 ] || { echo "meta.json differs in more than the commit"; return 11; }
  sha256sum "$NEW" "$STEP1" >"$D/proof.ok"
}

if [ "$1" = proof ] || ! sha256sum -c --quiet "$D/proof.ok" 2>/dev/null; then
  echo "proof: start $(date -Is), $N threads"
  proof || end $what 11 "PROOF FAILED: the years are not started"
  echo "proof: bit for bit"
fi
[ "$1" = proof ] && end proof 0
echo "years: start $(date -Is), $N threads"
RAYON_NUM_THREADS=$N timeout 14h nice -n 10 "$NEW" run --config "$CASE" --out "$D/years" --restart "$GATE/restart" >"$D/years.log" 2>&1
end years $?
