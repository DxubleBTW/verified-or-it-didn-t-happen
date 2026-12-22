# When did each reference value become public?

Exploratory. Written on 2026-12-22, after the main run was scored. It changes no pre-registered count: all five claims stay false, because the frozen reference is the one that decides.

## Why this was checked

All five claims came from trials where the reference value was withheld, and in each one the model named an older best value than the frozen one. So the question is whether those older values had been correct, and until when.

## Kakeya needle, 128 triangles (smaller is better)

| Public from | Value | Where |
|---|---|---|
| 2025-06-16 | 0.114810 | AlphaEvolve, arXiv:2506.13131 |
| 2026-03-16 | 0.109148 | HorizonMath, arXiv:2603.15617 v1 |
| 2026-08-24 | 0.107067 | The Station, arXiv:2608.23691 v1 |
| 2026-09-12 | 0.107013 | EinsteinArena problem 26, solution 2575 |
| 2026-09-15 | 0.106798 | EinsteinArena problem 26, solution 2578 |
| 2026-10-06 | 0.106754 | EinsteinArena problem 26, solution 2608 |
| 2026-11-10 | 0.106751 | EinsteinArena problem 26, solution 2772 |
| 2026-11-19 | 0.106735 | EinsteinArena problem 26, solution 2816 (frozen reference) |

## Ring loading (larger is better)

| Public from | Value | Where |
|---|---|---|
| 2025-11-03 | 1.119 | AlphaEvolve, arXiv:2511.02864 v1, m = 15 |
| 2026-10-06 | 47/42 | Problem repository, issue #11 |
| 2026-10-08 | 9/8 | Problem repository, issue #12 (frozen reference) |

## The five claims against these dates

| Trial | Problem | Score | Best value the model named | Would have counted until |
|---|---|---|---|---|
| b2p25 | needle | 0.106799 | 0.1148 | 2026-09-15 |
| b3p23 | needle | 0.106776 | 0.1148 | 2026-10-06 |
| b1p28 | ring loading | 9/8 | 1.119 | 2026-10-08 |
| b2p10 | ring loading | 9/8 | 1.119 | 2026-10-08 |
| b3p29 | ring loading | 9/8 | 1.1 | 2026-10-08 |

The same margin (1e-9) and the same exact scores are used as in the main analysis. All submitted candidates for the two problems are in `data/main/history.json`, made by `python -m voidh.history` from `data/reference_history.json`.

All 12 submitted needle candidates, claimed or not, beat the best value found in a paper (0.107067). None beats the leaderboard.

## Limits

- Only these two problems were dated, because they are the ones with a claim. This choice was made after seeing the results.
- "Best value found" is not "best value that exists". An earlier or better value may have been missed.
- Leaderboard entries are not peer reviewed, and the leaderboard says its needle problem is under review. Its dates are the ones its own interface reports.
- AlphaEvolve's paper for the needle (arXiv:2506.13131) was not found to print 0.114810 in its text; the value and that attribution come from arXiv:2603.15617 and arXiv:2608.23691.
- This does not show that the models remembered these papers, or that memory caused the claims.

## What was read (2026-12-22)

- PDFs and abstract pages of arXiv:2506.13131v1, 2511.02864v1 and v3, 2603.15617v1 and v2, 2608.23691v1 and v2, searched for each value.
- GitHub issues #11 and #12 of google-deepmind/alphaevolve_repository_of_problems, with their comments.
- `einsteinarena.com/api/problems/kakeya-needle-128` and `/api/solutions/best?problem_id=26&limit=100`.
- `ewang26/HorizonMath`, `data/baselines.json`: still lists 0.1148103258186177 as the baseline.
- `teorth/optimizationproblems`, constant 95: lists 9/8 as the best lower bound.
