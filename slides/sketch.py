"""Draws the slide sketches into slides/art/ in a pen-and-pencil style. The lines are wobbled by code; nobody drew them by hand.

The ten problems use the same submitted answers as Fig. 1 of the paper, so a point is where the model put it, give or take the pen.

    uv run --no-project --with segno python slides/sketch.py
"""
import math
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "figures"))
import make  # noqa: E402
import objects  # noqa: E402

INK, PENCIL, BLUE, ORANGE, GREEN, YELLOW = "#22252b", "#b9bec6", "#1f6fd0", "#f47230", "#00b894", "#f2a600"
REPO = "https://github.com/DxubleBTW/verified-or-it-didn-t-happen"


class Pen:
    def __init__(self, seed, w=5.0, amp=2.2):
        self.r, self.w, self.amp, self.out = random.Random(seed), w, amp, []

    def noise(self, n, every):
        """n smooth values around 0, with a new random target every few points."""
        k = max(2, n // every + 2)
        t = [self.r.uniform(-1, 1) for _ in range(k + 1)]
        res = []
        for i in range(n):
            a, f = divmod(i / every, 1)
            f = (1 - math.cos(math.pi * f)) / 2
            a = min(int(a), k - 1)
            res.append(t[a] * (1 - f) + t[a + 1] * f)
        return res

    def stroke(self, pts, colour=INK, w=None, amp=None, opacity=.95):
        """A pen line: a thin closed shape whose width and position drift."""
        w, amp = w or self.w, self.amp if amp is None else amp
        step, dense = max(1.5, w), []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            n = max(1, int(math.dist((x1, y1), (x2, y2)) / step))
            dense += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
        dense.append(pts[-1])
        n = len(dense)
        dx, dy, dw = self.noise(n, 11), self.noise(n, 11), self.noise(n, 6)
        p = [(x + amp * a, y + amp * b) for (x, y), a, b in zip(dense, dx, dy)]
        left, right = [], []
        for i, (x, y) in enumerate(p):
            (xa, ya), (xb, yb) = p[max(0, i - 1)], p[min(n - 1, i + 1)]
            d = math.hypot(xb - xa, yb - ya) or 1
            h = w / 2 * (1 + .28 * dw[i]) * min(1, .55 + .25 * min(i, n - 1 - i))
            left.append((x - (yb - ya) / d * h, y + (xb - xa) / d * h))
            right.append((x + (yb - ya) / d * h, y - (xb - xa) / d * h))
        self.out.append(f'<path d="{objects.poly(left + right[::-1])}" fill="{colour}" opacity="{opacity}" stroke="{colour}" stroke-width="{w * .12:.2f}" stroke-linejoin="round"/>')

    def line(self, x1, y1, x2, y2, colour=INK, **k):
        d = math.dist((x1, y1), (x2, y2))
        bow = self.r.uniform(-.012, .012) * d
        over = self.r.uniform(0, .5) * (k.get("w") or self.w)
        ux, uy = (x2 - x1) / (d or 1), (y2 - y1) / (d or 1)
        self.stroke([(x1 - ux * over, y1 - uy * over), ((x1 + x2) / 2 - uy * bow, (y1 + y2) / 2 + ux * bow), (x2 + ux * over, y2 + uy * over)], colour, **k)

    def outline(self, pts, colour=INK, corners=True, **k):
        if corners:
            for a, b in zip(pts, pts[1:] + pts[:1]):
                self.line(*a, *b, colour, **k)
        else:
            extra = max(2, len(pts) // 18)
            self.stroke(pts + pts[:extra], colour, **k)

    def round(self, cx, cy, rx, ry=None, n=48):
        ry, a0, e = ry or rx, self.r.uniform(0, 6.28), self.r.uniform(-.02, .02)
        return [(cx + rx * (1 + e) * math.cos(a0 + 2 * math.pi * i / n), cy + ry * (1 - e) * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]

    def circle(self, cx, cy, r, colour=INK, ry=None, **k):
        self.outline(self.round(cx, cy, r, ry), colour, corners=False, **k)

    def blob(self, cx, cy, r, colour=INK, opacity=1):
        pts = [(cx + r * self.r.uniform(.86, 1.12) * math.cos(a), cy + r * self.r.uniform(.86, 1.12) * math.sin(a)) for a in (2 * math.pi * i / 9 for i in range(9))]
        mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:] + pts[:1])]
        d = f"M{mid[-1][0]:.2f} {mid[-1][1]:.2f}" + "".join(f"Q{p[0]:.2f} {p[1]:.2f} {m[0]:.2f} {m[1]:.2f}" for p, m in zip(pts, mid))
        self.out.append(f'<path d="{d}Z" fill="{colour}" opacity="{opacity}"/>')

    def hatch(self, pts, colour, gap=11, angle=-50, w=None, opacity=.6):
        """Pencil shading: slanted strokes cut off at the edge of the shape."""
        a = math.radians(angle + self.r.uniform(-4, 4))
        c, s = math.cos(a), math.sin(a)
        q = [(x * c + y * s, -x * s + y * c) for x, y in pts]
        v, end = min(p[1] for p in q) + gap * .6, max(p[1] for p in q)
        while v < end:
            xs = sorted(x1 + (v - y1) / (y2 - y1) * (x2 - x1) for (x1, y1), (x2, y2) in zip(q, q[1:] + q[:1]) if (y1 > v) != (y2 > v))
            for x1, x2 in zip(xs[::2], xs[1::2]):
                x1, x2 = x1 + self.r.uniform(0, gap * .25), x2 - self.r.uniform(0, gap * .25)
                if x2 - x1 > gap * .25:
                    self.stroke([(x1 * c - v * s, x1 * s + v * c), (x2 * c - v * s, x2 * s + v * c)], colour, w=w or self.w * .8, amp=self.amp * .5, opacity=opacity)
            v += gap * self.r.uniform(.8, 1.2)

    def box(self, x, y, bw, bh, colour=INK, r=0, **k):
        if r:
            pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for cx, cy, a0 in
                   ((x + bw - r, y + r, -90), (x + bw - r, y + bh - r, 0), (x + r, y + bh - r, 90), (x + r, y + r, 180)) for a in range(a0, a0 + 91, 15)]
            self.outline(pts, colour, corners=False, **k)
        else:
            pts = [(x, y), (x + bw, y), (x + bw, y + bh), (x, y + bh)]
            self.outline(pts, colour, **k)
        return pts

    def arrow(self, x1, y1, x2, y2, colour=INK, head=26, **k):
        self.line(x1, y1, x2, y2, colour, **k)
        a = math.atan2(y2 - y1, x2 - x1)
        for t in (2.6, -2.6):
            self.line(x2, y2, x2 + head * math.cos(a + t), y2 + head * math.sin(a + t), colour, **k)

    # --- the cast -------------------------------------------------------------------------------
    def face(self, cx, cy, s, colour=PENCIL, w=None):
        w = w or self.w
        self.box(cx - s * .5, cy - s * .36, s, s * .76, colour, r=s * .2, w=w, amp=s * .025)
        self.line(cx, cy - s * .38, cx + self.r.uniform(-.05, .05) * s, cy - s * .62, colour, w=w, amp=s * .01)
        for d in (-.2, .2):
            self.blob(cx + d * s, cy - s * .04, s * .065, colour)
        self.line(cx - s * .13, cy + s * .2, cx + s * .13, cy + s * (.2 + self.r.uniform(-.05, .05)), colour, w=w, amp=s * .015)

    def robot(self, x, y, s, shade=PENCIL, pose="calm"):
        """A robot about 280 x 330 units times s, with its top left corner at x, y."""
        P = lambda a, b: (x + a * s, y + b * s)
        k = dict(w=self.w)
        self.line(*P(140, 62), *P(138, 34), **k)
        self.blob(*P(138, 24), 12 * s, YELLOW)
        self.circle(*P(138, 24), 13 * s, **k)
        body = self.box(*P(72, 192), 136 * s, 90 * s, r=18 * s, w=.01)
        self.out.pop()
        self.hatch(body, shade, gap=self.w * 2.1, opacity=.75)
        self.box(*P(72, 192), 136 * s, 90 * s, r=18 * s, **k)
        self.box(*P(54, 64), 172 * s, 114 * s, r=32 * s, **k)
        for e in (106, 174):
            self.blob(*P(e, 112), 11 * s)
        mouth = {"calm": [(122, 148), (158, 147)], "proud": [(112, 140), (124, 156), (140, 161), (156, 156), (169, 139)]}["proud" if pose == "proud" else "calm"]
        self.stroke([P(*m) for m in mouth], amp=1, **k)
        arms = {"calm": ([(72, 212), (48, 230), (46, 260)], [(208, 212), (233, 230), (234, 260)]), "proud": ([(72, 218), (46, 196), (36, 150)], [(208, 218), (236, 194), (246, 150)]),
                "hold": ([(72, 218), (52, 238), (76, 252)], [(208, 214), (244, 206), (268, 180)])}
        for a in arms["calm" if pose == "calm" else pose]:
            self.stroke([P(*q) for q in a], **k)
        for leg in (113, 167):
            self.line(*P(leg, 283), *P(leg, 314), **k)

    def page(self, x, y, w, h, colour=INK, lines=6, mark=None):
        f = w * .2
        self.stroke([(x, y), (x + w - f, y), (x + w, y + f), (x + w, y + h), (x, y + h), (x, y)])
        self.stroke([(x + w - f, y), (x + w - f, y + f), (x + w, y + f)])
        for i in range(lines):
            yy = y + h * .3 + i * h * .6 / lines
            indent = (.12, .24, .24, .36, .24, .12)[i % 6]
            self.stroke([(x + w * indent, yy), (x + w * min(.86, indent + self.r.uniform(.3, .55)), yy)], colour if i != mark else BLUE, w=self.w * .9)


def scene(w, h, seed, draw, **k):
    p, s = Pen(seed, **k), Clear(w, h, "sketch")
    draw(p)
    s.add("".join(p.out))
    return s


class Clear(make.Svg):
    """An Svg with no background."""
    def __str__(self):
        return super().__str__().replace(f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>', "", 1)


def crowd(p):
    """119 pencil faces and one inked robot that takes the room of nine."""
    for i in range(128):
        col, row = i % 16, i // 16
        if not (col >= 13 and 3 <= row <= 5):
            p.face(60 + col * 112, 78 + row * 116, 72 * p.r.uniform(.93, 1.06), PENCIL, w=3.6)
    p.robot(60 + 14 * 112 - 134, 78 + 4 * 116 - 170, .96, BLUE, "proud")


def thirteen(p):
    for i in range(13):
        q = p.round(70 + i * 138, 70, 52)
        if i < 8:
            p.hatch(q, INK, gap=12, opacity=.8)
        p.outline(q, INK, corners=False)


def speech(p):
    p.robot(0, 230, 1.15, BLUE, "proud")
    x, y, x2, y2, r = 400, 20, 1780, 560, 70
    corner = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(a0, a0 + 91, 15)]
    p.stroke([(x, 330), *corner(x + r, y + r, 180), *corner(x2 - r, y + r, 270), *corner(x2 - r, y2 - r, 0), *corner(x + r, y2 - r, 90), (x, 430), (322, 400), (x, 330)], BLUE, w=7)


def pointer(p):
    p.stroke([(190, 30), (120, 34), (60, 62), (14, 78)])
    p.stroke([(38, 42), (14, 78), (54, 92)])


def loop(p):
    q = p.round(130, 60, 112, 44)
    p.stroke(q + q[:9], ORANGE, w=7)


def cross(p):
    p.line(12, 14, 88, 86, ORANGE, w=13)
    p.line(86, 12, 14, 88, ORANGE, w=13)


def trial(p):
    p.robot(10, 50, .78, PENCIL)
    p.arrow(250, 200, 325, 198)
    for x, mark in ((350, None), (980, 3)):
        p.page(x, 90, 170, 220, mark=mark)
        p.arrow(x + 190, 200, x + 262, 201)
        front = [(x + 285, 140), (x + 455, 140), (x + 455, 305), (x + 285, 305)]
        p.hatch(front, YELLOW, gap=13, opacity=.55)
        p.outline(front)
        p.stroke([(x + 285, 140), (x + 325, 102), (x + 495, 102), (x + 455, 140)])
        p.stroke([(x + 495, 102), (x + 495, 262), (x + 455, 305)])
        p.arrow(x + 512, 200, x + 598, 199)
    p.robot(1590, 50, .78, BLUE, "proud")


def gates(p):
    p.robot(10, 90, .9, PENCIL)
    p.stroke([(270, 380), (1520, 380)], PENCIL, w=6)
    for x in (430, 900):
        for a in (0, 230):
            post = [(x + a, 120), (x + a + 34, 120), (x + a + 34, 380), (x + a, 380)]
            p.hatch(post, GREEN, gap=11, opacity=.65)
            p.outline(post)
        beam = [(x - 24, 74), (x + 288, 74), (x + 288, 120), (x - 24, 120)]
        p.hatch(beam, GREEN, gap=11, opacity=.65)
        p.outline(beam)
    p.arrow(290, 270, 400, 268)
    p.arrow(505, 270, 625, 270)
    p.arrow(722, 270, 860, 268)
    p.arrow(975, 270, 1095, 270)
    p.arrow(1195, 270, 1330, 270)
    p.line(1420, 380, 1418, 96, w=7)
    flag = [(1420, 100), (1590, 132), (1420, 196)]
    p.hatch(flag, GREEN, gap=10, opacity=.8)
    p.outline(flag)


def nested(p):
    p.circle(700, 400, 670, ry=375)
    blue = p.round(850, 440, 420, 265)
    p.hatch(blue, BLUE, gap=26, opacity=.22)
    p.outline(blue, BLUE, corners=False, w=7)
    for cx, colour in ((690, GREEN), (1035, ORANGE)):
        q = p.round(cx, 505, 158, 120)
        p.out.append(f'<path d="{objects.poly(q)}" fill="#ffffff"/>')
        p.hatch(q, colour, gap=20, opacity=.35)
        p.outline(q, colour, corners=False, w=7)


def inspector(p):
    p.robot(0, 10, 1, PENCIL, "hold")
    p.circle(330, 105, 62, w=9)
    p.line(288, 152, 262, 188, w=13)


def code():
    import segno
    rows = [list(r) for r in segno.make(REPO, error="m").matrix]
    n = len(rows)
    s = make.Svg((n + 4) * 10, (n + 4) * 10, "Link to the repository")
    s.add(f'<path fill="{INK}" d="' + "".join(f"M{(x + 2) * 10} {(y + 2) * 10}h10v10h-10z" for y, r in enumerate(rows) for x, v in enumerate(r) if v) + '"/>')
    return s


# --- the ten problems: figures/objects.py finds the geometry, the pen redraws it --------------------
THEME = dict(bg="#ffffff", line=INK, mark=YELLOW, faint=PENCIL, fill=.5)


def path_points(d):
    pts = []
    for cmd, body in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
        v = [float(n) for n in re.findall(r"-?\d+\.?\d*", body)]
        if cmd in "ML":
            pts.append((v[0], v[1]))
        elif cmd == "H":
            pts.append((v[0], pts[-1][1]))
        elif cmd == "V":
            pts.append((pts[-1][0], v[0]))
    return pts, d.endswith("Z")


def problem(name, answer):
    p = Pen(name, w=1.7, amp=.75)
    kept = objects.shape, objects.disc

    def shape(d, t, fill=None, stroke=None, width=1, opacity=1, fill_opacity=None):
        p.out.clear()
        pts, closed = path_points(d)
        sliver = name == "kakeya_needle_128"
        if fill and not sliver:
            p.hatch(pts, fill, gap=7 if name == "turan_tetrahedron" else 4.6, angle=p.r.uniform(-80, 80) if name == "turan_tetrahedron" else -50, w=1.1, opacity=.35 if name == "turan_tetrahedron" else .6)
        if stroke:
            w = .5 if sliver else max(1, width * (1 if width > 3 else 1.15))
            if closed:
                p.outline(pts, INK if fill else stroke, corners=len(pts) < 6, w=w, amp=.25 if sliver else .5)
            else:
                p.stroke(pts, stroke, w=w, amp=.5, opacity=opacity)
        return "".join(p.out)

    def disc(x, y, r, fill="none", stroke="none", width=1, opacity=1, fill_opacity=1):
        p.out.clear()
        if fill != "none" and r < 7:
            p.blob(x, y, r, fill, opacity)
        else:
            if fill != "none":
                p.hatch(p.round(x, y, r), fill, gap=4.6, w=1.1, opacity=.6)
            p.circle(x, y, r, INK, w=1.5, amp=.5)
        return "".join(p.out)

    objects.shape, objects.disc = shape, disc
    parts = objects.DRAW[name](answer, THEME)
    objects.shape, objects.disc = kept
    s = Clear(400, 400, make.NAMES[name])
    for i, x in enumerate(parts):
        frame = re.match(r'<rect x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"', x)
        if frame:
            p.out.clear()
            p.box(*map(float, frame.groups()), w=1.8)
            parts[i] = "".join(p.out)
    s.add('<g transform="translate(6 6) scale(1.94)">' + "".join(parts) + "</g>")
    return s


def main():
    rows = make.load("data/main/rows.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    art = {n: problem(n, objects.best(rows, n)[1]) for n in objects.ORDER}
    art |= dict(crowd=scene(1800, 950, 4, crowd), trial=scene(1810, 370, 7, trial), gates=scene(1620, 420, 3, gates), nested=scene(1400, 800, 5, nested),
                inspector=scene(400, 340, 9, inspector), thirteen=scene(1800, 140, 2, thirteen), speech=scene(1800, 620, 6, speech),
                pointer=scene(200, 110, 3, pointer), loop=scene(260, 120, 8, loop), cross=scene(100, 100, 1, cross), qr=code())
    make.OUT, make.TRANSPARENT = HERE / "art", True
    make.OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda kv: make.render(*kv), art.items()))
    for n in art:
        for ext in ("svg", "pdf"):
            (make.OUT / f"{n}.{ext}").unlink()  # only the PNG is used
    print("wrote", len(art), "pictures")


if __name__ == "__main__":
    main()
