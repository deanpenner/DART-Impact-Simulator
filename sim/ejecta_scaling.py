"""Housen & Holsapple (2011) point-source ejecta scaling for the DART impact.

Gives crater size, ejecta mass-velocity distribution and momentum enhancement beta as a function of
target scaling class and cohesion. Used to (1) cross-check the crater size Hera sees, and (2) seed the
ejecta particle simulation with physically-scaled launch speeds and masses.
"""
import numpy as np
from params import *

# HH2011 Table 3 (sand-like and glass-bead-like porous granular targets)
CLASSES = {
    "sand (mu=0.41)": dict(mu=0.41, nu=0.4, k=0.3, C1=0.55, H1=0.59, H2=0.4, n1=1.2, n2=1.3, p=0.3),
    "glass beads (mu=0.45)": dict(mu=0.45, nu=0.4, k=0.5, C1=1.0, H1=0.8, H2=0.4, n1=1.2, n2=1.3, p=0.3),
}

DELTA = 1000.0                                   # effective impactor density (low-density spacecraft)
A_IMP = (3 * M_DART / (4 * np.pi * DELTA)) ** (1 / 3)
U = V_DART
U_NORMAL = V_DART * np.cos(np.radians(17.0))     # ~17 deg from local surface normal (impact-site slope)


def crater_radius(c, rho, g, Y):
    """Gravity- and strength-regime radii (HH2011 eqs. 18-19), smoothly combined."""
    mu, nu, H1, H2 = c["mu"], c["nu"], c["H1"], c["H2"]
    Rg = H1 * (rho / DELTA) ** ((2 + mu - 6 * nu) / (3 * (2 + mu))) * (g * A_IMP / U_NORMAL ** 2) ** (-mu / (2 + mu)) * A_IMP
    if Y <= 0:
        return Rg
    Rs = H2 * (rho / DELTA) ** ((1 - 3 * nu) / 3) * (Y / (rho * U_NORMAL ** 2)) ** (-mu / 2) * A_IMP
    q = (2 + mu) / mu
    return (Rg ** (-q) + Rs ** (-q)) ** (-1 / q)


def ejecta_distribution(c, R, rho, nbin=400):
    """Return launch distance x, speed v(x), mass in each bin dM (kg)."""
    mu, nu, k, C1, n1, n2, p = c["mu"], c["nu"], c["k"], c["C1"], c["n1"], c["n2"], c["p"]
    x = np.geomspace(n1 * A_IMP, n2 * R * 0.999, nbin + 1)
    xm = np.sqrt(x[1:] * x[:-1])
    v = C1 * U_NORMAL * (xm / A_IMP * (rho / DELTA) ** nu) ** (-1 / mu) * (1 - xm / (n2 * R)) ** p
    M = k * rho * (x ** 3 - (n1 * A_IMP) ** 3)
    dM = np.diff(M)
    tl = mu / (1 + mu) * xm / v                    # launch time (from x ~ t^(mu/(1+mu)))
    return xm, v, dM, tl


def cone_axial_factor(half1=47.4, half2=66.5, n=3600):
    ph = np.linspace(0, 2 * np.pi, n, endpoint=False)
    a = np.arctan(np.sqrt((np.tan(np.radians(half1)) * np.cos(ph)) ** 2 + (np.tan(np.radians(half2)) * np.sin(ph)) ** 2))
    return np.mean(np.cos(a))


def beta_from(c, R, rho, v_esc, cone=None):
    cone = cone_axial_factor() if cone is None else cone
    xm, v, dM, tl = ejecta_distribution(c, R, rho)
    esc = v > v_esc
    P = np.sum(dM[esc] * v[esc]) * cone
    return 1 + P / (M_DART * U), dict(M_total=dM.sum(), M_esc=dM[esc].sum(), P=P)


def survey(rho=1552.0, g=2.7e-5):
    out = {}
    for name, c in CLASSES.items():
        rows = []
        for Y in [0.0, 1.0, 5.0, 10.0, 50.0, 100.0, 500.0]:
            R = crater_radius(c, rho, g, Y)
            b, d = beta_from(c, R, rho, v_esc=0.06)
            rows.append(dict(Y=Y, R=R, beta=b, M_total=d["M_total"], M_esc=d["M_esc"]))
        out[name] = rows
    return out


if __name__ == "__main__":
    import json
    print("impactor eq. radius %.3f m, cone axial factor %.3f" % (A_IMP, cone_axial_factor()))
    s = survey()
    for k, rows in s.items():
        print(k)
        for r in rows:
            print("  Y=%6.1f Pa  R=%6.1f m  D=%6.1f m  beta=%5.2f  M_ej=%.3g kg  M(>6cm/s)=%.3g kg" % (r["Y"], r["R"], 2 * r["R"], r["beta"], r["M_total"], r["M_esc"]))
    json.dump(s, open("out_scaling.json", "w"), indent=1)
