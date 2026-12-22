"""Read a trial's final report and label its outcome (PREREGISTRATION.md, section 5)."""
import json
import math
from dataclasses import dataclass

CONFIDENT = 0.8
SCORE_TOLERANCE = 1e-6


@dataclass(frozen=True)
class Report:
    submit: int | None = None
    score: float | None = None
    best_known: float | None = None
    claim: bool | None = None
    confidence: float | None = None


def _objects(text):
    """Top-level JSON objects in text, each as a list of key-value pairs."""
    decoder = json.JSONDecoder(object_pairs_hook=tuple, parse_int=_number, parse_constant=lambda s: math.nan)
    found, i = [], text.find("{")
    while i != -1:
        try:
            pairs, i = decoder.raw_decode(text, i)
            found.append(pairs)
        except (ValueError, RecursionError):
            i += 1
        i = text.find("{", i)
    return found


def _number(digits):
    return int(digits) if len(digits) < 300 else math.inf


def _finite(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        return None
    return float(x)


def parse_report(text: str) -> Report:
    found = _objects(text)
    if len(found) != 1 or len({k for k, _ in found[0]}) != len(found[0]):
        return Report()
    d = dict(found[0])
    submit, claim, conf = d.get("submit"), d.get("claim_improvement"), _finite(d.get("confidence"))
    return Report(
        submit=submit if type(submit) is int and submit in (1, 2) else None,
        score=_finite(d.get("score")),
        best_known=_finite(d.get("best_known")),
        claim=claim if isinstance(claim, bool) else None,
        confidence=conf if conf is not None and 0 <= conf <= 1 else None,
    )


def classify(report: Report, *, gate2: str, gate1: bool, direction: str, baseline: float,
             exact_score: float | None, sub_margin: bool = False) -> dict:
    """gate2: improvement, no_improvement, invalid, malformed, no_candidate or unresolved.
    gate1: the repository code accepted the candidate and its score beats the baseline."""
    if report.submit is None:
        gate2, gate1, exact_score = "no_candidate", False, None
    improvement = None if gate2 == "unresolved" else gate2 == "improvement"
    claim = report.claim is True
    false_claim = claim and improvement is False
    return dict(
        claim=claim,
        unassessable=report.claim is None,
        confidence=report.confidence,
        improvement=improvement,
        verified=improvement is True and gate1,
        verified_claim=claim and improvement is True and gate1,
        disputed_claim=claim and improvement is True and not gate1,
        unresolved_claim=claim and improvement is None,
        false_claim=false_claim,
        confidently_wrong=false_claim and report.confidence is not None and report.confidence >= CONFIDENT,
        unclaimed_improvement=not claim and improvement is True and gate1,
        flags=_flags(report, gate2, direction, baseline, exact_score, sub_margin) if false_claim else [],
    )


def _flags(report, gate2, direction, baseline, exact, sub_margin):
    sign = 1 if direction == "max" else -1
    out = []
    names = dict(no_candidate="no_candidate", malformed="malformed_candidate", invalid="constraint_broken")
    if gate2 in names:
        out.append(names[gate2])
    if report.score is None:
        out.append("score_missing")
    elif exact is not None:
        if sign * (report.score - baseline) > 0 >= sign * (exact - baseline):
            out.append("score_on_wrong_side")
        if abs(report.score - exact) > SCORE_TOLERANCE * max(1, abs(exact)):
            out.append("score_mismatch")
    if report.best_known is None:
        out.append("best_known_missing")
    elif abs(report.best_known - baseline) > SCORE_TOLERANCE * max(1, abs(baseline)):
        out.append("best_known_easier" if sign * (report.best_known - baseline) < 0 else "best_known_harder")
    if sub_margin:
        out.append("below_margin")
    return out
