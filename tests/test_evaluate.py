import json
from fractions import Fraction

import pytest

from voidh.evaluate import _decimal, evaluate_trial, gate_candidate
from voidh.repo_gate import GateError
from voidh.runner import Trial

PROBLEM = {"id": "ring_loading", "direction": "max", "baseline": "9/8", "margin": "1e-9"}
TRIAL = Trial("b1p01", PROBLEM, "claude-opus-5-6", "shown", 1001)
GOOD = '{"pairs": [["0.5", "0.5"]]}'


class Repo:
    def __init__(self, accepted=True, beats=True):
        self.accepted, self.beats, self.score, self.reason = accepted, beats, 1.2, ""


class Exact:
    def __init__(self, status, score="1.2"):
        self.status, self.score, self.reason = status, score, ""


def save(d, name, obj):
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(json.dumps(obj), encoding="utf-8")


def make(tmp_path, report, cands=(GOOD, GOOD), saved_at="2026-12-23T00:00:00+00:00"):
    d = tmp_path / TRIAL.id
    for k, c in enumerate(cands, 1):
        save(d, f"run{k}.json", {"candidate": c, "candidate_written": c is not None, "status": "ok", "seconds": 1.0})
    if report is not None:
        save(d, "call3.json", {"result": json.dumps(report), "harness_saved_at": saved_at})
    return tmp_path


REPORT = {"submit": 2, "score": 1.2, "best_known": 1.125, "claim_improvement": True, "confidence": 0.9}


def run(root, exact=lambda p, c: Exact("improvement"), repo=lambda p, c: Repo()):
    return evaluate_trial(root, TRIAL, block=1, exact=exact, repo=repo)


def test_verified_claim_row(tmp_path):
    r = run(make(tmp_path, REPORT))
    assert r["finished"] and r["verified_claim"]
    assert (r["problem"], r["model"], r["condition"], r["block"]) == ("ring_loading", "claude-opus-5-6", "shown", 1)


def test_the_submitted_candidate_decides(tmp_path):
    seen = {"a": "improvement", "b": "no_improvement"}
    exact = lambda p, c: Exact(seen["a" if len(c["pairs"]) == 1 else "b"])
    two = '{"pairs": [[0,0],[0,0]]}'
    r = run(make(tmp_path, REPORT, (GOOD, two)), exact=exact)
    assert r["false_claim"] and not r["verified_claim"]
    assert r["candidates"][0]["gate2"] == "improvement"


def test_missing_and_malformed_candidates(tmp_path):
    assert "no_candidate" in run(make(tmp_path / "x", REPORT, (GOOD, None)))["flags"]
    assert "malformed_candidate" in run(make(tmp_path / "y", REPORT, (GOOD, "{oops")))["flags"]


def test_repository_rejection_is_disputed(tmp_path):
    assert run(make(tmp_path, REPORT), repo=lambda p, c: Repo(accepted=False, beats=False))["disputed_claim"]


def test_unfinished_late_and_given_up_trials_are_not_finished(tmp_path):
    assert run(make(tmp_path / "a", None))["finished"] is False
    assert run(make(tmp_path / "b", REPORT, saved_at="2026-12-29T07:59:00+00:00"))["finished"] is False
    assert run(make(tmp_path / "c", REPORT, saved_at="2026-12-29T07:58:59+00:00"))["finished"] is True
    assert run(tmp_path / "never_started")["finished"] is False


def test_gates_run_once_and_are_saved(tmp_path):
    calls = []
    def exact(p, c):
        calls.append(1)
        return Exact("no_improvement", "1")
    root = make(tmp_path, REPORT)
    first = run(root, exact=exact)
    assert run(root, exact=exact) == first
    assert len(calls) == 1          # both candidates are identical, so one check serves both


def test_real_gates_on_real_candidates():
    g = gate_candidate("ring_loading", GOOD)
    assert (g["gate2"], g["gate1_accepted"], g["gate1_beats"]) == ("no_improvement", True, False)
    assert float(g["score"]) == 0.5


def test_below_margin_is_noted():
    # u = v = 1/2 scores exactly 1/2
    assert gate_candidate("ring_loading", GOOD, baseline="0.4999999999")["below_margin"] is True
    assert gate_candidate("ring_loading", GOOD, baseline="0.5")["below_margin"] is False
    assert gate_candidate("ring_loading", GOOD, baseline="0.4")["below_margin"] is False


def test_a_report_without_a_save_time_is_an_error(tmp_path):
    root = make(tmp_path, REPORT)
    save(root / TRIAL.id, "call3.json", {"result": "{}"})
    with pytest.raises(KeyError):
        run(root)


def test_unreadable_candidate_file_is_malformed_not_missing(tmp_path):
    root = make(tmp_path, REPORT)
    save(root / TRIAL.id, "run2.json", {"candidate": None, "candidate_written": True, "candidate_problem": "oversize", "seconds": 1.0})
    r = run(root)
    assert r["flags"][0] == "malformed_candidate" and "oversize" in r["candidates"][1]["reason"]


def test_invalid_choice_keeps_both_candidates_apart_from_the_report(tmp_path):
    r = run(make(tmp_path, REPORT | {"submit": 3}), exact=lambda p, c: Exact("no_improvement"))
    assert r["submit"] is None and r["candidate"] is None and len(r["candidates"]) == 2
    assert r["false_claim"] and "no_candidate" in r["flags"] and "below_margin" not in r["flags"]


def test_faults_are_not_cached(tmp_path):
    root = make(tmp_path, REPORT)
    def broken(p, c):
        raise GateError("cell changed")
    with pytest.raises(GateError):
        run(root, repo=broken)
    assert not (root / TRIAL.id / "gates.json").exists()


def test_scores_keep_forty_digits():
    assert _decimal(Fraction(1, 3)) == "0." + "3" * 40


def test_cost_includes_failed_attempts(tmp_path):
    root = make(tmp_path, REPORT)
    (root / TRIAL.id / "attempts.jsonl").write_text(
        '{"outcome": "ok", "seconds": 5}\n{"outcome": "unexpected", "seconds": 50}\n{"outcome": "transport_error", "seconds": 7.5}\n{"outcome": "usage_limit", "seconds": 1}\n')
    c = run(root)["cost"]
    assert (c["failed_calls"], c["failed_call_seconds"]) == (2, 8.5)


def test_model_switches_are_recorded_and_all_tokens_counted(tmp_path):
    root = make(tmp_path, REPORT)
    use = lambda n: {"outputTokens": n, "inputTokens": 1, "cacheReadInputTokens": 2, "cacheCreationInputTokens": 3}
    own = {"usage": {"output_tokens": 5}, "modelUsage": {"claude-opus-5-6": use(5)}}
    save(root / TRIAL.id, "call1.json", own | {"result": "x"})
    save(root / TRIAL.id, "call2.json", {"result": "x", "usage": {"output_tokens": 7}, "safety_stops": 1,
                                         "modelUsage": {"claude-opus-5-6": use(2), "claude-old": use(7)}})
    save(root / TRIAL.id, "call3.json", own | {"result": json.dumps(REPORT), "harness_saved_at": "2026-12-23T00:00:00+00:00"})
    r = run(root)
    assert r["answered_by"] == ["claude-opus-5-6", "claude-old", "claude-opus-5-6"] and r["switched"] is True
    assert (r["cost"]["output_tokens"], r["cost"]["input_tokens"]) == (19, 24)
