#!/bin/bash
# Changed runs of docs/plans/investigation-polar-air.md, sections 5 (ii) and 7. Starts nothing without a word:
#   tools/polar_air_runs.sh copies        labelled copies of the two restarts, smoothing time 12 h in the settings record
#   tools/polar_air_runs.sh tau12         smoothing runs, item 9 at 3 and 1 bar (after the T42 pair, on the coordinator's word)
#   tools/polar_air_runs.sh ric CASE...   Ri_c runs; needs BIN (frozen program with the key, NAME.sha256 beside it)
# 4 threads, nice 10, checksum and free disk (10 GB) before every block, return codes in out/polar_air/done.txt.
W=$(cd "$(dirname "$0")/.." && pwd); O=$W/out/polar_air; K=$W/cases/bench/kaspi_showman2015; cd "$W" || exit 1
BIN=${BIN:-$O/toyclim_polar}
say() { echo "$*" | tee -a "$O/done.txt"; }
fail() { say "$* - STOPPED $(date '+%F %T')"; exit 1; }
copy_name() { echo "$O/tau12/TEST_ONLY_tau12h_NOT_A_CASE_RESTART_ks15_p$1_day3000"; }

# blocks CASE RESTART TIMEOUT END...
blocks() {
  local c=$1 r=$2 tl=$3 n d t0 rc e; shift 3; n=$(basename "$c" .toml); mkdir -p "$O/runs/$n"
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
    pair_done
    for b in 3 1; do blocks "$K/ks15_p${b}_tau12_t21.toml" "$(copy_name $b)" 3600 3300 3600 3900 4200 4500; done
    say "tau12 done $(date '+%F %T')" ;;
  ric)
    pair_done; shift; [ $# -gt 0 ] || fail "ric: no case given"
    for c in "$@"; do
      case $(basename "$c") in
        ms10_fast_*_t42.toml) blocks "$c" "$W/out/item1_paper/ms10_fast_paper_t42/restart" 6000 4100 4200 4300 4400 4500 4600 ;;
        ks15_p[13]_*_t21.toml) b=$(basename "$c" | cut -c7); blocks "$c" "$W/out/item9/ks15_p${b}_flux_t21/restart" 3600 3300 3600 3900 4200 4500 ;;
        *) fail "ric: $c is not one of the plan's cases" ;;
      esac
    done
    say "ric done $(date '+%F %T')" ;;
  *) sed -n '2,7p' "$0"; exit 2 ;;
esac
