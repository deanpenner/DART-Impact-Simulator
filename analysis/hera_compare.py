"""Compare Hera's 2-h silhouette sequence (13 Nov 2026) with the simulation's spin state at the Hera epoch."""
import json, numpy as np
from scipy.optimize import least_squares
from f2bp import quat_to_R
H=json.load(open('out_hera_fit.json'))
t=np.array(H['t_h']); x=np.array(H['x']); y=np.array(H['y'])
n_true=np.radians(360/11.3674)          # rad/h, measured post-impact period
best=None
for sgn in [1,-1]:
  for a_ in [1152.0]:
    for inc0 in np.radians([15,30,45,60,75]):
      for Om0 in np.radians(np.arange(0,360,30)):
        for l0 in np.radians(np.arange(0,360,30)):
          f=lambda p: np.concatenate([(lambda X,Y:(X*np.cos(p[2])-Y*np.sin(p[2])+p[3]-x, X*np.sin(p[2])+Y*np.cos(p[2])+p[4]-y))(a_*np.cos(p[0]+sgn*n_true*t), a_*np.sin(p[0]+sgn*n_true*t)*np.cos(p[1]))]).ravel()
          r=least_squares(f,[l0,inc0,Om0,0,0])
          if best is None or r.cost<best[0].cost: best=(r,sgn)
r,sgn=best; p=r.x
rms=np.sqrt(np.mean(r.fun**2))
inc=np.degrees(p[1])%180
print('fixed-period fit: rms %.1f m, view tilt from orbit pole %.1f deg, centroid offset (%.0f, %.0f) m'%(rms,inc,p[3],p[4]))
pa=np.radians(np.array(H['pa_deg']))
# projected Didymos->Dimorphos direction from the fitted geometry (removes centroid bias)
lam=p[0]+sgn*n_true*t
X=np.cos(lam); Y=np.sin(lam)*np.cos(p[1])
orb=np.unwrap(np.arctan2(X*np.sin(p[2])+Y*np.cos(p[2]), X*np.cos(p[2])-Y*np.sin(p[2])))
rel=np.degrees(np.unwrap(2*(pa-orb))/2)
A=np.vstack([t,np.ones_like(t)]).T
rate_rel=np.linalg.lstsq(A,rel,rcond=None)[0][0]
rate_pa=np.linalg.lstsq(A,np.degrees(pa),rcond=None)[0][0]; rate_orb=np.linalg.lstsq(A,np.degrees(orb),rcond=None)[0][0]
print('observed: silhouette PA rate %.1f deg/h, projected orbit rate %.1f deg/h, long axis relative to Didymos line drifts %.1f deg/h (from %.0f to %.0f deg)'%(rate_pa,rate_orb,rate_rel,rel[:3].mean(),rel[-3:].mean()))
obs=dict(rate_rel=rate_rel,ratio0=H['ratio_start'],ratio1=H['ratio_end'],rel0=float(rel[:3].mean()))

# ---- simulation: same observables over 2.2-h windows near the Hera epoch ----
tr=np.load('ref_tr.npy'); ts=np.load('ref_t.npy')
axes=np.array(json.load(open('out_shapes.json'))['best']['axes'])
def silhouette(R,v):
    Am=R@np.diag(1/axes**2)@R.T
    e1=np.cross(v,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(v,e1)
    M=Am-np.outer(Am@v,Am@v)/(v@Am@v)
    S=np.array([[e1@M@e1,e1@M@e2],[e2@M@e1,e2@M@e2]])
    w,V=np.linalg.eigh(S)
    return np.arctan2(V[1,0],V[0,0]), np.sqrt(w[1]/w[0]), e1, e2   # PA of major axis, axis ratio
def window_stats(i0,v,locked=False):
    idx=range(i0,i0+27)      # 27 x 5 min = 2.2 h
    rels=[];rat=[]
    for i in idx:
        r=tr[i,0:3]
        if locked:
            rh=r/np.linalg.norm(r); zb=np.array([0,0,1.0]); yb=np.cross(zb,rh); R=np.column_stack([rh,yb,zb])
        else: R=quat_to_R(tr[i,6:10])
        ang,ra,e1,e2=silhouette(R,v)
        po=np.arctan2(r@e2,r@e1)
        rels.append(ang-po); rat.append(ra)
    rels=np.degrees(np.unwrap(2*np.array(rels))/2); tt=np.arange(27)*5/60
    return np.polyfit(tt,rels,1)[0], rat[0], rat[-1], ((rels[0]+90)%180)-90
view_tilt=np.radians(inc if inc<90 else 180-inc)
res={'tumbling':[], 'locked':[]}
i_start=np.searchsorted(ts,(1499-30)*86400.0); i_end=min(np.searchsorted(ts,(1499+25)*86400.0),len(ts)-30)
for vaz in np.radians(np.arange(0,360,45)):
    v=np.array([np.sin(view_tilt)*np.cos(vaz),np.sin(view_tilt)*np.sin(vaz),-np.cos(view_tilt)])   # from the south
    for i0 in range(i_start,i_end,12):
        res['tumbling'].append(window_stats(i0,v))
        res['locked'].append(window_stats(i0,v,locked=True))
out={'observed':obs,'fit':dict(rms_m=rms,view_tilt_deg=float(np.degrees(view_tilt)))}
for k,v in res.items():
    a=np.array(v)
    drift=np.abs(a[:,0]); dr=a[:,1]-a[:,2]
    ok=(np.abs(a[:,0]-obs['rate_rel'])<4)&(np.abs(dr-(obs['ratio0']-obs['ratio1']))<0.08)
    out[k]=dict(n=len(a),drift_p50=float(np.median(drift)),drift_p90=float(np.percentile(drift,90)),ratio_change_p50=float(np.median(np.abs(dr))),
                ratio_change_p90=float(np.percentile(np.abs(dr),90)),frac_matching=float(ok.mean()),max_ratio_change=float(np.abs(dr).max()))
    print(k, json.dumps(out[k]))
json.dump(out,open('out_hera_compare.json','w'),indent=1)
