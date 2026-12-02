"""Set up and run the post-impact binary dynamics; calibrate against observations."""
import json, sys, time
import numpy as np
from scipy.optimize import brentq
from f2bp import *
import params as P
import momentum

sh = json.load(open("out_shapes.json"))
DAY = 86400.0

M_SYS = P.M_SYS
R1 = P.DIDY_DEQ / 2


def didymos_J2_uniform():
    a, b, c = P.DIDY_EXTENT / 2
    return (a * a + b * b - 2 * c * c) / (10 * R1 * R1)


def setup(M2=P.DIMO_M_MAKADIA, J2=None, beta=None, dvT=None, offset=P.IMPACT_OFFSET, psi_deg=0.0,
          reshape=True, f_esc_mass=0.0, shape=None):
    if J2 is None: J2 = didymos_J2_uniform()
    M1 = M_SYS - M2
    rho = M2 / P.DIMO_VOL
    a, b, c = np.array(sh["pre_axes_ellipsoid"])
    Ipre = M2 / 5 * np.array([b * b + c * c, a * a + c * c, a * a + b * b])
    p_pre = np.array([G * M_SYS, G * M1, M2, J2, R1, *Ipre])
    a0 = solve_a0(P.P_ORB_PRE_H * 3600, p_pre)
    s0 = circular_state(a0, p_pre)
    # ---- impact ----
    if beta is None:
        beta = momentum.beta_from_dvT(M2, dvT if dvT is not None else P.DV_T_NAIDU)
    dv_eme = momentum.dv_vector(M2, beta)
    dv = np.array([dv_eme @ P.E_R, dv_eme @ P.E_T, dv_eme @ P.POLE])   # inertial frame = orbit frame at t=0
    J = M2 * dv
    # application point: impact point + offset perpendicular to incoming direction
    D = np.array(sh["incoming_dir_body"]); pimp = np.array(sh["impact_point_body"])
    e1 = np.cross(D, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(D, e1)
    ps = np.radians(psi_deg)
    off = offset * (np.cos(ps) * e1 + np.sin(ps) * e2)
    # re-intersect ray with surface at the offset location
    from shapes import surface_point
    pt = surface_point(D, off)
    dL = np.cross(pt, J)
    s1 = s0.copy()
    s1[3:6] += dv
    Lb = Ipre * s1[10:13] + dL           # body = inertial at t=0
    info = dict(a0=a0, beta=beta, dv=dv.tolist(), dL=dL.tolist(), impact_point=pt.tolist(), J2=J2, M2=M2, rho=rho)
    if reshape:
        shp = shape if shape is not None else sh["best"]
        Iu = np.array(shp["I"]) * rho                      # body-frame inertia (about new COM)
        ev, Rp = np.linalg.eigh(Iu)
        if np.linalg.det(Rp) < 0: Rp[:, 2] *= -1
        M2n = M2 * (1 - f_esc_mass)
        ev *= (1 - f_esc_mass)
        w_new = (Rp.T @ Lb) / ev                           # angular momentum conserved through reshaping
        s1[6:10] = mat_to_quat(Rp)                          # new body frame (principal axes) w.r.t. inertial
        s1[10:13] = w_new
        s1[0:3] += np.array(shp["com"])                    # COM shift of Dimorphos
        p_post = np.array([G * (M1 + M2n), G * M1, M2n, J2, R1, *ev])
        info.update(I_post=ev.tolist(), ab_post=shp["ab"], bc_post=shp["bc"])
    else:
        s1[10:13] = Lb / Ipre
        p_post = p_pre.copy()
    return s0, p_pre, s1, p_post, info


def simulate(s, p, days, dt=20.0, every=15):
    n = int(days * DAY / dt)
    traj = rk4(s, p, dt, n, every)
    t = np.arange(traj.shape[0]) * dt * every
    return t, traj


if __name__ == "__main__":
    # sanity: energy & angular momentum conservation, pre-impact equilibrium
    s0, p0, s1, p1, info = setup()
    t, tr = simulate(s0, p0, 5)
    E0, L0 = energy(tr[0], p0); E1, L1 = energy(tr[-1], p0)
    m = orbit_metrics(t, tr)
    ang, wmag, wz, tilt = attitude_metrics(tr)
    print("pre-impact a0=%.2f m  P=%.6f h  libration max %.3g deg  dE/E=%.2e dL/L=%.2e" % (
        info["a0"], m["P_h"], np.abs(ang).max(), (E1 - E0) / abs(E0), np.linalg.norm(L1 - L0) / np.linalg.norm(L0)))
    t0 = time.time()
    t, tr = simulate(s1, p1, 30)
    print("30 d run in %.1fs" % (time.time() - t0))
    E0, L0 = energy(tr[0], p1); E1, L1 = energy(tr[-1], p1)
    print("post dE/E=%.2e dL/L=%.2e" % ((E1 - E0) / abs(E0), np.linalg.norm(L1 - L0) / np.linalg.norm(L0)))
    m = orbit_metrics(t, tr, 0.5 * DAY, 30 * DAY)
    ang, wmag, wz, tilt = attitude_metrics(tr)
    print(json.dumps(info, indent=0))
    print("P_post=%.4f h dP=%.2f min e=%.4f prec=%.2f deg/d a=%.1f" % (m["P_h"], (m["P_h"] - P.P_ORB_PRE_H) * 60, m["e_mean"], m["precession_deg_d"], m["a_mean"]))
    print("libration angle range", ang.min(), ang.max(), " tilt max", tilt.max(), " |w| range", wmag.min(), wmag.max())
