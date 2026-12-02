"""Full two-body problem (2nd-order mutual potential) for Didymos-Dimorphos, accelerated with numba.

Didymos: point mass + J2 (spin axis = orbit pole, fixed).  Dimorphos: rigid body with full
inertia tensor (MacCullagh term in the orbit, gravity-gradient torque on its attitude).
State: r(3) v(3) relative position/velocity Didymos->Dimorphos, q(4) attitude (body->inertial,
scalar first), w(3) body-frame angular velocity.
Inertial frame: X = radial at impact, Y = along-track at impact, Z = orbit pole.
"""
import numpy as np
from numba import njit

G = 6.67430e-11


@njit(cache=True)
def quat_to_R(q):
    w, x, y, z = q[0], q[1], q[2], q[3]
    R = np.empty((3, 3))
    R[0, 0] = 1 - 2 * (y * y + z * z); R[0, 1] = 2 * (x * y - w * z); R[0, 2] = 2 * (x * z + w * y)
    R[1, 0] = 2 * (x * y + w * z); R[1, 1] = 1 - 2 * (x * x + z * z); R[1, 2] = 2 * (y * z - w * x)
    R[2, 0] = 2 * (x * z - w * y); R[2, 1] = 2 * (y * z + w * x); R[2, 2] = 1 - 2 * (x * x + y * y)
    return R


@njit(cache=True)
def deriv(s, p):
    # p: [GMsys, GM1, M2, J2, R1, IA, IB, IC]
    GMs, GM1, M2, J2, R1 = p[0], p[1], p[2], p[3], p[4]
    Ib = np.array([p[5], p[6], p[7]])
    r = s[0:3]; v = s[3:6]; q = s[6:10]; w = s[10:13]
    R = quat_to_R(q)
    rr2 = r[0] * r[0] + r[1] * r[1] + r[2] * r[2]
    rr = np.sqrt(rr2); r3 = rr2 * rr; r5 = r3 * rr2; r7 = r5 * rr2
    a = -GMs * r / r3
    # J2 of Didymos
    zr2 = r[2] * r[2] / rr2
    k = -1.5 * J2 * GMs * R1 * R1 / r5
    a[0] += k * r[0] * (1 - 5 * zr2); a[1] += k * r[1] * (1 - 5 * zr2); a[2] += k * r[2] * (3 - 5 * zr2)
    # inertia tensor of Dimorphos in inertial frame
    I = np.zeros((3, 3))
    for i in range(3):
        for j in range(3):
            acc = 0.0
            for m in range(3):
                acc += R[i, m] * Ib[m] * R[j, m]
            I[i, j] = acc
    trI = Ib[0] + Ib[1] + Ib[2]
    Ir = I @ r
    rIr = r @ Ir
    ks = GMs / (2 * M2)
    a += ks * (-3 * trI * r / r5 - 6 * Ir / r5 + 15 * rIr * r / r7)
    # torque (inertial) and Euler equations in body frame
    tau = 3 * GM1 / r5 * np.cross(r, Ir)
    tb = R.T @ tau
    Iw = Ib * w
    wd = (tb - np.cross(w, Iw)) / Ib
    # quaternion kinematics
    qd = np.empty(4)
    qd[0] = -0.5 * (q[1] * w[0] + q[2] * w[1] + q[3] * w[2])
    qd[1] = 0.5 * (q[0] * w[0] + q[2] * w[2] - q[3] * w[1])
    qd[2] = 0.5 * (q[0] * w[1] + q[3] * w[0] - q[1] * w[2])
    qd[3] = 0.5 * (q[0] * w[2] + q[1] * w[1] - q[2] * w[0])
    out = np.empty(13)
    out[0:3] = v; out[3:6] = a; out[6:10] = qd; out[10:13] = wd
    return out


@njit(cache=True)
def rk4(s, p, dt, nsteps, every):
    nout = nsteps // every + 1
    traj = np.empty((nout, 13))
    traj[0] = s
    k = 1
    for i in range(1, nsteps + 1):
        k1 = deriv(s, p)
        k2 = deriv(s + 0.5 * dt * k1, p)
        k3 = deriv(s + 0.5 * dt * k2, p)
        k4 = deriv(s + dt * k3, p)
        s = s + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        nq = np.sqrt(s[6] ** 2 + s[7] ** 2 + s[8] ** 2 + s[9] ** 2)
        s[6:10] = s[6:10] / nq
        if i % every == 0:
            traj[k] = s
            k += 1
    return traj


def energy(s, p):
    GMs, GM1, M2, J2, R1 = p[0], p[1], p[2], p[3], p[4]
    Ib = np.array(p[5:8])
    M1 = GM1 / G
    mu = M1 * M2 / (M1 + M2)
    r = s[0:3]; v = s[3:6]; R = quat_to_R(s[6:10]); w = s[10:13]
    rr = np.linalg.norm(r)
    I = R @ np.diag(Ib) @ R.T
    P2 = 0.5 * (3 * (r[2] / rr) ** 2 - 1)
    V = -G * M1 * M2 / rr * (1 - J2 * (R1 / rr) ** 2 * P2) - G * M1 / (2 * rr ** 3) * (np.trace(I) - 3 * r @ I @ r / rr ** 2)
    T = 0.5 * mu * v @ v + 0.5 * np.sum(Ib * w * w)
    L = mu * np.cross(r, v) + R @ (Ib * w)
    return T + V, L


def circular_state(a0, p):
    """Synchronous, circular, long axis radial (equilibrium of the planar F2BP)."""
    s = np.zeros(13)
    s[0] = a0; s[6] = 1.0
    d = deriv(s, p)
    v = np.sqrt(a0 * abs(d[3]))
    s[4] = v
    s[12] = v / a0
    return s


def solve_a0(P_target, p, lo=1000.0, hi=1400.0):
    from scipy.optimize import brentq
    def f(a0):
        s = circular_state(a0, p)
        return 2 * np.pi * a0 / s[4] - P_target
    return brentq(f, lo, hi, xtol=1e-6)


def mat_to_quat(R):
    t = np.trace(R)
    if t > 0:
        S = np.sqrt(t + 1.0) * 2; w = 0.25 * S
        x = (R[2, 1] - R[1, 2]) / S; y = (R[0, 2] - R[2, 0]) / S; z = (R[1, 0] - R[0, 1]) / S
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        S = np.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; w = (R[2, 1] - R[1, 2]) / S
        x = 0.25 * S; y = (R[0, 1] + R[1, 0]) / S; z = (R[0, 2] + R[2, 0]) / S
    elif R[1, 1] > R[2, 2]:
        S = np.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; w = (R[0, 2] - R[2, 0]) / S
        x = (R[0, 1] + R[1, 0]) / S; y = 0.25 * S; z = (R[1, 2] + R[2, 1]) / S
    else:
        S = np.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; w = (R[1, 0] - R[0, 1]) / S
        x = (R[0, 2] + R[2, 0]) / S; y = (R[1, 2] + R[2, 1]) / S; z = 0.25 * S
    q = np.array([w, x, y, z])
    return q / np.linalg.norm(q)


# ---------------- analysis helpers ----------------
def orbit_metrics(t, traj, t0=None, t1=None):
    """Sidereal period from unwrapped longitude, eccentricity & periapsis precession from per-orbit extrema."""
    m = np.ones_like(t, bool)
    if t0 is not None: m &= t >= t0
    if t1 is not None: m &= t <= t1
    tt = t[m]; r = traj[m, 0:3]
    lon = np.unwrap(np.arctan2(r[:, 1], r[:, 0]))
    A = np.vstack([tt, np.ones_like(tt)]).T
    nfit = np.linalg.lstsq(A, lon, rcond=None)[0][0]
    P = 2 * np.pi / nfit
    rad = np.linalg.norm(r, axis=1)
    # per orbit: split by longitude revolutions
    rev = np.floor((lon - lon[0]) / (2 * np.pi)).astype(int)
    peri_t, peri_lon, es, amean = [], [], [], []
    for k in np.unique(rev)[:-1]:
        sel = rev == k
        if sel.sum() < 20: continue
        i = np.argmin(rad[sel]); j = np.argmax(rad[sel])
        rmin, rmax = rad[sel][i], rad[sel][j]
        es.append((rmax - rmin) / (rmax + rmin)); amean.append(0.5 * (rmax + rmin))
        # refine periapsis by parabola
        peri_t.append(tt[sel][i]); peri_lon.append(lon[sel][i])
    peri_t = np.array(peri_t); peri_lon = np.array(peri_lon)
    resid = peri_lon - nfit * peri_t  # periapsis longitude minus mean longitude drift... use true longitude of periapsis
    # longitude of periapsis = lon at periapsis mod 2pi, unwrapped
    lp = np.unwrap(np.mod(peri_lon, 2 * np.pi))
    prec = np.polyfit(peri_t, lp, 1)[0] if len(peri_t) > 3 else np.nan
    return dict(P_h=P / 3600, e_mean=float(np.mean(es)) if es else np.nan, e_series=np.array(es), a_mean=float(np.mean(amean)) if amean else np.nan,
                precession_deg_d=float(np.degrees(prec) * 86400), peri_t=peri_t)


def attitude_metrics(traj):
    """Angle between Dimorphos long axis and the Didymos direction (0 = locked), spin rate."""
    n = traj.shape[0]
    ang = np.empty(n); wmag = np.empty(n); wz_rel = np.empty(n); tilt = np.empty(n)
    for i in range(n):
        R = quat_to_R(traj[i, 6:10])
        r = traj[i, 0:3]; rh = r / np.linalg.norm(r)
        xb = R[:, 0]; zb = R[:, 2]
        # planar libration angle: angle of long axis relative to radial, in orbital plane
        ang[i] = np.degrees(np.arctan2(np.cross(rh, xb)[2], rh @ xb))
        wmag[i] = np.linalg.norm(traj[i, 10:13])
        wi = R @ traj[i, 10:13]
        wz_rel[i] = wi[2]
        tilt[i] = np.degrees(np.arccos(np.clip(zb[2], -1, 1)))  # short-axis tilt from orbit pole
    return ang, wmag, wz_rel, tilt
