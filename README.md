# When is the game really over?

**Big Ten women's basketball, 2025–26** · Boiler Up, Hammer Data Challenge 2027
By Shlok Ashish Sheth, Purdue University (Data Science and Applied Statistics, minor in Business Economics, 2027)

**Live visualization:** https://shlok1375.github.io/when-is-the-game-over/

![Thumbnail](thumbnail.png)

## The question

When is a basketball game actually decided, and who gets to see the close ones? Using ESPN's
play-by-play win probability for every 2025–26 game involving a Big Ten team (n = 413), with
the other 5,598 Division I games as a baseline, this project measures when each game was
effectively settled and how many minutes of genuine uncertainty fans got.

## Key findings

| | Conference | Non-conference | Other D-I |
|---|---|---|---|
| Decided before tip-off | 20.9% | **44.9%** | 20.4% |
| Still in doubt with 2:00 left | 22.6% | 15.7% | 23.5% |
| Toss-up minutes per game | 9.9 | 7.0 | 11.0 |

- Pregame odds forecast the drama: games with a favorite under 80% averaged 18.3 toss-up
  minutes; games over 90% averaged 0.8.
- TV games averaged 11.3 toss-up minutes against 6.1 for streaming-only games. Filling the same
  147 TV slots by pregame odds would have raised that to 18.0 (+59%). The season's most dramatic
  game (Penn State 85, Purdue 82, OT) streamed only on B1G+.

## Definitions

- **Decided:** the last game-clock moment at which the eventual loser's win probability was
  at least 10%. If it never was, the game counts as decided before tip-off.
- **Toss-up minutes:** game-clock time, weighted by the time between plays, when the eventual
  winner's win probability was between 25% and 75%.
- **TV vs. streaming:** from the `broadcast` field. Linear networks and cable channels count as
  TV; B1G+, ESPN+, Peacock and conference streaming services count as streaming-only.

## Reproduce

The data is not included (download it from the official BTAA Box folder).

```bash
pip install -r requirements.txt
python analysis/pipeline.py --data /path/to/btaa_files --season 2026   # prints the tables above
python analysis/robustness.py site/data.json                            # 5/10/20% and 35-65 band checks
```

`pipeline.py` reads `play_by_play.parquet` and `games.parquet`, computes the decision minute,
toss-up minutes and a half-minute win-probability trace for every game, and classifies
broadcasts. `robustness.py` re-runs the headline comparison at other thresholds: at every
cutoff tested, non-conference games come out far less competitive than everything else.

## Built with

Python (DuckDB, pandas, NumPy) for analysis; D3.js for the interactive graphics; Roboto Serif
and Libre Franklin. AI coding assistants were used to speed up development; every number was
checked against the official data.

## Data

2027 BTAA Love Data Week NCAA Women's Basketball Data Set (ESPN data processed by the
SportsDataverse wehoop project). Win probability is ESPN's model estimate, not ground truth.
Findings are associations from one season, not causal claims.
