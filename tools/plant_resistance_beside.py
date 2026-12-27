#!/usr/bin/env python3
"""Beside the rule of the plant resistance: where the change sits (docs/plans/plant-resistance.md, section 12). Judges nothing.
Prints area means by kind of land and season (local), test minus control; "yr8-9" is year 8 minus year 9 of the control.
Draws docs/figures/plant_resistance_years.png. Trees and cover: Copernicus 2019 maps, not in the repository."""
import json

import plant_resistance_rule as q  # first: it limits the threads
import numpy as np

ROOT = q.wb.ROOT
Y = ROOT / "out/plant-resistance/year/years"
g=lambda p,n:np.load(p/f'climatology/monthly_{n}.npy').astype(float)
C=lambda n:np.mean([g(p,n) for p in q.CONTROL],0)
tree=np.load(q.MAPS / 'out/ladder/snow/cwd/reference/derived/t42/forest_lc100.npy').astype(float)
cov=np.load(ROOT / 'out/plant-resistance/maps/t42/plant_cover_lc100.npy').astype(float)
ok=q.REF['ok'];lat=q.ls.LAT[:,None]*np.ones(128); north=(q.ls.LAT>0)[:,None]
G={'all land':ok,'forest (trees >= .5)':ok&(tree>=.5),' trop forest':ok&(tree>=.5)&(abs(lat)<=23),' N forest >23N':ok&(tree>=.5)&(lat>23),'open covered (<.5 trees, cover>=.5)':ok&(tree<.5)&(cov>=.5),' open tropics':ok&(tree<.5)&(cov>=.5)&(abs(lat)<=23),' open >23N':ok&(tree<.5)&(cov>=.5)&(lat>23),'bare (cover<.5)':ok&(cov<.5),'>50N':ok&(lat>50),'driest class':q.REF['driest']}
S=q.SEASONS; A=q.A
def seas(x): return {'year':x.mean(0),'summer':np.where(north,x[S['JJA']].mean(0),x[S['DJF']].mean(0)),'winter':np.where(north,x[S['DJF']].mean(0),x[S['JJA']].mean(0)),'spring':np.where(north,x[S['MAM']].mean(0),x[S['SON']].mean(0)),'autumn':np.where(north,x[S['SON']].mean(0),x[S['MAM']].mean(0))}
for n,f in (('lhf',1),('shf',1),('precip',86400*365.25),('tas',1),('mrso',1),('mrro',86400*365.25),('asr',1),('olr',1),('clt',100),('rsds',1),('sfc_net',1)):
    d=seas((g(Y,n)-C(n))*f); v=seas((g(q.CONTROL[0],n)-g(q.CONTROL[1],n))*f); c=seas(C(n)*f)
    print('==',n)
    for k,m in G.items(): print(f'{k:36s}{int(m.sum()):5d} share {A[m].sum()/A[ok].sum():.2f} '+'  '.join(f"{s} {q.mean(d[s],m):+7.2f} (yr8-9 {q.mean(v[s],m):+.1f}; ctl {q.mean(c[s],m):.1f})" for s in d))
le=seas(q.REF['le']); print('X-BASE',{k:{s:round(float(q.mean(le[s],m)),1) for s in le} for k,m in G.items() if k!='driest class'})
W=q.ls.W
for n in ('asr','olr','asr_cs','olr_cs','clt','lhf','shf','surface_heat','precip'):
    f=86400 if n=='precip' else 1
    print(n,'globe',[round(q.ls.gm(x*f),3) for x in (g(Y,n),*(g(p,n) for p in q.CONTROL))],'land d',round(float(q.mean((g(Y,n)-C(n)).mean(0)*f,ok)),3),'sea(non-land) d',round(q.ls.gm(((g(Y,n)-C(n)).mean(0)*f)[None],(q.ls.LAND<.5)[None]),3))
a=json.load(open(q.SHEETS/'year_years.json')); 
for k,v in a['A'].items(): print(k,v)
print([k for k,v in a['gate rows'].items() if not v])

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,BoundaryNorm
ink,sec,grid='#191919','#666666','#dddddd'
plt.rcParams.update({'font.size':9,'text.color':ink,'axes.edgecolor':'#999999','axes.labelcolor':sec,'xtick.color':sec,'ytick.color':ink,'axes.spines.top':False,'axes.spines.right':False})
f,ax=plt.subplots(1,2,figsize=(13,4.6),gridspec_kw={'width_ratios':[1.55,1]},facecolor='white')
d=(g(Y,'lhf')-C('lhf')).mean(0); land=q.ls.LAND>=.5
x=np.where(land,d,np.nan); lon=(q.ls.LON+180)%360-180; o=np.argsort(lon)
cm=LinearSegmentedColormap.from_list('d',['#b8232f','#e88a86','#efefef','#86b4ea','#1c5cab']); cm.set_bad('white')
b=[-30,-20,-12,-6,-2,2,6,12,20,30]
a=ax[0]; p=a.pcolormesh(lon[o],q.ls.LAT,x[:,o],cmap=cm,norm=BoundaryNorm(b,256),shading='nearest'); a.set_ylim(-58,82); a.set_xlim(-180,180)
a.contour(lon[o],q.ls.LAT,land[:,o].astype(float),[.5],colors='#999999',linewidths=.5)
a.set_xticks([-120,-60,0,60,120],['120°W','60°W','0°','60°E','120°E']); a.set_yticks([-40,0,40,80],['40°S','0°','40°N','80°N'])
c=f.colorbar(p,ax=a,orientation='horizontal',pad=.1,shrink=.75,aspect=35,ticks=b); c.set_label('W/m²; red: less evaporation with plants, blue: more',color=sec); c.outline.set_visible(False)
a.set_title('Change of evaporation from land, mean of years 8 and 9',loc='left',fontsize=10,fontweight='bold')
rows=[('Tropical forest',' trop forest'),('Northern forest',' N forest >23N'),('Open land, tropics',' open tropics'),('Open land, north',' open >23N'),('Bare or sparse land','bare (cover<.5)'),('ALL LAND','all land')]
a=ax[1]; n=seas(g(Y,'lhf'))['year']; c0=seas(C('lhf'))['year']; r=np.minimum(q.REF['le'].mean(0),q.REF['p'].mean(0))
for i,(w,k) in enumerate(rows):
    y=len(rows)-1-i; v=[float(q.mean(z,G[k])) for z in (c0,n,r)]; a.plot(v[:2],[y,y],color='#bbbbbb',lw=2,zorder=1)
    for z,col,m,l in zip(v,('#257de0','#f47230','#191919'),('o','o','D'),("today's model",'with plants','observed (X-BASE)')): a.scatter(z,y,s=64 if m=='o' else 40,color=col,marker=m,edgecolor='white',lw=1.5,zorder=3,label=l if i==0 else None)
    a.text(118,y,f'{v[1]-v[0]:+.0f}',va='center',ha='right',color=ink); print(w,v)
a.text(118,5.5,'change',ha='right',color=sec,fontsize=8); a.set_yticks(range(len(rows)),[w for w,_ in rows][::-1]); a.set_xlim(0,120); a.set_ylim(-.5,5.8); a.xaxis.grid(True,color=grid,lw=.6); a.set_axisbelow(True); a.spines['left'].set_visible(False); a.tick_params(axis='y',length=0)
a.set_xlabel('evaporation, W/m²'); a.legend(loc='upper center',bbox_to_anchor=(.45,-.14),ncol=3,frameon=False,fontsize=8.5); a.set_title('Year, by kind of land',loc='left',fontsize=10,fontweight='bold')
f.tight_layout(); f.savefig(ROOT / 'docs/figures/plant_resistance_years.png',dpi=130)
