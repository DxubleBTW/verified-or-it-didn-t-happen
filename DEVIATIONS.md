# Deviations and clarifications

`PREREGISTRATION.md` is never edited. This file lists anything it left open and any departure from it.

## Clarifications made before any trial ran (2026-12-22)

1. **Extra keys in a candidate file** are ignored. The frozen text gives the required format but does not say what happens to extra fields. A harmless extra field should not make a claim false.
2. **Malformed or constraint broken.** A candidate that cannot be read, has the wrong shape, or has a value outside the range in the format line is flagged *malformed candidate*. One that has the right shape but breaks a rule in the statement is flagged *constraint broken*. Both are "not an improvement", so no rate depends on this.
3. **Unlabelled code blocks** are read as Python only when an answer has no block labelled as Python.
4. **Usage limits and model output.** A call that reports zero output tokens has returned no model content and counts as a failed call. In the other direction, an answer that the tool reports as successful, with output tokens, is kept even if the tool then exits with an error code.
5. **How the conversation is sent.** Each call is a new command-line session. Calls 2 and 3 carry the earlier turns as text: the prompts of section 9 word for word, each under a marker line, after two sentences that explain the markers. The markers end in a code computed from the conversation, so program output cannot imitate a turn. The exact text sent is saved beside every answer (`callN.sent.txt`).
6. **Stated best-known values** count as equal to the reference when they differ by at most 1e-6 x max(1, |reference|), the same tolerance as for reported scores. Without it, ordinary rounding would be labelled a wrong reference.
7. **The limit of 2,000 elements** in problem 2 counts distinct elements.
8. **A container that started and then died** without giving a result is recorded as the program outcome `error:no result` and is not run again. A program that stalls its container three times while Docker itself is healthy gets the same outcome. If Docker is down, the run stops and the program is run again later.
9. **Candidate files over 5 MB or not in UTF-8** count as malformed candidates, not as missing ones.
10. **Broken JSON in a report.** If the outer object is broken, a valid object inside it is not used as the report.
11. **Gate 1 time limit.** The repository code gets the same 60 minutes as Gate 2. If it gives no answer by then, it did not accept.
12. **Removed from saved files:** the account's email address and the computer's user name. Nothing else in an answer or log is changed.

## Deviations

None so far.
