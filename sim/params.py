"""Literature parameters for the DART impact on Dimorphos (values + 1-sigma + source).

All vectors are in Earth Mean Equator J2000 (EME J2000), as published by Cheng et al. 2023.
"""
import numpy as np

G = 6.67430e-11

# ---------------- DART impactor (Daly et al. 2023, Nature 616, 443) ----------------
M_DART = 579.4            # kg  (+/-0.7)
V_DART = 6.1449e3         # m/s (+/-0.3)
T_IMPACT_UTC = "2022-09-26T23:14:24.183Z"
U_VEC = np.array([3.57399, -4.64106, -1.85622]) * 1e3      # m/s, Cheng et al. 2023 table
E_HAT = np.array([-0.72410, 0.65198, 0.22495])             # net ejecta momentum dir, Cheng 2023
E_T = np.array([-0.689282, 0.716645, 0.106350])            # Dimorphos orbital velocity dir, Cheng 2023
E_HAT /= np.linalg.norm(E_HAT); E_T /= np.linalg.norm(E_T)
IMPACT_OFFSET = 25.0      # m, impact point offset from centre of figure (Daly 2023; Richardson 2024)

# Orbit pole, ecliptic lon/lat (Thomas et al. 2023 Ext. Data Table 3)
POLE_ECL_DEG = (313.3, -79.3)
_eps = np.radians(23.4392911)
_l, _b = np.radians(POLE_ECL_DEG[0]), np.radians(POLE_ECL_DEG[1])
_x, _y, _z = np.cos(_b) * np.cos(_l), np.cos(_b) * np.sin(_l), np.sin(_b)
POLE = np.array([_x, _y * np.cos(_eps) - _z * np.sin(_eps), _y * np.sin(_eps) + _z * np.cos(_eps)])
# make e_T exactly orthogonal to the pole (they agree to 0.1 deg)
POLE = POLE - (POLE @ E_T) * E_T
POLE /= np.linalg.norm(POLE)
E_R = np.cross(E_T, POLE)  # radial, Didymos -> Dimorphos

# ---------------- System (Richardson et al. 2024 PSJ 5:182, Table 2) ----------------
M_SYS = 5.3e11            # kg (+/-0.2e11)
P_ORB_PRE_H = 11.921493   # h  (+/-0.000016)
P_ORB_POST_H = 11.3674    # h  (+/-0.0004)  (Naidu et al. 2024: settled value)
P_ORB_POST_INIT_H = 11.377  # h (+/-0.004) immediately after impact (Naidu 2024)
DP_TOTAL_MIN = -33.25     # min (+/-1.5 s) Naidu 2024
DP_TRANSIENT_S = -26.0    # s (+/-16) averaged transient secular drift (Richardson 2024)
A_PRE = 1189.0            # m (+/-17)
A_POST = 1152.0           # m (+/-18)
E_POST = 0.0274           # (+/-0.0015)
PRECESSION_DEG_D = 6.7    # deg/day (+/-0.2)
DV_T_NAIDU = -2.63e-3     # m/s (+/-0.06e-3)
DV_T_CHENG = -2.70e-3     # m/s (+/-0.10e-3)

# ---------------- Didymos ----------------
DIDY_EXTENT = np.array([819.0, 801.0, 607.0])   # m (+/-14) DRACO shape, Richardson 2024
DIDY_DEQ = 730.0          # m (+/-17)
DIDY_RHO_MAKADIA = 2600.0  # kg/m3 (+/-140) Makadia et al. 2026 Sci. Adv.
DIDY_RHO_RICH = 2790.0    # kg/m3 (+/-140) Richardson 2024
DIDY_J2_NAIDU = 0.092     # Naidu 2024 (reference radius not stated in summary)
DIDY_P_PRE_H = 2.2603891  # h (+/-0.0000002) Durech et al. 2026
DIDY_P_POST_H = 2.260440  # h (+/-0.000008) Durech et al. 2026

# ---------------- Dimorphos ----------------
DIMO_EXTENT_PRE = np.array([177.0, 174.0, 116.0])  # m, Daly 2023
DIMO_DEQ = 150.0          # m (+/-2.5) Daly 2024 updated shape
DIMO_VOL = 1.74e6         # m3 (+/-0.087e6) Daly 2024 / Naidu 2024
DIMO_AB_PRE, DIMO_BC_PRE = 1.06, 1.47   # Daly 2023 / Richardson 2024
DIMO_AB_POST, DIMO_BC_POST = 1.306, 1.2  # Naidu 2024 (+/-0.012, +/-0.2)
DIMO_M_MAKADIA = 2.7e9    # kg (+/-0.4e9) Makadia et al. 2026
DIMO_RHO_MAKADIA = 1540.0  # (+/-220)
DIMO_RHO_SONG = 1435.0    # (+112.6/-153.7) Song et al. 2026 arXiv:2611.17649
DIMO_M_DALY = 4.3e9       # kg, inferred assuming rho = 2400 (Daly 2023)

# ---------------- Ejecta observations ----------------
EJECTA_CONE_FULL_DEG = (94.8, 133.0)  # elliptical cone, Richardson 2024 (LUKE + HST)
EJECTA_CONE_HST = 125.0   # deg (+/-10) Li et al. 2023
EJECTA_CONE_LUKE = 140.0  # deg (+/-4) Dotto et al. 2024
EJECTA_MASS_OBS = {
    "Graykowski+2023 (eVscope, lower limit)": (1.3e7, 2.2e7),
    "ALMA (Roth+2023)": (1.3e7, 6.4e7),
    "LICIACube LUKE (Lolachi+2025, lower limit)": (0.85e7, 1.19e7),
    "Hubble boulders (Jewitt+2023)": (5.2e6, 5.2e6),
    "Song+2026 surviving ejecta at T+18.5 d": (0.73e7, 1.44e7),
}

# ---------------- Heliocentric (Makadia et al. 2026) ----------------
DV_HELIO = -11.7e-6       # m/s (+/-1.3e-6)
BETA_HELIO = 2.0          # (+/-0.3)
BETA_DIMO_MAKADIA = 2.1   # (+/-0.3) mutual-orbit along-track
KAPPA_ESC = 0.95          # fraction of along-track ejecta momentum that escaped the system

SECONDS_PER_DAY = 86400.0
