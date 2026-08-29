# Premier League form curves

Twenty seasons of the Premier League — 2006/07 through 2025/26, 7,600 matches, 44 clubs —
as two stacked charts on one shared time axis, redrawn every week.

**[Open the chart](https://jaal.github.io/pl-form-curves/)** · single self-contained HTML file, no build step to view it.

## What the two panels show

**Points per game** — each club's form: points won over its last *W* completed matches,
where *W* is 6, 10 or 19 (half a season) depending on the window you pick. 3.0 means every
game in the window won, 1.0 means every one drawn. This is form, not the table.

**League position** — 1st at the top, in two lines per club:

| line | what it is |
|---|---|
| thin | the club's place in the **live table** after its most recent matchday |
| bold | that position **averaged over the same window**, which is the trend under the noise |

The live table is recomputed from the results themselves, matchday by matchday, ranked on
points, then goal difference, then goals scored. The first weeks of a season are noisy by
nature — one game in, a club can sit 3rd or 18th — and the averaged line is what smooths
that away.

## Reading the chart

- Up to **six clubs** carry colour at a time; the other 38 stay in the background as grey
  ghost lines, so a club is always read against the league rather than against nothing.
- **Window** (6 / 10 / 19 matches) sets how much smoothing both panels get.
- **Span** (20 / 10 / 5 seasons) zooms the time axis — twenty seasons on one screen is a
  hedge; five seasons is where individual runs become legible.
- **Presets**: the big six, the six clubs that won the title in this period (Man United,
  Chelsea, Man City, Leicester, Liverpool, Arsenal), and the risers.
- A shared crosshair reports, for every selected club at that week: points per game, live
  position, and average position.
- A club's line **breaks** once it has gone 21 days without a top-flight fixture — the
  summer break, the 2020 shutdown, and any season spent outside the division. The form
  window itself carries across a break, so an August reading still holds the tail of the
  previous season.

## Rebuild

```sh
python3 build.py
```

Standard library only, no dependencies. It downloads one CSV per season from
football-data.co.uk into `data/raw/` (cached — a second run is offline), derives per club
every match as date + points + live table position, writes `data/pl.json`, and injects that
JSON into `page.template.html` to produce the two output pages.

To add next season, append its code to `SEASONS` in `build.py` and run it again.

## Files

| path | |
|---|---|
| `index.html` | the chart, standalone — open it in a browser or serve it from Pages |
| `artifact.html` | the same page without `<html>`/`<head>`, for publishing as a Claude Artifact |
| `page.template.html` | the source page; `__DATA__` is where the JSON goes |
| `build.py` | download → derive → inject |
| `data/pl.json` | the derived data (~150 KB): per club, match dates, points, positions |
| `data/raw/` | downloaded season CSVs (gitignored) |

Both HTML files are generated — edit `page.template.html` and rerun `build.py`.

## Notes on the design

Colours come from a categorical palette validated for colour-vision deficiency: at most six
series on screen, assigned in fixed order and never cycled, each also carrying a direct
end-of-line label so identity never rests on colour alone. Both panels share one time axis
and each keeps its own vertical scale — no dual-axis charts. The table view under the chart
carries every club's twenty-season totals, mean position, and best and worst ten-game runs.

## Data

Match results from [football-data.co.uk](https://www.football-data.co.uk/englandm.php),
free for personal use. Everything in `data/pl.json` is derived from those results; nothing
here is scraped from a paid feed. Code is MIT-licensed (see `LICENSE`); the underlying
results data remains football-data.co.uk's.
