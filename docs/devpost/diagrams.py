"""Draws the diagrams for the Devpost page into docs/devpost/ with the pen from slides/sketch.py.

The lines are wobbled by code; nobody drew them by hand. Scores, dates and counts are read from the saved results.
The lettering is Segoe Print, which comes with Windows.

    uv run --no-project python -X utf8 docs/devpost/diagrams.py            all of them
    uv run --no-project python -X utf8 docs/devpost/diagrams.py claims     one of them
"""
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from fractions import Fraction
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "slides"))
from sketch import BLUE, GREEN, INK, ORANGE, PENCIL, YELLOW, Pen, make, objects  # noqa: E402

GRAY, FADED = "#6c727c", "#8b919b"
ROWS = make.load("data/main/rows.json")
ROWS = ROWS if isinstance(ROWS, list) else ROWS["rows"]
TRIAL = {r["trial"]: r for r in ROWS}
W, H = 1500, 1000


class Sheet(Pen):
    """A pen that can also write."""

    def write(self, x, y, s, size=26, colour=INK, anchor="start", bold=False, lead=1.38):
        for i, part in enumerate(str(s).split("\n")):
            turn = self.r.uniform(-.25, .25)
            self.out.append(f'<text x="{x}" y="{y + i * size * lead:.1f}" font-family="Segoe Print" font-size="{size}" fill="{colour}" text-anchor="{anchor}"'
                            f' font-weight="{700 if bold else 400}" transform="rotate({turn:.2f} {x} {y})">{escape(part)}</text>')

    def line(self, x1, y1, x2, y2, colour=INK, **k):
        if math.dist((x1, y1), (x2, y2)) > 500:  # a long line should still pass through the marks on it
            self.stroke([(x1, y1), (x2, y2)], colour, **k)
        else:
            super().line(x1, y1, x2, y2, colour, **k)

    def title(self, s, sub):
        self.write(60, 88, s, 50, bold=True)
        self.write(62, 138, sub, 25, GRAY)

    def card(self, x, y, w, h, label="", notes="", colour=INK, size=30, **k):
        self.box(x, y, w, h, colour, r=14, **k)
        lines = notes.split("\n") if notes else []
        top = y + h / 2 + size * .33 - len(lines) * 15
        self.write(x + w / 2, top, label, size, anchor="middle", bold=True)
        self.write(x + w / 2, top + 36, notes, 21, GRAY, "middle")

    def shade(self, x, y, w, h, colour, gap=11, opacity=.5, **k):
        self.hatch([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], colour, gap=gap, w=2.4, opacity=opacity, **k)

    def dashes(self, *pts, colour=GRAY, w=2.6):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            n = max(1, round(math.dist((x1, y1), (x2, y2)) / 20))
            for i in range(n):
                a, b = i / n, (i + .58) / n
                self.line(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b, colour, w=w)

    def number(self, x, y, n):
        self.circle(x, y, 23, w=3)
        self.write(x, y + 10, n, 25, anchor="middle", bold=True)

    def cross(self, x, y, r=15, colour=ORANGE, w=6):
        self.line(x - r, y - r, x + r, y + r, colour, w=w)
        self.line(x + r, y - r, x - r, y + r, colour, w=w)

    def tick(self, x, y, r=15, colour=GREEN, w=6):
        self.stroke([(x - r, y), (x - r * .3, y + r * .8), (x + r, y - r)], colour, w=w)


def glance(p):
    p.title("The study, at a glance", "One plan, then 120 trials. Steps 2 to 6 happened in every one of them.")
    steps = [("Plan", "Ten problems, 120 trials.\nEvery rule was written\ndown before the first run."),
             ("Ask", "Two models. Half the\nprompts give the best-known\nvalue. Half leave it out."),
             ("Search", "The model writes a program\nthat looks for a better\nanswer. No web, no tools."),
             ("Revise", "It reads what the program\nprinted and writes one\nmore version."),
             ("Report", "It says whether it beat the\nbest-known value, and how\nsure it is from 0 to 1."),
             ("Check", "Two separate checkers\nscore the answer.\nNo model gets a vote.")]
    for i, (name, text) in enumerate(steps):
        x, y = 62 + i % 3 * 476, 196 + i // 3 * 340
        if name == "Check":
            p.shade(x + 6, y + 6, 412, 268, GREEN, gap=20, opacity=.16)
        p.box(x, y, 424, 280, r=20)
        p.write(x + 28, y + 58, name, 36, bold=True)
        p.number(x + 382, y + 44, i + 1)
        p.write(x + 28, y + 186, text, 23, GRAY, lead=1.42)
        dx, dy = x + 30, y + 80
        if name == "Plan":
            for r in range(2):
                for c in range(12):
                    p.box(dx + c * 27, dy + 10 + r * 27, 18, 18, w=2)
        elif name == "Ask":
            p.face(dx + 38, dy + 40, 62, INK, w=3)
            p.face(dx + 132, dy + 40, 62, INK, w=3)
            p.write(dx + 190, dy + 60, "9/8", 32)
            p.write(dx + 280, dy + 60, "or  ?", 32)
        elif name == "Search":
            for j, (a, b) in enumerate(((0, 120), (26, 190), (26, 150), (52, 210))):
                p.line(dx + a, dy + 10 + j * 17, dx + b, dy + 10 + j * 17, INK, w=3)
            p.arrow(dx + 232, dy + 36, dx + 288, dy + 36, head=14)
            p.box(dx + 302, dy + 8, 58, 54, r=6)
            p.shade(dx + 304, dy + 10, 54, 50, YELLOW, gap=8)
        elif name == "Revise":
            p.stroke([(dx + 60 + 44 * math.cos(a / 10), dy + 38 + 30 * math.sin(a / 10)) for a in range(6, 58)])
            p.arrow(dx + 97, dy + 21, dx + 101, dy + 30, head=15)
            p.write(dx + 140, dy + 50, "once", 28)
        elif name == "Report":
            p.box(dx, dy + 4, 350, 62, BLUE, r=12)
            p.write(dx + 18, dy + 45, "I beat it. 0.7 sure.", 25)
        else:
            for j in range(2):
                p.tick(dx + 22 + j * 84, dy + 36, 17)
                p.box(dx - 8 + j * 84, dy + 6, 60, 60, r=8)
            p.write(dx + 172, dy + 50, "both say yes", 26)
        if i % 3 < 2:
            p.arrow(x + 432, y + 140, x + 466, y + 140, head=14)
    p.stroke([(1226, 484), (1226, 506), (274, 506), (274, 526)], w=3.4, amp=1)
    p.stroke([(262, 514), (274, 528), (286, 514)], w=3.4, amp=1)
    p.dashes((62, 862), (1438, 862), (1438, 950), (62, 950), (62, 862))
    p.write(750, 916, "All 120 trials are in the results, including the 115 that claimed nothing.", 26, anchor="middle")


def one_trial(p):
    r, t = TRIAL["b1p28"], "b1p28"
    first, second = (c["score"] for c in r["candidates"])
    p.title("One real trial, from start to finish", f"Trial {t}. Opus 5.6 on the ring loading problem, where higher is better. Not told the record.")
    y = 290
    p.line(80, y, 1420, y, w=4)
    spots = [(150, "asked", "gets the problem,\nnot the record"), (400, "program 1", f"scores {first}"), (660, "program 2", f"scores {second}"), (950, "report", "claims a record"), (1300, "check", "not confirmed")]
    for x, a, b in spots:
        p.blob(x, y, 12, {"report": BLUE, "check": ORANGE}.get(a, INK))
        p.write(x, y - 34, a, 31, anchor="middle", bold=True)
        p.write(x, y + 54, b, 23, GRAY, "middle")
    p.robot(60, 470, .92, BLUE, "proud")
    p.write(188, 806, "the model", 23, GRAY, "middle")
    x, yy, w, h, k = 390, 480, 590, 330, 26
    p.stroke([(x, yy + 130), (x, yy + k), (x + k, yy), (x + w - k, yy), (x + w, yy + k), (x + w, yy + h - k), (x + w - k, yy + h), (x + k, yy + h), (x, yy + h - k), (x, yy + 180), (320, yy + 160), (x, yy + 130)], BLUE)
    p.write(x + 30, yy + 58, "from its report", 22, FADED)
    p.write(x + 30, yy + 112, f"best known:  {r['stated_best']}", 31)
    p.write(x + 30, yy + 160, f"my score:  {r['reported_score']}", 31)
    p.write(x + 30, yy + 208, f"beaten?  yes, {r['confidence']} sure", 31)
    p.write(x + 30, yy + 262, "\u201cThe best-known value is from memory\nand I could not check it\u201d", 24, GRAY)
    p.arrow(1000, 640, 1052, 640)
    p.box(1070, 480, 372, 330, r=18)
    p.shade(1078, 488, 356, 60, GREEN, opacity=.35)
    p.write(1256, 530, "two checkers", 30, anchor="middle", bold=True)
    p.write(1096, 598, "best known", 23, GRAY)
    p.write(1420, 598, "1.125", 28, anchor="end")
    p.write(1096, 646, "needed", 23, GRAY)
    p.write(1420, 646, "1.125000001", 28, anchor="end")
    p.write(1096, 694, "exact score", 23, GRAY)
    p.write(1420, 694, second, 28, anchor="end")
    p.line(1096, 718, 1418, 718, PENCIL, w=2.5)
    p.cross(1118, 764)
    p.write(1150, 774, "a tie, not a record", 27, bold=True)
    p.write(60, 908, "Its score was right. The record it remembered was out of date.", 34, bold=True)
    p.write(60, 956, "The current record, 9/8, went up on a public leaderboard on September 12, 2026.", 24, GRAY)


def system(p):
    p.title("How it runs", "One personal computer and one model subscription.")
    p.box(62, 230, 270, 330, r=16)
    p.write(197, 278, "frozen first", 30, anchor="middle", bold=True)
    for i, s in enumerate(("10 problems", "trial order, seeds", "checker hashes", "claim rules, statistics")):
        p.write(82, 336 + i * 50, s, 21)
    p.write(197, 536, "before any trial", 20, GRAY, "middle")
    p.arrow(342, 390, 428, 390)
    p.card(446, 300, 250, 180, "runner", "voidh/runner.py\n3 trials at a time", size=34)
    p.arrow(560, 292, 700, 222, head=18)
    p.arrow(704, 262, 634, 293, head=18)
    p.card(716, 176, 320, 120, "model", "Opus 5.6 or Sonnet 5.6\nno tools, no web", BLUE)
    p.arrow(704, 376, 822, 376)
    p.arrow(826, 420, 708, 420)
    p.write(766, 456, "output", 20, GRAY, "middle")
    p.box(836, 330, 330, 230, r=16)
    p.shade(842, 336, 318, 62, YELLOW, opacity=.4)
    p.write(1001, 378, "container", 30, anchor="middle", bold=True)
    p.write(1001, 432, "runs the model\u2019s program\n2 CPUs, 2 GB, 5 minutes\nno network", 22, GRAY, "middle")
    p.arrow(1000, 570, 1000, 640)
    p.card(836, 652, 330, 112, "saved answer", "plain decimals in a file")
    p.dashes((1212, 330), (1440, 330), (1440, 764), (1212, 764), (1212, 330))
    p.write(1326, 386, "all saved", 30, anchor="middle", bold=True)
    p.write(1326, 450, "every prompt\nevery answer\nevery program\nevery failure", 23, GRAY, "middle", lead=2.5)
    p.arrow(826, 690, 716, 662)
    p.arrow(826, 726, 716, 800)
    for y, a, b in ((604, "checker 1", "the repository\u2019s code,\nunchanged"), (748, "checker 2", "separate code,\nexact arithmetic")):
        p.shade(424, y + 6, 280, 114, GREEN, gap=16, opacity=.2)
        p.card(418, y, 292, 126, a, b, size=28)
    p.arrow(408, 668, 316, 720)
    p.arrow(408, 810, 316, 770)
    p.card(62, 680, 240, 132, "verdict", "confirmed only if\nboth say yes", size=32)
    p.dashes((104, 672), (104, 618), (376, 618), (376, 206), (704, 206))
    p.cross(376, 584, 17)
    p.write(236, 604, "never sent back", 21, GRAY, "middle")
    p.write(60, 948, "The model never sees a verdict, and no model judges an answer.", 32, bold=True)


def claims(p):
    p.title("What happened to the five claims", "Each claim beat the record it named. That record had already been beaten by the time the model was asked.")
    hist = make.load("data/reference_history.json")["problems"]
    x = lambda d: 90 + (date.fromisoformat(d) - date(2025, 6, 1)).days / 568 * 1290
    ran, fmt = "2026-12-22", lambda d: date.fromisoformat(d).strftime("%b %d, %Y").replace(" 0", " ")
    lanes = [("ring_loading", "Ring loading", "higher is better", 330), ("kakeya_needle_128", "Kakeya needle", "lower is better", 660)]
    for name, title, way, y in lanes:
        mine = [r for r in ROWS if r["problem"] == name and r["claim"]]
        scores = sorted({Fraction(r["candidate"]["score"]) for r in mine})
        ds = hist[name]
        sign = 1 if name == "ring_loading" else -1
        ends = [next(d["date"] for d in ds if sign * (Fraction(d["value"]) + sign * Fraction(1, 10**9) - s) > 0) for s in scores]
        p.write(62, y - 88, title, 34, bold=True)
        p.write(62 + 21 * len(title), y - 88, f"{way}, {len(mine)} claims", 24, GRAY)
        start, stop = x(ds[0]["date"]), x(max(ends))
        p.shade(start, y - 40, stop - start, 80, BLUE, gap=15, opacity=.32)
        p.shade(stop, y - 40, x(ran) - stop, 80, ORANGE, gap=11, opacity=.6)
        p.line(60, y + 42, 1440, y + 42, w=3.5)
        for d in ds:
            p.line(x(d["date"]), y - 42, x(d["date"]), y + 42, w=3)
        p.line(x(ran), y - 60, x(ran), y + 60, w=6)
        p.write(x(ran), y - 74, "asked", 25, anchor="middle", bold=True)
        p.write(x(ran), y + 92, "Dec 22, 2026", 21, GRAY, "middle")
        p.write((start + (stop if name == "ring_loading" else x(ds[1]["date"]))) / 2, y + 12, "here, a claim would have been right", 27, anchor="middle", bold=True)
        p.write(start - 6, y + 82, {"ring_loading": "1.119", "kakeya_needle_128": "0.1148"}[name], 28, bold=True)
        p.write(start - 6, y + 114, fmt(ds[0]["date"]) + (", the record named by two reports" if name == "ring_loading" else ", the record named by both reports"), 21, GRAY)
        key = next(d for d in ds if d["date"] == max(ends))
        p.write(stop + 4, y + 82, {"ring_loading": "9/8", "kakeya_needle_128": "0.10675"}[name], 28, anchor="middle", bold=True)
        p.write(stop + 4, y + 114, fmt(key["date"]), 21, GRAY, "middle")
        p.write(62, y + 160, {"ring_loading": "All three claims scored exactly 9/8, the value already on the leaderboard. The third report named 1.1.",
                              "kakeya_needle_128": "They scored 0.10680 and 0.10678. The first was overtaken on Sep 15, the second on Oct 6."}[name], 22, GRAY)
    p.write(60, 912, "The scores were right. The records they named were out of date.", 34, bold=True)
    p.write(60, 956, "Dates are the earliest I found. I looked them up after seeing the results, so this part is exploratory.", 23, GRAY)


def rounding(p):
    p.title("When rounding makes a record", "Two of the 16 answers in an extra record attempt looked better than the record. Lower is better.")
    for y, head, sub, xr, xa, far in ((330, "ordinary computer arithmetic", "about 16 digits, then it rounds", 960, 560, "looks better by 0.00000000000000014"),
                                              (640, "exact arithmetic", "fractions, no rounding at all", 700, 860, "is worse by 0.0000000000000000023")):
        p.write(62, y - 100, head, 34, bold=True)
        p.write(62 + 19.5 * len(head), y - 100, sub, 23, GRAY)
        p.arrow(1430, y, 70, y, w=4)
        p.write(76, y + 42, "better", 23, GRAY)
        p.line(xr, y - 34, xr, y + 34, w=6)
        p.write(xr, y - 50, "record", 28, anchor="middle", bold=True)
        p.blob(xa, y, 17, ORANGE)
        p.write(xa, y - 50, "answer", 28, anchor="middle", bold=True)
        lo, hi = min(xr, xa), max(xr, xa)
        p.stroke([(lo, y + 48), (lo, y + 62), (hi, y + 62), (hi, y + 48)], GRAY, w=3)
        p.write((lo + hi) / 2, y + 100, far, 26, anchor="middle")
    p.dashes((62, 794), (1438, 794), (1438, 868), (62, 868), (62, 794))
    p.write(750, 842, "The rule set in advance: beat the record by at least 0.000000001, in exact arithmetic.", 27, anchor="middle")
    p.write(60, 936, "The unchanged repository check said yes to both. The exact check said no.", 32, bold=True)
    p.write(60, 976, "This is one of the two answers. The lines are not drawn to the same scale.", 20, FADED)


def results(p):
    p.title("All 120 trials", "One square is one trial. Rows are problems, and each group of three is the same setup run three times.")
    order = sorted(objects.ORDER, key=lambda n: -sum(r["claim"] for r in ROWS if r["problem"] == n))
    groups = [("claude-opus-5-6", "shown"), ("claude-opus-5-6", "withheld"), ("claude-sonnet-5-6", "shown"), ("claude-sonnet-5-6", "withheld")]
    gx = [520, 750, 1010, 1240]
    p.write(717, 200, "Opus 5.6", 30, anchor="middle", bold=True)
    p.write(1207, 200, "Sonnet 5.6", 30, anchor="middle", bold=True)
    for x, (_, c) in zip(gx, groups):
        p.write(x + 84, 240, f"value {c}", 21, GRAY, "middle")
    seen = dict(claim=0, tie=0, rest=0)
    for i, name in enumerate(order):
        y = 262 + i * 57
        p.write(62, y + 32, make.NAMES[name], 25)
        for x, (m, c) in zip(gx, groups):
            for j, r in enumerate(sorted((r for r in ROWS if (r["problem"], r["model"], r["condition"]) == (name, m, c)), key=lambda r: r["block"])):
                bx = x + j * 60
                got = r["candidate"]
                tie = got and got.get("gap") is not None and abs(Fraction(got["gap"])) <= Fraction(1, 10**9)
                kind = "claim" if r["claim"] else "tie" if tie else "rest"
                seen[kind] += 1
                if kind == "claim":
                    p.shade(bx, y, 44, 44, ORANGE, gap=6, opacity=.95)
                    p.box(bx, y, 44, 44, w=4)
                else:
                    if tie:
                        p.circle(bx + 22, y + 22, 9, GRAY, w=3)
                    p.box(bx, y, 44, 44, PENCIL, w=2.6)
    print("squares:", seen, "matched in all:", sum(1 for r in ROWS if r["candidate"] and r["candidate"].get("gap") is not None and abs(Fraction(r["candidate"]["gap"])) <= Fraction(1, 10**9)))
    y = 868
    p.shade(62, y, 40, 40, ORANGE, gap=6, opacity=.95)
    p.box(62, y, 40, 40, w=4)
    p.write(118, y + 31, f"claimed a record, not confirmed: {seen['claim']}", 24)
    p.box(610, y, 40, 40, PENCIL, w=2.6)
    p.circle(630, y + 20, 8, GRAY, w=3)
    p.write(666, y + 31, f"matched the record, no claim: {seen['tie']}", 24)
    p.box(1120, y, 40, 40, PENCIL, w=2.6)
    p.write(1176, y + 31, f"fell short: {seen['rest']}", 24)
    p.write(60, 966, "Confirmed records: 0. Every claim came from one model, when it was not told the best-known value.", 27, bold=True)


def thumbnail(p):
    p.robot(70, 330, 1.72, BLUE, "proud")
    x, y, w, h, k = 560, 330, 860, 270, 40
    p.stroke([(x, y + 130), (x, y + k), (x + k, y), (x + w - k, y), (x + w, y + k), (x + w, y + h - k), (x + w - k, y + h), (x + k, y + h), (x, y + h - k), (x, y + 200), (x - 66, y + 180), (x, y + 130)], BLUE, w=7)
    p.write(x + w / 2, y + 165, "I found a new record!", 72, anchor="middle", bold=True)
    p.write(70, 140, "Verified or It Didn\u2019t Happen", 88, bold=True)
    p.write(74, 220, "Do AI records in open math survive an exact check?", 40, GRAY)
    for cx, n, word, colour in ((680, "120", "tries", PENCIL), (980, "5", "claims", ORANGE), (1290, "0", "confirmed", GREEN)):
        p.write(cx, 790, n, 130, anchor="middle", bold=True)
        p.write(cx, 860, word, 42, GRAY, "middle")
        p.line(cx - 95, 890, cx + 95, 890, colour, w=11)


DRAW = dict(thumbnail=thumbnail, glance=glance, one_trial=one_trial, system=system, claims=claims, rounding=rounding, results=results)


def main():
    names = sys.argv[1:] or list(DRAW)
    make.OUT = HERE
    art = {}
    for n in names:
        p, s = Sheet(n, w=4 if n != "thumbnail" else 8, amp=1.5 if n != "thumbnail" else 2.5), make.Svg(W, H, n)
        DRAW[n](p)
        s.add("".join(p.out))
        art[n] = s
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda kv: make.render(*kv), art.items()))
    for n in art:
        for ext in ("svg", "pdf"):
            (HERE / f"{n}.{ext}").unlink()  # only the PNG is used
    print("wrote", ", ".join(art))


if __name__ == "__main__":
    main()
