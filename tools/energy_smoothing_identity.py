"""Row A0 of docs/plans/energy-smoothing-repair.md on saved states: the identity of the flux form on the model grid and on finer grids (diagnosis of the miss of 2026-12-28).   python tools/energy_smoothing_identity.py RUN ..."""
import sys
import numpy as np, energy_smoothing_forms as f, made_energy_restart as mr
def worst(s,T,lnps,nlat,nlon,relief=1):
    if nlat: 
        mu,w=np.polynomial.legendre.leggauss(nlat); s=dict(s,mu=mu,tr=mr.Trans(s['M'],mu,w,nlon))
    t=s['tr']; s=dict(s,lnps=lnps); D=f.factor(s); R=f.reference(s,np.exp(t.syn(lnps)))
    dT=(D-1)*(T-R); ps=np.exp(t.syn(lnps)); ll=np.where(t.l>0,t.l*(t.l+1),1)
    a=t.syn(dT); b=a+f.dot(s,lnps,-dT/ll*(t.l>0))
    r=lambda g:np.abs(t.mean(ps*g)/t.mean(np.abs(ps*g))).max()
    return r(a),r(b)
for run in sys.argv[1:]:
    s=f.load(run); n=(len(s['tr'].w),s['tr'].nlon)
    for name,grid in (('own grid',(0,0)),('1.5 x finer',(n[0]*3//2,n[1]*3//2)),('2 x finer',(2*n[0],2*n[1]))):
        print(run[-22:],name,'saved state: today %.1e, flux form %.1e'%worst(s,s['T'],s['lnps'],*grid),flush=True)
# a state like the Rust test's: random weather in every wave, 1 % in ln p_s
s=f.load(sys.argv[1]); t=s['tr']; rng=np.random.default_rng(1); w=(rng.random(len(t.l))-.5+1j*(rng.random(len(t.l))-.5)*(t.m>0))*4/(4+t.l)*(t.l>0)
n=(len(t.w),t.nlon)
for amp in (1,0.1):
  for name,grid in (('own grid',(0,0)),('1.5 x finer',(n[0]*3//2,n[1]*3//2)),('2 x finer',(2*n[0],2*n[1]))):
    print('rough test-like state x',amp,name,'today %.1e, flux form %.1e'%worst(s,s['T']+4*amp*w,s['lnps']+0.01*amp*w,*grid),flush=True)
