# Checkpoint, 2026-12-22 (planned for day 4, reached on day 2)

The harness ran end to end on all 10 problems, so the condition for a record attempt is met.

## The case for stopping

1. **The confirmed rate could hardly be anything but zero.** The references were set with far more computing than two 5-minute programs. With no real improvements, every claim had to be false, so "100% of claims were false" follows from the setup.
2. **Five claims are really two memories.** Three say about 1.12 or 1.1 for ring loading, two say 0.1148 for the needle problem. All come from one model in one condition.
3. **The planned comparison is not significant** (Holm p = 0.125).
4. **87 of 360 answers came from an older model.** All three shown Opus ring trials were switched, so the largest group of claims has no clean comparison.
5. **Nobody was confidently wrong**, which was the eye-catching half of the question.

## Why the paper survives

- The plan promised rates for every problem whatever happened, and it delivers them with intervals.
- The errors have one clear shape. All five claims report a correct score against a best-known value that is too easy. In the withheld condition a claim was made in exactly 5 of the 8 trials whose candidate beat the model's own stated value by more than 1e-9; the other 3 are rounding differences on one problem. No other trial claimed. This was found after seeing the data and is exploratory.
- It is not only a model problem. A published 2026 benchmark (arXiv:2603.15617, appendix A.2) also uses 0.1148 as the best-known value for the needle problem and reports 0.10915 as beating it. The EinsteinArena leaderboard lists 0.10673. When each value became public still has to be checked.

## Verdict

- **Measurement paper: continue, with a changed centre.** The subject is which record a claim is measured against, not whether AI can do mathematics. The abstract must not lead with "0% verified" or "100% false" without saying why.
- **Record attempt: one small try** on the needle problem, fixed in `docs/record-attempt.md`. It stops after 24 calls.
- **Dropped:** more trials to reach significance, a wider search system, and any ranking of the two models.
