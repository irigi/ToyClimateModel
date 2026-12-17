# Trial fit: the 108 moist-adiabat columns + 150 real clear columns of the default run, wide candidates; held-out check elsewhere (allsky.py).
import sys
exec(open(__file__.replace('fit2','allsky_base')).read().split("if __name__")[0])
import sw_hot_proposal as hp, fit_sw_star_bands as F
def band(a):
    c,b=a; f=np.zeros(14); f[b]=1/rs.KURUCZ[b]; return hp.triple(rs.rrtmg_sw({**c,'bndsolvar':f.tolist(),'gases':'earth'}),c)
if __name__=='__main__':
    pick=np.random.default_rng(7).choice([i for i,c in enumerate(C) if c['mu0']>.1],150,replace=False); json.dump(pick.tolist(),open(S/'pick.json','w'))
    rc=[]
    for i in pick:
        c=C[i]; a=min(c['albedo'][1],.5); rc.append({k:c[k] for k in('p_half','t','q','ts','s0','mu0','co2_ppm')}|{'albedo':[a,a]})
    with Pool(8) as p: pr=np.array(p.map(band,[(c,b) for b in range(14) for c in rc],chunksize=10)).reshape(14,len(rc),3)
    z=np.load(S/'resp.npz'); cand=[tuple(x) for x in z['C']]
    Rr=np.array([F.single(t,rc) for t in cand]); R=np.concatenate([z['respC'],Rr],1); pb=np.concatenate([z['pb'],pr],1)
    s0=np.concatenate([z['s0'][:,0],[c['s0'] for c in rc]])[:,None]; G=[np.arange(108),np.arange(108,108+len(rc))]
    sw_=np.ones(len(s0)); sw_[G[1]]=np.sqrt(108/len(rc)); sw_=sw_[:,None]
    sh={n:(hp.star_shares(None) if n=='Sun' else F.model_shares(t)) for n,(_,t) in F.STARS.items()}
    ref={n:np.einsum('b,bcx->cx',hp.star_shares(t),pb) for n,(t,_) in F.STARS.items()}
    def fit(act):
        W_=np.zeros((14,len(cand)))
        for b in range(14):
            ix=[i for i in act if (cand[i][0]==0)==(b in F.VIS_BANDS)]
            x=hp.fit_weights(R[ix]*sw_,pb[b]*sw_); W_[b,ix]=x/x.sum()
        return W_
    def score(W_):
        o=[]
        for n in F.STARS:
            d=(np.einsum('i,icx->cx',sh[n]@W_,R)-ref[n])*s0
            for g in G: o.append(np.concatenate([np.sqrt((d[g]**2).mean(0)),d[g].mean(0)]))
        return np.array(o)
    w0=fit(range(len(cand))); act=[i for i in range(len(cand)) if (w0[:,i]>1e-6).any()]
    def out(act,w_):
        s=score(w_); print(len(act),'terms'); 
        for k,n in enumerate([f'{a} {b}' for a in F.STARS for b in('adiabats','real cols')]): print(f'    {n:18} rms {s[k,:3].round(2)} mean {s[k,3:].round(2)}',flush=True)
    out(act,w0)
    while len(act)>10:
        best=None
        for i in act:
            t=[j for j in act if j!=i]; w_=fit(t); s=score(w_); v=(s[:2]**2).sum()*2+(s[2:]**2).sum()
            if best is None or v<best[0]: best=(v,i,w_)
        act=[j for j in act if j!=best[1] and (best[2][:,j]>1e-6).any()]
        if len(act) in(16,14,12,10):
            out(act,best[2]); x=best[2][:,act]; json.dump({'terms':[list(map(float,cand[i])) for i in act],'w':(x/x.sum(1,keepdims=True)).tolist()},open(S/f't{len(act)}r.json','w'))
