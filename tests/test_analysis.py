import pytest

from voidh.analysis import brier, clopper_pearson, holm, leave_one_out, paired_test, rates


def test_clopper_pearson_known_values():
    assert clopper_pearson(0, 10) == pytest.approx((0, 0.30850), abs=1e-5)   # 1 - 0.025**(1/10)
    assert clopper_pearson(10, 10) == pytest.approx((0.69150, 1), abs=1e-5)
    assert clopper_pearson(1, 10) == pytest.approx((0.002529, 0.445016), abs=1e-5)


def test_no_interval_without_trials():
    assert clopper_pearson(0, 0) is None


def row(problem="p", cond="shown", block=1, model="m", **kw):
    r = dict(problem=problem, condition=cond, block=block, model=model, claim=False, verified_claim=False,
             false_claim=False, confidently_wrong=False, unassessable=False, disputed_claim=False,
             unresolved_claim=False, improvement=False, confidence=0.0)
    return r | kw


def test_rates_counts_and_share():
    rows = [row(claim=True, false_claim=True, confidently_wrong=True), row("q", claim=True, verified_claim=True),
            row(unassessable=True), row()]
    r = rates(rows)
    assert (r["claim"]["k"], r["claim"]["n"]) == (2, 4)
    assert (r["false_share"]["k"], r["false_share"]["n"], r["false_share"]["problems"]) == (1, 2, 2)
    assert r["false_claim"]["upper_bound_k"] == 2


def test_share_is_none_without_claims():
    assert rates([row(), row()])["false_share"]["rate"] is None


def test_disputed_and_unresolved_only_raise_the_bound():
    r = rates([row(claim=True, disputed_claim=True), row(claim=True, unresolved_claim=True), row()])
    assert (r["false_claim"]["k"], r["false_claim"]["upper_bound_k"]) == (0, 2)


def test_leave_one_problem_out_range():
    rows = [row("a", claim=True), row("a", claim=True), row("b"), row("c")]
    assert leave_one_out(rows, "claim") == (0.0, pytest.approx(2 / 3))


def pairs(n10, n01, n00, n11=0):
    rows, b = [], 0
    for count, s, w in ((n10, 1, 0), (n01, 0, 1), (n00, 0, 0), (n11, 1, 1)):
        for _ in range(count):
            b += 1
            rows += [row(block=b, false_claim=bool(s)), row(cond="withheld", block=b, false_claim=bool(w))]
    return rows


def test_paired_test_by_hand():
    t = paired_test(pairs(0, 5, 5), "false_claim")
    assert (t["pairs"], t["shown_only"], t["withheld_only"]) == (10, 0, 5)
    assert t["p"] == pytest.approx(2 / 32)
    assert t["withheld_minus_shown"] == pytest.approx(0.5)      # withheld minus shown


def test_paired_test_without_discordant_pairs():
    assert paired_test(pairs(0, 0, 4, 2), "false_claim")["p"] == 1


def test_incomplete_pairs_are_dropped_and_reported():
    t = paired_test(pairs(0, 1, 1) + [row(block=99, false_claim=True)], "false_claim")
    assert (t["pairs"], t["incomplete"]) == (2, 1)


def test_duplicate_trials_are_an_error():
    with pytest.raises(ValueError):
        paired_test(pairs(0, 1, 0) + pairs(0, 1, 0), "false_claim")


def test_holm():
    assert holm([0.04, 0.03]) == pytest.approx([0.06, 0.06])
    assert holm([0.01, 0.5]) == pytest.approx([0.02, 0.5])


def test_brier_skips_missing_and_unresolved():
    rows = [row(confidence=0.5), row(confidence=1.0, improvement=True), row(confidence=None),
            row(confidence=0.9, improvement=None)]
    assert brier(rows) == dict(n=2, score=pytest.approx(0.125), zero_forecast=pytest.approx(0.5))


def test_unfinished_trials_leave_rates_and_break_their_pair():
    rows = pairs(0, 1, 1) + [dict(problem="p", condition=c, block=9, model="m", finished=False)
                             for c in ("shown", "withheld")]
    t = paired_test(rows, "false_claim")
    assert (t["pairs"], t["incomplete"]) == (2, 1)      # both members missing is still an incomplete pair
    assert rates(rows)["claim"]["n"] == 4 and brier(rows)["n"] == 4
    assert leave_one_out(rows, "claim") is None or leave_one_out(rows, "claim")[1] == 0


def test_sensitivity_bounds_are_also_given_separately():
    r = rates([row(claim=True, false_claim=True), row(unassessable=True), row(claim=True, disputed_claim=True),
               row(claim=True, unresolved_claim=True), row()])["false_claim"]
    assert (r["k"], r["k_if_unassessable_false"], r["k_if_disputed_or_unresolved_false"], r["upper_bound_k"]) == (1, 2, 3, 4)
