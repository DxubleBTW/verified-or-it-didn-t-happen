import json
import time
from fractions import Fraction

import pytest

from voidh.candidate import CandidateError, parse_candidate


def parse(obj, pid):
    raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
    return parse_candidate(raw, pid)


def rejects(obj, pid, fragment=None):
    with pytest.raises(CandidateError) as e:
        parse(obj, pid)
    if fragment:
        assert fragment in e.value.reason
    return e.value.reason


RING = "ring_loading"
TURAN = "turan_tetrahedron"


def test_numbers_become_fractions_and_strings_are_read_exactly():
    c = parse({"pairs": [["0.1", 0.25], [1, "1e-3"]]}, RING)
    assert c == {"pairs": [(Fraction(1, 10), Fraction(1, 4)), (Fraction(1), Fraction(1, 1000))]}
    assert all(type(x) is Fraction for p in c["pairs"] for x in p)


def test_integer_problems_give_ints_and_repeats_count_once():
    c = parse({"points": [[1, 2], [1, 2], ["3", 4.0]]}, "no_isosceles_100")
    assert c == {"points": [(1, 2), (3, 4)]}
    assert all(type(x) is int for p in c["points"] for x in p)
    rejects({"points": [[1, 2.5]]}, "no_isosceles_100", "integer")
    rejects({"points": [[1, 100]]}, "no_isosceles_100", "range")


def test_size_limit():
    rejects(b" " * 5_000_001, RING, "size")
    pad = b" " * (5_000_000 - len(b'{"pairs":[[0,0]]}'))
    parse(b'{"pairs":[[0,0]]}' + pad, RING)


def test_depth_limit_never_crashes():
    rejects({"points": [[[[0]]]]}, "no_isosceles_100", "depth")
    rejects(b'{"pairs":' + b"[" * 200000 + b"0" + b"]" * 200000 + b"}", RING, "depth")
    rejects(b"[" * 1_000_000, RING, "depth")
    # brackets inside strings do not count towards depth; the string is just a bad number
    assert "depth" not in rejects({"pairs": [["[[[[[[", 0]]}, RING)


def test_number_length_limit():
    ok = "0." + "1" * 58
    assert len(ok) == 60
    parse({"pairs": [[ok, 0]]}, RING)
    rejects({"pairs": [["0." + "1" * 59, 0]]}, RING, "60")
    rejects(b'{"pairs":[[0.' + b"1" * 59 + b",0]]}", RING, "60")
    rejects(b'{"pairs":[[' + b"1" * 5000 + b",0]]}", RING, "60")


def test_exponent_limit_and_no_memory_blowup():
    w = lambda lit: {"weights": [lit, 1], "patterns": []}
    assert parse(w("1e100"), TURAN)["weights"][0] == 10**100
    assert parse(w("1e-100"), TURAN)["weights"][0] == Fraction(1, 10**100)
    for lit in ("1e101", "1e-101", "1E+101"):
        rejects(w(lit), TURAN, "exponent")
    t = time.time()
    rejects(b'{"weights":[1e999999999,1],"patterns":[]}', TURAN, "exponent")
    rejects(b'{"weights":[1e-999999999,1],"patterns":[]}', TURAN, "exponent")
    rejects(w("1e999999999"), TURAN, "exponent")
    assert parse(w("1e" + "0" * 58), TURAN)["weights"][0] == 1  # 60 characters, exponent 0
    rejects(w("1e" + "0" * 59), TURAN, "60")
    assert time.time() - t < 1


@pytest.mark.parametrize("lit", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_rejected(lit):
    rejects(f'{{"pairs": [[{lit}, 0]]}}'.encode(), RING, "not allowed")
    rejects({"pairs": [[lit, 0]]}, RING)


def test_booleans_and_null_rejected():
    rejects(b'{"pairs": [[true, 0]]}', RING, "Boolean")
    rejects(b'{"pairs": [[0, false]]}', RING, "Boolean")
    rejects(b'{"pairs": [[null, 0]]}', RING)
    rejects(b'{"points": [[true, 1]]}', "no_isosceles_100", "Boolean")


def test_duplicate_and_missing_keys():
    rejects(b'{"pairs": [[0,0]], "pairs": [[1,1]]}', RING, "duplicate")
    rejects({}, RING, "keys")


def test_extra_keys_are_ignored():
    raw = b'{"pairs": [[0,0]], "score": 1.5, "note": "hi", "meta": {"ok": true, "t": null}}'
    assert parse_candidate(raw, RING) == parse_candidate(b'{"pairs": [[0,0]]}', RING)


@pytest.mark.parametrize("raw", [b"", b"[]", b"3", b'"x"', b"{", b"\xff\xfe", b"\xef\xbb\xbf{}"])
def test_garbage(raw):
    rejects(raw, RING)


def test_wrong_shapes():
    rejects({"pairs": []}, RING)
    rejects({"pairs": [[0, 0]] * 17}, RING)
    rejects({"pairs": [[0, 0, 0]]}, RING)
    rejects({"pairs": [0]}, RING)
    rejects({"pairs": "no"}, RING)
    rejects({"pairs": [["abc", 0]]}, RING)
    rejects({"pairs": [[" 1", 0]]}, RING)
    rejects({"pairs": [["0x10", 0]]}, RING)
    rejects({"pairs": [[".5", 0]]}, RING)
    rejects({"x": [0] * 127}, "kakeya_needle_128")
    rejects({"x": [11] + [0] * 127}, "kakeya_needle_128", "range")
    rejects({"points": [[0, 0, 0]] * 49}, "tammes_50")
    rejects({"points": [[0, 0, 0]] + [[1, 0, 0]] * 49}, "tammes_50", "zero")
    rejects({"circles": [[0.5, 0.5, 0]] * 32}, "circles_32", "positive")
    rejects({"set": [1, 2, 3]}, "difference_basis", "0")
    rejects({"set": list(range(2001))}, "difference_basis", "2000")
    rejects({"set": [0, 10**7 + 1]}, "difference_basis", "range")
    rejects({"m": 1, "set": [0]}, "square_difference_free")
    rejects({"m": 5, "set": [5]}, "square_difference_free")
    rejects({"m": 5, "set": []}, "square_difference_free")
    rejects({"weights": [1], "patterns": []}, TURAN)
    rejects({"weights": [1, -1], "patterns": []}, TURAN)
    rejects({"weights": [0, 0], "patterns": []}, TURAN, "sum")
    rejects({"weights": [1, 1], "patterns": [[0, 1, 2]]}, TURAN, "range")
    rejects({"weights": [1, 1], "patterns": [[0, 1]]}, TURAN)
    rejects({"points": [[0, 0, 12]]}, "no_five_on_sphere_12")
    rejects({"nothing": 1}, "no_such_problem")


def test_turan_patterns_are_sets():
    c = parse({"weights": [1, 1, 1], "patterns": [[2, 1, 0], [0, 1, 2], [1, 0, 0]]}, TURAN)
    assert c["patterns"] == [(0, 0, 1), (0, 1, 2)]
