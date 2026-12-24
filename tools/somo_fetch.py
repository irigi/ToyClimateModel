#!/usr/bin/env python3
"""Monthly means of SoMo.ml v1 layer 2 (soil moisture 10-30 cm; O & Orth 2021) for a few years, read member by
member from the public zip on figshare with HTTP ranges, so the 5.7 GB archive is not stored."""
import io
import os
import sys
import urllib.request
import zipfile

import netCDF4
import numpy as np

URL = "https://ndownloader.figshare.com/files/66912893"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/out/surface-heat/ref/somo"


class Remote(io.RawIOBase):
    def __init__(self, url):
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}), timeout=60)
        self.size, self.url, self.p = int(r.headers["Content-Range"].split("/")[1]), url, 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, o, w=0):
        self.p = o + (0, self.p, self.size)[w]
        return self.p

    def readinto(self, b):
        n = min(len(b), self.size - self.p)
        if n <= 0:
            return 0
        q = urllib.request.Request(self.url, headers={"Range": f"bytes={self.p}-{self.p+n-1}"})
        d = urllib.request.urlopen(q, timeout=120).read()
        b[: len(d)] = d
        self.p += len(d)
        return len(d)


os.makedirs(OUT, exist_ok=True)
z = zipfile.ZipFile(io.BufferedReader(Remote(URL), 1 << 24))
names = [n for n in z.namelist() if n.endswith(".nc")]
print(len(names), names[:3], names[-1])
for y in sys.argv[1:]:
    n = [x for x in names if y in os.path.basename(x)]
    assert len(n) == 1, n
    p = f"{OUT}/{y}.nc"
    with z.open(n[0]) as a, open(p, "wb") as b:
        while c := a.read(1 << 24):
            b.write(c)
    d = netCDF4.Dataset(p)
    v = [k for k in d.variables if d.variables[k].ndim == 3][0]
    x = d[v]
    e = np.linspace(0, x.shape[0], 13).astype(int)
    m = np.stack([np.ma.filled(x[e[i] : e[i + 1]].mean(0), np.nan) for i in range(12)])
    la, lo = [d[k][:].data for k in d.variables if d.variables[k].ndim == 1 and k.lower().startswith("la")][0], [d[k][:].data for k in d.variables if d.variables[k].ndim == 1 and k.lower().startswith("lo")][0]
    np.savez_compressed(f"{OUT}/{y}.npz", m=m.astype("f4"), la=la, lo=lo)
    print(y, v, x.shape, getattr(x, "units", ""), float(np.nanmean(m)), flush=True)
    d.close()
    os.remove(p)
