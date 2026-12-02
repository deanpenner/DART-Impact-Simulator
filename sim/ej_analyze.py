"""Momentum and mass budget of the ejecta simulation; Didymos spin change; heliocentric deflection."""
import numpy as np, json, sys
import params as P
from ejecta_sim import didymos_helio, JD_IMPACT, ecl_to_eq, to_orbit_frame

fn = sys.argv[1] if len(sys.argv) > 1 else "out_ejecta_40000_30_1.npz"
d = np.load(fn)
ref = json.load(open("out_reference.json"))
tref = np.array(ref["t"]); Rr = np.array(ref["r"]); Vr = np.array(ref["v"])
M2 = ref["M2"]; M1 = P.M_SYS - M2
W, V0, X0, T0 = d["W"], d["V0"], d["X0"], d["T0"]
fate, xf, vf, vrel, S, VL = d["fate"], d["xf"], d["vf"], d["vrel"], d["S"], d["VL"]
Mtot = float(d["Mtot"])
# Dimorphos velocity at launch
k = np.minimum((T0 / (tref[1] - tref[0])).astype(int), len(tref) - 1)
vD = Vr[k]; rD = Rr[k]
vrel0 = V0 - vD
E = np.array([P.E_HAT @ P.E_R, P.E_HAT @ P.E_T, P.E_HAT @ P.POLE])
U = np.array([P.U_VEC @ P.E_R, P.U_VEC @ P.E_T, P.U_VEC @ P.POLE])
mU_E = P.M_DART * abs(U @ E)
# v_inf correction for Dimorphos's own gravity at launch radius
rl = np.linalg.norm(X0 - rD, axis=1)
vesc = np.sqrt(2 * P.G * M2 / rl)
vmag = np.linalg.norm(vrel0, axis=1)
vinf_fac = np.sqrt(np.clip(1 - (vesc / vmag) ** 2, 0, 1))
notre = fate != 1
P_ej = np.sum((W * vinf_fac)[notre, None] * vrel0[notre], axis=0)
beta_D = 1 + (P_ej @ E) / mU_E
# simulated mass within the sampled velocity range
Msamp = W.sum()
out = dict(M_excavated_HH=Mtot, M_sampled=Msamp, crater_R_transient=float(d["Rc"]))
names = ["still orbiting at day 30", "re-accreted on Dimorphos", "hit Didymos", "escaped system"]
for kf, nm in enumerate(names):
    out["mass_" + nm] = float(W[fate == kf].sum())
    out["frac_" + nm] = float(W[fate == kf].sum() / Msamp)
out["beta_D_sim"] = float(beta_D)
# fraction of along-track ejecta momentum that escaped the system (Makadia's kappa)
eT = np.array([0, 1.0, 0])
Pt_all = np.sum((W * vinf_fac)[notre] * (vrel0[notre] @ eT))
Pt_esc = np.sum((W * vinf_fac)[fate == 3] * (vrel0[fate == 3] @ eT))
out["kappa_escape"] = float(Pt_esc / Pt_all)
# heliocentric: system momentum change = m U - sum(escaping ejecta momentum at Hill sphere)
rh, vh = didymos_helio(JD_IMPACT)
sT = to_orbit_frame(ecl_to_eq(vh / np.linalg.norm(vh)))
P_esc = np.sum(W[fate == 3, None] * vf[fate == 3], axis=0)
dV_sys = (P.M_DART * U - P_esc) / P.M_SYS
out["dV_helio_alongtrack_um_s"] = float((dV_sys @ sT) * 1e6)
out["beta_helio_sim"] = float(1 + (-P_esc @ sT) / (P.M_DART * (U @ sT)))
out["U_dot_helio_dir"] = float(U @ sT / np.linalg.norm(U))
# Didymos spin change from ejecta that landed on it
hit = fate == 2
a, b = P.DIDY_EXTENT[0] / 2, P.DIDY_EXTENT[1] / 2
C = M1 * (a * a + b * b) / 5
w0 = 2 * np.pi / (P.DIDY_P_PRE_H * 3600)
Lz = np.sum(W[hit] * np.cross(xf[hit], vf[hit])[:, 2])
dC = np.sum(W[hit] * (xf[hit, 0] ** 2 + xf[hit, 1] ** 2))
w1 = (C * w0 + Lz) / (C + dC)
out["didymos_hit_mass"] = float(W[hit].sum())
out["didymos_dP_from_ejecta_s"] = float((2 * np.pi / w1 - 2 * np.pi / w0))
out["didymos_dP_observed_s"] = (P.DIDY_P_POST_H - P.DIDY_P_PRE_H) * 3600
# equivalent reshaping: oblate Didymos, dC/C = 2 da/a at constant mass -> da for observed dP
dPobs = out["didymos_dP_observed_s"] - out["didymos_dP_from_ejecta_s"]
out["didymos_equatorial_bulge_needed_mm"] = float(0.5 * dPobs / (P.DIDY_P_PRE_H * 3600) * a * 1e3)
out["didymos_hit_specific_Lz_vs_surface"] = float((Lz / max(W[hit].sum(), 1)) / (w0 * a * a)) if hit.any() else None
# speeds
out["median_launch_speed_escaped"] = float(np.median(VL[fate == 3]))
# re-accretion timescale
tre = d["tf"][fate == 1] - T0[fate == 1]
out["reaccretion_time_median_h"] = float(np.median(tre) / 3600)
out["reaccretion_time_p90_h"] = float(np.percentile(tre, 90) / 3600)
# boulders (s > 1 m) still orbiting after 30 days
bould = S > 1.0
out["boulder_frac_orbiting_30d"] = float((fate[bould] == 0).mean())
print(json.dumps(out, indent=1))
json.dump(out, open(fn.replace(".npz", "_summary.json"), "w"), indent=1)
