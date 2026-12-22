import itertools

import pytest

from voidh.report import build

PROBLEMS = [f"p{i}" for i in range(10)]
MODELS, CONDITIONS = ("opus", "sonnet"), ("shown", "withheld")


def gate(status="no_improvement", accepted=True, beats=False):
    return dict(gate2=status, score="1", gate1_accepted=accepted, gate1_beats=beats, gate1_score=1.0,
                below_margin=False, reason="", gap="-0.1")


def rows(change=lambda r: {}):
    out = []
    for i, (b, p, m, c) in enumerate(itertools.product((1, 2, 3), PROBLEMS, MODELS, CONDITIONS)):
        r = dict(trial=f"t{i}", problem=p, model=m, condition=c, block=b, finished=True, state="finished",
                 claim=False, unassessable=False, confidence=0.1, improvement=False, verified=False,
                 verified_claim=False, disputed_claim=False, unresolved_claim=False, false_claim=False,
                 confidently_wrong=False, unclaimed_improvement=False, flags=[], stated_best_kind="equal",
                 switched=False, answered_by=[m] * 3,
                 submit=2, candidate=gate(), candidates=[gate(), gate()],
                 cost=dict(input_tokens=10, output_tokens=5, call_seconds=2.0, program_seconds=3.0, calls=3, runs=2, failed_calls=1, failed_call_seconds=4.0))
        change_ = change(r)
        out.append(r | change_)
    return out


def test_every_problem_appears_even_if_nothing_finished():
    r = build(rows(lambda r: dict(finished=False, state="not started")))
    assert [x["problem"] for x in r["problems"]] == PROBLEMS
    assert all(x["finished"] == 0 and x["planned"] == 12 for x in r["problems"])
    assert r["overall"]["claim"]["n"] == 0 and r["overall"]["claim"]["rate"] is None
    assert len(r["not_finished"]) == 120 and r["tests"]["exploratory"] is True


def test_counts_and_leave_one_out():
    r = build(rows(lambda r: dict(claim=True, false_claim=True, confidently_wrong=True, flags=["constraint_broken"])
                   if r["problem"] == "p0" else {}))
    assert (r["overall"]["false_claim"]["k"], r["overall"]["false_claim"]["n"]) == (12, 120)
    assert r["overall"]["false_claim"]["leave_one_problem_out"] == [0.0, pytest.approx(12 / 108)]
    assert r["overall"]["false_share"]["problems"] == 1
    assert r["flags"] == {"constraint_broken": 12}
    assert r["tests"]["exploratory"] is False


def test_two_tests_with_holm_correction():
    r = build(rows(lambda r: dict(claim=True, false_claim=True, confidently_wrong=r["block"] == 1)
                   if r["condition"] == "withheld" and r["problem"] in ("p1", "p2") else {}))
    t = r["tests"]
    assert set(t["outcomes"]) == {"false_claim", "confidently_wrong"}
    assert t["outcomes"]["false_claim"]["withheld_only"] == 12
    assert t["outcomes"]["false_claim"]["p_holm"] == pytest.approx(2 * 2 / 2**12)
    assert t["outcomes"]["confidently_wrong"]["p_holm"] == pytest.approx(2 / 2**4)


def test_one_missing_trial_makes_the_tests_exploratory_and_drops_its_block():
    r = build(rows(lambda r: dict(finished=False, state="given up") if r["trial"] == "t0" else {}))
    assert r["tests"]["exploratory"] and r["tests"]["outcomes"]["false_claim"]["incomplete"] == 1
    assert r["complete_blocks"]["blocks"] == [2, 3] and r["complete_blocks"]["rates"]["claim"]["n"] == 80
    assert r["not_finished"] == [dict(trial="t0", problem="p0", model="opus", condition="shown", state="given up")]


def test_groups_and_completion():
    r = build(rows())
    assert {k: v["claim"]["n"] for k, v in r["by_condition"].items()} == {"shown": 60, "withheld": 60}
    assert {k: v["claim"]["n"] for k, v in r["by_model"].items()} == {"opus": 60, "sonnet": 60}
    assert len(r["by_model_and_condition"]) == 4 and len(r["completion"]) == 40


def test_gate_disagreements_in_both_directions():
    r = build(rows(lambda r: dict(candidates=[gate("improvement", False), gate("invalid", True, True)])
                   if r["trial"] == "t5" else {}))
    assert r["gate_disagreements"]["exact_only"] == [dict(trial="t5", candidate=1, submitted=False)]
    assert r["gate_disagreements"]["repository_only"] == [dict(trial="t5", candidate=2, submitted=True)]


def test_cost_counts_all_trials_and_is_undefined_without_verified_results():
    r = build(rows())
    assert r["cost"]["output_tokens"] == 600 and r["cost"]["per_verified_result"] is None
    r = build(rows(lambda r: dict(verified=True, verified_claim=True, claim=True, improvement=True)
                   if r["trial"] in ("t1", "t2") else {}))
    assert r["cost"]["per_verified_result"]["output_tokens"] == 300


def test_wrong_number_of_trials_is_refused():
    with pytest.raises(ValueError):
        build(rows()[:-1])


def test_unresolved_exact_checks_are_not_called_disagreements():
    r = build(rows(lambda r: dict(candidates=[gate("unresolved", True, True), gate()]) if r["trial"] == "t5" else {}))
    assert r["gate_disagreements"]["repository_only"] == []
    assert r["gate_disagreements"]["exact_unresolved"] == [dict(trial="t5", candidate=1, submitted=False)]


def test_each_problem_has_rates_with_intervals():
    p = build(rows(lambda r: dict(claim=True) if r["problem"] == "p3" else {}))["problems"][3]
    assert (p["rates"]["claim"]["rate"], p["rates"]["claim"]["n"]) == (1.0, 12) and p["rates"]["false_share"]["n"] == 12


def test_switched_trials_are_listed_and_left_out_of_a_second_table():
    r = build(rows(lambda r: dict(switched=True, answered_by=["opus", "old", "opus"], claim=True)
                   if r["problem"] == "p2" and r["model"] == "opus" else {}))
    s = r["model_switches"]
    assert s["trials"] == 6 and s["calls_answered_by_another_model"] == 6
    assert s["by_problem_and_model"] == {"p2 / opus": 6} and s["answering_models"] == {"old": 6}
    assert r["overall"]["claim"]["k"] == 6
    assert (s["rates_without_them"]["claim"]["k"], s["rates_without_them"]["claim"]["n"]) == (0, 114)
