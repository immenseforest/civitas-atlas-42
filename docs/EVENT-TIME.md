# Event time · local descriptive comparisons

Choose **Event time** or open a record in **Law Library** and select **Compare years**. The panel keeps its own selections during the session. A new session starts with the 2021 Infrastructure Investment and Jobs Act, US GDP per capita, Canada and Australia, five years before and three after. If you pinned another marker in Data Studio before first opening Event time, it supplies the starting date. Choose **Compare years** to apply. Changing a field marks the form as a draft. The result and **Export applied ZIP** always refer to the displayed applied plan. A failed run leaves the previous comparison available.

## What enters the calculation

- One of the 25 pinned World Bank WDI annual series. The release covers 2000–2024 and 12 countries. National CPI and the separate Eurostat housing contract are excluded. A focal country and 1–4 distinct peers must be selected. Compare the same outcome in the same units across the entire window.
- One official US enactment or decision date from the eight pinned records, or a valid hypothetical date within the release. The official source page and document hash travel with the study. A calendar marker does not establish when a measure took effect, who was exposed or whether another country was unaffected. The focal country can be outside the US. No jurisdiction receives a treatment label.
- One to six annual bins on each side. For marker year T, bin k is calendar year T + k. The marker year stays in the table with raw observations but is excluded from all calculations. Annual measurements can combine months on either side of a date. The app uses the provider's annual labels without inferring survey or fiscal timing. Beyond-release years are marked separately.
- A year enters only when the focal country and every selected peer report a numeric value. An observed zero counts. A missing country excludes the entire year from both sides of that year's comparison. The peer set cannot silently shrink. The table shows omissions. No values are imputed and no substitute baseline is selected.

## Read the numbers

For each included year take the simple mean of the selected peers and subtract it from the focal value. This is the gap. A positive gap means a higher focal value. Each peer has equal weight regardless of population. A gap between two percentages is measured in percentage points. For indices use index points. The rebased column subtracts the gap at bin −1. If bin −1 is incomplete, the entire rebased column stays empty. Raw gaps can still be useful.

The period means weight each included year equally. The change is the after mean minus the before mean. With no complete years on either side, the change is unavailable. Unequal numbers of complete years can make results sensitive to which years coincide. Inspect annual rows and repeat with another defensible peer set or window.

The pretrend diagnostic fits a line to the common pre-marker gaps against the actual calendar years, with an intercept. It reports the slope in outcome units per year with at least three complete pre-years. Missing years retain their spacing. A slope near zero cannot prove parallel trends. The fixed placebo compares the average gaps at −2 and −1 with those at −5 and −4. It excludes the pretend marker at −3 and appears only if all four comparison bins are complete. The main marker year is always excluded. There is no search for a favorable date, p-value or causal estimate.

A US enactment in November 2021, for example, coincides with unusual pandemic-era economic conditions. Changing the comparison countries or period can change the observed movement. No counterfactual is identified by this design.

## Reproduce

The local endpoint `POST /api/v1/event-time` accepts the following JSON.

```json
{"focal":"USA","peers":["CAN"],"outcome":"NY.GDP.PCAP.KD","marker":"govinfo-117publ58","before":3,"after":2}
```

For a scenario, replace the marker field with `"hypothetical":"2019-02-01"`. The workbench uses the fixed parameterized snapshot query with external access disabled. It checks indicator, units, base, scale, dimensions, currency, geography convention, source hashes, release, annual keys and reporting status. The export route recomputes the applied plan and requires its exact study ID. Changes to the evidence, code or versions can require a fresh comparison.

Extract the study ZIP to an empty folder and run `python replay.py` with Python 3.12. The calculation uses the standard library. It checks the manifest ID and file digests, then recomputes the result from observations.json and compares it with result.json. annual.csv includes all requested calendar bins. Raw evidence is stored only for years within the release. Displayed results are rounded. Use the exported numbers for further arithmetic. The hashes detect accidental changes and do not prove authorship. Only run code from a trusted archive. Review WDI and document reuse rights before sharing.

## Verification and references

Run `python -m pytest -q tests/test_events.py tests/test_http.py::test_event_time_verified_official_marker_and_export` in the prepared development environment. The hand-computed fixture has pre gaps 0, 2, 4, 6, 8 and post gaps 20, 20, 20. It yields change 16, baseline 8, pre-slope 2 and placebo movement 6 despite a large marker-year outlier. NumPy checks the slope on irregular support. Run `python scripts/event_browser.py` for the local launcher, real marker, changed peer set, draft and error behavior, downloaded replay and mobile hypothetical checks.

World Bank DIME guidance on [event windows and identification](https://dimewiki.worldbank.org/Event_Study) and [comparison groups and equal trends](https://dimewiki.worldbank.org/Difference-in-Differences) informed the cautions. Direct page retrieval returned HTTP 403 during development. Indexed excerpts were available. This descriptive annual comparison does not implement a causal event-study estimator.

