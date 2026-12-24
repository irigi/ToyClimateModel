#!/usr/bin/env python3
"""Quiet-machine timing of radiation every 2nd step (docs/plans/radiation-interval.md, sections 5 and 7.9).

    tools/radiation_timing.py plan                      print the order of the runs
    tools/radiation_timing.py run BINARY CWD OUT        the measurement (about 2.75 hours; needs a quiet machine)
    tools/radiation_timing.py rehearse BINARY CWD OUT   short runs on 1 thread, no rule of quiet: tests the script only
    tools/radiation_timing.py read OUT                  the table

CWD is a folder with `reference` and `cases` in it (the cases name their data from there). OUT must not exist for `run`.
Every try is one line of OUT/tries.jsonl, also those that do not count. Nothing is deleted.
"""
import fcntl
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
T42 = "cases/bench/q56/t42_gate_x81.toml"
T21 = "cases/bench/q56/slab_t21_400.toml"
CO2_TERMS = 3  # terms added by lw_co2_strat (test lw_package_options)
NEW_TERMS = 22  # terms of the planned longwave form (section 5)
OLD_TERMS = 3

# Quiet before a try (question 29): no other process above 30 % of a core, 1-minute load below 1.0, twice, 30 s apart.
LOAD, SINGLE, GAP = 1.0, 0.30, 30.0
# Quiet during a try: what all other processes together use, in cores.
OTHER_MEAN, OTHER_PEAK, WINDOW = 0.30, 1.0, 5.0
WAIT = 3600.0  # longest wait for quiet before one try
TOTAL = 5 * 3600.0
TRIES, EXTRA = 3, 3  # valid tries wanted; further tries allowed for each variant
HZ = os.sysconf("SC_CLK_TCK")

# name: (base case, changes, threads, days)
VARIANTS = {
    "T42 every step": (T42, {}, 8, 20),
    "T42 N=2": (T42, {"every": 2}, 8, 20),
    "T42 night": (T42, {"night": True}, 8, 20),
    "T42 +3 lw terms": (T42, {"terms": True}, 8, 20),
    "T42 no cre_split": (T42, {"split_off": True}, 8, 20),
    "T42 N=2 no cre_split": (T42, {"every": 2, "split_off": True}, 8, 20),
    "T42 N=4 (timing only)": (T42, {"every": 4}, 8, 20),
    "T21 every step": (T21, {}, 8, 20),
    "T21 N=2": (T21, {"every": 2}, 8, 20),
    "T42 every step, 1 thread": (T42, {}, 1, 1),
    "T42 N=2, 1 thread": (T42, {"every": 2}, 1, 1),
}
BLOCKS = [
    ["T42 every step", "T42 N=2"],
    ["T42 every step", "T42 night", "T42 +3 lw terms", "T42 no cre_split", "T42 N=2 no cre_split", "T42 N=4 (timing only)"],
    ["T21 every step", "T21 N=2"],
    ["T42 every step, 1 thread", "T42 N=2, 1 thread"],
]


def order():
    """(block, name): three rounds per block, every second round backwards, so that a drift hits all alike."""
    return [(b, n) for b, names in enumerate(BLOCKS) for r in range(TRIES) for n in (names if r % 2 == 0 else names[::-1])]


def once(text, pattern, new):
    text, n = re.subn(pattern, lambda m: new, text, flags=re.M)
    assert n == 1, (pattern, n)
    return text


def write_cases(out):
    d = out / "cases"
    d.mkdir(parents=True)
    paths = {}
    for i, (name, (base, change, _, _)) in enumerate(VARIANTS.items()):
        t = (ROOT / base).read_text()
        rad = '[radiation]\nscheme = "semigray"\n'
        assert t.count(rad) == 1
        add = ""
        if "every" in change:
            add += f"every = {change['every']}\n"
        if "terms" in change:
            add += "lw_co2_strat = [10.4, 71.3735, 1000.0]\n"
        t = t.replace(rad, rad + add)
        if "night" in change:
            t = once(t, r"^instellation = .*$", "instellation = 0.0\nallow_inconsistent = true")
        if "split_off" in change:
            t = once(t, r"^cre_split = true$", "cre_split = false")
        paths[name] = d / f"{i:02d}.toml"
        paths[name].write_text(t)
    return paths


def busy():
    """Seconds of processor time used by the whole machine since the start (without idle, waiting and guests)."""
    v = [int(x) for x in open("/proc/stat").readline().split()[1:9]]
    return (v[0] + v[1] + v[2] + v[5] + v[6] + v[7]) / HZ


def ticks(pid):
    try:
        s = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        return (int(s[11]) + int(s[12])) / HZ
    except (OSError, IndexError):
        return None


def all_ticks():
    return {p: t for p in os.listdir("/proc") if p.isdigit() and (t := ticks(p)) is not None}


def command(pid):
    try:
        return open(f"/proc/{pid}/cmdline").read().replace("\0", " ")[:120]
    except OSError:
        return "?"


def loudest(a, b, dt):
    me = str(os.getpid())
    use = [((t - a.get(p, 0.0)) / dt, p) for p, t in b.items() if p != me]
    return max(use, default=(0.0, "0"))


def wait_for_quiet(deadline):
    """True when the rule holds twice, 30 s apart, with no loud process between."""
    end = min(time.time() + WAIT, deadline)
    good, told = 0, 0.0
    before, t0 = all_ticks(), time.time()
    while time.time() < end:
        time.sleep(GAP)
        now, t1 = all_ticks(), time.time()
        use, pid = loudest(before, now, t1 - t0)
        load = os.getloadavg()[0]
        before, t0 = now, t1
        good = good + 1 if use <= SINGLE and load < LOAD else 0
        if good == 2:
            return True
        if t1 - told > 300:
            print(f"    waiting: load {load:.2f}, loudest {use:.2f} cores: {command(pid)}", flush=True)
            told = t1
    return False


def read_number(path):
    try:
        return int(open(path).read())
    except (OSError, ValueError):
        return None


def machine():
    cpu = "/sys/devices/system/cpu/cpu0/"
    temp = [read_number(p / "temp") for p in pathlib.Path("/sys/class/thermal").glob("thermal_zone*")
            if (p / "type").read_text().strip() == "x86_pkg_temp"]
    return {"mains": read_number("/sys/class/power_supply/AC/online"), "temp": temp[0] if temp else None,
            "throttled": read_number(cpu + "thermal_throttle/package_throttle_count"),
            "governor": open(cpu + "cpufreq/scaling_governor").read().strip(),
            "preference": open(cpu + "cpufreq/energy_performance_preference").read().strip()}


def parse(text):
    head = re.search(r": (\d+) steps, .*?, ([\d.]+) ms/step \(threads: (\w+)\)", text)
    phases = {m[1].strip(): float(m[2]) for m in re.finditer(r"^  (\S.*?)\s+([\d.]+) ms/step", text, re.M)}
    schemes = {m[1].strip(): float(m[2]) for m in re.finditer(r"^    (\S.*?)\s+([\d.]+)%$", text, re.M)}
    return {"steps": int(head[1]), "ms": float(head[2]), "phases": phases, "schemes": schemes}


def attempt(binary, cwd, case, threads, days, log):
    env = dict(os.environ, RAYON_NUM_THREADS=str(threads), RUST_LOG="warn")
    first = machine()
    with open(log, "w") as f:
        b0, t0 = busy(), time.time()
        p = subprocess.Popen([str(binary), "bench", "--config", str(case), "--length", f"{days}day"],
                             cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
        windows, last = [], (b0, 0.0, t0)
        while os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG) is None:
            time.sleep(0.05)
            if time.time() - last[2] >= WINDOW:
                now = (busy(), ticks(p.pid) or last[1], time.time())
                windows.append((now[0] - last[0] - (now[1] - last[1])) / (now[2] - last[2]))
                last = now
        b1, t1 = busy(), time.time()
        own = ticks(p.pid)  # still there: the process has ended but was not collected yet
        p.wait()
    r = {"rc": p.returncode, "wall": t1 - t0, "other_mean": max(0.0, (b1 - b0 - own) / (t1 - t0)),
         "other_peak": max(windows, default=0.0), "before": first, "after": machine()}
    if p.returncode == 0:
        r.update(parse(pathlib.Path(log).read_text()))
    r["quiet"] = r["other_mean"] <= OTHER_MEAN and r["other_peak"] <= OTHER_PEAK
    r["mains"] = first["mains"] == 1 and r["after"]["mains"] == 1
    r["valid"] = p.returncode == 0 and r["quiet"] and r["mains"]
    return r


def measure(binary, cwd, out, rehearsal):
    binary, cwd, out = (pathlib.Path(x).resolve() for x in (binary, cwd, out))
    assert (cwd / "reference/derived/t42").is_dir() and (cwd / "cases").is_dir(), "CWD lacks reference or cases"
    lock = open("/tmp/toyclim_timing.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    out.mkdir(parents=True)
    cases = write_cases(out)
    sha = subprocess.run(["sha256sum", str(binary)], capture_output=True, text=True, check=True).stdout.split()[0]
    (out / "about.json").write_text(json.dumps({"binary": str(binary), "sha256": sha, "rehearsal": rehearsal,
                                                "started": time.strftime("%F %T"), "machine": machine()}, indent=1))
    deadline = time.time() + TOTAL
    k = 0

    def go(block, name):
        nonlocal k
        _, _, threads, days = VARIANTS[name]
        if rehearsal:
            threads, days = 1, 0.125
        elif not wait_for_quiet(deadline):
            sys.exit(f"no quiet machine for {name}; stopped, what is there can be read")
        r = attempt(binary, cwd, cases[name], threads, days, out / f"try_{k:03d}.log")
        r.update(name=name, block=block, k=k, at=time.strftime("%F %T"))
        if rehearsal:
            r["valid"] = False
        with open(out / "tries.jsonl", "a") as f:
            f.write(json.dumps(r) + "\n")
        print(f"{r['at']} {k:3d} {name:26s} {r.get('ms', float('nan')):8.2f} ms/step  others {r['other_mean']:.2f} "
              f"(peak {r['other_peak']:.2f}) cores  {'counts' if r['valid'] else 'DOES NOT COUNT'}", flush=True)
        k += 1
        if r["rc"] != 0:
            sys.exit(f"{name}: exit code {r['rc']}, see try_{k - 1:03d}.log")
        return r["valid"]

    if rehearsal:
        for name in VARIANTS:
            go(0, name)
        return
    got = {}
    todo = order()
    for b in range(len(BLOCKS)):
        for name in [n for c, n in todo if c == b]:
            got[b, name] = got.get((b, name), 0) + go(b, name)
        for _ in range(EXTRA):  # repeat what did not count, each variant with its block's reference
            missing = [n for n in BLOCKS[b] if got[b, n] < TRIES]
            for name in missing:
                got[b, name] += go(b, name)
    print("all blocks done")


def read(out):
    out = pathlib.Path(out)
    about = json.loads((out / "about.json").read_text())
    print("binary", about["sha256"][:16], "started", about["started"], "REHEARSAL, NO MEASUREMENT" if about["rehearsal"] else "")
    rows = [json.loads(x) for x in (out / "tries.jsonl").read_text().splitlines()]
    use = [r for r in rows if r["valid"] or (about["rehearsal"] and r["rc"] == 0)]
    print(f"{len(rows)} tries, {len(use)} count; other work in those that count: mean at most "
          f"{max((r['other_mean'] for r in use), default=0):.2f}, peak at most {max((r['other_peak'] for r in use), default=0):.2f} cores")
    med, clean = {}, {}
    print(f"\n{'':28s}{'ms per step':>12s}{'range':>18s}{'tries':>6s}{'physics':>9s}{'radiation':>10s}{'temp before':>12s}")
    for b in range(len(BLOCKS)):
        for name in BLOCKS[b]:
            r = [x for x in use if x["name"] == name and (x["block"] == b or about["rehearsal"])]
            if not r:
                print(f"{b} {name:26s} no try that counts")
                continue
            ms = [x["ms"] for x in r]
            med[b, name] = statistics.median(ms)
            clean[b, name] = len(ms) >= TRIES and max(ms) - min(ms) <= 0.05 * med[b, name]
            phys = statistics.median(x["phases"].get("physics", float("nan")) for x in r)
            rad = statistics.median(x["schemes"].get("two_stream_radiation", float("nan")) for x in r)
            hot = statistics.median((x["before"]["temp"] or 0) / 1000 for x in r)
            print(f"{b} {name:26s}{med[b, name]:12.2f}{min(ms):9.2f}-{max(ms):<8.2f}{len(ms):6d}{phys:9.2f}{rad:9.1f}%{hot:12.0f}"
                  f"{'' if clean[b, name] else '  NOT CLEAN'}")

    def ratio(b, a, c, label):
        if (b, a) in med and (b, c) in med:
            flag = "" if clean[b, a] and clean[b, c] else "  (not clean)"
            print(f"  {label:44s} {med[b, a] / med[b, c]:.3f}{flag}")

    print("\nStep time as a share of radiation at every step")
    ratio(0, "T42 N=2", "T42 every step", "N = 2, T42, 8 threads")
    ratio(2, "T21 N=2", "T21 every step", "N = 2, T21, 8 threads")
    ratio(3, "T42 N=2, 1 thread", "T42 every step, 1 thread", "N = 2, T42, 1 thread")
    ratio(1, "T42 N=4 (timing only)", "T42 every step", "N = 4, T42, 8 threads (closed; for the fit)")
    ratio(1, "T42 N=2 no cre_split", "T42 no cre_split", "N = 2 without cre_split")
    need = ["T42 every step", "T42 night", "T42 +3 lw terms", "T42 no cre_split"]
    if (0, "T42 N=2") not in med or any((1, n) not in med for n in need):
        return
    one, two = med[0, "T42 every step"], med[0, "T42 N=2"]
    call = 2 * (one - two)
    rest = one - call
    base = med[1, "T42 every step"]
    term = (med[1, "T42 +3 lw terms"] - base) / CO2_TERMS
    print(f"\nFit step = rest + call / N from N = 1 and 2: call {call:.1f} ms, rest {rest:.1f} ms")
    if (1, "T42 N=4 (timing only)") in med:
        got = med[1, "T42 N=4 (timing only)"] / base
        print(f"  N = 4 by the fit {(rest + call / 4) / one:.3f}, measured {got:.3f} of the step")
    print(f"Shortwave solve (day minus night) {base - med[1, 'T42 night']:.1f} ms; one longwave term {term:.2f} ms; "
          f"cre_split {base - med[1, 'T42 no cre_split']:.1f} ms")
    more = (NEW_TERMS - OLD_TERMS) * term
    n1, n2 = rest + call + more, rest + (call + more) / 2
    print(f"[estimate] with {NEW_TERMS} longwave terms: every step {n1:.0f} ms ({n1 / one:.2f} of today), N = 2 {n2:.0f} ms "
          f"({n2 / one:.2f} of today, {n2 / n1:.2f} of every step)")


def main():
    a = sys.argv[1:]
    if a[:1] == ["plan"]:
        for b, n in order():
            print(b, n)
        print(len(order()), "tries")
    elif a[:1] in (["run"], ["rehearse"]) and len(a) == 4:
        measure(*a[1:], a[0] == "rehearse")
    elif a[:1] == ["read"] and len(a) == 2:
        read(a[1])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
