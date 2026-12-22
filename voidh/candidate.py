"""Read a candidate file: exact decimals, hard limits, one shape per problem."""
import json
import re
from fractions import Fraction

MAX_BYTES = 5_000_000
MAX_DEPTH = 4
MAX_NUMBER_CHARS = 60
MAX_EXPONENT = 100


class CandidateError(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE]([+-]?[0-9]+))?")
# a JSON string (skipped whole) or a bracket; the unrolled pattern keeps long strings cheap
_TOKEN = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"|[\[\]{}]', re.S)


def _literal(s):
    """Exact value of a JSON-style number literal, checked before anything is computed from it."""
    if len(s) > MAX_NUMBER_CHARS:
        raise CandidateError(f"number longer than {MAX_NUMBER_CHARS} characters")
    m = _NUMBER.fullmatch(s)
    if not m:
        raise CandidateError(f"not a number: {s[:20]!r}")
    if m.group(1) is not None and abs(int(m.group(1))) > MAX_EXPONENT:
        raise CandidateError(f"exponent outside [-{MAX_EXPONENT}, {MAX_EXPONENT}]")
    return Fraction(s)


def _constant(name):
    raise CandidateError(f"{name} is not allowed")


def _object(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise CandidateError(f"duplicate key {k!r}")
        out[k] = v
    return out


def _depth_ok(text):
    depth = 0
    for t in _TOKEN.findall(text):
        if t in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                return False
        elif t in "]}":
            depth -= 1
    return True


def _value(x):
    if isinstance(x, bool):
        raise CandidateError("Boolean where a number is expected")
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        if x.bit_length() > 200:
            raise CandidateError("number too long")
        return Fraction(x)
    if isinstance(x, str):
        return _literal(x)
    raise CandidateError(f"expected a number, got {type(x).__name__}")


def _integer(x, lo, hi):
    v = _value(x)
    if v.denominator != 1:
        raise CandidateError("expected an integer")
    if not lo <= v <= hi:
        raise CandidateError(f"integer outside range [{lo}, {hi}]")
    return int(v)


def _list(x, what, n=None, lo=0, hi=None):
    if not isinstance(x, (list, tuple)):
        raise CandidateError(f"{what} must be a list")
    if (n is not None and len(x) != n) or len(x) < lo or (hi is not None and len(x) > hi):
        raise CandidateError(f"{what} has the wrong length")
    return x


def _points(x, dim, top):
    pts = {tuple(_integer(c, 0, top) for c in _list(p, "point", dim)) for p in _list(x, "points")}
    return sorted(pts)


def _bounded(c, bound):
    c = _value(c)
    if abs(c) > bound:
        raise CandidateError(f"number outside range [-{bound}, {bound}]")
    return c


def _kakeya(d):
    return {"points": _points(d["points"], 3, 10)}


def _difference(d):
    s = sorted({_integer(a, 0, 10**7) for a in _list(d["set"], "set")})
    if 0 not in s:
        raise CandidateError("the set must contain 0")
    if len(s) > 2000:
        raise CandidateError("more than 2000 elements")
    return {"set": s}


def _needle(d):
    return {"x": [_bounded(a, 10) for a in _list(d["x"], "x", 128)]}


def _squares(d):
    m = _integer(d["m"], 2, 20000)
    s = sorted({_integer(a, 0, m - 1) for a in _list(d["set"], "set")})
    if not s:
        raise CandidateError("empty set")
    return {"m": m, "set": s}


def _tammes(d):
    pts = [tuple(_bounded(c, 10) for c in _list(p, "point", 3)) for p in _list(d["points"], "points", 50)]
    if any(all(c == 0 for c in p) for p in pts):
        raise CandidateError("zero vector")
    return {"points": pts}


def _circles(d):
    cs = [tuple(_value(c) for c in _list(p, "circle", 3)) for p in _list(d["circles"], "circles", 32)]
    if any(r <= 0 for _, _, r in cs):
        raise CandidateError("radius must be positive")
    return {"circles": cs}


def _turan(d):
    w = [_value(a) for a in _list(d["weights"], "weights", lo=2, hi=30)]
    if any(a < 0 for a in w):
        raise CandidateError("negative weight")
    if sum(w) <= 0:
        raise CandidateError("weights have no positive sum")
    pats = {tuple(sorted(_integer(v, 0, len(w) - 1) for v in _list(p, "pattern", 3)))
            for p in _list(d["patterns"], "patterns")}
    return {"weights": w, "patterns": sorted(pats)}


def _ring(d):
    ps = [tuple(_value(c) for c in _list(p, "pair", 2)) for p in _list(d["pairs"], "pairs", lo=1, hi=16)]
    return {"pairs": ps}


SHAPES = {
    "kakeya_f11_3d": ("points", _kakeya),
    "difference_basis": ("set", _difference),
    "kakeya_needle_128": ("x", _needle),
    "square_difference_free": ("m set", _squares),
    "tammes_50": ("points", _tammes),
    "circles_32": ("circles", _circles),
    "turan_tetrahedron": ("weights patterns", _turan),
    "no_isosceles_100": ("points", lambda d: {"points": _points(d["points"], 2, 99)}),
    "no_five_on_sphere_12": ("points", lambda d: {"points": _points(d["points"], 3, 11)}),
    "ring_loading": ("pairs", _ring),
}


def validate(problem_id, obj):
    """Shape and range check of the format line. Accepts parsed JSON or an earlier result."""
    if problem_id not in SHAPES:
        raise CandidateError(f"unknown problem {problem_id!r}")
    keys, build = SHAPES[problem_id]
    if not isinstance(obj, dict) or not set(keys.split()) <= set(obj):
        raise CandidateError(f"expected the keys: {keys}")
    return build(obj)


def parse_candidate(raw: bytes, problem_id: str) -> dict:
    if len(raw) > MAX_BYTES:
        raise CandidateError(f"size over {MAX_BYTES} bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise CandidateError("not UTF-8") from None
    if not _depth_ok(text):
        raise CandidateError(f"nesting depth over {MAX_DEPTH}")
    try:
        obj = json.loads(text, parse_int=_literal, parse_float=_literal, parse_constant=_constant,
                         object_pairs_hook=_object)
    except CandidateError:
        raise
    except (ValueError, RecursionError) as e:
        raise CandidateError(f"not valid JSON: {str(e)[:80]}") from None
    return validate(problem_id, obj)
