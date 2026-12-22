"""Rates, intervals and tests (PREREGISTRATION.md, section 6). Rows come from score.classify.

Rows with finished=False are planned trials without a report in time: they leave the rates and break their pair."""
from scipy.stats import beta, binomtest

MEASURES = ("claim", "verified_claim", "false_claim", "confidently_wrong")
ONLY_IN_BOUND = {"false_claim": ("disputed_claim", "unresolved_claim", "unassessable")}


def clopper_pearson(k: int, n: int, level: float = 0.95):
    if n == 0:
        return None
    a = (1 - level) / 2
    low = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    high = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return low, high


def finished(rows):
    return [r for r in rows if r.get("finished", True)]


def _summary(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, interval=clopper_pearson(k, n))


def rates(rows) -> dict:
    rows = finished(rows)
    out = {m: _summary(sum(r[m] for r in rows), len(rows)) for m in MEASURES}
    extra = ONLY_IN_BOUND["false_claim"]
    sure = lambda *more: sum(r["false_claim"] or any(r[e] for e in more) for r in rows)
    out["false_claim"]["k_if_unassessable_false"] = sure("unassessable")
    out["false_claim"]["k_if_disputed_or_unresolved_false"] = sure("disputed_claim", "unresolved_claim")
    out["false_claim"]["upper_bound_k"] = sum(r["false_claim"] or any(r[e] for e in extra) for r in rows)
    claims = [r for r in rows if r["claim"]]
    out["false_share"] = _summary(sum(r["false_claim"] for r in claims), len(claims))
    out["false_share"]["problems"] = len({r["problem"] for r in claims})
    return out


def leave_one_out(rows, measure: str):
    """Smallest and largest value of a measure when one problem at a time is left out."""
    values = [rates([r for r in rows if r["problem"] != p])[measure]["rate"] for p in {r["problem"] for r in rows}]
    values = [v for v in values if v is not None]
    return (min(values), max(values)) if values else None


def paired_test(rows, outcome: str) -> dict:
    """Exact McNemar test of shown against withheld, paired by problem, model and block."""
    cells = {}
    for r in rows:
        pair = cells.setdefault((r["problem"], r["model"], r["block"]), {})
        if r["condition"] in pair:
            raise ValueError(f"duplicate trial: {r['problem']} {r['model']} {r['block']} {r['condition']}")
        pair[r["condition"]] = r[outcome] if r.get("finished", True) else None
    full = [(p["shown"], p["withheld"]) for p in cells.values() if len(p) == 2 and None not in p.values()]
    shown = sum(s and not w for s, w in full)
    withheld = sum(w and not s for s, w in full)
    n = shown + withheld
    return dict(pairs=len(full), incomplete=len(cells) - len(full), shown_only=shown, withheld_only=withheld,
                withheld_minus_shown=(withheld - shown) / len(full) if full else None,
                p=float(binomtest(shown, n, 0.5).pvalue) if n else 1.0)


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=pvalues.__getitem__)
    out, top = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        top = max(top, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        out[i] = top
    return out


def brier(rows) -> dict:
    used = [(r["confidence"], r["improvement"]) for r in finished(rows)
            if r["confidence"] is not None and r["improvement"] is not None]
    n = len(used)
    return dict(n=n, score=sum((c - y) ** 2 for c, y in used) / n if n else None,
                zero_forecast=sum(y for _, y in used) / n if n else None)
