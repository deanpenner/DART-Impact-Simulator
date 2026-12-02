import numpy as np, json
from binary_run import *
from experiment import J2_EFF, lyapunov
import params as P
OFF, PSI, DVT = 25.0, 180, -2.465e-3
s0,p0,s1,p1,info = setup(J2=J2_EFF, dvT=DVT, offset=OFF, psi_deg=PSI)
print(info)
t,tr = simulate(s1,p1,1500,dt=20,every=15)   # 5-min samples
np.save('ref_t.npy',t); np.save('ref_tr.npy',tr)
ang,wmag,wz,tilt = attitude_metrics(tr)
# 3D angle of long axis to Didymos line, roll about long axis
def extra(tr):
    n=len(tr); th=np.empty(n); 
    for i in range(n):
        R=quat_to_R(tr[i,6:10]); rh=tr[i,0:3]/np.linalg.norm(tr[i,0:3])
        th[i]=np.degrees(np.arccos(abs(R[:,0]@rh)))
    return th
th=extra(tr)
DAYS=t/86400
for d0 in [0,1,5,10,30,60,100,200,300,500,700,1000,1200,1400,1490]:
    s=(DAYS>=d0)&(DAYS<d0+1)
    print(f"day {d0:5d}: ang[{ang[s].min():7.1f},{ang[s].max():7.1f}] th3D max {th[s].max():5.1f} tilt[{tilt[s].min():5.1f},{tilt[s].max():5.1f}] |w|/n [{(wmag[s]/1.4640e-4).min():.2f},{(wmag[s]/1.4640e-4).max():.2f}] wz/n [{(wz[s]/1.535e-4).min():.2f},{(wz[s]/1.535e-4).max():.2f}]")
