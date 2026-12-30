# Reading and verifying the indicator release

The offline release contains **7,525 annual records across 26 indicators, including 518 explicit nulls**, for calendar years 2000–2024. The [manifest](../data/indicators/manifest.json) identifies each official observation response and its corresponding definition, query, retrieval timestamp and SHA-256. The content-addressed JSON and ZIP files contain the original HTTP entity bytes after transfer decompression. The loader validates both the data and the metadata before analysis.

The sample includes the three requested comparators, the rest of the G7 and five further comparators from Europe and the Pacific. It is a convenience sample for demonstrating data availability. It does not measure democratic quality. The 12 country codes are CAN, AUS, USA, GBR, NZL, FRA, DEU, JPN, SWE, NOR, NLD and KOR. The interface lets the researcher select a subset. The analytical table excludes regions, aggregates and subnational areas. Full publisher archives can include other economies and years. Country boundaries follow each producer's definitions. WDI does not provide a harmonized boundary vintage here. Do not assume historical boundaries are equivalent solely because ISO3 codes match.

## Coverage you can reproduce

The final column counts years in which **all three** requested countries have observations. With real GDP per capita as the first measure, no lag, Canada, Australia and the United States selected, compare 57 country-years available for Gini with the 27 country-years retained under strict common coverage. Australia's nine surveys limit the common sample. New Zealand has no Gini observations in this particular release. A missing survey year is unknown.

| Indicator and official reference | Unit | Reported / expected | CAN | AUS | USA | Years shared by all three |
|---|---|---:|---:|---:|---:|---:|
| [NY.GDP.PCAP.KD](https://data.worldbank.org/indicator/NY.GDP.PCAP.KD) GDP per capita | constant 2015 US dollars | 300 / 300 | 25 | 25 | 25 | 25 |
| [SI.POV.GINI](https://data.worldbank.org/indicator/SI.POV.GINI) Gini | 0–100 | 214 / 300 | 23 | 9 | 25 | 9 |
| [SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL) Population | persons | 300 / 300 | 25 | 25 | 25 | 25 |
| [SE.XPD.TOTL.GD.ZS](https://data.worldbank.org/indicator/SE.XPD.TOTL.GD.ZS) Government education expenditure | % of GDP | 190 / 300 | 19 | 2 | 8 | 1 |
| [SE.TER.ENRR](https://data.worldbank.org/indicator/SE.TER.ENRR) Gross tertiary enrollment | % | 225 / 300 | 20 | 10 | 12 | 9 |
| [SP.DYN.LE00.IN](https://data.worldbank.org/indicator/SP.DYN.LE00.IN) Life expectancy at birth | years | 300 / 300 | 25 | 25 | 25 | 25 |
| [NY.GDP.MKTP.KD](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD) Real GDP | constant 2015 US dollars | 300 / 300 | 25 | 25 | 25 | 25 |
| [v41693271](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000501) All-items consumer price index | 2002 = 100 | 25 / 25 | 25 | — | — | — |
| [SP.POP.65UP.TO.ZS](https://data.worldbank.org/indicator/SP.POP.65UP.TO.ZS) Population aged 65+ | % of population | 300 / 300 | 25 | 25 | 25 | 25 |
| [SH.XPD.CHEX.GD.ZS](https://data.worldbank.org/indicator/SH.XPD.CHEX.GD.ZS) Health spending | % of GDP | 296 / 300 | 25 | 24 | 24 | 24 |
| [SL.UEM.1524.ZS](https://data.worldbank.org/indicator/SL.UEM.1524.ZS) Youth unemployment | % of labour force, 15–24 | 300 / 300 | 25 | 25 | 25 | 25 |
| [SL.UEM.NEET.ZS](https://data.worldbank.org/indicator/SL.UEM.NEET.ZS) Youth outside work and education | % of youth | 247 / 300 | 25 | 16 | 25 | 16 |
| [IT.NET.USER.ZS](https://data.worldbank.org/indicator/IT.NET.USER.ZS) Internet use | % of population | 297 / 300 | 25 | 22 | 25 | 22 |
| [EG.FEC.RNEW.ZS](https://data.worldbank.org/indicator/EG.FEC.RNEW.ZS) Renewable energy share | % of final energy | 264 / 300 | 22 | 22 | 22 | 22 |
| [GB.XPD.RSDV.GD.ZS](https://data.worldbank.org/indicator/GB.XPD.RSDV.GD.ZS) R&D spending | % of GDP | 262 / 300 | 25 | 12 | 24 | 12 |
| [EN.ATM.PM25.MC.M3](https://data.worldbank.org/indicator/EN.ATM.PM25.MC.M3) PM2.5 exposure | µg/m³ | 288 / 300 | 24 | 24 | 24 | 24 |
| [NV.IND.MANF.ZS](https://data.worldbank.org/indicator/NV.IND.MANF.ZS) Manufacturing value added | % of GDP | 297 / 300 | 23 | 25 | 25 | 23 |
| [TM.VAL.FOOD.ZS.UN](https://data.worldbank.org/indicator/TM.VAL.FOOD.ZS.UN) Food imports | % of merchandise imports | 300 / 300 | 25 | 25 | 25 | 25 |
| [SG.GEN.PARL.ZS](https://data.worldbank.org/indicator/SG.GEN.PARL.ZS) Women in parliament | % of seats | 297 / 300 | 24 | 24 | 24 | 23 |
| [ER.H2O.FWST.ZS](https://data.worldbank.org/indicator/ER.H2O.FWST.ZS) Water stress | % of available freshwater | 276 / 300 | 23 | 23 | 23 | 23 |
| [IT.NET.BBND.P2](https://data.worldbank.org/indicator/IT.NET.BBND.P2) Fixed broadband | subscriptions per 100 people | 296 / 300 | 25 | 23 | 25 | 23 |
| [EN.GHG.ALL.PC.CE.AR5](https://data.worldbank.org/indicator/EN.GHG.ALL.PC.CE.AR5) GHG emissions per capita | t CO₂e per person | 300 / 300 | 25 | 25 | 25 | 25 |
| [SM.POP.NETM](https://data.worldbank.org/indicator/SM.POP.NETM) Net migration | people | 300 / 300 | 25 | 25 | 25 | 25 |
| [FS.AST.PRVT.GD.ZS](https://data.worldbank.org/indicator/FS.AST.PRVT.GD.ZS) Private sector credit | % of GDP | 265 / 300 | 9 | 25 | 25 | 9 |
| [SH.H2O.SMDW.ZS](https://data.worldbank.org/indicator/SH.H2O.SMDW.ZS) Safely managed drinking water | % of population | 268 / 300 | 25 | 0 | 20 | 0 |
| [SL.TLF.CACT.FE.ZS](https://data.worldbank.org/indicator/SL.TLF.CACT.FE.ZS) Female labour participation | % of women aged 15+ | 300 / 300 | 25 | 25 | 25 | 25 |

Annual data were retrieved on 2026-12-30 UTC. The WDI responses identify 2026-12-16 as the database update. Statistics Canada returns release times for each observation, which can differ from a table update. For example, the 2024 Canadian CPI is 160.9 and its source release is 2025-01-21T08:30. No more recent observations are implied by the date of retrieval. A live query can return later revisions.

## How to interpret the measures

- Constant-price GDP reflects production at 2015 prices and is not purchasing-power adjusted. Check the distinction between total and per-capita levels before comparing countries. Use the [World Bank ICP FAQ](https://www.worldbank.org/en/programs/icp/faq) for PPP methodology.
- Gini is expressed in points from 0 to 100. Income or consumption, the treatment of taxes and transfers, and the design of household surveys may differ. This extract does not resolve those differences. Review the [Poverty and Inequality Platform](https://pip.worldbank.org/) before making substantive comparisons.
- Education spending identifies a share of GDP. Gross tertiary enrollment includes all enrolled ages relative to the official age group, so percentages above 100 can be legitimate. Neither measure quantifies educational quality. In this release only 2022 has education spending for all three example countries.
- The Canadian consumer price index is an annual average level. Inflation over one year is its percentage change from the previous annual average. Statistics Canada identifies the Canada, all-items slice as coordinate 2.2, DGUID 2021A000011124. The [full table CSV](https://www150.statcan.gc.ca/n1/tbl/csv/18100005-eng.zip) documents that mapping. This series applies only to Canada.

- **Population aged 65+**. Share of all residents aged 65 or older. Age structure alone does not measure economic dependency.
- **Health spending**. Current consumption of health goods and services excludes capital investment. GDP changes can move the ratio.
- **Youth unemployment**. Modeled ILO estimates. The denominator covers youth in the labour force. Students outside the labour force are excluded.
- **Youth outside work and education**. Youth neither employed nor in education or training (NEET). Includes economically inactive youth. Check national survey definitions.
- **Internet use**. Use from any location during the last three months. Access, speed and affordability are separate measures.
- **Renewable energy share**. Covers renewable sources in total final energy use across sectors. This is broader than electricity generation.
- **R&D spending**. Domestic research and development expenditure includes capital and current costs across sectors. Funding and outcomes can differ.
- **PM2.5 exposure**. Annual mean population-weighted ambient exposure. National estimates can hide local pollution hotspots.
- **Manufacturing value added**. Manufacturing output less intermediate inputs as a share of GDP. Check industry classifications across releases.
- **Food imports**. Measures the share of merchandise import value classified as food. Price changes can affect the share independently of volume.
- **Women in parliament**. Seats held by women in the single or lower chamber. Electoral timing and chamber design affect comparisons.
- **Water stress**. Freshwater withdrawals relative to renewable water after environmental flow needs. Values may exceed 100%. National averages hide regional stress.
- **Fixed broadband**. Counts subscriptions, including shared or business connections. This is distinct from the share of households connected.
- **GHG emissions per capita**. Excludes land use, land-use change and forestry. Uses AR5 global warming potentials. Avoid comparisons across accounting conventions.
- **Net migration**. Immigrants less emigrants over the period. Negative values indicate net outflow. Percentage changes near zero can be misleading.
- **Private sector credit**. Credit supplied by financial corporations. Institutional coverage differs by country and can include some public enterprises.
- **Safely managed drinking water**. Improved source on premises, available when needed and free from specified contamination. Estimates can mask local gaps.
- **Female labour participation**. Modeled ILO estimate of labour force participation, including those seeking work. Unpaid work can be undercounted.

## Reproduce or refresh

From the project root, in the installed environment, verify the bundled data and run the offline source tests.

```sh
.venv/bin/python -m atlas.sources
.venv/bin/python -m pytest -q tests/test_sources.py
```

The following opt-in commands contact the official providers. The smoke test requests GDP per capita, Canadian CPI and a public Canadian catalogue search for population. Rebuilding captures the same geographical and temporal scope from the current source versions into a **new** directory. An existing path is refused. Rebuilds can differ from the pinned release as providers issue revisions. Compare the new manifest, definitions, terms, dates and count changes before adopting any replacement.

```sh
CIVITAS_LIVE=1 .venv/bin/python -m pytest -q tests/test_sources.py
.venv/bin/python -m atlas.sources --rebuild .atlas/new-release
```

The loader in [atlas/sources.py](../atlas/sources.py) uses three fixed services.

1. The [World Bank Indicators API v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581) returns WDI source 2 definitions and observations. The original seven WDI indicators use JSON. Each JSON request covers one approved series and at most 12 countries × 81 years, or 972 observations. The 1,000-row page holds the whole request. The adapter rejects an incomplete or unexpectedly paginated response. The additional 18 indicators use the official WDI CSV download endpoint because narrow queries sometimes time out. Each source archive holds one global indicator. The parser reads its data member in memory with a 2 MB cap, checks the publisher, date, code, definition, countries and annual headers, then selects the requested years and countries. No files are extracted. The original seven WDI and Canadian series retain their previous data and metadata digests.
2. [Statistics Canada WDS](https://www.statcan.gc.ca/en/developers/wds/user-guide) uses the documented read-only POST to getSeriesInfoFromVector and a GET to getDataFromVectorByReferencePeriodRange. The adapter checks the table, coordinate, vector, measure, scale and frequency. Confidential and non-publishable observations are excluded from calculations. The endpoint can be temporarily unavailable during updates.
3. [Open Government Canada's CKAN catalogue](https://open.canada.ca/en/access-our-application-programming-interface-api?wbdisable=true) receives the explicit keyword search via GET. Use only public search terms. Ten records are requested per call. The adapter accepts an optional offset, strips markup, discards private records and constructs official URLs from record IDs. It does not download dataset resources or store search terms in the source cache. Resource permissions vary by publisher.

The shared adapter caps response bodies at 1 MB and spaces request starts by at least 200 ms per process. It disables redirects. One retry is available on transport failures and selected transient responses. A long Retry-After returns control to the researcher instead of retrying early. A bounded, process-local HTTP cache revalidates using ETag or Last-Modified when available. Live failures never cause a bundled response to be labeled live. New units, missing required fields or conflicting keys stop import. Rows carry source-native status, definition hash, raw data hash and query URL. Checksums record equality of bytes, not independent authentication of a publisher.

## Data credit and reuse

The World Bank, World Development Indicators. On 2026-12-30 all 25 WDI series identified annual periodicity and CC BY-4.0 in their source 2 metadata. Verify each code using the [metadata endpoint](https://api.worldbank.org/v2/sources/2/series/SP.POP.65UP.TO.ZS/metadata?format=json), replacing the code with the relevant series ID and checking the License_Type and License_URL fields. Preserve the World Bank terms and credit all underlying producers. The local public build script uses an explicit list of these 25 indicators. It excludes Statistics Canada and legal records. Its snapshot digest covers only the published rows, encoded as compact UTF-8 JSON with sorted keys and rows ordered by series, country and year.

Contributors include national statistical offices and central banks, OECD and World Bank staff for GDP, World Bank Poverty and Inequality Platform and its survey providers for Gini, UNESCO Institute for Statistics for education, and UN, Eurostat and national statistical agencies for demography. Individual metadata responses identify the producers. The data were filtered by year, country and indicator, with labels and column names standardized. Keep the [World Bank terms](https://data.worldbank.org/summary-terms-of-use) with any permitted extract. These terms include attribution requirements, additional conditions and possible indicator-specific exceptions to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Source: Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, 2000–2024. Reproduced and distributed on an "as is" basis with the permission of Statistics Canada.

Adapted from Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, 2000–2024. This does not constitute an endorsement by Statistics Canada of this product.

Retain the appropriate acknowledgment and review the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence) before sharing. Do not attempt to identify individuals, businesses or organizations through data linkage.
