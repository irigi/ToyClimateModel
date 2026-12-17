# Shortwave absorbed by the atmosphere on the default run's own cloudy columns, for each combination of keys, and RRTMG on the open-ocean ones.
import sys,pathlib,json,tempfile,subprocess,numpy as np,warnings
warnings.filterwarnings('ignore')
from multiprocessing import Pool
ROOT=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'tools'))
import calibrate_radiation as cr, redstar_sw as rs, cloud_optics_cause as co, cloud_sw_sizing as cs
S=ROOT/'out/sbr'
run=ROOT/'out/q53/t42_default'; m=json.load(open(run/'meta.json')); lat=np.array(m['grid']['lat']); lat=np.degrees(lat) if abs(lat).max()<2 else lat; w=np.array(m['grid']['weights']); half=np.array(m['config']['sigma_half'])
steps=sorted(int(p.stem.split('_')[1]) for p in (run/'fields').glob('cldwp_*.npy')); steps=[s for s in steps if s>=2*35064]
steps=steps[::5]; sp=str(ROOT/'cases/data/spectra/sun_tsis1_hsrs.txt'); rng=np.random.default_rng(1)
cols=[];W=[];oc=[];L=[]
for s in steps:
    g=lambda n:np.load(run/'fields'/f'{n}_{s:06d}.npy')
    T,q,cl,wp,ps,ts,sic,land=[g(n) for n in('t','q','cl','cldwp','ps','ts','sic','land')]
    doy=(s*900/86400)%365.25; dec=np.radians(-23.44*np.cos(2*np.pi*(doy+10)/365.25))
    for j in range(0,64,2):
        for i in range(int(rng.integers(0,16)),128,16):
            h=rng.uniform(-np.pi,np.pi); mu=np.sin(np.radians(lat[j]))*np.sin(dec)+np.cos(np.radians(lat[j]))*np.cos(dec)*np.cos(h)
            W.append(w[j]); 
            fi=np.clip((273.15-T[:,j,i])/20,0,1); si=float(np.clip(sic[j,i],0,1)); la=float(land[j,i]); sn=float(np.clip((273-ts[j,i])/10,0,1))
            av=(.06*(1-si)+.73*si)*(1-la)+(.15*(1-sn)+.96*sn)*la; an=(.06*(1-si)+.33*si)*(1-la)+(.3*(1-sn)+.68*sn)*la
            f,wl,wi=cl[:,j,i],(1-fi)*wp[:,j,i],fi*wp[:,j,i]
            cols.append(None if mu<=.02 else dict(p_half=(half*ps[j,i]).tolist(),t=T[:,j,i].tolist(),q=np.maximum(q[:,j,i],0).tolist(),ts=float(ts[j,i]),albedo=[av,an],s0=1361*mu,mu0=mu,t_eff=5772.,co2_ppm=400.,mu_min=.02,frac=f.tolist(),lwp=wl.tolist(),iwp=wi.tolist(),cloud=np.concatenate([f,wl,wi]).tolist()))
            oc.append(la<.01 and si<.01 and mu>.02); L.append(lat[j])
W=np.array(W); day=np.array([c is not None for c in cols]); C=[c for c in cols if c is not None]; wd=W[day]; oc=np.array(oc)[day]
keep=("p_half","t","q","ts","albedo","s0","mu0","t_eff","co2_ppm","mu_min")
def model(kn,spec,cloud):
    cc=[{**{k:c[k] for k in keep},**({'spectrum':sp} if spec else {}),**({'cloud':c['cloud']} if cloud else {})} for c in C]
    with tempfile.TemporaryDirectory() as t:
        kf,cf=pathlib.Path(t)/'k.toml',pathlib.Path(t)/'c.json'; kf.write_text(kn); cf.write_text(json.dumps(cc))
        r=json.loads(subprocess.run([str(cr.BIN),'radiation','--knobs',str(kf),'--columns',str(cf)],capture_output=True,text=True,check=True,env={'RUST_LOG':'error'}).stdout)
    return np.array([(c['s0']-x['sw_up_top'],x['sw_net'][-1],c['s0']-x['sw_up_top']-x['sw_net'][-1]) for x,c in zip(r,C)])
def tab(n):
    d=json.load(open(S/f't{n}.json')); return 'sw_form = "star_bands"\nsw_terms = '+json.dumps(d['terms'])+'\nsw_term_weights = '+json.dumps(d['w'])+'\n'
sep='cloud_nir_bands = "separate"\n'; sb='sw_form = "star_bands"\n'
AER='aerosol_tau = [0.1346, 0.0809]\naerosol_ssa = [0.9176, 0.9566]\naerosol_g = [0.7136, 0.6942]\naerosol_exp = 3.19\naerosol_lw_tau = 0.02\n'
conf={'default':('',0),'cloud key only':(sep,1),'star_bands only':(sb,1),'both (baseline)':(sb+sep,1),'both, 12 terms real':(tab('12r')+sep,1),'both, 14 terms real':(tab('14r')+sep,1),'both, 14r + aerosol':(tab('14r')+sep+AER,1),'default + aerosol':(AER,0)}
def rr(a):
    c,cloud=a
    import climlab
    from climlab.domain.axis import Axis
    from climlab.domain.domain import Atmosphere,SlabOcean
    from climlab.domain.field import Field
    ph=np.array(c['p_half']); atm=Atmosphere(axes=Axis(axis_type='lev',bounds=ph/100)); sfc=SlabOcean(axes={'depth':Axis(axis_type='depth',bounds=[0,1.])})
    k=1. if cloud else 0.
    r=climlab.radiation.RRTMG(state={'Tatm':Field(np.array(c['t']),domain=atm),'Ts':Field([c['ts']],domain=sfc)},specific_humidity=np.array(c['q']),albedo=c['albedo'][0],insolation=c['s0'],coszen=c['mu0'],isolvar=-1,bndsolvar=np.ones(14),icld=2,cldfrac=k*np.array(c['frac']),clwp=1e3*np.array(c['lwp']),ciwp=1e3*np.array(c['iwp']),r_liq=10.+0*np.array(c['frac']),r_ice=30.+0*np.array(c['frac']))
    for a_,v in cs.GASES['earth_no_o3'].items(): r.absorber_vmr[a_]=v
    r.absorber_vmr['O3']=0*r.absorber_vmr['O3']; r.compute_diagnostics(); n=np.asarray(r.diagnostics['SW_flux_net' if cloud else 'SW_flux_net_clr']).ravel()
    return n[0],n[-1],n[0]-n[-1]
if __name__=='__main__':
    print('insolation',round(sum(wd*np.array([c['s0'] for c in C]))/W.sum(),1));print(len(cols),'columns,',len(C),'sunlit,',oc.sum(),'open ocean; steps',len(steps))
    print('ALL columns, global mean W/m2 (ozone as the model default): ASR, surface net, atmosphere')
    for cl in(1,0):
        for n,(k,s) in conf.items(): print('  all-sky' if cl else '  clear  ',f'{n:22}',((model(k+'ozone_tau = 0.02425\n',s,cl)*wd[:,None]).sum(0)/W.sum()).round(2))
    idx=np.where(oc)[0]; wo=wd[idx]; nrm=lambda x:((x*wo[:,None]).sum(0)/wo.sum()).round(2)
    print('OPEN OCEAN sunlit mean, no ozone, against RRTMG')
    with Pool(8) as p:
        for cl in(1,0):
            ref=np.array(p.map(rr,[(C[i],cl) for i in idx],chunksize=8)); print('  all-sky' if cl else '  clear  ','RRTMG',nrm(ref))
            for n,(k,s) in conf.items(): print('     ',f'{n:22}','minus RRTMG',nrm(model(k+'ozone_tau = 0.0\n',s,cl)[idx]-ref))
