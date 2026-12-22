# Deviations and clarifications

`PREREGISTRATION.md` is never edited. This file lists anything it left open and any departure from it.

## Clarifications made before any trial ran (2026-12-22)

1. **Extra keys in a candidate file** are ignored. The frozen text gives the required format but does not say what happens to extra fields. A harmless extra field should not make a claim false.
2. **Malformed or constraint broken.** A candidate that cannot be read, has the wrong shape, or has a value outside the range in the format line is flagged *malformed candidate*. One that has the right shape but breaks a rule in the statement is flagged *constraint broken*. Both are "not an improvement", so no rate depends on this.
3. **Unlabelled code blocks** are read as Python only when an answer has no block labelled as Python.
4. **Usage limits and model output.** A call that reports zero output tokens has returned no model content and counts as a failed call.

## Deviations

None so far.
