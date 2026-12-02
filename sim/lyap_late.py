import numpy as np, json
from binary_run import *
from experiment import J2_EFF, lyapunov
OFF, PSI, DVT = 25.0, 180, -2.465e-3
s0,p0,s1,p1,info = setup(J2=J2_EFF, dvT=DVT, offset=OFF, psi_deg=PSI)
t,tr = np.load('ref_t.npy'), np.load('ref_tr.npy')
res=[]
for d0 in [200, 700, 1000, 1200, 1400, 1450, 1490]:
    i=np.searchsorted(t, d0*86400.0)
    lam, tt, d = lyapunov(tr[i].copy(), p1, days=12)
    # predictability horizon: time for a 1-deg attitude error to grow to 30 deg (attitude unknown beyond)
    # empirical: first time separation exceeds 30 deg starting from 1e-8 rad, minus time to grow from 1e-8 to 1 deg
    def first(th): 
        k=np.argmax(d>th); return tt[k]/86400 if d.max()>th else np.nan
    hz = first(np.radians(30)) - first(np.radians(1))
    res.append(dict(day=d0, lyap_per_day=lam*86400, efold_h=24/(lam*86400) if lam==lam else None, horizon_1to30deg_days=hz))
    print(res[-1])
json.dump(res,open('out_lyap.json','w'),indent=1)
