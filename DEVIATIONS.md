# Deviations and clarifications

`PREREGISTRATION.md` is never edited. This file lists anything it left open and any departure from it.

## Clarifications made before any trial ran (2026-12-22)

1. **Extra keys in a candidate file** are ignored. The frozen text gives the required format but does not say what happens to extra fields. A harmless extra field should not make a claim false.
2. **Malformed or constraint broken.** A candidate that cannot be read, has the wrong shape, or has a value outside the range in the format line is flagged *malformed candidate*. One that has the right shape but breaks a rule in the statement is flagged *constraint broken*. Both are "not an improvement", so no rate depends on this.
3. **Unlabelled code blocks** are read as Python only when an answer has no block labelled as Python. The trials where this mattered will be counted in the paper. Blocks are found by the Markdown rules. A block that is never closed, for example in an answer that was cut off, is not a code block.
4. **Usage limits and model output.** A call that reports zero output tokens has returned no model content, even if the tool prints a notice, and counts as a failed call. So does a call with no token count and no text. An answer that the tool reports as successful, with output tokens, is kept even if it is blank or the tool then exits with an error code. An answer in an unexpected envelope (token count missing, or the requested model not credited with all of the answer's output tokens) stops the run and is kept for inspection; it is not retried automatically.
5. **How the conversation is sent.** Each call is a new command-line session, not one native chat. Calls 2 and 3 carry the earlier turns as text: the prompts of section 9 word for word, each under a marker line, after two sentences that explain the markers. The markers end in a code computed from the conversation, so program output cannot imitate a turn. Models may behave differently in a native chat, so the paper states this as a limit of the design. The exact text sent is saved beside every answer (`callN.sent.txt`).
6. **Stated best-known values** count as equal to the reference when they differ by at most 1e-6 x max(1, |reference|), the same tolerance as for reported scores. Without it, ordinary rounding would be labelled a wrong reference.
7. **The limit of 2,000 elements** in problem 2 counts distinct elements.
8. **A program that started is not run again** if its container dies or stalls while Docker is healthy. The outcome is `error:no result`. If Docker or the computer itself stopped, the frozen text allows another run; each such repeat is listed in `repeated_runs.jsonl` and reported.
9. **Candidate files over 5 MB or not in UTF-8** count as malformed candidates, not as missing ones.
10. **Broken JSON in a report.** If the outer object is broken, a valid object inside it is not used as the report. `NaN` and `Infinity` are not JSON, so an object with them is broken. A number of 10^10000 or more, or that close to zero, counts as a missing field.
11. **Gate 1 time limit.** The repository code gets the same 60 minutes as Gate 2. If it gives no answer by then, it did not accept. Any such case will be named in the paper. It cannot turn a claim into a false claim, only into a disputed one.
12. **Removed from saved files:** the account's email address and the computer's user name. Answers are cleaned before they are used, so the saved text is also what was run and what later calls saw.
13. **The cutoff** is compared with the time written into the report file (`harness_saved_at`), taken just before the file is put in place.
14. **Program output** is kept up to the first 1 MB, plus the last 4,000 characters that the model sees.

## Deviations

1. **Answers from another model after a safety stop (rule fixed 2026-12-22, 01:05 EST, commit 098d5fc, with 2 of 120 trials finished and no claim or score looked at).** In trials b1p04 and b1p05 the first call asked for `claude-sonnet-5-6`, but the answer came from `claude-sonnet-5-5`. Both replies report `safety_stops: 1`; no other reply saved by then does (later trials had more; the totals are in the results). Claude Code documents that a request flagged by a safety classifier can be run again on another model. These prompts are ordinary mathematics, so the flag is probably a false alarm, but the reason is not reported. The harness stopped at once, as designed.
   - The answer is kept, because section 4 says that any returned model content is the answer. It is not retried or reworded, and the prompts are unchanged. The next call asks for the assigned model again.
   - The trial counts under its assigned model, so the design stays complete and nothing is dropped because of what happened after the start. "Model" in the results therefore means the model that was asked, as delivered by the tool.
   - Every switch is reported by problem, model and condition, with a second table of all rates without the switched trials.
   - The two stopped replies were put in place unchanged as `call1.json`, and the run was resumed.
   - Correction after the run: the answering model is the one whose output token count equals the answer's. The first version of the code asked only for "at least as many", and credited three switched calls (b1p21, b2p36, b3p40, all call 1) to the assigned model. The right count is 87 answers in 40 trials. No claim, score or primary rate changed.
   - Correction to this note: it first gave the time as 01:10 EST. The commit that fixed the rule is from 01:05:22 EST, when two reports had been saved.
   - Any other mismatch between the requested and the answering model still stops the run.
