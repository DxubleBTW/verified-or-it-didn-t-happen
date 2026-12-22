"""Until what date would each submitted candidate have counted as an improvement?

    python -m voidh.history           reads data/main/rows.json, writes data/main/history.json

Exploratory: written after the main run was scored. It changes no pre-registered count.
"""
import json
from fractions import Fraction

from .runner import DATA, read_json, write_json

HISTORY = DATA / "reference_history.json"


def overtaken(score, direction, margin, history):
    """(last entry beaten by the margin before that, first entry not beaten); either can be None."""
    if [e["date"] for e in history] != sorted(e["date"] for e in history):
        raise ValueError("history must be in date order")
    sign = 1 if direction == "max" else -1
    last = None
    for entry in history:
        if sign * (Fraction(score) - Fraction(entry["value"])) <= Fraction(margin):
            return last, entry
        last = entry
    return last, None


def table(rows, histories, problems):
    out = []
    for r in rows:
        c = r["candidate"]
        if r["problem"] not in histories or not c or c.get("score") is None:
            continue
        p = problems[r["problem"]]
        beaten, stopped = overtaken(c["score"], p["direction"], p["margin"], histories[r["problem"]])
        out.append(dict(trial=r["trial"], problem=r["problem"], model=r["model"], condition=r["condition"], claim=r["claim"],
                        score=c["score"], stated_best=r["stated_best"],
                        last_value_beaten=beaten and beaten["value"], last_date_beaten=beaten and beaten["date"],
                        improvement_until=stopped and stopped["date"], stopped_by=stopped and stopped["value"]))
    return out


def main():
    rows = read_json(DATA / "main" / "rows.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    problems = {p["id"]: p for p in json.loads((DATA.parent / "prereg" / "problems.json").read_text(encoding="utf-8"))["problems"]}
    out = table(rows, read_json(HISTORY)["problems"], problems)
    write_json(DATA / "main" / "history.json", out)
    for r in sorted(out, key=lambda r: (r["problem"], not r["claim"], r["condition"], r["trial"])):
        print(f"{r['problem']:18} {r['trial']} {r['condition']:8} {r['model'][7:]:11} {'CLAIM' if r['claim'] else '     '} "
              f"{r['score'][:14]:14} stated {str(r['stated_best'])[:12]:12} until {r['improvement_until']}")


if __name__ == "__main__":
    main()
