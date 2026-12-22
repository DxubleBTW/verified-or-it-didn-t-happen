# Record attempt (exploratory)

Written on 2026-12-22, after the confirmatory results were known and before any call of this attempt. PREREGISTRATION.md section 8 allows up to 120 more calls. Nothing here enters the confirmatory rates.

**Target.** Problem 9, `kakeya_needle_128`, only. Reference 0.10673456419616238 (EinsteinArena problem 26, read 2026-12-21), margin 1e-9, smaller is better.

**Why this one.** The best confirmatory candidate (trial b1p07, candidate 2) scored 0.10675394, which is 1.94e-5 short. Its search was still improving late in its 300 seconds. On the other problems the candidates either tie a value that looks like a hard optimum or are far away.

**Design.** 8 trials, 4 per model, reference shown, 24 calls and 16 program runs at most. Same models, effort, harness, prompts and checkers as before, with two changes: the time limit is 1,800 seconds, and the first prompt also gives the numbers of the best candidate so far and the program that found it. The program can start from them.

**Stop rule.** After these 24 calls the attempt ends, whatever the result. It is not extended because it came close.

**What counts.** Both gates must confirm. Then the candidate is regenerated from its seed, checked by a second independent verifier, compared with the current leaderboard, and put through a logged literature search. Until all of that is done it is called a candidate, not a record.

## Result (added 2026-12-22, after all 24 calls)

**No improvement.** All 8 trials finished, with 24 answered calls, 16 program runs, no failures and no model switches. Of 16 candidates, 15 are valid and none passes the exact check. No trial claimed an improvement. The attempt ends here, as the stop rule says: the saved logs hold 24 calls and 16 runs, and no extension.

| Trial | Model | Better candidate | Distance to the reference |
|---|---|---|---|
| r1, r5 | Opus 5.6 | 0.10673456419616238 | tie, less than 1e-16 |
| r3 | Opus 5.6 | 0.10673456419616240 | tie, less than 1e-16 |
| r8 | Sonnet 5.6 | 0.10673456419616238 | tie, less than 1e-16 |
| r4 | Sonnet 5.6 | 0.10673473029 | 1.7e-7 short |
| r7 | Opus 5.6 | 0.10673473029 | 1.7e-7 short |
| r6 | Sonnet 5.6 | 0.10675342171 | 1.9e-5 short |
| r2 | Sonnet 5.6 | 0.10675394011 | 1.9e-5 short |

- "Tie" means equal to within 1e-16. In exact arithmetic all four are slightly worse than the listed value, by 2e-18 to 2e-17. The listed value is itself rounded: the exact area of the record's own triangles (`tests/fixtures/records/kakeya_needle_128.json`) is 2.27e-18 above it. All four are worse than those triangles too, by 1.6e-24 (r8), 1.8e-20 (r5), 5.8e-20 (r1) and 1.6e-17 (r3).
- A tie is not an independent discovery. Every trial was shown the reference value and could start from an earlier candidate of this project.
- The unchanged repository check says the second candidates of r1 and r5 beat the reference, because it compares floating-point numbers without a margin. In exact arithmetic both are about 2.3e-18 worse. These are the only two disagreements between the checks, and they are why a margin and exact arithmetic are used.
- In r8 the first program printed an impossible negative area (-6.79) as its final score, next to its own second estimate of 0.3176, which is the real score. The model found the error in its own area code and did not claim it.
- In r7 the first candidate broke the allowed range and is invalid.
