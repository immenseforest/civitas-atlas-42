# Reading a comparison

## Why coverage matters

Choose Canada, Australia and the United States, 2000–2024, with GDP per capita in constant 2015 US dollars on X and the Gini index on Y. Set lag to zero. Switch between all available pairs and common years. These checks use the [bundled WDI GDP series](../data/indicators/b67935958bdba8ab3bbb32a2fdfa07bb9c8f4294140612f67fb32764c20553e5.json) and [Gini observations](../data/indicators/11aa72c828441fc184dea357610cec0831c675a3b3b62cfde2d7e390e1bc09d5.json). The [capture manifest](../data/indicators/manifest.json) records the exact requests and dates.

| Year selection | Included out of 75 | Coverage | Pearson r | Spearman ρ |
| --- | ---: | ---: | ---: | ---: |
| All available pairs | 57 | 76% | 0.709 | 0.695 |
| Common years | 27 | 36% | 0.530 | 0.564 |

The first comparison includes 25 US years, 23 Canadian years and nine Australian years. The second gives each country the same nine years. Simply changing the mix changes the apparent relationship. Omitting the US from the original 57 observations lowers Pearson r to 0.275. These estimates describe the sample. They cannot show that GDP changes cause inequality, nor can country averages establish how individual households fared.

## Pairing and units

- The analysis accepts one annual observation per series, country and year. Duplicate keys stop the run. Select one release and dimension slice before analysis.
- Within a series, supplied units, scale, base, currency, purchasing-power vintage, price basis, dimensions, denominator, source, welfare concept and survey method must agree. Conflicting explicit geographic vintages within a country stop the join. A provider label such as “as reported” leaves historical comparability uncertain.
- The axes keep their own units. The engine never adds series together or converts prices or currencies. GDP per capita at constant US dollars and GDP per capita at purchasing-power parity answer different questions. The [World Bank Gini index](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SI.POV.GINI) runs from 0 to 100. Verify income versus consumption, market versus disposable income and survey methodology before interpreting differences. A numeric range check alone cannot detect an incorrectly labelled 0–1 series.
- For lag L, pair X at t with Y at t + L. Both years must fit the window. At +2 over 2019–2023, X spans 2019–2021 and Y spans 2021–2023.
- `total` counts every eligible country-year. `available` counts complete pairs. `n` counts pairs retained for associations. Coverage equals n / total. The pair table records observed zero, missing, suppressed and absent values separately, without imputation. `paired` indicates completeness and `included` indicates selection.
- In all-years mode, each univariate profile uses its own observations, including those without a partner. Common-years mode restricts every summary to dates with complete pairs in all selected jurisdictions. Including a Canada-only measure with other countries can leave no common years.

## Calculations

Each retained observation has equal weight. Profiles report sample standard deviation, arithmetic mean, median and range. First and last refer to the earliest and latest observed years for the axis. Pooled endpoints are arithmetic means across countries observed that year. The endpoint percent change is omitted if the countries differ, if the years coincide or if the initial value is nonpositive.

Growth is 100 × (current / previous − 1) for consecutive eligible years with a positive base. A rise from 4% to 5% is 25% relative growth and one percentage point. The engine never bridges a gap for year-over-year growth.

- [Pearson r](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html) measures linear association. [Spearman ρ](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html) uses within-sample average ranks for ties. Both require at least three complete pairs and meaningful variation on both axes.
- The illustrative 95% Pearson interval uses Fisher's z transformation for n ≥ 4. The pooled Spearman interval uses the 2.5th and 97.5th percentiles of 999 [paired bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) resamples for 10–2,000 pairs, sorted before drawing with NumPy seed 7241. Fewer than 95% valid draws or a degenerate interval yields no interval. Near-perfect coefficients also suppress the corresponding intervals.
- Both intervals assume independent pairs. Fisher's approximation additionally assumes an approximately bivariate normal sample. Repeated country observations and shared time trends can make intervals much too narrow. Treat these as exploratory diagnostics. Searching across many indicators or lags increases the chance of striking results by coincidence. Atlas does not assign significance, test a family of hypotheses or correct for multiple comparisons.
- Leave-one-country-out results hold the original inclusion mask fixed. A large change in r signals sensitivity to sample composition.
- The optional panel estimate fits unweighted ordinary least squares, Y(i,t+L) = country(i) + year(t) + β X(i,t) + error(i,t). The engine [projects both series onto country and year indicators](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html), then fits the slope between residuals. The slope has units of Y per X. Partial R² measures the share of remaining Y variation explained by X. The model requires two or more countries, three or more years, a full-rank design, residual variation in each axis and at least three residual degrees of freedom. The local calculation caps this fit at 2,000 observations and 128 combined countries and years. No clustered standard errors are estimated.

Legal event markers give chronology only. No treatment assignment, counterfactual, pretrend or placebo test is implied. A causal event study requires a separate research design.

## Verify

Run `.venv/bin/python -m pytest -q tests/test_analysis.py` from the project root. Tests cover SciPy parity, missingness, lag direction, numerical limits, metadata changes, bootstrap reproducibility and recovery of a known slope in an unbalanced simulated panel.
