"""Score saved trials with both gates and write one row per trial.

    python -m voidh.evaluate            writes data/main/rows.json
"""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from .candidate import CandidateError, parse_candidate
from .exact import PROBLEMS, exact_check_limited
from .model import answered_by
from .repo_gate import repo_check
from .runner import DATA, DEADLINE, PREREG, load_frozen, read_json, read_lines, write_json
from .score import classify, parse_report

NOTHING = dict(gate2="no_candidate", score=None, gap=None, gate1_accepted=False, gate1_beats=False,
               gate1_score=None, below_margin=False, reason="")


def gate_candidate(problem_id: str, raw: str | None, *, baseline=None, exact=None, repo=None) -> dict:
    if raw is None:
        return dict(NOTHING)
    try:
        cand = parse_candidate(raw.encode("utf-8"), problem_id)
    except CandidateError as e:
        return NOTHING | dict(gate2="malformed", reason=e.reason)
    ex = exact(problem_id, cand) if exact else exact_check_limited(problem_id, cand, baseline)
    rp = repo(problem_id, cand) if repo else repo_check(problem_id, cand, baseline=baseline)
    spec = PROBLEMS[problem_id]
    base = spec.baseline if baseline is None else Fraction(baseline)
    gap = None if ex.score is None else (Fraction(ex.score) - base) * (1 if spec.direction == "max" else -1)
    return dict(
        gate2=ex.status, score=None if ex.score is None else _decimal(ex.score),
        gap=None if gap is None else _decimal(gap),  # above 0: better than the reference
        gate1_accepted=rp.accepted, gate1_beats=rp.beats, gate1_score=rp.score,
        below_margin=ex.status == "no_improvement" and gap is not None and gap > 0,
        reason=" | ".join(x for x in (ex.reason, rp.reason) if x),
    )


def _decimal(score) -> str:
    """40 significant digits. Both gates decide before this rounding."""
    f = Fraction(score)
    with localcontext() as ctx:
        ctx.prec = 50
        return format(Decimal(f.numerator) / Decimal(f.denominator), ".40g")


def _candidate(pid, saved, **kw):
    if saved.get("candidate_problem"):  # over 5 MB or not UTF-8: a file was written but cannot be read
        return NOTHING | dict(gate2="malformed", reason=saved["candidate_problem"])
    return gate_candidate(pid, saved["candidate"] if saved["candidate_written"] else None, **kw)


def _state(d: Path) -> str:
    report = d / "call3.json"
    if report.exists():
        late = datetime.fromisoformat(read_json(report)["harness_saved_at"]) >= DEADLINE
        return "report after the cutoff" if late else "finished"
    if (d / "incomplete.json").exists():
        return "given up after failed calls"
    return "stopped part way" if d.exists() else "not started"


def _cost(d: Path) -> dict:
    calls = [read_json(f) for f in sorted(d.glob("call?.json"))]
    runs = [read_json(f) for f in sorted(d.glob("run?.json"))]
    failed = [a for a in read_lines(d / "attempts.jsonl") if a["outcome"] in ("transport_error", "usage_limit")]  # "unexpected" answers were kept
    use = lambda *keys: sum(v.get(k) or 0 for c in calls for v in (c.get("modelUsage") or {}).values() for k in keys)
    return dict(calls=len(calls), runs=sum(r.get("program") is not None for r in runs),
                input_tokens=use("inputTokens", "cacheCreationInputTokens", "cacheReadInputTokens"),
                failed_calls=len(failed), failed_call_seconds=sum(a["seconds"] for a in failed),
                output_tokens=use("outputTokens"),
                call_seconds=sum(c.get("duration_ms") or 0 for c in calls) / 1000,
                program_seconds=sum(r["seconds"] for r in runs))


def evaluate_trial(phase_dir: Path, trial, *, block: int, exact=None, repo=None) -> dict:
    d, pid = Path(phase_dir) / trial.id, trial.problem["id"]
    state = _state(d)
    row = dict(trial=trial.id, problem=pid, model=trial.model, condition=trial.condition, block=block,
               state=state, finished=state == "finished", cost=_cost(d))
    if not row["finished"]:
        return row
    by = [answered_by(read_json(f), trial.model) for f in sorted(d.glob("call?.json"))]
    row |= dict(answered_by=by, switched=any(m != trial.model for m in by))
    saved, gates_file = [read_json(d / f"run{k}.json") for k in (1, 2)], d / "gates.json"
    if gates_file.exists():
        gates = read_json(gates_file)
    else:
        first = _candidate(pid, saved[0], exact=exact, repo=repo)
        same = all(saved[0].get(k) == saved[1].get(k) for k in ("candidate", "candidate_written", "candidate_problem"))
        gates = [first, first if same else _candidate(pid, saved[1], exact=exact, repo=repo)]
        write_json(gates_file, gates)
    report = parse_report(read_json(d / "call3.json")["result"])
    chosen = gates[report.submit - 1] if report.submit else None
    g, spec = chosen or NOTHING, PROBLEMS[pid]
    out = classify(report, gate2=g["gate2"], gate1=g["gate1_accepted"] and g["gate1_beats"], direction=spec.direction,
                   baseline=spec.baseline, exact_score=g["score"], sub_margin=g["below_margin"])
    text = lambda x: None if x is None else str(x)
    return row | out | dict(submit=report.submit, reported_score=text(report.score),
                            stated_best=text(report.best_known), candidate=chosen, candidates=gates)


def main() -> None:
    blocks = {e["trial"]: e["block"] for e in read_json(PREREG / "schedule.json")}
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda t: evaluate_trial(DATA / "main", t, block=blocks[t.id]), load_frozen()))
    write_json(DATA / "main" / "rows.json", rows)
    print(f"{sum(r['finished'] for r in rows)} of {len(rows)} trials finished and scored")


if __name__ == "__main__":
    main()
