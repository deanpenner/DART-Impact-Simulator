// DART vs Dimorphos — real images beside the physics recreation
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const SKILL = process.env.PPTX_SKILL_DIR || ".";  // folder containing scripts/apply_theme.js
const { applyTheme } = require(SKILL + "/scripts/apply_theme.js");
const IMG = __dirname + "/img/";
const D = JSON.parse(fs.readFileSync(__dirname + "/../web/data.json", "utf8"));
const EJ = JSON.parse(fs.readFileSync(__dirname + "/../sim/out_ejecta_40000_30_1.1_summary.json", "utf8"));
const HF = JSON.parse(fs.readFileSync(__dirname + "/../sim/out_hera_fit.json", "utf8"));
const HC = JSON.parse(fs.readFileSync(__dirname + "/../sim/out_hera_compare.json", "utf8"));
const SIM_URL = "https://claude.ai/artifact/CYU8bW3DJaHqUKU5Wg6aaB";

const THEME = {
  name: "DART Recreation",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "07090D", lt1: "F2F0EB", dk2: "151B24", lt2: "A3ACB6",
    accent1: "FF5A43", accent2: "D9C7A7", accent3: "6AA9E0", accent4: "7CC49A",
    accent5: "8A929C", accent6: "2A323D", hlink: "6AA9E0", folHlink: "A3ACB6",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "DART vs Dimorphos: real images and a physics recreation";
pres.author = "Prepared with Claude";
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.55;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE", background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: 6.6, h: 2.2, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.35, w: 6.4, h: 1.6, fontSize: 18, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "COMPARE", background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.32, w: W - 2 * M, h: 0.75, fontSize: 32, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "credit", type: "body", x: M, y: H - 0.48, w: W - 2 * M - 0.8, h: 0.3, fontSize: 10, color: C.background2, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.5, y: H - 0.48, w: 0.5, h: 0.3, fontSize: 10, color: C.background2, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.32, w: W - 2 * M, h: 0.75, fontSize: 32, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "credit", type: "body", x: M, y: H - 0.48, w: W - 2 * M - 0.8, h: 0.3, fontSize: 10, color: C.background2, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.5, y: H - 0.48, w: 0.5, h: 0.3, fontSize: 10, color: C.background2, align: "right" },
});

// ---------- helpers ----------
function pill(slide, text, x, y, kind) {
  const fill = kind === "real" ? C.accent2 : kind === "sim" ? C.accent3 : C.accent1;
  slide.addText(text, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, x, y, w: Math.min(5.9, 0.3 + text.length * 0.085), h: 0.34,
    fill: { color: fill }, color: C.text1, fontSize: 12, bold: true, margin: [0, 8, 0, 8], valign: "middle", isTextBox: true, objectName: "tag " + kind });
}
function img(slide, file, x, y, w, h, alt) {
  slide.addImage({ path: IMG + file, x, y, w, h, sizing: { type: "contain", w, h }, altText: alt, objectName: alt.slice(0, 40) });
}
function note(slide, text, x, y, w, h, size = 14) {
  slide.addText(text, { x, y, w, h, fontSize: size, color: C.background1, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 6 });
}
function bullets(slide, items, x, y, w, h, size = 14) {
  slide.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { x, y, w, h, fontSize: size, color: C.background1, valign: "top", margin: 0, paraSpaceAfter: 8, isTextBox: true });
}
// side-by-side comparison: real left, sim right, captions under pills
function compare(title, credit, real, sim, caption, notes, section) {
  const s = pres.addSlide({ masterName: "COMPARE", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(credit, { placeholder: "credit" });
  const top = 1.35, ih = caption ? 4.55 : 5.3, iw = (W - 2 * M - 0.4) / 2;
  pill(s, real.tag, M, top, "real");
  pill(s, sim.tag, M + iw + 0.4, top, "sim");
  img(s, real.file, M, top + 0.5, iw, ih, "Real: " + real.tag);
  img(s, sim.file, M + iw + 0.4, top + 0.5, iw, ih, "Simulation: " + sim.tag);
  if (caption) note(s, caption, M, top + 0.6 + ih + 0.1, W - 2 * M, 0.75, 14);
  if (notes) s.addNotes(notes);
  return s;
}
const fmt = (v, d = 1) => v.toFixed(d);

// ================= 1. Title =================
pres.addSection({ title: "Overview" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Overview" });
s.addText("DART vs Dimorphos: real images and a physics recreation", { placeholder: "title" });
s.addText("NASA's 2022 impact, as seen by DART, LICIACube, Hubble, SOAR and ESA's Hera in November 2026, set beside a simulation built from the published measurements", { placeholder: "body" });
img(s, "r_hera_pair.jpg", 7.55, 0.75, 5.2, 5.2, "Hera AFC image of Didymos and Dimorphos, Nov 2026");
pill(s, "Real · Hera AFC, 7 Nov 2026", 7.55, 6.1, "real");
s.addNotes("Title. Image: ESA Hera Asteroid Framing Camera, 7 November 2026. The flattened face of Dimorphos (top left) is the DART impact site.");

// ================= 2. The event in numbers =================
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Overview" });
s.addText("A 579 kg spacecraft shortened a moon's orbit by 33 minutes", { placeholder: "title" });
s.addText("Measured: Daly 2023, Naidu 2024, Makadia 2026. Modelled: this simulation (Housen–Holsapple ejecta + full two-body dynamics)", { placeholder: "credit" });
const stats = [
  ["10.9 GJ", "Impact energy: 579.4 kg at 6.145 km/s, 23:14:24 UTC on 26 Sep 2022", "meas"],
  ["−33.25 min", "Orbit period change: 11 h 55 m to 11 h 22 m", "meas"],
  ["β ≈ 2", "Momentum enhancement. The ejecta recoil doubled DART's push. Model: 1.92", "meas"],
  ["2.7 × 10⁹ kg", "Dimorphos mass, from the 2026 heliocentric measurement (ρ ≈ 1,540 kg/m³)", "meas"],
  ["1.0 × 10⁷ kg", "Ejecta that escaped the system in the model, 0.38% of Dimorphos", "model"],
  ["11%", "Share of Dimorphos's volume displaced by the crater and reshaping (model; SPH studies find ≈13%)", "model"],
];
stats.forEach(([big, lab, kind], i) => {
  const col = i % 3, row = Math.floor(i / 3), cw = (W - 2 * M - 0.6) / 3, x = M + col * (cw + 0.3), y = 1.45 + row * 2.75;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: 2.45, rectRadius: 0.08, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: "stat card " + i });
  s.addText(big, { x: x + 0.3, y: y + 0.25, w: cw - 0.6, h: 0.95, fontSize: 44, bold: true, color: kind === "meas" ? C.accent2 : C.accent3, margin: 0, valign: "middle", isTextBox: true });
  s.addText(lab, { x: x + 0.3, y: y + 1.25, w: cw - 0.6, h: 1.0, fontSize: 14, color: C.background1, margin: 0, valign: "top", isTextBox: true });
});
s.addNotes("Sand-coloured figures are measured; blue figures come from the simulation. Sources: Daly et al. 2023 (impact), Naidu et al. 2024 (period), Makadia et al. 2026 (mass, beta).");

// ================= 3-5. DRACO approach =================
pres.addSection({ title: "Approach" });
compare("T−2.5 min: DART's camera finds the pair",
  "Real: NASA/Johns Hopkins APL (DART DRACO). Simulation: DRACO's 0.29° field of view at T−150 s, cropped and rolled to match the frame",
  { tag: "Real · DART DRACO", file: "r_draco_pair.jpg" }, { tag: "Simulation · T−150 s, 920 km out", file: "s_draco_pair_matched.jpg" },
  "Dimorphos (centre) is DART's target. Didymos, at 780 m across, sits 1.19 km away. Both bodies are lit by the Sun from the same direction as on the day, computed from Didymos's orbit at impact.",
  "The simulation places DART on its reconstructed velocity vector (Cheng et al. 2023) and renders through a 0.29° camera. The roll of the image is arbitrary and was matched by rotation.", "Approach");
compare("T−11 s: the whole of Dimorphos in one frame",
  "Real: NASA/Johns Hopkins APL. Simulation: pre-impact shape 177 × 174 × 116 m with procedural boulders (illustrative)",
  { tag: "Real · DRACO, last full-body frame", file: "r_draco_full.jpg" }, { tag: "Simulation · DRACO view, T−11 s", file: "s_draco_m11.jpg" },
  "The model uses the published size and oblate shape (a/b = 1.06, b/c = 1.47), with an albedo of about 0.15. The boulder field is procedural, not mapped from the images.",
  null, "Approach");
compare("T−2 s: a rubble pile at the aim point",
  "Real: NASA/Johns Hopkins APL (penultimate DRACO image). Simulation: high-resolution patch around the impact site",
  { tag: "Real · DRACO, about 2 s before impact", file: "r_draco_surface.jpg" }, { tag: "Simulation · DRACO view, T−2.2 s", file: "s_draco_m2.jpg" },
  "The real surface is packed with angular boulders. The model's metre-scale rubble is procedural texture, so this is the least faithful comparison in the deck.",
  null, "Approach");

// ================= 6-8. Ejecta =================
pres.addSection({ title: "Ejecta" });
compare("T+2.7 min: LICIACube flies past the plume",
  "Real: ASI/NASA (LICIACube LUKE, processed composite). Simulation: 24,000 ejecta tracers, Housen–Holsapple speeds, observed 95° × 133° cone",
  { tag: "Real · LICIACube LUKE", file: "r_lice.jpg" }, { tag: "Simulation · LICIACube view, T+160 s", file: "s_lice_160.jpg" },
  "Both show the ejecta cone opening away from the impact, with Dimorphos at its apex. The real plume is filamentary. The model's scaling law gives a smooth cone, so the filaments are a known limitation.",
  "LICIACube's closest approach was 58.6 km at T+167 s. Tracers are sampled evenly in launch speed (1 cm/s to 1.5 km/s); mass weights come from the scaling law.", "Ejecta");

s = pres.addSlide({ masterName: "COMPARE", sectionTitle: "Ejecta" });
s.addText("The first hours, seen from Earth", { placeholder: "title" });
s.addText("Real: NASA, ESA, CSA, J.-Y. Li (PSI), A. Pagan (STScI) — weic2215b. Simulation: camera along the Earth–Didymos line (phase angle 52°), 1,000 km field", { placeholder: "credit" });
pill(s, "Real · Hubble, +22 min, +5 h, +8.2 h", M, 1.35, "real");
img(s, "r_hubble3.jpg", M, 1.8, W - 2 * M, 2.25, "Real: Hubble images 22 min, 5 h and 8.2 h after impact");
pill(s, "Simulation · same times and viewpoint", M, 4.2, "sim");
img(s, "strip_sim_hst.jpg", M, 4.65, W - 2 * M, 2.25, "Simulation: ejecta at the same three times");
s.addNotes("Hubble resolves about 2 km per pixel here, so it sees the ejecta as a fan around a point source. The simulated fan widens and rotates the same way as fast ejecta stream out and slow ejecta are bent by the binary's gravity. Hubble estimated about 900,000 kg of dust in the cone at 2 hours.");

compare("Two days on: radiation pressure makes a tail",
  "Real: CTIO/NOIRLab/SOAR/NSF/AURA/T. Kareta (Lowell Obs.), M. Knight (USNA) — noirlab2223a. Simulation: Earth viewpoint, T+2 days",
  { tag: "Real · SOAR telescope, 28 Sep 2022", file: "r_soar.jpg" }, { tag: "Simulation · from Earth, T+2 days", file: "s_earth_2d.jpg" },
  "Sunlight pushes the finest grains away from the Sun at up to about 0.5 mm/s². In the model that stretches a tail more than 10,000 km long within two days, as SOAR recorded.",
  "Dust particles carry a radiation-pressure parameter beta_rad = 5.7e-4 / (rho s). Once outside the 70 km Hill sphere they are propagated with radiation pressure only.", "Ejecta");

// ================= 9-13. Hera =================
pres.addSection({ title: "Hera, Nov 2026" });
compare("Four years later: Hera finds the flattened face",
  "Real: ESA/Hera AFC, 7 Nov 2026 (CC BY-SA 3.0 IGO). Simulation: same distance (29 km) and AFC field of view (5.5°), viewed from the south",
  { tag: "Real · Hera AFC, 7 Nov 2026", file: "r_hera_pair.jpg" }, { tag: "Simulation · T+1,503 days", file: "s_hera_pair.jpg" },
  "Hera found a crater the size of a stadium spanning the struck face, with the rest of Dimorphos unchanged. The model's crater was sized independently, from the post-impact shape measured on Earth (next slide).",
  "Dimorphos's attitude in the simulation at this moment is one realisation of chaotic motion. It is not a prediction of the exact orientation Hera saw.", "Hera, Nov 2026");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Hera, Nov 2026" });
s.addText("The crater in the model came from the orbit, not the pictures", { placeholder: "title" });
s.addText("Real: ESA/Hera AFC vs DART DRACO (CC BY-SA 3.0 IGO). Simulation: voxel mass model of Dimorphos, 1 m resolution", { placeholder: "credit" });
pill(s, "Real · DRACO 2022 vs Hera AFC 2026", M, 1.35, "real");
img(s, "r_hera_prepost.jpg", M, 1.8, 6.0, 3.4, "Real: before and after comparison from DART and Hera");
pill(s, "Simulation · crater face, T+1,503 days", 7.0, 1.35, "sim");
img(s, "s_hera_crater.jpg", 7.0, 1.8, 5.78, 3.4, "Simulation: flattened crater face of Dimorphos");
bullets(s, [
  "Lightcurves and mutual events showed Dimorphos went from oblate (a/b = 1.06) to elongated (a/b = 1.31). The model cuts the struck face flat and solves for the depth that reproduces 1.31: 32.5 m.",
  "That one fit predicts the rest. The flat facet is 143 × 92 m, about as wide as the body (Hera: \"extends across the entire width\"), and 11.4% of the volume is displaced (SPH studies: ≈13%).",
  "It also predicts b/c = 1.17 (measured 1.2 ± 0.2). The point-source scaling law gives a 78 m transient crater; on a 150 m body it spans most of the face.",
], M, 5.45, W - 2 * M, 1.5, 14);
s.addNotes("Pre-impact Dimorphos: equivalent ellipsoid with a/b = 1.06, b/c = 1.47 and volume 1.74e6 m3. Material that doesn't escape is redeposited as a blanket thinning away from the crater (Raducan et al. 2026: more than 8 m near the depression, tens of cm at the antipode).");

s = pres.addSlide({ masterName: "COMPARE", sectionTitle: "Hera, Nov 2026" });
s.addText("13 Nov 2026: two hours of Dimorphos's orbit, frame by frame", { placeholder: "title" });
s.addText("Real: ESA/Hera AFC, 14:36–16:46 UTC, 66 frames at 2-min cadence, 2.7 m/px (frames shown 40 min apart). Simulation: same scale, viewed from the south", { placeholder: "credit" });
pill(s, "Real · Hera AFC, 14:36 / 15:16 / 15:56 / 16:36 UTC", M, 1.35, "real");
img(s, "strip_real_seq.jpg", M, 1.78, 8.0, 1.97, "Real: four Hera frames 40 minutes apart");
pill(s, "Simulation · same 40-min steps", M, 3.95, "sim");
img(s, "strip_sim_seq.jpg", M, 4.38, 8.0, 1.97, "Simulation: four frames 40 minutes apart");
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.85, y: 1.35, w: W - M - 8.85, h: 5.0, rectRadius: 0.08, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: "measurement card" });
s.addText([
  { text: "Measured from Hera's frames", options: { bold: true, fontSize: 16, color: C.accent2, breakLine: true } },
  { text: `Dimorphos's long axis turned ${Math.abs(HF.pa_rate).toFixed(0)}°/h on the sky, close to its orbital motion, so on average it still faces Didymos.`, options: { bullet: true, breakLine: true } },
  { text: `Its outline's elongation fell from ${HF.ratio_start.toFixed(2)} to ${HF.ratio_end.toFixed(2)} in two hours.`, options: { bullet: true, breakLine: true } },
  { text: "Model, same 2-h windows", options: { bold: true, fontSize: 16, color: C.accent3, breakLine: true } },
  { text: `Long axis drifts a median ${HC.tumbling.drift_p50.toFixed(0)}°/h from the Didymos line (observed ${Math.abs(HC.observed.rate_rel).toFixed(0)}°/h). Elongation changes by a median ${HC.tumbling.ratio_change_p50.toFixed(2)} (observed ${(HF.ratio_start - HF.ratio_end).toFixed(2)}).`, options: { bullet: true, breakLine: true } },
  { text: "A two-hour arc can't separate tumbling from locked rotation by itself. ESA's tumbling finding rests on longer sequences.", options: { bullet: true } },
], { x: 9.1, y: 1.55, w: W - M - 9.35, h: 4.6, fontSize: 13, color: C.background1, valign: "top", margin: 0, paraSpaceAfter: 7, isTextBox: true });
s.addNotes("Method: each GIF frame was thresholded and segmented. Didymos and Dimorphos centroids give the orbital position. The second moments of Dimorphos's silhouette give its position angle and axis ratio. The 66 distinct frames were identified by image change (the GIF repeats frames) and spaced 2 minutes apart, which matches the timestamps.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Hera, Nov 2026" });
s.addText("Spin: from tidally locked to chaotic", { placeholder: "title" });
s.addText("Simulation: reference run (25 m impact offset), equivalent spin period 2π/|ω| per day, min–max band. Initial state measured (synchronous, 11.92 h)", { placeholder: "credit" });
const rm = (k) => D.ref.daily.map((d, i, a) => { const w = a.slice(Math.max(0, i - 7), i + 8); return w.reduce((t, r) => t + r[k], 0) / w.length; });
const sMin = rm(1), sMed = rm(2), sMax = rm(3);
const daily = D.ref.daily.map((d, i) => [d[0], sMin[i], sMed[i], sMax[i]]).filter((d, i) => i % 7 === 0);
const lab = daily.map(d => (d[0] % 365 < 7 ? `Year ${Math.round(d[0] / 365)}` : ""));
lab[0] = "Impact";
s.addChart(pres.charts.LINE, [
  { name: "Fastest (min period)", labels: lab, values: daily.map(d => Math.max(4, 11.9215 / d[3])) },
  { name: "Daily median", labels: lab, values: daily.map(d => 11.9215 / d[2]) },
  { name: "Slowest (max period)", labels: lab, values: daily.map(d => Math.min(24, 11.9215 / d[1])) },
], { x: M, y: 1.35, w: 7.6, h: 5.45, chartColors: [HEX.accent3, HEX.lt1, HEX.accent2], lineSize: 1.25, lineDataSymbol: "none",
  showTitle: true, title: "Dimorphos equivalent spin period, hours (15-day running mean of daily min, median, max)", titleColor: HEX.lt1, titleFontSize: 14, titleFontFace: "+mn-lt",
  showLegend: true, legendPos: "b", legendColor: HEX.lt2, legendFontSize: 11, legendFontFace: "+mn-lt",
  catAxisLabelColor: HEX.lt2, valAxisLabelColor: HEX.lt2, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFrequency: 1, valAxisMinVal: 4, valAxisMaxVal: 24, valGridLine: { color: HEX.accent6, size: 0.5 }, catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, plotArea: { fill: { color: HEX.dk2 } } });
const SH = D.spin_hera;
const spinStats = [
  ["11.92 h", "before: locked, long axis toward Didymos", C.accent2],
  [`${SH.period_equiv_h_p05.toFixed(1)}–${SH.period_equiv_h_p95.toFixed(1)} h`, `at Hera's arrival (5–95%), median ${SH.period_equiv_h_med.toFixed(1)} h`, C.accent3],
  ["≈ 1 flip a day", `short axis turns over; long axis stays within ±${SH.long_axis_max_deg.toFixed(0)}° of Didymos`, C.accent3],
  ["10–29 h", "Lyapunov e-folding time: attitude can't be forecast more than a day or two ahead", C.accent3],
];
spinStats.forEach(([big, lab2, col], i) => {
  const y = 1.4 + i * 1.36;
  s.addText(big, { x: 8.55, y, w: 4.25, h: 0.6, fontSize: 28, bold: true, color: col, margin: 0, valign: "middle", isTextBox: true });
  s.addText(lab2, { x: 8.55, y: y + 0.6, w: 4.25, h: 0.62, fontSize: 13, color: C.background1, margin: 0, valign: "top", isTextBox: true });
});
s.addNotes("Mechanism: the off-centre impact (about 25 m) delivered an angular impulse of roughly 20% of Dimorphos's spin angular momentum, and the new elongated shape made rolling about the long axis unstable (the 'barrel' instability). In 6 of 8 offset directions at 25 m, the model tumbles at least 68% of the time at Hera's arrival; across all 17 geometries tested, 8 do. Hera reports Dimorphos 'tumbling wildly'.");

compare("Boulders still circling four years later",
  "Real: ESA/Hera Hyperscout H long exposure, 3 Nov 2026 (CC BY-SA 3.0 IGO). Simulation: survivors of 20,000 slow boulders integrated for 1,499 days",
  { tag: "Real · Hera Hyperscout H, long exposure", file: "r_hera_boulders.jpg" }, { tag: "Simulation · boulder survivors, 30° view", file: "s_hera_boulders.jpg" },
  `In the model ${(100 * D.boulders.survival_curve["1460"]).toFixed(2)}% of slow boulders survive four years, at a median ${D.boulders.dist_km_median.toFixed(0)} km from the pair (10% within ${D.boulders.dist_km_p10.toFixed(0)} km). Scaled to the number of metre-sized blocks ejected, that is tens to hundreds of boulders. Hera reports hundreds, some 7–10 km out.`,
  "Boulder dynamics include Didymos gravity plus J2, the moving and tumbling Dimorphos, and the solar tide along Didymos's real heliocentric orbit. Escape is counted beyond the Hill radius (70–150 km depending on distance from the Sun).", "Hera, Nov 2026");

// ================= 14-16. Numbers =================
pres.addSection({ title: "Numbers" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Numbers" });
s.addText("Before and after the impact", { placeholder: "title" });
s.addText("Measured: Naidu 2024, Richardson 2024, Makadia 2026, Ďurech 2026. * Modelled in this simulation", { placeholder: "credit" });
const newMass = D.params.M2 - EJ["mass_escaped system"] - EJ["mass_hit Didymos"];
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt2, fill: { color: HEX.dk1 } } });
const row = (a, b, c) => [{ text: a }, { text: b, options: { align: "right" } }, { text: c, options: { align: "right" } }];
s.addTable([
  [hdr("Quantity"), { text: "Before", options: { bold: true, color: HEX.lt2, align: "right", fill: { color: HEX.dk1 } } }, { text: "After", options: { bold: true, color: HEX.lt2, align: "right", fill: { color: HEX.dk1 } } }],
  row("Orbit period", "11.9215 h", "11.3674 h"),
  row("Separation from Didymos", "1,189 m", "1,152 m"),
  row("Orbital eccentricity", "≈ 0", "0.027"),
  row("Dimorphos mass", "2.70 × 10⁹ kg", `${(newMass / 1e9).toFixed(3)} × 10⁹ kg *`),
  row("Dimorphos shape a/b, b/c", "1.06, 1.47", "1.31, 1.17 *"),
  row("Dimorphos spin", "11.92 h, locked", `chaotic, ${SH.period_equiv_h_p05.toFixed(1)}–${SH.period_equiv_h_p95.toFixed(1)} h *`),
  row("Didymos spin", "2.2603891 h", "2.260440 h (+0.18 s)"),
  row("Heliocentric speed change", "—", "−11.7 µm/s"),
], { x: M, y: 1.4, w: 7.7, colW: [3.2, 2.0, 2.5], fontSize: 14, color: HEX.lt1, fill: { color: HEX.dk2 }, border: { type: "solid", pt: 0.5, color: HEX.accent6 }, rowH: 0.5, margin: [0.03, 0.1, 0.03, 0.1], valign: "middle" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.75, y: 1.4, w: W - M - 8.75, h: 4.5, rectRadius: 0.08, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: "mass card" });
s.addText([
  { text: "Mass removed", options: { bold: true, fontSize: 18, color: C.accent3, breakLine: true } },
  { text: `${(EJ["mass_escaped system"] / 1e7).toFixed(2)} × 10⁷ kg left the system and ${(EJ["mass_hit Didymos"] / 1e6).toFixed(1)} × 10⁶ kg landed on Didymos: 0.56% of Dimorphos.`, options: { breakLine: true } },
  { text: `Another ${(EJ["mass_still orbiting at day 30"] / 1e6).toFixed(1)} × 10⁶ kg was still in orbit at day 30. Most of it leaves or lands later, so the total loss is 0.6–0.8%.`, options: { breakLine: true } },
  { text: "Observed lower limits: 0.85–2.2 × 10⁷ kg (LICIACube, ground telescopes).", options: { color: C.accent2 } },
], { x: 9.0, y: 1.6, w: W - M - 9.25, h: 4.1, fontSize: 14, color: C.background1, valign: "top", margin: 0, paraSpaceAfter: 10, isTextBox: true });
s.addNotes("New mass equals the 2.70e9 kg pre-impact mass (Makadia et al. 2026) minus the simulated ejecta that escaped or landed on Didymos within 30 days. Hera's radio-science and Juventas data, due from early 2027, should measure the mass directly to better than 0.1%.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Numbers" });
s.addText("The model reproduces what was measured", { placeholder: "title" });
s.addText("Fitted rows constrain the model; every other row is an independent prediction. Measured values: Naidu 2024, Richardson 2024, Makadia 2026, Song 2026, Raducan 2026", { placeholder: "credit" });
const R2 = D.ref;
const cmpRows = [
  ["Post-impact period", "11.377 ± 0.004 h", `${R2.P30.toFixed(4)} h`, "fitted"],
  ["Apsidal precession", "6.7 ± 0.2 °/day", `${R2.prec30.toFixed(2)} °/day`, "fitted"],
  ["Momentum enhancement β", "2.1 ± 0.3", D.params.beta.toFixed(2), "fitted"],
  ["Eccentricity", "0.0274 ± 0.0015", R2.e30.toFixed(4), "predicted"],
  ["Separation after", "1,152 ± 18 m", `${Math.round(R2.a30).toLocaleString("en-US")} m`, "predicted"],
  ["Heliocentric Δv", "−11.7 ± 1.3 µm/s", `${EJ.dV_helio_alongtrack_um_s.toFixed(1)} µm/s`, "predicted"],
  ["Escaping momentum fraction κ", "0.95", EJ.kappa_escape.toFixed(3), "predicted"],
  ["Transient crater radius", "32–48 m", `${EJ.crater_R_transient.toFixed(0)} m`, "predicted"],
  ["Dimorphos b/c after", "1.2 ± 0.2", "1.17", "predicted"],
  ["Volume displaced", "≈13% (SPH)", "11.4%", "predicted"],
];
const th = (t, al) => ({ text: t, options: { bold: true, color: HEX.lt2, fill: { color: HEX.dk1 }, align: al || "left" } });
s.addTable([[th("Quantity"), th("Measured", "right"), th("Model", "right"), th("Role")]].concat(cmpRows.map(r => [
  { text: r[0] }, { text: r[1], options: { align: "right" } }, { text: r[2], options: { align: "right", bold: true, color: HEX.accent3 } },
  { text: r[3], options: { color: r[3] === "fitted" ? HEX.lt2 : HEX.accent4 } }])),
  { x: M, y: 1.4, w: W - 2 * M, colW: [4.4, 3.3, 2.6, 1.93], fontSize: 14, color: HEX.lt1, fill: { color: HEX.dk2 }, border: { type: "solid", pt: 0.5, color: HEX.accent6 }, rowH: 0.47, margin: [0.03, 0.1, 0.03, 0.1], valign: "middle" });
s.addNotes("The orbit model was fitted to three numbers: the post-impact period, the precession rate and beta (via the ejecta launch speeds). The heliocentric velocity change, escaping-momentum fraction, eccentricity, separation, crater size and post-impact b/c were not tuned, so they serve as tests.");

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Numbers" });
s.addText("Two-thirds of the ejecta fell back onto Dimorphos", { placeholder: "title" });
s.addText("Simulation: 40,000 mass-weighted tracers, 30 days, launch speeds from Housen–Holsapple sand-like scaling ×1.1 (calibrated to β)", { placeholder: "credit" });
const fates = [["Fell back on Dimorphos", EJ["mass_re-accreted on Dimorphos"]], ["Escaped the system", EJ["mass_escaped system"]], ["Still orbiting at day 30", EJ["mass_still orbiting at day 30"]], ["Hit Didymos", EJ["mass_hit Didymos"]]];
s.addChart(pres.charts.BAR, [{ name: "Mass (10⁶ kg)", labels: fates.map(f => f[0]), values: fates.map(f => +(f[1] / 1e6).toFixed(1)) }], {
  x: M, y: 1.4, w: 7.6, h: 5.4, barDir: "bar", chartColors: [HEX.accent3], showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.lt1, dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt",
  dataLabelFormatCode: "0.0", showTitle: true, title: "Ejecta mass by fate (10⁶ kg)", titleColor: HEX.lt1, titleFontSize: 14, titleFontFace: "+mn-lt", showLegend: false,
  catAxisLabelColor: HEX.lt1, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", valAxisLabelColor: HEX.lt2, valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt",
  valGridLine: { color: HEX.accent6, size: 0.5 }, catGridLine: { style: "none" }, catAxisOrientation: "maxMin", valAxisLineShow: false, plotArea: { fill: { color: HEX.dk2 } } });
bullets(s, [
  `${(EJ.M_excavated_HH / 1e7).toFixed(1)} × 10⁷ kg launched from a ${(2 * EJ.crater_R_transient).toFixed(0)} m transient crater.`,
  `Re-accretion takes a median of ${EJ.reaccretion_time_median_h.toFixed(1)} h, but 10% of it takes more than ${EJ.reaccretion_time_p90_h.toFixed(0)} h.`,
  `Escaping ejecta left at a median ${EJ.median_launch_speed_escaped.toFixed(0)} m/s and carried ${(100 * EJ.kappa_escape).toFixed(0)}% of the along-track ejecta momentum. That's why β nearly doubles the push.`,
  `${(EJ["mass_hit Didymos"] / 1e6).toFixed(1)} × 10⁶ kg struck Didymos, matching the small fresh craters Hera sees there. That spins Didymos up by 0.016 s, though it actually slowed by 0.18 s, so about 5 mm of equatorial bulging is needed.`,
], 8.5, 1.5, W - M - 8.5, 5.3, 14);
s.addNotes("Masses are weighted by the scaling-law mass in each launch-speed bin. The Didymos spin result compares the angular momentum and moment of inertia added by the ejecta that landed there with Ďurech et al. 2026's measured +0.18 s.");

// ================= 17-18. Method & sources =================
pres.addSection({ title: "Method" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("How the recreation works", { placeholder: "title" });
s.addText("Interactive 3D version: " + SIM_URL, { placeholder: "credit" });
const steps = [
  ["Impact", "DART's reconstructed velocity vector and the published ejecta direction give the momentum transfer, M Δv = m U + m(β − 1)(Ê·U)Ê."],
  ["Binary dynamics", "Full two-body model: Didymos as a point mass plus J2, Dimorphos as a rigid body with its full inertia tensor, gravity-gradient torque, RK4. Energy is conserved to 10⁻¹²."],
  ["Reshaping", "The crater flattening is solved from the measured post-impact elongation. The displaced mass is redeposited, and the new inertia carries into the dynamics."],
  ["Ejecta", "Housen–Holsapple scaling for a cohesionless, sand-like target. Tracers move under both bodies, the solar tide and radiation pressure."],
  ["Hera check", "Positions and silhouettes measured in 66 AFC frames and compared with the same 2-hour windows in the model."],
];
steps.forEach(([h1, t1], i) => {
  const y = 1.4 + i * 1.05;
  s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.05, w: 0.55, h: 0.55, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "step " + (i + 1) });
  s.addText(String(i + 1), { x: M, y: y + 0.05, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addText([{ text: h1 + "  ", options: { bold: true, color: C.accent2 } }, { text: t1 }], { x: M + 0.8, y, w: 7.0, h: 0.95, fontSize: 14, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.8, y: 1.4, w: W - M - 8.8, h: 5.15, rectRadius: 0.08, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: "caveats card" });
s.addText([
  { text: "Not modelled", options: { bold: true, fontSize: 16, color: C.accent1, breakLine: true } },
  { text: "The slow −26 s period drift over the first weeks", options: { bullet: true, breakLine: true } },
  { text: "Didymos's own irregular shape and torques", options: { bullet: true, breakLine: true } },
  { text: "Boulder-to-boulder collisions; filamentary plume structure", options: { bullet: true, breakLine: true } },
  { text: "Surface textures and boulder placement are illustrative. Only the overall shapes and the crater come from data", options: { bullet: true, breakLine: true } },
  { text: "Chaos: the exact attitude at any moment is one realisation, so compare statistics, not snapshots", options: { bullet: true } },
], { x: 9.05, y: 1.6, w: W - M - 9.3, h: 4.8, fontSize: 13, color: C.background1, valign: "top", margin: 0, paraSpaceAfter: 8, isTextBox: true });

s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("Image credits and sources", { placeholder: "title" });
s.addText("ESA images are CC BY-SA 3.0 IGO. NASA images are public domain. Hubble/Webb, NOIRLab and ASI images are used with credit for non-commercial education", { placeholder: "credit" });
const credits = [
  "DART DRACO images: NASA/Johns Hopkins APL",
  "LICIACube LUKE: ASI/NASA (via the Planetary Society image library)",
  "Hubble/Webb weic2215b: NASA, ESA, CSA, J.-Y. Li (PSI), A. Pagan (STScI)",
  "SOAR noirlab2223a: CTIO/NOIRLab/SOAR/NSF/AURA/T. Kareta, M. Knight",
  "Hera AFC, Hyperscout H, TIRI: ESA (25 Nov 2026 release)",
];
const papers = [
  "Daly et al. 2023, Nature: impact reconstruction",
  "Cheng et al. 2023, Nature: momentum transfer",
  "Thomas et al. 2023, Nature: period change",
  "Naidu et al. 2024, PSJ: post-impact orbit and shape",
  "Richardson et al. 2024, PSJ: dynamical state",
  "Makadia et al. 2026, Sci. Adv.: heliocentric deflection and mass",
  "Song et al. 2026; Raducan et al. 2024, 2026: ejecta and reshaping",
  "Ďurech et al. 2026: Didymos spin change",
  "Housen & Holsapple 2011, Icarus: ejecta scaling",
];
s.addText("Images", { x: M, y: 1.4, w: 5.8, h: 0.4, fontSize: 18, bold: true, color: C.accent2, margin: 0, isTextBox: true });
bullets(s, credits, M, 1.9, 5.8, 4.8, 14);
s.addText("Data and methods", { x: 6.9, y: 1.4, w: 5.9, h: 0.4, fontSize: 18, bold: true, color: C.accent3, margin: 0, isTextBox: true });
bullets(s, papers, 6.9, 1.9, 5.9, 4.8, 14);

(async () => {
  await pres.writeFile({ fileName: __dirname + "/DART_real_vs_simulation.pptx" });
  await applyTheme(__dirname + "/DART_real_vs_simulation.pptx", THEME);
  console.log("written");
})();
