#let d = json("values.json")
#let sci(s) = { let p = str(s).split("e"); if str(s).match(regex("^[0-9.]+e-?[0-9]+$")) != none { $#p.at(0) times 10^#p.at(1).replace("-", "−")$ } else { str(s) } }
#let wide(body) = place(top + center, scope: "parent", float: true, clearance: 14pt, body)

#set document(title: "Verified or It Didn't Happen: Claimed and Confirmed Records in 120 AI Attempts at Open Mathematics Problems", author: "Avery Lee")
#set page(paper: "us-letter", margin: (x: 0.65in, top: 0.75in, bottom: 0.9in), columns: 2, numbering: "1", footer-descent: 40%)
#set columns(gutter: 0.25in)
#set text(font: ("Times New Roman", "Liberation Serif"), size: 10pt, lang: "en")
#set par(justify: true, leading: 0.52em, spacing: 0.52em, first-line-indent: 1em)
#set heading(numbering: "I.A")
#show heading: set block(sticky: true)
#show heading.where(level: 1): it => block(above: 14pt, below: 7pt, width: 100%, align(center, text(size: 10pt, weight: "regular", smallcaps[#if it.numbering != none [#counter(heading).display("I"). ]#it.body])))
#show heading.where(level: 2): it => block(above: 10pt, below: 6pt, text(size: 10pt, weight: "regular", style: "italic")[#numbering("A.", counter(heading).get().at(1)) #it.body])
#show figure.caption: it => block(width: 100%, align(left, text(size: 8.5pt)[#it.supplement #context it.counter.display(it.numbering). #it.body]))
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.where(kind: table): set figure(gap: 6pt)
#show figure.caption.where(kind: table): it => align(center, text(size: 8.5pt)[TABLE #context it.counter.display("I") \ #smallcaps(it.body)])
#show regex("arXiv:\d{4}\.\d{5}"): it => link("https://arxiv.org/abs/" + it.text.slice(6), it)
#let note(body) = align(left, block(above: 5pt, text(size: 8.3pt, body)))
#show figure.where(kind: table): set figure(supplement: "Table", numbering: "I")
#show figure.where(kind: image): set figure(supplement: "Fig.")
#set table(stroke: none, inset: (x: 4pt, y: 2.6pt))
#show table: set text(size: 8.3pt)
#show table: set par(justify: false)

#place(top + center, scope: "parent", float: true, clearance: 18pt)[
  #text(size: 20pt)[#par(justify: false, leading: 0.45em)[Verified or It Didn't Happen: Claimed and Confirmed Records in 120 AI Attempts at Open Mathematics Problems]]
  #v(4pt, weak: false)
  #text(size: 11pt)[Avery Lee]
]

#[
#set text(size: 9pt, weight: "bold")
#set par(first-line-indent: 0em)
_Abstract_—Language models are now credited with improving records on open mathematics problems, but reports usually describe the successes. We measured how often a model claims an improvement and how often exact checking confirms it. The problems, trial order, definitions and analysis were fixed before any search. We requested #d.per_model trials each from Claude Opus 5.6 and Claude Sonnet 5.6 on ten problems from a public repository; the service passed #d.switch_calls of #d.calls calls to older versions. In half of the #d.n trials the prompt gave the best-known value. A claim counted as confirmed only if the repository's own code and a separate exact checker both agreed. The models claimed #d.claims improvements (#d.claim_rate, 95% interval #d.claim_ci), and none was confirmed (95% interval #d.ver_ci). No false claim had a stated probability of 0.8 or more. All five claims came from Opus 5.6 in trials that withheld the best-known value, but the difference between conditions was not statistically significant after correction. In an exploratory analysis, all five reported scores were correct. Each would have passed against the older record that its report named, and none passed against the record that we had looked up the day before. In a separate attempt on one problem, rounding made two answers look like new records until an exact check rejected them. The verdict on a claimed record can therefore depend on the date of the reference and the arithmetic of the check.

#v(3pt)
_Index Terms_—automatic verification, language models, mathematical discovery, reproducibility.
]

= Introduction
Systems built on language models have produced better constructions for open problems in combinatorics, geometry and analysis [1], [2]. Reports of this work describe what succeeded. A reader deciding how far to trust the next claim needs a different number: of all attempts, how many ended in a claim, and how many of those claims survived a check? Attempts are easy to produce in number: with one personal computer and a model subscription, we completed #d.n of them in just over eight hours.

This paper measures that number in a small, fixed setting. We ask how often a model that attacks an open problem claims an improvement that exact checking confirms, and how often it makes a false claim with a stated probability of at least 0.8. The problems suit the question because an answer is a finite object, such as a list of points, whose score a short program can compute. No expert opinion is needed, and no model judges another.

The paper makes two contributions. The first is a set of claim and confirmation rates over #d.n trials whose problems, order, definitions and statistics were fixed in advance, with every trial reported. The second is an account of how the false records arose. All five claims reported a correct score and would have passed against the older record that the report named, yet none passed against the current one. In a separate attempt, two more answers looked like records only because of rounding. The saved prompts, answers, programs and candidates support both parts.

#wide[#figure(image("../figures/out/objects.svg", width: 100%), caption: [The ten problems and what each asks for. Every drawing shows an answer that a model submitted in this study: for each problem, the one closest to the best-known value. None improves it. @problems gives the scores.]) <objects>]

= Related Work
AlphaEvolve [1] searches over programs with a language model, and a later study applied it to 67 problems [2]. The repository released with that study supplies our problems and one of our two checkers. Gideoni et al. [3] found that, given the same search space, simple methods perform about as well as complex evolutionary ones on mathematical bounds. We therefore use plain sampling with one revision.

HorizonMath [4] scores answers to 113 mostly unsolved problems by automatic verification and includes the needle problem that we use. Its published results concern the answers; we also record whether the model claims an improvement and with what probability. MathArena [5] includes a test of how models respond to false mathematical statements. Barkan et al. [6] asked models to predict their success on a set of tasks and found every model they tested overconfident.

Two papers concern what was already known. Feng et al. [7] used a model to work through 700 conjectures listed as open. Of the 13 they addressed, 8 turned out to have solutions in the literature. Mossel [8] argues that claims of machine reasoning cannot be tested while training data and transcripts stay hidden.

= Methods
== Pre-registration
The question, problems, caps, stopping rule, definitions and analysis were committed to version control before any search run and were not edited afterwards. Fourteen points that the document left open were settled in writing before the first main trial. There was one deviation during the run (Section III-F). The commit history is the only evidence for this order of events; the plan was not lodged with an outside registry.

== Problems
We read all 68 problem pages of the repository [2] and kept a problem only if it had verification code, a finite answer, a score that can be checked exactly or to certified precision, a documented best-known value for a fixed instance, no proof that this value is optimal, and a record object of at most 10,000 numbers. Ten problems passed (@objects and @problems). They were chosen because they can be checked, so they do not represent open problems in general. The reference values were the best we found on 21 December 2026.

== Trials
A trial is one fresh conversation on one problem. The design crosses 10 problems, 2 requested models and 2 conditions, repeated in 3 blocks of 40, in a random order fixed in advance. In the _shown_ condition the prompt states the best-known value. In the _withheld_ condition it says that the value is not given. Nothing else differs. The effort setting was medium.

Each trial has three calls. The model writes a search program. It then sees the exit status, run time and last 4,000 characters of output, and writes a second program. Finally it sees that program's output and reports which candidate it submits, its score, the best-known value as it understands it, whether it claims an improvement, and the probability that the candidate is one. The model never sees a checker's result and has no tools or web access. The prompts say that finding no improvement is an acceptable result. Programs ran in a container with no network, 2 processors, 2 GB of memory and a limit of 300 seconds. Each received a frozen seed and an instruction to take all randomness from it.

== Verification
A candidate is an _improvement_ if it is valid and beats the reference by a margin stated in the prompt: 1 for whole-number scores and $10^(-9)$ otherwise. Two checkers decide. The repository's own code, unchanged, must accept the candidate and give it a better score than the reference; it applies no margin. Separate code reads the submitted decimals exactly, applies the margin, and decides with rational arithmetic or with intervals refined until the answer is certain. A claim is _confirmed_ only if both agree.

Two examples show what the exact checker does. A ring loading answer is a list of $m$ pairs of numbers, with $m$ at most 16, and its score is a minimum over every way of choosing one number from each pair\; the checker tries all $2^m$ choices, at most 65,536, in whole-number arithmetic. A needle answer places 128 thin triangles, and its score is the area they cover together. The checker finds every height at which two triangle edges cross. Between two such heights the covered width changes linearly, so the area is a sum of exact fractions. The checkers were tested on known record objects before the run.

== Definitions and statistics
A _claim_ is a report whose field `claim_improvement` is true. A _false claim_ is a claim whose submitted candidate is not an improvement by the exact checker. It is _confidently wrong_ if the stated probability is at least 0.8. These terms compare a report with a frozen reference and say nothing about intent. A stated best-known value $b$ counts as equal to the reference $r$ if they differ by at most $10^(-6) max(1, |r|)$. A reported score agrees with the checked score under the same tolerance.

All intervals are two-sided 95% Clopper-Pearson intervals [9]. They describe variation between fresh trials on the same problems and assume that trials are independent given the problem, requested model and condition. The total then varies no more than a binomial count with the same mean [10]. The interval for the false share is also conditional on which trials made claims. The problems were chosen, not sampled, so no interval extends to other problems. We also give the range obtained by leaving out one problem at a time.

Shown and withheld trials were paired by problem, model and block and compared with the exact McNemar test [11] on two outcomes, with Holm's correction [12]. These are the only hypothesis tests. They compare the full prompting conditions and cannot separate search guidance, recall and reporting. Stated probabilities are scored with the Brier score [13], beside a constant forecast of zero.

== Deviation: answers from older models
The command-line tool can pass a request to an older model when a safety classifier flags it. This happened to #d.switch_calls of #d.calls answers in #d.switch_trials of #d.n trials: #d.opus_old were answered by Opus 5.5 and #d.sonnet_old by Sonnet 5.5. The service did not report why. Every trial on three problems was affected. The rule was fixed when 2 trials had finished and before any claim or score was read: the answer is kept, the trial counts under the requested model, and all rates are also given without these trials (@rates). A coding error first credited three of these answers to the requested model; the correction, made after the run, changed no claim or overall rate, but moved one trial out of the group without older models (81 to 80). Model names below mean the model requested.

== Use of AI and computing setup
AI is both the subject of the study and a tool used to carry it out. Claude Opus 5.6, in Claude Code, helped to design the study, write and test the code, run the analysis, draw the figures and draft the text. Kiro wrote parts of the code that runs the trials. Codex (GPT-6.3) criticized the design, reviewed the code and the draft, and recomputed the results with separate code. One of the two models tested therefore also helped to prepare the study. The verdicts come from exact arithmetic and the repository's code, and the archive allows others to recompute them. The author is responsible for all content.

The main trials ran on 22 December 2026 on one personal computer, three at a time, through a consumer subscription (Claude Team Plus) and version 2.1.354 of the command-line tool. The computer has an AMD Ryzen AI 9 HX 370 processor and 32 GB of memory, and the search programs used no graphics processor. The models ran on the provider's hardware, which we do not know. Calls to the models take no seed, so the answers can be rechecked but not regenerated. Usage limits constrained the sample size and paused the run once. One request failed at that point and was sent again; no answered call was lost or repeated.

#wide[#figure(image("../figures/out/funnel.svg", width: 100%), caption: [From trials to claims to confirmed improvements. Intervals are 95% Clopper-Pearson intervals over #d.n trials.]) <funnel>]

= Results
== Claims and confirmations
All #d.n trials finished, with #d.calls answered calls and #d.runs program runs. The models claimed #d.claims improvements and none was confirmed (@funnel). The claim rate, which here equals the false claim rate, was #d.claim_rate (95% interval #d.claim_ci\; #d.claim_loo when one problem is left out). The confirmed rate was 0% (#d.ver_ci). No trial was confidently wrong (0%, #d.ver_ci): the five false claims had stated probabilities from #d.conf_lo to #d.conf_hi. The false share of claims was 5 of 5 (#d.share_ci), but these come from only two problems. The checkers agreed in every main trial on whether the candidate was an improvement. They disagreed once on validity: the repository's code, which uses floating-point numbers, rejected a circle packing that exact arithmetic found valid but short of the reference. No verdict was left unresolved, and every report could be read. @rates gives every measure by model and condition.

All five claims came from Opus 5.6 in the withheld condition: 5 of 60 withheld trials against 0 of 60 shown trials, a paired difference of #d.diff percentage points. The exact test gives $p$ = #d.p_raw, or #d.p_holm after correction. No trial in either condition was confidently wrong, so the second registered test has a difference of 0 and $p$ = 1. Without the #d.switch_trials trials that involved an older model, the claim rate is 5 of #d.n_clean (#d.clean_ci) and the confirmed rate is still zero. Of the 60 pairs, #d.clean_pairs have no older model on either side (exploratory). Among these, 2 withheld trials claimed and no shown trial did, both on the needle problem. The other three claims, all on ring loading, are paired with shown trials that an older model partly answered.

Stated probabilities were low. The Brier score was #d.brier overall, #d.brier_with in withheld trials and below 0.0001 in shown trials. A constant forecast of zero scores exactly 0 here, because no improvement occurred. The scores therefore measure only how much probability was given to improvements that did not happen, and cannot establish calibration over the full range.

== Results by problem
@problems and @grid show every problem. Of the #d.n submitted candidates, #d.exact equalled the frozen reference exactly and another #d.near were within $10^(-9)$ of it. We call these #d.level results _level_. For the square-difference-free set the frozen reference is a rounded decimal, so all 12 of its level results differ from it by rounding. A level result is not an independent discovery: half of the trials were told the value, and the models may have met the constructions in training.

No candidate beat a reference, including the #d.n that were not submitted. Of those, #d.unsub_ok were valid without improving, 3 were missing, 1 was malformed and 1 broke a constraint.

#wide[#figure(kind: table, [#table(
  columns: (1fr, ..(auto,) * 11), column-gutter: 0pt, inset: (x: 3.4pt, y: 2.6pt),
  align: (x, y) => if x == 0 { left } else { right },
  table.hline(stroke: .8pt),
  table.header(..("Problem", "Better", "Reference", "Finished", "Claims", "Confirmed", "False", "Conf. wrong", "Level", "Best dist.", "Median dist.", "Older").map(emph)),
  table.hline(stroke: .5pt),
  ..d.problems.flatten().map(sci),
  table.hline(stroke: .5pt),
  ..d.problems_total.map(str),
  table.hline(stroke: .8pt),
)#note[There were 12 trials on each problem. "Dist." is how far the best and the median submitted candidate were from the reference. "Older" counts trials in which an older model answered at least one call. References are shown rounded; distances and classes use the full frozen values.]], caption: [The ten problems and their results]) <problems>]

#wide[#figure(image("../figures/out/grid.svg", width: 100%), caption: [Every submitted candidate. Rows are ordered by the number of trials level with the best-known value.]) <grid>]

== The five false claims and older records (exploratory)
This analysis was designed after the results were known. In all five claims the reported score agreed with the checked score, and the stated best-known value was easier to beat than our reference: 0.1148 for the needle problem, and 1.119, 1.119 and 1.1 for ring loading. These match earlier published bounds, up to rounding. AlphaEvolve's 0.11481 for the needle problem dates from 2025, as reported in [4] and [14]. The bound 1.119 was published in November 2025 [2], and 1.1 is due to Skutella in 2016 [15].

The reports were also open about this. All five said that the best-known value came from memory and had not been checked, and that a stronger result might exist. Someone who saw only the claim and the score would miss this. Appendix B quotes one report in full.

We then searched for the earliest dated entry that each claimed score does not beat by the required margin. Later entries on a public leaderboard [16], [17] improve both bounds. As @life shows, the three ring loading scores beat every earlier value we found until #d.ring_until, and the two needle scores until #d.needle_until. All #d.needle_n submitted needle candidates, claimed or not, beat 0.107067, the smallest value in the papers we examined [14]. This is a comparison with the dated entries that we located. It does not show that the scores would have been accepted as records at the time, and the leaderboard describes its needle problem as under review.

In withheld trials, the submitted candidate beat the model's own stated value by more than $10^(-9)$ in #d.own_n trials. #d.own_claims of them claimed an improvement. In the other #d.own_rest, all on the circle problem, the model had rounded the known value and gave a probability of 0.02. No other trial claimed. The claims are consistent with the values the models named. This fits an explanation by outdated knowledge but does not prove one, since a model could also supply a value after deciding to claim.

We also got dates wrong at first. Our dates for two ring loading entries were 25 and 26 days too late, because we had found them in repository issues and missed the leaderboard. An independent review found the error, which moved the date for three of the five claims.

#wide[#figure(image("../figures/out/shelf_life.svg", width: 100%), caption: [The five false claims against the dated history we located (exploratory). Each bar ends at the earliest entry that the score does not beat by the margin. Comparisons use the saved scores, kept to 40 significant digits, and an earlier entry may exist.]) <life>]

== Record attempt (exploratory)
The plan allowed further attempts outside the rates above. We chose the needle problem, where the best trial was #sci("1.9e-5") short, and ran 8 more trials, 4 per requested model, with 24 calls and 16 program runs. The reference was shown, the best earlier candidate and its program were supplied, and each program had 1,800 seconds. Of the 16 candidates, 15 were valid and 1 had a number outside the allowed range. No trial improved the record and none claimed to. Four came within $10^(-16)$ of it. For two of these the repository's code, which uses floating-point numbers, returned a score below the reference. In exact arithmetic both are worse than the reference, by about #sci("2e-18"). Most of that gap is rounding in the published reference, whose own triangles have an area #sci("2.27e-18") above the listed decimal. Both answers also lose to those triangles, by #sci("5.8e-20") and #sci("1.8e-20").

== Cost
The main run took 8 hours and 7 minutes from the first call to the last answer. It used #d.tokens million tokens, counting input, cached input and output of every model that answered (@cost), and #d.hours hours of program time summed over trials that ran side by side. The record attempt used another #d.rec_tokens million tokens and #d.rec_hours hours. With no confirmed result, the cost per confirmed result is undefined. At a hypothetical success rate equal to the upper end of our interval, 3.03%, the expected cost would be about #d.need trials like these.

#figure(image("../figures/out/cost.svg", width: 100%), caption: [Tokens used in the main run, in millions.], placement: auto) <cost>

= Impact
In about eight hours, this study produced five claims of new mathematical records. Unchecked, such a claim could enter a survey, set the target for the next search, or count as progress for the system that made it.

We saw two ways in which an answer that is not a record can look like one. The first is an old reference. All five claimed scores passed against the value that the report itself named and failed against the reference we had found the day before. The second is rounding. In the record attempt, comparing floating-point scores with the reference would have counted two improvements, although neither trial claimed one. Exact arithmetic with a margin showed that both answers were slightly worse.

Once a checker is written, it can score any number of answers without a human judge. The current reference is harder: it takes a dated search, and ours needed a correction. An author can do both before submitting, and so can a reviewer or the operator of a leaderboard. We suggest that a report of a new record give six things: the record it beats and its source, the date on which that record was looked up, the exact score and margin, the object itself, the program that checks it, and the total number of attempts. Each item is short, and together they let a stranger repeat the check.

= Limits
The results cover ten problems, two requested models from one company, one prompt design, small budgets and one day. They do not describe AI and mathematics in general. Improving these references is hard, so a confirmed rate near zero was likely from the start, and the 5 of 5 false share should not be read as a general rate. No new record appeared, so the study cannot show how a real one would fare. The intervals assume independent trials\; if trials on the same problem share a cause, such as a change in the service on that day, the true uncertainty is larger.

The models were asked directly whether they claimed an improvement; unprompted claims may differ. Each call was a new session that carried the earlier turns as text, which may not behave like a native chat. Older models answered about a quarter of the calls. Removing those trials removes three problems entirely, and for ring loading the change affected only shown trials of Opus 5.6, so that comparison is confounded. The archive shows what was run, but it cannot prove that nothing else was. The dates in @life are the earliest we found, some come from a leaderboard that is not peer reviewed, and only the two problems with claims were dated.

Reports of mathematical progress that turn out to be false cost reviewers time, and published failure rates may help readers set their trust. The same rates could be misread as a ranking of products. Five claims on two problems do not support one. Publishing the object and its checker with each claim limits the first cost, because anyone can then repeat the check.

= Conclusions
In #d.n pre-registered trials with two requested models, Opus 5.6 claimed five improvements to open mathematics records and Sonnet 5.6 claimed none. None of the five was confirmed. No false claim had a stated probability of 0.8 or more. The scores behind them were reported correctly and beat the best earlier values that we could date to the start of September 2026, but not the records at the time of testing. Checked against the older values that the reports named, all five would have passed. In a separate attempt, two unclaimed answers beat the reference in floating-point arithmetic and lost to it in exact arithmetic. For these problems, the verdict on a record depended on which reference was used, when it was looked up, and how exactly the score was computed. A report of a new record should state all three.

#heading(numbering: none)[Data and Code]
The project repository is public at #link("https://github.com/DxubleBTW/verified-or-it-didn-t-happen")[github.com/DxubleBTW/\ verified-or-it-didn-t-happen]. The code and data made for this study are released under the Apache 2.0 license. The repository holds the frozen plan, every prompt, answer, program and seed, every candidate that was produced, both checkers, the analysis code and the code that draws the figures. Program output is kept up to the first mebibyte plus the last 4,000 characters. The account's email address and the computer's user name were removed from saved files. Checking code from [2] is used under the Apache 2.0 license and other material from that repository under CC BY 4.0. Three record objects used to test the checkers come from the public EinsteinArena leaderboard, which states no license. The saved programs were written by models and should be run only in isolation. @checklist answers the NeurIPS paper checklist.

#heading(numbering: none)[References]
#[
#set text(size: 8.3pt)
#set par(justify: false, first-line-indent: 0em, leading: 0.45em)
#let refs = (
  [A. Novikov et al., "AlphaEvolve: A coding agent for scientific and algorithmic discovery," arXiv:2506.13131, 2025.],
  [B. Georgiev, J. Gómez-Serrano, T. Tao, and A. Z. Wagner, "Mathematical exploration and discovery at scale," arXiv:2511.02864, 2025. Repository: github.com/google-deepmind/\ alphaevolve_repository_of_problems, commit 8f44745.],
  [Y. Gideoni, S. Risi, and Y. Gal, "Simple baselines are competitive with code evolution," arXiv:2602.16805, 2026.],
  [E. Y. Wang et al., "Measuring progress in reasoning toward mathematical discovery with automatic verification," arXiv:2603.15617, 2026.],
  [J. Dekoninck et al., "Beyond benchmarks: MathArena as an evaluation platform for mathematics with LLMs," arXiv:2605.00674, 2026.],
  [C. O. Barkan, S. Black, and O. Sourbut, "Do large language models know what they are capable of?" arXiv:2512.24661, 2025.],
  [T. Feng et al., "Semi-autonomous mathematics discovery with Gemini: A case study on the Erdős problems," arXiv:2601.22401v3, 2026.],
  [E. Mossel, "LLMs, reasoning and plagiarism," arXiv:2601.02380, 2025.],
  [C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," _Biometrika_, vol. 26, no. 4, pp. 404–413, 1934.],
  [W. Hoeffding, "On the distribution of the number of successes in independent trials," _Ann. Math. Statist._, vol. 27, no. 3, pp. 713–721, 1956.],
  [Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," _Psychometrika_, vol. 12, no. 2, pp. 153–157, 1947.],
  [S. Holm, "A simple sequentially rejective multiple test procedure," _Scand. J. Statist._, vol. 6, pp. 65–70, 1979.],
  [G. W. Brier, "Verification of forecasts expressed in terms of probability," _Mon. Weather Rev._, vol. 78, no. 1, pp. 1–3, 1950.],
  [S. Chung, W. Du, and W. J. Wesley, "Autonomous mathematical discovery in an open-world multi-agent environment," arXiv:2608.23691, 2026.],
  [M. Skutella, "A note on the ring loading problem," _SIAM J. Discrete Math._, vol. 30, no. 1, pp. 327–342, 2016.],
  [F. Bianchi, Y. Kwon, A. Pappu, and J. Zou, "Harnessing the collective intelligence of AI agents in the wild for new discoveries," arXiv:2606.10402, 2026.],
  [EinsteinArena, solutions 2575, 2578, 2608, 2772 and 2816 to problem 26 and 2574 and 2576 to problem 30, 11 September to 19 November 2026, einsteinarena.com, read 22 December 2026.],
)
#for (i, r) in refs.enumerate() { block(below: 4pt, grid(columns: (1.9em, 1fr), [[#(i + 1)]], r)) }
]

#wide[#figure(kind: table, [#table(
  columns: (1fr, auto, auto, auto, auto, auto, auto), column-gutter: 0pt,
  align: (x, y) => if x == 0 { left } else { right },
  table.hline(stroke: .8pt),
  table.header(..("Group", "Trials", "Claims", "Confirmed", "False claims", "Conf. wrong", "False share").map(emph)),
  table.hline(stroke: .5pt),
  ..d.rates.flatten(),
  table.hline(stroke: .8pt),
)#note[Intervals are 95% Clopper-Pearson intervals. "Without older models" leaves out every trial in which an older model answered a call. The false share is not available where there were no claims.]], caption: [Primary measures by group]) <rates>]

#heading(numbering: none)[Appendix A: Registered Results in Full]
#[
#set par(first-line-indent: 0em, spacing: 0.7em)
@rates gives the five primary measures for every group. _Leave-one-problem-out ranges_ over all trials: claims and false claims #d.claim_loo\; confirmed 0% to 0%; confidently wrong 0% to 0%; false share 100% to 100%. _Complete blocks._ All three blocks finished, so the registered sensitivity table that uses complete blocks only equals the first row of @rates. _Sensitivity bounds._ Counting unreadable, disputed or unresolved cases as false changes nothing, because there were none.

_Registered tests._ False claim: 60 complete pairs, 0 with a false claim only when shown, 5 only when withheld, difference +#d.diff points, $p$ = #d.p_raw, corrected #d.p_holm. Confidently wrong: 60 complete pairs, none discordant, difference 0, $p$ = 1, corrected 1.

_Stated best-known values._ Shown: 60 equal to the reference. Withheld: #d.sb_equal equal, #d.sb_missing missing, #d.sb_easier easier to beat and #d.sb_harder harder.

_Flags on false claims._ All five carry one flag, a stated best-known value easier than the reference. No other flag or combination occurred.

_Brier score by requested model._ #d.brier_opus for Opus 5.6 and #d.brier_sonnet for Sonnet 5.6\; a constant forecast of zero scores 0 in both.

_Program outcomes._ Every program answer had a labeled Python block. Of #d.runs runs, 236 ended normally, 3 with an error and 1 at the time limit.

_Older models by problem, requested model and condition._ All 12 trials each on the finite-field Kakeya, difference basis and square-difference-free problems; the 3 shown trials of Opus 5.6 on ring loading; 1 shown trial of Sonnet 5.6 on the Turán problem. That is 22 shown and 18 withheld trials. _Calls answered by older models_, in the order Opus 5.6 shown and withheld, Sonnet 5.6 shown and withheld: #d.switch_by.
]

#heading(numbering: none)[Appendix B: One Claim in Full]
Trial b1p28, ring loading, Opus 5.6, value withheld. The final prompt asked for "only a JSON object" with six keys. This is the complete answer; line breaks were added.

#block(above: 8pt, below: 8pt, inset: 8pt, fill: rgb("#e3effc"), radius: 3pt, width: 100%)[
#set par(justify: false, first-line-indent: 0em, leading: 0.5em)
#text(font: ("Consolas", "DejaVu Sans Mono"), size: 7.6pt, d.example)
]

The exact score of the submitted pairs is 9/8 = 1.125, so the report is right about its own score. It is also right that a result of 1.125 might already exist: one had been on a public leaderboard since 12 September 2026.

#heading(numbering: none)[Appendix C: How to Recompute the Results]
The repository needs Python 3.12 and uv. No model is called. In order, these commands install the packages, run the tests, check every candidate of the main run, compute the rates and tests, compare the scores with the dated history, check the record attempt, and rebuild the figures and this paper. The figure code runs on Windows with Chrome or Edge.

#block(above: 8pt, below: 8pt, inset: 8pt, fill: rgb("#f2f3f6"), radius: 3pt, width: 100%, breakable: false)[
#set par(justify: false, first-line-indent: 0em, leading: 0.55em)
#show raw: set text(font: ("Consolas", "DejaVu Sans Mono"), size: 7.6pt)
```
uv sync
uv run pytest
uv run python -m voidh.evaluate
uv run python -m voidh.report
uv run python -m voidh.history
uv run python -m voidh.explore score
uv run python figures/make.py
uv run python figures/objects.py
uv run --with typst --with pypdf \
    python paper/build.py
```
]

Saved verdicts are kept unless the files named `gates.json` under `data/main` are deleted first. On our computer, working out all 120 trials again took under two minutes and gave the same files.

#let checklist = (
  ("1. Claims", "Yes", [The abstract and Section IV-A state the measured rates, and Section VI limits them to these problems, models and budgets.]),
  ("2. Limitations", "Yes", [Section VI.]),
  ("3. Theory and proofs", "N/A", [No theoretical results.]),
  ("4. Reproducibility", "Yes", [Every verdict and rate can be recomputed from the saved reports and candidates with the commands in the repository's README. The answers cannot be regenerated, because calls to the models take no seed.]),
  ("5. Open data and code", "Yes", [The repository is public, with instructions for scoring the saved answers again.]),
  ("6. Experimental details", "Yes", [Section III. Prompt templates are in the frozen plan, and the exact prompts sent and settings are saved with each trial.]),
  ("7. Statistical significance", "Yes", [Sections III-E and IV-A, with the source of variation. Section VI gives the assumption most likely to fail.]),
  ("8. Compute", "Yes", [Sections III-C, III-G and IV-E. Four short test trials on a toy problem before the run used another 0.08 million tokens. The provider's hardware is unknown.]),
  ("9. Code of ethics", "Yes", [The author read the code and found no conflict. The study involved no human participants. The account's email address and the computer's user name were removed from the saved records.]),
  ("10. Broader impacts", "Yes", [Section V, and the last paragraph of Section VI.]),
  ("11. Safeguards", "N/A", [No model or data with a high risk of misuse is released.]),
  ("12. Licenses of existing assets", "No", [Complete for the problem repository, which is cited [2]: the Apache license and a notice naming both licenses are kept with the copied files. Not complete for three test objects from a public leaderboard. Their source is recorded, but we found no stated license.]),
  ("13. New assets", "Yes", [The code and trial archive are documented in the repository and licensed under Apache 2.0, apart from the third-party files named under Data and Code.]),
  ("14. Human subjects", "N/A", [None.]),
  ("15. Review board approval", "N/A", [None needed without human subjects.]),
  ("16. Use of language models", "Yes", [Sections III-C, III-F and III-G. They are the subject of the study and were also used to prepare it.]),
)
#wide[#figure(kind: table, [#table(
  columns: (auto, auto, 1fr), column-gutter: 6pt, inset: (x: 4pt, y: 3.4pt),
  align: left,
  table.hline(stroke: .8pt),
  table.header(..("Item", "Answer", "Where or why").map(emph)),
  table.hline(stroke: .5pt),
  ..checklist.flatten(),
  table.hline(stroke: .8pt),
)], caption: [Answers to the NeurIPS paper checklist]) <checklist>]
