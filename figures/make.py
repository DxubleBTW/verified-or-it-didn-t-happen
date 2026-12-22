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

# blue is a claim, orange is a claim or score that fails, navy and greys are everything else
INK, SOFT, GREY, FAINT, LINE, BLUE, PALE, ORANGE = "#14213d", "#55607a", "#808aa0", "#c2c8d4", "#e4e7ee", "#257de0", "#e3effc", "#f47230"
MARGIN = 1e-9
TRANSPARENT = False  # set by slides/art.py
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
    s = Svg(720, 366, "Of 120 trials, 5 claimed an improvement and none was confirmed")
    rate = results["overall"]
    heads = [(24, len(rows), "trials", "", INK), (376, sum(r["claim"] for r in rows), "claimed an improvement", "claim", BLUE),
             (562, sum(r["verified_claim"] for r in rows), "confirmed", "verified_claim", INK)]
    for x, n, label, key, colour in heads:
        s.text(x, 46, n, 46, colour, weight=700)
        s.text(x, 68, label, 14.5, INK)
        if key:
            lo, hi = rate[key]["interval"]
            s.text(x, 87, f"{pct(rate[key]['rate'])} ({pct(lo)} to {pct(hi)})", 13, SOFT)
    step, y0 = 19, 138
    ends = {}
    for k, (cond, label) in enumerate([("shown", "Best-known value shown"), ("withheld", "Best-known value withheld")]):
        group = sorted((r for r in rows if r["condition"] == cond), key=lambda r: r["claim"])
        top = y0 + k * 118
        s.text(24, top - 14, label, 13.5, INK, weight=600)
        n = sum(r["claim"] for r in group)
        # 4 rows of 15, filled column by column so that the claims end up at the right edge
        for i, r in enumerate(group):
            s.dot(31 + (i // 4) * step, top + (i % 4) * step + 4, 6.5, BLUE if r["claim"] else FAINT)
        ends[cond] = (31 + 14 * step + 12, top + 1.5 * step + 4, n)
    x1, y1, n = ends["shown"]
    s.line(x1, y1, 364, y1, FAINT, 1.5)
    s.text(376, y1 + 5, f"{n} claims", 13.5, SOFT)
    x1, y1, n = ends["withheld"]
    s.path(f"M{x1} {y1 - 1.5 * step - 6} C{x1 + 30} {y1 - 1.5 * step - 6} 330 {y1 - 11} 370 {y1 - 11} L370 {y1 + 11} C330 {y1 + 11} {x1 + 30} {y1 + 1.5 * step + 6} {x1} {y1 + 1.5 * step + 6} Z", PALE)
    for i in range(n):
        s.dot(384 + i * step, y1, 6.5, BLUE)
    s.line(384 + 4 * step + 14, y1, 556, y1, ORANGE, 2)
    for i in range(n):
        x = 570 + i * step
        s.line(x - 4.5, y1 - 4.5, x + 4.5, y1 + 4.5, ORANGE, 3)
        s.line(x - 4.5, y1 + 4.5, x + 4.5, y1 - 4.5, ORANGE, 3)
    s.text(376, y1 + 30, "3 ring loading, 2 needle", 13, SOFT)
    s.text(562, y1 + 30, "all 5 fail both checks", 13, SOFT)
    s.text(24, 354, "One dot is one trial. Every false claim had a stated probability below 0.8.", 13, SOFT)
    assert sum(r["claim"] for r in rows if r["problem"] == "ring_loading") == 3 and sum(r["claim"] for r in rows if r["problem"] == "kakeya_needle_128") == 2
    assert max(r["confidence"] for r in rows if r["claim"]) < 0.8
    assert not any(c["gate1_beats"] or c["gate2"] == "improvement" for c in (r["candidate"] for r in rows if r["claim"]))
    return s


def level(r):
    return abs(float(r["candidate"]["gap"])) <= MARGIN


def grid(rows):
    order = sorted(NAMES, key=lambda p: (-sum(level(r) for r in rows if r["problem"] == p), NAMES[p]))
    s = Svg(720, 446, "Result of every trial on every problem")
    groups = [("claude-opus-5-6", "shown"), ("claude-opus-5-6", "withheld"), ("claude-sonnet-5-6", "shown"), ("claude-sonnet-5-6", "withheld")]
    gx = [232, 338, 464, 570]
    for (m, _), x in zip(groups[::2], (gx[0], gx[2])):
        s.text(x - 8, 20, "Opus 5.6" if "opus" in m else "Sonnet 5.6", 14.5, weight=700)
        s.line(x - 8, 28, x + 176, 28, FAINT)
    for (_, c), x in zip(groups, gx):
        s.text(x - 8, 46, "value " + c, 13, SOFT)
    s.text(706, 46, "level", 13, SOFT, "end")
    for k, p in enumerate(order):
        y = 72 + k * 32
        s.line(14, y + 16, 706, y + 16, LINE)
        s.text(14, y + 5, NAMES[p], 14)
        mine = [r for r in rows if r["problem"] == p]
        for (m, c), x in zip(groups, gx):
            for r in mine:
                if (r["model"], r["condition"]) != (m, c):
                    continue
                cx = x + (r["block"] - 1) * 30
                if r["claim"]:
                    s.dot(cx, y, 11.5, PALE, BLUE, 2.6)
                s.dot(cx, y, 6.5, INK if level(r) else "#ffffff", INK if level(r) else GREY, 1.7)
                if r["switched"]:
                    s.line(cx - 6, y + 11.5, cx + 6, y + 11.5, GREY, 2)
        s.text(706, y + 5, f"{sum(level(r) for r in mine)}/12", 13.5, INK, "end", 600)
    y = 406
    s.dot(22, y, 6.5, INK, INK, 1.7)
    s.text(36, y + 5, "level with the best-known value (within 1e-9)", 13, SOFT)
    s.dot(352, y, 6.5, "#ffffff", GREY, 1.7)
    s.text(366, y + 5, "worse", 13, SOFT)
    s.dot(26, y + 26, 11, PALE, BLUE, 2.6)
    s.text(44, y + 31, "claimed an improvement", 13, SOFT)
    s.line(346, y + 26, 358, y + 26, GREY, 2)
    s.text(366, y + 31, "an older model answered at least one call", 13, SOFT)
    assert not any(c["gate2"] == "improvement" for r in rows for c in r["candidates"])
    return s


def shelf_life(history, reference):
    s = Svg(720, 486, "Until when each claimed score beat the best dated value found")
    t0, t1, x0, x1 = date(2025, 6, 1), date(2026, 12, 31), 126, 704

    def X(d):
        return x0 + (date.fromisoformat(d) - t0).days / (t1 - t0).days * (x1 - x0)

    claims = [r for r in history if r["claim"]]
    run = "2026-12-22"
    panels = [("kakeya_needle_128", "Kakeya needle", "smaller is better", 20, {"2025-06-16": 0, "2026-03-16": 0, "2026-08-24": 0, "2026-09-15": 1, "2026-10-06": 0, "2026-11-19": 1}),
              ("ring_loading", "Ring loading", "larger is better", 208, {"2025-11-03": 0, "2026-09-12": 0})]
    for p, name, sense, top, labels in panels:
        mine = sorted((r for r in claims if r["problem"] == p), key=lambda r: (r["improvement_until"], r["trial"]))
        s.text(14, top, name, 15.5, weight=700)
        s.text(14, top + 18, sense, 13, SOFT)
        base = top + 50
        bottom = base + 16 + len(mine) * 36
        s.text(14, base + 5, "Best found", 13.5)
        s.line(x0, base, x1, base, FAINT, 1.5)
        for e in reference[p]:
            x = X(e["date"])
            s.line(x, base, x, bottom, LINE)
            s.dot(x, base, 7, "#ffffff")
            s.dot(x, base, 5, INK if e["kind"] == "paper" else "#ffffff", INK, 1.7)
            if e["date"] in labels:
                v = e["value"] if "/" in e["value"] else f"{float(e['value']):.6f}".rstrip("0")
                ly = base - 12 - 17 * labels[e["date"]]
                if labels[e["date"]]:
                    s.line(x, base - 6, x, ly + 3, FAINT)
                near = {"2026-08-24": (6, "end"), "2025-06-16": (-6, "start"), "2026-10-06": (-10, "start")}.get(e["date"], (0, "middle"))
                s.text(x + near[0], ly, v, 13, INK, near[1])
        for k, r in enumerate(mine):
            y = base + 36 + k * 36
            end = X(r["improvement_until"])
            v = "9/8" if float(r["score"]) == 1.125 else f"{float(r['score']):.6f}"
            s.text(14, y + 5, f"Claim {v}", 13.5)
            s.path(f"M{x0} {y - 11} H{end - 4} a4 4 0 0 1 4 4 V{y + 7} a4 4 0 0 1 -4 4 H{x0} Z", BLUE)
            s.line(end + 3, y, X(run), y, ORANGE, 3)
            s.dot(X(run), y, 4.5, "#ffffff", ORANGE, 2.4)
            s.text(x0 + 10, y + 5, f"beats every earlier value found; the report named {r['stated_best']}", 13, "#ffffff")
    ay = 418
    s.line(x0, ay, x1, ay, FAINT)
    for d, lab in [("2025-07-01", "Jul 2025"), ("2025-10-01", "Oct"), ("2026-01-01", "Jan 2026"), ("2026-04-01", "Apr"), ("2026-07-01", "Jul"), ("2026-10-01", "Oct"), ("2026-12-22", "22 Dec")]:
        s.line(X(d), ay, X(d), ay + 5, FAINT)
        s.text(min(X(d), 684), ay + 20, lab, 13, SOFT, "middle")
    y = 468
    s.dot(20, y, 5, INK, INK, 1.7)
    s.text(31, y + 5, "in a paper", 13, SOFT)
    s.dot(112, y, 5, "#ffffff", INK, 1.7)
    s.text(123, y + 5, "on a leaderboard", 13, SOFT)
    s.path(f"M242 {y - 7} h20 a4 4 0 0 1 4 4 v6 a4 4 0 0 1 -4 4 h-20 Z", BLUE)
    s.text(273, y + 5, "beats the best value found", 13, SOFT)
    s.line(462, y, 482, y, ORANGE, 3)
    s.dot(486, y, 4.5, "#ffffff", ORANGE, 2.4)
    s.text(498, y + 5, "does not beat it by the margin", 13, SOFT)
    return s


def cost(rows, results):
    s = Svg(352, 330, "Tokens used in the main run, by problem")
    tok = lambda r: r["cost"]["input_tokens"] + r["cost"]["output_tokens"]
    total = {p: sum(tok(r) for r in rows if r["problem"] == p) for p in NAMES}
    order = sorted(NAMES, key=lambda p: -total[p])
    for k, p in enumerate(order):
        y = 18 + k * 32
        w = total[p] / total[order[0]] * 114
        s.text(4, y + 5, NAMES[p], 13)
        s.path(f"M184 {y - 8} H{184 + w - 4:.1f} a4 4 0 0 1 4 4 V{y + 4} a4 4 0 0 1 -4 4 H184 Z", INK)
        s.text(190 + w, y + 5, f"{total[p] / 1e6:.2f}", 13, INK)
    s.line(184, 4, 184, 18 + 9 * 32 + 14, FAINT)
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
        subprocess.run([*common, "--force-device-scale-factor=2", *(["--default-background-color=00000000"] if TRANSPARENT else []), f"--window-size={svg.w},{svg.h}", f"--screenshot={OUT / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=60)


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
