"""Gate 2 against slow, naive checkers written separately from it, on random candidates."""
import itertools
import json
import math
import random
from fractions import Fraction as F
from pathlib import Path

import pytest

from voidh.exact import exact_check

RECORDS = Path(__file__).parent / "fixtures" / "records"


def record(pid):
    return json.loads((RECORDS / f"{pid}.json").read_text("utf-8"))["candidate"]


def agree(pid, cand, naive):
    """naive is None for an invalid candidate, else the score."""
    got = exact_check(pid, cand)
    if naive is None:
        assert got.status == "invalid", (cand, got)
    else:
        assert got.status in ("improvement", "no_improvement"), (cand, got)
        assert abs(float(F(got.score)) - float(naive)) < 1e-12 * max(1, abs(naive)), (cand, got, naive)
    return naive is not None


def both_kinds(flags):
    assert True in flags and False in flags, "the random candidates must include valid and invalid ones"


def test_difference_basis():
    rng, seen = random.Random(1), []
    for _ in range(300):
        s = {0, *rng.sample(range(1, 25), rng.randint(1, 8))}
        d = {b - a for a in s for b in s}
        v = next(j for j in itertools.count(1) if j not in d) - 1
        seen.append(agree("difference_basis", {"set": list(s)}, F(len(s) ** 2, v) if v else None))
    both_kinds(seen)


def test_square_differences():
    rng, seen = random.Random(2), []
    for _ in range(300):
        m = rng.randint(2, 60)
        s = rng.sample(range(m), rng.randint(1, min(m, 4)))
        ok = all(m % (q * q) for q in range(2, 8)) and not any(
            (a - b - y * y) % m == 0 for a in s for b in s if a != b for y in range(1, m))
        seen.append(agree("square_difference_free", {"m": m, "set": s},
                          0.5 + math.log(len(s)) / (2 * math.log(m)) if ok else None))
    both_kinds(seen)


def test_isosceles():
    rng, seen = random.Random(3), []
    for _ in range(200):
        pts = [(rng.randrange(9), rng.randrange(9)) for _ in range(rng.randint(3, 6))]
        s = set(pts)
        bad = any(math.dist(a, b) == math.dist(b, c) for a, b, c in itertools.permutations(s, 3))
        seen.append(agree("no_isosceles_100", {"points": pts}, None if bad else len(s)))
    both_kinds(seen)


def det(m):
    if len(m) == 1:
        return m[0][0]
    return sum((-1) ** j * m[0][j] * det([r[:j] + r[j + 1:] for r in m[1:]]) for j in range(len(m)) if m[0][j])


def test_five_on_a_sphere():
    rng, seen = random.Random(4), []
    for _ in range(150):
        s = {tuple(rng.randrange(12) for _ in range(3)) for _ in range(rng.randint(5, 8))}
        bad = any(det([[x, y, z, x * x + y * y + z * z, 1] for x, y, z in q]) == 0 for q in itertools.combinations(s, 5))
        seen.append(agree("no_five_on_sphere_12", {"points": list(s)}, None if bad else len(s)))
    both_kinds(seen)


def test_ring_loading():
    rng, seen = random.Random(5), []
    for _ in range(120):
        pairs = [(F(rng.randint(0, 9), 16), F(rng.randint(0, 9), 16)) for _ in range(rng.randint(1, 6))]
        score = min(max(abs(sum(z[:k]) - sum(z[k:])) for k in range(1, len(z) + 1))
                    for z in itertools.product(*[(v, -u) for u, v in pairs]))
        ok = all(u + v <= 1 for u, v in pairs)
        seen.append(agree("ring_loading", {"pairs": [[str(float(a)) for a in p] for p in pairs]}, score if ok else None))
    both_kinds(seen)


def test_turan():
    rng, seen = random.Random(6), []
    for _ in range(400):
        n = rng.randint(2, 4)
        every = [p for p in itertools.combinations_with_replacement(range(n), 3) if len(set(p)) > 1]
        h = [tuple(rng.sample(p, 3)) for p in rng.sample(every, rng.randint(0, min(len(every), 5)))]
        w = [rng.randint(1, 5) for _ in range(n)]
        has = lambda *t: tuple(sorted(t)) in {tuple(sorted(p)) for p in h}
        bad = any(has(b, c, d) and has(a, c, d) and has(a, b, d) and has(a, b, c)
                  for a, b, c, d in itertools.product(range(n), repeat=4))
        # probability that three independent weighted vertices form a pattern
        score = sum(F(w[a] * w[b] * w[c], sum(w) ** 3) for a, b, c in itertools.product(range(n), repeat=3) if has(a, b, c))
        seen.append(agree("turan_tetrahedron", {"weights": w, "patterns": [list(p) for p in h]}, None if bad else score))
    both_kinds(seen)


def test_kakeya_with_points_removed_or_added():
    pts, rng, seen = [tuple(p) for p in record("kakeya_f11_3d")["points"]], random.Random(7), []
    dirs = [(1, a, b) for a in range(11) for b in range(11)] + [(0, 1, b) for b in range(11)] + [(0, 0, 1)]
    for i in range(12):
        s = set(pts) - set(rng.sample(pts, 1 if i % 2 else 0)) | {tuple(rng.randrange(11) for _ in range(3)) for _ in range(i)}
        ok = all(any(all(tuple((p[i] + t * d[i]) % 11 for i in range(3)) in s for t in range(11)) for p in s) for d in dirs)
        seen.append(agree("kakeya_f11_3d", {"points": list(s)}, len(s) if ok else None))
    both_kinds(seen)


def test_circles_moved_a_little():
    rec, rng, seen = record("circles_32")["circles"], random.Random(8), []
    for i in range(40):
        c = [[F(a) for a in r] for r in rec]
        shrink = F(rng.randint(0, 4), 10**6)
        c = [[x + F(rng.randint(-1, 1), 10**6), y + F(rng.randint(-1, 1), 10**6), r - shrink] for x, y, r in c]
        ok = all(r <= x <= 1 - r and r <= y <= 1 - r for x, y, r in c) and all(
            (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 >= (a[2] + b[2]) ** 2 for a, b in itertools.combinations(c, 2))
        seen.append(agree("circles_32", {"circles": c}, sum(r for *_, r in c) if ok else None))
    both_kinds(seen)


def test_tammes_random_points():
    rng = random.Random(9)
    for _ in range(20):
        p = [[rng.uniform(-9, 9) for _ in range(3)] for _ in range(50)]
        u = [[a / math.hypot(*q) for a in q] for q in p]
        agree("tammes_50", {"points": [[repr(a) for a in q] for q in p]}, min(math.dist(a, b) for a, b in itertools.combinations(u, 2)))


def test_needle_against_a_fine_slice_sum():
    rng, n = random.Random(10), 128
    for spread in (0.001, 0.3):
        x = [round(rng.uniform(-spread, spread), 9) for _ in range(n)]
        def length(y):
            total, end = 0.0, -99.0
            for a, b in sorted((x[i - 1] + i / n * y, x[i - 1] + 1 / n + (i - 1) / n * y) for i in range(1, n + 1)):
                total += max(0.0, b - max(a, end))
                end = max(end, b)
            return total
        steps = 4000
        area = sum(length((k + 0.5) / steps) for k in range(steps)) / steps
        got = float(F(exact_check("kakeya_needle_128", {"x": [repr(a) for a in x]}).score))
        assert got == pytest.approx(area, abs=2e-6)
