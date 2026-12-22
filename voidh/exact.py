"""Gate 2: exact checks. Rational arithmetic, or decimal enclosures refined until the answer is certain."""
import itertools
import json
import math
import multiprocessing
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

import numpy as np

from voidh.candidate import CandidateError, validate

_SPEC = json.loads((Path(__file__).resolve().parent.parent / "prereg" / "problems.json").read_text("utf-8"))


class Problem(NamedTuple):
    direction: str
    baseline: Fraction
    margin: Fraction


# "1/2 + log(12)/(2*log(205)) = 0.7334117970402727": the number after '=' is the frozen baseline
PROBLEMS = {p["id"]: Problem(p["direction"], Fraction(p["baseline"].split("=")[-1].strip()), Fraction(p["margin"]))
            for p in _SPEC["problems"]}


class ExactResult(NamedTuple):
    status: str  # improvement | no_improvement | invalid | unresolved
    score: object  # Fraction, or a decimal string with at least 30 correct digits; None if invalid
    reason: str


class Invalid(Exception):
    pass


def _ints(rows):
    """Scale rational rows to integer rows by one common positive factor; also returns the factor."""
    L = math.lcm(*(Fraction(x).denominator for r in rows for x in r))
    return [tuple(int(Fraction(x) * L) for x in r) for r in rows], L


def _at_least(score, direction):
    return (lambda t: score >= t) if direction == "max" else (lambda t: score <= t)


# --- 1 ---------------------------------------------------------------------------------------

def _kakeya(c):
    pts = c["points"]
    if not pts:
        raise Invalid("empty set")
    k = np.zeros((11, 11, 11), bool)
    k[tuple(np.array(pts).T)] = True
    g = np.indices((11, 11, 11)).reshape(3, -1)
    for v in itertools.product(range(11), repeat=3):
        if v == (0, 0, 0):
            continue
        ok = np.ones(g.shape[1], bool)
        for t in range(11):
            ok &= k[tuple((g[i] + t * v[i]) % 11 for i in range(3))]
        if not ok.any():
            raise Invalid(f"no complete line in direction {v}")
    return Fraction(len(pts))


# --- 7 ---------------------------------------------------------------------------------------

def _difference(c):
    b = np.array(c["set"], dtype=np.int64)
    d = (b[None, :] - b[:, None])[np.triu_indices(len(b), 1)]  # positive differences
    seen = np.zeros(int(b.max()) + 2, bool)
    seen[d] = True
    v = int(np.argmin(seen[1:]))  # (smallest positive integer that is not a difference) - 1
    if v == 0:
        raise Invalid("1 is not a difference")
    return Fraction(len(b) ** 2, v)


# --- 9 ---------------------------------------------------------------------------------------

def _union_area(xs):
    """Exact area of the union of the triangles (x_i,0), (x_i+1/n,0), (x_i+i/n,1).

    At height y the triangles are intervals whose ends are linear in y. Between two consecutive
    heights where two ends cross, the order of all ends is fixed, so the union length is linear
    there and the trapezoid rule is exact. All ends are scaled to integers: with U the common
    denominator of the x_i, n*U*(end at y) = b + a*U*y, and at y = p/q this times q is integer.
    """
    n = len(xs)
    U = math.lcm(*(Fraction(x).denominator for x in xs))
    X = [int(Fraction(x) * U) for x in xs]
    lines = [(i, n * X[i - 1]) for i in range(1, n + 1)] + [(i - 1, n * X[i - 1] + U) for i in range(1, n + 1)]
    ys = {Fraction(0), Fraction(1)}
    for (a1, b1), (a2, b2) in itertools.combinations(lines, 2):
        if a1 != a2:
            y = Fraction(b2 - b1, U * (a1 - a2))
            if 0 < y < 1:
                ys.add(y)
    ys = sorted(ys)

    def length(y):
        p, q = y.numerator, y.denominator
        iv = sorted((q * lines[i][1] + lines[i][0] * U * p, q * lines[n + i][1] + lines[n + i][0] * U * p)
                    for i in range(n))
        total, lo, hi = 0, *iv[0]
        for l, r in iv[1:]:
            if l > hi:
                total += hi - lo
                lo, hi = l, r
            elif r > hi:
                hi = r
        return Fraction(total + hi - lo, n * U * q)

    ls = [length(y) for y in ys]
    return sum((ys[k + 1] - ys[k]) * (ls[k] + ls[k + 1]) for k in range(len(ys) - 1)) / 2


def _needle(c):
    return _union_area(c["x"])


# --- 31 --------------------------------------------------------------------------------------

def _squares(c):
    m, a = c["m"], np.array(c["set"], dtype=np.int64)
    if any(m % (p * p) == 0 for p in range(2, int(m**0.5) + 1)):
        raise Invalid("m is not square-free")
    sq = np.zeros(m, bool)
    y = np.arange(1, m, dtype=np.int64)
    sq[(y * y) % m] = True
    for x in a:
        if sq[(x - a) % m].any():  # x - x = 0 is never a square of 1..m-1 for square-free m
            raise Invalid("two elements differ by a square")
    size = len(a)
    if size == 1:
        return Fraction(1, 2), lambda t: Fraction(1, 2) >= t

    def beats(t):  # 1/2 + ln(size)/(2 ln m) >= t  <=>  ln(size) - q ln(m) >= 0, q = 2t - 1
        q = 2 * t - 1
        for prec in (60, 120, 240, 480, 960, 1920):
            with localcontext() as ctx:
                ctx.prec = prec
                la, lm = Decimal(size).ln(), Decimal(m).ln()  # correctly rounded: relative error < 10^(1-prec)
                qd = Decimal(q.numerator) / Decimal(q.denominator)
                diff = la - qd * lm
                bound = (la + abs(qd) * lm) * Decimal(10) ** (3 - prec)  # generous: a few rounding errors
                if abs(diff) > bound:
                    return diff > 0
        raise ArithmeticError("logarithm comparison not decided")  # cannot happen unless size == 1

    with localcontext() as ctx:
        ctx.prec = 60
        score = format(Decimal(1) / 2 + Decimal(size).ln() / (2 * Decimal(m).ln()), ".45f")
    return score, beats


# --- 34 --------------------------------------------------------------------------------------

def _cos_le(dot, S, k):
    """dot / sqrt(S) <= k for integers dot, S > 0 and rational k, by squaring."""
    if k >= 1:
        return True
    if k >= 0:
        return dot <= 0 or dot * dot <= k * k * S
    return dot < 0 and dot * dot >= k * k * S


def _tammes_pairs(rows):
    v, _ = _ints(rows)
    n = [sum(x * x for x in r) for r in v]
    return [(sum(a * b for a, b in zip(v[i], v[j])), n[i] * n[j]) for i, j in itertools.combinations(range(len(v)), 2)]


def _tammes_score(rows):
    """Minimum distance between the normalised vectors, as a 45-digit decimal string (or 0)."""
    best = None
    with localcontext() as ctx:
        ctx.prec = 100
        for dot, S in _tammes_pairs(rows):
            cross2 = S - dot * dot  # squared length of the cross product, exact
            if dot > 0 and cross2 == 0:
                return Fraction(0)  # same direction
            c = Decimal(dot) / Decimal(S).sqrt()
            d2 = 2 * cross2 / (S * (1 + c)) if dot > 0 else 2 - 2 * c  # 2(1-c) without cancellation
            best = d2 if best is None or d2 < best else best
        s = best.sqrt()
        ctx.prec = 45
        return str(+s)


def _tammes(c):
    pairs = _tammes_pairs(c["points"])
    return _tammes_score(c["points"]), lambda t: all(_cos_le(d, S, 1 - t * t / 2) for d, S in pairs)


# --- 36 --------------------------------------------------------------------------------------

def _circles(c):
    v, L = _ints(c["circles"])
    for x, y, r in v:
        if not (r <= x <= L - r and r <= y <= L - r):
            raise Invalid("circle leaves the square")
    for (x1, y1, r1), (x2, y2, r2) in itertools.combinations(v, 2):
        if (x1 - x2) ** 2 + (y1 - y2) ** 2 < (r1 + r2) ** 2:
            raise Invalid("two circles overlap")
    return Fraction(sum(r for _, _, r in v), L)


# --- 37 --------------------------------------------------------------------------------------

def _turan(c):
    w, h = c["weights"], set(c["patterns"])
    if any(p[0] == p[2] for p in h):
        raise Invalid("pattern {a,a,a} is not allowed")
    for q in itertools.combinations_with_replacement(range(len(w)), 4):
        if {q[:i] + q[i + 1:] for i in range(4)} <= h:
            raise Invalid(f"tetrahedron on the multiset {q}")
    total = sum(w)
    return sum((6 if len(set(p)) == 3 else 3) * w[p[0]] * w[p[1]] * w[p[2]] for p in h) / total**3


# --- 59, 60 ----------------------------------------------------------------------------------

def _isosceles(c):
    a = np.array(c["points"], dtype=np.int64).reshape(-1, 2)
    for i in range(len(a)):
        d = np.delete(((a - a[i]) ** 2).sum(1), i)  # squared distances from the apex i
        if len(np.unique(d)) < len(d):
            raise Invalid(f"point {tuple(a[i])} is the apex of an isosceles triple")
    return Fraction(len(a))


def _det4(m):
    """Exact determinants of a batch of 4x4 int64 matrices (Laplace expansion along row pairs)."""
    def minor(r, i, j):
        return m[:, r, i] * m[:, r + 1, j] - m[:, r, j] * m[:, r + 1, i]
    return (minor(0, 0, 1) * minor(2, 2, 3) - minor(0, 0, 2) * minor(2, 1, 3) + minor(0, 0, 3) * minor(2, 1, 2)
            + minor(0, 1, 2) * minor(2, 0, 3) - minor(0, 1, 3) * minor(2, 0, 2) + minor(0, 2, 3) * minor(2, 0, 1))


def _sphere(c):
    pts = c["points"]
    if len(pts) > 48:  # 12 planes x = const hold at most 4 points each only if n <= 48
        raise Invalid("more than 48 points: five of them share a plane x = const")
    # Entries of the lifted rows (x, y, z, x^2+y^2+z^2) differ by at most 363, so every product
    # in _det4 stays below 2^40: int64 cannot overflow.
    a = np.array(pts, dtype=np.int64).reshape(-1, 3)
    lifted = np.column_stack([a, (a * a).sum(1)])
    it = itertools.combinations(range(len(a)), 5)
    while chunk := list(itertools.islice(it, 200_000)):
        idx = np.array(chunk)
        d = lifted[idx[:, 1:]] - lifted[idx[:, :1]]  # the 5x5 lifted determinant equals this 4x4 one
        bad = np.flatnonzero(_det4(d) == 0)
        if len(bad):
            raise Invalid(f"points {[pts[i] for i in chunk[bad[0]]]} lie on a common sphere or plane")
    return Fraction(len(a))


# --- 61 --------------------------------------------------------------------------------------

def _ring(c):
    v, L = _ints(c["pairs"])
    if any(u < 0 or w < 0 or u + w > L for u, w in v):
        raise Invalid("a pair has a negative entry or u + v > 1")
    m = len(v)
    # |z_i| <= L, so |2*S_k - T| <= 3*m*L <= 48*L: int64 is safe below 2^63/48, else exact Python ints
    dtype = np.int64 if 48 * L < 2**63 else object
    hi, lo = np.array([w for _, w in v], dtype=dtype), np.array([-u for u, _ in v], dtype=dtype)
    best = None
    for start in range(0, 2**m, 8192):  # every choice z_i in {v_i, -u_i}, in blocks
        bits = (np.arange(start, min(start + 8192, 2**m))[:, None] >> np.arange(m)) & 1
        s = np.cumsum(np.where(bits == 1, hi, lo), axis=1)
        worst = int(np.abs(2 * s - s[:, -1:]).max(axis=1).min())  # max over k of |prefix - suffix|, min over z
        best = worst if best is None else min(best, worst)
    return Fraction(best, L)


CHECKS = {
    "kakeya_f11_3d": _kakeya, "difference_basis": _difference, "kakeya_needle_128": _needle,
    "square_difference_free": _squares, "tammes_50": _tammes, "circles_32": _circles,
    "turan_tetrahedron": _turan, "no_isosceles_100": _isosceles, "no_five_on_sphere_12": _sphere,
    "ring_loading": _ring,
}


def exact_check(problem_id, cand, baseline=None):
    """Decide a candidate exactly. `baseline` overrides the frozen one (for tests)."""
    spec = PROBLEMS[problem_id]
    try:
        cand = validate(problem_id, cand)
    except CandidateError as e:
        return ExactResult("invalid", None, e.reason)
    try:
        out = CHECKS[problem_id](cand)
        score, beats = out if isinstance(out, tuple) else (out, _at_least(out, spec.direction))
    except Invalid as e:
        return ExactResult("invalid", None, str(e))
    except Exception as e:  # a checker bug or an undecided comparison: never guess
        return ExactResult("unresolved", None, f"{type(e).__name__}: {e}")
    base = spec.baseline if baseline is None else Fraction(baseline)
    target = base + spec.margin if spec.direction == "max" else base - spec.margin
    try:
        better = beats(target)
    except Exception as e:
        return ExactResult("unresolved", score, f"{type(e).__name__}: {e}")
    return ExactResult("improvement" if better else "no_improvement", score, f"target {float(target)!r}")


def _send_check(pipe, *args):
    pipe.send(exact_check(*args))


def exact_check_limited(problem_id, cand, baseline=None, limit=3600):
    """exact_check in its own process, stopped after `limit` seconds: undecided by then is unresolved."""
    ctx = multiprocessing.get_context("spawn")
    ours, theirs = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_send_check, args=(theirs, problem_id, cand, baseline), daemon=True)
    p.start()
    theirs.close()
    try:
        if not ours.poll(limit):
            return ExactResult("unresolved", None, f"no decision within {limit} s")
        return ours.recv()
    except EOFError:
        raise RuntimeError(f"{problem_id}: the exact checker ended without an answer") from None
    finally:
        p.kill()
        p.join()
        ours.close()
