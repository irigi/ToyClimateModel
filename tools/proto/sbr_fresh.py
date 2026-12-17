import sys,json,pathlib,numpy as np
from multiprocessing import Pool
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
import fit_sw_star_bands as F, sw_hot_proposal as hp
S='out/sbr/'
if __name__=='__main__':
    for yr,seed in((3,777),(2,778)):
        cs=F.real_columns(yr,150,seed)
        with Pool(6) as p: pb=np.array(p.map(hp.rrtmg_band,[(c,b) for b in range(14) for c in cs],chunksize=8)).reshape(14,150,3)
        s0=np.array([c['s0'] for c in cs])[:,None]; sh=F.tsis_shares(); ref=np.einsum('b,bcx->cx',sh,pb)
        pt,pw=F.present_table()
        for n,t,w in [('present',pt,pw)]+[(f's{k}',*(lambda d:(d['terms'],np.array(d['w'])))(json.load(open(S+f's{k}.json')))) for k in(12,13,14)]:
            d=(np.einsum('i,icx->cx',sh@w,np.array([F.single(tuple(x),cs) for x in t]))-ref)*s0
            print('year',yr,n,'rms',np.sqrt((d**2).mean(0)).round(2),'mean',d.mean(0).round(2),flush=True)
