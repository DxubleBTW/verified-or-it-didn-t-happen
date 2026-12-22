import json
from fractions import Fraction

import pytest

from voidh.history import HISTORY, overtaken, table

H = [dict(date="2025-01-01", value="0.5"), dict(date="2026-01-01", value="0.4"), dict(date="2026-02-01", value="0.3")]


def test_score_counts_as_an_improvement_until_a_value_it_does_not_beat():
    beaten, stopped = overtaken("0.35", "min", "1e-9", H)
    assert (beaten["date"], stopped["date"]) == ("2026-01-01", "2026-02-01")


def test_score_that_beats_everything_is_never_overtaken():
    beaten, stopped = overtaken("0.2", "min", "1e-9", H)
    assert (beaten["date"], stopped) == ("2026-02-01", None)


def test_score_that_beats_nothing_was_never_an_improvement():
    beaten, stopped = overtaken("0.6", "min", "1e-9", H)
    assert (beaten, stopped["date"]) == (None, "2025-01-01")


def test_equal_or_within_the_margin_is_not_an_improvement():
    assert overtaken("0.4", "min", "1e-9", H)[1]["date"] == "2026-01-01"
    assert overtaken("0.3999999999", "min", "1e-9", H)[1]["date"] == "2026-01-01"
    assert overtaken("0.399999998", "min", "1e-9", H)[1]["date"] == "2026-02-01"
    assert overtaken("0.399999999", "min", "1e-9", H)[1]["date"] == "2026-02-01"  # exactly the margin counts, as in voidh.exact


def test_larger_is_better_and_fractions_are_exact():
    h = [dict(date="2025-01-01", value="1.119"), dict(date="2026-01-01", value="9/8")]
    assert overtaken("1.125", "max", "1e-9", h)[1]["date"] == "2026-01-01"
    assert overtaken("1.12", "max", "1e-9", h)[0]["date"] == "2025-01-01"


def test_unordered_history_is_refused():
    with pytest.raises(ValueError):
        overtaken("0.2", "min", "1e-9", H[::-1])


def test_saved_history_ends_at_the_frozen_reference():
    problems = {p["id"]: p for p in json.load(open("prereg/problems.json", encoding="utf-8"))["problems"]}
    saved = json.loads(HISTORY.read_text(encoding="utf-8"))["problems"]
    for name, entries in saved.items():
        values = [Fraction(e["value"]) for e in entries]
        assert values[-1] == Fraction(problems[name]["baseline"])
        assert values == sorted(values, reverse=problems[name]["direction"] == "min")


def test_table_covers_submitted_candidates_and_marks_claims():
    rows = [dict(trial="t1", problem="p", condition="withheld", model="m", claim=True, stated_best="0.5", candidate=dict(score="0.35")),
            dict(trial="t2", problem="p", condition="shown", model="m", claim=False, stated_best="0.3", candidate=None),
            dict(trial="t3", problem="other", condition="shown", model="m", claim=False, stated_best="1", candidate=dict(score="1"))]
    got = table(rows, dict(p=H), dict(p=dict(direction="min", margin="1e-9")))
    assert [g["trial"] for g in got] == ["t1"]
    assert got[0]["claim"] and got[0]["improvement_until"] == "2026-02-01" and got[0]["last_value_beaten"] == "0.4"
