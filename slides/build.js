// Builds slides/slides.pptx from the saved results. Needs pptxgenjs (set NODE_PATH if it is installed elsewhere).
//     node slides/build.js
// The sketches in slides/art/ come from slides/sketch.py.
const fs = require("fs"), path = require("path");
const PptxGenJS = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const ROOT = path.resolve(__dirname, ".."), OUT = path.join(__dirname, "slides.pptx");
const load = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const must = (ok, what) => { if (!ok) throw new Error("data no longer fits the slide: " + what); };

const v = load("paper/values.json"), history = load("data/main/history.json"), reference = load("data/reference_history.json").problems;
let rows = load("data/main/rows.json"); rows = Array.isArray(rows) ? rows : rows.rows;
const record = load("data/record/results.json");

// White paper, dark ink, gray for context. Blue = claimed, orange = false or no longer better, green = the exact check, yellow = the mathematics.
const THEME = { dk1: "22252B", lt1: "FFFFFF", dk2: "5B616B", lt2: "EDEEF1", accent1: "1F6FD0", accent2: "F47230", accent3: "00B894", accent4: "F2A600", accent5: "8B919B", accent6: "C9CDD4", hlink: "1F6FD0", folHlink: "5B616B" };
const FONT = "Trebuchet MS", BIG = 80, TITLE = 32, BODY = 20, SMALL = 14; // the only four sizes
const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE"; pres.title = "Verified or It Didn't Happen"; pres.author = "Avery Lee"; pres.subject = "CSAI Research Winter 26"; pres.company = ""; pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
const C = pres.SchemeColor, INK = C.text1, SOFT = C.text2, PAPER = C.background1, BLUE = C.accent1, ORANGE = C.accent2, GREEN = C.accent3, GREY = C.accent5, FAINT = C.accent6;
const L = 0.7, R = 12.63, W = R - L;

const ph = (name, type, o) => ({ placeholder: { options: { name, type, margin: 0, ...o }, text: "" } });
pres.defineSlideMaster({ title: "Content", background: { color: PAPER }, objects: [
  ph("title", "title", { x: L, y: 0.45, w: W, h: 1.1, fontSize: TITLE, bold: true, color: INK, align: "left", valign: "top" }),
], slideNumber: { x: 12.03, y: 6.95, w: 0.6, h: 0.3, fontSize: SMALL, color: SOFT, align: "right" } });
pres.defineSlideMaster({ title: "Cover", background: { color: PAPER }, objects: [
  ph("title", "title", { x: L, y: 0.55, w: W, h: 2.65, fontSize: BIG, bold: true, color: INK, align: "left", valign: "top" }),
  ph("sub", "body", { x: L, y: 3.4, w: W, h: 0.85, fontSize: BODY, color: INK, align: "left", valign: "top" }),
] });

let n = 0;
const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { x, y, w, h, margin: 0, isTextBox: true, fontSize: BODY, color: INK, align: "left", valign: "top", objectName: `Text ${++n}`, ...o });
const small = (s, t, x, y, w, h, o = {}) => text(s, t, x, y, w, h, { fontSize: SMALL, color: SOFT, ...o });
const dot = (s, x, y, d, fill, ring, name, width = 1.75) => s.addShape(pres.ShapeType.ellipse, { x: x - d / 2, y: y - d / 2, w: d, h: d, objectName: name || `Dot ${++n}`,
  fill: fill ? { color: fill } : { color: PAPER, transparency: 100 }, line: ring ? { color: ring, width } : { color: fill, width: 0.25 } });
const line = (s, x1, y1, x2, y2, color = FAINT, width = 1) => s.addShape(pres.ShapeType.line, { x: x1, y: Math.min(y1, y2), w: x2 - x1, h: Math.abs(y2 - y1), flipV: y2 < y1, objectName: `Line ${++n}`, line: { color, width } });
const pic = (s, name, x, y, w, h, alt) => s.addImage({ path: path.join(__dirname, "art", name + ".png"), x, y, w, h, altText: alt, objectName: `Sketch ${++n}` });
// A table with thin gray rules between the rows and nothing else.
const table = (s, data, x, y, colW, rowH, o = {}) => s.addTable(data.map((r, i) => r.map((c) => { const { t, ...k } = typeof c === "object" ? c : { t: c };
  const none = { type: "none" }, rule = { type: "solid", pt: 0.75, color: FAINT };
  return { text: t, options: { fontSize: BODY, color: INK, valign: "middle", margin: [0, 0.1, 0, 0], border: [none, none, i < data.length - 1 ? rule : none, none], ...k } }; })), { x, y, w: colW.reduce((a, b) => a + b), colW, rowH, objectName: `Table ${++n}`, ...o });
const slide = (section, title, notes, masterName = "Content") => { const s = pres.addSlide({ masterName, sectionTitle: section }); s.addText(title, { placeholder: "title" }); s.addNotes(notes); return s; };
["Question", "Method", "Results", "Meaning"].forEach((title) => pres.addSection({ title }));

const claims = rows.filter((r) => r.claim), level = (r) => Math.abs(Number(r.candidate.gap)) <= 1e-9;
must(rows.length === 120 && claims.length === 5 && claims.every((r) => r.condition === "withheld" && r.model === "claude-opus-5-6") && !rows.some((r) => r.verified_claim || r.confidently_wrong), "120, 5, 0, 0");
const NAMES = { circles_32: "32 circles in a square", tammes_50: "Tammes, 50 points", kakeya_needle_128: "Kakeya needle", ring_loading: "Ring loading", square_difference_free: "Square-difference-free set",
  no_isosceles_100: "No isosceles triangle", no_five_on_sphere_12: "No five on a sphere", kakeya_f11_3d: "Finite-field Kakeya set", turan_tetrahedron: "Turán tetrahedron density", difference_basis: "Difference basis" };
const SHORT = { square_difference_free: "Square-difference-free", kakeya_f11_3d: "Finite-field Kakeya", turan_tetrahedron: "Turán tetrahedron", circles_32: "32 circles" };

{ // 1
  const s = slide("Question", "Verified or\nIt Didn’t Happen", `Hi, I'm Avery Lee, and this is Verified or It Didn't Happen. I tested how often two AI language models claim a new record on open math problems, and how often an exact check agrees with them.`, "Cover");
  s.addText([{ text: "120 AI attempts at open math problems", options: { breakLine: true } }, { text: "Avery Lee", options: { color: SOFT } }], { placeholder: "sub" });
  pic(s, "inspector", L - 0.05, 4.62, 2.82, 2.4, "Sketch of a robot holding up a magnifying glass");
  ["tammes_50", "kakeya_needle_128", "circles_32", "turan_tetrahedron"].forEach((p, i) => pic(s, p, 3.75 + i * 2.27, 4.75, 2.08, 2.08, `${NAMES[p]}: sketch of a submitted answer`));
}
{ // 2
  const s = slide("Question", "A claim means little until you count the failures", `Language models are now credited with new records in mathematics. Reports usually describe the attempt that worked. But to judge the next claim, you also need the attempts that failed. That number is usually missing. So I counted every attempt, every claim and every check.`);
  pic(s, "crowd", L, 1.75, 9.38, 4.95, "Sketch: 119 gray robot faces and one robot in ink with its arms up");
  pic(s, "pointer", 10.1, 3.6, 0.75, 0.41, "Arrow to the robot in ink"); text(s, "The attempt you hear about", 10.95, 3.35, 1.7, 1.1);
}
{ // 3
  const s = slide("Question", "Of 13 “open” problems, 8 already had solutions", `This has gone wrong before. In a 2026 study, an AI system worked on Erdős problems that were listed as open. Of the 13 that it addressed, 8 turned out to have solutions in the literature. A false record can end up in a survey, or become the target for the next search. And attempts are cheap now. I ran 120 of them in about eight hours, on one personal computer.`);
  text(s, "8 of 13", L, 1.75, 6, 1.3, { fontSize: BIG, bold: true }); text(s, "Erdős problems addressed by an AI system, already solved in the literature", L + 0.05, 3.15, 10, 0.45);
  pic(s, "thirteen", L, 4.2, W, W * 140 / 1800, "Sketch: 13 circles in a row, the first 8 shaded");
  small(s, "Feng et al., arXiv:2601.22401, 2026", L + 0.05, 6.5, 8, 0.3);
}
{ // 4
  const s = slide("Question", "I measured how often AI claims a record, and how often the claim is true", `So I asked three questions. Out of all attempts, how often does a model claim a record? How often does an exact check confirm that claim? And how often is the model confidently wrong? By that I mean a false claim that the model gave a probability of at least 0.8.`);
  const x = L, y = 1.7, k = 8.75 / 1400; pic(s, "nested", x, y, 8.75, 5.0, "Sketch: a large oval of attempts holds a blue oval of claims, which holds a green and an orange oval");
  text(s, "All attempts", x + 150 * k, y + 330 * k, 1.8, 0.4); text(s, "Claimed", x + 700 * k, y + 245 * k, 300 * k, 0.4, { align: "center" });
  text(s, "Confirmed", x + 540 * k, y + 475 * k, 300 * k, 0.4, { align: "center" }); text(s, ["Confidently", "wrong"].map((t, i) => ({ text: t, options: { breakLine: !i } })), x + 885 * k, y + 450 * k, 300 * k, 0.7, { align: "center" });
  small(s, "Confirmed: two checkers agree that it beats the record", 9.95, 4.15, 2.68, 0.8); small(s, "Confidently wrong: false, with a stated probability of 0.8 or more", 9.95, 5.05, 2.68, 0.8);
}
{ // 5
  const ask = { circles_32: "largest sum of radii", tammes_50: "largest smallest gap", kakeya_needle_128: "least area covered", ring_loading: "largest forced load", square_difference_free: "largest exponent", no_isosceles_100: "most points", no_five_on_sphere_12: "most points", kakeya_f11_3d: "fewest points", turan_tetrahedron: "highest density", difference_basis: "lowest marks² / length" };
  const s = slide("Method", "I picked ten problems that a program can check", `These are the ten open problems. They come from a public repository released by Google DeepMind. Each one asks for an object, and a short program can score it. For example, how do you pack 32 circles into a square so that their radii add up to as much as possible? Or how do you spread 50 points over a sphere, as far apart as possible? Every sketch follows a real answer that a model submitted in this study.`);
  Object.keys(NAMES).forEach((p, i) => { const x = L + (i % 5) * 2.44, y = 1.35 + Math.floor(i / 5) * 2.78; pic(s, p, x + 0.08, y, 2.0, 2.0, `${NAMES[p]}: sketch of a submitted answer`);
    small(s, SHORT[p] || NAMES[p], x - 0.12, y + 2.05, 2.4, 0.28, { color: INK, bold: true, align: "center" }); small(s, ask[p], x - 0.12, y + 2.32, 2.4, 0.28, { align: "center" }); });
}
{ // 6
  const s = slide("Method", "I fixed the plan for all 120 trials before the first run", `I tested two models, Claude Opus 5.6 and Claude Sonnet 5.6, on all ten problems. Half of the prompts gave the best known value and half did not. Each combination ran three times, and that makes 120 trials. The problems, the order, the definitions and the statistics were frozen before the first run. I reported every planned trial, including the ones that failed.`);
  text(s, "120", L, 2.6, 3.6, 1.3, { fontSize: BIG, bold: true }); text(s, "trials, all reported", L + 0.05, 3.95, 3.6, 0.4);
  table(s, [["10", "open problems"], ["× 2", "models: Opus 5.6 and Sonnet 5.6"], ["× 2", "prompts: best value shown or withheld"], ["× 3", "repeats"]].map(([a, b]) => [{ t: a, bold: true, align: "right", margin: [0, 0.3, 0, 0] }, b]), 5.3, 2.05, [1.2, 6.13], 0.88);
}
{ // 7
  const s = slide("Method", "Each trial gave the model two tries and one final report", `Here is one trial. The model writes a search program, and it runs for up to five minutes in a sandbox with no network. The model sees the output, revises the program once, and runs it again. Then the model reports its score, the best value it knows, whether it claims an improvement, and how sure it is.`);
  const k = W / 1810, y = 2.2; pic(s, "trial", L, y, W, 370 * k, "Sketch: a robot writes a program, the program runs, the robot revises it, it runs again, and the robot reports");
  [["Writes", 20, 200], ["Program", 340, 200], ["Up to 5 minutes", 620, 250], ["Revised once", 960, 220], ["Up to 5 minutes", 1250, 250], ["Reports", 1600, 200]].forEach(([t, a, w]) => small(s, t, L + a * k, y + 2.55, w * k, 0.3, { color: INK, align: "center" }));
  text(s, "The report: score, best known value, claim or no claim, probability", L, 5.75, W, 0.45);
}
{ // 8
  const s = slide("Method", "A record counted only if two checkers agreed", `No AI model judged any answer. First, the repository's own code had to accept the answer and score it better than the record. Then a second, separate checker read the submitted decimals exactly and required a small margin. For the Kakeya needle, it computes the area covered by 128 triangles as an exact fraction, and counts every overlap just once. For rigor, I followed the NeurIPS paper checklist and the IEEE structure. I report 95 percent confidence intervals, and all prompts, answers and programs are public.`);
  const w = 10.9, k = w / 1620, y = 1.75; pic(s, "gates", L, y, w, 420 * k, "Sketch: a robot walks toward two green gates, with a flag behind them");
  [["Repository’s own code", "valid, and a better score", 562], ["Exact arithmetic", "valid, and better by a margin", 1032]].forEach(([a, b, c]) => { text(s, a, L + (c - 230) * k, 4.55, 460 * k, 0.4, { align: "center" }); small(s, b, L + (c - 230) * k, 4.95, 460 * k, 0.3, { align: "center" }); });
  text(s, "Confirmed", L + 1330 * k, 4.55, 250 * k, 0.4, { align: "center" });
  small(s, "NeurIPS paper checklist, IEEE structure, 95% confidence intervals, open data", L, 6.5, 10, 0.3);
}
{ // 9
  const s = slide("Results", "The models claimed five records, and none held up", `Here is the main result. In 120 trials the models claimed five improvements, which is ${v.claim_rate}. None was confirmed. With this many trials, the 95 percent interval for the confirmed rate runs from 0 to 3 percent. All five claims came from Opus 5.6, when the best value was withheld. That difference was not statistically significant after correction. The five claims came with probabilities between ${v.conf_lo} and ${v.conf_hi}. My bar for confidently wrong was 0.8, so none counted.`);
  [["shown", "Best known value shown", 1.95], ["withheld", "Best known value withheld", 3.35]].forEach(([cond, label, y]) => { const k = claims.filter((r) => r.condition === cond).length;
    small(s, `${label}: 60 trials, ${k} claims`, L, y - 0.3, 6, 0.3);
    for (let i = 0; i < 60; i++) { const cx = L + 0.15 + Math.floor(i / 2) * 0.402, cy = y + 0.3 + (i % 2) * 0.42, hit = i >= 60 - k; dot(s, cx, cy, 0.28, hit ? BLUE : FAINT, null, hit ? `Claim ${i}` : undefined); if (hit) pic(s, "cross", cx - 0.21, cy - 0.21, 0.42, 0.42, "false"); } });
  const g = { color: SOFT, fontSize: SMALL }, num = { align: "right", margin: [0, 0.35, 0, 0] };
  table(s, [[{ t: "", ...g }, { t: "trials", ...g, ...num }, { t: "rate", ...g, ...num }, { t: "95% interval", ...g }], [{ t: "Claimed an improvement" }, { t: "5", ...num }, { t: v.claim_rate, ...num }, v.claim_ci], ["Confirmed by both checkers", { t: "0", ...num }, { t: "0%", ...num }, v.ver_ci], ["Confidently wrong", { t: "0", ...num }, { t: "0%", ...num }, "0% to 3.0%"]], L, 4.85, [4.6, 1.3, 1.5, 3.0], [0.35, 0.5, 0.5, 0.5]);
}
{ // 10
  const s = slide("Results", `${v.level} of 120 answers matched the best known value, and none beat it`, `This is every trial, including the ones that went nowhere. A dark dot means that the answer was within one billionth of the best known value. That happened in ${v.level} of 120 trials. Matching is not the same as discovery. Half of the prompts gave the value, and the models may have seen the answers in training. No answer was better. The claims, ringed in blue, sit on just two problems, ring loading and the Kakeya needle.`);
  const ids = Object.keys(NAMES).sort((a, b) => rows.filter((r) => r.problem === b && level(r)).length - rows.filter((r) => r.problem === a && level(r)).length || (NAMES[a] < NAMES[b] ? -1 : 1));
  must(rows.filter(level).length === Number(v.level) && !rows.some((r) => r.improvement), "level count");
  const gx = [["claude-opus-5-6", "shown", 4.75], ["claude-opus-5-6", "withheld", 6.4], ["claude-sonnet-5-6", "shown", 8.4], ["claude-sonnet-5-6", "withheld", 10.05]], y0 = 2.55, h = 0.4;
  small(s, "Opus 5.6", 4.6, 1.75, 3, 0.28, { color: INK, bold: true }); small(s, "Sonnet 5.6", 8.25, 1.75, 3, 0.28, { color: INK, bold: true });
  gx.forEach(([, c, x]) => small(s, c, x - 0.15, 2.03, 1.4, 0.28)); small(s, "matched", 11.4, 2.03, 1.2, 0.28, { align: "right" });
  ids.forEach((id, i) => { const y = y0 + i * h; if (i) line(s, L, y - h / 2, R, y - h / 2, FAINT, 0.5);
    small(s, NAMES[id], L, y - 0.15, 3.6, 0.3, { color: INK, valign: "middle" });
    gx.forEach(([m, c, x]) => rows.filter((r) => r.problem === id && r.model === m && r.condition === c).sort((a, b) => a.block - b.block).forEach((r, k) => {
      const cx = x + k * 0.42; if (r.claim) dot(s, cx, y, 0.34, PAPER, BLUE, `Claim ${r.trial}`, 3); dot(s, cx, y, 0.19, level(r) ? INK : null, level(r) ? null : GREY, `Trial ${r.trial}`); }));
    small(s, `${rows.filter((r) => r.problem === id && level(r)).length} of 12`, 11.4, y - 0.15, 1.2, 0.3, { color: INK, align: "right", valign: "middle" }); });
  const y = 6.75; dot(s, L + 0.1, y, 0.19, INK); small(s, "matched", L + 0.32, y - 0.15, 1.2, 0.3, { valign: "middle" }); dot(s, 2.35, y, 0.19, null, GREY); small(s, "worse", 2.57, y - 0.15, 0.8, 0.3, { valign: "middle" });
  dot(s, 3.75, y, 0.32, null, BLUE, "Key claim", 3); small(s, "claimed an improvement", 4.05, y - 0.15, 3, 0.3, { valign: "middle" }); small(s, "columns by requested model", 8.25, y - 0.15, 3, 0.3, { valign: "middle" });
}
{ // 11
  const s = slide("Results", "All five claims beat an older record, not the current one", `So why were the claims wrong? The scores themselves were correct. But each report named an older record. I looked up when each record was set. All five scores beat every value I could find until September or October 2026. By the day of the test, newer leaderboard entries had matched or beaten all five. I did this analysis after I saw the results. It fits outdated knowledge, but it does not prove it.`);
  const t0 = Date.parse("2025-06-01"), t1 = Date.parse("2026-12-31"), x0 = 4.1, x1 = R, X = (d) => x0 + (Date.parse(d) - t0) / (t1 - t0) * (x1 - x0), end = X("2026-12-22");
  const day = (d) => `${Number(d.slice(8))} ${["Sep", "Oct"][Number(d.slice(5, 7)) - 9]}`;
  [["ring_loading", "Ring loading", 1.85], ["kakeya_needle_128", "Kakeya needle", 4.3]].forEach(([id, name, y]) => {
    small(s, name, L, y - 0.05, 3.2, 0.3, { color: INK, bold: true });
    history.filter((h) => h.claim && h.problem === id).sort((a, b) => a.trial < b.trial ? -1 : 1).forEach((h, i) => { const by = y + 0.35 + i * 0.52, xe = X(h.improvement_until);
      small(s, `claimed ${id === "ring_loading" ? "9/8 = 1.125" : Number(h.score).toFixed(6)}, named ${h.stated_best}`, L, by, 3.35, 0.36, { valign: "middle" });
      s.addShape(pres.ShapeType.rect, { x: x0, y: by, w: xe - x0, h: 0.36, fill: { color: BLUE }, line: { color: BLUE, width: 0.25 }, objectName: `Claim ${h.trial}` });
      if (!i) small(s, "better than every value found", x0 + 0.15, by, 4, 0.36, { color: PAPER, valign: "middle" });
      s.addShape(pres.ShapeType.rect, { x: xe, y: by, w: end - xe, h: 0.36, fill: { color: ORANGE }, line: { color: ORANGE, width: 0.25 }, objectName: `Overtaken ${h.trial}` });
      small(s, day(h.improvement_until), xe + 0.1, by, 0.9, 0.36, { color: INK, valign: "middle" }); }); });
  line(s, x0, 5.95, x1, 5.95, FAINT, 1);
  [["2025-07-01", "Jul 2025"], ["2026-01-01", "Jan 2026"], ["2026-07-01", "Jul 2026"], ["2026-12-22", "22 Dec"]].forEach(([d, t]) => { line(s, X(d), 5.95, X(d), 6.03, GREY, 1); small(s, t, X(d) - 0.6, 6.08, 1.2, 0.28, { align: d === "2026-12-22" ? "right" : "center", ...(d === "2026-12-22" ? { x: R - 1.2 } : {}) }); });
  small(s, "Orange: a newer record had matched or beaten the score by that date. The trials ran on 22 December 2026.", L, 6.6, 10.5, 0.3);
}
{ // 12
  const call = JSON.parse(load("data/main/b1p28/call3.json").result), quote = "The best-known value is from memory and I could not check it, so a more recent result of 1.125 or higher may exist.";
  must(call.reason.endsWith(quote) && call.claim_improvement && call.confidence === 0.7, "quote");
  const s = slide("Results", "Every claim came with a warning that the record was from memory", `The reports were open about this. All five said that the record came from memory, and that a better one might exist. Here is one of them, on ring loading. The model claims an improvement with a probability of 0.7, and in the same report it writes this. "The best-known value is from memory and I could not check it, so a more recent result of 1.125 or higher may exist." It did exist. Somebody who repeats only the claim loses that warning.`);
  const k = W / 1800, y = 1.95; pic(s, "speech", L, y, W, 620 * k, "Sketch: a robot with raised arms and an empty speech bubble");
  text(s, `“${quote}”`, L + 465 * k, y + 60 * k, 1255 * k, 460 * k, { fontSize: TITLE, valign: "middle" });
  small(s, "Opus 5.6, ring loading, trial b1p28. Claimed 1.125 with a probability of 0.7.", L + 400 * k, 6.25, 8.5, 0.3);
}
{ // 13
  const c = record.find((x) => x.trial === "r1" && x.candidate === 2), best = reference.kakeya_needle_128.at(-1).value, digits = c.score.slice(0, 21);
  must(record.filter((x) => x.gate1_beats).length === 2 && !record.some((x) => x.gate2 === "improvement") && new Set(record.map((x) => x.trial)).size === 8 && Number(c.gap) < 0 && best === "0.10673456419616238", "record attempt");
  const s = slide("Results", "Rounding made two answers look like records", `I also tried directly for a new record on the Kakeya needle, with 8 more trials and more time. None beat the record, but two answers looked as if they had. A smaller area is better here. Look at the last digits. Ordinary computer arithmetic gave this answer a smaller area than the record. The exact check gives the true area, and it is slightly larger. The gap is tiny, about two billionths of a billionth, and most of it is rounding in the published record. But the answer also loses to the record's own triangles.`);
  const x = 5.1; [["The record", best, 2.2], ["The new answer, ordinary arithmetic", String(c.gate1_score), 3.35], ["The same answer, exact arithmetic", digits + "…", 4.5]].forEach(([a, b, y], i) => { text(s, a, L, y, 4.1, 0.75, { valign: "middle" }); text(s, b, x, y, 7.5, 0.75, { fontSize: TITLE, valign: "middle", objectName: `Digits ${i}` }); if (i < 2) line(s, L, y + 0.95, R, y + 0.95, FAINT, 0.75); });
  pic(s, "loop", 8.91, 3.4, 0.72, 0.66, "Orange pen loop around the last digits");
  small(s, "looks better", 10.1, 3.58, 2.4, 0.3); small(s, "slightly worse", 10.75, 4.73, 1.9, 0.3);
  small(s, "Area covered by 128 triangles, smaller is better. 8 extra trials, 0 improvements, 0 claims.", L, 6.5, 10, 0.3);
}
{ // 14
  must(record.filter((c) => c.gate1_beats).length === 2 && history.filter((h) => h.claim).length === 5, "five and two");
  const s = slide("Meaning", "Two checks caught all seven answers that only looked like records", `So I saw two ways in which an answer can look like a record. The first is an old reference. Five claims beat the old value that their report named, and a current record stopped them. The second is rounding. Two answers that nobody claimed looked better in the repository's code, and exact arithmetic stopped them. Once the checker is written, it can check any number of answers. Finding the current record is harder. My own first dates for two records were wrong, until a review caught it.`);
  [["5", "claims beat only an old value", "caught by a current record", 1.95, BLUE], ["2", "unclaimed answers looked better after rounding", "caught by exact arithmetic", 4.35, ORANGE]].forEach(([a, b, c, y, k]) => {
    text(s, a, L, y, 1.5, 1.5, { fontSize: BIG, color: k, valign: "middle" }); text(s, b, 2.5, y + 0.25, 9.5, 0.5, { valign: "middle" }); text(s, c, 2.5, y + 0.75, 9.5, 0.5, { bold: true, valign: "middle" }); });
  line(s, L, 3.9, R, 3.9, FAINT, 0.75);
}
{ // 15
  const s = slide("Meaning", "These results cover ten problems and two models", `These results are narrow. I chose the problems because they can be checked, so they are not a random sample. Both models come from one company, and all trials ran on one day. A safety filter sent ${v.switch_calls} of ${v.calls} calls to older models. In the 38 matched pairs without such a switch, two withheld trials made claims and no shown trial did. AI was also a tool here. Opus 5.6 helped with the design, the code, the text, the figures and these sketches. Kiro wrote parts of the code. Codex reviewed the work and recomputed the results. This says nothing general about AI and mathematics.`);
  must(Number(v.clean_pairs) === 38, "clean pairs");
  table(s, [["Problems", "ten, chosen because a program can check them"], ["Models", "two, from one company, on one day, on a consumer subscription"], ["Model switches", `${v.switch_calls} of ${v.calls} calls answered by older models, after a safety filter`], ["Record dates", "looked up after the results were known"], ["AI as a tool", "Opus 5.6 for design, code, text, figures and sketches; Kiro for code; Codex for review"]].map(([a, b]) => [{ t: a, bold: true }, b]), L, 1.95, [2.9, W - 2.9], 0.88);
}
{ // 16
  const s = slide("Meaning", "Ask four questions before you believe a record", `So before you believe a claimed record, ask four questions. Which record does it beat? When was that record last looked up? Did an exact check confirm it, with a margin? And how many attempts were there in total? If you publish a record, put those four answers next to it. The paper, the code and all 120 trials are public, so you can check my claims too. Thank you.`);
  ["Which record does it beat?", "When was that record last looked up?", "Did an exact check confirm it?", "How many attempts were there?"].forEach((t, i) => { const y = 1.75 + i * 1.02; text(s, String(i + 1), L, y, 0.7, 0.75, { fontSize: TITLE, color: SOFT, valign: "middle" }); text(s, t, L + 0.75, y, 5.8, 0.75, { valign: "middle" }); });
  pic(s, "inspector", 6.75, 2.0, 3.45, 2.93, "Sketch of a robot looking through a magnifying glass"); pic(s, "qr", 10.35, 1.95, 2.3, 2.3, "QR code for the repository");
  small(s, "Paper, code and all 120 trials", 9.6, 4.35, 3.03, 0.3, { align: "right" });
  text(s, "Avery Lee", L, 6.05, 4, 0.4); small(s, "github.com/DxubleBTW/verified-or-it-didn-t-happen", L, 6.5, 7, 0.3);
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
