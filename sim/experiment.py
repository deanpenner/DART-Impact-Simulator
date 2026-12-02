"""Calibrate dV_T per impact-offset case, then run 4-year integrations to Hera arrival and classify spin state."""
import numpy as np, json, time
from multiprocessing import Pool
from binary_run import *
import params as P

J2_EFF = 0.135
P_INIT = P.P_ORB_POST_INIT_H
YEARS_DAYS = 1500   # impact (2022-09-26) -> past Hera arrival (Oct-Nov 2026) ~ 1500 d

def period_for(dvT, off, psi):
    s0,p0,s1,p1,info = setup(J2=J2_EFF, dvT=dvT, offset=off, psi_deg=psi)
    t,tr = simulate(s1,p1,20)
    return orbit_metrics(t,tr,0.5*DAY,20*DAY)['P_h']

def calibrate(off, psi):
    f = lambda dv: period_for(dv, off, psi) - P_INIT
    try:
        dv = brentq(f, -2.3e-3, -2.9e-3, xtol=2e-7)
    except ValueError:
        dv = np.nan
    return dv

def flips_and_tumble(t, tr):
    ang, wmag, wz, tilt = attitude_metrics(tr)
    # a "flip" = long axis passes through perpendicular to Didymos direction and ends up reversed (|ang| crosses 90 deg)
    side = np.abs(ang) > 90
    nflip = int(np.sum(side[1:] != side[:-1]))
    tumbling = (tilt > 20) & (tilt < 160) | side   # NPA or non-locked
    return ang, wmag, wz, tilt, nflip, tumbling

def lyapunov(s1, p1, days=20):
    s1b = s1.copy()
    # perturb attitude by 1e-8 rad about body x
    dq = np.array([np.cos(5e-9), np.sin(5e-9), 0, 0])
    q = s1b[6:10]
    w0,x0,y0,z0 = q; w1,x1,y1,z1 = dq
    s1b[6:10] = [w0*w1-x0*x1-y0*y1-z0*z1, w0*x1+x0*w1+y0*z1-z0*y1, w0*y1-x0*z1+y0*w1+z0*x1, w0*z1+x0*y1-y0*x1+z0*w1]
    t,a = simulate(s1,p1,days,every=30); t,b = simulate(s1b,p1,days,every=30)
    d = np.array([np.arccos(np.clip(np.sum(quat_to_R(a[i,6:10])*quat_to_R(b[i,6:10]))/2-0.5,-1,1)) for i in range(len(t))])  # rotation angle between attitudes
    d = np.maximum(d, 1e-12)
    m = (d > 1e-7) & (d < 1e-2)
    if m.sum() < 10: return np.nan, t, d
    lam = np.polyfit(t[m], np.log(d[m]), 1)[0]
    return lam, t, d

def run_case(args):
    off, psi = args
    t0=time.time()
    dv = calibrate(off, psi)
    s0,p0,s1,p1,info = setup(J2=J2_EFF, dvT=dv, offset=off, psi_deg=psi)
    t,tr = simulate(s1,p1,YEARS_DAYS, dt=20, every=45)  # 15-min samples
    m30 = orbit_metrics(t,tr,0.5*DAY,30*DAY)
    ang,wmag,wz,tilt,nflip,tumb = flips_and_tumble(t,tr)
    # windows
    win=[]
    for d0 in range(0, YEARS_DAYS-30, 30):
        mm=orbit_metrics(t,tr,d0*DAY+1,(d0+30)*DAY)
        sel=(t>=d0*DAY)&(t<(d0+30)*DAY)
        win.append(dict(day=d0, P=mm['P_h'], e=mm['e_mean'], prec=mm['precession_deg_d'],
                        tumble_frac=float(tumb[sel].mean()), wmed=float(np.median(wmag[sel])),
                        flips=int(np.sum((np.abs(ang[sel][1:])>90)!=(np.abs(ang[sel][:-1])>90)))))
    lam,_,_ = lyapunov(s1,p1,20)
    # time of first flip
    side=np.abs(ang)>90
    first_flip = float(t[np.argmax(side)]/DAY) if side.any() else None
    late=(t>(YEARS_DAYS-60)*DAY)
    res=dict(off=off, psi=psi, dvT=dv, beta=float(info['beta']), P30=m30['P_h'], e30=m30['e_mean'], prec30=m30['precession_deg_d'],
             lib30=float(np.abs(ang[t<30*DAY]).max()), tilt30=float(tilt[t<30*DAY].max()), nflip=nflip, first_flip_day=first_flip,
             tumble_frac_late=float(tumb[late].mean()), w_late_med=float(np.median(wmag[late])), w_late_p05=float(np.percentile(wmag[late],5)),
             w_late_p95=float(np.percentile(wmag[late],95)), lyap_per_day=float(lam*DAY) if lam==lam else None, windows=win,
             runtime=time.time()-t0)
    print(f"off={off} psi={psi} dvT={dv*1e3:.3f} beta={res['beta']:.3f} P30={res['P30']:.4f} e={res['e30']:.4f} prec={res['prec30']:.2f} lib={res['lib30']:.1f} tilt={res['tilt30']:.1f} flips={nflip} first={first_flip} tumbleLate={res['tumble_frac_late']:.2f} lyap/d={res['lyap_per_day']} ({res['runtime']:.0f}s)", flush=True)
    return res

if __name__=="__main__":
    cases=[(0.0,0)]+[(o,p) for o in (12.5,25.0) for p in range(0,360,45)]
    with Pool(2) as pool:
        out=pool.map(run_case, cases)
    json.dump(out, open('out_experiment.json','w'))
