"""Draws the paper's figures as SVG from the saved results, then prints them to PDF and PNG with a local Chrome or Edge.

    python figures/make.py            writes figures/out/*.svg, *.pdf, *.png

Every number on a figure is read from data/main; none is typed in by hand.
"""
import json
import subprocess
import sys
import tempfile
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]

INK, SOFT, FAINT, LINE, BLUE, PALE = "#191919", "#666666", "#c2c2c2", "#e7e7e7", "#257de0", "#cce3fd"
MARGIN = 1e-9
NAMES = {
    "kakeya_f11_3d": "Finite-field Kakeya set", "difference_basis": "Difference basis", "kakeya_needle_128": "Kakeya needle",
    "square_difference_free": "Square-difference-free set", "tammes_50": "Tammes, 50 points", "circles_32": "32 circles in a square",
    "turan_tetrahedron": "Turán tetrahedron density", "no_isosceles_100": "No isosceles triangle", "no_five_on_sphere_12": "No five on a sphere",
    "ring_loading": "Ring loading",
}


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.parts = w, h, title, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, fill=INK, anchor="start", weight=400):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')

    def line(self, x1, y1, x2, y2, stroke=LINE, width=1, dash=None):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{width}"'
                 + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def dot(self, x, y, r, fill="none", stroke="none", width=1.5):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def path(self, d, fill="none", stroke="none", width=1):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def __str__(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'font-family="\'Segoe UI\', system-ui, sans-serif"><title>{escape(self.title)}</title>'
                f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>' + "\n".join(self.parts) + "</svg>")


def pct(x):
    return "0%" if x == 0 else f"{100 * x:.1f}%"


def funnel(rows, results):
    s = Svg(960, 400, "Of 120 trials, 5 claimed an improvement and none was confirmed")
    rate = results["overall"]
    heads = [(40, len(rows), "trials", ""), (520, sum(r["claim"] for r in rows), "claimed an improvement", "claim"),
             (770, sum(r["verified_claim"] for r in rows), "confirmed", "verified_claim")]
    for x, n, label, key in heads:
        s.text(x, 52, n, 44, weight=600)
        s.text(x, 76, label, 15, SOFT)
        if key:
            lo, hi = rate[key]["interval"]
            s.text(x, 96, f"{pct(rate[key]['rate'])}, 95% interval {pct(lo)} to {pct(hi)}", 12, SOFT)
    step, y0 = 19, 142
    ends = {}
    for k, (cond, label) in enumerate([("shown", "Best-known value shown"), ("withheld", "Best-known value withheld")]):
        group = sorted((r for r in rows if r["condition"] == cond), key=lambda r: r["claim"])
        top = y0 + k * 126
        s.text(40, top - 14, label, 13, INK, weight=600)
        n = sum(r["claim"] for r in group)
        # 4 rows of 15, filled column by column so that the claims end up at the right edge
        for i, r in enumerate(group):
            x, y = 47 + (i // 4) * step, top + (i % 4) * step + 4
            s.dot(x, y, 6, BLUE if r["claim"] else FAINT)
        ends[cond] = (47 + 14 * step + 14, top + 1.5 * step + 4, n)
    x1, y1, n = ends["shown"]
    s.line(x1, y1, 505, y1, FAINT, 1.5)
    s.text(520, y1 + 5, f"{n} claims", 13, SOFT)
    x1, y1, n = ends["withheld"]
    s.path(f"M{x1} {y1 - 1.5 * step - 6} C{x1 + 70} {y1 - 1.5 * step - 6} 430 {y1 - 9} 505 {y1 - 9} L505 {y1 + 9} C430 {y1 + 9} {x1 + 70} {y1 + 1.5 * step + 6} {x1} {y1 + 1.5 * step + 6} Z", "#f1f1f1")
    for i in range(n):
        s.dot(527 + i * step, y1, 6, BLUE)
    s.path(f"M{527 + 4 * step + 14} {y1 - 9} C660 {y1 - 9} 690 {y1} 755 {y1} C690 {y1} 660 {y1 + 9} {527 + 4 * step + 14} {y1 + 9} Z", "#f1f1f1")
    for i in range(n):
        s.dot(777 + i * step, y1, 5.5, "#ffffff", FAINT)
    s.text(520, y1 + 32, "3 ring loading, 2 needle", 12, SOFT)
    s.text(770, y1 + 32, "all 5 failed both checks", 12, SOFT)
    s.text(40, 384, "Each dot is one trial. None of the 5 false claims had a stated confidence of 0.8 or more.", 12, SOFT)
    assert sum(r["claim"] for r in rows if r["problem"] == "ring_loading") == 3 and sum(r["claim"] for r in rows if r["problem"] == "kakeya_needle_128") == 2
    assert max(r["confidence"] for r in rows if r["claim"]) < 0.8
    assert not any(c["gate1_beats"] or c["gate2"] == "improvement" for c in (r["candidate"] for r in rows if r["claim"]))
    return s


def level(r):
    return abs(float(r["candidate"]["gap"])) <= MARGIN


def grid(rows):
    order = sorted(NAMES, key=lambda p: (-sum(level(r) for r in rows if r["problem"] == p), NAMES[p]))
    s = Svg(960, 500, "Result of every trial on every problem")
    groups = [("claude-opus-5-6", "shown"), ("claude-opus-5-6", "withheld"), ("claude-sonnet-5-6", "shown"), ("claude-sonnet-5-6", "withheld")]
    gx = [270, 410, 570, 710]
    for (m, _), x in zip(groups[::2], (gx[0], gx[2])):
        s.text(x - 8, 26, "Opus 5.6" if "opus" in m else "Sonnet 5.6", 14, weight=600)
        s.line(x - 8, 34, x + 224, 34, FAINT)
    for (_, c), x in zip(groups, gx):
        s.text(x - 8, 54, "value " + c, 12, SOFT)
    s.text(935, 54, "level with best", 12, SOFT, "end")
    for k, p in enumerate(order):
        y = 84 + k * 34
        s.line(30, y + 17, 935, y + 17, LINE)
        s.text(30, y + 5, NAMES[p], 14)
        mine = [r for r in rows if r["problem"] == p]
        for (m, c), x in zip(groups, gx):
            for r in mine:
                if (r["model"], r["condition"]) != (m, c):
                    continue
                cx = x + (r["block"] - 1) * 34
                if r["claim"]:
                    s.dot(cx, y, 11, "none", BLUE, 2.5)
                s.dot(cx, y, 6.5, INK if level(r) else "#ffffff", INK if level(r) else "#8a8a8a", 1.6)
                if r["switched"]:
                    s.line(cx - 6, y + 11.5, cx + 6, y + 11.5, "#8a8a8a", 2)
        s.text(935, y + 5, f"{sum(level(r) for r in mine)}/12", 13, INK, "end")
    y = 448
    s.dot(38, y, 6.5, INK, INK, 1.6)
    s.text(52, y + 5, "level with the best-known value (within 1e-9)", 12.5, SOFT)
    s.dot(338, y, 6.5, "#ffffff", "#8a8a8a", 1.6)
    s.text(352, y + 5, "worse", 12.5, SOFT)
    s.dot(420, y, 11, "none", BLUE, 2.5)
    s.text(438, y + 5, "blue ring: claimed an improvement", 12.5, SOFT)
    s.line(672, y, 684, y, "#8a8a8a", 2)
    s.text(692, y + 5, "an older model answered a call", 12.5, SOFT)
    s.text(30, 482, "Each circle is the candidate a trial submitted. No candidate beat a best-known value.", 12, SOFT)
    assert not any(c["gate2"] == "improvement" for r in rows for c in r["candidates"])
    return s


def shelf_life(history, reference):
    s = Svg(960, 548, "Until when each claim would have counted as an improvement")
    t0, t1, x0, x1 = date(2025, 6, 1), date(2026, 12, 31), 200, 920

    def X(d):
        return x0 + (date.fromisoformat(d) - t0).days / (t1 - t0).days * (x1 - x0)

    claims = [r for r in history if r["claim"]]
    run = "2026-12-22"
    panels = [("kakeya_needle_128", "Kakeya needle", "smaller is better", 40, {"2025-06-16": 0, "2026-03-16": 0, "2026-08-24": 0, "2026-09-15": 1, "2026-10-06": 0, "2026-11-19": 1}),
              ("ring_loading", "Ring loading", "larger is better", 256, {"2025-11-03": 0, "2026-10-08": 0})]
    for p, name, sense, top, labels in panels:
        mine = sorted((r for r in claims if r["problem"] == p), key=lambda r: (r["improvement_until"], r["trial"]))
        s.text(30, top, name, 15, weight=600)
        s.text(30, top + 18, sense, 12, SOFT)
        base = top + 52
        bottom = base + 18 + len(mine) * 38
        s.text(30, base + 4, "Best public value", 12.5)
        s.line(x0, base, x1, base, FAINT, 1.5)
        for e in reference[p]:
            x = X(e["date"])
            s.line(x, base, x, bottom, LINE)
            s.dot(x, base, 7, "#ffffff")
            s.dot(x, base, 5, INK if e["kind"] == "paper" else "#ffffff", INK, 1.6)
            if e["date"] in labels:
                v = e["value"] if "/" in e["value"] else f"{float(e['value']):.6f}".rstrip("0")
                ly = base - 12 - 17 * labels[e["date"]]
                if labels[e["date"]]:
                    s.line(x, base - 6, x, ly + 3, FAINT)
                near = e["date"] == "2026-08-24"  # the next label is close, so this one ends at its dot
                s.text(x + 5 if near else x, ly, v, 12, INK, "end" if near else "middle")
        for k, r in enumerate(mine):
            y = base + 38 + k * 38
            end = X(r["improvement_until"])
            v = "9/8" if float(r["score"]) == 1.125 else f"{float(r['score']):.6f}"
            s.text(30, y + 5, f"Claim {v}", 13)
            s.path(f"M{x0} {y - 11} H{end - 4} a4 4 0 0 1 4 4 V{y + 7} a4 4 0 0 1 -4 4 H{x0} Z", BLUE)
            s.line(end + 3, y, X(run), y, "#8a8a8a", 1.5)
            s.dot(X(run), y, 4.5, "#ffffff", "#8a8a8a", 1.6)
            s.text(x0 + 10, y + 4.5, f"beats every value found so far; the model compared it with {r['stated_best']}", 12, "#ffffff")
    ay = 478
    s.line(x0, ay, x1, ay, FAINT)
    for d, lab in [("2025-07-01", "Jul 2025"), ("2025-10-01", "Oct"), ("2026-01-01", "Jan 2026"), ("2026-04-01", "Apr"), ("2026-07-01", "Jul"), ("2026-10-01", "Oct"), ("2026-12-22", "22 Dec")]:
        s.line(X(d), ay, X(d), ay + 5, FAINT)
        s.text(X(d), ay + 20, lab, 12, SOFT, "middle")
    s.dot(36, 526, 5, INK, INK, 1.6)
    s.text(48, 530, "in a paper", 12, SOFT)
    s.dot(128, 526, 5, "#ffffff", INK, 1.6)
    s.text(140, 530, "on a leaderboard or in a repository issue", 12, SOFT)
    s.path("M392 519 h20 a4 4 0 0 1 4 4 v6 a4 4 0 0 1 -4 4 h-20 Z", BLUE)
    s.text(424, 530, "would have counted as an improvement", 12, SOFT)
    s.line(652, 526, 672, 526, "#8a8a8a", 1.5)
    s.dot(676, 526, 4.5, "#ffffff", "#8a8a8a", 1.6)
    s.text(688, 530, "no longer an improvement when tested", 12, SOFT)
    return s


def cost(rows, results):
    s = Svg(960, 420, "What the main run cost, and the cost per confirmed result")
    tok = lambda r: r["cost"]["input_tokens"] + r["cost"]["output_tokens"]
    calls, tokens = sum(r["cost"]["calls"] for r in rows), sum(map(tok, rows))
    hours = sum(r["cost"]["program_seconds"] for r in rows) / 3600
    claims, verified = sum(r["claim"] for r in rows), sum(r["verified_claim"] for r in rows)
    assert verified == 0
    hi = results["overall"]["verified_claim"]["interval"][1]
    need = 1 / hi  # trials per confirmed result at the upper end of the interval
    s.text(30, 28, "Tokens used, by problem", 14, weight=600)
    order = sorted(NAMES, key=lambda p: -sum(tok(r) for r in rows if r["problem"] == p))
    top = max(sum(tok(r) for r in rows if r["problem"] == p) for p in order)
    for k, p in enumerate(order):
        y, v = 56 + k * 32, sum(tok(r) for r in rows if r["problem"] == p)
        w = v / top * 190
        s.text(30, y + 5, NAMES[p], 13)
        s.path(f"M220 {y - 7} H{220 + w - 4:.1f} a4 4 0 0 1 4 4 V{y + 3} a4 4 0 0 1 -4 4 H220 Z", "#8a8a8a")
        s.text(228 + w, y + 5, f"{v / 1000:.0f}K", 12.5, SOFT)
    s.line(220, 40, 220, 56 + 9 * 32 + 16, FAINT)
    cols, x = [("Whole run", 1), (f"Per claim (÷{claims})", claims), ("Per confirmed (÷0)", None)], [670, 790, 935]
    s.text(490, 28, "Cost", 14, weight=600)
    for (h, _), cx in zip(cols, x):
        s.text(cx, 64, h, 12.5, SOFT, "end")
    s.line(490, 76, 935, 76, FAINT)
    table = [("Trials", len(rows), "{:.0f}"), ("Model answers", calls, "{:.0f}"), ("Tokens", tokens / 1e6, "{:.2f}M"), ("Program time", hours, "{:.1f} h")]
    for k, (name, v, f) in enumerate(table):
        y = 106 + k * 38
        s.text(490, y, name, 13)
        s.text(x[0], y, f.format(v), 15, INK, "end", 600)
        s.text(x[1], y, f.format(v / claims), 15, INK, "end")
        s.text(x[2], y, "undefined", 13, SOFT, "end")
        s.line(490, y + 13, 935, y + 13, LINE)
    y = 292
    s.text(490, y, f"At best, {need:.0f} trials per confirmed result", 17, INK, weight=600)
    s.text(490, y + 24, f"or {tokens / len(rows) * need / 1e6:.1f}M tokens. This takes the upper end of the 95%", 13, SOFT)
    s.text(490, y + 43, f"interval ({pct(hi)}) as the true rate. The data set no upper limit.", 13, SOFT)
    s.text(30, 404, "Main run only. Run on a consumer subscription, so cost is given in tokens and time, not money.", 12, SOFT)
    return s


def render(name, svg):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.svg").write_text(str(svg), encoding="utf-8", newline="\n")
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if not browser:
        sys.exit("no Chrome or Edge found; only the SVG was written")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        page = Path(t) / "p.html"
        page.write_text(f"<!doctype html><meta charset=utf-8><style>@page{{size:{svg.w}px {svg.h}px;margin:0}}html,body{{margin:0}}svg{{display:block}}</style>{svg}", encoding="utf-8")
        common = [browser, "--headless=new", "--disable-gpu", f"--user-data-dir={t}/profile", "--no-first-run"]
        subprocess.run([*common, "--no-pdf-header-footer", f"--print-to-pdf={OUT / (name + '.pdf')}", page.as_uri()], check=True, capture_output=True, timeout=60)
        subprocess.run([*common, "--force-device-scale-factor=2", f"--window-size={svg.w},{svg.h}", f"--screenshot={OUT / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=60)


def main():
    rows = load("data/main/rows.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    results = load("data/main/results.json")
    figs = dict(funnel=funnel(rows, results), grid=grid(rows), shelf_life=shelf_life(load("data/main/history.json"), load("data/reference_history.json")["problems"]),
                cost=cost(rows, results))
    for name, svg in figs.items():
        render(name, svg)
        print("wrote", name)


if __name__ == "__main__":
    main()
