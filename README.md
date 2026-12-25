# MLB Predictor

<img src="docs/assets/diamond-mlb.png" width="96" height="96" alt="Navy diamond with red baseball stitches and a rising curve of data points" />

How well can we estimate each team's chance of winning a Major League Baseball game using only information available before first pitch?

**Research prototype · documentation only.** This repository describes the evaluation plan. It contains no runnable model, dataset, live predictions or published performance results.

**No public demo is available.** The GitHub Pages link in the repository's About section returned HTTP 404 on 25 December 2026.

## Project scope

The plan is to compare simple baselines with team-strength models on the same historical games. One way to check calibration is to ask how often teams win when the model gives them a 60% chance.

An unpublished interface prototype uses 32 invented games to illustrate schedules and scorekeeping. It assigns example probabilities by fixture order. No Elo model generates those numbers, and the examples provide no evidence of predictive accuracy.

## Research standards

- Freeze inputs at the prediction cutoff and keep outcomes separate. Preserve each timestamped prediction before joining results.
- Separate training, development, and retrospective evaluation periods. Document any previously observed evaluation data.
- Compare candidate models with simple baselines on the same eligible games.
- Report probability quality alongside hard-pick accuracy, including denominators, exclusions, and abstentions.
- Record source versions, transformations, assumptions about result availability, and reproducibility limits.

See [Research approach](docs/RESEARCH.md) for the evaluation principles and [Publication status](docs/STATUS.md) for the public release boundaries.

## Availability

There is nothing to install or run in this release. The historical replay depends on private evaluation files and environment-specific tools. Publishing a reproducible benchmark requires a portable setup, a review of data rights and independent validation. This project provides no betting recommendations or profitability claims.

## Repository layout

```text
README.md          Project overview and availability
CONTRIBUTING.md    Documentation feedback and research proposals
docs/RESEARCH.md   Evaluation and reporting principles
docs/STATUS.md     Release contents and publication requirements
```

## Data sources and rights

Historical research has considered [Retrosheet game logs](https://www.retrosheet.org/gamelogs/index.html) and [Chadwick Baseball Bureau's retrosplits](https://github.com/chadwickbureau/retrosplits). These links identify external resources; this release redistributes none of their datasets or source files.

The retrosplits publisher declares ODbL 1.0 for its database and DbCL 1.0 for individual contents, with underlying Retrosheet attribution. Each source has its own terms and provenance requirements; inclusion in historical research does not transfer those rights to this repository. Consult the publishers' current notices before using their material.

No open-source license grant is included in this initial release. Third-party materials remain subject to their respective terms.

## Feedback

Documentation corrections and methodological questions are welcome through GitHub issues. Please describe the relevant assumption or passage and provide a public reference where possible. See [Contributing](CONTRIBUTING.md) before proposing additions.

This is an independent research project and is not affiliated with or endorsed by Major League Baseball, Retrosheet, or Chadwick Baseball Bureau.
