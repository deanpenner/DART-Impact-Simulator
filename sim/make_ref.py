import numpy as np, json
from binary_run import *
from experiment import J2_EFF
OFF, PSI, DVT = 25.0, 180, -2.465e-3
s0,p0,s1,p1,info = setup(J2=J2_EFF, dvT=DVT, offset=OFF, psi_deg=PSI)
t,tr = simulate(s1,p1,21,dt=10,every=6)   # 60 s samples
best=sh['best']
I=np.array(best['I']); ev,Rp=np.linalg.eigh(I)
if np.linalg.det(Rp)<0: Rp[:,2]*=-1
com=np.array(best['com'])
p_old=np.array(info['impact_point']); E_b=np.array(sh['E_body'])
ref=dict(t=t.tolist(), r=tr[:,0:3].tolist(), v=tr[:,3:6].tolist(), q=tr[:,6:10].tolist(), w=tr[:,10:13].tolist(),
         impact_point_post=(Rp.T@(p_old-com)).tolist(), crater_axis_post=(Rp.T@E_b).tolist(),
         axes_post=best['axes'], M2=info['M2'], J2=info['J2'])
json.dump(ref,open('out_reference.json','w'))
print('ok', len(t), ref['impact_point_post'], ref['crater_axis_post'])
