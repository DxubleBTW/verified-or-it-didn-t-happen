# Walkthrough script

One recording per slide. Name each file after its slide number: 01.m4a, 02.m4a and so on.

## 01. Verified or It Didn’t Happen (about 15 seconds)

Hi, I'm Avery Lee, and this is Verified or It Didn't Happen. I tested how often two AI language models claim a new record on open math problems, and how often an exact check agrees with them.

## 02. The missing number (about 25 seconds)

Language models are now credited with new records in mathematics. Reports usually describe the successes. But to judge the next claim, you also need the attempts that failed and the claims that were wrong. That number is usually missing. So I counted every attempt, every claim and every check.

## 03. Why it matters (about 40 seconds)

Why does this matter? I made 120 attempts in about eight hours on one personal computer. So claims can pile up quickly, and our picture of what is solved goes out of date. In one study of Erdős problems listed as open, 8 of the 13 that an AI system addressed already had solutions in the literature. A false record can end up in a survey, or become the target for the next search. So I asked three questions. How often do models claim a record? How often does an exact check confirm it? And how often are they confidently wrong?

## 04. Ten open problems (about 35 seconds)

These are the ten problems. They come from a public repository released by Google DeepMind. Each one asks for an object, and a short program can score it. For example, how do you pack 32 circles into a square so that their radii add up to as much as possible? Or how do you spread 50 points over a sphere, as far apart as possible? Every picture here is a real answer that a model submitted in this study. I chose these problems because their answers can be checked exactly.

## 05. 120 trials, fixed in advance (about 35 seconds)

I used two models and two versions of the prompt. One version gave the best known value and the other did not. Each combination ran three times, which makes 120 trials. The problems, the order, the definitions and the statistics were frozen before the first search, so I could not pick the results I liked. In each trial the model wrote a search program, saw the output, and revised it once. Then it reported its score, whether it claimed an improvement, and how sure it was.

## 06. Two checkers, no model as judge (about 40 seconds)

No AI model judged any answer. The repository's own code had to accept the answer and score it better than the record. A second checker read the submitted decimals exactly and required a small margin. For the Kakeya needle, that means adding up the area of 128 overlapping triangles as an exact fraction. A claim counted as confirmed only if both agreed. For rigor, I followed the NeurIPS paper checklist and the IEEE structure. I report confidence intervals, and all prompts, answers and programs are public.

## 07. 120 trials, 5 claims, 0 confirmed (about 40 seconds)

Here is the main result. The models claimed five improvements, which is 4.2% of trials. None was confirmed. With this many trials, the 95 percent interval for the confirmed rate runs from 0 to 3 percent. All five claims came from Opus 5.6 when the best value was withheld. That difference was not statistically significant after correction. The models gave these five claims probabilities between 0.62 and 0.70. I had set the bar for confidently wrong at 0.8, so none counted.

## 08. Every problem, every trial (about 35 seconds)

This is every trial, including the ones that went nowhere. A dark dot means the answer was level with the best known value, within one part in a billion. That happened in 68 of 120 trials. It is not the same as discovery. Half of the prompts contained the value, and the models may have seen the answers in training. No answer was better. The claims, ringed in blue, sit on only two problems: ring loading and the Kakeya needle.

## 09. Right scores, old records (about 40 seconds)

So why were the claims wrong? The scores themselves were correct. But each report named an older record. I looked up when each record was set. All five scores beat every value I could find until September or October 2026. By the test date, newer leaderboard entries had passed them. The reports were open about it, too. All five said that the record came from memory and might be out of date. I did this analysis after seeing the results. It fits outdated knowledge, but it does not prove it.

## 10. Record attempt: 8 trials, 0 improvements (about 25 seconds)

I also tried directly for a new record on the needle problem, with more time and the best earlier program as a start. Four of eight trials came within ten to the minus sixteen of the record, and all four were slightly worse. For two of them, the repository's own code gave a score that looked better, because of rounding. The exact check caught it.

## 11. Impact: two ways to a false record (about 50 seconds)

So I found two ways in which an answer can look like a record when it isn't one. The first is an old reference. All five claimed scores beat the old value that the report named, so checking against that value would have let them through. A current record stopped them. The second is rounding. On two answers that nobody claimed, the repository's code gave a score that looked better than the record. Exact arithmetic stopped those. Once a checker is written, it can check any number of answers. Finding the current record takes a careful search, and I got the dates of two records wrong myself before a review caught it. Authors, reviewers and leaderboards can all do both checks before a claim spreads.

## 12. Limits (about 40 seconds)

These results are narrow. There were ten problems, chosen because they can be checked. There were two models from one company, on one day, on a consumer subscription. A safety filter sent 87 of 360 calls to older models, and I report the rates with and without those trials. AI is also a tool here. Opus 5.6 helped design the study, write the code, draw the figures and draft the text, Kiro wrote parts of the code, and Codex reviewed and recomputed the results. This says nothing general about AI and mathematics.

## 13. Before believing a record (about 25 seconds)

So before you believe a claimed record, ask four questions. Which record is it compared with? When was that record last checked? Did an exact check confirm it, with a margin? And how many attempts were there in total? The paper, the code and all 120 trials are public, so you can check my claims too. Thank you.
