# DART Impact Simulator

A physics recreation of NASA's DART impact on Dimorphos (26 Sep 2022). It is built from published measurements and checked against images from DART, LICIACube, Hubble, SOAR and ESA's Hera (Nov 2026).

## What's here

| Folder | Contents |
|---|---|
| `sim/` | Python physics model and its result summaries (`out_*.json`) |
| `web/` | Interactive 3D page (`index.html` + `data.json`, Three.js r128 from a CDN), with real mission photos in `photos/` (credits and sources are listed in `index.html`) |
| `analysis/` | Measurements of Dimorphos in Hera's 13 Nov 2026 AFC frames |
| `deck/` | PowerPoint comparing real images with simulation views, plus its generator |

## The model

- **Impact:** DART's reconstructed velocity vector and the published ejecta direction give the momentum transfer, `M Δv = m U + m(β − 1)(Ê·U)Ê` (`momentum.py`).
- **Reshaping:** a 1 m voxel model of Dimorphos. The struck face is cut flat to the depth that reproduces the post-impact elongation a/b = 1.306 (`shapes.py`).
- **Binary dynamics:** a full two-body model. Didymos is a point mass plus J2. Dimorphos is a rigid body with its full inertia tensor and gravity-gradient torque. Integration is RK4, accelerated with numba (`f2bp.py`, `binary_run.py`, `experiment.py`).
- **Ejecta:** Housen–Holsapple scaling for a sand-like target. The particles move under both bodies' gravity, the solar tide and radiation pressure (`ejecta_scaling.py`, `ejecta_sim.py`, `ej_analyze.py`).
- **Boulders:** long-term survival from the impact to Hera's arrival (`boulders.py`).

### Key results

| | Measured | Model |
|---|---|---|
| Post-impact period | 11.377 ± 0.004 h | 11.3770 h (fitted) |
| Momentum enhancement β (M = 2.7 × 10⁹ kg) | 2.1 ± 0.3 | 1.92 (fitted) |
| Heliocentric Δv | −11.7 ± 1.3 µm/s | −11.6 µm/s |
| Eccentricity | 0.0274 ± 0.0015 | 0.0269 |
| Dimorphos b/c after | 1.2 ± 0.2 | 1.17 |
| Ejecta escaping the system | ≥ 0.85–2.2 × 10⁷ kg | 1.03 × 10⁷ kg |
| Dimorphos spin at Hera | chaotic tumbling | chaotic, 8.0–16.7 h equivalent period |

## Running it

```bash
pip install numpy scipy numba pillow
cd sim
python momentum.py && python shapes.py && python export_shapes_table.py
python experiment.py      # 17 impact geometries, 4-year runs (~10 min)
python reference.py       # reference run -> ref_t.npy / ref_tr.npy
python make_ref.py && python ej_run.py 40000 30 1.1 && python ej_analyze.py out_ejecta_40000_30_1.1.npz
python boulders.py 20000
python lyap_late.py && python export_web.py   # writes ../web/data.json
```

Large intermediate outputs (`*.npy`, `*.npz`) aren't committed. The scripts regenerate them.

To view the 3D page, serve `web/` over HTTP (for example `python -m http.server` inside `web/`) and open `index.html`.

The deck generator (`deck/build.js`) needs `pptxgenjs`, the image assets in `deck/img/` (not committed; see the image credits in the deck), and the `apply_theme.js` helper from the PPTX skill, set with `PPTX_SKILL_DIR`.

## Not modelled

- The slow −26 s period drift in the first weeks.
- Didymos's non-axisymmetric shape.
- Boulder–boulder collisions and the filamentary structure of the plume.
- Surface textures in the 3D view are procedural.

## Main sources

Daly et al. 2023; Cheng et al. 2023; Thomas et al. 2023 (Nature) · Naidu et al. 2024; Richardson et al. 2024 (PSJ) · Makadia et al. 2026 (Sci. Adv.) · Song et al. 2026; Raducan et al. 2024, 2026 · Ďurech et al. 2026 · Housen & Holsapple 2011 · ESA Hera release, 25 Nov 2026.
