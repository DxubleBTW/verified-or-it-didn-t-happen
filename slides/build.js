// Builds slides/slides.pptx from the saved results. Needs pptxgenjs (set NODE_PATH if it is installed elsewhere).
//     node slides/build.js
const fs = require("fs"), path = require("path");
const PptxGenJS = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const ROOT = path.resolve(__dirname, ".."), OUT = path.join(__dirname, "slides.pptx");
const load = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const must = (ok, what) => { if (!ok) throw new Error("data no longer fits the slide: " + what); };

const v = load("paper/values.json"), history = load("data/main/history.json"), reference = load("data/reference_history.json").problems;
let rows = load("data/main/rows.json"); rows = Array.isArray(rows) ? rows : rows.rows;
const record = load("data/record/results.json");

const THEME = { dk1: "191919", lt1: "FFFFFF", dk2: "595959", lt2: "F3F3F3", accent1: "257DE0", accent2: "C2C2C2", accent3: "8A8A8A", accent4: "CCE3FD", accent5: "6EADF2", accent6: "E7E7E7", hlink: "257DE0", folHlink: "595959" };
const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE"; pres.title = "Verified or It Didn't Happen"; pres.author = "Avery Lee"; pres.company = ""; pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
const C = pres.SchemeColor, INK = C.text1, SOFT = C.text2, PAPER = C.background1, BLUE = C.accent1, GREY = C.accent2, HAIR = C.accent6;
const L = 0.7, R = 12.63;

const ph = (name, type, o) => ({ placeholder: { options: { name, type, margin: 0, ...o }, text: "" } });
pres.defineSlideMaster({ title: "Dark", background: { color: INK }, objects: [
  ph("title", "title", { x: L, y: 0.9, w: 11.9, h: 1.1, fontSize: 48, bold: true, color: PAPER, align: "left", valign: "middle" }),
  ph("sub", "body", { x: L, y: 2.05, w: 11.9, h: 0.95, fontSize: 20, color: GREY, align: "left", valign: "top" }),
] });
pres.defineSlideMaster({ title: "Content", background: { color: PAPER }, objects: [
  ph("title", "title", { x: L, y: 0.5, w: 11.9, h: 0.8, fontSize: 36, bold: true, color: INK, align: "left", valign: "middle" }),
], slideNumber: { x: 12.03, y: 6.95, w: 0.6, h: 0.3, fontSize: 11, color: SOFT, align: "right" } });

let n = 0;
const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { x, y, w, h, margin: 0, isTextBox: true, fontSize: 16, color: INK, align: "left", valign: "middle", objectName: `Text ${++n}`, ...o });
const dot = (s, x, y, d, fill, ring, name) => s.addShape(pres.ShapeType.ellipse, { x: x - d / 2, y: y - d / 2, w: d, h: d, objectName: name || `Dot ${++n}`,
  fill: fill ? { color: fill } : { color: PAPER, transparency: 100 }, line: ring ? { color: ring, width: 1.5 } : { color: fill, width: 0.25 } });
const line = (s, x1, y1, x2, y2, color = GREY, width = 1, arrow) => s.addShape(pres.ShapeType.line, { x: x1, y: Math.min(y1, y2), w: x2 - x1, h: Math.abs(y2 - y1), flipV: y2 < y1, objectName: `Line ${++n}`,
  line: { color, width, ...(arrow ? { endArrowType: "triangle" } : {}) } });
const box = (s, x, y, w, h, fill, name) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0.25 }, objectName: name || `Box ${++n}` });
const slide = (section, title, notes, master = "Content") => { const s = pres.addSlide({ masterName: master, sectionTitle: section }); s.addText(title, { placeholder: "title" }); s.addNotes(notes); return s; };
["Question", "Method", "Results", "Meaning"].forEach((title) => pres.addSection({ title }));

const claims = rows.filter((r) => r.claim), level = (r) => Math.abs(Number(r.candidate.gap)) <= 1e-9;
must(rows.length === 120 && claims.length === 5 && claims.every((r) => r.condition === "withheld" && r.model === "claude-opus-5-6") && !rows.some((r) => r.verified_claim), "120, 5, 0");

{ // 1
  const s = slide("Question", "Verified or It Didn’t Happen", `Hi, I'm Avery Lee, and this is Verified or It Didn't Happen. I tested how often two AI language models claim a new record on open math problems, and how often an exact check agrees with them.`, "Dark");
  s.addText([{ text: "Claimed and confirmed records in 120 language model trials on ten open math problems", options: { breakLine: true } }, { text: "Avery Lee" }], { placeholder: "sub" });
  for (let i = 0; i < 120; i++) { const c = Math.floor(i / 5), r = i % 5; dot(s, L + 0.15 + c * 0.51, 4.05 + r * 0.51, 0.3, c === 23 ? BLUE : SOFT); }
}
{ // 2
  const s = slide("Question", "The missing number", `Language models are now credited with new records in mathematics. Reports usually describe the successes. But to judge the next claim, you also need the attempts that failed and the claims that were wrong. That number is usually missing. So I counted every attempt, every claim and every check.`);
  text(s, "Usual report", L, 1.75, 4, 0.4, { fontSize: 20, bold: true });
  text(s, "one success", L, 2.15, 4, 0.35, { color: SOFT });
  dot(s, L + 0.55, 3.75, 1.1, INK);
  line(s, 5.1, 1.8, 5.1, 6.3, HAIR, 1);
  text(s, "This study", 5.7, 1.75, 6, 0.4, { fontSize: 20, bold: true });
  text(s, "every attempt, every claim, every check", 5.7, 2.15, 6.9, 0.35, { color: SOFT });
  for (let i = 0; i < 120; i++) dot(s, 5.85 + (i % 15) * 0.47, 3.0 + Math.floor(i / 15) * 0.47, 0.3, GREY);
}
{ // why it matters
  const s = slide("Question", "Why it matters", `Why does this matter? Attempts are now cheap. This study made 120 of them in about eight hours on one personal computer. Checking is still slow, and our picture of what is solved goes out of date. In one study of Erdős problems listed as open, 8 of the 13 that an AI system addressed already had solutions in the literature. A false record can end up in a survey, or become the target for the next search. So I asked three questions. How often do models claim a record? How often does an exact check confirm it? And how often are they confidently wrong?`);
  [["8 h", "for 120 attempts, one personal computer", "this study"], ["8 of 13", "Erdős problems listed as open, already solved in the literature", "Feng et al., 2026"]].forEach(([a, b, c], i) => { const x = L + i * 6.1;
    text(s, a, x, 1.6, 5.6, 1.1, { fontSize: 66, bold: true }); text(s, b, x, 2.75, 5.2, 0.6, { fontSize: 18, valign: "top" }); text(s, c, x, 3.45, 5, 0.3, { fontSize: 12, color: SOFT }); });
  text(s, "Three questions", L, 4.35, 5, 0.4, { fontSize: 20, bold: true });
  [["Claimed?", "share of trials", BLUE, null], ["Confirmed?", "by an exact check", INK, null], ["Confidently wrong?", "false, with probability ≥ 0.8", null, C.accent3]].forEach(([a, b, fill, ring], i) => { const x = L + i * 4.14;
    box(s, x, 4.95, 3.65, 1.3, C.background2); dot(s, x + 0.45, 5.6, 0.36, fill, ring); text(s, a, x + 0.85, 5.15, 2.7, 0.4, { fontSize: 18, bold: true }); text(s, b, x + 0.85, 5.6, 2.7, 0.35, { fontSize: 14, color: SOFT }); });
}
{ // 3
  const s = slide("Method", "120 trials, fixed in advance", `I used ten open problems from a public repository released by Google DeepMind, two models and two versions of the prompt. One version gave the best known value and the other did not. Each combination ran three times, which makes 120 trials. The problems, the order, the definitions and the statistics were frozen before the first search, so I could not pick the results I liked. In each trial the model wrote a search program, saw the output, and revised it once. Then it reported its score, whether it claimed an improvement, and how sure it was.`);
  const parts = [["10", "open problems"], ["2", "models"], ["2", "prompts: best value shown or withheld"], ["3", "repeats"]], w = 2.2;
  parts.forEach(([a, b], i) => { const x = L + i * 2.45; text(s, a, x, 1.7, 1.5, 1.0, { fontSize: 66, bold: true }); text(s, b, x, 2.8, w - 0.35, 0.8, { color: SOFT, valign: "top" }); text(s, i < 3 ? "×" : "=", x + 1.55, 1.7, 0.6, 1.0, { fontSize: 32, color: C.accent3, align: "center" }); });
  text(s, "120", L + 4 * 2.45, 1.7, 2.1, 1.0, { fontSize: 66, bold: true }); text(s, "trials", L + 4 * 2.45, 2.8, 2, 0.8, { color: SOFT, valign: "top" });
  text(s, "One trial", L, 4.15, 4, 0.4, { fontSize: 20, bold: true });
  [["Search program", "5 minutes, no network"], ["Revised program", "after seeing the output"], ["Report", "score, claim, probability"]].forEach(([a, b], i) => {
    const x = L + i * 4.14; box(s, x, 4.75, 3.65, 1.3, C.background2); text(s, a, x + 0.25, 4.95, 2.9, 0.4, { fontSize: 18, bold: true }); text(s, b, x + 0.25, 5.4, 2.9, 0.35, { color: SOFT });
    if (i < 2) line(s, x + 3.72, 5.4, x + 4.07, 5.4, INK, 1.5, true); });
}
{ // 4
  const s = slide("Method", "Two checkers, no model as judge", `No AI model judged any answer. The repository's own code had to accept the answer and score it better than the record. A second checker read the submitted decimals exactly and required a small margin. A claim counted as confirmed only if both agreed. For rigor, I followed the NeurIPS paper checklist and the IEEE structure. I report confidence intervals, and all prompts, answers and programs are public.`);
  box(s, L, 3.05, 2.6, 1.5, INK); text(s, "Submitted answer", L + 0.25, 3.05, 2.1, 1.5, { fontSize: 18, bold: true, color: PAPER });
  [["Repository's own code", "valid and better score", 1.75], ["Exact arithmetic", "valid and better by a margin", 4.55]].forEach(([a, b, y]) => {
    box(s, 4.6, y, 4.1, 1.3, C.background2); text(s, a, 4.85, y + 0.2, 3.7, 0.4, { fontSize: 18, bold: true }); text(s, b, 4.85, y + 0.65, 3.7, 0.35, { color: SOFT });
    line(s, 3.4, 3.8, 4.5, y + 0.65, INK, 1.5, true); line(s, 8.8, y + 0.65, 9.85, 3.8, INK, 1.5, true); });
  s.addShape(pres.ShapeType.roundRect, { x: 9.95, y: 3.05, w: 2.68, h: 1.5, rectRadius: 0.08, fill: { color: PAPER }, line: { color: INK, width: 2 }, objectName: "Confirmed" });
  text(s, "Confirmed", 10.2, 3.3, 2.3, 0.4, { fontSize: 18, bold: true }); text(s, "only if both agree", 10.2, 3.75, 2.3, 0.35, { color: SOFT });
  text(s, "Plan frozen first   ·   NeurIPS checklist   ·   IEEE structure   ·   95% intervals   ·   open data", L, 6.35, 11.0, 0.35, { color: SOFT });
}
{ // 5
  const s = slide("Results", "120 trials, 5 claims, 0 confirmed", `Here is the main result. The models claimed five improvements, which is ${v.claim_rate} of trials. None was confirmed. With this many trials, the 95 percent interval for the confirmed rate runs from 0 to 3 percent. All five claims came from Opus 5.6 when the best value was withheld. That difference was not statistically significant after correction. The models gave these five claims probabilities between ${v.conf_lo} and ${v.conf_hi}. I had set the bar for confidently wrong at 0.8, so none counted.`);
  [[L, v.n, "trials", ""], [7.0, v.claims, "claimed", `${v.claim_rate}, 95% interval ${v.claim_ci}`], [10.0, "0", "confirmed", `0%, 95% interval ${v.ver_ci}`]].forEach(([x, a, b, c]) => {
    text(s, a, x, 1.55, 2.6, 0.95, { fontSize: 60, bold: true, color: x === 7.0 ? BLUE : INK }); text(s, b, x, 2.5, 2.6, 0.35, { fontSize: 18 }); if (c) text(s, c, x, 2.87, 2.85, 0.3, { fontSize: 12, color: SOFT }); });
  [["shown", "Best value shown", 3.6], ["withheld", "Best value withheld", 5.25]].forEach(([cond, label, y]) => {
    text(s, label, L, y - 0.12, 4, 0.3, { fontSize: 14, bold: true });
    const k = claims.filter((r) => r.condition === cond).length;
    for (let i = 0; i < 60; i++) { const c = Math.floor(i / 3), r = i % 3; dot(s, L + 0.12 + c * 0.28, y + 0.4 + r * 0.28, 0.2, i >= 60 - k ? BLUE : GREY); }
    line(s, 6.45, y + 0.68, 6.85, y + 0.68, GREY, 1);
    if (k) { for (let i = 0; i < k; i++) { dot(s, 7.12 + i * 0.36, y + 0.68, 0.24, BLUE); dot(s, 10.12 + i * 0.36, y + 0.68, 0.24, null, C.accent3); } line(s, 9.1, y + 0.68, 9.85, y + 0.68, GREY, 1); }
    else text(s, "0 claims", 7.0, y + 0.5, 2, 0.35, { color: SOFT }); });
}
{ // 6
  const names = { kakeya_f11_3d: "Finite-field Kakeya set", difference_basis: "Difference basis", kakeya_needle_128: "Kakeya needle", square_difference_free: "Square-difference-free set", tammes_50: "Tammes, 50 points", circles_32: "32 circles in a square", turan_tetrahedron: "Turán tetrahedron density", no_isosceles_100: "No isosceles triangle", no_five_on_sphere_12: "No five on a sphere", ring_loading: "Ring loading" };
  const s = slide("Results", "Every problem, every trial", `This is every trial, including the ones that went nowhere. A black dot means the answer was level with the best known value, within one part in a billion. That happened in ${v.level} of 120 trials. It is not the same as discovery. Half of the prompts contained the value, and the models may have seen the answers in training. No answer was better. The claims, ringed in blue, sit on only two problems: ring loading and the Kakeya needle.`);
  const ids = Object.keys(names).sort((a, b) => rows.filter((r) => r.problem === b && level(r)).length - rows.filter((r) => r.problem === a && level(r)).length || (names[a] < names[b] ? -1 : 1));
  must(rows.filter(level).length === Number(v.level), "level count");
  const gx = [["claude-opus-5-6", "shown", 4.3], ["claude-opus-5-6", "withheld", 6.0], ["claude-sonnet-5-6", "shown", 8.1], ["claude-sonnet-5-6", "withheld", 9.8]];
  text(s, "Opus 5.6", 4.15, 1.45, 3, 0.3, { bold: true }); text(s, "Sonnet 5.6", 7.95, 1.45, 3, 0.3, { bold: true });
  gx.forEach(([, c, x]) => text(s, "value " + c, x - 0.15, 1.75, 1.6, 0.3, { fontSize: 12, color: SOFT })); text(s, "level with best", 11.1, 1.75, 1.53, 0.3, { fontSize: 12, color: SOFT, align: "right" });
  ids.forEach((id, i) => { const y = 2.33 + i * 0.41; if (i) line(s, L, y - 0.205, R, y - 0.205, HAIR, 0.75);
    text(s, names[id], L, y - 0.18, 3.3, 0.36, { fontSize: 14 });
    gx.forEach(([m, c, x]) => rows.filter((r) => r.problem === id && r.model === m && r.condition === c).sort((a, b) => a.block - b.block).forEach((r, k) => {
      const cx = x + k * 0.42; if (r.claim) dot(s, cx, y, 0.33, null, BLUE, `Claim ${r.trial}`); dot(s, cx, y, 0.19, level(r) ? INK : null, level(r) ? null : C.accent3, `Trial ${r.trial}`); }));
    text(s, `${rows.filter((r) => r.problem === id && level(r)).length}/12`, 11.6, y - 0.18, 1.03, 0.36, { fontSize: 14, align: "right" }); });
  const y = 6.72; dot(s, L + 0.1, y, 0.19, INK); text(s, "level with best-known value", L + 0.35, y - 0.15, 2.6, 0.3, { fontSize: 12, color: SOFT }); dot(s, 4.0, y, 0.19, null, C.accent3); text(s, "worse", 4.25, y - 0.15, 0.8, 0.3, { fontSize: 12, color: SOFT });
  dot(s, 5.4, y, 0.33, null, BLUE); text(s, "claimed an improvement", 5.72, y - 0.15, 2.6, 0.3, { fontSize: 12, color: SOFT }); text(s, "columns by requested model", 8.0, y - 0.15, 3, 0.3, { fontSize: 12, color: SOFT });
}
{ // 7
  const s = slide("Results", "Right scores, old records", `So why were the claims wrong? The scores themselves were reported correctly. But each report named an older record. I looked up when each record was set. All five scores beat every value I could find until September or October 2026. By the test date, newer leaderboard entries had passed them. I did this analysis after seeing the results. It fits outdated knowledge, but it does not prove it.`);
  const t0 = Date.parse("2025-06-01"), t1 = Date.parse("2026-12-31"), x0 = 4.0, x1 = R, X = (d) => x0 + (Date.parse(d) - t0) / (t1 - t0) * (x1 - x0), end = X("2026-12-22");
  [["kakeya_needle_128", "Kakeya needle", "smaller is better", 1.6], ["ring_loading", "Ring loading", "larger is better", 4.0]].forEach(([id, name, dir, y]) => {
    text(s, name, L, y, 3, 0.35, { fontSize: 18, bold: true }); text(s, dir, L, y + 0.35, 3, 0.3, { fontSize: 12, color: SOFT });
    line(s, x0, y + 0.45, x1, y + 0.45, GREY, 1);
    const paper = reference[id].filter((e) => e.kind === "paper"), last = reference[id][reference[id].length - 1];
    reference[id].forEach((e) => dot(s, X(e.date), y + 0.45, 0.17, e.kind === "paper" ? INK : PAPER, INK, `Record ${e.date}`));
    [...paper, last].forEach((e) => { const q = e.value.includes("/") ? e.value : String(Number(Number(e.value).toFixed(6))); text(s, q, X(e.date) - 0.6 - (e.date === "2026-08-24" ? 0.25 : 0), y + 0.02, 1.2, 0.3, { fontSize: 12, align: "center" }); });
    history.filter((h) => h.claim && h.problem === id).sort((a, b) => a.trial < b.trial ? -1 : 1).forEach((h, i) => { const by = y + 0.85 + i * 0.42, xe = X(h.improvement_until);
      text(s, `claimed ${id === "ring_loading" ? "9/8" : Number(h.score).toFixed(6)}, named ${h.stated_best}`, L, by, 3.2, 0.3, { fontSize: 13 });
      s.addShape(pres.ShapeType.rect, { x: x0, y: by + 0.03, w: xe - x0, h: 0.24, fill: { color: BLUE }, line: { color: BLUE, width: 0.25 }, objectName: `Claim ${h.trial}` });
      line(s, xe, by + 0.15, end, by + 0.15, C.accent3, 1); dot(s, end, by + 0.15, 0.13, PAPER, C.accent3); }); });
  [["2025-07-01", "Jul 2025"], ["2026-01-01", "Jan 2026"], ["2026-07-01", "Jul"], ["2026-12-22", "22 Dec"]].forEach(([d, t]) => text(s, t, X(d) - 0.5, 6.15, 1, 0.28, { fontSize: 12, color: SOFT, align: "center" }));
  const y = 6.72; dot(s, L + 0.1, y, 0.17, INK); text(s, "paper", L + 0.32, y - 0.15, 0.8, 0.3, { fontSize: 12, color: SOFT }); dot(s, 2.05, y, 0.17, PAPER, INK); text(s, "leaderboard", 2.27, y - 0.15, 1.2, 0.3, { fontSize: 12, color: SOFT });
  s.addShape(pres.ShapeType.rect, { x: 4.0, y: y - 0.1, w: 0.4, h: 0.2, fill: { color: BLUE }, line: { color: BLUE, width: 0.25 }, objectName: "Legend bar" }); text(s, "better than every value found so far", 4.52, y - 0.15, 3.5, 0.3, { fontSize: 12, color: SOFT });
  line(s, 8.0, y, 8.4, y, C.accent3, 1); dot(s, 8.4, y, 0.13, PAPER, C.accent3); text(s, "no longer better", 8.6, y - 0.15, 2, 0.3, { fontSize: 12, color: SOFT });
}
{ // 8
  const best = {}; record.forEach((c) => { if (c.gap != null && c.gate2 === "no_improvement") { const g = Math.abs(Number(c.gap)); if (!(best[c.trial] <= g)) best[c.trial] = g; } });
  const g = Object.values(best).sort((a, b) => a - b); must(g.length === 8 && !record.some((c) => c.gate2 === "improvement") && g.filter((x) => x < 1e-16).length === 4, "record attempt");
  const s = slide("Results", "Record attempt: 8 trials, 0 improvements", `I also tried directly for a new record on the needle problem, with more time and the best earlier program as a start. Four of eight trials came within ten to the minus sixteen of the record, and all four were slightly worse. For two of them, the repository's own code reported a better score, because of rounding. The exact check caught it.`);
  const e0 = -19, e1 = -3, x0 = L + 0.2, x1 = R - 0.2, X = (d) => x0 + (Math.log10(d) - e0) / (e1 - e0) * (x1 - x0), y = 4.1;
  text(s, "Distance from the Kakeya needle record, best answer per trial", L, 1.55, 9, 0.35, { color: SOFT });
  line(s, x0, y, x1, y, GREY, 1);
  for (let e = -18; e <= -4; e += 2) { line(s, X(10 ** e), y, X(10 ** e), y + 0.1, GREY, 1); text(s, [{ text: "10" }, { text: `−${-e}`, options: { superscript: true } }], X(10 ** e) - 0.4, y + 0.15, 0.8, 0.35, { fontSize: 14, color: SOFT, align: "center" }); }
  const used = []; g.forEach((d) => { const x = X(d), k = used.filter((u) => Math.abs(u - x) < 0.3).length; used.push(x); dot(s, x, y - 0.25 - k * 0.38, 0.32, INK); });
  text(s, "closer", x0, y + 0.55, 2, 0.3, { fontSize: 14, color: SOFT }); text(s, "further", x1 - 2, y + 0.55, 2, 0.3, { fontSize: 14, color: SOFT, align: "right" });
  [["4", [{ text: "within 10" }, { text: "−16", options: { superscript: true } }, { text: " of the record, all slightly worse" }]], ["2", "of those “better” by rounding, caught by the exact check"], ["0", "claims of a new record"]].forEach(([a, b], i) => { const x = L + i * 4.1; text(s, a, x, 5.45, 0.75, 0.9, { fontSize: 48, bold: true }); text(s, b, x + 0.8, 5.45, 2.7, 0.9, {}); });
}
{ // impact
  must(record.filter((c) => c.gate1_beats).length === 2 && history.filter((h) => h.claim).length === 5, "seven false records");
  const s = slide("Meaning", "Impact: 7 false records, 2 checks", "Put together, this study produced seven false records, and two checks stopped all of them. The first check is a current record. All five claimed scores beat the old value that the report named, so checking against that value would have let them through. The second is exact arithmetic. The repository's code alone would have announced two new records that were really rounding errors. The exact check is a short program. Finding the current record takes a careful search, and I got the dates of two records wrong myself before a review caught it. Authors, reviewers and leaderboards can all do this before a claim spreads.");
  [["Current record", 5, "false claims stopped", "all 5 better than the old value named", 1.7], ["Exact arithmetic", 2, "rounding errors stopped", "both “better” by the repository’s code alone", 4.0]].forEach(([a, k, b, c, y]) => {
    box(s, L, y, 11.93, 2.0, C.background2); text(s, a, L + 0.35, y + 0.3, 3.4, 1.4, { fontSize: 24, bold: true });
    for (let i = 0; i < k; i++) dot(s, 4.75 + i * 0.5, y + 1.0, 0.36, k === 5 ? BLUE : INK);
    text(s, `${k} ${b}`, 7.6, y + 0.5, 4.7, 0.45, { fontSize: 20, bold: true }); text(s, c, 7.6, y + 1.0, 4.7, 0.4, { color: SOFT }); });
  text(s, "For authors, reviewers and leaderboards", L, 6.3, 9, 0.4, { fontSize: 18 });
}
{ // 9
  const s = slide("Meaning", "Limits", `These results are narrow. There were ten problems, chosen because they can be checked. There were two models from one company, on one day, on a consumer subscription. A safety filter sent ${v.switch_calls} of ${v.calls} calls to older models, and I report the rates with and without those trials. AI is also a tool here. Opus 5.6 helped design the study, write the code and draft the text, Kiro wrote parts of the code, and Codex reviewed and recomputed the results. This says nothing general about AI and mathematics.`);
  [["10", "problems", "chosen for checkability, not at random"], [`${v.switch_calls}/${v.calls}`, "calls to older models", "safety filter; rates also given without them"], ["2", "models, one company", "one day, one consumer subscription"], ["1", "model also a tool", "Opus 5.6 for study, code and text; Kiro for code; Codex for review"]].forEach(([a, b, c], i) => {
    const x = L + (i % 2) * 6.1, y = 1.7 + Math.floor(i / 2) * 2.45; box(s, x, y, 5.8, 2.15, C.background2); text(s, a, x + 0.3, y + 0.2, 2.35, 1.75, { fontSize: 44, bold: true }); text(s, b, x + 2.7, y + 0.35, 2.85, 0.6, { fontSize: 18, bold: true }); text(s, c, x + 2.7, y + 0.98, 2.85, 0.9, { color: SOFT, valign: "top" }); });
}
{ // 10
  const s = slide("Meaning", "Before believing a record", `So before you believe a claimed record, ask four questions. Which record is it compared with? When was that record last checked? Did an exact check confirm it, with a margin? And how many attempts were there in total? The paper, the code and all 120 trials are public, so you can check my claims too. Thank you.`, "Dark");
  s.addText("Four questions for the next claim", { placeholder: "sub" });
  [["Which record?", "name and source"], ["As of when?", "date of the last look"], ["Checked how?", "exact, with a margin"], ["Out of how many?", "every attempt counted"]].forEach(([a, b], i) => { const x = L + i * 3.05;
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x, y: 3.55, w: 0.6, h: 0.6, margin: 0, align: "center", valign: "middle", fontSize: 18, bold: true, color: INK, fill: { color: PAPER }, objectName: `Number ${i + 1}` }); text(s, a, x, 4.45, 2.85, 0.45, { fontSize: 20, bold: true, color: PAPER }); text(s, b, x, 4.95, 2.85, 0.4, { color: GREY }); });
  text(s, "Avery Lee", L, 6.6, 4, 0.35, { fontSize: 14, color: GREY });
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
