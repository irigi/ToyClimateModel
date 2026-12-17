import sys,json,pathlib,numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
import fit_sw_star_bands as F, sw_hot_proposal as hp, redstar_sw as rs
o=ROOT/'out/q56'; real=json.load(open(o/'real_columns.json')); z=np.load(o/'real_per_band.npz')
adi=[c for c in hp.columns() if c['ts']<=330]; pba=np.load(ROOT/'out/q39b/hot/per_band.npy')[:,np.array([c['ts']<=330 for c in hp.columns()])]
cand=F.Q56_VIS+F.Q56_NIR
cols={'a':adi,'f':real['fit'],'h':real['held']}; pb={'a':pba,'f':z['fit'],'h':z['held']}
R={g:np.array([F.single(t,c) for t in cand]) for g,c in cols.items()}
S0={g:np.array([c['s0'] for c in cs])[:,None] for g,cs in cols.items()}; MU={g:np.array([c['mu0'] for c in cs]) for g,cs in cols.items()}
np.savez('out/sbr/q56resp.npz',**{f'R{g}':R[g] for g in R})
sh=F.tsis_shares()
path=json.load(open(o/'q56_fit.json'))['path']; p=[x for x in path if x['n']==14][0]
idx=[cand.index(tuple(t)) for t in p['terms']]; w=np.array(p['w'])
print('14 terms, held-out, Sun-weighted mean error per band (refl,sfc,aloft) and reflected for mu<.4/.4-.7/>.7')
for b in range(14):
    d=sh[b]*(np.einsum('i,icx->cx',w[b],R['h'][idx])-pb['h'][b])*S0['h']; m=MU['h']
    print(rs.BANDS[b],round(sh[b],3),d.mean(0).round(2),[round(d[(m>=x)&(m<y),0].mean(),2) for x,y in((0,.4),(.4,.7),(.7,1.01))])
# one-band best possible fit with ALL candidates using W/m2 weighting
def fitall(wt,act=range(len(cand))):
    fr=np.concatenate([R['a'],R['f']],1); fp=np.concatenate([pb['a'],pb['f']],1); s=np.concatenate([S0['a'],S0['f']])/1000; cw=np.concatenate([np.ones(108),np.full(150,(108/150)**.5)])[:,None]*(s if wt else 1)
    W=np.zeros((14,len(cand)))
    for b in range(14):
        ix=[i for i in act if (cand[i][0]==0)==(b in F.VIS_BANDS)]; x=hp.fit_weights(fr[ix]*cw,fp[b]*cw); W[b,ix]=x/x.sum()
    return W
for wt in(0,1):
    W=fitall(wt); print('all candidates, weighting by flux' if wt else 'all candidates, as Opus')
    for g in cols:
        d=(np.einsum('i,icx->cx',sh@W,R[g])-np.einsum('b,bcx->cx',sh,pb[g]))*S0[g]; print('  ',g,'rms',np.sqrt((d**2).mean(0)).round(2),'mean',d.mean(0).round(2))
