"""Draws the ten problems from real answers: for each problem, the submitted answer of the main run that came closest to the reference.

    python figures/objects.py         writes figures/out/objects.* (paper figure) and slides/art/*.png (slides, on a dark board)
"""
import json
import math
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

import make
from make import NAMES, ROOT, SOFT, Svg, load, render

ORDER = ["circles_32", "tammes_50", "kakeya_needle_128", "ring_loading", "square_difference_free",
         "no_isosceles_100", "no_five_on_sphere_12", "kakeya_f11_3d", "turan_tetrahedron", "difference_basis"]
SHORT = {"square_difference_free": "Square-difference-free", "turan_tetrahedron": "Turán tetrahedron", "kakeya_f11_3d": "Finite-field Kakeya"}
LIGHT = dict(bg="#ffffff", line="#14213d", mark="#f2a600", faint="#c9ced9", fill=.28)
BOARD = dict(bg="#14213d", line="#f4f1e8", mark="#ffc53d", faint="#51617f", fill=.30)
S = 200  # side of one drawing


def best(rows, problem):
    r = min((r for r in rows if r["problem"] == problem and r["submit"]), key=lambda r: (abs(float(r["candidate"]["gap"])), r["trial"]))
    run = load(f"data/main/{r['trial']}/run{r['submit']}.json")
    return r["trial"], json.loads(run["candidate"])


def polar(a, r, c=S / 2):
    return c + r * math.sin(a), c - r * math.cos(a)


def poly(pts, close=True):
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + ("Z" if close else "")


def shape(d, t, fill=None, stroke=None, width=1, opacity=1, fill_opacity=None):
    return (f'<path d="{d}" fill="{fill or "none"}" fill-opacity="{t["fill"] if fill_opacity is None else fill_opacity}" stroke="{stroke or "none"}" '
            f'stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" opacity="{opacity}"/>')


def disc(x, y, r, fill="none", stroke="none", width=1, opacity=1, fill_opacity=1):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" fill-opacity="{fill_opacity}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"/>'


def circles_32(c, t):
    k, o = 176, 12
    out = [f'<rect x="{o}" y="{o}" width="{k}" height="{k}" fill="none" stroke="{t["line"]}" stroke-width="1.6"/>']
    return out + [disc(o + k * float(x), o + k * (1 - float(y)), k * float(r) - .5, t["mark"], t["mark"], 1.2, fill_opacity=t["fill"]) for x, y, r in c["circles"]]


def tammes_50(c, t):
    pts = [[float(v) for v in p] for p in c["points"]]
    pts = [[v / math.dist(p, (0, 0, 0)) for v in p] for p in pts]
    near = min(math.dist(a, b) for a, b in combinations(pts, 2))
    rad, R = math.asin(near / 2), 90
    out = [disc(100, 100, R, "none", t["line"], 1.6)]
    for x, y, z in sorted(pts, key=lambda p: p[2]):
        helper = (0, 0, 1) if abs(z) < .9 else (1, 0, 0)
        u = (y * helper[2] - z * helper[1], z * helper[0] - x * helper[2], x * helper[1] - y * helper[0])
        n = math.dist(u, (0, 0, 0)); u = [v / n for v in u]
        w = (y * u[2] - z * u[1], z * u[0] - x * u[2], x * u[1] - y * u[0])
        rim = [[math.cos(rad) * p + math.sin(rad) * (math.cos(a) * q + math.sin(a) * s) for p, q, s in zip((x, y, z), u, w)]
               for a in (2 * math.pi * k / 48 for k in range(48))]
        if z > 0:
            out.append(shape(poly([(100 + R * a, 100 - R * b) for a, b, h in rim if h >= -1e-9]), t, t["mark"], t["mark"], 1.1))
            out.append(disc(100 + R * x, 100 - R * y, 2, t["line"]))
    return out


def kakeya_needle_128(c, t):
    xs = [float(v) for v in c["x"]]
    n = len(xs)
    corners = [((x, 0), (x + 1 / n, 0), (x + (i + 1) / n, 1)) for i, x in enumerate(xs)]
    lo, hi = min(p[0] for q in corners for p in q), max(p[0] for q in corners for p in q)
    k = 184 / (hi - lo)
    return [shape(poly([(8 + (x - lo) * k, 188 - 176 * y) for x, y in q]), t, t["mark"], t["line"], .25, fill_opacity=.16) for q in corners]


def ring_loading(c, t):
    m, out = len(c["pairs"]), [disc(100, 100, 90, "none", t["line"], 1.6)]
    for i, (u, v) in enumerate(c["pairs"]):
        a = math.pi * (i + .5) / m
        for angle, part, colour in ((a, float(u), t["mark"]), (a + math.pi, float(v), t["line"])):
            (x1, y1), (x2, y2) = polar(angle, 90), polar(angle, 90 - 76 * part)
            out.append(shape(f"M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}", t, stroke=colour, width=5.5))
    return out + [disc(100, 100, 90, "none", t["line"], 1.6)]


def square_difference_free(c, t):
    m, at = c["m"], lambda s: polar(2 * math.pi * s / c["m"], 88)
    out = [shape("M{:.2f} {:.2f}L{:.2f} {:.2f}".format(*polar(2 * math.pi * k / m, 88), *polar(2 * math.pi * k / m, 92)), t, stroke=t["faint"], width=.8) for k in range(m)]
    out += [shape("M{:.2f} {:.2f}L{:.2f} {:.2f}".format(*at(a), *at(b)), t, stroke=t["mark"], width=.9, opacity=.85) for a, b in combinations(c["set"], 2)]
    return out + [disc(*at(s), 4, t["line"]) for s in c["set"]]


def no_isosceles_100(c, t):
    at = lambda v: 10 + 180 * (v + .5) / 100
    return [f'<rect x="10" y="10" width="180" height="180" fill="none" stroke="{t["line"]}" stroke-width="1.6"/>'] + [disc(at(x), at(99 - y), 2.5, t["mark"]) for x, y in c["points"]]


def cube(points, n, t, r):
    ax, ay = math.cos(math.pi / 6), .5
    k = 88 / n
    at = lambda x, y, z: (100 + (x - y) * ax * k, 100 + (x + y) * ay * k - z * k)
    e = n
    edge = lambda a, b, s: shape("M{:.2f} {:.2f}L{:.2f} {:.2f}".format(*at(*a), *at(*b)), t, stroke=t[s], width=1.4)
    back = [edge((0, 0, 0), q, "faint") for q in ((e, 0, 0), (0, e, 0), (0, 0, e))]
    front = [edge(a, b, "line") for a, b in (((e, 0, 0), (e, e, 0)), ((0, e, 0), (e, e, 0)), ((e, 0, 0), (e, 0, e)), ((0, e, 0), (0, e, e)), ((e, e, 0), (e, e, e)),
                                             ((0, 0, e), (e, 0, e)), ((0, 0, e), (0, e, e)), ((e, 0, e), (e, e, e)), ((0, e, e), (e, e, e)))]
    dots = []
    for p in sorted(points, key=sum):
        x, y = at(*(v + .5 for v in p))
        near = sum(p) / (3 * (n - 1))
        dots.append(disc(x, y, r * (.7 + .5 * near), t["mark"], t["bg"], .5, .45 + .55 * near))
    return back + dots + front


def no_five_on_sphere_12(c, t):
    return cube(c["points"], 12, t, 5)


def kakeya_f11_3d(c, t):
    return cube(c["points"], 11, t, 2.9)


def turan_tetrahedron(c, t):
    # two points in each of the three equal classes; a triple is drawn if its classes match one of the four submitted patterns
    assert len(c["weights"]) == 3
    at = [polar(2 * math.pi * k / 3 + side * .42, 86, 100) for k in range(3) for side in (-1, 1)]
    cls, want = [0, 0, 1, 1, 2, 2], {tuple(sorted(p)) for p in c["patterns"]}
    out = [shape(poly([at[i] for i in q]), t, t["mark"], t["line"], .7, fill_opacity=.10) for q in combinations(range(6), 3) if tuple(sorted(cls[i] for i in q)) in want]
    return out + [disc(x, y + 0, 6, t["line"], t["bg"], 1.5) for x, y in at]


def difference_basis(c, t):
    marks, lanes = sorted(c["set"]), 12
    top, per = marks[-1] + 1, (marks[-1] + 1) / 12
    out = [shape(f"M10 {22 + i * 15}H190", t, stroke=t["faint"], width=.8) for i in range(lanes)]
    for s in marks:
        lane = int(s // per)
        x, y = 10 + 180 * (s - lane * per) / per, 22 + lane * 15
        out.append(shape(f"M{x:.2f} {y}V{y - 10}", t, stroke=t["mark"], width=1.1))
    assert lane == lanes - 1 and top > 0
    return out


DRAW = {f.__name__: f for f in (circles_32, tammes_50, kakeya_needle_128, ring_loading, square_difference_free, no_isosceles_100, no_five_on_sphere_12, kakeya_f11_3d, turan_tetrahedron, difference_basis)}


class Tile(Svg):
    def __str__(self):
        return super().__str__().replace('fill="#ffffff"', f'fill="{BOARD["bg"]}"', 1)


ASK = {
    "circles_32": "largest sum of radii", "tammes_50": "largest smallest gap", "kakeya_needle_128": "least area covered", "ring_loading": "largest forced load",
    "square_difference_free": "densest set", "no_isosceles_100": "most points", "no_five_on_sphere_12": "most points", "kakeya_f11_3d": "fewest points",
    "turan_tetrahedron": "highest density", "difference_basis": "fewest marks for length",
}


def gallery(found):
    s = Svg(720, 404, "The ten problems, each drawn from a submitted answer")
    for i, p in enumerate(ORDER):
        x, y = 12 + (i % 5) * 142, 2 + (i // 5) * 204
        s.add(f'<g transform="translate({x} {y}) scale(.64)">' + "".join(DRAW[p](found[p][1], LIGHT)) + "</g>")
        s.text(x + 64, y + 150, SHORT.get(p, NAMES[p]), 13.5, anchor="middle", weight=700)
        s.text(x + 64, y + 168, ASK[p], 13, SOFT, "middle")
    return s


def main():
    rows = load("data/main/rows.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    found = {p: best(rows, p) for p in ORDER}
    render("objects", gallery(found))
    make.OUT = ROOT / "slides" / "art"
    make.OUT.mkdir(exist_ok=True)

    def tile(p):
        s = Tile(S * 2, S * 2, NAMES[p])
        s.add('<g transform="scale(2)">' + "".join(DRAW[p](found[p][1], BOARD)) + "</g>")
        render(p, s)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(tile, ORDER))
    for f in [*make.OUT.glob("*.pdf"), *make.OUT.glob("*.svg")]:
        if f.stem in DRAW:
            f.unlink()  # only the PNG is used on the slides
    print("drawn from", {p: found[p][0] for p in ORDER})


if __name__ == "__main__":
    main()
