"""Long-term (impact -> Hera arrival, ~1530 d) survival of ejected boulders in the Didymos system.

Uses the 4-year F2BP reference trajectory of Dimorphos (5-min samples), a time-varying solar tide /
radiation pressure from Didymos' heliocentric orbit, and Didymos/Dimorphos collision shapes.
"""
import numpy as np, json, time, sys
from numba import njit, prange
import params as P
from ejecta_sim import (didymos_helio, JD_IMPACT, ecl_to_eq, to_orbit_frame, build_launch, qrot, dimo_state, GM_SUN, AU, DAY)


@njit(cache=True)
def accel_b(x, t, prm, tref, R, V, dtref, suntab, gtab, beta):
    GM1, GM2, J2, R1 = prm[0], prm[1], prm[2], prm[3]
    kd = int(t / DAY)
    if kd >= suntab.shape[0]: kd = suntab.shape[0] - 1
    sun = suntab[kd]; gt = gtab[kd, 0]; gs = gtab[kd, 1]
    rd, vd, k = dimo_state(t, tref, R, V, dtref)
    r2 = x[0] * x[0] + x[1] * x[1] + x[2] * x[2]; r = np.sqrt(r2)
    a = -GM1 * x / (r2 * r)
    zr2 = x[2] * x[2] / r2
    kk = -1.5 * J2 * GM1 * R1 * R1 / (r2 * r2 * r)
    a[0] += kk * x[0] * (1 - 5 * zr2); a[1] += kk * x[1] * (1 - 5 * zr2); a[2] += kk * x[2] * (3 - 5 * zr2)
    d = x - rd; d2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2; dd = np.sqrt(d2)
    a += -GM2 * d / (d2 * dd)
    rr = np.sqrt(rd[0] ** 2 + rd[1] ** 2 + rd[2] ** 2)
    a += -GM2 * rd / rr ** 3
    xs = x[0] * sun[0] + x[1] * sun[1] + x[2] * sun[2]
    a += gt * (3 * xs * sun - x) - gs * beta * sun
    return a


@njit(parallel=True, cache=True)
def integrate_b(X0, V0, T0, betas, prm, tref, R, V, Q, dtref, suntab, gtab, rhtab, axes_d, axes_m, tend, snap_t):
    n = X0.shape[0]; ns = snap_t.shape[0]
    fate = np.zeros(n, np.int64); tf = np.zeros(n)
    snaps = np.full((n, ns, 6), np.nan)
    GM1, GM2 = prm[0], prm[1]
    for i in prange(n):
        x = X0[i].copy(); v = V0[i].copy(); t = T0[i]; f = 0; js = 0
        while js < ns and snap_t[js] < t: js += 1
        while t < tend:
            rd, vd, k = dimo_state(t, tref, R, V, dtref)
            d = x - rd; dd = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
            r = np.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2)
            vr = v - vd; vrm = np.sqrt(vr[0] ** 2 + vr[1] ** 2 + vr[2] ** 2) + 1e-9
            vm = np.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) + 1e-9
            dt = min(0.04 * dd / vrm, 0.04 * r / vm, 0.01 * np.sqrt(dd ** 3 / GM2), 0.008 * np.sqrt(r ** 3 / GM1))
            if dt < 0.01: dt = 0.01
            if dt > 1800.0: dt = 1800.0
            if js < ns and t + dt > snap_t[js]:
                dt = max(snap_t[js] - t, 0.01)
            b = betas[i]
            k1v = accel_b(x, t, prm, tref, R, V, dtref, suntab, gtab, b); k1x = v
            k2v = accel_b(x + 0.5 * dt * k1x, t + 0.5 * dt, prm, tref, R, V, dtref, suntab, gtab, b); k2x = v + 0.5 * dt * k1v
            k3v = accel_b(x + 0.5 * dt * k2x, t + 0.5 * dt, prm, tref, R, V, dtref, suntab, gtab, b); k3x = v + 0.5 * dt * k2v
            k4v = accel_b(x + dt * k3x, t + dt, prm, tref, R, V, dtref, suntab, gtab, b); k4x = v + dt * k3v
            x = x + dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
            v = v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
            t += dt
            if js < ns and abs(t - snap_t[js]) < 0.02:
                snaps[i, js, 0:3] = x; snaps[i, js, 3:6] = v; js += 1
            if (x[0] ** 2 + x[1] ** 2) / axes_d[0] ** 2 + x[2] ** 2 / axes_d[2] ** 2 < 1.0:
                f = 2; break
            rd, vd, k = dimo_state(t, tref, R, V, dtref)
            Rm = qrot(Q[k]); d = x - rd
            db0 = Rm[0, 0] * d[0] + Rm[1, 0] * d[1] + Rm[2, 0] * d[2]
            db1 = Rm[0, 1] * d[0] + Rm[1, 1] * d[1] + Rm[2, 1] * d[2]
            db2 = Rm[0, 2] * d[0] + Rm[1, 2] * d[1] + Rm[2, 2] * d[2]
            if t - T0[i] > 60.0 and (db0 / axes_m[0]) ** 2 + (db1 / axes_m[1]) ** 2 + (db2 / axes_m[2]) ** 2 < 1.0:
                f = 1; break
            kd = int(t / DAY)
            if kd >= rhtab.shape[0]: kd = rhtab.shape[0] - 1
            if np.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2) > rhtab[kd]:
                f = 3; break
        fate[i] = f; tf[i] = t
    return fate, tf, snaps


def run(n=6000, days=1530.0, vscale=1.1, seed=7):
    ref = json.load(open("out_reference.json"))
    t_all = np.load("ref_t.npy"); tr = np.load("ref_tr.npy")
    if t_all[-1] < days * DAY:
        days = t_all[-1] / DAY - 0.1
    X0, V0, T0, W, S, VL, Rc, Mtot = build_launch(ref, n * 3, vscale=vscale, seed=seed)
    # keep only the slow end (< 2 m/s) where long-lived bound boulders come from; record weights
    m = VL < 2.0
    frac_slow = W[m].sum() / W.sum()
    idx = np.where(m)[0]
    rng = np.random.default_rng(seed)
    idx = rng.choice(idx, min(n, len(idx)), replace=False)
    X0, V0, T0, W, VL = X0[idx], V0[idx], T0[idx], W[idx], VL[idx]
    S = np.full(len(idx), 1.0)          # boulders: radiation pressure negligible
    betas = 5.7e-4 / (2500.0 * S)
    ndays = int(days) + 2
    suntab = np.zeros((ndays, 3)); gtab = np.zeros((ndays, 2)); rhtab = np.zeros(ndays)
    for kd in range(ndays):
        rh, vh = didymos_helio(JD_IMPACT + kd)
        rr = np.linalg.norm(rh)
        suntab[kd] = to_orbit_frame(ecl_to_eq(-rh / rr))
        gtab[kd] = [GM_SUN / rr ** 3, GM_SUN / rr ** 2]
        rhtab[kd] = rr * (P.M_SYS / (3 * 1.98847e30)) ** (1 / 3)
    M2 = ref["M2"]; M1 = P.M_SYS - M2
    prm = np.array([P.G * M1, P.G * M2, ref["J2"], P.DIDY_DEQ / 2])
    snap_days = np.array([30, 100, 200, 365, 500, 730, 1000, 1200, 1400, 1460, 1499])
    snap_days = snap_days[snap_days < days]
    t0 = time.time()
    fate, tf, snaps = integrate_b(X0, V0, T0, betas, prm, t_all, tr[:, 0:3].copy(), tr[:, 3:6].copy(), tr[:, 6:10].copy(),
                                  t_all[1] - t_all[0], suntab, gtab, rhtab, np.array([405.0, 405.0, 303.5]),
                                  np.array(ref["axes_post"]), days * DAY, snap_days * DAY)
    print("boulders: %d integrated %.0f d in %.0fs" % (len(W), days, time.time() - t0))
    np.savez("out_boulders.npz", X0=X0, V0=V0, T0=T0, W=W, VL=VL, fate=fate, tf=tf, snaps=snaps, snap_days=snap_days,
             frac_slow=frac_slow, days=days)
    alive = fate == 0
    print("surviving to day %.0f: %d of %d (%.2f%% by number, %.2f%% by mass weight); fates:" % (
        days, alive.sum(), len(W), 100 * alive.mean(), 100 * W[alive].sum() / W.sum()),
        {k: int((fate == k).sum()) for k in range(4)})
    if alive.any():
        dist = np.linalg.norm(snaps[alive, -1, 0:3], axis=1)
        print("survivor distances at last snapshot (km): median %.2f, 90%% %.2f, max %.2f" % (np.median(dist) / 1e3, np.percentile(dist, 90) / 1e3, dist.max() / 1e3))
    # survival curve
    life = tf - T0
    curve = {int(dd): float(((life > dd * DAY) | alive).mean()) for dd in [1, 10, 30, 100, 365, 730, 1000, 1460]}
    print("survival fraction vs days:", curve)
    return curve


if __name__ == "__main__":
    run(n=int(sys.argv[1]) if len(sys.argv) > 1 else 6000)
