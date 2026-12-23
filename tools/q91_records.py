"""q91 records: aquaplanet storm measures and Earth per-year differences."""
import numpy as np, json, glob, csv, os, sys
Q = os.environ.get('Q91', 'out/physfix/q91/')

def wlat(n):
    x, w = np.polynomial.legendre.leggauss(n)
    return np.degrees(np.arcsin(x[::-1])), w[::-1]

def gmean(f, w):
    return float((f.mean(1) * w).sum() / w.sum())

def aqua(name, day0=20):
    d = Q + name
    if not os.path.isdir(d):
        return print(f'{name:12} (not run)')
    h = json.load(open(d + '/run_health.json'))
    v = h['vertical_courant_max']
    log = open(d + '.log').read()
    crash = 'Error' in log
    fs = sorted(glob.glob(d + '/fields/precip_*.npy'))
    dt_out = 6 * 3600 if '6h' in open(Q + name + '.toml').read() else 12 * 3600
    days = np.array([int(f[-10:-4]) for f in fs]) * 1200 / 86400
    mx = np.array([np.load(f).max() * 86400 for f in fs])
    late = mx[days >= day0]
    rows = list(csv.DictReader(open(d + '/diagnostics.csv')))
    rel = [float(r['conv_release']) for r in rows if float(r['time_s']) / 86400 >= day0] if 'conv_release' in rows[0] else []
    c = d + '/climatology/'
    clim = ''
    if os.path.exists(c + 'mean_precip.npy') and json.load(open(c + 'sums.json'))['count'] > 0:
        p = np.load(c + 'mean_precip.npy')
        pl = p - np.load(c + 'mean_precip_conv.npy')  # at the ground: precip_ls is what forms
        lat, w = wlat(p.shape[0])
        clim = f"rain {gmean(p,w)*86400:5.2f} mm/d, ls share {gmean(pl,w)/gmean(p,w):.2f}, wettest mean cell {p.max()*86400:5.0f}"
    print(f"{name:12} {'CRASH day %.2f' % days[-1] if crash else 'ok to day %.0f' % days[-1]:16} "
          f"vertC max {v['value'] if v['value'] is not None else float('inf'):.3f} (>0.8: {h['vertical_steps_above_warn']}) | "
          f"cell rain from day {day0}: max {late.max() if len(late) else float('nan'):5.0f}, p99 of 6-hourly max {np.percentile(late,99) if len(late) else float('nan'):5.0f}, "
          f"last 50 d max {mx[days >= days[-1]-50].max():5.0f} mm/d | release {np.mean(rel) if rel else float('nan'):.4f} | {clim}")

def earth_year(r, y):
    c = f'{Q}earth_r{r}_y{y}/climatology/'
    g = lambda k: np.load(c + f'mean_{k}.npy')
    land = np.load(sorted(glob.glob(f'{Q}earth_r{r}_y{y}/fields/land_*.npy'))[0])
    lat, w = wlat(land.shape[0])
    G = lambda f: gmean(f, w)
    trop = (np.abs(lat)[:, None] <= 30) & (land > 0.5)
    W = np.broadcast_to(w[:, None], land.shape)
    pr = g('precip') * 86400
    return dict(rain=G(pr), sw_cre=G(g('asr') - g('asr_cs')), lw_cre=G(g('olr_cs') - g('olr')),
                net_toa=G(g('asr') - g('olr')), rain_trop_land=float((pr * W)[trop].sum() / W[trop].sum()),
                ls_share=1 - G(g('precip_conv')) / G(g('precip')), release=float(np.nan))

def earth():
    keys = ['rain', 'rain_trop_land', 'sw_cre', 'lw_cre', 'net_toa', 'ls_share']
    yrs = {r: [earth_year(r, y) for y in (1, 2, 3) if os.path.exists(f'{Q}earth_r{r}_y{y}/climatology/mean_precip.npy')] for r in (0, 8000)}
    n = min(len(yrs[0]), len(yrs[8000]))
    print(f'Earth T21 gate A, years analysed: {n}')
    for k in keys:
        a = np.array([x[k] for x in yrs[0][:n]]); b = np.array([x[k] for x in yrs[8000][:n]])
        print(f"  {k:15} off {a.mean():8.3f}  on {b.mean():8.3f}  diff {b.mean()-a.mean():+7.3f}  "
              f"year-to-year sd off {a.std(ddof=1) if n>1 else float('nan'):.3f} on {b.std(ddof=1) if n>1 else float('nan'):.3f}  "
              f"per-year diffs {' '.join('%+.3f' % x for x in b-a)}")

if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'earth':
        earth()
    else:
        for n in sys.argv[2:]:
            aqua(n, int(what))
