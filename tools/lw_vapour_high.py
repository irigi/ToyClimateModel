"""By what factor would the vapour strength have to grow, level by level, to give the reference's cooling without CO2? No fit; `fit` columns only."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from lw_fewband import *
z,R=load('out/lwfix/columns/fit.npz','out/lwfix/ref/fit',(0,)); f=make(z); p=f.p/100
r=cooling(R[0],z['ph'],z['g']); mult=np.geomspace(0.25,256,41)
H=[]
for m in mult:
    c=WILLIAMS.copy(); c[:2]*=m; H.append(cooling(f.fluxes(c,0.0),z['ph'],z['g']))
H=np.array(H); acc={}
print("factor on both line strengths that gives the reference's cooling (co2 = 0, Williams' constants)")
for k in np.nonzero((z['pw']>=0.01))[0]:
    for l in np.nonzero((p[k]<150)&(r[k]>0.05))[0]:
        h=H[:,k,l]; i=np.nonzero((h[:-1]-r[k,l])*(h[1:]-r[k,l])<=0)[0]
        w=[a for a,b in ((0,"<2"),(2,"2-5"),(5,"5-10"),(10,"10-20"),(20,"20-50"),(50,"50-150")) if p[k,l]>=a][-1]
        acc.setdefault(w,[]).append(mult[i[0]] if len(i) else np.nan)
for a in sorted(acc): x=np.array(acc[a]); print("from %3d hPa: median %.1f, quartiles %.1f %.1f, n %d, not reachable by any factor %d"%(a,np.nanmedian(x),*np.nanpercentile(x,[25,75]),len(x),np.isnan(x).sum()))
