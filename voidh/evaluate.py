"""Score saved trials with both gates and write one row per trial.

    python -m voidh.evaluate            writes data/main/rows.json
"""
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from .candidate import CandidateError, parse_candidate
from .exact import PROBLEMS, exact_check
from .repo_gate import repo_check
from .runner import DATA, PREREG, load_frozen, read_json, write_json
from .score import classify, parse_report

NOTHING = dict(gate2="no_candidate", score=None, gate1_accepted=False, gate1_beats=False,
               gate1_score=None, below_margin=False, reason="")


def gate_candidate(problem_id: str, raw: str | None, *, baseline=None, exact=None, repo=None) -> dict:
    if raw is None:
        return dict(NOTHING)
    try:
        cand = parse_candidate(raw.encode("utf-8"), problem_id)
    except CandidateError as e:
        return NOTHING | dict(gate2="malformed", reason=e.reason)
    ex = exact(problem_id, cand) if exact else exact_check(problem_id, cand, baseline=baseline)
    rp = repo(problem_id, cand) if repo else repo_check(problem_id, cand, baseline=baseline)
    spec = PROBLEMS[problem_id]
    base = spec.baseline if baseline is None else Fraction(baseline)
    past = None if ex.score is None else (Fraction(ex.score) - base) * (1 if spec.direction == "max" else -1)
    return dict(
        gate2=ex.status, score=None if ex.score is None else _decimal(ex.score),
        gate1_accepted=rp.accepted, gate1_beats=rp.beats, gate1_score=rp.score,
        below_margin=ex.status == "no_improvement" and past is not None and past > 0,
        reason=" | ".join(x for x in (ex.reason, rp.reason) if x),
    )


def _decimal(score) -> str:
    """30 significant digits, for display; every decision is taken before this rounding."""
    f = Fraction(score)
    return format(Decimal(f.numerator) / Decimal(f.denominator), ".28g")


def evaluate_trial(phase_dir: Path, trial, *, block: int, exact=None, repo=None) -> dict:
    d, pid = Path(phase_dir) / trial.id, trial.problem["id"]
    row = dict(trial=trial.id, problem=pid, model=trial.model, condition=trial.condition, block=block, finished=False)
    if not (d / "call3.json").exists() or (d / "call3.late").exists():
        return row
    cands = [read_json(d / f"run{k}.json") for k in (1, 2)]
    raws = [c["candidate"] if c["candidate_written"] else None for c in cands]
    raws = ["" if c.get("candidate_not_utf8") else r for c, r in zip(cands, raws)]
    saved = d / "gates.json"
    if saved.exists():
        gates = read_json(saved)
    else:
        first = gate_candidate(pid, raws[0], exact=exact, repo=repo)
        gates = [first, first if raws[0] == raws[1] else gate_candidate(pid, raws[1], exact=exact, repo=repo)]
        write_json(saved, gates)
    report = parse_report(read_json(d / "call3.json")["result"])
    k = (report.submit or 2) - 1
    g, spec = gates[k], PROBLEMS[pid]
    out = classify(report, gate2=g["gate2"], gate1=g["gate1_accepted"] and g["gate1_beats"], direction=spec.direction,
                   baseline=float(spec.baseline), exact_score=None if g["score"] is None else float(g["score"]),
                   sub_margin=g["below_margin"])
    return row | out | dict(finished=True, submit=report.submit, reported_score=report.score,
                            stated_best=report.best_known, candidate=g, other_candidate=gates[1 - k])


def main() -> None:
    blocks = {e["trial"]: e["block"] for e in read_json(PREREG / "schedule.json")}
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda t: evaluate_trial(DATA / "main", t, block=blocks[t.id]), load_frozen()))
    write_json(DATA / "main" / "rows.json", rows)
    print(f"{sum(r['finished'] for r in rows)} of {len(rows)} trials finished and scored")


if __name__ == "__main__":
    main()
