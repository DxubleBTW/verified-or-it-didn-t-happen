<img src="assets/icon.svg" width="64" height="64" alt="">

# Verified or It Didn't Happen

When AI models work on open maths problems, how often do they claim an improvement that an exact checker confirms, and how often are they confidently wrong?

By Avery Lee, for CSAI Research Winter 26.

**Result:** in 120 trials the models claimed 5 improvements and the checkers confirmed none. The 95% interval for the confirmed rate is 0% to 3.0%. None of the 5 false claims was made with a confidence of 0.8 or more. All 5 came from trials where the best-known value was withheld, and each report named an older record. See [the dates of those records](docs/reference-dates.md) (exploratory).

**Status:** the main run and one extra [record attempt](docs/record-attempt.md) are finished. The [paper](paper/paper.pdf) and [slides](slides/slides.pptx) are nearly final.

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
| `slides/` | The slide deck and the code that builds it from the results |
| `video/` | A draft walkthrough video, its script and captions, and the code that builds it |
| `third_party/alphaevolve/` | Unchanged checking code from the problem repository |
| `tests/` | Tests |

## Check the results yourself

You need Python 3.12 and [uv](https://docs.astral.sh/uv/). The saved answers can be scored again without calling a model.

```
uv sync
uv run pytest
uv run python -m voidh.evaluate
uv run python -m voidh.report
```

`voidh.evaluate` keeps verdicts that are already saved. To work out all 120 again from the raw answers (about two minutes), delete every `gates.json` in `data/main/` first. Git should then show no changes.

Tests that need Docker run with `uv run pytest -m slow`.

## Sources and licences

The code and data made for this study are under the [Apache License 2.0](LICENSE). Copyright 2026 Avery Lee.

The problems, best-known values and checking code come from the [AlphaEvolve repository of problems](https://github.com/google-deepmind/alphaevolve_repository_of_problems) by Google DeepMind (software Apache-2.0, other materials CC-BY 4.0), described in Georgiev, Gómez-Serrano, Tao and Wagner, "Mathematical exploration and discovery at scale", [arXiv:2511.02864](https://arxiv.org/abs/2511.02864). See [NOTICE.md](third_party/alphaevolve/NOTICE.md) for the exact files and version.

The files in `tests/fixtures/records/` are known records used to test the checkers. Each names its source. Three come from the public [EinsteinArena](https://einsteinarena.com) leaderboard, which states no licence; credit for them belongs to their submitters.

AI tools were used to write code and run this study, and AI models are its subject. The paper's methods section gives the details.
