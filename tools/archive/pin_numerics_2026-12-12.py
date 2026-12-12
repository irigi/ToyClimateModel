"""Pin the earlier numerics defaults in every case that relied on them (question 32, step 3)."""
import tomllib,pathlib,re
N="# Earlier default, pinned when the defaults changed (owner, 2026-12-12, question 32, ruling 6).\n"
cnt={}
for f in sorted(pathlib.Path('cases').rglob('*.toml')):
    s=f.read_text(); c=tomllib.loads(s)
    if c.get('model')!='primitive': continue
    v2=c.get('schema',1)==2; d=c.get('dynamics') or {}; df=c.get('diffusion'); add=[]
    t=s if s.endswith('\n') else s+'\n'
    if 'dt' not in c and c['truncation']==21:
        t,n=re.subn(r'(?m)^(truncation\s*=.*\n)',lambda m:m[1]+N+'dt = "30min"\n',t,count=1); assert n==1,f; add.append('dt')
    if not (df and 'temperature' in df):
        if df is None: t+='\n'+N+'[diffusion]\ntemperature = "sigma"\n'
        elif re.search(r'(?m)^\[diffusion\]',t): t=re.sub(r'(?m)^(\[diffusion\].*\n)',lambda m:m[1]+N+'temperature = "sigma"\n',t,count=1)
        else:
            t,n=re.subn(r'(?m)^(diffusion\s*=\s*\{.*?)\s*\}',r'\1, temperature = "sigma" }',t,count=1); assert n==1,f
        add.append('T')
    need=[]
    if 'energy_fixer' not in d: need.append('energy_fixer = false\n')
    if 'tracer_transport' not in d: need.append('tracer_transport = "spectral"\n')
    if need:
        if re.search(r'(?m)^\[dynamics\]',t): t=re.sub(r'(?m)^(\[dynamics\].*\n)',lambda m:m[1]+N+''.join(need),t,count=1)
        else: assert not d,f; t+='\n'+N+'[dynamics]\n'+''.join(need)
        add+=need
    if v2 and 'sponge' not in d: t+='\n'+N+'[dynamics.sponge]\nenabled = false\n'; add.append('sponge')
    if add:
        n=tomllib.loads(t)
        o=dict(c); # only additions
        for k in c: assert n[k]==c[k] or k in('diffusion','dynamics'),(f,k)
        f.write_text(t); cnt[tuple(x.split(' ')[0] for x in add)]=cnt.get(tuple(x.split(' ')[0] for x in add),0)+1
print(cnt)
