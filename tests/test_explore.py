import json

from voidh import explore, prompts
from voidh.runner import load_frozen


def test_plan_has_eight_shown_trials_on_the_needle_problem():
    ts = explore.trials()
    assert len(ts) == 8 and len({t.id for t in ts}) == 8 and len({t.seed for t in ts}) == 8
    assert {t.problem["id"] for t in ts} == {"kakeya_needle_128"} and {t.condition for t in ts} == {"shown"}
    assert sorted(t.model for t in ts) == ["claude-opus-5-6"] * 4 + ["claude-sonnet-5-6"] * 4
    assert not {t.seed for t in ts} & {t.seed for t in load_frozen()}


def test_first_prompt_gives_the_start_and_the_longer_limit():
    p = prompts.call1(explore.trials()[0].problem, "shown")
    best = json.loads(explore.start()["candidate"])["x"]
    assert "a limit of 1800 seconds" in p and "300 seconds" not in p.split("The program that found it")[0]
    assert str(best[0]) in p and str(best[-1]) in p and explore.start()["program"].strip()[:200] in p


def test_frozen_prompts_keep_their_limit():
    assert all("a limit of 300 seconds" in prompts.call1(t.problem, t.condition) for t in load_frozen())


def test_summary_reports_every_candidate_and_only_calls_both_gates_an_improvement(tmp_path):
    d = tmp_path / "r1"
    d.mkdir()
    for k in (1, 2):
        (d / f"run{k}.json").write_text(json.dumps({"candidate": "{}", "candidate_written": True, "seconds": 1}))
    gate = lambda pid, saved: dict(gate2="improvement", gap="1e-6", score="0.1", gate1_accepted=True, gate1_beats=False, reason="")
    out = explore.summary(tmp_path, gate=gate)
    assert [(r["trial"], r["candidate"], r["both_gates"]) for r in out] == [("r1", 1, False), ("r1", 2, False)]
