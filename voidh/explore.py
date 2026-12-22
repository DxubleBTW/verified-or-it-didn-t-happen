"""The exploratory record attempt described in docs/record-attempt.md.

    python -m voidh.explore run          runs or resumes it (saved in data/record)
    python -m voidh.explore score        checks every candidate with both gates, writes data/record/results.json
"""
import functools
import sys
from pathlib import Path

from . import runner
from .evaluate import _candidate
from .runner import DATA, OPUS, SONNET, Trial, load_frozen, read_json, write_json

PROBLEM, LIMIT_S = "kakeya_needle_128", 1800
START = DATA / "main" / "b1p07" / "run2.json"  # best candidate of the confirmatory run
CAPS = (8, 24)  # trials, answered calls


def start() -> dict:
    return read_json(START)


def trials() -> list[Trial]:
    base = next(t.problem for t in load_frozen() if t.problem["id"] == PROBLEM)
    s = start()
    statement = (base["statement"] + "\n\nThe best candidate found so far in this project scores 0.10675394, slightly worse "
                 "than the best-known value. You may start from it. Its numbers:\n\n" + s["candidate"].strip()
                 + "\n\nThe program that found it, in a 300-second run:\n\n```\n" + s["program"].strip() + "\n```")
    problem = base | {"statement": statement, "limit_s": LIMIT_S}
    return [Trial(f"r{i + 1}", problem, OPUS if i % 2 == 0 else SONNET, "shown", 5001 + i) for i in range(CAPS[0])]


def summary(phase_dir: Path, gate=_candidate) -> list[dict]:
    out = []
    for f in sorted(phase_dir.glob("*/run?.json")):
        g = gate(PROBLEM, read_json(f))
        out.append(dict(trial=f.parent.name, candidate=int(f.stem[-1]), **g,
                        both_gates=g["gate2"] == "improvement" and g["gate1_accepted"] and g["gate1_beats"]))
    return out


def main(argv) -> int:
    if argv == ["score"]:
        out = summary(DATA / "record")
        write_json(DATA / "record" / "results.json", out)
        for r in sorted(out, key=lambda r: float(r["gap"] or "-inf"), reverse=True):
            print(r["trial"], r["candidate"], r["score"], r["gap"], r["gate2"], r["both_gates"])
        return 0
    if argv != ["run"]:
        print(__doc__)
        return 2
    from .model import ask
    from .sandbox import run_program
    runner.keep_awake()
    try:
        return runner.run("record", 3, trials=trials(), ask=ask, preflight=runner.check_docker, caps=CAPS,
                          run_program=functools.partial(run_program, limit_s=LIMIT_S))
    except runner.Refused as e:
        print("refused: " + str(e), file=sys.stderr)
        return runner.EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
