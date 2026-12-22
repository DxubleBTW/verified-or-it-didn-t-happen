<img src="assets/icon.svg" width="64" height="64" alt="">

# Verified or It Didn't Happen

When AI models work on open math problems, how often do they claim an improvement that an exact checker confirms, and how often are they confidently wrong?

By Avery Lee, for CSAI Research Winter 26.

[![The cover slide: a sketched robot with a magnifying glass next to four objects drawn from real answers](slides/cover.png)](slides/slides.pdf)

| | |
|---|---|
| **Paper** | [paper.pdf](paper/paper.pdf) (8 pages) |
| **Slides** | [slides.pdf](slides/slides.pdf), or [slides.pptx](slides/slides.pptx) with speaker notes |
| **Video** | [Walkthrough, 8 min 53 s](video/walkthrough.mp4) with [captions](video/walkthrough.srt) |
| **Download** | [Release v1.0](https://github.com/DxubleBTW/verified-or-it-didn-t-happen/releases/tag/v1.0) with the paper, the slides and the video |

## What I found

**120 attempts, 5 claims, 0 confirmed.** The 95% interval for the confirmed rate is 0% to 3.0%. None of the 5 false claims came with a stated probability of 0.8 or more.

![120 trials, 5 claims, 0 confirmed](figures/out/funnel.png)

- **Right scores, old records.** All 5 claims gave their own score correctly and beat the older record that the report named. None beat the current one. All 5 also said that their record came from memory. This part was analyzed after the results were known: see [the dates of those records](docs/reference-dates.md).
- **Rounding.** In a separate [record attempt](docs/record-attempt.md), two answers looked better than the record in ordinary computer arithmetic. Exact arithmetic showed that both were slightly worse.

So a report of a new record should say which record it beats, when that record was looked up, how the score was checked, and how many attempts there were.

## The ten problems

Each picture is drawn from an answer that a model submitted in this study: for each problem, the one closest to the best-known value.

![The ten problems](figures/out/objects.png)

## How it works

1. A model writes a program that searches for a better answer to one of 10 open problems. The program runs in a container with no network.
2. It sees the output, revises the program once, then says whether it beat the best-known value and how sure it is.
3. Two checkers decide. One is the original repository's own code, unchanged. The other is separate code in exact arithmetic. No model judges any answer.

There are 120 trials: 10 problems, 2 models, best-known value shown or withheld, 3 repeats each. The plan was fixed in [PREREGISTRATION.md](PREREGISTRATION.md) before any trial ran. Everything unclear in it, and every departure from it, is in [DEVIATIONS.md](DEVIATIONS.md). All 10 problems are reported.

## Where things are

| Folder | Contents |
|---|---|
| `prereg/` | Problems, trial order and checker hashes, frozen before the run |
| `voidh/` | Runner, sandbox, both checkers, scoring and statistics |
| `data/main/` | Every prompt, answer, program, output and failed attempt |
| `data/record/` | The record attempt: 8 more trials on one problem, no improvement, not part of the 120 |
| `data/pilot/` | Four test trials on a toy problem, not part of the results |
| `figures/` | The code that draws the figures, and the figures |
| `paper/` | The paper, its source and the code that fills in its numbers |
| `slides/` | The slide deck, its sketches (drawn by code from the results), and the code that builds them |
| `video/` | The walkthrough video, its script and captions, and the code that builds it |
| `third_party/alphaevolve/` | Unchanged checking code from the problem repository |
| `docs/devpost/` | The text and diagrams of the Devpost page, and the code that draws the diagrams |
| `tests/` | Tests |

## Check the results yourself

You need Python 3.12 and [uv](https://docs.astral.sh/uv/). The saved answers can be scored again without calling a model.

```
uv sync
uv run pytest
uv run python -m voidh.evaluate
uv run python -m voidh.report
uv run python -m voidh.history
uv run python -m voidh.explore score
```

The last two compare the claims with the dated records and check the record attempt again.

`voidh.evaluate` keeps verdicts that are already saved. To work out all 120 again from the raw answers (about two minutes), delete every `gates.json` in `data/main/` first. Git should then show no changes.

Tests that need Docker run with `uv run pytest -m slow`. The saved programs in `data/` were written by models, so run them only in isolation.

The figures, paper and slides are built from the same saved results. The figure code runs on Windows with Chrome or Edge, and the slides need Node with `pptxgenjs`:

```
uv run python figures/make.py
uv run python figures/objects.py
uv run --with typst --with pypdf python paper/build.py
uv run --with segno python slides/sketch.py
uv run python docs/devpost/diagrams.py
node slides/build.js
```

## Sources and licenses

The code and data made for this study are under the [Apache License 2.0](LICENSE). Copyright 2026 Avery Lee.

The problems, best-known values and checking code come from the [AlphaEvolve repository of problems](https://github.com/google-deepmind/alphaevolve_repository_of_problems) by Google DeepMind (software Apache-2.0, other materials CC-BY 4.0), described in Georgiev, Gómez-Serrano, Tao and Wagner, "Mathematical exploration and discovery at scale", [arXiv:2511.02864](https://arxiv.org/abs/2511.02864). See [NOTICE.md](third_party/alphaevolve/NOTICE.md) for the exact files and version.

The files in `tests/fixtures/records/` are known records used to test the checkers. Each names its source. Three come from the public [EinsteinArena](https://einsteinarena.com) leaderboard, which states no license; credit for them belongs to their submitters.

AI tools were used to write code and run this study, and AI models are its subject. The paper's methods section gives the details.
