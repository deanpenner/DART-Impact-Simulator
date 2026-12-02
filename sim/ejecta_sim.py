"""Ejecta particle fates: launch HH-scaled ejecta from the DART crater and integrate them in the
gravity field of Didymos (point mass + J2, oblate collision shape) and the moving, tumbling Dimorphos
(point mass, ellipsoid collision shape from the F2BP reference run), plus solar tide and radiation
pressure. Tracks re-accretion on Dimorphos, impacts on Didymos, escape beyond the Hill radius.
"""
import json, time, sys
import numpy as np
from numba import njit, prange
import params as P
from ejecta_scaling import CLASSES, ejecta_distribution, crater_radius, A_IMP

GM_SUN = 1.32712440018e20
AU = 1.495978707e11
DAY = 86400.0


def didymos_helio(jd):
    """Heliocentric ecliptic position/velocity of Didymos from osculating elements (epoch JD 2459600.5)."""
    a = 1.6442 * AU; e = 0.38385; i = np.radians(3.4079); Om = np.radians(73.196); w = np.radians(319.32)
    n = np.sqrt(GM_SUN / a ** 3)
    M = np.radians(232.01) + n * (jd - 2459600.5) * DAY
    E = M
    for _ in range(50): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    r = a * (1 - e * np.cos(E))
    pf = np.array([r * np.cos(nu), r * np.sin(nu), 0])
    h = np.sqrt(GM_SUN * a * (1 - e * e))
    vf = np.array([-GM_SUN / h * np.sin(nu), GM_SUN / h * (e + np.cos(nu)), 0])
    cO, sO, ci, si, cw, sw = np.cos(Om), np.sin(Om), np.cos(i), np.sin(i), np.cos(w), np.sin(w)
    Rm = np.array([[cO * cw - sO * sw * ci, -cO * sw - sO * cw * ci, sO * si],
                   [sO * cw + cO * sw * ci, -sO * sw + cO * cw * ci, -cO * si],
                   [sw * si, cw * si, ci]])
    return Rm @ pf, Rm @ vf


def ecl_to_eq(v):
    eps = np.radians(23.4392911)
    return np.array([v[0], v[1] * np.cos(eps) - v[2] * np.sin(eps), v[1] * np.sin(eps) + v[2] * np.cos(eps)])


def to_orbit_frame(v_eq):
    return np.array([v_eq @ P.E_R, v_eq @ P.E_T, v_eq @ P.POLE])


JD_IMPACT = 2459849.0 + (23 + 14 / 60 + 24.183 / 3600) / 24 - 0.5 + 0.5  # 2022-09-26 23:14:24 UTC
JD_IMPACT = 2459849.468335


@njit(cache=True)
def qrot(q):
    w, x, y, z = q[0], q[1], q[2], q[3]
    R = np.empty((3, 3))
    R[0, 0] = 1 - 2 * (y * y + z * z); R[0, 1] = 2 * (x * y - w * z); R[0, 2] = 2 * (x * z + w * y)
    R[1, 0] = 2 * (x * y + w * z); R[1, 1] = 1 - 2 * (x * x + z * z); R[1, 2] = 2 * (y * z - w * x)
    R[2, 0] = 2 * (x * z - w * y); R[2, 1] = 2 * (y * z + w * x); R[2, 2] = 1 - 2 * (x * x + y * y)
    return R


@njit(cache=True)
def dimo_state(t, tref, R, V, dtref):
    """Cubic Hermite interpolation of Dimorphos position/velocity relative to Didymos."""
    k = int(t / dtref)
    if k >= len(tref) - 1: k = len(tref) - 2
    if k < 0: k = 0
    h = dtref; s = (t - tref[k]) / h
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s; h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
    p = h00 * R[k] + h10 * h * V[k] + h01 * R[k + 1] + h11 * h * V[k + 1]
    v = ((6 * s * s - 6 * s) * R[k] + (3 * s * s - 4 * s + 1) * h * V[k] + (-6 * s * s + 6 * s) * R[k + 1] + (3 * s * s - 2 * s) * h * V[k + 1]) / h
    return p, v, k


@njit(cache=True)
def accel(x, t, prm, tref, R, V, dtref, sun, betaSRP):
    GM1, GM2, J2, R1 = prm[0], prm[1], prm[2], prm[3]
    gs_tide, gs_srp = prm[4], prm[5]
    rd, vd, k = dimo_state(t, tref, R, V, dtref)
    r2 = x[0] * x[0] + x[1] * x[1] + x[2] * x[2]; r = np.sqrt(r2)
    a = -GM1 * x / (r2 * r)
    zr2 = x[2] * x[2] / r2
    kk = -1.5 * J2 * GM1 * R1 * R1 / (r2 * r2 * r)
    a[0] += kk * x[0] * (1 - 5 * zr2); a[1] += kk * x[1] * (1 - 5 * zr2); a[2] += kk * x[2] * (3 - 5 * zr2)
    d = x - rd; d2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2; dd = np.sqrt(d2)
    a += -GM2 * d / (d2 * dd)
    rr = np.sqrt(rd[0] ** 2 + rd[1] ** 2 + rd[2] ** 2)
    a += -GM2 * rd / rr ** 3                          # indirect term (Didymos-centred frame)
    xs = x[0] * sun[0] + x[1] * sun[1] + x[2] * sun[2]
    a += gs_tide * (3 * xs * sun - x)                 # solar tide
    a += -gs_srp * betaSRP * sun                      # radiation pressure (sun = unit vector to Sun)
    return a


@njit(parallel=True, cache=True)
def integrate(X0, V0, T0, betas, prm, tref, R, V, Q, dtref, sun, axes_d, axes_m, tend, rhill):
    n = X0.shape[0]
    fate = np.zeros(n, np.int64)      # 0 bound, 1 re-accreted Dimorphos, 2 hit Didymos, 3 escaped
    tf = np.zeros(n); xf = np.zeros((n, 3)); vf = np.zeros((n, 3)); vrel = np.zeros((n, 3))
    GM1, GM2 = prm[0], prm[1]
    for i in prange(n):
        x = X0[i].copy(); v = V0[i].copy(); t = T0[i]
        f = 0
        while t < tend:
            rd, vd, k = dimo_state(t, tref, R, V, dtref)
            d = x - rd; dd = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
            r = np.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2)
            vr = v - vd; vrm = np.sqrt(vr[0] ** 2 + vr[1] ** 2 + vr[2] ** 2) + 1e-9
            vm = np.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) + 1e-9
            dt = min(0.04 * dd / vrm, 0.04 * r / vm, 0.01 * np.sqrt(dd ** 3 / GM2), 0.01 * np.sqrt(r ** 3 / GM1))
            if dt < 0.01: dt = 0.01
            if dt > 900.0: dt = 900.0
            b = betas[i]
            k1v = accel(x, t, prm, tref, R, V, dtref, sun, b); k1x = v
            k2v = accel(x + 0.5 * dt * k1x, t + 0.5 * dt, prm, tref, R, V, dtref, sun, b); k2x = v + 0.5 * dt * k1v
            k3v = accel(x + 0.5 * dt * k2x, t + 0.5 * dt, prm, tref, R, V, dtref, sun, b); k3x = v + 0.5 * dt * k2v
            k4v = accel(x + dt * k3x, t + dt, prm, tref, R, V, dtref, sun, b); k4x = v + dt * k3v
            x = x + dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
            v = v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            t += dt
            # collisions
            if (x[0] ** 2 + x[1] ** 2) / axes_d[0] ** 2 + x[2] ** 2 / axes_d[2] ** 2 < 1.0:
                f = 2; break
            rd, vd, k = dimo_state(t, tref, R, V, dtref)
            q = Q[k]
            Rm = qrot(q)
            d = x - rd
            db0 = Rm[0, 0] * d[0] + Rm[1, 0] * d[1] + Rm[2, 0] * d[2]
            db1 = Rm[0, 1] * d[0] + Rm[1, 1] * d[1] + Rm[2, 1] * d[2]
            db2 = Rm[0, 2] * d[0] + Rm[1, 2] * d[1] + Rm[2, 2] * d[2]
            if t - T0[i] > 60.0 and (db0 / axes_m[0]) ** 2 + (db1 / axes_m[1]) ** 2 + (db2 / axes_m[2]) ** 2 < 1.0:
                f = 1; vrel[i] = v - vd; break
            if np.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2) > rhill:
                f = 3; break
        fate[i] = f; tf[i] = t; xf[i] = x; vf[i] = v
    return fate, tf, xf, vf, vrel


def build_launch(ref, n, cls="sand (mu=0.41)", vscale=1.0, seed=1, rho=1552.0, g=2.7e-5):
    rng = np.random.default_rng(seed)
    c = CLASSES[cls]
    Rc = crater_radius(c, rho, g, 0.0)
    xm, v, dM, tl = ejecta_distribution(c, Rc, rho, nbin=600)
    v = v * vscale
    # stratified sampling in log(v): equal particle counts per decade between 1 cm/s and 3 km/s
    lv = np.log10(v)
    sel = (v > 0.01) & (v < 3000)
    edges = np.linspace(-2, np.log10(3000), 41)
    X0 = []; V0 = []; T0 = []; W = []; S = []; VL = []
    pimp = np.array(ref["impact_point_post"]); nax = np.array(ref["crater_axis_post"])
    tmp = np.array([0, 0, 1.0]); e1 = np.cross(nax, tmp); e1 /= np.linalg.norm(e1); e2 = np.cross(nax, e1)
    tref = np.array(ref["t"]); Rr = np.array(ref["r"]); Vr = np.array(ref["v"]); Qr = np.array(ref["q"]); Wr = np.array(ref["w"])
    per = n // (len(edges) - 1)
    for j in range(len(edges) - 1):
        m = sel & (lv >= edges[j]) & (lv < edges[j + 1])
        if not m.any(): continue
        Mbin = dM[m].sum()
        idx = rng.choice(np.where(m)[0], per, p=dM[m] / Mbin)
        for ii in idx:
            ph = rng.uniform(0, 2 * np.pi)
            al = np.arctan(np.sqrt((np.tan(np.radians(47.4)) * np.cos(ph)) ** 2 + (np.tan(np.radians(66.5)) * np.sin(ph)) ** 2))
            al += np.radians(rng.normal(0, 5))
            rad = np.cos(ph) * e1 + np.sin(ph) * e2
            pos_b = pimp + xm[ii] * rad * 0.9
            dir_b = np.cos(al) * nax + np.sin(al) * rad
            t0 = tl[ii]
            k = min(int(t0 / (tref[1] - tref[0])), len(tref) - 1)
            Rm = qrot(Qr[k])
            pos_i = Rr[k] + Rm @ pos_b
            vel_i = Vr[k] + Rm @ (v[ii] * dir_b + np.cross(Wr[k], pos_b))
            X0.append(pos_i); V0.append(vel_i); T0.append(t0); W.append(Mbin / per); VL.append(v[ii])
            # particle radius from mass-weighted q=3.7 distribution between 10 um and 3 m
            u = rng.uniform(); smin, smax, pw = 1e-5, 3.0, 0.3
            S.append((smin ** pw + u * (smax ** pw - smin ** pw)) ** (1 / pw))
    return (np.array(X0), np.array(V0), np.array(T0), np.array(W), np.array(S), np.array(VL), Rc, dM.sum())


def run(ref_file="out_reference.json", n=24000, days=20.0, vscale=1.0):
    ref = json.load(open(ref_file))
    X0, V0, T0, W, S, VL, Rc, Mtot = build_launch(ref, n, vscale=vscale)
    rho_g = 2500.0
    betas = 5.7e-4 / (rho_g * S)
    rh, vh = didymos_helio(JD_IMPACT)
    sun = to_orbit_frame(ecl_to_eq(-rh / np.linalg.norm(rh)))
    vh_orb = to_orbit_frame(ecl_to_eq(vh / np.linalg.norm(vh)))
    rhel = np.linalg.norm(rh)
    M2 = ref["M2"]; M1 = P.M_SYS - M2
    prm = np.array([P.G * M1, P.G * M2, ref["J2"], P.DIDY_DEQ / 2, GM_SUN / rhel ** 3, GM_SUN / rhel ** 2])
    tref = np.array(ref["t"]); R = np.array(ref["r"]); V = np.array(ref["v"]); Q = np.array(ref["q"])
    axes_d = np.array([405.0, 405.0, 303.5]); axes_m = np.array(ref["axes_post"])
    rhill = rhel * (P.M_SYS / (3 * 1.98847e30)) ** (1 / 3)
    t0 = time.time()
    fate, tf, xf, vf, vrel = integrate(X0, V0, T0, betas, prm, tref, R, V, Q, tref[1] - tref[0], sun, axes_d, axes_m, days * DAY, rhill)
    print("integrated %d particles in %.1fs" % (len(W), time.time() - t0))
    return dict(X0=X0, V0=V0, T0=T0, W=W, S=S, VL=VL, fate=fate, tf=tf, xf=xf, vf=vf, vrel=vrel, Rc=Rc, Mtot=Mtot,
                sun=sun, vhel_dir=vh_orb, rhel_au=rhel / AU, rhill=rhill)


if __name__ == "__main__":
    rh, vh = didymos_helio(JD_IMPACT)
    print("Didymos r_h = %.4f AU at impact" % (np.linalg.norm(rh) / AU))
