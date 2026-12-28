# Ice thrown away above the 3 m cap at 0 degrees: yearly flow, share of the globe at the cap (docs/plans/investigation-dry-planet.md, M 5). Run from the repository root: BEFORE PIECE ...
import sys; sys.path.insert(0,'tools')
import json,numpy as np
from item7_drift import exact,store,LF,RHO_ICE
R=sys.argv[1:]
_,c=exact(R[1:])
print("yearly ice-cap flow [W m-2], from the second year of the first piece:",np.round(c,3))
for r in R:
    g=json.load(open(r+'/meta.json'))['grid']; w=np.array(g['weights'])/np.sum(g['weights'])/len(g['lon']); lat=np.degrees(np.array(g['lat']))
    z=np.load(r+'/restart/grid_ice_h.npy'); h=np.stack([z.real,z.imag],-1).ravel().reshape(len(w),-1)
    W=w[:,None]*np.ones_like(h); m=h>=2.99
    print(r[-3:],"mean ice m %.4f"%store(r)[1],"max %.3f"%h.max(),"share at cap N %.4f S %.4f sum %.4f"%((W*m)[lat>0].sum(),(W*m)[lat<0].sum(),(W*m).sum()),"share any ice %.4f"%(W*(h>0)).sum())
