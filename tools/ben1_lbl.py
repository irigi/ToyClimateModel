"""THAI Ben 1: our longwave against the line-by-line reference (tools/lbl_dry.py) and RRTMG.

    .rrtmg/bin/python tools/ben1_lbl.py PART ... (see the parts below)

    columns  OURS.npz TAB CIA            six columns, isothermal columns 180-300 K, shifted night/day columns, RRTMG check
    planet   OURS.npz TAB CIA OUT.npz [stride] [i/n]   every stride-th cell of our last state; fluxes with and without N2-N2,
                                         and with all temperatures shifted by -10 K
    thai     THAI_DIR TAB CIA OUT.npz MODEL   sampled time-mean columns of a published model against its own saved fluxes

RRTMG's tables near the ground reach down to 264 K at 1054 hPa, 249 K at 706 hPa, 220 K at 388 hPa and 186 K at 117 hPa
(reference temperature -30 K, rrtmg_lw_setcoef.f90, tref and jt); below that it extrapolates. `valid` is the mass
fraction of the column inside the tables."""
import pathlib, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ben1_columns import CP, G, heating, ours_lw, thai_columns, weights
from lbl_dry import SB, Lbl

TREF = np.array([(1053.63, 294.2), (862.642, 288.0), (706.272, 278.9), (578.246, 269.2), (473.428, 259.8), (387.61, 250.2), (317.348, 240.8), (259.823, 231.8),
                 (212.725, 223.1), (174.164, 215.8), (95.584, 215.7), (52.457, 220.2), (23.571, 226.6), (10.591, 237.0), (4.759, 250.8), (2.138, 266.1), (0.961, 275.7)])


def valid(ph, t):
    p = 0.5 * (ph[1:] + ph[:-1]) / 100
    tr = np.interp(np.log(p), np.log(TREF[::-1, 0]), TREF[::-1, 1])
    return float((np.diff(ph) * (np.abs(t - tr) <= 30)).sum() / ph[-1])


def rrtmg_lw(ph, t, ts):
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere, SlabOcean
    from climlab.domain.field import Field
    ph = ph.copy()
    ph[0] = 0.0
    atm = Atmosphere(axes=Axis(axis_type="lev", bounds=ph / 100.0))
    sfc = SlabOcean(axes={"depth": Axis(axis_type="depth", bounds=[0, 1.0])})
    st = {"Tatm": Field(t.copy(), domain=atm), "Ts": Field([ts], domain=sfc)}
    r = climlab.radiation.RRTMG(state=st, specific_humidity=0 * t, albedo=0.3, insolation=1e-9, coszen=0.5)
    for k in r.absorber_vmr:
        r.absorber_vmr[k] = 0.0 * r.absorber_vmr[k]
    r.absorber_vmr["CO2"] = 4e-4
    r.absorber_vmr["O2"] = 0.0
    r.compute_diagnostics()
    d = r.diagnostics
    return float(np.ravel(d["OLRclr"])[0]), float(np.ravel(d["LW_flux_down_clr"])[-1])


def show(name, ph, t, ts, L, rr=True):
    o, d, net = [x[0] for x in ours_lw([ph], [t], [ts])]
    u0, d0 = L.fluxes(ph, t, ts, n2n2=False)
    u1, d1 = L.fluxes(ph, t, ts)
    r = rrtmg_lw(ph, t, ts) if rr else (np.nan, np.nan)
    print("%-26s Ts%6.1f | OLR ours %6.1f lbl %6.1f +N2N2 %6.1f rrtmg %6.1f | down ours %6.1f lbl %6.1f +N2N2 %6.1f rrtmg %6.1f | valid %.2f" % (name, ts, o, u0[0], u1[0], r[0], d, d0[-1], d1[-1], r[1], valid(ph, t)), flush=True)
    return net, u0 - d0, u1 - d1


def on_levels(half, ph, t):
    """Layer temperatures of another grid, interpolated in ln p onto our sigma levels."""
    ps = ph[-1]
    p = 0.5 * (half[1:] + half[:-1]) * ps
    q = np.maximum(0.5 * (ph[1:] + ph[:-1]), 1e-3)
    return half * ps, np.interp(np.log(p), np.log(q), t)


if __name__ == "__main__":
    part, a = sys.argv[1], sys.argv[2:]
    if part == "columns":
        z = np.load(a[0])
        L = Lbl(a[1], a[2])
        for i, n in enumerate(z["names"]):
            net = show(str(n), z["ph"][i], z["t"][i], float(z["ts"][i]), L)
            if len(a) > 3:
                continue
            h = [heating(z["ph"][i], x) for x in net]
            p = 0.5 * (z["ph"][i][1:] + z["ph"][i][:-1]) / 100
            print("   hPa      " + " ".join("%6.0f" % x for x in p[::2]))
            for m, x in zip(("ours", "lbl", "lbl+N2N2"), h):
                print("   %-9s" % m + " ".join("%6.2f" % y for y in x[::2]) + "  K/day")
        if len(a) > 3:
            sys.exit()
        print()
        half = z["ph"][0] / z["ph"][0][-1]
        for T in range(180, 301, 20):
            show("isothermal %d" % T, half * 1e5, np.full(half.size - 1, float(T)), float(T), L)
        for i in (0, 1):
            for dT in ((-60, -40, -20, 20) if i == 0 else (-15, 20, 40, 60, 80)):
                show(str(z["names"][i]) + " %+d K" % dT, z["ph"][i], z["t"][i] + dT, float(z["ts"][i]) + dT, L)
        p = 0.5 * (half[1:] + half[:-1])
        for T in (270, 290, 305):
            show("adiabat %d K, 215 K top" % T, half * 1e5, np.maximum(T * p ** (296.7 / CP), 215.0), float(T), L)
    elif part == "planet":
        z = np.load(a[0])
        L = Lbl(a[1], a[2])
        st = int(a[4]) if len(a) > 4 else 8
        i, n = map(int, a[5].split("/")) if len(a) > 5 else (0, 1)
        nlat, nlon = 32, 64
        ix = np.arange(nlat * nlon).reshape(nlat, nlon)[:, :: st]
        ix = np.concatenate([np.arange(nlat * nlon).reshape(nlat, nlon)[j, (j * 3) % st :: st] for j in range(nlat)])[i::n]
        out = []
        for c in ix:
            ph, t, ts = z["all_ph"][c], z["all_t"][c], float(z["all_ts"][c])
            o, d, net = [x[0] for x in ours_lw([ph], [t], [ts])]
            r = [net]
            for kw in (dict(n2n2=False), dict()):
                u, dn = L.fluxes(ph, t, ts, **kw)
                r += [u, dn]
            u, dn = L.fluxes(ph, t - 10, ts - 10)
            r += [u, dn]
            out.append(np.concatenate([[c, ts, o, d]] + r))
            if len(out) % 20 == 0:
                print(len(out), "of", len(ix), flush=True)
        np.save(a[3], np.array(out))
    elif part == "thai":
        L = Lbl(a[1], a[2])
        la, lo, su, f, ph, t = thai_columns(a[0], a[4])
        w, day = weights(la, lo, su)
        sj, si = max(1, len(la) // 12), max(1, len(lo) // 12)
        out = []
        for j in range(sj // 2, len(la), sj):
            for i in range((j // sj) % si, len(lo), si):
                h, tt = on_levels(L.half, ph[:, j, i], t[:, j, i])
                ts = float(f["ts"][j, i])
                o, d, _ = [x[0] for x in ours_lw([h], [tt], [ts])]
                u0, d0 = L.fluxes(h, tt, ts, n2n2=False)
                u1, d1 = L.fluxes(h, tt, ts)
                out.append([w[j, i], day[j, i], f["olr"][j, i], f["lwd"][j, i], o, d, u0[0], d0[-1], u1[0], d1[-1]])
        x = np.array(out)
        np.save(a[3], x)
        W = np.stack([x[:, 0], x[:, 0] * x[:, 1], x[:, 0] * (1 - x[:, 1])])
        W /= W.sum(1, keepdims=True)
        for n, (c, r) in dict(OLR=(2, (4, 6, 8)), down=(3, (5, 7, 9))).items():
            print(a[4], n, "own [globe day night]", np.round(W @ x[:, c], 1), "minus own: ours", np.round(W @ (x[:, r[0]] - x[:, c]), 1), "lbl", np.round(W @ (x[:, r[1]] - x[:, c]), 1), "lbl+N2N2", np.round(W @ (x[:, r[2]] - x[:, c]), 1), flush=True)
