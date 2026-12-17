# Can a wider set of gray terms remove the Sun's clear-sky bias? Offline; nothing in the repo changes.
import sys,pathlib,json,numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
import sw_hot_proposal as hp, redstar_sw as rs
import fit_sw_star_bands as F
cols=hp.columns(); pb=np.load(ROOT/'out/q39b/hot/per_band.npy')
sel=np.array([c['ts']<=330 for c in cols]); cols=[c for c,s in zip(cols,sel) if s]; pb=pb[:,sel]
ts=np.array([c['ts'] for c in cols]); s0=np.array([c['s0'] for c in cols])[:,None]
E=ts<=300
refs={n:np.einsum('b,bcx->cx',hp.star_shares(t),pb) for n,(t,_) in F.STARS.items()}
shares={n:(hp.star_shares(None) if n=='Sun' else F.model_shares(t)) for n,(_,t) in F.STARS.items()}
def show(tag,W,resp):
    print(tag,'terms used',int((W>1e-6).any(0).sum()))
    for n in F.STARS:
        d=(np.einsum('i,icx->cx',shares[n]@W,resp)-refs[n])*s0
        a=d[:,0]+d[:,1]  # not used further
        print(f'   {n:7} mean 250-300 {d[E].mean(0).round(2)} rms all {np.sqrt((d**2).mean(0)).round(2)} rms 250-300 {np.sqrt((d[E]**2).mean(0)).round(2)}')
def fit(cand,resp,qw=np.ones(3),cw=None):
    W=np.zeros((14,len(cand))); cw=np.ones(len(cols)) if cw is None else cw
    for b in range(14):
        idx=[i for i,c in enumerate(cand) if (c[0]==0)==(b in F.VIS_BANDS)]
        x=hp.fit_weights(resp[idx]*qw*cw[:,None],pb[b]*qw*cw[:,None]); W[b,idx]=x/x.sum()
    return W
vis=[(0,r,k,0.) for r in F.VIS_RAYLEIGH for k in F.VIS_KS]
A=vis+F.NIR_TERMS
import importlib
respA=np.array([F.single(t,cols) for t in A])
T=ROOT/'crates/toyclim-core/src/physics/radiation/star_bands_table.rs'
import re
s=T.read_text(); s=s[s.index('TERMS'):]; nums=[float(x) for x in re.findall(r'-?\d+\.\d+(?:e-?\d+)?|-?\d+e-?\d+',s)]
terms=[tuple(nums[4*i:4*i+4]) for i in range(10)]; Wp=np.array(nums[40:40+140]).reshape(14,10)
respP=np.array([F.single(t,cols) for t in terms]); show('present table',Wp,respP)
show('A full present candidates',fit(A,respA),respA)
D=[0.,.02,.05,.1,.2,.406,1.,3.,10.,40.]
B=vis+[(1,r,k,d) for r in(0.,.02) for k in [0,3e-4,1e-3,3e-3,1e-2,3e-2,.1,.3,1.,3.,10.,30.] for d in D]
respB=np.array([F.single(t,cols) for t in B]); show('B wide dry + strong vapour',fit(B,respB),respB)
V2=[(0,r,k,d) for r in (.01,.03,.06,.1,.2,.3,.6,1.,2.,4.) for k in (0.,3e-5,1e-4,3e-4,1e-3) for d in (0.,.01,.05,.4)]
C=V2+B[len(vis):]; respC=np.concatenate([np.array([F.single(t,cols) for t in V2]),respB[len(vis):]]); show('C also wide visible',fit(C,respC),respC)
(ROOT/'out/sbr').mkdir(parents=True,exist_ok=True); np.savez(ROOT/'out/sbr/resp.npz',B=np.array(B),respB=respB,C=np.array(C),respC=respC,pb=pb,s0=s0,ts=ts)
# which bands carry the Sun's bias with the present table
d=(np.einsum('bi,icx->bcx',Wp,respP)-pb)*s0; sh=shares['Sun']
print('per band Sun-weighted mean bias 250-300 (present table): band cm-1, share, refl/sfc/aloft')
for b in range(14): print(rs.BANDS[b],round(sh[b],3),(sh[b]*d[b][E].mean(0)).round(2))
