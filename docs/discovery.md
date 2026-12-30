# Exploring comparisons

The same plan drives [the Python engine](../atlas/discovery.py) and [its browser counterpart](../web/publicmath.js). Both run in memory on annual observations. A plan records the two country and field selections, year window, lag, coverage rule and any additional countries and fields in a scan.

## Mix & match

X can be any supported country and measure. Y can be another. A positive lag of two aligns X in 2019 with Y in 2021. Both must fit the requested window. The returned table retains both year columns and distinguishes observed values, absent rows, reported gaps and suppression. Only complete pairs enter associations. Direct differences use Y − X for identical indicators with matching definitions. Relative differences use 100 × (Y / X − 1) when X is positive. Different indicators retain independent units. No currencies, bases or denominators are converted.

## Find patterns

The scan examines each unique pair of up to six indicators within each country at lag zero. The lag explorer separately evaluates the chosen pair at every shift from −3 through +3 years. Inspect the actual matched years because changing a lag can change the sample. A lag outside the window has no eligible pairs.

**Available pairs** uses each comparison’s own complete years. **Strict coverage** requires every selected field in every selected country at both aligned dates. In mix mode the two selected observations suffice. The omitted count is the size of the eligible window less included pairs. The result’s `excluded` count isolates complete pairs removed by the strict rule.

Each retained year carries equal weight. Pearson r describes linear association and Spearman ρ compares ranks, assigning average ranks to ties. At least three paired years and variation on each axis are required. The approximate Fisher 95% interval assumes independent pairs, an assumption annual observations can violate. First differences pair X and Y changes only when adjacent included observations are exactly one calendar year apart. Gaps remain gaps.

**Score = |r| × coverage × stability.** Coverage is the included fraction of eligible years. Split the eligible X calendar at its midpoint, assigning any middle year to the earlier half. Scoring requires eight observations, at least four per half and estimable Pearson correlations in both halves and overall. When both halves agree with the overall direction, stability is the smaller absolute half correlation. Otherwise stability is zero. Identical observations compared with themselves remain unscored. The matrix preserves negative, weak and unsupported cases. A reversal flag marks a sign change between periods or between levels and annual changes. Differencing is an additional diagnostic outside the score.

**Example.** In the [pinned release](../data/indicators/manifest.json), compare Australian GDP per capita and population from 2000 to 2024. Across 25 annual levels r is 0.976, with a score of 0.932. Across 24 year-to-year changes r is −0.387. Long-run trends can produce a high score even when short-run changes move differently. The score ranks comparisons for review. It provides no test of statistical significance, causation or country performance. Before pursuing a hypothesis, specify one lag and comparison, check plausible common causes, and test on fresh data.

## Peer trajectories

For each indicator use the earliest and latest years observed for all selected countries, applying strict coverage if requested. For each country, calculate cumulative percentage change relative to its own positive starting value. Compare that change to the median of the **other** countries with valid changes. Show the range and count of those peers. The gap is the country’s change minus the median, in percentage points. Fewer than two shared years or fewer than two eligible peers leave the gap unavailable. A zero or negative starting value never triggers a replacement baseline.

Run `.venv/bin/python -m pytest -q tests/test_discovery.py tests/test_publicmath.py` in a development environment. Browser engine parity tests use Node and skip when it is unavailable.
