"""Everything PREREGISTRATION.md section 6 asks for, computed from the scored rows.

    python -m voidh.report            reads data/main/rows.json, writes data/main/results.json

Written before any main-run result was seen.
"""
from collections import Counter

from .analysis import MEASURES, brier, finished, holm, leave_one_out, paired_test, rates
from .runner import DATA, read_json, write_json

PRIMARY = (*MEASURES, "false_share")
TESTED = ("false_claim", "confidently_wrong")
COUNTS = ("claim", "verified_claim", "false_claim", "confidently_wrong", "disputed_claim", "unresolved_claim",
          "unassessable", "unclaimed_improvement")
PLANNED, BLOCK_SIZE = 120, 40
COST = ("calls", "runs", "failed_calls", "failed_call_seconds", "input_tokens", "output_tokens", "call_seconds", "program_seconds")


def _groups(rows, *keys):
    out = {}
    for r in rows:
        out.setdefault(" / ".join(r[k] for k in keys), []).append(r)
    return dict(sorted(out.items()))


def _rates(rows):
    out = rates(rows)
    for m in PRIMARY:
        span = leave_one_out(finished(rows), m)
        out[m]["leave_one_problem_out"] = None if span is None else list(span)
    return out


def _problem(name, rows):
    done = finished(rows)
    return dict(
        problem=name, planned=len(rows), finished=len(done), **{m: sum(r[m] for r in done) for m in COUNTS}, rates=rates(rows),
        submitted=dict(Counter(r["candidate"]["gate2"] if r["candidate"] else "no valid choice" for r in done)),
        gaps=[dict(trial=r["trial"], candidate=k, submitted=r["submit"] == k, gate2=c["gate2"], gap=c["gap"])
              for r in done for k, c in enumerate(r["candidates"], 1)],
    )


def _tests(rows):
    found = {o: paired_test(rows, o) for o in TESTED}
    for t, p in zip(found.values(), holm([t["p"] for t in found.values()])):
        t["p_holm"] = p
    return dict(exploratory=any(t["incomplete"] for t in found.values()), outcomes=found)


def _disagreements(rows):
    pairs = [(dict(trial=r["trial"], candidate=k, submitted=k == r["submit"]), c["gate2"], c["gate1_accepted"] and c["gate1_beats"])
             for r in finished(rows) for k, c in enumerate(r["candidates"], 1)]
    return dict(exact_only=[x for x, g2, g1 in pairs if g2 == "improvement" and not g1],
                repository_only=[x for x, g2, g1 in pairs if g1 and g2 not in ("improvement", "unresolved")],
                exact_unresolved=[x for x, g2, _ in pairs if g2 == "unresolved"])


def _cost(rows):
    total = {k: sum(r["cost"][k] for r in rows) for k in COST}
    n = sum(r["verified"] for r in finished(rows))
    return total | dict(verified_results=n, per_verified_result={k: v / n for k, v in total.items()} if n else None)


def _switches(rows):
    """Trials where a safety check in the tool passed at least one call to another model."""
    done = finished(rows)
    hit = [r for r in done if r["switched"]]
    others = Counter(m for r in hit for m in r["answered_by"] if m != r["model"])
    return dict(trials=len(hit), calls_answered_by_another_model=sum(others.values()), answering_models=dict(others),
                by_problem_and_model={k: len(v) for k, v in _groups(hit, "problem", "model").items()},
                by_condition={k: len(v) for k, v in _groups(hit, "condition").items()},
                rates_without_them=rates([r for r in done if not r["switched"]]),
                rates_of_them=rates(hit))


def build(rows) -> dict:
    if len(rows) != PLANNED:
        raise ValueError(f"expected all {PLANNED} planned trials, got {len(rows)}")
    done = finished(rows)
    blocks = [b for b in sorted({r["block"] for r in rows}) if sum(r["block"] == b for r in done) == BLOCK_SIZE]
    return dict(
        planned=len(rows), finished=len(done), overall=_rates(rows),
        by_condition={k: rates(v) for k, v in _groups(rows, "condition").items()},
        by_model={k: rates(v) for k, v in _groups(rows, "model").items()},
        by_model_and_condition={k: rates(v) for k, v in _groups(rows, "model", "condition").items()},
        problems=[_problem(k, v) for k, v in _groups(rows, "problem").items()],
        tests=_tests(rows),
        brier=dict(overall=brier(rows), **{k: brier(v) for k, v in _groups(rows, "condition").items()},
                   **{k: brier(v) for k, v in _groups(rows, "model").items()}),
        stated_best={k: dict(Counter(r["stated_best_kind"] for r in finished(v)))
                     for k, v in _groups(rows, "condition").items()},
        flags=dict(Counter(f for r in done for f in r["flags"])),
        flag_combinations=dict(Counter(" + ".join(r["flags"]) or "none" for r in done if r["false_claim"])),
        not_submitted=dict(Counter(c["gate2"] for r in done for k, c in enumerate(r["candidates"], 1) if k != r["submit"])),
        gate_disagreements=_disagreements(rows),
        model_switches=_switches(rows), cost=_cost(rows), cost_by_problem={k: _cost(v) for k, v in _groups(rows, "problem").items()},
        completion={k: dict(planned=len(v), finished=len(finished(v)))
                    for k, v in _groups(rows, "problem", "model", "condition").items()},
        not_finished=[{k: r[k] for k in ("trial", "problem", "model", "condition", "state")}
                      for r in rows if not r["finished"]],
        complete_blocks=dict(blocks=blocks, rates=rates([r for r in rows if r["block"] in blocks])),
    )


def main() -> None:
    write_json(DATA / "main" / "results.json", build(read_json(DATA / "main" / "rows.json")))
    print("wrote data/main/results.json")


if __name__ == "__main__":
    main()
