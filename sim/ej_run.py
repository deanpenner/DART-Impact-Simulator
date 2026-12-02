import numpy as np, time, json, sys
from ejecta_sim import *
n=int(sys.argv[1]); days=float(sys.argv[2]); vs=float(sys.argv[3]) if len(sys.argv)>3 else 1.0
t0=time.time()
r=run(n=n, days=days, vscale=vs)
np.savez('out_ejecta_%d_%g_%g.npz'%(n,days,vs), **{k:v for k,v in r.items()})
print('total %.1fs'%(time.time()-t0))
