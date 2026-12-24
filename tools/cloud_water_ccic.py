#!/usr/bin/env python3
"""Mean total ice water path of the Chalmers Cloud Ice Climatology (CCIC, GridSat record; Amell et al. 2024, doi
10.5194/amt-17-4337-2024) from its open bucket, one 3-hour map every 147 h in 2007-2008 (120 maps, about 25 min, no
account). Writes sum and count on 0.5 x 1 degree, south to north, from 0 E, kg m-2; read by tools/cloud_water_obs.py.
The byte code of `tiwp` (log_bins: 0 = 0, 1-253 = bin centres of 254 log-spaced edges 1e-3 to 100, 254 = top, 255 =
missing) follows the MIT-licensed ccic package (ccic/codecs.py).

    .venv/bin/python -I tools/cloud_water_ccic.py out/cwlimit/ccic_gridsat_2007_2008.npz
"""
import sys,json,urllib.request,datetime as dt,numpy as np,time,warnings
from concurrent.futures import ThreadPoolExecutor as T
from numcodecs import Blosc
warnings.filterwarnings("ignore")
B="https://chalmerscloudiceclimatology.s3.us-west-2.amazonaws.com/record/gridsat/"
out=sys.argv[1]
b=np.logspace(-3,2,254).astype(np.float32); LUT=np.r_[0,0.5*(b[:-1]+b[1:]),b[-1],np.nan].astype(np.float32)
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except Exception as e: err=e; time.sleep(2)
    return None
def one(t):
    u=f"{B}{t:%Y}/ccic_gridsat_{t:%Y%m%d%H}00.zarr/tiwp/"
    a=np.full((2000,5144),np.nan,np.float32)
    for i in range(8):
        for j in range(8):
            r=get(u+f"0.{i}.{j}")
            if r is None: return t,None
            c=np.frombuffer(Blosc().decode(r),np.uint8).reshape(250,643)
            a[i*250:(i+1)*250,j*643:(j+1)*643]=LUT[c]
    return t,a[:,:5143]
ts=[];t=dt.datetime(2007,1,1)
while t<dt.datetime(2009,1,1): ts.append(t);t+=dt.timedelta(hours=147)
S=np.zeros((280,360));N=np.zeros((280,360));lost=0
lat=np.linspace(70,-70,2000);lon=np.linspace(-180,180,5143)
la=np.frombuffer(Blosc().decode(get(B+"2008/ccic_gridsat_200801010000.zarr/latitude/0")),"<f4");lo=np.frombuffer(Blosc().decode(get(B+"2008/ccic_gridsat_200801010000.zarr/longitude/0")),"<f4")
print(la[0],la[-1],lo[0],lo[-1],len(ts),flush=True)
iy=np.clip(((la+70)*2).astype(int),0,279);ix=(np.floor(lo%360)).astype(int)%360
idx=(iy[:,None]*360+ix[None,:]).ravel()
with T(8) as p:
    for t,a in p.map(one,ts):
        if a is None: lost+=1;print("lost",t,flush=True);continue
        a=a.ravel();ok=np.isfinite(a)
        S+=np.bincount(idx[ok],a[ok],280*360).reshape(280,360);N+=np.bincount(idx[ok],minlength=280*360).reshape(280,360)
np.savez(out,sum=S,n=N,lost=lost,nt=len(ts));print("done lost",lost)
