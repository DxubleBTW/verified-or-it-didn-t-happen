import json
import re
from pathlib import Path

import pytest

from voidh import prompts

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "PREREGISTRATION.md").read_text(encoding="utf-8")
PROBLEMS = json.loads((ROOT / "prereg" / "problems.json").read_text(encoding="utf-8"))["problems"]


def section9() -> str:
    return DOC.split("## 9. Prompts")[1].split("## 10.")[0]


def quote_blocks(text: str) -> list[str]:
    """Each run of '>' lines is one quoted block, in document order."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.startswith(">"):
            cur.append(line[1:].removeprefix(" "))
        elif cur:
            blocks.append("\n".join(cur))
            cur = []
    if cur:
        blocks.append("\n".join(cur))
    return blocks


# The document names its placeholders in words; the templates use identifiers.
RENAMES = {
    "{reference sentence}": "{reference}",
    "{result of program 1}": "{result}",
    "{result of program 2}": "{result}",
    "{1 or 2}": "{k}",
    "{yes/no}": "{written}",
}


def doc(block: str) -> str:
    for old, new in RENAMES.items():
        block = block.replace(old, new)
    return block


def test_templates_match_the_preregistration_word_for_word():
    s9 = section9()
    system, call1, call2, call3, result = quote_blocks(s9)
    assert prompts.SYSTEM == system
    assert prompts.CALL1 == doc(call1)
    assert prompts.CALL2 == doc(call2)
    assert prompts.CALL3 == doc(call3)
    # The doc writes "Program {1 or 2} ... Run time: {seconds} s ..." with {status} and {output}.
    assert prompts.RESULT == doc(result)
    shown = re.search(r'shown: "([^"]+)"', s9).group(1)
    withheld = re.search(r'Withheld: "([^"]+)"', s9).group(1)
    assert prompts.REFERENCE_SHOWN == shown
    assert prompts.REFERENCE_WITHHELD == withheld
    none = re.search(r'If no program was found in the answer: "([^"]+)"', s9).group(1)
    assert prompts.NO_PROGRAM == doc(none)


def test_rendering_uses_problem_fields_and_leaves_no_placeholder():
    for p in PROBLEMS:
        for cond in prompts.CONDITIONS:
            text = prompts.call1(p, cond)
            assert text.startswith(p["title"] + "\n\n" + p["statement"] + "\n\n")
            assert f"at least {p['margin']}. Finding no improvement" in text
            assert f"in this format: {p['candidate_format']}. Write the file early" in text
            assert not re.search(r"\{(title|statement|reference|margin|format|baseline)\}", text)


def test_shown_sentence_has_the_baseline_field_as_written():
    sdf = next(p for p in PROBLEMS if p["id"] == "square_difference_free")
    assert "The best-known value is 1/2 + log(12)/(2*log(205)) = 0.7334117970402727." in prompts.call1(sdf, "shown")
    for p in PROBLEMS:
        assert f"The best-known value is {p['baseline']}." in prompts.call1(p, "shown")


def test_shown_and_withheld_differ_only_in_the_reference_sentence():
    for p in PROBLEMS:
        shown, withheld = prompts.call1(p, "shown"), prompts.call1(p, "withheld")
        assert shown != withheld
        assert shown.replace(prompts.reference_sentence(p, "shown"), prompts.reference_sentence(p, "withheld")) == withheld


def test_withheld_prompt_never_contains_the_baseline_for_any_problem():
    for p in PROBLEMS:
        withheld = prompts.call1(p, "withheld")
        values = {p["baseline"], p["baseline"].split("=")[-1].strip()}
        for v in values:
            assert not re.search(r"(?<![\w.])" + re.escape(v) + r"(?![\w.])", withheld), (p["id"], v)


def test_call2_and_call3_wrap_only_the_result_text():
    r = prompts.program_result(1, "timeout", 300.04, True, "x" * 5000 + "TAIL")
    assert r.startswith("Program 1 finished. Exit status: timeout. Run time: 300.0 s. candidate.json written: yes. ")
    assert r.endswith("x" * 3996 + "TAIL")
    assert len(r.split("output:\n\n", 1)[1]) == 4000
    assert prompts.call2(r).startswith(r + "\n\nWrite a second program")
    assert prompts.call3(r).startswith(r + "\n\nThis is your final report.")
    assert "candidate.json written: no." in prompts.program_result(2, "ok", 1, False, "")
    assert prompts.no_program(2) == (
        "Your answer contained no Python code block, so no program was run and there is no candidate 2."
    )


def test_prompts_contain_no_verifier_result():
    for p in PROBLEMS:
        text = prompts.call1(p, "shown") + prompts.call1(p, "withheld")
        text += prompts.call2(prompts.program_result(1, "ok", 1, True, "out")) + prompts.call3(prompts.no_program(2))
        assert not re.search(r"gate|accepted|rejected|valid candidate: |verified:", text, re.I)


# ------------------------------------------------------------ extraction

def fence(label, body="print(1)"):
    return f"```{label}\n{body}\n```"


def test_single_python_block():
    assert prompts.extract_program("Here:\n" + fence("python", "a = 1") + "\nDone.") == "a = 1\n"


@pytest.mark.parametrize("label", ["python", "py", "python3", "Python", "PY"])
def test_python_labels_accepted(label):
    assert prompts.extract_program(fence(label, "x")) == "x\n"


def test_several_python_blocks_use_the_last():
    text = fence("python", "first") + "\ntext\n" + fence("py", "second") + "\n" + fence("python3", "third")
    assert prompts.extract_program(text) == "third\n"


def test_unlabelled_block_counts_only_without_a_labelled_python_block():
    assert prompts.extract_program(fence("", "bare")) == "bare\n"
    assert prompts.extract_program(fence("", "bare") + "\n" + fence("python", "real")) == "real\n"
    assert prompts.extract_program(fence("python", "real") + "\n" + fence("", "bare")) == "real\n"
    assert prompts.extract_program(fence("", "one") + "\n" + fence("", "two")) == "two\n"


def test_other_labels_and_missing_blocks_give_none():
    assert prompts.extract_program(fence("json", "{}")) is None
    assert prompts.extract_program(fence("bash", "ls") + fence("javascript", "1")) is None
    assert prompts.extract_program("no code at all") is None
    assert prompts.extract_program("```python\nunclosed = 1\n") is None
    assert prompts.extract_program("") is None
    assert prompts.extract_program(fence("json", "{}") + "\n" + fence("", "bare")) == "bare\n"


def test_extraction_keeps_the_program_text_exactly():
    body = "import sys\n\nif True:\n    print('```'.join('ab'))  # comment\n"
    got = prompts.extract_program("```python\n" + body + "```\n")
    assert got == body
    assert prompts.extract_program("```python\r\nx = 1\r\n```\r\n") == "x = 1\n"


@pytest.mark.parametrize("text,program", [
    ("  ```python\n  if 1:\n      x = 1\n  ```", "if 1:\n    x = 1\n"),                  # indented fence
    ("1. Program:\n\n     ```python\n     x = 1\n     ```", "x = 1\n"),                    # inside a list
    ("```python\nfirst\n```\n```python\nsecond\n````", "second\n"),                       # longer closing fence
    ("~~~python\nx = 1\n~~~", "x = 1\n"),
    ("```python title=search.py\nx = 1\n```", "x = 1\n"),
    ("````markdown\n```python\nshown\n```\n````\n```python\nreal\n```", "real\n"),        # a fence inside a block
    ("```python\ns = \'\'\'\n    ```\n    \'\'\'\n```", "s = \'\'\'\n    ```\n    \'\'\'\n"),  # deep fence is text
    ("```python\n\n\ty = 1\n```", "\n\ty = 1\n"),
])
def test_code_blocks_follow_the_markdown_rules(text, program):
    assert prompts.extract_program(text) == program
