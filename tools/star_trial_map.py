"""Map of the star-overhead trial (docs/plans/star-overhead.md, section 7): star_trial_map.py RUN FROM_DAY TO_DAY OUT.png"""
import sys,json,pathlib,numpy as np,matplotlib
matplotlib.use("Agg");import matplotlib.pyplot as plt
run=pathlib.Path(sys.argv[1]);a,b=float(sys.argv[2]),float(sys.argv[3]);out=sys.argv[4]
root=pathlib.Path(__file__).resolve().parent.parent
step=lambda f:int(f.stem.split("_")[-1])*1200/86400
def mean(v):
    fs=[f for f in sorted((run/"fields").glob(v+"_*.npy")) if f.stem.rsplit("_",1)[0]==v and a<=step(f)<=b]
    return np.mean([np.load(f).squeeze() for f in fs],0),len(fs)
ts,n=mean("ts");pr,_=mean("precip");u,_=mean("uas");v,_=mean("vas");sic,_=mean("sic")
print(ts.shape,n,"ts",ts.min(),ts.max(),"precip raw max",pr.max())
nlat,nlon=ts.shape;x,w=np.polynomial.legendre.leggauss(nlat);lat=np.degrees(np.arcsin(x))[::-1];lon=np.arange(nlon)*360/nlon;w=w[::-1]
h=np.load(root/"worlds/testworld.npy");hl=np.arange(360)+.5;hy=89.5-np.arange(180)
L,P=np.meshgrid(np.radians(lon),np.radians(lat));cz=np.cos(P)*np.cos(L-np.radians(215))
W=np.repeat(w[:,None],nlon,1);land=np.load(sorted((run/"fields").glob("land_*.npy"))[0]).squeeze()
def m(f,k): return float((f*W*k).sum()/(W*k).sum())
unit=86400 if pr.max()<1 else 1
pr=pr*unit
for nm,k in(("globe",cz>-2),("day",cz>0),("night",cz<=0),("day land",(cz>0)&(land>.5)),("day sea",(cz>0)&(land<.5)),("night land",(cz<=0)&(land>.5)),("night sea",(cz<=0)&(land<.5))): print(f"{nm:10s} ts {m(ts,k):.1f} K  rain {m(pr,k):.2f} mm/d  wind {m(np.hypot(u,v),k):.1f} m/s  ice {m(sic,k):.2f}")
j=np.unravel_index(pr.argmax(),pr.shape);print("rain max",pr.max(),lat[j[0]],lon[j[1]]);j=np.unravel_index(ts.argmax(),ts.shape);print("warmest",ts.max(),lat[j[0]],lon[j[1]]);j=np.unravel_index(ts.argmin(),ts.shape);print("coldest",ts.min(),lat[j[0]],lon[j[1]])
fig,ax=plt.subplots(2,1,figsize=(11,11),constrained_layout=True)
for q,f,cm,lab,lv in((ax[0],ts,"RdYlBu_r","ground temperature [K]",np.arange(210,331,10)),(ax[1],pr,"Blues","rain and snow [mm/day]",[0,.5,1,2,4,8,16,32,64])):
    c=q.contourf(lon,lat,f,lv,cmap=cm,extend="both" if q is ax[0] else "max",norm=matplotlib.colors.BoundaryNorm(lv,256,extend="both") if q is ax[0] else matplotlib.colors.BoundaryNorm(lv,256,extend="max"));fig.colorbar(c,ax=q,label=lab)
    q.contour(hl,hy,h,[0],colors="k",linewidths=.8);q.contour(hl,hy,h,[2000],colors="sienna",linewidths=.6)
    q.contour(lon,lat,cz,[0],colors="goldenrod",linestyles="--");q.plot(215,0,"*",ms=16,mfc="gold",mec="k");q.set_ylabel("latitude");q.set_xlim(0,355);q.set_ylim(-85,85)
s=2;Q=ax[0].quiver(lon[::s],lat[::s],u[::s,::s],v[::s,::s],scale=250,width=.0018);ax[0].quiverkey(Q,.95,1.02,10,"10 m/s",labelpos="W")
ax[0].set_title(f"Locked test world, days {a:.0f} to {b:.0f} ({n} snapshots). * star overhead. Information.");fig.savefig(out,dpi=90)
