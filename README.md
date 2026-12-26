# MLB Predictor

<img src="docs/assets/diamond-mlb.png" width="96" height="96" alt="Navy diamond with red baseball stitches and a rising curve of data points" />

**Diamond covers just the 26 regular-season meetings between the New York Yankees and Boston Red Sox in 2024 and 2025.** There are 13 games per season. Other matchups and postseason games are outside this archive.

Explore historical box scores, lineups, managers, ballparks and prior form. This repository has no live service, pregame predictions or published model performance. The archive runs locally. No public demo is available.

> The information used here was obtained free of charge from and is copyrighted by Retrosheet.  Interested parties may contact Retrosheet at "www.retrosheet.org".

## Run locally

From the repository root, run the following command with Python 3.11 or later. No packages or source ZIPs are required to browse.

```sh
python3 checks/serve.py
```

Open the local URL printed by the launcher in a modern browser with JavaScript enabled. The server checks the [standalone page](site/index.html) and serves it only on the local computer. Stop it with Ctrl+C.

- **September 14, 2025** at Fenway Park opens by default. Boston scored six in the first inning and won 6–4. Open Lineups to see the batting orders and starters Will Warren and Garrett Crochet.
- **July 5, 2024** at Yankee Stadium finished 5–3 to Boston in ten innings. Prior form shows Boston at 46–39 and New York at 54–34 through July 3. The Boston–Toronto game suspended on June 26 was still unfinished at that cutoff.
- **Keyboard navigation** starts with a shortcut to the active game details. The next shortcut reaches season selection. A game’s URL fragment preserves the game and view across reloads.

## Reading the numbers

Full season shows the final rivalry record. New York won 7–6 in 2024 and Boston won 9–4 in 2025. Prior form uses same-season results completed through two calendar days before each game. Current lineups, starters and umpires are historical observations. The logs do not establish when they were announced.

The [source notes](docs/SOURCES.md) explain the game identities, suspended games, cutoff and [input manifest](src/sources.json). The page contains a limited selection and summaries from [Retrosheet game logs](https://www.retrosheet.org/gamelogs/index.html). No raw archives or Chadwick datasets are bundled. Preserve the [required attribution](https://www.retrosheet.org/notice.txt) on reuse. No project-wide open-source license is granted.

## Verify the page

```sh
node --check src/app.js
python3 -m unittest -v test_archive.TestPage
python3 checks/verify.py site/index.html
```

See [validation and release status](docs/STATUS.md) for the full data replay, browser checks and manual publication decision. [Research principles](docs/RESEARCH.md) explain how future forecasts would be evaluated. [Corrections and contributions](CONTRIBUTING.md) are welcome.

Independent project. No affiliation with or endorsement by Major League Baseball, its teams or the data providers.
