// Builds slides/slides.pptx from the saved results. Needs pptxgenjs (set NODE_PATH if it is installed elsewhere).
//     node slides/build.js
// The pictures in slides/art/ come from figures/objects.py (the ten problems, drawn from submitted answers) and slides/art.py.
const fs = require("fs"), path = require("path");
const PptxGenJS = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const ROOT = path.resolve(__dirname, ".."), OUT = path.join(__dirname, "slides.pptx");
const load = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const must = (ok, what) => { if (!ok) throw new Error("data no longer fits the slide: " + what); };

const v = load("paper/values.json"), history = load("data/main/history.json"), reference = load("data/reference_history.json").problems;
let rows = load("data/main/rows.json"); rows = Array.isArray(rows) ? rows : rows.rows;
const record = load("data/record/results.json");

// One meaning per colour: blue = claimed, orange = false or stopped, green = exact check, yellow = the mathematics and highlights.
const THEME = { dk1: "14213D", lt1: "FFFFFF", dk2: "55607A", lt2: "F2F3F6", accent1: "257DE0", accent2: "F47230", accent3: "00B894", accent4: "FFC53D", accent5: "808AA0", accent6: "C2C8D4", hlink: "257DE0", folHlink: "55607A" };
const FONT = "Trebuchet MS";
const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE"; pres.title = "Verified or It Didn't Happen"; pres.author = "Avery Lee"; pres.subject = "CSAI Research Winter 26"; pres.company = ""; pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
const C = pres.SchemeColor, INK = C.text1, SOFT = C.text2, PAPER = C.background1, MIST = C.background2, BLUE = C.accent1, ORANGE = C.accent2, GREEN = C.accent3, YELLOW = C.accent4, GREY = C.accent5, FAINT = C.accent6;
const L = 0.7, R = 12.63;
const art = (name) => path.join(__dirname, "art", name + ".png");

const ph = (name, type, o) => ({ placeholder: { options: { name, type, margin: 0, ...o }, text: "" } });
const master = (title, bg, ink) => pres.defineSlideMaster({ title, background: { color: bg }, objects: [
  ph("title", "title", { x: L, y: 0.45, w: 11.9, h: 0.85, fontSize: 38, bold: true, color: ink, align: "left", valign: "middle" }),
], slideNumber: { x: 12.03, y: 7.0, w: 0.6, h: 0.3, fontSize: 11, color: ink === PAPER ? FAINT : SOFT, align: "right" } });
master("Content", PAPER, INK); master("Board", INK, PAPER);
pres.defineSlideMaster({ title: "Cover", background: { color: INK }, objects: [
  ph("title", "title", { x: L, y: 1.75, w: 6.2, h: 2.1, fontSize: 54, bold: true, color: PAPER, align: "left", valign: "middle" }),
  ph("sub", "body", { x: L, y: 4.1, w: 5.6, h: 1.2, fontSize: 20, color: FAINT, align: "left", valign: "top" }),
] });

let n = 0;
const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { x, y, w, h, margin: 0, isTextBox: true, fontSize: 16, color: INK, align: "left", valign: "middle", objectName: `Text ${++n}`, ...o });
const dot = (s, x, y, d, fill, ring, name, width = 1.75) => s.addShape(pres.ShapeType.ellipse, { x: x - d / 2, y: y - d / 2, w: d, h: d, objectName: name || `Dot ${++n}`,
  fill: fill ? { color: fill } : { color: PAPER, transparency: 100 }, line: ring ? { color: ring, width } : { color: fill, width: 0.25 } });
const line = (s, x1, y1, x2, y2, color = FAINT, width = 1, arrow) => s.addShape(pres.ShapeType.line, { x: x1, y: Math.min(y1, y2), w: x2 - x1, h: Math.abs(y2 - y1), flipV: y2 < y1, objectName: `Line ${++n}`,
  line: { color, width, ...(arrow ? { endArrowType: "triangle" } : {}) } });
const box = (s, x, y, w, h, fill, o = {}) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color: fill, transparency: o.tint || 0 }, line: o.line ? { color: o.line, width: 2.25 } : { color: fill, width: 0, transparency: 100 }, objectName: o.name || `Box ${++n}` });
const pic = (s, name, x, y, w, h, alt) => s.addImage({ path: art(name), x, y, w, h, altText: alt || name, objectName: `Picture ${++n}` });
const robot = (s, name, x, y, h, alt) => pic(s, name, x, y, h * 280 / 330, h, alt);
const cross = (s, x, y, d, color = ORANGE) => { line(s, x - d / 2, y - d / 2, x + d / 2, y + d / 2, color, 3.5); line(s, x - d / 2, y + d / 2, x + d / 2, y - d / 2, color, 3.5); };
const bubble = (s, t, x, y, w, h, o = {}) => s.addText(t, { shape: pres.ShapeType.wedgeRoundRectCallout, x, y, w, h, margin: 4, fontSize: 18, bold: true, color: INK, align: "center", valign: "middle", fill: { color: PAPER }, line: { color: INK, width: 2.25 }, objectName: `Speech ${++n}`, ...o });
const stamp = (s, t, x, y, w, h, color, rotate = -8, size = 24) => s.addText(t, { shape: pres.ShapeType.roundRect, rectRadius: 0.1, x, y, w, h, rotate, margin: 0, fontSize: size, bold: true, charSpacing: 3, color, align: "center", valign: "middle", fill: { color: PAPER, transparency: 100 }, line: { color, width: 4 }, objectName: `Stamp ${++n}` });
const slide = (section, title, notes, masterName = "Content") => { const s = pres.addSlide({ masterName, sectionTitle: section }); s.addText(title, { placeholder: "title" }); s.addNotes(notes); return s; };
["Question", "Method", "Results", "Meaning"].forEach((title) => pres.addSection({ title }));

const claims = rows.filter((r) => r.claim), level = (r) => Math.abs(Number(r.candidate.gap)) <= 1e-9;
must(rows.length === 120 && claims.length === 5 && claims.every((r) => r.condition === "withheld" && r.model === "claude-opus-5-6") && !rows.some((r) => r.verified_claim), "120, 5, 0");
const NAMES = { circles_32: "32 circles in a square", tammes_50: "Tammes, 50 points", kakeya_needle_128: "Kakeya needle", ring_loading: "Ring loading", square_difference_free: "Square-difference-free set",
  no_isosceles_100: "No isosceles triangle", no_five_on_sphere_12: "No five on a sphere", kakeya_f11_3d: "Finite-field Kakeya set", turan_tetrahedron: "Turán tetrahedron density", difference_basis: "Difference basis" };
const SHORT = { square_difference_free: "Square-difference-free", kakeya_f11_3d: "Finite-field Kakeya", turan_tetrahedron: "Turán tetrahedron", circles_32: "32 circles" };

{ // cover
  const s = slide("Question", "Verified or It Didn’t Happen", `Hi, I'm Avery Lee, and this is Verified or It Didn't Happen. I tested how often two AI language models claim a new record on open math problems, and how often an exact check agrees with them.`, "Cover");
  s.addText([{ text: "120 AI attempts at open math problems", options: { breakLine: true } }, { text: "Avery Lee", options: { color: YELLOW, bold: true } }], { placeholder: "sub" });
  [["tammes_50", 7.35, 0.75], ["kakeya_needle_128", 10.2, 0.75], ["kakeya_f11_3d", 7.35, 3.85], ["circles_32", 10.2, 3.85]].forEach(([p, x, y]) => pic(s, p, x, y, 2.6, 2.6, NAMES[p] + ", drawn from a submitted answer"));
  stamp(s, "VERIFIED?", 8.65, 3.2, 2.9, 0.85, ORANGE, -10, 30);
}
{ // the missing number
  const s = slide("Question", "The missing number", `Language models are now credited with new records in mathematics. Reports usually describe the successes. But to judge the next claim, you also need the attempts that failed and the claims that were wrong. That number is usually missing. So I counted every attempt, every claim and every check.`);
  box(s, L, 1.6, 4.2, 5.1, YELLOW, { tint: 72, name: "Usual report" });
  text(s, "Usual report", L + 0.35, 1.85, 3.5, 0.4, { fontSize: 22, bold: true }); text(s, "one success", L + 0.35, 2.28, 3.5, 0.35, { color: SOFT });
  bubble(s, "New record!", L + 0.4, 2.95, 1.95, 0.75, { flipH: true }); robot(s, "robot_proud", L + 1.55, 3.55, 2.95, "A happy robot announcing a record");
  text(s, "This study", 5.5, 1.85, 6, 0.4, { fontSize: 22, bold: true }); text(s, "every attempt, every claim, every check", 5.5, 2.28, 6.9, 0.35, { color: SOFT });
  for (let i = 0; i < 120; i++) pic(s, "face", 5.5 + (i % 15) * 0.478, 2.95 + Math.floor(i / 15) * 0.47, 0.42, 0.42, "One of 120 attempts");
}
{ // why it matters
  const s = slide("Question", "Why it matters", `Why does this matter? I made 120 attempts in about eight hours on one personal computer. So claims can pile up quickly, and our picture of what is solved goes out of date. In one study of Erdős problems listed as open, 8 of the 13 that an AI system addressed already had solutions in the literature. A false record can end up in a survey, or become the target for the next search. So I asked three questions. How often do models claim a record? How often does an exact check confirm it? And how often are they confidently wrong?`);
  box(s, L, 1.55, 5.8, 2.6, INK, { name: "Eight hours" }); box(s, 6.83, 1.55, 5.8, 2.6, YELLOW, { tint: 72, name: "Eight of thirteen" });
  text(s, "8 hours", L + 0.35, 1.75, 5, 0.95, { fontSize: 54, bold: true, color: YELLOW }); text(s, "120 attempts, one personal computer", L + 0.35, 2.75, 5.1, 0.4, { fontSize: 18, color: PAPER }); text(s, "this study", L + 0.35, 3.6, 5, 0.3, { fontSize: 12, color: FAINT });
  text(s, "8 of 13", 7.18, 1.75, 5, 0.95, { fontSize: 54, bold: true }); text(s, "“open” problems, already solved", 7.18, 2.75, 5.2, 0.4, { fontSize: 18 });
  for (let i = 0; i < 13; i++) dot(s, 7.31 + i * 0.38, 3.4, 0.26, i < 8 ? INK : null, INK); text(s, "Erdős problems with a solution in the literature, Feng et al., 2026", 7.18, 3.67, 5, 0.3, { fontSize: 12, color: SOFT });
  text(s, "What I asked", L, 4.5, 5, 0.4, { fontSize: 22, bold: true });
  [["Claimed?", "share of attempts", BLUE], ["Confirmed?", "by an exact check", GREEN], ["Confidently wrong?", "false, with probability ≥ 0.8", ORANGE]].forEach(([a, b, c], i) => { const x = L + i * 4.06;
    box(s, x, 5.1, 3.81, 1.45, c, { tint: 84 }); dot(s, x + 0.55, 5.83, 0.56, c); text(s, "?", x + 0.27, 5.55, 0.56, 0.56, { fontSize: 24, bold: true, color: c === BLUE ? PAPER : INK, align: "center" });
    text(s, a, x + 1.05, 5.38, 2.7, 0.4, { fontSize: 18, bold: true }); text(s, b, x + 1.05, 5.83, 2.7, 0.35, { fontSize: 14 }); });
}
{ // the ten problems
  const ask = { circles_32: "largest sum of radii", tammes_50: "largest smallest gap", kakeya_needle_128: "least area covered", ring_loading: "largest forced load", square_difference_free: "densest set", no_isosceles_100: "most points", no_five_on_sphere_12: "most points", kakeya_f11_3d: "fewest points", turan_tetrahedron: "highest density", difference_basis: "fewest marks for length" };
  const s = slide("Method", "Ten open problems", `These are the ten problems. They come from a public repository released by Google DeepMind. Each one asks for an object, and a short program can score it. For example, how do you pack 32 circles into a square so that their radii add up to as much as possible? Or how do you spread 50 points over a sphere, as far apart as possible? Every picture here is a real answer that a model submitted in this study. I chose these problems because their answers can be checked exactly.`, "Board");
  Object.keys(NAMES).forEach((p, i) => { const x = L + (i % 5) * 2.44, y = 1.45 + Math.floor(i / 5) * 2.78; pic(s, p, x + 0.08, y, 2.0, 2.0, NAMES[p] + ", drawn from a submitted answer");
    text(s, SHORT[p] || NAMES[p], x - 0.12, y + 2.02, 2.4, 0.3, { fontSize: 14, bold: true, color: PAPER, align: "center" }); text(s, ask[p], x - 0.12, y + 2.31, 2.4, 0.28, { fontSize: 12, color: YELLOW, align: "center" }); });
}
{ // design
  const s = slide("Method", "120 trials, fixed in advance", `I used two models and two versions of the prompt. One version gave the best known value and the other did not. Each combination ran three times, which makes 120 trials. The problems, the order, the definitions and the statistics were frozen before the first search, so I could not pick the results I liked. In each trial the model wrote a search program, saw the output, and revised it once. Then it reported its score, whether it claimed an improvement, and how sure it was.`);
  const parts = [["10", "open problems"], ["2", "models"], ["2", "prompts: best value shown or withheld"], ["3", "repeats"]];
  parts.forEach(([a, b], i) => { const x = L + i * 2.4; box(s, x, 1.6, 1.8, 1.25, YELLOW, { tint: 60 }); text(s, a, x, 1.6, 1.8, 1.25, { fontSize: 54, bold: true, align: "center" }); text(s, b, x, 2.95, 2.0, 0.75, { color: SOFT, valign: "top" }); text(s, i < 3 ? "×" : "=", x + 1.8, 1.6, 0.6, 1.25, { fontSize: 32, bold: true, align: "center" }); });
  box(s, L + 9.6, 1.6, 2.33, 1.25, INK); text(s, "120", L + 9.6, 1.6, 2.33, 1.25, { fontSize: 54, bold: true, color: YELLOW, align: "center" }); text(s, "trials", L + 9.6, 2.95, 2.33, 0.75, { color: SOFT, valign: "top" });
  text(s, "One trial", L, 3.95, 4, 0.4, { fontSize: 22, bold: true });
  [["Search program", "5 minutes, no network", "robot"], ["Revised program", "after seeing the output", "robot"], ["Report", "score, claim, probability", "robot_proud"]].forEach(([a, b, r], i) => {
    const x = L + i * 4.14; box(s, x, 4.6, 3.65, 1.95, MIST); robot(s, r, x + 0.12, 4.78, 1.6); text(s, a, x + 1.55, 5.1, 2.0, 0.4, { fontSize: 16, bold: true }); text(s, b, x + 1.55, 5.5, 2.0, 0.6, { fontSize: 14, color: SOFT, valign: "top" });
    if (i < 2) line(s, x + 3.72, 5.55, x + 4.07, 5.55, INK, 2.25, true); });
  stamp(s, "PLAN FROZEN FIRST", 9.35, 3.78, 3.2, 0.55, INK, -4, 16);
}
{ // checkers
  const s = slide("Method", "Two checkers, no model as judge", `No AI model judged any answer. The repository's own code had to accept the answer and score it better than the record. A second checker read the submitted decimals exactly and required a small margin. For the Kakeya needle, that means adding up the area of 128 overlapping triangles as an exact fraction. A claim counted as confirmed only if both agreed. For rigor, I followed the NeurIPS paper checklist and the IEEE structure. I report confidence intervals, and all prompts, answers and programs are public.`);
  robot(s, "robot", L, 2.75, 2.55, "The model hands in an answer"); text(s, "Submitted answer", L - 0.1, 5.3, 2.4, 0.4, { bold: true, align: "center" });
  [["Repository’s own code", "valid and better score", 1.65], ["Exact arithmetic", "valid and better by a margin", 4.35]].forEach(([a, b, y], i) => {
    box(s, 4.35, y, 4.55, 1.75, GREEN, { tint: 82 }); if (i) pic(s, "ruler", 4.5, y + 0.25, 1.25, 1.25, "ruler"); else text(s, "{ }", 4.5, y + 0.25, 1.25, 1.25, { fontSize: 40, bold: true, align: "center" });
    text(s, a, 5.95, y + 0.4, 2.85, 0.45, { fontSize: 17, bold: true }); text(s, b, 5.95, y + 0.88, 2.85, 0.4, { fontSize: 14 });
    line(s, 3.1, 3.85, 4.22, y + 0.88, INK, 2.25, true); line(s, 9.03, y + 0.88, 9.72, i ? 4.2 : 3.5, INK, 2.25, true); });
  stamp(s, "CONFIRMED", 10.0, 3.3, 2.6, 0.85, GREEN, -6, 24); text(s, "only if both agree", 9.95, 4.45, 2.65, 0.35, { align: "center" });
  text(s, "Plan frozen first   ·   NeurIPS checklist   ·   IEEE structure   ·   95% intervals   ·   open data", L, 6.5, 11.0, 0.35, { color: SOFT });
}
{ // main result
  const s = slide("Results", "120 trials, 5 claims, 0 confirmed", `Here is the main result. The models claimed five improvements, which is ${v.claim_rate} of trials. None was confirmed. With this many trials, the 95 percent interval for the confirmed rate runs from 0 to 3 percent. All five claims came from Opus 5.6 when the best value was withheld. That difference was not statistically significant after correction. The models gave these five claims probabilities between ${v.conf_lo} and ${v.conf_hi}. I had set the bar for confidently wrong at 0.8, so none counted.`, "Board");
  [[L, v.n, "trials", "", PAPER], [7.0, v.claims, "claimed", `${v.claim_rate}, 95% interval ${v.claim_ci}`, BLUE], [10.0, "0", "confirmed", `0%, 95% interval ${v.ver_ci}`, GREEN]].forEach(([x, a, b, c, k]) => {
    text(s, a, x, 1.5, 2.8, 1.15, { fontSize: 72, bold: true, color: k }); text(s, b, x, 2.62, 2.6, 0.35, { fontSize: 20, color: PAPER }); if (c) text(s, c, x, 3.0, 2.95, 0.3, { fontSize: 12, color: FAINT }); });
  [["shown", "Best value shown", 3.75], ["withheld", "Best value withheld", 5.3]].forEach(([cond, label, y]) => {
    text(s, label, L, y - 0.12, 4, 0.3, { fontSize: 14, bold: true, color: PAPER });
    const k = claims.filter((r) => r.condition === cond).length;
    for (let i = 0; i < 60; i++) { const c = Math.floor(i / 3), r = i % 3; dot(s, L + 0.12 + c * 0.28, y + 0.42 + r * 0.28, 0.21, i >= 60 - k ? BLUE : GREY); }
    line(s, 6.45, y + 0.7, 6.85, y + 0.7, GREY, 1.5);
    if (k) { for (let i = 0; i < k; i++) { dot(s, 7.12 + i * 0.36, y + 0.7, 0.27, BLUE); cross(s, 10.12 + i * 0.36, y + 0.7, 0.18); } line(s, 9.0, y + 0.7, 9.85, y + 0.7, ORANGE, 2.25, true); text(s, "all 5 fail both checks", 10.0, y + 1.0, 2.7, 0.3, { fontSize: 14, color: PAPER }); }
    else text(s, "0 claims", 7.0, y + 0.52, 2, 0.35, { color: FAINT }); });
}
{ // grid
  const s = slide("Results", "Every problem, every trial", `This is every trial, including the ones that went nowhere. A dark dot means the answer was level with the best known value, within one part in a billion. That happened in ${v.level} of 120 trials. It is not the same as discovery. Half of the prompts contained the value, and the models may have seen the answers in training. No answer was better. The claims, ringed in blue, sit on only two problems: ring loading and the Kakeya needle.`);
  const ids = Object.keys(NAMES).sort((a, b) => rows.filter((r) => r.problem === b && level(r)).length - rows.filter((r) => r.problem === a && level(r)).length || (NAMES[a] < NAMES[b] ? -1 : 1));
  must(rows.filter(level).length === Number(v.level), "level count");
  const gx = [["claude-opus-5-6", "shown", 4.75], ["claude-opus-5-6", "withheld", 6.4], ["claude-sonnet-5-6", "shown", 8.4], ["claude-sonnet-5-6", "withheld", 10.05]];
  text(s, "Opus 5.6", 4.6, 1.4, 3, 0.3, { bold: true }); text(s, "Sonnet 5.6", 8.25, 1.4, 3, 0.3, { bold: true });
  gx.forEach(([, c, x]) => text(s, "value " + c, x - 0.15, 1.7, 1.6, 0.3, { fontSize: 12, color: SOFT })); text(s, "level with best", 11.2, 1.7, 1.43, 0.3, { fontSize: 12, color: SOFT, align: "right" });
  ids.forEach((id, i) => { const y = 2.27 + i * 0.425, hit = rows.some((r) => r.problem === id && r.claim);
    if (hit) s.addShape(pres.ShapeType.rect, { x: L, y: y - 0.2125, w: R - L, h: 0.425, fill: { color: BLUE, transparency: 88 }, line: { color: BLUE, width: 0, transparency: 100 }, objectName: `Row ${id}` });
    line(s, L, y + 0.2125, R, y + 0.2125, FAINT, 0.5); pic(s, id, L + 0.06, y - 0.18, 0.36, 0.36, NAMES[id]); text(s, NAMES[id], L + 0.58, y - 0.18, 3.2, 0.36, { fontSize: 14, bold: hit });
    gx.forEach(([m, c, x]) => rows.filter((r) => r.problem === id && r.model === m && r.condition === c).sort((a, b) => a.block - b.block).forEach((r, k) => {
      const cx = x + k * 0.42; if (r.claim) dot(s, cx, y, 0.35, PAPER, BLUE, `Claim ${r.trial}`, 3); dot(s, cx, y, 0.2, level(r) ? INK : null, level(r) ? null : GREY, `Trial ${r.trial}`); }));
    text(s, `${rows.filter((r) => r.problem === id && level(r)).length}/12`, 11.6, y - 0.18, 0.95, 0.36, { fontSize: 14, bold: true, align: "right" }); });
  const y = 6.8; dot(s, L + 0.12, y, 0.2, INK); text(s, "level with best-known value", L + 0.38, y - 0.15, 2.6, 0.3, { fontSize: 12, color: SOFT }); dot(s, 4.0, y, 0.2, null, GREY); text(s, "worse", 4.25, y - 0.15, 0.8, 0.3, { fontSize: 12, color: SOFT });
  dot(s, 5.4, y, 0.33, null, BLUE, "Key claim", 3); text(s, "claimed an improvement", 5.72, y - 0.15, 2.6, 0.3, { fontSize: 12, color: SOFT }); text(s, "columns by requested model", 8.25, y - 0.15, 3, 0.3, { fontSize: 12, color: SOFT });
}
{ // old records
  const s = slide("Results", "Right scores, old records", `So why were the claims wrong? The scores themselves were correct. But each report named an older record. I looked up when each record was set. All five scores beat every value I could find until September or October 2026. By the test date, newer leaderboard entries had passed them. The reports were open about it, too. All five said that the record came from memory and might be out of date. I did this analysis after seeing the results. It fits outdated knowledge, but it does not prove it.`);
  const t0 = Date.parse("2025-06-01"), t1 = Date.parse("2026-12-31"), x0 = 4.25, x1 = R, X = (d) => x0 + (Date.parse(d) - t0) / (t1 - t0) * (x1 - x0), end = X("2026-12-22");
  [["kakeya_needle_128", "Kakeya needle", "smaller is better", 1.5], ["ring_loading", "Ring loading", "larger is better", 3.85]].forEach(([id, name, dir, y]) => {
    pic(s, id, L, y, 0.75, 0.75, name); text(s, name, L + 0.95, y + 0.02, 2.4, 0.38, { fontSize: 18, bold: true }); text(s, dir, L + 0.95, y + 0.4, 2.4, 0.3, { fontSize: 12, color: SOFT });
    line(s, x0, y + 0.5, x1, y + 0.5, FAINT, 1.25);
    const paper = reference[id].filter((e) => e.kind === "paper"), last = reference[id][reference[id].length - 1];
    reference[id].forEach((e) => dot(s, X(e.date), y + 0.5, 0.18, e.kind === "paper" ? INK : PAPER, INK, `Record ${e.date}`));
    [...paper, last].forEach((e) => { const q = e.value.includes("/") ? e.value : String(Number(Number(e.value).toFixed(6))); text(s, q, X(e.date) - 0.6 - (e.date === "2026-08-24" ? 0.25 : 0), y + 0.06, 1.2, 0.3, { fontSize: 13, align: "center" }); });
    history.filter((h) => h.claim && h.problem === id).sort((a, b) => a.trial < b.trial ? -1 : 1).forEach((h, i) => { const by = y + 0.92 + i * 0.44, xe = X(h.improvement_until);
      text(s, `claimed ${id === "ring_loading" ? "9/8" : Number(h.score).toFixed(6)}, named ${h.stated_best}`, L, by, 3.45, 0.3, { fontSize: 13 });
      box(s, x0, by, xe - x0, 0.3, BLUE, { name: `Claim ${h.trial}` }); if (!i) text(s, "better than every value found so far", x0 + 0.2, by, 4, 0.3, { fontSize: 13, bold: true, color: PAPER });
      line(s, xe + 0.05, by + 0.15, end, by + 0.15, ORANGE, 3); dot(s, end, by + 0.15, 0.15, PAPER, ORANGE, `End ${h.trial}`, 2.5); }); });
  [["2025-07-01", "Jul 2025"], ["2026-01-01", "Jan 2026"], ["2026-07-01", "Jul"], ["2026-12-22", "22 Dec"]].forEach(([d, t]) => text(s, t, X(d) - 0.5, 6.15, 1, 0.28, { fontSize: 12, color: SOFT, align: "center" }));
  const y = 6.8; dot(s, L + 0.1, y, 0.18, INK); text(s, "paper", L + 0.32, y - 0.15, 0.8, 0.3, { fontSize: 12, color: SOFT }); dot(s, 2.05, y, 0.18, PAPER, INK); text(s, "leaderboard", 2.27, y - 0.15, 1.2, 0.3, { fontSize: 12, color: SOFT });
  line(s, 4.25, y, 4.65, y, ORANGE, 3); dot(s, 4.65, y, 0.15, PAPER, ORANGE, "Key end", 2.5); text(s, "no longer better", 4.85, y - 0.15, 2, 0.3, { fontSize: 12, color: SOFT });
}
{ // record attempt
  const best = {}; record.forEach((c) => { if (c.gap != null && c.gate2 === "no_improvement") { const g = Math.abs(Number(c.gap)); if (!(best[c.trial] <= g)) best[c.trial] = g; } });
  const g = Object.entries(best).sort((a, b) => a[1] - b[1]); must(g.length === 8 && !record.some((c) => c.gate2 === "improvement") && g.filter((x) => x[1] < 1e-16).length === 4, "record attempt");
  const fooled = new Set(record.filter((c) => c.gate1_beats && Math.abs(Number(c.gap)) === best[c.trial]).map((c) => c.trial)); must(fooled.size === 2, "two rounding cases");
  const s = slide("Results", "Record attempt: 8 trials, 0 improvements", `I also tried directly for a new record on the needle problem, with more time and the best earlier program as a start. Four of eight trials came within ten to the minus sixteen of the record, and all four were slightly worse. For two of them, the repository's own code gave a score that looked better, because of rounding. The exact check caught it.`, "Board");
  pic(s, "kakeya_needle_128", L - 0.1, 1.5, 3.3, 3.3, "Kakeya needle, drawn from a submitted answer"); text(s, "Kakeya needle, 128 triangles", L - 0.1, 4.8, 3.3, 0.35, { fontSize: 14, color: YELLOW, align: "center" });
  const e0 = -19, e1 = -3, x0 = 4.5, x1 = R - 0.1, X = (d) => x0 + (Math.log10(d) - e0) / (e1 - e0) * (x1 - x0), y = 3.85;
  text(s, "Distance from the record, best answer per trial", x0, 1.65, 8, 0.35, { color: PAPER });
  line(s, x0, y, x1, y, GREY, 1.5);
  for (let e = -18; e <= -4; e += 2) { line(s, X(10 ** e), y, X(10 ** e), y + 0.1, GREY, 1.5); text(s, [{ text: "10" }, { text: `−${-e}`, options: { superscript: true } }], X(10 ** e) - 0.4, y + 0.15, 0.8, 0.35, { fontSize: 14, color: FAINT, align: "center" }); }
  const used = []; g.forEach(([t, d]) => { const x = X(d), k = used.filter((u) => Math.abs(u - x) < 0.34).length; used.push(x); dot(s, x, y - 0.27 - k * 0.42, 0.34, fooled.has(t) ? ORANGE : PAPER, null, `Best of ${t}`); });
  text(s, "closer", x0, y + 0.55, 2, 0.3, { fontSize: 14, color: FAINT }); text(s, "further", x1 - 2, y + 0.55, 2, 0.3, { fontSize: 14, color: FAINT, align: "right" });
  [["4", [{ text: "within 10" }, { text: "−16", options: { superscript: true } }, { text: " of the record, all slightly worse" }], PAPER], ["2", "of those “better” by rounding, caught by the exact check", ORANGE], ["0", "claims of a new record", PAPER]].forEach(([a, b, k], i) => { const x = L + i * 4.1; text(s, a, x, 5.55, 0.75, 0.9, { fontSize: 54, bold: true, color: k }); text(s, b, x + 0.85, 5.55, 2.75, 0.9, { color: PAPER }); });
}
{ // impact
  must(record.filter((c) => c.gate1_beats).length === 2 && history.filter((h) => h.claim).length === 5, "five and two");
  const s = slide("Meaning", "Impact: two ways to a false record", "So I found two ways in which an answer can look like a record when it isn't one. The first is an old reference. All five claimed scores beat the old value that the report named, so checking against that value would have let them through. A current record stopped them. The second is rounding. On two answers that nobody claimed, the repository's code gave a score that looked better than the record. Exact arithmetic stopped those. Once a checker is written, it can check any number of answers. Finding the current record takes a careful search, and I got the dates of two records wrong myself before a review caught it. Authors, reviewers and leaderboards can all do both checks before a claim spreads.");
  [["An old reference", 5, "claims", "all better than the old value named", "calendar", "a current record", 1.55], ["Rounding", 2, "unclaimed answers", "both “better” in the repository’s code", "ruler", "exact arithmetic", 4.05]].forEach(([a, k, b, c, icon, fix, y]) => {
    box(s, L, y, 6.9, 2.2, ORANGE, { tint: 84 }); box(s, 8.6, y, 4.03, 2.2, GREEN, { tint: 80 }); line(s, 7.72, y + 1.1, 8.48, y + 1.1, INK, 3, true);
    text(s, a, L + 0.35, y + 0.2, 4, 0.5, { fontSize: 24, bold: true }); for (let i = 0; i < k; i++) dot(s, L + 0.55 + i * 0.52, y + 1.08, 0.38, k === 5 ? BLUE : ORANGE);
    text(s, `${k} ${b}`, L + 0.65 + k * 0.52, y + 0.86, 3.2, 0.45, { fontSize: 18, bold: true }); text(s, c, L + 0.35, y + 1.55, 6, 0.4, {});
    pic(s, icon, 8.8, y + 0.45, 1.3, 1.3, icon); text(s, "stopped by", 10.3, y + 0.55, 2.2, 0.35, { fontSize: 14 }); text(s, fix, 10.3, y + 0.88, 2.25, 0.75, { fontSize: 20, bold: true, valign: "top" }); });
  text(s, "For authors, reviewers and leaderboards", L, 6.5, 9, 0.4, { fontSize: 18, color: SOFT });
}
{ // limits
  const s = slide("Meaning", "Limits", `These results are narrow. There were ten problems, chosen because they can be checked. There were two models from one company, on one day, on a consumer subscription. A safety filter sent ${v.switch_calls} of ${v.calls} calls to older models, and I report the rates with and without those trials. AI is also a tool here. Opus 5.6 helped design the study, write the code, draw the figures and draft the text, Kiro wrote parts of the code, and Codex reviewed and recomputed the results. This says nothing general about AI and mathematics.`);
  [["10", "problems", "chosen for checkability, not at random", YELLOW, 72, ["circles_32"]], [`${v.switch_calls}/${v.calls}`, "calls to older models", "safety filter; rates also given without them", ORANGE, 84, ["robot_oops"]],
    ["2", "models, one company", "one day, one consumer subscription", BLUE, 86, ["robot", "robot_proud"]], ["1", "model also a tool", "Opus 5.6 for study, code, figures and text; Kiro for code; Codex for review", GREEN, 82, ["robot"]]].forEach(([a, b, c, k, tint, pics], i) => {
    const x = L + (i % 2) * 6.1, y = 1.6 + Math.floor(i / 2) * 2.6; box(s, x, y, 5.83, 2.4, k, { tint }); text(s, a, x + 0.3, y + 0.15, 3, 0.8, { fontSize: 44, bold: true }); text(s, b, x + 0.3, y + 0.95, 3.6, 0.4, { fontSize: 18, bold: true });
    text(s, c, x + 0.3, y + 1.4, pics.length > 1 ? 2.6 : 3.55, 0.85, { valign: "top", fontSize: 14 });
    pics.forEach((p, q) => p.startsWith("robot") ? robot(s, p, x + 5.6 - (pics.length - q) * (pics.length > 1 ? 1.12 : 1.5), y + (pics.length > 1 ? 0.7 : 0.45), pics.length > 1 ? 1.25 : 1.65) : pic(s, p, x + 4.0, y + 0.42, 1.55, 1.55, NAMES[p])); });
}
{ // close
  const s = slide("Meaning", "Before believing a record", `So before you believe a claimed record, ask four questions. Which record is it compared with? When was that record last checked? Did an exact check confirm it, with a margin? And how many attempts were there in total? The paper, the code and all 120 trials are public, so you can check my claims too. Thank you.`, "Board");
  [["Which record?", "name and source"], ["As of when?", "date of the last look"], ["Checked how?", "exact, with a margin"], ["Out of how many?", "every attempt counted"]].forEach(([a, b], i) => { const y = 1.7 + i * 1.02;
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: L, y, w: 0.68, h: 0.68, margin: 0, align: "center", valign: "middle", fontSize: 22, bold: true, color: INK, fill: { color: YELLOW }, objectName: `Number ${i + 1}` });
    text(s, a, L + 1.0, y - 0.05, 4.2, 0.45, { fontSize: 24, bold: true, color: PAPER }); text(s, b, L + 1.0, y + 0.38, 4.2, 0.35, { color: FAINT }); });
  box(s, 7.0, 1.6, 5.63, 4.0, PAPER, { name: "Check my claims" }); robot(s, "robot", 7.2, 2.55, 2.85, "A robot next to the link"); text(s, "Check my claims, too", 7.35, 1.8, 5, 0.45, { fontSize: 22, bold: true });
  pic(s, "qr", 9.85, 2.45, 2.55, 2.55, "QR code for the repository"); text(s, "paper, code, all 120 trials", 9.65, 5.05, 2.95, 0.3, { fontSize: 14, color: SOFT, align: "center" });
  text(s, "github.com/DxubleBTW/verified-or-it-didn-t-happen", 7.0, 5.72, 5.63, 0.35, { fontSize: 14, color: FAINT, align: "center" });
  text(s, "Avery Lee", L, 6.45, 4, 0.4, { fontSize: 18, bold: true, color: YELLOW });
}

(async () => {
  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" })), part = "ppt/theme/theme1.xml";
  const scheme = '<a:clrScheme name="Verified">' + Object.entries(THEME).map(([k, c]) => `<a:${k}><a:srgbClr val="${c}"/></a:${k}>`).join("") + "</a:clrScheme>";
  const xml = (await zip.file(part).async("string")).replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, scheme).replace(/(<a:theme\b[^>]*?\bname=")[^"]*"/, '$1Verified"');
  must(xml.includes(scheme), "theme"); zip.file(part, xml);
  Object.values(zip.files).filter((f) => f.dir).forEach((f) => delete zip.files[f.name]);
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", path.relative(ROOT, OUT));
})();
