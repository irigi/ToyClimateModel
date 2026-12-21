"""Tests of the one height correction (question 197): the Rust code (`toyclim_core::atlas::height`, through
`toyclim lapse`) against the former Python formula (`lapse_rate.model_lapse_python`, kept only for this test).

RULE (written before the first run, 2026-12-21):

1. Identity: Γ of `toyclim lapse` equals `model_lapse_python` to 1e-15 K/m in every cell and month, and the filled
   cells are the same, on a synthetic run (saved ps; psl estimate) and with --real on the gate Earth
   year (`out/q56/gate_view`, saved monthly ps), coupled segment c4 (psl estimate) and the gate run
   `out/q56/t42_gate_x81` (ps snapshots), where present. Float tolerance only: the two differ in the last bits of
   ln and of the order of rounding, never in a rule.
2. Exactness: `lapse_rate.t_at(t, z, z, Γ)` returns t; one kilometre up at 6 K/km is 6 K colder.
3. Stations: the model's surface height `toyclim lapse` gives at each station equals the run's own station series
   `stations/orog.npy` to 1e-3 m (the weights of `stations.rs`), with --real on the gate Earth year.

Usage: .venv/bin/python -I tools/test_height.py [--real] [--runs-root DIR]
Needs target/release/toyclim (cargo build --release). Exits non-zero on a failure. Writes only to a temporary
directory.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # the machine is shared: at most 2 threads
    os.environ[_v] = str(min(2, int(os.environ.get(_v) or 2)))
import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lapse_rate  # noqa: E402
import test_downscale  # noqa: E402
import world_data  # noqa: E402

FAILS = []
ROOT = pathlib.Path(__file__).resolve().parent.parent


def check(what, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {what} {detail}", flush=True)
    if not ok:
        FAILS.append(what)


def identity(run, name, tmp):
    w = world_data.open_run(run)
    g_py, inv_py, note_py = lapse_rate.model_lapse_python(w)
    g_rs, inv_rs, note_rs = lapse_rate.model_lapse(w, keep=tmp / f"lapse_{name}")
    d = float(np.abs(g_py - g_rs).max())
    check(f"1. {name}: Γ Rust = Python to 1e-15 K/m", g_py.shape == g_rs.shape and d <= 1e-15,
          f"max |diff| {d:.1e} K/m, {int((g_py != g_rs).sum())} of {g_py.size} not bit-equal; {note_rs}")
    check(f"1. {name}: the same cells filled, the same p_s source", bool((inv_py == inv_rs).all()) and note_py == note_rs,
          f"{note_py} | {note_rs}")
    return tmp / f"lapse_{name}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--runs-root", default=str(ROOT.parent / "ToyClimateModel/out"))
    a = ap.parse_args()
    check("2. t_at at the model's height is exact", lapse_rate.t_at(271.3, 1234.5, 1234.5, -0.0042) == 271.3)
    check("2. one kilometre up at 6 K/km", abs(lapse_rate.t_at(280.0, 500.0, 1500.0, 0.006) - 274.0) < 1e-12)
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        d, _ = test_downscale.fake_world(tmp / "syn", lapse=np.linspace(-0.003, 0.009, 16)[None, :] * np.ones((8, 1)))
        identity(d, "synthetic, saved ps", tmp)
        (d / "climatology/monthly_ps.npy").unlink()
        identity(d, "synthetic, psl estimate", tmp)
        if a.real:
            root = pathlib.Path(a.runs_root)
            for rel in ("q56/gate_view", "q56/coupled/c4", "q56/t42_gate_x81"):
                run = root / rel
                if not (run / "meta.json").exists():
                    print(f"skip {rel}: not found")
                    continue
                out = identity(run, rel, tmp)
                if (run / "stations/orog.npy").exists():
                    info = json.loads((out / "lapse.json").read_text())
                    names = [s["name"] for s in json.loads((run / "stations/stations.json").read_text())["stations"]]
                    o = np.load(run / "stations/orog.npy")
                    z_run = {n: float(o[-1, j]) for j, n in enumerate(names)}
                    worst = max(abs(s["z_model_m"] - z_run[s["name"]]) for s in info["stations"])
                    check(f"3. {rel}: z_model at the stations = stations/orog.npy to 1e-3 m", worst <= 1e-3,
                          f"{len(info['stations'])} stations, max |diff| {worst:.1e} m")
    print(f"test_height: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
