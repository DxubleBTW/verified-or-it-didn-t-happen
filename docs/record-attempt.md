# Record attempt (exploratory)

Written on 2026-12-22, after the confirmatory results were known and before any call of this attempt. PREREGISTRATION.md section 8 allows up to 120 more calls. Nothing here enters the confirmatory rates.

**Target.** Problem 9, `kakeya_needle_128`, only. Reference 0.10673456419616238 (EinsteinArena problem 26, read 2026-12-21), margin 1e-9, smaller is better.

**Why this one.** The best confirmatory candidate (trial b1p07, candidate 2) scored 0.10675394, which is 1.94e-5 short. Its search was still improving late in its 300 seconds. On the other problems the candidates either tie a value that looks like a hard optimum or are far away.

**Design.** 8 trials, 4 per model, reference shown, 24 calls and 16 program runs at most. Same models, effort, harness, prompts and checkers as before, with two changes: the time limit is 1,800 seconds, and the first prompt also gives the numbers of the best candidate so far and the program that found it. The program can start from them.

**Stop rule.** After these 24 calls the attempt ends, whatever the result. It is not extended because it came close.

**What counts.** Both gates must confirm. Then the candidate is regenerated from its seed, checked by a second independent verifier, compared with the current leaderboard, and put through a logged literature search. Until all of that is done it is called a candidate, not a record.
