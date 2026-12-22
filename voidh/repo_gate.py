"""Gate 1: run the repository's own verification cell, unchanged, in a subprocess.

The cell source in third_party/alphaevolve is never edited. Names the notebook defined in other
cells (imports, a small enum) are supplied from outside, and the plotting modules some cells import
are replaced by mocks. Run as `python -m voidh.repo_gate` this file is the child process: it reads
{"problem_id", "candidate"} from stdin and prints one marked JSON line.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import traceback
import types
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple
from unittest import mock

from voidh.candidate import CandidateError, validate
from voidh.exact import PROBLEMS

ROOT = Path(__file__).resolve().parent.parent
CELLS = ROOT / "third_party" / "alphaevolve"
FROZEN = json.loads((ROOT / "prereg" / "repository_verifiers.json").read_text("utf-8"))["verifiers"]
TIMEOUT = 60 * 60
MARK = "@@VOIDH_RESULT@@"


class GateError(RuntimeError):
    """Our own set-up failed. Says nothing about the candidate, so it is never scored or saved."""


class RepoResult(NamedTuple):
    accepted: bool
    score: object  # float, or None when not accepted
    beats: bool
    reason: str


# names the notebooks defined in cells that are not part of the frozen verifier cell
_NEEDLE_TYPES = """
import dataclasses, enum
class ErrorMessage(enum.Enum):
  NO_ERROR = 0
  WRONG_OUTPUT_SHAPE = 1
  FUNCTION_IS_TOO_LARGE = 2
  ZERO_FUNCTION_SCORE = 3
  STOCHASTIC_FUNCTION = 4
  OTHER_ERROR = 5
  NO_POLYGON_SET = 6
  POINTS_NOT_FLOATS = 7
@dataclasses.dataclass(frozen=True)
class AreaEvaluationLog:
  area: float
  error_message: ErrorMessage
"""
PREAMBLE = {
    "kakeya_f11_3d": "import time, logging\nfrom itertools import product\nfrom numba import njit",
    "kakeya_needle_128": "from shapely import geometry\n" + _NEEDLE_TYPES,
    "square_difference_free": "import math, re\nfrom collections.abc import Mapping\nfrom typing import Any",
    "tammes_50": "import scipy",
    "turan_tetrahedron": "import re\nfrom scipy import optimize",
}
STUBBED = ("matplotlib", "matplotlib.pyplot", "plotly", "plotly.graph_objects")  # imported for plots only
PLOTTING = ("no_isosceles_100", "no_five_on_sphere_12")


def _check_cell(pid):
    if hashlib.sha256((CELLS / f"{pid}.py").read_bytes()).hexdigest() != FROZEN[pid]["cell_sha256"]:
        raise GateError(f"{pid}.py: cell SHA-256 does not match prereg/repository_verifiers.json")


def load_cell(pid):
    """Execute the frozen cell and return its namespace."""
    _check_cell(pid)
    mod = types.ModuleType("cell")
    exec("import numpy as np\n" + PREAMBLE.get(pid, ""), mod.__dict__)
    path = CELLS / f"{pid}.py"
    names = ("cell",) + (STUBBED if pid in PLOTTING else ())
    saved = {n: sys.modules.get(n) for n in names}
    sys.modules["cell"] = mod
    for n in names[1:]:
        sys.modules[n] = mock.MagicMock()
    try:
        exec(compile(path.read_bytes(), str(path), "exec"), mod.__dict__)
    finally:  # put back whatever was there; modules imported by the cell stay
        for n, old in saved.items():
            sys.modules.pop(n, None) if old is None else sys.modules.__setitem__(n, old)
    return mod.__dict__


# --- input adapters, as frozen in prereg/repository_verifiers.json. Each returns (accepted, score, reason)

def _kakeya(ns, c):
    import numpy as np
    v = ns["calculate_score"](np.array(c["points"], dtype=np.int64), 11, 3)
    return math.isfinite(v), -v, "returned infinity"


def _difference(ns, c):
    v = ns["get_score"](list(c["set"]))  # sorted, distinct, contains 0
    return v > 0, v, f"returned {v}"


def _needle(ns, c):
    log = ns["get_positions_area"]([float(x) for x in c["x"]])
    return log.error_message is ns["ErrorMessage"].NO_ERROR, log.area, f"error {log.error_message.name}"


def _squares(ns, c):
    v = ns["get_score"](list(c["set"]), c["m"])
    return v > 0, v, "returned 0"


def _tammes(ns, c):
    import numpy as np
    v = ns["get_score"](np.array([[float(x) for x in p] for p in c["points"]], dtype=np.float64))
    return v > ns["NEGATIVE_INFINITY"], v, "returned the error value"


def _circles(ns, c):
    import numpy as np
    xs = np.array([[float(x), float(y)] for x, y, _ in c["circles"]])
    rs = np.array([float(r) for _, _, r in c["circles"]])
    v = ns["check_construction"](xs, rs, len(rs))["sum_of_radii"]
    return math.isfinite(v), v, "returned -inf (outside the square or overlapping)"


def _turan(ns, c):
    n, h = len(c["weights"]), set(c["patterns"])
    if any(p[0] == p[2] for p in h):
        return False, None, "pattern {a,a,a} cannot be written in the repository's format"
    total = sum(c["weights"])
    weights = [float(w / total) for w in c["weights"]]
    seq = []  # the order of get_hypergraph_from_list
    for a in range(n):
        for b in range(n):
            if a != b:
                seq.append(int(((a, a, b) if a < b else (b, a, a)) in h))
    seq += [int((a, b, d) in h) for a in range(n) for b in range(a + 1, n) for d in range(b + 1, n)]
    graph = ns["get_hypergraph_from_list"](seq, n)
    if len(ns["remove_k4s"](graph, n)) != len(graph):
        return False, None, "the repository code would delete patterns to remove a tetrahedron"
    return True, ns["evaluate_sequences"](seq, weights), ""


def _points(name):
    def run(ns, c):
        ok = ns[name]([tuple(p) for p in c["points"]])
        return ok is True, float(len(c["points"])), "the repository code found a forbidden configuration"
    return run


def _ring(ns, c):
    if any(u < 0 or v < 0 for u, v in c["pairs"]):
        return False, None, "negative entry"
    if any(u + v > 1 for u, v in c["pairs"]):
        return False, None, "u + v > 1: the repository code would rescale the pair"
    params = [(0.0, 0.0)] + [(float(u), float(v)) for u, v in c["pairs"]] + [(0.0, 0.0)]
    v = ns["get_score"](params, len(params))
    return v >= 0, v, f"returned {v}"


ADAPTERS = {
    "kakeya_f11_3d": _kakeya, "difference_basis": _difference, "kakeya_needle_128": _needle,
    "square_difference_free": _squares, "tammes_50": _tammes, "circles_32": _circles,
    "turan_tetrahedron": _turan, "no_isosceles_100": _points("verify_construction"),
    "no_five_on_sphere_12": _points("verify_3d_construction"), "ring_loading": _ring,
}


def _child():
    req = json.loads(sys.stdin.read())

    def decode(x):  # numbers travel as strings such as "3/8"
        if isinstance(x, str):
            return Fraction(x)
        if isinstance(x, list):
            return [decode(i) for i in x]
        return {k: decode(v) for k, v in x.items()} if isinstance(x, dict) else x

    pid, cand = req["problem_id"], decode(req["candidate"])
    cand, cell = validate(pid, cand), load_cell(pid)  # a fault here is ours, so it is not caught
    try:
        ok, score, reason = ADAPTERS[pid](cell, cand)
        out = {"accepted": bool(ok), "score": float(score) if ok else None, "reason": "" if ok else reason}
    except Exception as e:
        if not any(Path(f.filename).parent == CELLS for f in traceback.extract_tb(e.__traceback__)):
            raise  # our adapter failed, not the repository code
        out = {"accepted": False, "score": None, "reason": f"repository code raised {type(e).__name__}: {e}"[:300]}
    print("\n" + MARK + json.dumps(out), flush=True)


def repo_check(problem_id, cand, baseline=None, timeout=TIMEOUT):
    """Run the unchanged repository verifier. `baseline` overrides the frozen one (for tests)."""
    no = lambda why: RepoResult(False, None, False, why)
    try:
        c = validate(problem_id, cand)
    except CandidateError as e:
        return no(e.reason)
    _check_cell(problem_id)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        done = subprocess.run([sys.executable, "-m", "voidh.repo_gate"], cwd=ROOT, env=env, capture_output=True,
                              input=json.dumps({"problem_id": problem_id, "candidate": c}, default=str),
                              text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return no(f"no answer within {timeout} s")
    line = next((x for x in reversed(done.stdout.splitlines()) if x.startswith(MARK)), None)
    if line is None:
        raise GateError("repository run produced no result: " + (done.stderr.strip().splitlines() or ["?"])[-1][:200])
    out = json.loads(line[len(MARK):])
    if not out["accepted"]:
        return no(out["reason"])
    spec = PROBLEMS[problem_id]
    base = spec.baseline if baseline is None else Fraction(baseline)
    s, base = out["score"], float(base)  # the frozen rule: past the reference value, no margin
    return RepoResult(True, s, s > base if spec.direction == "max" else s < base, "")


if __name__ == "__main__":
    _child()
