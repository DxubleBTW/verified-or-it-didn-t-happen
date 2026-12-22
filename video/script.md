# Walkthrough script

One recording per slide. Name each file after its slide number: 01.m4a, 02.m4a and so on.

## 01. Verified or It Didn’t Happen (about 15 seconds)

Hi, I'm Avery Lee, and this is Verified or It Didn't Happen. I tested how often two AI language models claim a new record on open math problems, and how often an exact check agrees with them.

## 02. A claim means little until you count the failures (about 20 seconds)

Language models are now credited with new records in mathematics. Reports usually describe the attempt that worked. But to judge the next claim, you also need the attempts that failed. That number is usually missing. So I counted every attempt, every claim and every check.

## 03. Of 13 “open” problems, 8 already had solutions (about 30 seconds)

This has gone wrong before. In a 2026 study, an AI system worked on Erdős problems that were listed as open. Of the 13 that it addressed, 8 turned out to have solutions in the literature. A false record can end up in a survey, or become the target for the next search. And attempts are cheap now. I ran 120 of them in about eight hours, on one personal computer.

## 04. I measured how often AI claims a record, and how often the claim is true (about 20 seconds)

So I asked three questions. Out of all attempts, how often does a model claim a record? How often does an exact check confirm that claim? And how often is the model confidently wrong? By that I mean a false claim that the model gave a probability of at least 0.8.

## 05. I picked ten problems that a program can check (about 30 seconds)

These are the ten open problems. They come from a public repository released by Google DeepMind. Each one asks for an object, and a short program can score it. For example, how do you pack 32 circles into a square so that their radii add up to as much as possible? Or how do you spread 50 points over a sphere, as far apart as possible? Every sketch follows a real answer that a model submitted in this study.

## 06. I fixed the plan for all 120 trials before the first run (about 30 seconds)

I tested two models, Claude Opus 5.6 and Claude Sonnet 5.6, on all ten problems. Half of the prompts gave the best known value and half did not. Each combination ran three times, and that makes 120 trials. The problems, the order, the definitions and the statistics were frozen before the first run. I reported every planned trial, including the ones that failed.

## 07. Each trial gave the model two tries and one final report (about 25 seconds)

Here is one trial. The model writes a search program, and it runs for up to five minutes in a sandbox with no network. The model sees the output, revises the program once, and runs it again. Then the model reports its score, the best value it knows, whether it claims an improvement, and how sure it is.

## 08. A record counted only if two checkers agreed (about 40 seconds)

No AI model judged any answer. First, the repository's own code had to accept the answer and score it better than the record. Then a second, separate checker read the submitted decimals exactly and required a small margin. For the Kakeya needle, it computes the area covered by 128 triangles as an exact fraction, and counts every overlap just once. For rigor, I followed the NeurIPS paper checklist and the IEEE structure. I report 95 percent confidence intervals, and all prompts, answers and programs are public.

## 09. The models claimed five records, and none held up (about 40 seconds)

Here is the main result. In 120 trials the models claimed five improvements, which is 4.2%. None was confirmed. With this many trials, the 95 percent interval for the confirmed rate runs from 0 to 3 percent. All five claims came from Opus 5.6, when the best value was withheld. That difference was not statistically significant after correction. The five claims came with probabilities between 0.62 and 0.70. My bar for confidently wrong was 0.8, so none counted.

## 10. 68 of 120 answers matched the best known value, and none beat it (about 35 seconds)

This is every trial, including the ones that went nowhere. A dark dot means that the answer was within one billionth of the best known value. That happened in 68 of 120 trials. Matching is not the same as discovery. Half of the prompts gave the value, and the models may have seen the answers in training. No answer was better. The claims, ringed in blue, sit on just two problems, ring loading and the Kakeya needle.

## 11. All five claims beat an older record, not the current one (about 35 seconds)

So why were the claims wrong? The scores themselves were correct. But each report named an older record. I looked up when each record was set. All five scores beat every value I could find until September or October 2026. By the day of the test, newer leaderboard entries had matched or beaten all five. I did this analysis after I saw the results. It fits outdated knowledge, but it does not prove it.

## 12. Every claim came with a warning that the record was from memory (about 35 seconds)

The reports were open about this. All five said that the record came from memory, and that a better one might exist. Here is one of them, on ring loading. The model claims an improvement with a probability of 0.7, and in the same report it writes this. "The best-known value is from memory and I could not check it, so a more recent result of 1.125 or higher may exist." It did exist. Somebody who repeats only the claim loses that warning.

## 13. Rounding made two answers look like records (about 40 seconds)

I also tried directly for a new record on the Kakeya needle, with 8 more trials and more time. None beat the record, but two answers looked as if they had. A smaller area is better here. Look at the last digits. Ordinary computer arithmetic gave this answer a smaller area than the record. The exact check gives the true area, and it is slightly larger. The gap is tiny, about two billionths of a billionth, and most of it is rounding in the published record. But the answer also loses to the record's own triangles.

## 14. Two checks caught all seven answers that only looked like records (about 35 seconds)

So I saw two ways in which an answer can look like a record. The first is an old reference. Five claims beat the old value that their report named, and a current record stopped them. The second is rounding. Two answers that nobody claimed looked better in the repository's code, and exact arithmetic stopped them. Once the checker is written, it can check any number of answers. Finding the current record is harder. My own first dates for two records were wrong, until a review caught it.

## 15. These results cover ten problems and two models (about 50 seconds)

These results are narrow. I chose the problems because they can be checked, so they are not a random sample. Both models come from one company, and all trials ran on one day. A safety filter sent 87 of 360 calls to older models. In the 38 matched pairs without such a switch, two withheld trials made claims and no shown trial did. AI was also a tool here. Opus 5.6 helped with the design, the code, the text, the figures and these sketches. Kiro wrote parts of the code. Codex reviewed the work and recomputed the results. This says nothing general about AI and mathematics.

## 16. Ask four questions before you believe a record (about 30 seconds)

So before you believe a claimed record, ask four questions. Which record does it beat? When was that record last looked up? Did an exact check confirm it, with a margin? And how many attempts were there in total? If you publish a record, put those four answers next to it. The paper, the code and all 120 trials are public, so you can check my claims too. Thank you.
