"""Dimorphos pre/post-impact mass models (voxel), constrained by Hera's first images.

Pre-impact: dynamically-equivalent ellipsoid, a/b=1.06, b/c=1.47, V=1.74e6 m^3 (Daly 2023/2024).
Body frame at impact (synchronous lock): x = radial (away from Didymos), y = along-track (leading face),
z = orbit normal.

Post-impact (Hera, Nov 2026): the struck face is flattened by a crater that spans the full width;
the rest of the surface shows no major change. Model: remove the cap beyond a plane normal to the
crater axis (ejecta axis E), redeposit the non-escaping fraction as a blanket whose thickness decays
with angular distance from the crater (Raducan et al. 2026: >8 m near the depression, tens of cm at
the antipode). The cut depth is solved so that the dynamically-equivalent a/b matches the post-impact
value derived from ground-based lightcurves and mutual-event timing (Naidu et al. 2024: 1.306+/-0.012).
"""
import json
import numpy as np
from scipy.optimize import brentq
from params import *

H = 1.0  # voxel size (m)


def pre_axes():
    ab, bc, V = DIMO_AB_PRE, DIMO_BC_PRE, DIMO_VOL
    c = (V * 3 / (4 * np.pi) / (ab * bc * bc)) ** (1 / 3)
    b = bc * c
    a = ab * b
    return np.array([a, b, c])


AX = pre_axes()
L = 110
g = np.arange(-L, L + H, H) + 0.5 * H
X, Y, Z = np.meshgrid(g, g, g[np.abs(g) < 80], indexing="ij")
INSIDE = (X / AX[0]) ** 2 + (Y / AX[1]) ** 2 + (Z / AX[2]) ** 2 <= 1.0


def to_body(v):
    """EME vector -> body frame at impact (x radial, y along-track, z normal)."""
    return np.array([v @ E_R, v @ E_T, v @ POLE])


D_IN = to_body(U_VEC) / np.linalg.norm(U_VEC)      # incoming direction
E_B = to_body(E_HAT)                                 # ejecta axis (points out of crater)


def surface_point(direction, offset_vec=np.zeros(3)):
    """Where a ray travelling along `direction` through point offset_vec first meets the ellipsoid."""
    d = direction / np.linalg.norm(direction)
    p0 = offset_vec - 400 * d
    A = np.sum((d / AX) ** 2); B = 2 * np.sum(p0 * d / AX ** 2); C = np.sum((p0 / AX) ** 2) - 1
    t = (-B - np.sqrt(B * B - 4 * A * C)) / (2 * A)
    return p0 + t * d


IMPACT_PT = surface_point(D_IN)


def mass_props(mask_or_density):
    w = mask_or_density.astype(np.float64)
    m = w.sum() * H ** 3
    cx, cy, cz = (np.sum(w * X), np.sum(w * Y), np.sum(w * Z))
    com = np.array([cx, cy, cz]) * H ** 3 / m
    x, y, z = X - com[0], Y - com[1], Z - com[2]
    I = np.zeros((3, 3))
    I[0, 0] = np.sum(w * (y * y + z * z)); I[1, 1] = np.sum(w * (x * x + z * z)); I[2, 2] = np.sum(w * (x * x + y * y))
    I[0, 1] = I[1, 0] = -np.sum(w * x * y); I[0, 2] = I[2, 0] = -np.sum(w * x * z); I[1, 2] = I[2, 1] = -np.sum(w * y * z)
    I *= H ** 3  # per unit density
    ev, R = np.linalg.eigh(I)
    # equivalent ellipsoid (same volume-weighted mass, unit density)
    a2 = 5 / (2 * m) * (ev[1] + ev[2] - ev[0]); b2 = 5 / (2 * m) * (ev[0] + ev[2] - ev[1]); c2 = 5 / (2 * m) * (ev[0] + ev[1] - ev[2])
    axes = np.sqrt([a2, b2, c2])
    return dict(V=m, com=com, I=I, I_principal=ev, R=R, axes=axes, ab=axes[0] / axes[1], bc=axes[1] / axes[2])


def post_model(cut_depth, f_escape=0.01, theta0_deg=43.0, return_grid=False):
    """cut_depth: depth (m) of the flattening plane below the original surface at the crater centre."""
    n = E_B / np.linalg.norm(E_B)
    plane_d = IMPACT_PT @ n - cut_depth          # keep points with x.n <= plane_d
    s = X * n[0] + Y * n[1] + Z * n[2]
    removed = INSIDE & (s > plane_d)
    kept = INSIDE & ~removed
    Vrem = removed.sum() * H ** 3
    Vdep = Vrem * (1 - f_escape)
    # ejecta blanket: shell just outside the kept body's surface, thickness t(theta)
    # angular distance from crater axis measured from body centre
    r = np.sqrt(X ** 2 + Y ** 2 + Z ** 2) + 1e-9
    cos_th = (X * n[0] + Y * n[1] + Z * n[2]) / r
    th = np.degrees(np.arccos(np.clip(cos_th, -1, 1)))
    # distance outside ellipsoid surface (approximate, radial)
    rho_e = np.sqrt((X / AX[0]) ** 2 + (Y / AX[1]) ** 2 + (Z / AX[2]) ** 2)
    r_surf = r / np.maximum(rho_e, 1e-9)
    above = r - r_surf                              # >0 outside ellipsoid
    # crater floor region: blanket starts on the cut plane where inside the removed region
    shape_t = np.exp(-np.maximum(th - 25.0, 0) / theta0_deg)
    # normalise thickness amplitude so deposited volume = Vdep
    shell_band = (above > 0) & (above < 30) & (s <= plane_d + 0.5)
    def vol_for(t0):
        return np.sum(shell_band & (above < t0 * shape_t)) * H ** 3
    t0 = brentq(lambda t: vol_for(t) - Vdep, 0.01, 29.0, xtol=0.05)
    blanket = shell_band & (above < t0 * shape_t)
    body = kept | blanket
    mp = mass_props(body)
    # crater facet geometry: intersection of plane with original ellipsoid
    on_plane = INSIDE & (np.abs(s - plane_d) < 0.5 * H)
    pts = np.stack([X[on_plane], Y[on_plane], Z[on_plane]], 1)
    # facet extent along two in-plane directions
    tmp = np.array([0, 0, 1.0]); e1 = np.cross(n, tmp); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    w1 = np.ptp(pts @ e1); w2 = np.ptp(pts @ e2)
    mp.update(dict(cut_depth=cut_depth, V_removed=Vrem, frac_removed=Vrem / INSIDE.sum(), blanket_t0=t0,
                   blanket_max=t0, blanket_antipode=t0 * np.exp(-(180 - 25) / theta0_deg),
                   facet_width_1=w1, facet_width_2=w2))
    if return_grid:
        mp["grid"] = body
    return mp


def run():
    pre = mass_props(INSIDE)
    out = {"pre_axes_ellipsoid": AX.tolist(), "pre_volume_voxel": pre["V"], "pre_ab": pre["ab"], "pre_bc": pre["bc"],
           "impact_point_body": IMPACT_PT.tolist(), "incoming_dir_body": D_IN.tolist(), "E_body": E_B.tolist()}
    scan = []
    for d in [5, 10, 15, 20, 25, 30, 35, 40]:
        mp = post_model(d)
        scan.append(dict(cut=d, ab=mp["ab"], bc=mp["bc"], frac=mp["frac_removed"], w1=mp["facet_width_1"], w2=mp["facet_width_2"],
                         com=mp["com"].tolist()))
        print(scan[-1])
    out["scan"] = scan
    target = DIMO_AB_POST
    f = lambda d: post_model(d)["ab"] - target
    dsol = brentq(f, 5, 40, xtol=0.1)
    best = post_model(dsol)
    out["best"] = {k: (v.tolist() if isinstance(v, np.ndarray) else float(v)) for k, v in best.items()}
    # bracket the Naidu uncertainty a/b 1.306 +/- 0.012
    out["cut_lo"] = brentq(lambda d: post_model(d)["ab"] - (target - 0.012), 5, 40, xtol=0.2)
    out["cut_hi"] = brentq(lambda d: post_model(d)["ab"] - (target + 0.012), 5, 40, xtol=0.2)
    print(json.dumps(out["best"], indent=1))
    print("cut range", out["cut_lo"], out["cut_hi"])
    return out


if __name__ == "__main__":
    res = run()
    json.dump(res, open("out_shapes.json", "w"), indent=1)
