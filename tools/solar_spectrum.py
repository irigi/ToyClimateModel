"""The Sun's tabulated spectrum for `[star] spectrum` (owner decision on questions 48-52, ruling 3).

Source: the full-spectrum TSIS-1 Hybrid Solar Reference Spectrum, binned to 1 nm (LISIRD dataset
`tsis1_hsrs_binned_fs`, LASP; 115-200 000 nm), the reference quiet-Sun spectrum of the 2019 solar minimum that
the NOAA Solar Irradiance Climate Data Record version 3 uses as I_ref (C-ATBD CDRP-ATBD-0612 Rev 3, 2024, §3.3.2:
"solar line data normalized to the space-based irradiance observed by the high-accuracy TSIS-1 instrument during
the 2019 solar cycle minimum and extended with theory to wavelengths not directly observed"). Papers: Coddington
et al. (2021), Geophys. Res. Lett. 48, e2020GL091709; Coddington et al. (2023), Earth Space Sci. 10, e2022EA002637
(both CC BY 4.0; neither could be read: AGU/Wiley refuse automated fetching). Data are non-proprietary and free of
use restrictions (NOAA CDR use agreement).

The file written keeps the 1 nm bins of the source up to 4000 nm and merges them above (10 nm bins to 13 000 nm,
1000 nm bins to 200 000 nm), keeping the energy of every merged bin exactly; the model's band edges above 4 µm
(RRTMG 820 and 2600 cm-1, i.e. 12.195 and 3.846 µm) then fall in bins of at most 10 nm.

    .venv/bin/python -I tools/solar_spectrum.py [--csv saved.csv]   (writes cases/data/spectra/sun_tsis1_hsrs.txt)
"""
import argparse
import pathlib
import urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://lasp.colorado.edu/lisird/latis/dap/tsis1_hsrs_binned_fs.csv"
OUT = ROOT / "cases/data/spectra/sun_tsis1_hsrs.txt"
# merged grids above 4000 nm: (start, end, width) [nm]
MERGE = [(4000, 13000, 10), (13000, 200000, 1000)]

HEADER = """\
# The Sun: full-spectrum TSIS-1 Hybrid Solar Reference Spectrum (quiet Sun, 2019 solar minimum), binned.
# Source: LASP LISIRD dataset tsis1_hsrs_binned_fs (1 nm bins, 115-200000 nm), {url}, fetched {date}.
# Coddington et al. (2021) GRL 48, e2020GL091709; Coddington et al. (2023) Earth Space Sci. 10, e2022EA002637;
# the reference spectrum I_ref of the NOAA Solar Irradiance CDR v3 (C-ATBD CDRP-ATBD-0612 Rev 3, sec. 3.3.2).
# Written by tools/solar_spectrum.py: 1 nm bins of the source to 4000 nm, merged above (energy kept per bin).
# Integral {total:.4f} W m-2. Only the shape is used by the model; the instellation comes from [star]/[orbit].
# columns: lower edge [um], upper edge [um], mean spectral irradiance [W m-2 um-1]
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--csv", help="a saved copy of the LISIRD CSV (else fetched)")
    ap.add_argument("--date", default=None, help="fetch date for the header (default today)")
    a = ap.parse_args()
    if a.csv:
        text = pathlib.Path(a.csv).read_text()
    else:
        with urllib.request.urlopen(URL, timeout=300) as r:
            text = r.read().decode()
    d = np.loadtxt(text.splitlines()[1:], delimiter=",")
    centre, irr = d[:, 0], d[:, 1]  # nm, W m-2 nm-1
    assert np.allclose(np.diff(centre), 1.0), "expected contiguous 1 nm bins"
    lo, hi = centre - 0.5, centre + 0.5
    rows = [(l, h, e) for l, h, e in zip(lo, hi, irr) if h <= MERGE[0][0]]
    for start, end, width in MERGE:
        for b0 in range(start, end, width):
            m = (lo >= b0) & (hi <= b0 + width)
            assert m.sum() == width, (b0, m.sum())
            rows.append((b0, b0 + width, irr[m].sum() / width))
    rows = np.array(rows)
    total_src = irr.sum()
    total = (rows[:, 2] * (rows[:, 1] - rows[:, 0])).sum()
    assert abs(total - total_src) < 1e-9 * total_src
    import datetime
    date = a.date or datetime.date.today().isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        f.write(HEADER.format(url=URL, date=date, total=total))
        for l, h, e in rows:
            f.write(f"{l / 1000:.4f} {h / 1000:.4f} {e * 1000:.8e}\n")
    print(f"{OUT}: {len(rows)} bins, {rows[0, 0]:.0f}-{rows[-1, 1]:.0f} nm, integral {total:.4f} W m-2")


if __name__ == "__main__":
    main()
