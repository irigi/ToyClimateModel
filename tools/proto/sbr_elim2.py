import sys,json,pathlib,numpy as np,time
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
import fit_sw_star_bands as F, sw_hot_proposal as hp
S='out/sbr/'
o=ROOT/'out/q56'; real=json.load(open(o/'real_columns.json')); z=np.load(o/'real_per_band.npz'); q=np.load(S+'q56resp.npz')
adi=[c for c in hp.columns() if c['ts']<=330]; pba=np.load(ROOT/'out/q39b/hot/per_band.npy')[:,np.array([c['ts']<=330 for c in hp.columns()])]
cand=F.Q56_VIS+F.Q56_NIR; N=len(cand); ts=np.array([c['ts'] for c in adi])
cols={'a':adi,'f':real['fit'],'h':real['held']}; pb={'a':pba,'f':z['fit'],'h':z['held']}; R={g:q['R'+g] for g in cols}
S0={g:np.array([c['s0'] for c in cs])[:,None] for g,cs in cols.items()}
sh={s:F.q56_model_shares(v) for s,v in F.Q56_STARS.items()}; rs_={s:F.q56_shares(v) for s,v in F.Q56_STARS.items()}
pt,pw=F.present_table(); PR=np.array([F.single(t,adi) for t in pt])
def red(W,resp):
    out=[]
    for s in list(sh)[1:]:
        d=(np.einsum('i,icx->cx',sh[s]@W,resp)-np.einsum('b,bcx->cx',rs_[s],pb['a']))*S0['a']
        for m in((ts<=300),(ts>=310)): out.append(np.sqrt((d[m]**2).mean(0)))
    return np.array(out)
LIM=red(pw,PR)
def sun(W,g,ix):
    d=(np.einsum('i,icx->cx',sh['Sun (TSIS-1)']@W,R[g][ix])-np.einsum('b,bcx->cx',rs_['Sun (TSIS-1)'],pb[g]))*S0[g]; return np.sqrt((d**2).mean(0)),d.mean(0)
fr=np.concatenate([R['a'],R['f']],1); fp=np.concatenate([pb['a'],pb['f']],1); s=np.concatenate([S0['a'],S0['f']])/1000
cw=np.concatenate([np.ones(108),np.full(150,(108/150)**.5)])[:,None]*s
kind=np.array([c[0] for c in cand])
def fit(act):
    act=np.array(act); W=np.zeros((14,len(act)))
    for b in range(14):
        j=np.where((kind[act]==0)==(b in F.VIS_BANDS))[0]
        if len(j)==0: return None
        x=hp.fit_weights(fr[act[j]]*cw,fp[b]*cw); W[b,j]=x/x.sum()
    return W
def ratio(act,W,gs=('a','f')):
    r=[]
    for g in gs:
        a,b=sun(W,g,act); r+=list(a/2.5)+list(np.abs(b)/1.5)
    return max(max(r),(red(W,R['a'][act])/LIM).max())
def soft(act,W):
    r=[]
    for g in 'af':
        a,b=sun(W,g,act); r+=list(a/2.5)+list(np.abs(b)/1.5)
    r+=list((red(W,R['a'][act])/LIM).ravel()); return (np.array(r)**8).sum()**(1/8)
def show(act,W,tag):
    print(tag,len(act),'fit ratio %.3f rule(a+held) %.3f'%(ratio(act,W),ratio(act,W,('a','h'))))
    for g in 'afh': a,b=sun(W,g,act); print('   Sun',g,'rms',a.round(2),'mean',b.round(2))
    print('   red max ratio',(red(W,R['a'][act])/LIM).max().round(3),flush=True)
W=fit(range(N)); act=[i for i in range(N) if (W[:,i]>1e-6).any()]
while len(act)>11:
    best=min(((soft(t,w),t,w) for t in ([j for j in act if j!=i] for i in act) if (w:=fit(t)) is not None),key=lambda x:x[0])
    act=[j for n,j in enumerate(best[1]) if (best[2][:,n]>1e-6).any()]; W=fit(act)
    if len(act)<=16: show(act,W,'elimination')
    if len(act) in(12,13,14):
        a2=list(act); v=soft(a2,W); t0=time.time(); imp=True
        while imp and time.time()-t0<100:
            imp=False
            for n in range(len(a2)):
                bj=None
                for j in range(N):
                    if j in a2 or kind[j]!=kind[a2[n]]: continue
                    t=a2[:n]+[j]+a2[n+1:]; w=fit(t); x=soft(t,w)
                    if x<v-1e-4: v=x; bj=j
                if bj is not None: a2[n]=bj; imp=True
                if time.time()-t0>100: break
        w2=fit(a2); show(a2,w2,'  + swaps'); json.dump({'terms':[list(map(float,cand[i])) for i in a2],'w':w2.tolist()},open(S+f's{len(a2)}.json','w'))
