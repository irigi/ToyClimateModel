"""Usage: ocean_adjust.py RUN1 [RUN2 ...] (successive segments). Annual means, drift of the deep box and its e-folding time (question 32, step 6). Read only."""
import json,sys,pathlib,numpy as np
D=[np.genfromtxt(pathlib.Path(r)/'diagnostics.csv',delimiter=',',names=True) for r in sys.argv[1:]]
m=json.loads((pathlib.Path(sys.argv[1])/'meta.json').read_text()); A=4*np.pi*m['planet']['radius']**2; Y=365.25*86400
cols=('ts','asr','olr','ocean_transport_net')
t=np.concatenate([d['time_s'][1:] for d in D]); print('yr   ts     asr    olr   transp  deepE GJ/m2  uptake_toa')
E=np.concatenate([d['ocean_deep_energy'][1:] for d in D])/A/1e9
v={k:np.concatenate([d[k][1:] for d in D]) for k in cols}
y=np.ceil(t/Y-1e-9).astype(int); ts=[];e=[]
for n in np.unique(y):
    i=y==n; ts.append(v['ts'][i].mean()); e.append(E[i].mean())
    print(n,i.sum(),'%.3f %.2f %.2f %.2f %.4f %.2f'%(ts[-1],v['asr'][i].mean(),v['olr'][i].mean(),v['ocean_transport_net'][i].mean(),e[-1],v['asr'][i].mean()-v['olr'][i].mean()))
e=np.array(e); print('yearly change of deep heat, W/m2:',np.round(np.diff(e)*1e9/Y,2))
du=np.diff(e)*1e9/Y
for lo in (0,3):
    x=np.arange(len(du))[lo:]; p=np.polyfit(x,np.log(du[lo:]),1); tau=-1/p[0]; now=np.exp(np.polyval(p,len(du)-1))
    print('uptake e-fold from year %d: %.1f yr; left to take up %.2f GJ/m2; years from start until uptake 0.3 W/m2: %.0f'%(lo+1,tau,now*tau*Y/1e9,len(du)+tau*np.log(now/.3)))
