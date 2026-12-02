"""Collect simulation outputs into data.json for the 3D page and the slide deck."""
import json, numpy as np
import params as P
from binary_run import setup, simulate, orbit_metrics, DAY
from f2bp import attitude_metrics, quat_to_R
from experiment import J2_EFF
from ejecta_sim import didymos_helio, JD_IMPACT, ecl_to_eq, to_orbit_frame, GM_SUN, AU
from ejecta_scaling import CLASSES, crater_radius, ejecta_distribution

OFF, PSI, DVT = 25.0, 180, -2.465e-3
s0, p0, s1, p1, info = setup(J2=J2_EFF, dvT=DVT, offset=OFF, psi_deg=PSI)
sh = json.load(open("out_shapes.json"))
tab = json.load(open("out_shape_table.json"))
exp = json.load(open("out_experiment.json"))
lyap = json.load(open("out_lyap.json"))
mom = json.load(open("out_momentum.json"))
ej = json.load(open("out_ejecta_40000_30_1.1_summary.json"))
scal = json.load(open("out_scaling.json"))

t = np.load("ref_t.npy"); tr = np.load("ref_tr.npy")
n_pre = 2 * np.pi / (P.P_ORB_PRE_H * 3600)
ang, wmag, wz, tilt = attitude_metrics(tr[::3])     # 15-min
tt = t[::3] / DAY
daily = []
for d in range(0, int(tt[-1])):
    s = (tt >= d) & (tt < d + 1)
    daily.append([d, round(float(wmag[s].min() / n_pre), 3), round(float(np.median(wmag[s]) / n_pre), 3), round(float(wmag[s].max() / n_pre), 3),
                  round(float(tilt[s].min()), 1), round(float(tilt[s].max()), 1), round(float(np.abs(ang[s]).max()), 1)])
# orbit windows for the reference case
refcase = [e for e in exp if e["off"] == OFF and e["psi"] == PSI][0]
m30 = orbit_metrics(t, tr, 0.5 * DAY, 30 * DAY)
late = tt > tt[-1] - 30
wl = wmag[late] / n_pre
spin_hera = dict(w_over_n_p05=float(np.percentile(wl, 5)), w_over_n_med=float(np.median(wl)), w_over_n_p95=float(np.percentile(wl, 95)),
                 period_equiv_h_p05=float(P.P_ORB_PRE_H / np.percentile(wl, 95)), period_equiv_h_med=float(P.P_ORB_PRE_H / np.median(wl)),
                 period_equiv_h_p95=float(P.P_ORB_PRE_H / np.percentile(wl, 5)), tilt_range=[float(tilt[late].min()), float(tilt[late].max())],
                 long_axis_max_deg=float(np.abs(ang[late]).max()))
# short-axis flips (tilt crossing 90 deg) per 30 days at the end
fl = np.sum((tilt[late][1:] > 90) != (tilt[late][:-1] > 90))
spin_hera["short_axis_flips_last30d"] = int(fl)

# sun directions every day (orbit frame) for lighting / radiation pressure
sun = []; rhs = []
for kd in range(0, 1540):
    rh, vh = didymos_helio(JD_IMPACT + kd)
    rr = np.linalg.norm(rh)
    sun.append([round(float(x), 5) for x in to_orbit_frame(ecl_to_eq(-rh / rr))]); rhs.append(round(float(rr / AU), 5))
rh0, vh0 = didymos_helio(JD_IMPACT)
vhel = to_orbit_frame(ecl_to_eq(vh0 / np.linalg.norm(vh0)))

# ejecta distribution (vscale 1.1, sand class, gravity regime)
c = CLASSES["sand (mu=0.41)"]
Rc = crater_radius(c, 1552.0, 2.7e-5, 0.0)
xm, v, dM, tl = ejecta_distribution(c, Rc, 1552.0, nbin=160)
v = v * 1.1

# boulders
try:
    b = np.load("out_boulders.npz")
    alive = b["fate"] == 0
    snaps = b["snaps"]; sd = b["snap_days"]
    k1499 = int(np.where(sd == 1499)[0][0]) if 1499 in sd else len(sd) - 1
    surv = snaps[alive, k1499]
    surv = surv[np.isfinite(surv[:, 0])]
    life = b["tf"] - b["T0"]
    curve = {int(dd): float(((life > dd * DAY) | alive).mean()) for dd in [1, 10, 30, 100, 365, 730, 1000, 1460]}
    dist = np.linalg.norm(surv[:, 0:3], axis=1)
    boulders = dict(n_launched=int(len(alive)), n_alive=int(alive.sum()), survival_curve=curve, frac_slow=float(b["frac_slow"]),
                    dist_km_median=float(np.median(dist) / 1e3), dist_km_p10=float(np.percentile(dist, 10) / 1e3),
                    dist_km_p90=float(np.percentile(dist, 90) / 1e3), snapshot_day=int(sd[k1499]),
                    state=[[round(float(x), 4) for x in row] for row in surv])
except FileNotFoundError:
    boulders = None

Rp = np.linalg.eigh(np.array(sh["best"]["I"]))[1]
if np.linalg.det(Rp) < 0: Rp[:, 2] *= -1
D = dict(
    params=dict(G=P.G, M_SYS=P.M_SYS, M2=info["M2"], rho2=info["rho"], J2=J2_EFF, R1=P.DIDY_DEQ / 2, P_pre_h=P.P_ORB_PRE_H,
                didy_axes=(P.DIDY_EXTENT / 2).tolist(), didy_P_h=P.DIDY_P_PRE_H, dimo_vol=P.DIMO_VOL,
                m_dart=P.M_DART, U=[P.U_VEC @ P.E_R, P.U_VEC @ P.E_T, P.U_VEC @ P.POLE], E=[P.E_HAT @ P.E_R, P.E_HAT @ P.E_T, P.E_HAT @ P.POLE],
                beta=info["beta"], dvT=DVT, offset=OFF, psi=PSI, cut=sh["best"]["cut_depth"], a0=info["a0"],
                pre_axes=sh["pre_axes_ellipsoid"], impact_point_center=sh["impact_point_body"], impact_point=info["impact_point"],
                incoming=sh["incoming_dir_body"], E_body=sh["E_body"], post_axes=sh["best"]["axes"], Rp=Rp.tolist(),
                com_post=sh["best"]["com"], blanket_t0=sh["best"]["blanket_t0"], hill_m=float(np.linalg.norm(rh0) * (P.M_SYS / (3 * 1.98847e30)) ** (1 / 3)),
                rhel_au=float(np.linalg.norm(rh0) / AU), vhel_dir=vhel.tolist(), gm_sun=GM_SUN, au=AU, jd_impact=JD_IMPACT),
    s0=s0.tolist(), s1=s1.tolist(), p_pre=p0.tolist(), p_post=p1.tolist(),
    shape_table=tab, sun=sun, rh_au=rhs,
    hh=dict(x=xm.tolist(), v=v.tolist(), dM=dM.tolist(), tl=tl.tolist(), R=Rc, M=float(dM.sum())),
    ref=dict(daily=daily, windows=refcase["windows"], P30=m30["P_h"], e30=m30["e_mean"], prec30=m30["precession_deg_d"], a30=m30["a_mean"],
             lib30=refcase["lib30"], tilt30=refcase["tilt30"]),
    spin_hera=spin_hera,
    ensemble=[{k: e[k] for k in ["off", "psi", "dvT", "beta", "P30", "e30", "prec30", "lib30", "tilt30", "tumble_frac_late", "w_late_p05", "w_late_med", "w_late_p95", "lyap_per_day"]} for e in exp],
    earth=json.load(open("out_earth.json")), lyap=lyap, momentum=mom, ejecta=ej, scaling=scal, boulders=boulders,
)
import math
def clean(o):
    if isinstance(o, float): return None if (math.isnan(o) or math.isinf(o)) else o
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    return o
json.dump(clean(D), open("../web/data.json", "w"), separators=(",", ":"), allow_nan=False)
print("written; spin at Hera:", json.dumps(spin_hera))
print("ref P30 %.4f e %.4f prec %.2f a %.1f" % (m30["P_h"], m30["e_mean"], m30["precession_deg_d"], m30["a_mean"]))
if boulders: print({k: v for k, v in boulders.items() if k != "state"})
