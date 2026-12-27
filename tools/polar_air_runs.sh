#!/bin/bash
# Changed runs of docs/plans/investigation-polar-air.md, sections 5 (ii) and 7. Starts nothing without a word:
#   tools/polar_air_runs.sh copies        labelled copies of the two restarts, smoothing time 12 h in the settings record
#   tools/polar_air_runs.sh tau12         smoothing runs, item 9 at 3 and 1 bar (after the T42 pair, on the coordinator's word)
#   tools/polar_air_runs.sh keyoff        BIN, key off, against the old program: 5 days from three restarts, bitwise (2 threads)
#   tools/polar_air_runs.sh ric CASE...   Ri_c runs; needs BIN (frozen program with the key, NAME.sha256 beside it)
# 4 threads, nice 10, checksum and free disk (10 GB) before every block, return codes in out/polar_air/done.txt.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/polar_air; K=$W/cases/bench/kaspi_showman2015; cd "$W" || exit 1
STEP3=8f1fd4301abb0505427e113b0243f2922058ea433322eb7d6a6857555b8fd7c7  # out/polar_air/toyclim_polar, the program of step 3
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "$* - STOPPED $(date '+%F %T')"; exit 1; }
copy_name() { echo "$O/tau12/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ks15_p$1_day3000"; }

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
# blocks CASE RESTART TIMEOUT END...
blocks() {
  local c=$1 r=$2 tl=$3 n d t0 rc e; shift 3; n=$(basename "$c" .toml); mkdir -p "$O/runs/$n"
  say "$n: program $BIN sha256 $(sha256sum "$BIN" | cut -c1-64)"
  [ -f "$c" ] && [ -f "$r/restart.json" ] || fail "$n: no case or restart"
  for e in "$@"; do
    d=$O/runs/$n/b$(printf %04d "$e")
    (cd "$(dirname "$BIN")" && sha256sum -c --quiet "$(basename "$BIN").sha256") || fail "$n $e: checksum of the program"
    [ "$(df --output=avail -BG "$O" | tail -1 | tr -dc 0-9)" -ge 10 ] || fail "$n $e: less than 10 GB free"
    [ ! -e "$d" ] || fail "$d exists"
    t0=$(date +%s)
    RAYON_NUM_THREADS=4 timeout "$tl" nice -n 10 "$BIN" run --config "$c" --restart "$r" --length "${e}day" --out "$d" > "$d.log" 2>&1
    rc=$?; say "$n to day $e rc=$rc wall=$(($(date +%s) - t0))s end $(date '+%F %T')"
    [ $rc = 0 ] || exit $rc
    say "  $(health "$d")"
    health "$d" > /dev/null || fail "$n $e: a stop rule of the plan"
    r=$d/restart
  done
}
pair_done() { grep -q '^all done' "$O/done.txt" || { echo "not started: the T42 pair of item 9 has not finished" >&2; exit 1; }; }

case $1 in
  copies)
    for b in 1 3; do
      s=$W/out/item9/ks15_p${b}_flux_t21/restart; d=$(copy_name $b)
      [ ! -e "$d" ] || fail "$d exists"
      mkdir -p "$d" && cp "$s"/*.npy "$s/restart.json" "$d/" || fail "copy of $b bar"
      python3 - "$s" "$d" <<'P' || fail "check of the copy of $b bar"
import hashlib, json, sys
from pathlib import Path
s, d = map(Path, sys.argv[1:])
new = json.loads((d / "restart.json").read_text())
assert new["config"]["diffusion"]["tau"] == 8640.0
new["config"]["diffusion"]["tau"] = 43200.0
(d / "restart.json").write_text(json.dumps(new, indent=2))
(d / "TEST_ONLY.txt").write_text(f"Copy of {s}\nchanged: config.diffusion.tau 8640 -> 43200 s in restart.json, nothing else.\n"
                                 "For the smoothing test of question 323 only. No benchmark run may start from it.\n")
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
a = sorted(x.name for x in s.glob("*.npy"))
assert a == sorted(x.name for x in d.glob("*.npy")) and all(h(s / x) == h(d / x) for x in a), "arrays differ"
old, new = (json.loads((x / "restart.json").read_text()) for x in (s, d))
assert old["config"]["diffusion"].pop("tau") == 8640.0 and new["config"]["diffusion"].pop("tau") == 43200.0 and old == new
print(f"{d.name}: {len(a)} arrays equal by sha256, only the smoothing time differs")
P
    done ;;
  tau12)
    pair_done; BIN=$O/toyclim_polar
    [ "$(sha256sum "$BIN" | cut -c1-64)" = "$STEP3" ] || fail "tau12: not the program of step 3"
    for b in 3 1; do blocks "$K/ks15_p${b}_tau12_t21.toml" "$(copy_name $b)" 3600 3300 3600 3900 4200 4500; done
    say "tau12 done $(date '+%F %T')" ;;
  keyoff)
    [ -n "$BIN" ] && [ -x "$BIN" ] || fail "keyoff: BIN is not set to a program"
    s=$(sha256sum "$BIN" | cut -c1-64); t=$O/keyoff_${s:0:12}; [ ! -e "$t" ] || fail "$t exists"
    mkdir -p "$t"; M=$W/cases/bench/merlis_schneider2010
    for x in "p1 $K/ks15_p1_flux_t21.toml out/item9/ks15_p1_flux_t21 3005" "p3 $K/ks15_p3_flux_t21.toml out/item9/ks15_p3_flux_t21 3005" \
             "fast $M/ms10_fast_paper_t42.toml out/item1_paper/ms10_fast_paper_t42 4005"; do
      read -r n c r e <<< "$x"
      RAYON_NUM_THREADS=2 timeout 1200 nice -n 10 "$BIN" run --config "$c" --restart "$W/$r/restart" --length "${e}day" --out "$t/$n" > "$t/$n.log" 2>&1 \
        || fail "keyoff $n: the program failed"
      a=$(cd "$O/check/${n}_old/restart" && sha256sum -- *.npy) && b=$(cd "$t/$n/restart" && sha256sum -- *.npy) || fail "keyoff $n: arrays missing"
      [ "$(wc -l <<< "$a")" = 222 ] && [ "$a" = "$b" ] || fail "keyoff $n: not bitwise equal to the old program"
    done
    echo "$s" >> "$O/keyoff_ok.txt"; say "keyoff passed: $BIN sha256 $s, 3 x 222 restart arrays bitwise equal $(date '+%F %T')" ;;
  ric)
    pair_done; shift; [ $# -gt 0 ] || fail "ric: no case given"
    [ -n "$BIN" ] && [ -x "$BIN" ] || fail "ric: BIN is not set to a program"
    [ "$(sha256sum "$BIN" | cut -c1-64)" != "$STEP3" ] || fail "ric: BIN is the program of step 3, without the key"
    grep -qx "$(sha256sum "$BIN" | cut -c1-64)" "$O/keyoff_ok.txt" 2> /dev/null || fail "ric: this program has not passed keyoff"
    for c in "$@"; do
      case $(basename "$c") in
        ms10_fast_*_t42.toml) blocks "$c" "$W/out/item1_paper/ms10_fast_paper_t42/restart" 6000 4100 4200 4300 4400 4500 4600 ;;
        ks15_p[13]_*_t21.toml) b=$(basename "$c" | cut -c7); blocks "$c" "$W/out/item9/ks15_p${b}_flux_t21/restart" 3600 3300 3600 3900 4200 4500 ;;
        *) fail "ric: $c is not one of the plan's cases" ;;
      esac
    done
    say "ric done $(date '+%F %T')" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
