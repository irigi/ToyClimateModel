"""Usage: ocean_steady_show.py DIR ... Gyre transports of examples/ocean_steady.rs output or of a climatology
(grid and coasts of out/q32/wind/s1; question 32, step 6). Read only."""
import json,sys,pathlib,numpy as np
sys.path.insert(0,'tools'); import ocean_score as o
np.set_printoptions(linewidth=250,precision=2,suppress=True)
r=pathlib.Path('out/q32/wind/s1'); m=json.loads((r/'meta.json').read_text()); lat=np.array(m['grid']['lat']); n=len(lat); L=np.degrees(lat); lon=np.degrees(np.array(m['grid']['lon']))
land=np.load(sorted(r.glob('fields/land_*.npy'))[0]).reshape(n,-1); sea=land<=.5
wd=m['config']['surface']['wind_ocean']['layer_depth']*m['planet']['radius']*np.cos(lat)*2*np.pi/len(lon)
B=[(k,w,15,45,s) for k,(w,s) in o.WINDOWS.items()]+[('NAtl subpolar',(295,360),48,65,-1),('NPac subpolar',(140,235),48,65,-1)]
for d in sys.argv[1:]:
    v=np.load(d+('/mean_vo_layer.npy' if 'climatology' in d else '/vo_layer.npy')).reshape(n,-1)
    print(d)
    for k,w,a,b,s in B:
        g=o.gyre(np.where((L*(1 if 'sub' in k else s)>=a)&(L*(1 if 'sub' in k else s)<=b))[0],v,wd,sea,lon,w,s); print('  %-15s right %.2f  wrong %.2f Sv'%(k,g['Sv'],g['opposite_Sv']))
    for j in range(n):
        if 45<L[j]<60:
            q=o.basin_run(sea[j],lon,(140,235)); print('  NPac %.1f  northward Sv from the east:'%L[j],-np.cumsum((v[j,q]*wd[j])[::-1])[::-1]*-1e-6,'cells W-E %.0f-%.0f'%(lon[q[0]],lon[q[-1]]))
