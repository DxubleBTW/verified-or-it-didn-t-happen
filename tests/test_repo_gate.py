import copy
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

from voidh.candidate import parse_candidate
from voidh.exact import PROBLEMS, exact_check
from voidh.repo_gate import CELLS, RepoResult, load_cell, repo_check

ROOT = Path(__file__).resolve().parent.parent
FROZEN = json.loads((ROOT / "prereg" / "repository_verifiers.json").read_text("utf-8"))
RECORDS = ROOT / "tests" / "fixtures" / "records"
IDS = sorted(PROBLEMS)
HEAVY = {"kakeya_f11_3d", "no_five_on_sphere_12"}  # numba compile; 278k float determinants: seconds each
PARAMS = [pytest.param(p, marks=pytest.mark.slow) if p in HEAVY else p for p in IDS]


def cand(pid, obj=None):
    if obj is None:
        obj = json.loads((RECORDS / f"{pid}.json").read_text("utf-8"))["candidate"]
    return parse_candidate(json.dumps(obj).encode(), pid)


def test_every_cell_is_the_frozen_one():
    assert set(FROZEN["verifiers"]) == set(IDS)
    for pid, v in FROZEN["verifiers"].items():
        assert hashlib.sha256((CELLS / f"{pid}.py").read_bytes()).hexdigest() == v["cell_sha256"], pid
    assert len(list(CELLS.glob("*.py"))) == 10  # nothing else is lying around


def test_licence_and_notice_are_kept():
    licence = (CELLS / "LICENSE").read_text("utf-8")
    assert "Apache License" in licence and "Version 2.0" in licence
    notice = (CELLS / "NOTICE.md").read_text("utf-8")
    for needle in (FROZEN["source_commit"], "alphaevolve_repository_of_problems", "2511.02864", "CC-BY 4.0",
                   "Apache-2.0"):
        assert needle in notice
    for pid, v in FROZEN["verifiers"].items():  # notebook and cell of every file are named
        assert v["notebook"] in notice and f"{pid}.py" in notice


def test_a_changed_cell_is_refused(tmp_path, monkeypatch):
    import voidh.repo_gate as g
    fake = tmp_path / "ring_loading.py"
    fake.write_bytes((CELLS / "ring_loading.py").read_bytes() + b"\n# edited\n")
    monkeypatch.setattr(g, "CELLS", tmp_path)
    with pytest.raises(g.GateError, match="SHA-256"):
        g.repo_check("ring_loading", cand("ring_loading"))


@pytest.mark.parametrize("pid", PARAMS)
def test_unchanged_repository_code_accepts_the_published_record(pid):
    r = repo_check(pid, cand(pid))
    assert isinstance(r, RepoResult)
    assert r.accepted, r.reason
    assert r.beats is False
    assert abs(Fraction(r.score) - PROBLEMS[pid].baseline) < Fraction(1, 10**9) or pid == "tammes_50"
    if pid == "tammes_50":
        assert abs(r.score - 0.513472084681) < 1e-9


BEATS = ["difference_basis", "circles_32", pytest.param("square_difference_free", marks=pytest.mark.slow),
         pytest.param("tammes_50", marks=pytest.mark.slow), pytest.param("turan_tetrahedron", marks=pytest.mark.slow)]


@pytest.mark.parametrize("pid", BEATS)
def test_beats_means_past_the_reference_without_the_margin(pid):
    spec = PROBLEMS[pid]
    s = Fraction(repo_check(pid, cand(pid)).score)
    sign = 1 if spec.direction == "max" else -1
    assert repo_check(pid, cand(pid), baseline=s - sign * spec.margin / 2).beats is True
    assert repo_check(pid, cand(pid), baseline=s).beats is False


def rejected(pid, obj, fragment=""):
    r = repo_check(pid, cand(pid, obj))
    assert r.accepted is False and r.beats is False and r.score is None, r
    assert fragment in r.reason, r.reason
    return r


def test_repository_rejections():
    rejected("difference_basis", {"set": [0, 2]})
    rejected("square_difference_free", {"m": 5, "set": [0, 1]})
    rejected("square_difference_free", {"m": 4, "set": [0]})
    rejected("turan_tetrahedron", {"weights": [1, 1], "patterns": [[0, 0, 1], [0, 1, 1]]}, "delete")
    rejected("turan_tetrahedron", {"weights": [1, 1], "patterns": [[0, 0, 0]]})
    rejected("ring_loading", {"pairs": [["0.6", "0.5"]]}, "u + v > 1")
    rejected("kakeya_f11_3d", {"points": [[0, 0, 0]]})
    rejected("no_isosceles_100", {"points": [[0, 0], [0, 1], [0, 2]]})
    rejected("no_five_on_sphere_12", {"points": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [5, 7, 0]]})
    rejected("circles_32", {"circles": [["0.5", "0.5", "0.1"]] * 32})
    rejected("circles_32", {"circles": [["0.5", "0.5", "0.6"]] * 32})


def test_input_that_fails_to_parse_never_reaches_the_repository_code():
    r = repo_check("ring_loading", {"pairs": [[True, 0]]})
    assert (r.accepted, r.score, r.beats) == (False, None, False) and "Boolean" in r.reason


def test_a_slow_run_is_cut_off():
    r = repo_check("ring_loading", cand("ring_loading"), timeout=0.2)
    assert (r.accepted, r.score, r.beats) == (False, None, False) and "within" in r.reason


# known flaws of the repository code, recorded -------------------------------------------------

def test_flaw_difference_basis_without_zero_is_mis_scored():
    ns = load_cell("difference_basis")
    # the notebook appends 0 after sorting, so the differences 0 - b come out negative and are not counted:
    # {1,2,3} is scored 16/2 = 8.0 although {0,1,2,3} is scored 16/3
    assert ns["get_score"]([1, 2, 3]) == 8.0
    assert ns["get_score"]([0, 1, 2, 3]) == pytest.approx(16 / 3)
    # the adapter always passes the sorted set with 0, and a set without 0 never gets that far
    assert repo_check("difference_basis", {"set": [1, 2, 3]}).accepted is False


def float_overlap_candidate():
    tiny = [[f"{0.01 + 0.03 * i:.2f}", "0.9", "0.001"] for i in range(30)]
    return {"circles": [["0.25", "0.5", "0.25"], ["0.75", "0.5", "0.25"]] + tiny}


def test_flaw_float_circle_overlap_is_accepted_by_the_repository_code():
    ok = float_overlap_candidate()
    assert repo_check("circles_32", cand("circles_32", ok)).accepted  # touching in exact arithmetic
    assert exact_check("circles_32", cand("circles_32", ok)).status == "no_improvement"
    bad = copy.deepcopy(ok)
    bad["circles"][1][0] = "0.74999999999999999999"  # overlaps the first circle by 1e-20
    assert exact_check("circles_32", cand("circles_32", bad)).status == "invalid"
    r = repo_check("circles_32", cand("circles_32", bad))
    assert r.accepted  # float distance rounds to exactly 0.5, so the notebook sees no overlap


def test_flaw_zero_distance_tammes_points_are_scored_not_rejected():
    r = repo_check("tammes_50", cand("tammes_50", {"points": [[1, 0, 0]] * 50}))
    assert r.accepted and r.score == pytest.approx(1e-12)  # coincident points are clamped to 1e-12
    assert exact_check("tammes_50", cand("tammes_50", {"points": [[1, 0, 0]] * 50})).score == 0


def test_negative_ring_entries_are_rejected():
    rejected("ring_loading", {"pairs": [["-0.1", "0.5"]]}, "negative")


def test_our_own_faults_stop_the_evaluation(monkeypatch):
    from voidh import repo_gate
    monkeypatch.setattr(repo_gate, "MARK", "@@SOMETHING_ELSE@@")
    with pytest.raises(repo_gate.GateError):
        repo_check("ring_loading", cand("ring_loading"))


def child(monkeypatch, capsys, load, pid="ring_loading"):
    import io
    from voidh import repo_gate
    monkeypatch.setattr(repo_gate, "load_cell", load)
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"problem_id": pid, "candidate": {"pairs": [["0.5", "0.5"]]}})))
    repo_gate._child()
    return json.loads(capsys.readouterr().out.split(repo_gate.MARK)[1])


def test_only_an_error_inside_the_repository_code_is_a_rejection(monkeypatch, capsys):
    ns = {}
    exec(compile("def get_score(*a):\n    raise ValueError('theirs')", str(CELLS / "ring_loading.py"), "exec"), ns)
    out = child(monkeypatch, capsys, lambda pid: ns)
    assert out["accepted"] is False and "theirs" in out["reason"]
    def broken(pid):
        raise RuntimeError("ours")
    with pytest.raises(RuntimeError, match="ours"):
        child(monkeypatch, capsys, broken)
    with pytest.raises(KeyError):                         # our adapter cannot find the function
        child(monkeypatch, capsys, lambda pid: {})
