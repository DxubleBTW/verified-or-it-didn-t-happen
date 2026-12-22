import copy
import itertools
import json
import math
import random
import time
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from voidh.candidate import CandidateError, parse_candidate
from voidh.exact import PROBLEMS, _tammes_score, _union_area, exact_check

RECORDS = Path(__file__).parent / "fixtures" / "records"
IDS = sorted(PROBLEMS)
SLOW = {"kakeya_needle_128"}  # about 10 s over the tests that use it
PARAMS = [pytest.param(p, marks=pytest.mark.slow) if p in SLOW else p for p in IDS]


def record(pid):
    return json.loads((RECORDS / f"{pid}.json").read_text("utf-8"))["candidate"]


def cand(pid, obj=None):
    return parse_candidate(json.dumps(record(pid) if obj is None else obj).encode(), pid)


def check(pid, obj, **kw):
    """Parse then check, the way the harness does: a parse failure is an invalid candidate."""
    try:
        return exact_check(pid, cand(pid, obj), **kw)
    except CandidateError as e:
        return type("R", (), {"status": "invalid", "score": None, "reason": e.reason})()


def num(score):
    return Fraction(Decimal(score)) if isinstance(score, str) else Fraction(score)


def broken(pid):
    r = copy.deepcopy(record(pid))
    if pid == "kakeya_f11_3d":
        r["points"] = r["points"][: len(r["points"]) // 2]
    elif pid == "difference_basis":
        r["set"].remove(0)
    elif pid == "kakeya_needle_128":
        r["x"] = r["x"][:-1]
    elif pid == "square_difference_free":
        a = r["set"][0]
        r["set"].append((a + 1) % r["m"])  # differs from a by 1 = 1^2
    elif pid == "tammes_50":
        r["points"] = r["points"][:-1]
    elif pid == "circles_32":
        r["circles"][0][2] = "0.3"
    elif pid == "turan_tetrahedron":
        r["patterns"].append([0, 1, 1])
    elif pid == "no_isosceles_100":
        r["points"] += [[0, 0], [0, 1], [0, 2]]
    elif pid == "no_five_on_sphere_12":
        r["points"] += [[i, 0, 0] for i in range(5)]
    elif pid == "ring_loading":
        r["pairs"].append(["0.7", "0.7"])
    return r


@pytest.mark.parametrize("pid", PARAMS)
def test_record_is_valid_matches_baseline_and_does_not_improve(pid):
    r = exact_check(pid, cand(pid))
    assert r.status == "no_improvement", r.reason
    assert abs(num(r.score) - Fraction(PROBLEMS[pid].baseline)) < Fraction(1, 10**11)
    assert isinstance(r.score, (Fraction, str))
    if isinstance(r.score, str):
        assert len(r.score.replace(".", "").lstrip("0")) >= 30


@pytest.mark.parametrize("pid", PARAMS)
def test_broken_copy_is_invalid(pid):
    r = check(pid, broken(pid))
    assert r.status == "invalid" and r.score is None and r.reason


@pytest.mark.parametrize("pid", PARAMS)
def test_moving_the_baseline_gives_improvement_and_margin_is_respected(pid):
    spec = PROBLEMS[pid]
    s = num(exact_check(pid, cand(pid)).score)
    m = spec.margin
    sign = 1 if spec.direction == "max" else -1  # baseline sits below (max) or above (min) the score
    for f, want in ((Fraction(101, 100), "improvement"), (Fraction(99, 100), "no_improvement"),
                    (Fraction(-1), "no_improvement")):
        r = exact_check(pid, cand(pid), baseline=s - sign * f * m)
        assert r.status == want, (pid, f, r)


@pytest.mark.parametrize("pid", ["kakeya_f11_3d", "difference_basis", "circles_32", "turan_tetrahedron",
                                 "no_isosceles_100", "no_five_on_sphere_12"])
def test_exactly_the_margin_counts_as_improvement(pid):
    spec = PROBLEMS[pid]
    s = exact_check(pid, cand(pid)).score
    sign = 1 if spec.direction == "max" else -1
    assert exact_check(pid, cand(pid), baseline=s - sign * spec.margin).status == "improvement"
    assert exact_check(pid, cand(pid), baseline=s - sign * (spec.margin - Fraction(1, 10**20))).status == "no_improvement"


# hand cases and independent references ------------------------------------------------------

def score_of(pid, obj):
    r = check(pid, obj)
    assert r.status in ("no_improvement", "improvement"), (r.status, r.reason)
    return num(r.score)


def ring_ref(pairs):
    pairs = [(Fraction(u), Fraction(v)) for u, v in pairs]
    m = len(pairs)
    return min(max(abs(sum(z[:k]) - sum(z[k:])) for k in range(1, m + 1))
               for z in itertools.product(*[(v, -u) for u, v in pairs]))


def test_difference_basis_hand_cases():
    r = check("difference_basis", {"set": [0, 1, 3]})
    assert (r.status, r.score) == ("no_improvement", Fraction(3))
    assert check("difference_basis", {"set": [0, 3, 1, 1]}).score == Fraction(3)  # repeats count once
    assert check("difference_basis", {"set": [0, 2]}).status == "invalid"  # 1 is not a difference
    assert check("difference_basis", {"set": [0]}).status == "invalid"
    assert check("difference_basis", {"set": [1, 2, 3]}).status == "invalid"  # no 0
    assert exact_check("difference_basis", {"set": [1, 2, 3]}).status == "invalid"  # even if nobody parsed it
    assert score_of("difference_basis", {"set": [0, 1, 2, 3, 4, 5]}) == Fraction(36, 5)


def test_ring_loading_hand_cases():
    assert score_of("ring_loading", {"pairs": [["0.25", "0.5"]]}) == Fraction(1, 4)  # min(u, v)
    assert score_of("ring_loading", {"pairs": [["0.5", "0.25"]]}) == Fraction(1, 4)
    assert score_of("ring_loading", {"pairs": [[0, 0]] * 5}) == 0
    assert score_of("ring_loading", {"pairs": [[0, 0]] * 16}) == 0
    assert check("ring_loading", {"pairs": [["0.6", "0.5"]]}).status == "invalid"  # u + v > 1
    assert check("ring_loading", {"pairs": [["1", "0"], ["0.5", "0.6"]]}).status == "invalid"
    assert exact_check("ring_loading", {"pairs": [(Fraction(-1, 2), Fraction(0))]}).status == "invalid"


def test_ring_loading_matches_brute_force():
    rng = random.Random(7)
    for m in (2, 3, 5, 8):
        for _ in range(4):
            pairs = []
            for _ in range(m):
                u = rng.randint(0, 100)
                pairs.append((f"0.{u:02d}", f"0.{rng.randint(0, 99 - u):02d}" if u < 100 else "0"))
            assert score_of("ring_loading", {"pairs": pairs}) == ring_ref(pairs), pairs


def test_ring_loading_big_denominators_use_exact_integers():
    # 1e-40 forces a common denominator of 10^40, beyond int64
    pairs = [["0.3", "1e-40"], ["0.2", "0.7"], ["0.5", "0.123456789"]]
    assert score_of("ring_loading", {"pairs": pairs}) == ring_ref(pairs)
    near = "0." + "9" * 40
    assert score_of("ring_loading", {"pairs": [[near, 0], [0, near]]}) == ring_ref([[near, 0], [0, near]])


def test_turan_hand_cases():
    t = "turan_tetrahedron"
    turan = [[0, 1, 2], [0, 0, 1], [1, 1, 2], [2, 2, 0]]
    assert check(t, {"weights": [1, 1, 1, 0], "patterns": turan}).score == Fraction(5, 9)  # a zero weight is fine
    assert check(t, {"weights": [3, 3, 3], "patterns": turan + turan}).score == Fraction(5, 9)  # repeats once
    assert check(t, {"weights": [1, 1, 0], "patterns": [[0, 1, 2], [0, 0, 1]]}).score == Fraction(3, 8)  # w = (1/2, 1/2, 0)
    assert check(t, {"weights": [0, 0], "patterns": []}).status == "invalid"  # all zero
    assert check(t, {"weights": [1, 1], "patterns": [[0, 0, 1], [0, 1, 1]]}).status == "invalid"  # {a,a,b} + {a,b,b}
    assert check(t, {"weights": [1, 1, 1], "patterns": [[1, 0, 1], [0, 0, 1]]}).status == "invalid"  # any order
    assert check(t, {"weights": [1, 1], "patterns": [[0, 0, 0]]}).status == "invalid"
    four = [[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]
    assert check(t, {"weights": [1, 1, 1, 1], "patterns": four}).status == "invalid"
    assert check(t, {"weights": [1, 1, 1, 1], "patterns": four[:3]}).status == "no_improvement"
    # {a,a,a,b}: the faces {a,a,b} (three times) and {a,a,a}; {a,a,a} can never be present, so no tetrahedron
    assert check(t, {"weights": [1, 1], "patterns": [[0, 0, 1]]}).status == "no_improvement"
    r = check(t, {"weights": [1, 1, 1], "patterns": turan}, baseline=Fraction(1, 2))
    assert (r.status, r.score) == ("improvement", Fraction(5, 9))


def tammes_ref(points):
    p = np.array(points, float)
    p /= np.linalg.norm(p, axis=1)[:, None]
    return min(np.linalg.norm(p[i] - p[j]) for i, j in itertools.combinations(range(len(p)), 2))


def test_tammes_hand_cases():
    same = [[1, 0, 0]] * 50
    assert check("tammes_50", {"points": same}).score == 0
    assert check("tammes_50", {"points": [[1, 0, 0], [2, 0, 0], [3e-1, 0, 0]] + [[0, 1, 0]] * 47}).score == 0  # scaled copies
    assert check("tammes_50", {"points": [[1, 0, 0], [-1, 0, 0]] + [[0, 0, 1]] * 48}).score == 0  # others repeat
    rng = random.Random(3)
    for _ in range(3):
        pts = [[rng.randint(-9, 9) / 4 for _ in range(3)] for _ in range(50)]
        if any(not any(p) for p in pts):
            continue
        r = check("tammes_50", {"points": pts})
        assert r.status == "no_improvement"
        assert abs(float(num(r.score)) - tammes_ref(pts)) < 1e-12 or num(r.score) == 0


def test_tammes_score_value_to_many_digits():
    # 45 degrees apart: d = sqrt(2 - sqrt(2))
    s = _tammes_score([(1, 0, 0), (1, 1, 0)])
    assert s.startswith("0.76536686473017954345691996806")
    assert abs(float(s) - math.sqrt(2 - math.sqrt(2))) < 1e-15
    # antipodal points: distance 2; tiny angle keeps full digits (no cancellation)
    assert _tammes_score([(1, 0, 0), (-1, 0, 0)]).startswith("2")
    s = _tammes_score([(10**20, 0, 0), (10**20, 1, 0)])  # angle 1e-20, d = 1e-20
    assert s.startswith("1.00000000000000000000000000000000000000000") or s.startswith("9.999999999999999999999999999999")


@pytest.mark.parametrize("pid", ["tammes_50", "square_difference_free"])
def test_irrational_scores_are_decided_at_1e_35(pid):
    spec = PROBLEMS[pid]
    s = Fraction(Decimal(exact_check(pid, cand(pid)).score))
    eps = Fraction(1, 10**35)
    assert exact_check(pid, cand(pid), baseline=s - spec.margin - eps).status == "improvement"
    assert exact_check(pid, cand(pid), baseline=s - spec.margin + eps).status == "no_improvement"

def test_circles_hand_cases():
    row = [[f"{(2 * i + 1) / 64:.6f}", "0.5", "0.015625"] for i in range(32)]  # touching neighbours
    assert score_of("circles_32", {"circles": row}) == Fraction(1, 2)
    moved = copy.deepcopy(row)
    moved[1][0] = "0.046874"  # a hair into circle 0
    assert check("circles_32", {"circles": moved}).status == "invalid"
    out = copy.deepcopy(row)
    out[0][0] = "0.015624"  # a hair over the left wall
    assert check("circles_32", {"circles": out}).status == "invalid"
    top = copy.deepcopy(row)
    top[5][1] = "0.984376"
    assert check("circles_32", {"circles": top}).status == "invalid"
    same = [["0.5", "0.5", "0.1"]] * 32
    assert check("circles_32", {"circles": same}).status == "invalid"
    assert check("circles_32", {"circles": [["0.5", "0.5", "-0.1"]] * 32}).status == "invalid"


def test_isosceles_and_sphere_hand_cases():
    iso = "no_isosceles_100"
    assert check(iso, {"points": [[0, 0], [0, 1], [0, 3]]}).score == 3
    assert check(iso, {"points": [[0, 0], [0, 1], [0, 2]]}).status == "invalid"  # equally spaced on a line
    assert check(iso, {"points": [[0, 0], [3, 4], [6, 0]]}).status == "invalid"
    assert check(iso, {"points": [[0, 0], [1, 0], [0, 1]]}).status == "invalid"  # apex at (0, 0)
    assert check(iso, {"points": [[5, 5], [5, 5]]}).score == 1
    rng = random.Random(11)
    for _ in range(20):
        pts = sorted({(rng.randrange(8), rng.randrange(8)) for _ in range(rng.randint(3, 9))})
        ref = not any((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 == (b[0] - c[0]) ** 2 + (b[1] - c[1]) ** 2
                      for a, b, c in itertools.permutations(pts, 3))
        assert (check(iso, {"points": pts}).status != "invalid") == ref, pts


def test_sphere_matches_float_determinants_and_pigeonhole():
    sph = "no_five_on_sphere_12"
    rng = random.Random(5)
    seen = set()
    for _ in range(60):
        pts = sorted({tuple(rng.randrange(4) for _ in range(3)) for _ in range(rng.randint(5, 10))})
        ref = all(abs(np.linalg.det(np.array([[*p, sum(c * c for c in p), 1] for p in five], float))) > 1e-6
                  for five in itertools.combinations(pts, 5))
        r = check(sph, {"points": pts})
        assert (r.status != "invalid") == ref, pts
        seen.add(ref)
    assert seen == {True, False}  # the sample contains both kinds
    assert check(sph, {"points": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [5, 7, 0]]}).status == "invalid"  # plane
    assert check(sph, {"points": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 1]]}).status == "invalid"  # cube
    assert check(sph, {"points": [[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2], [2, 2, 0]]}).status == "invalid"
    assert check(sph, {"points": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [3, 1, 2]]}).score == 5
    everything = [[x, y, z] for x in range(12) for y in range(12) for z in range(12)]
    r = check(sph, {"points": everything})
    assert r.status == "invalid" and "48" in r.reason


def test_kakeya_hand_cases():
    full = [[x, y, z] for x in range(11) for y in range(11) for z in range(11)]
    r = check("kakeya_f11_3d", {"points": full + full[:20]})
    assert r.status == "no_improvement" and r.score == 1331  # repeats count once
    assert check("kakeya_f11_3d", {"points": []}).status == "invalid"
    assert check("kakeya_f11_3d", {"points": [p for p in full if p[2] == 0]}).status == "invalid"  # a plane\n    assert check("kakeya_f11_3d", {"points": [[0, 0, 0]]}).status == "invalid"


def test_square_difference_free_hand_cases():
    sdf = "square_difference_free"
    assert check(sdf, {"m": 4, "set": [0]}).status == "invalid"  # not square-free
    assert check(sdf, {"m": 205, "set": [0]}).score == Fraction(1, 2)
    assert check(sdf, {"m": 205, "set": [3, 3, 3]}).score == Fraction(1, 2)
    assert check(sdf, {"m": 5, "set": [0, 1]}).status == "invalid"  # 1 = 1^2
    assert check(sdf, {"m": 5, "set": [0, 4]}).status == "invalid"  # difference -4 = 1
    r = check(sdf, {"m": 5, "set": [0, 2]})  # squares mod 5 are 1, 4; neither 2 nor -2 = 3
    assert r.status == "no_improvement"
    assert abs(float(num(r.score)) - (0.5 + math.log(2) / (2 * math.log(5)))) < 1e-15
    assert r.score.startswith("0.71533827903669652533505328438")
    # comparison against the frozen record, decided without floating point
    base = exact_check(sdf, cand(sdf)).score
    assert exact_check(sdf, cand(sdf), baseline=Fraction(Decimal(base)) - Fraction(1, 10**25)).status == "no_improvement"
    assert exact_check(sdf, cand(sdf), baseline=Fraction(Decimal(base)) - Fraction(11, 10**10)).status == "improvement"


def test_union_area_matches_shapely_on_small_instances():
    from shapely import geometry
    from shapely.ops import unary_union
    rng = random.Random(1)
    for n in (1, 2, 3, 4, 6, 8):
        xs = [Fraction(rng.randint(-40, 40), 100) for _ in range(n)]
        tri = [geometry.Polygon([(float(x), 0), (float(x) + 1 / n, 0), (float(x) + i / n, 1)])
               for i, x in enumerate(xs, 1)]
        assert abs(float(_union_area(xs)) - unary_union(tri).area) < 1e-12, xs
    assert _union_area([Fraction(0)]) == Fraction(1, 2)  # one triangle, base 1, height 1
    far = [Fraction(10 * i) for i in range(5)]
    assert _union_area(far) == Fraction(5, 2 * 5)  # n = 5, base 1/5, height 1, disjoint: n * 1/10


@pytest.mark.slow
def test_needle_record_matches_shapely_and_timing():
    t = time.time()
    r = exact_check("kakeya_needle_128", cand("kakeya_needle_128"))
    took = time.time() - t
    xs = [float(Fraction(x)) for x in record("kakeya_needle_128")["x"]]
    from shapely import geometry
    from shapely.ops import unary_union
    tri = [geometry.Polygon([(x, 0), (x + 1 / 128, 0), (x + i / 128, 1)]) for i, x in enumerate(xs, 1)]
    assert abs(float(r.score) - unary_union(tri).area) < 1e-12
    print(f"\nproblem 9, 128 offsets with 25 decimals: {took:.1f} s")
    assert took < 300


@pytest.mark.slow
def test_ring_loading_sixteen_pairs_timing():
    rng = random.Random(2)
    pairs = []
    for _ in range(16):
        u = Fraction(rng.randrange(10**25), 10**25)
        v = Fraction(rng.randrange(10**25), 10**25) * (1 - u)
        pairs.append((f"{float(u):.25f}", f"{float(v):.25f}"))  # 25 decimals, so beyond int64 scaling
    obj = {"pairs": pairs}
    t = time.time()
    r = check("ring_loading", obj)
    took = time.time() - t
    assert r.status in ("no_improvement", "improvement")
    print(f"\nproblem 61, m = 16 with 25 decimals: {took:.1f} s")
    assert took < 60


def test_exact_check_in_a_separate_process_gives_the_same_answer_or_gives_up():
    from voidh.exact import exact_check_limited
    c = parse_candidate(b'{"pairs": [["0.5", "0.5"]]}', "ring_loading")
    assert exact_check_limited("ring_loading", c) == exact_check("ring_loading", c)
    r = exact_check_limited("ring_loading", c, limit=0.01)
    assert (r.status, r.score) == ("unresolved", None) and "0.01 s" in r.reason
