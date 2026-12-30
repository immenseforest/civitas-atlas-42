# civitas-atlas-42

**Public browser demo:** [Launch civitas-atlas-42](https://civitas-atlas-42.indigopeace16.chatgpt.site) · **Current status:** verified beta (native source v0.2.0).

The hosted demo is a separate browser-only WDI snapshot (25 indicators, 12 countries); native-only features include additional source panels, local legal search, event-time analysis, saved investigations, replay exports, and the deterministic research planner. No hosted Python service, private research records, or user accounts are required. The native studio is intended for a single user on loopback.

**Start here:** [Windows 11 launch](WINDOWS.md) · [Five-minute guide](docs/FIRST-FIVE-MINUTES.md) · [Release evidence](docs/RELEASE-QUALITY.md) · [Data and third-party notices](NOTICE.md).

A local, single-user research studio for comparing official annual indicators, identifying gaps and tracing a legal event back to the exact source page.

[Search the UK legislation sample](docs/UK-RETRIEVAL.md)

[Explore a dated marker](docs/EVENT-TIME.md)

[Check coverage and trace a result](docs/QUALITY.md)

[Start your first five-minute investigation](docs/FIRST-FIVE-MINUTES.md)

[Data coverage](docs/sources.md) · [Legal evidence](docs/law.md) · [Statistical methods](docs/methods.md) · [Architecture decisions](docs/decisions.md) · [Checks and limitations](docs/verification.md)

![Data Studio with comparative trends, a paired scatter plot and missingness](artifacts/studio.png)

## Launch

### Windows 11 (x64)

1. Install [Python 3.12 (64-bit)](https://www.python.org/downloads/).
2. Download this repository as a ZIP from **Code → Download ZIP**, then choose **Extract All**. Open the extracted folder containing `run.cmd`.
3. Double-click `run.cmd`, or open PowerShell in the project folder and run:

   ```powershell
   cmd.exe /d /k .\run.cmd
   ```

4. Wait for Uvicorn to report that it is running, then browse to [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Stop by pressing Ctrl+C in the launcher window.

The first run requires internet access for pinned Python packages. See the [complete Windows setup and troubleshooting guide](WINDOWS.md) and [Windows launcher CI results](https://github.com/immenseforest/civitas-atlas-42/actions/workflows/windows-smoke.yml). CI checks a clean launch on a Windows Server x64 runner; it does not establish Windows 11 desktop compatibility by itself.

### Linux and macOS

From the project directory on Linux or macOS, use Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first launch installs the frozen runtime if a virtual environment is absent. Browser assets, selected statistical source responses and eight US legal excerpts are already in the project. Optional UK XML evidence must be installed separately using the [UK setup instructions](docs/UK-RETRIEVAL.md#optional-setup-in-a-public-checkout); default operation never auto-downloads it. No API key, model, Node process or R installation is required to use the studio.

```sh
./run.sh
```

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)** on the same computer. Stop with Ctrl+C. Set `PORT=8766 ./run.sh` to change ports. If your unzip tool drops file permissions, run `bash run.sh`.

For a manual setup, create a Python 3.12 virtual environment, activate it, then use the following commands. The `requirements.txt` file is exported from `uv.lock`.

```sh
python -m pip install --require-hashes -r requirements.txt
python -m uvicorn atlas.app:app --host 127.0.0.1 --port 8765 --no-access-log --no-proxy-headers
```

## New in 0.2.0

- **One country** opens a searchable country list. **Compare countries** restores the previous group. Reset demo brings back Canada, Australia and the US.
- **Mix & match** aligns A and B by calendar year. Inspect the same field across two countries or choose different indicators on separate scales. Positive lag means A leads B. Differences require matching indicators.
- **Find patterns** runs one comparison per country. Try Ageing & care, School to work or Energy & air. Inspect weak results and missing pairs alongside stronger ones. Select a row for its evidence, sensitivity, alternative explanations and exact sample. A pattern score orders leads for investigation. It cannot identify an effect or a policy impact.
- For local stories, **Add to story** bookmarks a run under Reports. **Export study** saves its evidence and replay. Story scans use the pinned release. **Data Studio** remains available for live refresh and panel analysis.
- See the [engineering log](CHANGELOG.md) and [discovery methods](docs/discovery.md).

## First investigation

1. **Start with the default GDP per capita and Gini comparison.** The 2000–2024 window for Canada, Australia and the United States has 57 pairs out of 75 possible. In this pinned sample the pooled Pearson correlation is 0.709.
2. **Select All available and check Only years with both values in every country.** The sample shrinks to 27 observations in nine shared years and r falls to 0.530. This is one reason to inspect the contribution of each country before inferring a general pattern. Use Undo to return.
3. **Change the view.** Drag the X field onto Y to swap, or use the arrow button. Try a scatter plot, map, heatmap, bars or the paired table. Switch X/Y in the trend, use the time slider, then apply the range to recalculate. Legend toggles only hide chart marks. The country picker changes the sample. Growth changes the chart, while estimates continue to use levels.
4. **Open Discover.** Choose education expenditure, tertiary enrollment or Canada's national CPI. Selecting CPI narrows the view to Canada. Education spending is a share of GDP. It does not measure education quality. Open Evidence for units, caveats, source links, retrieval dates and digests.
5. **Open Law Library.** Search for `Corner Post`, compare the excerpt with PDF page 7 and the printed page 804, or search `infrastructure` and add the 2021 US enactment to a trend. An event line supplies chronology only. It does not estimate a policy effect.
6. **Save an investigation, then export.** Reopen a view under Reports. The ZIP includes the filtered rows, exact plan, source links, SQL, a brief, CSV, Parquet, a Python notebook and replay scripts for Python and R. A saved view stays in this browser and depends on the local snapshot. A research ZIP travels separately.

Use **Ctrl/⌘ K** for local search. In Copilot, try `GDP per capita vs Gini in Canada and Australia 2005–2022`, inspect the proposed filters, then run them. The default parser recognizes a limited vocabulary and keeps unspecified settings. The [optional model](#optional-model) is disabled by default.

## Coverage and freshness

The bundled observations are official source responses pinned for offline replay. The release includes **7,525 rows, 7,007 reported observations and 518 explicit gaps**, from 2000 through 2024. The [coverage table](docs/sources.md) lists countries and years by measure. Jurisdictions form a convenience sample with different data coverage. No democracy rating is applied.

| Provider | What works |
| --- | --- |
| [World Bank WDI](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581) | 25 indicators, 12 countries, validated live refresh and offline replay |
| [Statistics Canada WDS](https://www.statcan.gc.ca/en/developers/wds/user-guide) | Annual national all-items CPI, vector v41693271, with original release information |
| [Open Government Canada](https://open.canada.ca/en/access-our-application-programming-interface-api) | Keyword discovery of catalogue entries with links to their resources |
| [US Supreme Court](https://www.supremecourt.gov/opinions/opinions.aspx) | 2023 term discovery in the UI, six selected opinions with verified excerpts and PDF retrieval |
| [GovInfo](https://www.govinfo.gov/) | Two pinned US public laws with verified pages and on-demand PDF checks |
| [Other sources](data/registry.json) | Twelve provider links and access notes, including Eurostat, OECD, ONS and Canadian Supreme Court sources |

The **Sources** page distinguishes a verified live adapter from a snapshot or link. Success is recorded at test time. It is not a current uptime guarantee. Fetch live reloads the selected slice from official APIs within the application's 2000–2024 analysis window. It may reflect later revisions. Failed refreshes retain the prior view. Changing indicator, geography, date, lag or coverage returns to the complete pinned release. The original release stays intact.

Adapted from Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, 2000–2024. This does not constitute an endorsement by Statistics Canada of this product. See the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence). World Development Indicators are provided by the World Bank and contributing producers under the [applicable terms](https://data.worldbank.org/summary-terms-of-use). Review provider and third-party terms before sharing. The map uses [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) via world-atlas. Software asset notices are in `web/vendor`.

## Reproduction and Tableau

Extract a research ZIP to its own directory and run the following with the studio virtual environment activated.

```sh
python reproduce.py
python replay.py
Rscript replay.R
```

`reproduce.py` runs the included analytical engine against `observations.parquet` and compares the complete output with `result.json`. Exact equality can be sensitive to platform and math libraries. Check the versions and sample when comparing across systems. `replay.py` only needs the standard library. The last command is optional and requires R. `analysis.ipynb` supplies a Python notebook. `query.sql` uses DuckDB in the extracted directory.

For Tableau Desktop, open `pairs.csv` and filter `included` to true. Treat country and year as dimensions. Check `y_year` for a lag. Read the measure IDs, units and definitions in `manifest.json` first. This release uses linked, locally served Apache ECharts views. There is no Tableau account requirement or hosted dashboard connection.

## System design

```text
Pinned responses or requested official source
    → SHA-256 + schema, units and duplicate checks
    → immutable Parquet + SQLite catalogue
    → in-memory Arrow relation → fixed DuckDB query
    → annual alignment → statistics → manifest + portable export

Browser → Shiny for Python extended task → shared Python analysis service
        → FastAPI /api/v1 → catalogue, live requests, plans and exports
US legal excerpts → SQLite FTS5 → verified page anchor → optional dated marker
```

Shiny for Python and FastAPI share a loopback ASGI process. The [decision records](docs/decisions.md) explain the one-runtime design, R handoff and trade-offs. The local [OpenAPI schema](http://127.0.0.1:8765/openapi.json) describes the versioned routes. A minimal read-only query can be sent from the same machine.

```sh
curl -sS http://127.0.0.1:8765/api/v1/analyze -H "Content-Type: application/json" \
  -d '{"plan":{"x":"NY.GDP.PCAP.KD","y":"SI.POV.GINI","countries":["CAN","AUS","USA"],"start":2000,"end":2024}}'
```

## Privacy and operation

- Keep the service on loopback. The release assumes one trusted local user. It has no shared login, network tenancy or encrypted storage.
- Browser local storage holds names and saved filters. The `.atlas` directory holds local snapshots, a SQLite catalogue, live evidence and run manifests. These reveal research choices. Keep them private. Retain this directory and the original release for raw evidence audits.
- Default analysis uses no external inference or telemetry. Opening links, fetching a live selection, looking up a Court term and verifying PDFs contact their official providers. Canadian catalogue discovery sends the entered public keywords. Never use private search text there.
- Only validated filters enter a fixed query with bound parameters. The application accepts no SQL, code, arbitrary source URL or model-generated citation. The database runs in memory with external access disabled. This is not a sandbox for executing user code.
- Correlations, fixed effects, growth, event dates and confidence intervals are exploratory. Common trends, repeated observations, omitted variables, boundary changes and survey differences limit inference. Use the [methods guide](docs/methods.md) for assumptions. No individual profiling, political scoring or legal advice is provided.

## Optional model

The no-model profile is the default. A trusted local [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) or compatible structured-output server can run independently at `http://127.0.0.1:8080/v1/chat/completions`. Verify the weight licence, checksum, actual revision, resource use, context size and server privacy settings before connecting. No weights are acquired by this project.

Set `CIVITAS_MODEL_REVISION` to the server model alias followed by `@` and a 40–64 character lowercase hexadecimal revision or digest, then launch the studio. Check the local-model box in Copilot for a specific request. Only the question, selected filters and supported field names go to that fixed loopback address. The schema rejects extra fields and unknown measures. You must approve the resulting plan in the UI. A configured revision is operator-declared. The application does not attest the loaded weights. Model integration was tested with a mock only. Real CPU/GPU inference and model quality remain unverified.

## Development and tests

```sh
uv sync --frozen
./scripts/test.sh
CIVITAS_LIVE=1 CIVITAS_LAW_LIVE=1 ./scripts/test.sh
npm ci --ignore-scripts --no-fund --no-audit
npm run build
.venv/bin/python scripts/browser.py
CIVITAS_LIVE=1 .venv/bin/python scripts/browser.py
```

The default tests avoid official network calls. UK-evidence-dependent checks are skipped unless the two reviewed XML files are installed; the missing-UK setup error is tested offline. See [UK setup](docs/UK-RETRIEVAL.md#optional-setup-in-a-public-checkout). Opt-in tests use live public endpoints and may be rate-limited. `CIVITAS_LAW_LIVE=1` requires Poppler's `pdftotext`. Browser tests use Node 24 and packaged headless Chromium on Linux, or a local Chromium executable provided via `CHROMIUM`. The script launches `run.sh` on a separate port, exercises keyboard and pointer interactions, validates a downloaded archive, checks representative pages with axe-core, and records screenshots in `artifacts`.

## Next work

1. Extend the source contracts with a bounded Eurostat JSON-stat adapter and explicit geographic and price vintages. Keep licensed portals as links until their terms permit processing.
2. Add audited project files and a resizable multi-chart dashboard. Expand jurisdiction sets only where coverage and permissions have been checked.
3. Evaluate retrieval and small local models against a curated question set before offering automated summaries. Require exact page and document checking for every quote.
4. Add a separate event-study workflow only with defensible treatment timing, comparison groups, pretrend checks, placebo tests and sensitivity reports.

