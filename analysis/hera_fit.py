import json, numpy as np
from scipy.optimize import least_squares
rows=json.load(open('out_hera_gif.json'))
t=np.array([r['t_min'] for r in rows])/60.0            # hours
d=np.array([np.subtract(r['dimo'],r['didy']) for r in rows])*2.7
x=d[:,0]; y=-d[:,1]                                     # y up
pa=-np.unwrap(np.radians(np.array([r['dimo_pa'] for r in rows]))*2)/2   # y-up convention, unwrapped (axis, mod 180)
ratio=np.array([r['dimo_ratio'] for r in rows])
def model(p,a=1152.0):
    lam0,n,inc,Om,dx,dy=p
    lam=lam0+n*t
    X=a*np.cos(lam); Y=a*np.sin(lam)*np.cos(inc)
    return X*np.cos(Om)-Y*np.sin(Om)+dx, X*np.sin(Om)+Y*np.cos(Om)+dy
best=None
for inc0 in np.radians([20,35,50,65]):
  for Om0 in np.radians(np.arange(0,360,30)):
    for lam00 in np.radians(np.arange(0,360,30)):
      for sgn in [1,-1]:
        p0=[lam00,sgn*np.radians(31.7),inc0,Om0,0,0]
        r=least_squares(lambda p: np.concatenate([model(p)[0]-x, model(p)[1]-y]), p0)
        if best is None or r.cost<best.cost: best=r
p=best.x; J=best.jac; res=best.fun; dof=len(res)-len(p); s2=(res@res)/dof
cov=np.linalg.inv(J.T@J)*s2; err=np.sqrt(np.diag(cov))
n_deg_h=abs(np.degrees(p[1])); n_err=np.degrees(err[1])
print('rms residual %.1f m'%np.sqrt(s2))
print('fitted mean motion %.2f +/- %.2f deg/h -> period %.2f +/- %.2f h'%(n_deg_h,n_err,360/n_deg_h,360/n_deg_h**2*n_err))
print('view inclination from orbit pole %.1f deg, Omega %.1f'%(np.degrees(p[2])%180,np.degrees(p[3])%360))
# true orbital longitude and Dimorphos silhouette PA rate
lam=p[0]+p[1]*t
A=np.vstack([t,np.ones_like(t)]).T
pa_rate=np.linalg.lstsq(A,np.degrees(pa),rcond=None)[0][0]
orb_proj=np.unwrap(np.arctan2(y-p[5],x-p[4]))
orb_rate=np.linalg.lstsq(A,np.degrees(orb_proj),rcond=None)[0][0]
print('projected orbit-angle rate %.2f deg/h, silhouette PA rate %.2f deg/h, ratio %.3f'%(orb_rate,pa_rate,pa_rate/orb_rate))
print('silhouette axis ratio: start %.2f end %.2f min %.2f max %.2f'%(ratio[:5].mean(),ratio[-5:].mean(),ratio.min(),ratio.max()))
# PA relative to the projected Didymos direction
rel=np.degrees(pa-orb_proj); rel=(rel+90)%180-90
print('long axis vs Didymos line (projected): start %.1f end %.1f deg'%(rel[:3].mean(),rel[-3:].mean()))
json.dump(dict(rms_m=float(np.sqrt(s2)),n_deg_h=n_deg_h,n_err=n_err,P_h=360/n_deg_h,P_err=360/n_deg_h**2*n_err,inc_deg=float(np.degrees(p[2])%180),Om_deg=float(np.degrees(p[3])%360),
  lam0=float(p[0]),sgn=float(np.sign(p[1])),pa_rate=pa_rate,orb_rate=orb_rate,ratio_start=float(ratio[:5].mean()),ratio_end=float(ratio[-5:].mean()),rel_start=float(rel[:3].mean()),rel_end=float(rel[-3:].mean()),
  t_h=t.tolist(),pa_deg=np.degrees(pa).tolist(),orb_deg=np.degrees(orb_proj).tolist(),ratio=ratio.tolist(),x=x.tolist(),y=y.tolist()),open('out_hera_fit.json','w'))
