#!/usr/bin/env python3
"""Published star spectra for `[star] spectrum`: BT-Settl 2600 K (THAI) and AD Leo (Shields et al. 2013).

The data are not in git; this tool turns the downloaded files into the format of `crates/toyclim-core/src/io/spectrum.rs`
under reference/spectra/ (git-ignored).

trappist1  BT-Settl CIFIST2011, T_eff 2600 K, [M/H] 0, log g 5.0 (Allard et al. 2012, RSPTA 370, 2765), from the SVO
           Theoretical Data Access Service, fid=137:
           https://svo2.cab.inta-csic.es/theory/newov2/ssap.php?model=bt-settl-cifist&fid=137 -> btsettl_fid137.xml
           The THAI protocol names "2600 K BT-Settl (Fe/H = 0)" and no log g. No licence is stated; not committed.
adleo      quiescent AD Leo, Segura et al. (2005), Astrobiology 5, 706, the file Shields et al. (2013) name (p. 12):
           http://vpl.astro.washington.edu/spectra/stellar/adleo_dat.txt . "Please refer to the above paper when making
           use of any of these data"; no licence is stated; not committed.

bt3000, bt3700  the same BT-Settl grid and service at 3000 K (fid=165) and 3700 K (fid=214), [M/H] 0, log g 5.0, for the
           planets of Kopparapu et al. (2017), who name BT-Settl and no log g (§2).

Usage: python3 -I tools/star_spectra.py trappist1|adleo|bt3000|bt3700 [--in file] [--out file]
"""
import argparse
import pathlib
import re

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / "reference/spectra"
FILES = {"trappist1": ("btsettl_fid137.xml", "trappist1_btsettl_2600.txt"), "adleo": ("adleo_dat.txt", "adleo.txt"),
         "bt3000": ("btsettl_fid165.xml", "btsettl_3000.txt"), "bt3700": ("btsettl_fid214.xml", "btsettl_3700.txt")}
# bin edges written [um]: 5 nm to 4 um, 20 nm to 13 um, 1 um to 100 um
EDGES = np.unique(np.round(np.concatenate([np.arange(0.12, 4.0001, 0.005), np.arange(4.0, 13.0001, 0.02),
                                           np.arange(13.0, 100.001, 1.0)]), 6))


def read_svo(path):
    v = re.findall(r"<TD>([^<]*)</TD><TD>([^<]*)</TD>", path.read_text())
    a = np.array(v, dtype=float)
    return a[:, 0] * 1e-4, a[:, 1]  # Angstrom -> um; per Angstrom: only the shape is used


def read_adleo(path):
    rows = []
    for line in path.read_text().splitlines():
        try:
            f = [float(x) for x in line.split()]
        except ValueError:
            continue
        if len(f) == 5:
            rows.append(f[:2])
    a = np.array(rows)
    return a[:, 0], a[:, 1]


def bin_mean(x, y, edges):
    """Mean of the piecewise linear curve in every bin (its integral is kept exactly)."""
    order = np.argsort(x, kind="stable")
    x, y = x[order], np.nan_to_num(y[order])
    x, i = np.unique(x, return_index=True)
    y = y[i]
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(x))])

    def upto(e):
        k = np.clip(np.searchsorted(x, e) - 1, 0, len(x) - 2)
        ye = y[k] + (y[k + 1] - y[k]) * (e - x[k]) / (x[k + 1] - x[k])
        return cum[k] + 0.5 * (y[k] + ye) * (e - x[k])

    assert x[0] <= edges[0] and x[-1] >= edges[-1], (x[0], x[-1])
    return np.diff(upto(edges)) / np.diff(edges)


def fraction_below(edges, mean, lam):
    w = np.diff(edges) * mean
    c = np.concatenate([[0.0], np.cumsum(w)]) / w.sum()
    return np.interp(lam, edges, c)


def planck_below(lam_um, t):
    x = np.linspace(1e-3, lam_um, 20001)
    f = 1 / (x**5 * np.expm1(np.minimum(14387.77 / (x * t), 700)))
    x2 = np.linspace(1e-3, 1000, 2000001)
    g = 1 / (x2**5 * np.expm1(np.minimum(14387.77 / (x2 * t), 700)))
    return np.trapezoid(f, x) / np.trapezoid(g, x2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("star", choices=FILES)
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out")
    a = ap.parse_args()
    src = pathlib.Path(a.inp) if a.inp else REF / FILES[a.star][0]
    out = pathlib.Path(a.out) if a.out else REF / FILES[a.star][1]
    x, y = (read_adleo if a.star == "adleo" else read_svo)(src)
    m = bin_mean(x, y, EDGES)
    assert (m >= 0).all()
    m = m / (m * np.diff(EDGES)).sum()
    head = f"# {a.star}: written by tools/star_spectra.py from {src.name}; source and terms in the tool. Shape only (sum 1).\n"
    head += "# columns: lower edge [um], upper edge [um], mean spectral irradiance [1/um]\n"
    out.write_text(head + "".join(f"{l:.4f} {h:.4f} {v:.8e}\n" for l, h, v in zip(EDGES[:-1], EDGES[1:], m)))
    t = {"trappist1": 2600, "adleo": 3400, "bt3000": 3000, "bt3700": 3700}[a.star]
    print(f"{out}: {len(x)} points -> {len(m)} bins; share of the light below a wavelength, star / blackbody {t} K:")
    for lam in (0.4, 0.7, 1.0, 1.5, 2.0, 2.5, 4.0):
        print(f"  {lam:4.1f} um  {fraction_below(EDGES, m, lam):.4f}  {planck_below(lam, t):.4f}")


if __name__ == "__main__":
    main()
