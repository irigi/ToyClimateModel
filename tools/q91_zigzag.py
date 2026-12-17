"""Step 5: the temperature zigzag aloft. z_k = T_k − (T_{k−1} + T_{k+1})/2 (second difference
in level index, interior levels), from 12-hourly snapshots of T. Where its largest values sit:
level, σ, against the tropopause (lowest level above 500 hPa where the lapse rate falls below
2 K/km, WMO) and the time-mean top of deep convection (conv_top_p / conv_active)."""
import os
import numpy as np, json, glob, sys
Q = os.environ.get('Q91', 'out/physfix/q91/')
R, G = 287.04, 9.80665

def tropopause(t, p):  # t, p: (L,) top..bottom; level index of the tropopause
    z = np.concatenate([[0.0], np.cumsum(R * 0.5 * (t[:-1] + t[1:])[::-1] / G * np.log(p[1:] / p[:-1])[::-1])])[::-1]
    lapse = -(t[:-1] - t[1:]) / (z[:-1] - z[1:]) * 1e3  # K/km between k and k+1 (positive = cooling upward)
    for k in range(len(t) - 2, 0, -1):
        if p[k] < 5e4 and lapse[k - 1] < 2.0:
            return k
    return 0

def run(name, day0=20):
    d = Q + name
    m = json.load(open(d + '/meta.json'))
    sig = np.array(m['sigma']['full'] if isinstance(m['sigma'], dict) else m['sigma'])
    fs = sorted(glob.glob(d + '/fields/t_*.npy'))
    steps = np.array([int(f[-10:-4]) for f in fs]); days = steps * 1200 / 86400
    zmax, rows = [], []
    prof = np.zeros(len(sig))
    nprof = 0
    for f, s, dy in zip(fs, steps, days):
        t = np.load(f)
        z = np.abs(t[1:-1] - 0.5 * (t[:-2] + t[2:]))
        k, j, i = np.unravel_index(np.argmax(z), z.shape)
        k += 1
        ps = np.load(f.replace('/t_', '/ps_'))
        p = sig * ps[j, i]
        kt = tropopause(t[:, j, i], p)
        zmax.append(z.max()); rows.append((dy, z.max(), k, sig[k], j, i, kt))
        if dy >= day0:
            prof[1:-1] += z.mean(axis=(1, 2)); nprof += 1
    zmax = np.array(zmax)
    c = d + '/climatology/'
    top = np.load(c + 'mean_conv_top_p.npy'); act = np.load(c + 'mean_conv_active.npy')
    lat = np.degrees(np.arcsin(np.array(m['grid']['mu'])))
    late = [r for r in rows if r[0] >= day0]
    big = sorted(late, key=lambda r: -r[1])[:10]
    print(f"== {name}: largest zigzag after day {day0}: {max(r[1] for r in late):.1f} K; median of the 12-hourly maxima {np.median([r[1] for r in late]):.1f} K")
    for dy, zm, k, s, j, i, kt in big[:5]:
        ct = top[j, i] / act[j, i] / 100 if act[j, i] > 0 else float('nan')
        print(f"   day {dy:6.1f} {zm:5.1f} K at level {k:2d} (σ {s:.3f}, {s*1e3*0+sig[k]*float(np.load(fs[0].replace('/t_','/ps_'))[j,i])/100:5.0f} hPa) lat {lat[j]:5.1f} lon {i*5.625:5.1f}; "
              f"tropopause level {kt} (σ {sig[kt]:.3f}); mean deep-convection top there {ct:5.0f} hPa, active {act[j,i]:.2f}")
    ks = [r[2] for r in late]
    print('   level of the 12-hourly maximum (count):', dict(sorted({k: ks.count(k) for k in set(ks)}.items())))
    print('   mean |z| by level (K):', ' '.join(f'{k}:{prof[k]/max(nprof,1):.2f}' for k in range(1, len(sig) - 1)))

if __name__ == '__main__':
    for n in sys.argv[1:]:
        run(n)
