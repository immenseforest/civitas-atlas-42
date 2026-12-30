# Housing cost overburden in four European countries

This separate local panel uses [Eurostat EU-SILC, dataset ilc_lvho07a](https://doi.org/10.2908/ILC_LVHO07A). It leaves the standard 26-indicator catalogue and the static WDI edition unchanged.

## What the percentage means

For each country, Eurostat estimates the share of people in private households whose housing expenses exceed 40% of household disposable income. Both sides of the comparison are net of housing allowances. A household exactly at the threshold is excluded from the numerator. Germany's 12.0% in 2024 means about 12 in 100 people met the criterion. It does not measure the average fraction of income spent on housing. See [Eurostat’s definition](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Housing_cost_overburden_rate).

The denominator includes residents of private households across all age, sex and poverty groups. Institutional and collective households fall outside the survey target. The income reference period generally precedes the survey year by one calendar year. Preserve the published year when reproducing the table and review timing before relating results to economic events. [EU-SILC coverage and reference periods](https://ec.europa.eu/eurostat/en/web/income-and-living-conditions/information-data) and [survey quality metadata](https://ec.europa.eu/eurostat/cache/metadata/en/ilc_sieusilc.htm) explain the limitations.

## Pinned release

| Country | Eurostat / ISO3 | Values in 2015–2024 | 2024 | Publisher-marked breaks |
|---|---|---:|---:|---|
| Germany | DE / DEU | 10 | 12.0% | 2020, 2023 |
| France | FR / FRA | 9 | 7.0% | 2020, 2022 |
| Netherlands | NL / NLD | 10 | 6.9% | 2016 |
| Sweden | SE / SWE | 10 | 10.6% | None flagged |

The pinned response contains 39 published values in 40 country-years. Its sparse JSON omits France in 2021. The panel keeps the gap. Five observations carry the Eurostat flag `b`. Use care when comparing across a break. For example, Germany’s reported decline from 2019 to 2020 coincides with a break. Its magnitude alone cannot identify an improvement or an effect of policy. Flag meanings follow [Eurostat’s observation and confidentiality conventions](https://ec.europa.eu/eurostat/en/web/main/data/database).

The fixed [API Statistics](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/api-statistics) query specifies annual percentages (`freq=A`, `unit=PC`), all poverty thresholds (`rskpovth=TOTAL`), all ages (`age=TOTAL`) and both sexes combined (`sex=T`). Repeated geography and time filters request exactly the countries and years above. The [manifest](../data/eurostat/manifest.json) records the full query, UTC retrieval and original JSON-stat 2.0 digest. Eurostat marked the dataset updated on 8 December 2026. Retrieval was on 30 December 2026. The 2024 endpoint is a study choice, not an assertion about the latest available year.

## Replay and revision checks

Run from the project root after installing the locked environment.

```sh
.venv/bin/python -c 'from atlas import eurostat as e; print(e.rows()["metadata"])'
.venv/bin/python -m pytest -q tests/test_eurostat.py
CIVITAS_LIVE=1 .venv/bin/python -m pytest -q tests/test_eurostat.py
```

The last command makes an opt-in request to the official public source. The module accepts no arbitrary URL, identifiers or search text. The shared HTTP client caps the response at 1 MB, blocks redirects and bounds retries. The decoder checks the source, dimensions, category indices, labels, percentages and flags before exposing results. Reordering object members cannot shift the year assignments. Ambiguous duplicate fields, unknown flags, altered bytes or unreviewed dimensions stop import.

- `eurostat.rows()` validates the original local bytes and returns `metadata` and `rows` without accessing the network.
- `eurostat.live()` checks the same official slice and returns a new result marked live. Failure leaves the bundle intact. Keep revisions separate when the hash changes. A hash change can also reflect serialization or metadata changes, so compare individual cells and flags.
- `eurostat.evidence(sha256)` returns the original response bytes for the pinned digest or one of the four most recent distinct live results in this process. Save live evidence before closing the app if it is needed later. The connector itself keeps no persistent live cache.

## Attribution

Source: Eurostat, [ilc_lvho07a](https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table?lang=en), accessed 30 December 2026. Selected four countries and ten years, remapped geographic identifiers and reformatted sparse observations. Retain attribution and review the [Eurostat reuse conditions and exceptions](https://ec.europa.eu/eurostat/help/copyright-notice) before sharing a derivative. These are published country-level estimates. The source does not provide individual records here.
