[Paper (PDF, 8 pages)](https://github.com/DxubleBTW/verified-or-it-didn-t-happen/blob/master/paper/paper.pdf) · [Slides](https://github.com/DxubleBTW/verified-or-it-didn-t-happen/blob/master/slides/slides.pdf) · [Code and all data](https://github.com/DxubleBTW/verified-or-it-didn-t-happen) · [The plan, written before the first run](https://github.com/DxubleBTW/verified-or-it-didn-t-happen/blob/master/PREREGISTRATION.md)

**When an AI model says it beat a record in open mathematics, how often does an exact check agree?** I gave two models 120 tries at ten open problems. They claimed five new records. None was confirmed.

- **The rules came first.** The problems, the order, the definitions and the statistics were committed to one file before any trial ran, and all 120 trials are reported.
- **No model judges anything.** Two separate checkers decide, and one of them uses exact fractions.
- **The five false claims had the right scores.** Each one beat the record it named. That record was out of date.
- **Rounding can fake a record too.** In an extra attempt, two answers looked better than the record until exact arithmetic showed they were slightly worse.
- **You can recheck every verdict** from the saved answers, without calling a model.

## Inspiration

Reports of AI in mathematics tell you what worked. They rarely tell you how many tries it took, or how many claims fell apart along the way.

One paper made me want that number. [Feng et al.](https://arxiv.org/abs/2601.22401) used a model to go through 700 conjectures listed as open. Of the 13 it addressed, 8 already had solutions in the literature. I wanted a small test where every claim could be checked by a program and nobody had to take my word for it.

The title is the rule I held the models to. I held myself to it as well.

## What I did

![Six steps: plan, ask, search, revise, report, check](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/glance.png)

1. **Plan.** Google DeepMind's [AlphaEvolve problem repository](https://github.com/google-deepmind/alphaevolve_repository_of_problems) has 68 problem pages. Ten passed all my conditions, above all that a short program can check the answer. Then I froze the plan.
2. **Ask.** Claude Opus 5.6 and Claude Sonnet 5.6 each got every problem. Half of the prompts gave the best-known value. The other half said it was not given.
3. **Search.** The model wrote a program that looks for a better answer. It ran in a container with no network.
4. **Revise.** The model read the output and wrote a second program.
5. **Report.** It said whether it had beaten the best-known value, and how sure it was from 0 to 1.
6. **Check.** Two checkers scored the answer. A record counts only if both say yes.

Here are the ten problems. Every picture is drawn from an answer that a model submitted in this study.

![The ten problems, drawn from submitted answers](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/figures/out/objects.png)

## One real trial

![Trial b1p28 from the question to the verdict](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/one_trial.png)

This is trial b1p28. The model's score was right, and it said in its own report that the record came from memory. Someone who read only "I beat it" would have missed that.

## What happened

| Measure | Count | Rate | 95% interval |
|---|---|---|---|
| Claimed a new record | 5 of 120 | 4.2% | 1.4% to 9.5% |
| **Confirmed by both checkers** | **0 of 120** | **0%** | **0% to 3.0%** |
| Confidently wrong (a false claim, at least 0.8 sure) | 0 of 120 | 0% | 0% to 3.0% |

![Every trial as one square: 5 claims, 65 matches without a claim, 50 that fell short](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/results.png)

**Most reports claimed nothing.** That was 115 of 120, and 65 of those had matched the best-known value.

**All five claims came from Opus 5.6, when it was not told the best-known value.** That is 5 of 60 trials against 0 of 60. After correction for two tests, *p* = 0.125, so I can't say the difference is real.

**None of the five was very sure.** The stated probabilities ran from 0.62 to 0.70.

### The records they named were old

![A timeline of the five claims against the dated records](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/claims.png)

| Claims | Problem | Record the report named | Claimed score | Matched or beaten since |
|---|---|---|---|---|
| 3 | Ring loading (higher is better) | 1.119, 1.119 and 1.1 | 1.125 | September 12, 2026 |
| 1 | Kakeya needle (lower is better) | 0.1148 | 0.106799 | September 15, 2026 |
| 1 | Kakeya needle (lower is better) | 0.1148 | 0.106776 | October 6, 2026 |

I ran the trials on December 22, 2026. I looked up these dates after I knew the results, so the paper marks this part as exploratory.

### Two records that were only rounding

![The same answer in ordinary arithmetic and in exact arithmetic](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/rounding.png)

I also tried for a real record: eight more trials on the needle problem, with more time and the best earlier answer as a start. It failed. Four answers came within 0.0000000000000001 of the record and none beat it. The repository's own check said that two of them had. Exact arithmetic said no.

## The math

**When an answer counts.** With exact score \\( s \\), best-known value \\( r \\) and margin \\( \delta \\), an answer to a "higher is better" problem is an improvement only if

$$ s \ge r + \delta, \qquad \delta = 10^{-9} \text{ (or 1 for whole-number scores)} $$

**How the needle problem is scored exactly.** An answer places 128 thin triangles, and the score is the area they cover together. The checker finds every height \\( y_0 < y_1 < \dots < y_k \\) where two edges cross. Between two of them the covered width \\( w(y) \\) changes in a straight line, so the area is a sum of fractions with no rounding:

$$ A = \sum_{i=1}^{k} (y_i - y_{i-1}) \, w\left(\frac{y_{i-1} + y_i}{2}\right) $$

**Why zero does not mean never.** After 0 confirmed records in \\( n = 120 \\) trials, the upper end of the 95% Clopper-Pearson interval is

$$ 1 - 0.025^{1/120} \approx 3.0\% $$

So rates up to about 3% on these problems are still consistent with what I saw.

## How I built it

![The runner, the model, the container and the two checkers](https://raw.githubusercontent.com/DxubleBTW/verified-or-it-didn-t-happen/master/docs/devpost/system.png)

- **The runner** is Python. It can stop and resume, and it saved every prompt, answer, program and failed attempt.
- **The container** is Docker with 2 CPUs, 2 GB of memory, five minutes and no network.
- **Checker 1** is the problem repository's own code, unchanged.
- **Checker 2** is separate code that reads the submitted decimals and works in exact fractions or whole numbers, or in intervals narrowed until the answer is certain.
- **The numbers in the paper** are filled in from the saved results when it is built.
- **The drawings** come from a small Python program that wobbles every line like a pen. The ten problem pictures use the models' real answers.

The main run took 8 hours and 7 minutes, 5.07 million tokens and 17.4 hours of program time on one personal computer with a regular subscription.

## Where to find what the judges look for

| Judged on | Where it is |
|---|---|
| **Impact** | Section V of the paper: two ways a false record can look real, and six things to give with every new record |
| **Research rigor** | A frozen plan, two checkers, an interval for every rate, all 120 trials, a list of every departure from the plan, and the NeurIPS checklist |
| **Aesthetics** | Figures drawn from the real answers, a sketched slide deck, and the diagrams on this page |

## Challenges I ran into

**Older models answered some calls.** A safety filter in the tool passed 87 of the 360 calls to the previous version of the same model. I kept those answers, reported every rate with and without them, and wrote it up as a departure from the plan. The confirmed rate is zero both ways.

**I got two dates wrong.** I first dated two ring loading records 25 and 26 days too late, because I had missed the leaderboard. A review caught it, and it changed the date for three of the five claims. A study about outdated records nearly had its own.

**Being exact is slow to get right.** A ring loading answer needs a check of every way to choose from up to 16 pairs, which is up to 65,536 cases. Both checkers were tested on known records before the run.

## Accomplishments that I'm proud of

- Reporting a zero, with its interval, and leaving nothing out.
- An archive where a stranger can work out all 120 verdicts again in about two minutes.
- Following each false claim back to the old record it named.

## What I learned

A record has a date on it. All five claims would have passed against the value the report named, and all five failed against the one I had looked up the day before the run.

So I suggest that every report of a new record give six things:

1. The record it beats, and the source
2. The date that record was looked up
3. The exact score and the margin
4. The object itself
5. The program that checks it
6. How many attempts it took

## What this does not show

Ten problems, two models from one company, one prompt design, one day. I chose the problems because they can be checked, so they don't stand for open problems in general. Beating these records is hard, and a rate near zero was likely from the start. Five claims on two problems are too few to rank the models. This says nothing general about AI and mathematics.

## What's next

- Run the same frozen plan on models from other companies.
- Give the model a way to look up the current record, and see if the false claims go away.
- Turn the six-item list into a short form that a leaderboard could ask for.

## How I used AI

AI is the subject of this study and also a tool I used for it. Claude Opus 5.6 helped with the design, code, text, figures and sketches. Kiro wrote parts of the code that runs the trials. Codex reviewed the work and recomputed the results with its own code. Opus 5.6 is also one of the two models I tested, which is why no model has a say in any verdict. The paper says all of this in its methods section.
