"""Question 91 figure: 0.3-bar aquaplanet rain without and with the CAPE release (8000 J/kg)."""
import os
import numpy as np, json, glob, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
Q = os.environ.get('Q91', 'out/physfix/q91/')
OUT = 'docs/figures/P7/q91_rain_03bar.png'
ramp = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']
cmap = LinearSegmentedColormap.from_list('blue', ramp); cmap.set_under('#ffffff')
OFF, ON, INK, INK2 = '#f47230', '#257de0', '#191919', '#666666'
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2})
m = json.load(open(Q + 'p03_r8000/meta.json'))
lat = np.degrees(np.arcsin(np.array(m['grid']['mu']))); lon = np.arange(64) * 5.625
def snap(run, step): return np.load(f'{Q}{run}/fields/precip_{step:06d}.npy') * 86400
def series(run):
    fs = sorted(glob.glob(f'{Q}{run}/fields/precip_*.npy'))
    return np.array([int(f[-10:-4]) for f in fs]) / 72, np.array([np.load(f).max() * 86400 for f in fs])
norm = LogNorm(0.1, 500)
fig = plt.figure(figsize=(11, 7.2), dpi=130)
gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 0.9], width_ratios=[1, 1, 0.04], hspace=0.6, wspace=0.12)
panels = [(snap('p03_r0', 432), 'a  Off: day 6.0 (crashes at day 6.04)'),
          (snap('p03_r8000', 432), 'b  Release 8000 J/kg: day 6.0'),
          (snap('p03_r8000', 72 * 200), 'c  Release 8000 J/kg: day 200'),
          (np.load(Q + 'p03_r8000/climatology/mean_precip.npy') * 86400, 'd  Release 8000 J/kg: mean of days 20–200')]
for n, (f, t) in enumerate(panels):
    ax = fig.add_subplot(gs[n // 2, n % 2])
    im = ax.pcolormesh(lon, lat, f, cmap=cmap, norm=norm, shading='nearest')
    ax.set_title(t + f'\nwettest cell {f.max():.0f} mm/day', loc='left', fontsize=9, color=INK)
    ax.set_yticks([-60, -30, 0, 30, 60]); ax.set_xticks([0, 90, 180, 270])
    if n % 2: ax.set_yticklabels([])
    for s in ax.spines.values(): s.set_linewidth(0.5)
cb = fig.colorbar(im, cax=fig.add_subplot(gs[0:2, 2]), extend='both')
cb.set_label('rain [mm/day], log scale', color=INK); cb.outline.set_linewidth(0.5)
ax = fig.add_subplot(gs[2, 0:2])
for run, c, name in (('p03_r0', OFF, 'off (non-finite at day 6.04)'), ('p03_r8000', ON, 'release 8000 J/kg')):
    d, x = series(run)
    ax.plot(d, x, color=c, lw=1.2)
    ax.text(d[-1] + 1.5, x[-1], name, color=INK, va='center', fontsize=8)
ax.set_xlim(0, 225); ax.set_yscale('log'); ax.set_ylim(1, 2000)
ax.set_xlabel('model day'); ax.set_ylabel('wettest cell [mm/day]')
ax.set_title('e  Wettest cell of each 6-hourly snapshot', loc='left', fontsize=9, color=INK)
ax.grid(axis='y', color='#e5e5e5', lw=0.5); ax.set_axisbelow(True)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
fig.suptitle('Question 91: 0.3-bar APE aquaplanet, T21 L26, 20-min step: rain without and with the CAPE release (key off by default)',
             x=0.06, ha='left', fontsize=10, color=INK)
fig.savefig(OUT, bbox_inches='tight', facecolor='white')
print(OUT)
