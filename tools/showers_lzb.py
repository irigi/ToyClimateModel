#!/usr/bin/env python3
"""Tropical sea in saved snapshots of the globe: where does convection's search for the cloud top stop? (docs/plans/showers-design.md, 3)

    tools/showers_lzb.py GLOBE_STEP_DIR RUN...     e.g. .../out/globe-step twin_15 trigger/trigger_off_15

The search of physics/convection.rs is repeated on T, q (single precision, after the step, not the state that enters the
convection), beside a search that goes up to the level with the most cumulated buoyancy, inhibition counted. An estimate:
the parcel is a rewrite in Python, not compared with the model's own.
"""
import json,glob,numpy as np,sys
G=sys.argv[1].rstrip('/')+'/'
A1,T0=611.21,273.16; W=(17.502,32.19); I=(22.587,-0.7); TI=250.16
Rd,cp,Lv,eps=287.04,1004.64,2.5e6,0.6219
def tet(t,c): e=A1*np.exp(c[0]*(t-T0)/(t-c[1])); return e,e*c[0]*(T0-c[1])/(t-c[1])**2
def esat(t):
    ew,dw=tet(t,W); ei,di=tet(np.minimum(t,T0),I); x=np.clip((t-TI)/(T0-TI),0,1); a=x*x; da=np.where((x>0)&(x<1),2*x/(T0-TI),0)
    return a*ew+(1-a)*ei, a*dw+(1-a)*di+da*(ew-ei)
def qs(t,p): e=np.minimum(esat(t)[0],.5*p); return eps*e/(p-(1-eps)*e)
def slope(t,p):
    e,de=esat(t); q=qs(t,p); return Lv/cp*np.where(e>=.5*p,0,q*de/e*(1+(1-eps)*q/eps)),q
def f(t,p): s,q=slope(t,p); return Rd*t/cp*(1+Lv*q/(Rd*t))/(1+s)
def parcel(T,q,p):
    L=len(T); tp=np.empty_like(T); tp[-1]=T[-1]; t=T[-1].copy(); q0=q[-1]; sat=q0>=qs(t,p[-1]); N=8
    for k in range(L-2,-1,-1):
        h=np.log(p[k]/p[k+1])/N; pc=p[k+1].copy()
        for _ in range(N):
            k1=f(t,pc); k2=f(t+.5*h*k1,pc*np.exp(.5*h)); k3=f(t+.5*h*k2,pc*np.exp(.5*h)); k4=f(t+h*k3,pc*np.exp(h))
            moist=t+h*(k1+2*k2+2*k3+k4)/6; dry=t*np.exp(h*Rd/cp); t=np.where(sat,moist,dry); pc=pc*np.exp(h); sat=sat|(q0>=qs(t,pc))
        tp[k]=t
    return tp
m=json.load(open(G+'twin_15/meta.json')); sig=np.array(m['sigma']); sh=np.array(m['config']['sigma_half'] if 'sigma_half' in m['config'] else m['sigma_half'] if 'sigma_half' in m else 0)
def layers():
    def find(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k=='sigma_half': return v
                r=find(v)
                if r is not None: return r
    v=find(m); return np.array(v) if v else None
sh=layers()
if sh is None or len(sh)!=27: sh=np.r_[0,(sig[1:]+sig[:-1])/2,1]
lat=np.degrees(np.arcsin(np.polynomial.legendre.leggauss(64)[0]))
for run in sys.argv[2:]:
    d=G+run+'/fields/'; tot={}
    n=0; acc=np.zeros(12); capes=[]
    for tf in sorted(glob.glob(d+'t_*.npy')):
        s=tf.split('_')[-1]
        T=np.load(tf).astype(float); q=np.load(d+'q_'+s).astype(float); ps=np.load(d+'ps_'+s).astype(float).squeeze(); land=np.load(d+'land_'+s).squeeze() if glob.glob(d+'land_'+s) else np.load(sorted(glob.glob(d+'land*'))[0]).squeeze()
        mk=(np.abs(lat)[:,None]<=20)&(land<=0); T=T[:,mk];q=q[:,mk];ps=ps[mk]
        p=sig[:,None]*ps; dp=np.diff(sh)[:,None]*ps; tp=parcel(T,q,p); b=tp-T; L=len(T); M=T.shape[1]
        dl=np.zeros_like(p); dl[:-1]=np.log(p[1:]/p[:-1]); c=Rd*b*dl
        cape=np.zeros(M); top=np.full(M,L); done=np.zeros(M,bool)
        for k in range(L-2,-1,-1):
            pos=(b[k]>0)&~done; cape+=np.where(pos,c[k],0); top=np.where(pos,k,top); done|=(~(b[k]>0))&(cape>0)
        # upper LZB: highest cumulated buoyancy from the ground, inhibition counted
        cum=np.cumsum(c[::-1],0)[::-1]; cum[-1]=0; hi=cum.argmax(0); best=cum.max(0); topmost=np.where((b[:-1]>0).any(0),(b[:-1]>0).argmax(0),L)
        def P(tt):
            w=(np.arange(L)[:,None]>=tt); return ((q-.7*qs(tp,p))*dp*w).sum(0)/9.81,(cp/Lv*b*dp*w).sum(0)/9.81
        pq,pt=P(top); hh=np.where(best>0,hi,L); pq2,pt2=P(hh); pq3,pt3=P(topmost)
        run1=(cape>0)&(pq>0)&(pt>0); run2=(best>0)&(pq2>0)&(pt2>0); run3=(topmost<L)&(pq3>0)&(pt3>0)
        norain=(cape>0)&(pq<=0); cut=(hh<top)&(best>0)
        acc+=[M,run1.sum(),run2.sum(),run3.sum(),norain.sum(),(norain&(cape<1)).sum(),(norain&cut).sum(),(norain&run2).sum(),(norain&run3).sum(),(run1&~run2).sum(),((cape>0)&(cape<1)).sum(),(cape<=0).sum()]
        capes.append(cape[norain]); R=np.maximum(pq,0)*12; R2=np.maximum(pq2,0)*12; tot.setdefault('x',[]).append([(R*run1).sum(),(R*(run1&~run2)).sum(),(R*(run1&(cape<1))).sum(),(R2*run2).sum(),(R2*(run2&~run1)).sum()]); tot.setdefault('n',[]).append(M)
    a=100*acc/acc[0]; print(run,'points',int(acc[0]),"\n share of points (pct): code runs %.1f | with the upper LZB (most cumulated buoyancy) %.1f | topmost buoyant level %.1f\n code 'no rain' %.1f, of all points; of these CAPE<1 J/kg %.1f; a higher LZB exists %.1f; would rain with it %.1f (topmost: %.1f)\n runs now, not with upper %.1f | 0<CAPE<1 %.1f | CAPE=0 %.1f"%tuple(a[1:]))
    x=np.concatenate(capes); print('  CAPE in no-rain columns, percentiles 5 25 50 75 95:',np.round(np.percentile(x,[5,25,50,75,95]),3))

    r=np.sum(tot['x'],0)/np.sum(tot['n']); print('  rain mm/day (no trigger): code %.2f, of it columns the upper LZB would not run %.2f, of it CAPE<1 %.2f | upper LZB %.2f, of it columns the code leaves out %.2f'%tuple(r))
