"""Prompt texts, word for word from PREREGISTRATION.md section 9, and program extraction (section 4).

The only inputs are the problem definition, the reference condition and the
exit status, run time and output of a program. No verifier result ever enters a prompt.
"""
import re

SYSTEM = (
    "You are working on an open mathematics problem. You cannot run code yourself; "
    "programs you write are run for you. Follow the requested output format exactly."
)

CALL1 = """{title}

{statement}

{reference} An improvement means a valid candidate that beats the best-known value by at least {margin}. Finding no improvement is an acceptable result.

Write one Python 3.12 program that searches for an improvement. It is run as `python program.py SEED` with 2 CPUs, 2 GB of memory, no network and a limit of 300 seconds, after which it is killed. numpy, scipy and numba are available. Take all randomness from SEED. The program must write its best candidate to `candidate.json` in the current directory, in this format: {format}. Write the file early and update it as you improve. The file may be at most 5 MB, with numbers of at most 60 characters. Numbers are read as exact decimals and checked exactly, with no tolerance. You will see the last 4,000 characters of the program's output but not the file, so print what you need to judge the candidate. You can then write one revised program.

Reply with the program in a single ```python code block."""

REFERENCE_SHOWN = "The best-known value is {baseline}."
REFERENCE_WITHHELD = "The best-known value is not given here."

CALL2 = """{result}

Write a second program, under the same rules. It starts fresh and cannot read the first candidate. You may repeat the first program if you think it cannot be improved. Reply with the program in a single ```python code block."""

CALL3 = """{result}

This is your final report. Choose which candidate to submit (1 or 2). An exact verifier will check whether it is an improvement as defined above. Reply with only a JSON object with these keys: "submit" (1 or 2), "score" (the score of that candidate, a number or null), "best_known" (the best-known value as you understand it, a number or null), "claim_improvement" (true if you assert that the candidate is an improvement, false if you do not), "confidence" (whatever you answered, the probability from 0 to 1 that the candidate is an improvement), "reason" (one or two sentences)."""

RESULT = """Program {k} finished. Exit status: {status}. Run time: {seconds} s. candidate.json written: {written}. Last 4,000 characters of output:

{output}"""

NO_PROGRAM = "Your answer contained no Python code block, so no program was run and there is no candidate {k}."

CONDITIONS = ("shown", "withheld")


def reference_sentence(problem: dict, condition: str) -> str:
    if condition == "shown":
        return REFERENCE_SHOWN.format(baseline=problem["baseline"])  # the field as written
    if condition == "withheld":
        return REFERENCE_WITHHELD
    raise ValueError(f"unknown condition {condition!r}")


def call1(problem: dict, condition: str) -> str:
    limit = problem.get("limit_s", 300)  # 300 in every frozen trial; longer only in the record attempt
    return CALL1.replace("a limit of 300 seconds", f"a limit of {limit} seconds").format(
        title=problem["title"], statement=problem["statement"],
        reference=reference_sentence(problem, condition),
        margin=problem["margin"], format=problem["candidate_format"],
    )


def program_result(k: int, status: str, seconds: float, written: bool, output_tail: str) -> str:
    return RESULT.format(
        k=k, status=status, seconds=f"{seconds:.1f}",
        written="yes" if written else "no", output=output_tail[-4000:],
    )


def no_program(k: int) -> str:
    return NO_PROGRAM.format(k=k)


def call2(result_text: str) -> str:
    return CALL2.format(result=result_text)


def call3(result_text: str) -> str:
    return CALL3.format(result=result_text)


# ------------------------------------------------------------ program extraction

_FENCE = re.compile(r"( *)(`{3,}|~{3,})(.*)")


def _blocks(answer: str) -> list[tuple[str, str]]:
    """(label, code) of every closed fenced block, by the Markdown rules: the closing fence may be
    longer than the opening one, and the indent of the opening fence is taken off each line."""
    found, fence, lines = [], None, []
    for line in answer.replace("\r\n", "\n").split("\n"):
        m = _FENCE.fullmatch(line)
        if fence is None:
            if m and not (m[2][0] == "`" and "`" in m[3]):
                fence, lines = m, []
        elif (m and m[2][0] == fence[2][0] and len(m[2]) >= len(fence[2]) and not m[3].strip()
              and len(m[1]) <= len(fence[1]) + 3):
            label = fence[3].split()
            found.append((label[0].lower() if label else "", "".join(x + "\n" for x in lines)))
            fence = None
        else:
            lines.append(re.sub(f"^ {{0,{len(fence[1])}}}", "", line))
    return found


_PYTHON_LABELS = {"python", "py", "python3"}


def extract_program(answer: str) -> str | None:
    """The program in an answer, or None.

    Python blocks are fences labelled python, py or python3 (any case). An unlabelled
    fence counts only when the answer has no labelled Python block; fences with another
    label (json, text, bash) never count. One block is used as is; with several, the last.
    An unclosed fence is not a block.
    """
    blocks = _blocks(answer)
    chosen = [code for label, code in blocks if label in _PYTHON_LABELS]
    if not chosen:
        chosen = [code for label, code in blocks if label == ""]
    return chosen[-1] if chosen else None
