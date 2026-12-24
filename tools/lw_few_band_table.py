"""The table of the few-band longwave for the Rust code, and the comparison of the two (docs/plans/lw-few-band-rust.md).

    .rrtmg/bin/python tools/lw_few_band_table.py make CONSTANTS.json          write few_band_table.json
    .rrtmg/bin/python tools/lw_few_band_table.py check CONSTANTS.json         make it again and compare, byte for byte
    .rrtmg/bin/python tools/lw_few_band_table.py testdata CONSTANTS.json      reference numbers of made-up columns for the unit tests
    .rrtmg/bin/python tools/lw_few_band_table.py compare CONSTANTS.json FIT.npz   Rust (`toyclim radiation`) against the reference (plan, part B)
    .rrtmg/bin/python tools/lw_few_band_table.py p3 CONSTANTS.json            SPEC.md P3 criterion 2 for both forms (plan, part D)

`--ref DIR` names the folder of the reference tools (lw_fewband.py with its strengths file and out/lwfix/hitran beside it); default: this folder.
The reference comes from branch `lw-dry-repair`; the committed table was made from its commit 9ee8a80 (SHA-256 of every input in the table).
Every number comes from the reference's own functions. `compare` takes only a file called fit.npz."""
import argparse, hashlib, json, pathlib, subprocess, sys, tempfile
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAD = ROOT / "crates/toyclim-core/src/physics/radiation"
OUT, DATA, BIN = RAD / "few_band_table.json", RAD / "testdata/few_band_ref.json", ROOT / "target/release/toyclim"
R_GAS = 8.314462618
TRACE_LIMIT = 10  # times the amount the strengths were made for


def fnv(text):
    h = 0xCBF29CE484222325
    for b in text.encode():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return "%016x" % h


def law(x):
    return {k: x[k] for k in ("k", "p_ref", "m", "t_ref", "alpha", "beta")}


def limits(f, r):
    """Where the form is stated to hold (lw-dry-repair.md, sections 2 and 10.16): a rule fires if all its conditions hold."""
    out = []
    def rule(text, *conditions):
        out.append(dict(text=text, all=[dict(zip(("quantity", "is", "value"), c)) for c in conditions]))
    rule("mean surface pressure below 0.3 bar", ("surface_pressure", "below", 0.3e5))
    rule("mean surface pressure above 3 bar", ("surface_pressure", "above", 3e5))
    rule("CO2 above 3200 ppm", ("co2_ppm", "above", 3200.0))
    n = f.D * 1e5 / 9.81 / f.MA * f.NA / 1e4  # dry air of 1 bar on the slant path [molecules cm-2]
    for g, name in (("ch4", "CH4"), ("n2o", "N2O")):
        made = max(x["u"] for x in r if x["gas"] == g) / n * 1e6
        rule(f"{name} above {TRACE_LIMIT} times the {made:.2g} ppm its strengths were made for", (f"{g}_ppm", "above", float("%.3g" % (TRACE_LIMIT * made))))
    rule("a layer with more than 0.1 kg of vapour per kg of air", ("humidity", "above", 0.1))
    rule("a layer colder than 150 K", ("temperature", "below", 150.0))
    rule("a layer warmer than 320 K", ("temperature", "above", 320.0))
    return out


def table(f, path):
    c, strengths = f.constants(path)
    ref = pathlib.Path(f.__file__).parent
    r = json.load(open(ref / strengths))
    co2 = [x for x in r if x["gas"] == "co2" and x["variant"] == ("r8" if x["hi"] <= 850 else "A")]
    wet = {(x["lo"], x["hi"]): x for x in r if x["gas"] == "h2o"}
    grids = [(x["ln_p"], x["t"]) for x in co2 + list(wet.values()) if "table" in x]
    assert all(g == grids[0] for g in grids), "all tables on one grid"
    tables, terms = [], []
    def strength(x):
        if "table" not in x:
            return dict(law=law(x))
        tables.append([[round(v, 9) for v in row] for row in x["table"]])
        return dict(table=len(tables) - 1)
    for b, key in enumerate(f.BANDS):
        mine, w = [x for x in co2 if (x["lo"], x["hi"]) == key], wet.pop(key, None)
        assert not (mine and w)
        if w:
            terms += [dict(interval=b, share=w["share"], h2o=strength(w)), dict(interval=b, share=1 - w["share"])]
        elif mine:
            terms += [dict(interval=b, share=x["share"], co2=strength(x)) for x in mine]
        else:
            terms.append(dict(interval=b, share=1.0))
    assert not wet
    tn, kn = f.n2_table()
    line = f.line_strengths(c)
    sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    names = dict(zip(f.NAMES, c.tolist()))
    assert set((x["variant"]) for x in r if x["gas"] in ("ch4", "n2o")) == {"A"}
    return dict(
        about="Few-band longwave, written by tools/lw_few_band_table.py; do not edit. The first line is the FNV-1a (64 bit) of all bytes after it.",
        sources={pathlib.Path(p).name: sha(p) for p in (path, ref / strengths, pathlib.Path(f.__file__), pathlib.Path(f.HITRAN) / "N2-N2_2021.cia")},
        constants=names,
        ln_p=grids[0][0], t=grids[0][1],
        vapour=dict(t_ref=f.TR, p_ref=f.PR, e_ref=f.E_REF, line_t=names["a_w"], continuum_t=names["sigma"]),
        intervals=[dict(lo=float(lo), hi=float(hi), line=float(line[b]), continuum=names["k_cnt1" if b < 13 else "k_cnt2"], n2=(kn[b].tolist() if kn[b].any() else None)) for b, (lo, hi) in enumerate(f.BANDS)],
        n2_t=tn.tolist(), ozone_interval=f.BANDS.index((980, 1080)),
        terms=terms,
        ch4=[dict(interval=f.BANDS.index((x["lo"], x["hi"])), law=law(x)) for x in r if x["gas"] == "ch4"],
        n2o=[dict(interval=f.BANDS.index((x["lo"], x["hi"])), law=law(x)) for x in r if x["gas"] == "n2o"],
        limits=limits(f, r), tables=tables)


def text(d):
    """JSON with one line per list of numbers; the first line holds the checksum of the rest."""
    lines = []
    for k, v in d.items():
        if k in ("intervals", "terms", "limits", "tables", "ch4", "n2o"):
            lines.append(f"{json.dumps(k)}: [\n" + ",\n".join(json.dumps(x) for x in v) + "]")
        else:
            lines.append(f"{json.dumps(k)}: {json.dumps(v)}")
    body = ",\n".join(lines) + "}\n"
    return '{"fnv1a64": "%s",\n' % fnv(body) + body


def columns(f, z, co2):
    """Input of `toyclim radiation`; the gas constants that give the reference's molar mass and vapour ratio."""
    rd = R_GAS / ((1 - co2) * f.MA + co2 * f.MC)
    g = np.broadcast_to(z["g"], z["ts"].shape)
    return [dict(p_half=z["ph"][n].tolist(), t=z["t"][n].tolist(), q=z["q"][n].tolist(), ts=float(z["ts"][n]), albedo=[0.1, 0.1], s0=0.0, mu0=0.5, t_eff=5772.0,
                 co2_ppm=co2 * 1e6, gravity=float(g[n]), gas_constant=rd, vapour_gas_constant=rd / 0.622) for n in range(len(z["ts"]))]


def run(cols, knobs):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "k.toml").write_text(knobs)
        (d / "c.json").write_text(json.dumps(cols))
        r = subprocess.run([str(BIN), "radiation", "--knobs", str(d / "k.toml"), "--columns", str(d / "c.json")], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
    return np.array([[x["lw_up"], x["lw_down"]] for x in json.loads(r.stdout)])


def knobs(f, ch4=0.0, n2o=0.0, o3=False):
    s = 'lw_form = "few_band"\nch4_ppm = %r\nn2o_ppm = %r\n' % (ch4 * 1e6, n2o * 1e6)
    a, core, wing, p0, width = f.OZONE
    return s + ("lw_ozone_band = [%r, %r, %r]\nlw_ozone_p = %r\nlw_ozone_width = %r\n" % (a, core, wing, p0, width) if o3 else "")


TRACES = dict(ch4=1.9e-6, n2o=0.33e-6)
CASES = [(x * 1e-6, {}) for x in (0, 100, 400, 1600, 10000)] + [(4e-4, TRACES), (4e-4, dict(o3=True)), (4e-4, dict(TRACES, o3=True))]


def compare(f, path, fit):
    assert pathlib.Path(fit).name == "fit.npz", "only the practice columns"
    z = dict(np.load(fit))
    c, strengths = f.constants(path)
    F, bad = f.make(z, strengths), False
    print("%d columns; largest differences Rust - reference: flux [W m-2] up / down, heating [K/day]; in brackets the flux with the model's own gas constants" % len(z["ts"]))
    for co2, k in CASES:
        want, cols = F.fluxes(c, co2, **k), columns(f, z, co2)
        d = run(cols, knobs(f, **k)) - want
        own = run([{a: b for a, b in x.items() if a not in ("gas_constant", "vapour_gas_constant")} for x in cols], knobs(f, **k)) - want
        heat = abs(f.cooling(d, z["ph"], z["g"])).max()
        ok = np.isfinite(d).all() and abs(d).max() <= 0.005 and heat <= 0.01
        bad |= not ok
        n, w, l = np.unravel_index(abs(d).argmax(), d.shape)
        print("  CO2 %5.0f ppm %-28s %.1e / %.1e, %.1e (%.1e)  worst: column %d, level %d  %s" % (co2 * 1e6, " ".join(k), abs(d[:, 0]).max(), abs(d[:, 1]).max(), heat, abs(own).max(), n, l, "ok" if ok else "MISS"))
    print("limits 0.005 W m-2 and 0.01 K/day:", "MISSED" if bad else "all met")
    sys.exit(bad)


def p3(f):
    """OLR and flux to the ground against RRTMG on the columns of docs/radiation/calibration.json (RRTMG has CH4 and N2O)."""
    rows, half = json.load(open(ROOT / "docs/radiation/calibration.json"))["lw_rows"], f.cal.l26_half()
    cols = [f.cal.column(*f.cal.moist_adiabat(r["ts"], r["ps"], r["rh"], half), r["ts"], r["co2"]) for r in rows]
    ps, q = np.array([r["ps"] for r in rows]), np.array([max(c["q"]) for c in cols])
    rms = lambda x: np.sqrt(np.mean(np.square(x)))
    print("rms (mean) in W m-2 against RRTMG; the criterion is 8 at 0.3-1 bar")
    for name, k in (("semigray", ""), ("few_band, CH4 1.9, N2O 0.33 ppm", knobs(f, **TRACES)), ("few_band alone", knobs(f))):
        r = run(cols, k)
        e = dict(OLR=r[:, 0, 0] - [x["olr_ref"] for x in rows], down=r[:, 1, -1] - [x["lw_down_sfc_ref"] for x in rows])
        for label, m in (("0.3-1 bar", ps <= 1e5), ("  q <= 0.1", (ps <= 1e5) & (q <= 0.1)), ("2 and 3 bar", ps > 1e5)):
            print("  %-34s %-12s %d columns: " % (name, label, m.sum()) + ", ".join("%s %.2f (%+.2f)" % (n, rms(x[m]), x[m].mean()) for n, x in e.items()))


def made_up(f):
    """Five columns from 0.3 to 3 bar, dry to moist (the reference's own test columns)."""
    half = f.cal.l26_half()
    ph = np.stack([half * ps for ps in (0.3e5, 1e5, 3e5, 1e5, 1e5)])
    p, ts = 0.5 * (ph[:, 1:] + ph[:, :-1]), np.array([240.0, 288.0, 300.0, 305.0, 230.0])
    t = np.maximum(ts[:, None] * (p / ph[:, -1:]) ** 0.2, 190.0)
    q = np.array([0.3, 0.7, 0.5, 0.9, 0.0])[:, None] * f.cal.qsat(t, p)
    q[p < 100e2] = np.minimum(q[p < 100e2], 3e-6)
    return dict(ph=ph, t=t, q=q, ts=ts, g=np.array([9.81, 9.81, 9.81, 5.0, 20.0]))


def vapour_table(b, lp, tt):
    """Made-up ln strengths of a vapour class [cm2 molecule-1]; the same formula stands in few_band_tests.rs."""
    lp, tt = np.array(lp)[:, None], np.array(tt)[None]
    return np.log(1e-21 * (b + 1)) + 0.5 * np.sin(lp) + 0.01 * (tt - 260) + 2e-5 * (tt - 260) ** 2


def testdata(f, path):
    z = made_up(f)
    c, strengths = f.constants(path)
    F = f.make(z, strengths)
    r = json.load(open(pathlib.Path(f.__file__).parent / strengths))
    g = next(x for x in r if "table" in x)
    with tempfile.TemporaryDirectory() as d:
        wet = [dict(gas="h2o", lo=lo, hi=hi, variant="top", share=0.05, ln_p=g["ln_p"], t=g["t"], table=vapour_table(b, g["ln_p"], g["t"]).tolist()) for b, (lo, hi) in enumerate(f.BANDS) if (lo, hi) in f.WET]
        p = pathlib.Path(d) / "wet.json"
        p.write_text(json.dumps([x for x in r if x["gas"] != "h2o"] + wet))
        W = f.make(z, str(p))
    out = lambda x: [[["%.10g" % v for v in w] for w in n] for n in x]
    num = lambda x: json.loads(json.dumps(out(x)).replace('"', ""))
    cases = [dict(co2_ppm=co2 * 1e6, ch4_ppm=k.get("ch4", 0) * 1e6, n2o_ppm=k.get("n2o", 0) * 1e6, ozone=bool(k.get("o3")), vapour_classes=w, fluxes=num(G.fluxes(c, co2, **k)))
             for G, w in ((F, False), (W, True)) for co2, k in (CASES if not w else [CASES[2], CASES[-1]])]
    tau = [dict(vapour_classes=w, tau=num(G.tau(c, 4e-4, **TRACES)[0][[1, 4]] / f.D)) for G, w in ((F, False), (W, True))]
    DATA.write_text(json.dumps(dict(about="Reference numbers of made-up columns by tools/lw_few_band_table.py testdata; tau: vertical, columns 1 and 4, 400 ppm with CH4 and N2O",
                                    ozone=list(f.OZONE), molar_mass_air=f.MA, columns=columns(f, z, 4e-4), cases=cases, tau=tau)) + "\n")
    print("wrote", DATA, DATA.stat().st_size, "bytes")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--ref", default=str(pathlib.Path(__file__).resolve().parent))
    a.add_argument("what", choices=["make", "check", "testdata", "compare", "p3"])
    a.add_argument("constants")
    a.add_argument("fit", nargs="?")
    a = a.parse_args()
    sys.path.insert(0, a.ref)
    try:
        import lw_fewband as F
    except ModuleNotFoundError as e:
        sys.exit(f"{e}: the reference tools of branch lw-dry-repair (commit 9ee8a80) are needed; name their folder with --ref")
    if a.what in ("make", "check"):
        s = text(table(F, a.constants))
        if a.what == "make":
            OUT.write_text(s)
            print("wrote", OUT, len(s), "bytes,", len(json.loads(s)["terms"]), "terms")
        else:
            same = OUT.read_text() == s
            print("the file is", "what the inputs give" if same else "DIFFERENT from what the inputs give")
            sys.exit(not same)
    elif a.what == "testdata":
        testdata(F, a.constants)
    elif a.what == "p3":
        p3(F)
    else:
        compare(F, a.constants, a.fit)
