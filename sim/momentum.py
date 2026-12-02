"""Momentum transfer: beta from the measured along-track velocity change and Dimorphos mass.

beta definition (Cheng et al. 2023, eq. 1):  M dV = m U + m (beta-1) (E.U) E
"""
import json
import numpy as np
from params import *

rng = np.random.default_rng(42)


def orbit_frame(v):
    """Components of a vector along (radial, along-track, normal)."""
    return np.array([v @ E_R, v @ E_T, v @ POLE])


def beta_from_dvT(M, dvT, E=E_HAT, U=U_VEC, m=M_DART):
    return 1.0 + ((M / m) * dvT - (U @ E_T)) / ((E @ U) * (E @ E_T))


def dv_vector(M, beta, E=E_HAT, U=U_VEC, m=M_DART):
    return (m / M) * (U + (beta - 1.0) * (E @ U) * E)


def random_cone(axis, half_angle_deg, n):
    """Uniform directions within a cone of given half-angle around axis."""
    axis = axis / np.linalg.norm(axis)
    tmp = np.array([1.0, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(axis, tmp); e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    cmin = np.cos(np.radians(half_angle_deg))
    c = rng.uniform(cmin, 1.0, n)
    s = np.sqrt(1 - c * c)
    ph = rng.uniform(0, 2 * np.pi, n)
    return (c[:, None] * axis + s[:, None] * (np.cos(ph)[:, None] * e1 + np.sin(ph)[:, None] * e2))


def run(n=200000):
    out = {}
    out["U_orbit_frame_kms"] = (orbit_frame(U_VEC) / 1e3).tolist()
    out["E_orbit_frame"] = orbit_frame(E_HAT).tolist()
    out["angle_minusU_to_eT_deg"] = float(np.degrees(np.arccos(-(U_VEC @ E_T) / np.linalg.norm(U_VEC))))
    out["angle_E_to_minusU_deg"] = float(np.degrees(np.arccos(-(U_VEC @ E_HAT) / np.linalg.norm(U_VEC))))
    out["impactor_momentum"] = float(M_DART * np.linalg.norm(U_VEC))
    out["impactor_KE_GJ"] = float(0.5 * M_DART * (U_VEC @ U_VEC) / 1e9)

    cases = {}
    # Monte Carlo over mass and dV_T (and E direction within +/-15 deg like Cheng 2023)
    for label, Mmu, Msd in [("Makadia2026 mass 2.7e9", 2.7e9, 0.4e9),
                            ("Song2026 density 1435", DIMO_RHO_SONG * DIMO_VOL, 0.1 * DIMO_RHO_SONG * DIMO_VOL),
                            ("Pre-Hera assumption rho=2400", 2400 * DIMO_VOL, 300 * DIMO_VOL)]:
        M = rng.normal(Mmu, Msd, n)
        dvT = rng.normal(DV_T_NAIDU, 0.06e-3, n)
        Es = random_cone(E_HAT, 15.0, n)
        b = 1.0 + ((M / M_DART) * dvT - (U_VEC @ E_T)) / ((Es @ U_VEC) * (Es @ E_T))
        dvR = np.array([dv_vector(Mi, bi, Ei) @ E_R for Mi, bi, Ei in zip(M[:2000], b[:2000], Es[:2000])])
        dvN = np.array([dv_vector(Mi, bi, Ei) @ POLE for Mi, bi, Ei in zip(M[:2000], b[:2000], Es[:2000])])
        cases[label] = {
            "M_mean": float(Mmu),
            "beta_median": float(np.median(b)),
            "beta_16": float(np.percentile(b, 16)), "beta_84": float(np.percentile(b, 84)),
            "dvR_mm_s_median": float(np.median(dvR) * 1e3),
            "dvN_mm_s_median": float(np.median(dvN) * 1e3),
            "ejecta_momentum_median": float(np.median((b - 1) * M_DART * np.abs(Es @ U_VEC))),
        }
    out["beta_cases"] = cases

    # nominal
    Mn = DIMO_M_MAKADIA
    bn = beta_from_dvT(Mn, DV_T_NAIDU)
    dv = dv_vector(Mn, bn)
    out["nominal"] = {"M": Mn, "beta": float(bn), "dv_RTN_mm_s": (orbit_frame(dv) * 1e3).tolist(),
                      "dv_vec_eme": dv.tolist(), "ejecta_momentum": float((bn - 1) * M_DART * abs(E_HAT @ U_VEC))}
    # cross-check vs Cheng 2023 at 2400 kg/m3 with their own dvT and their ellipsoid volume (177x174x116)
    Vc = 4 / 3 * np.pi * 88.5 * 87 * 58
    out["check_cheng2400"] = float(beta_from_dvT(2400 * Vc, DV_T_CHENG))
    return out


if __name__ == "__main__":
    res = run()
    json.dump(res, open("out_momentum.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
