# Architecture decisions

These decisions describe the local, single-user release. The last section lists possible extensions.

## ADR 01 · One Python runtime with an R handoff

[FastAPI mounts](https://fastapi.tiangolo.com/advanced/sub-applications/) the Shiny for Python application alongside the versioned `/api/v1` routes. Both paths call [the same computation](../atlas/report.py). A [Shiny extended task](https://shiny.posit.co/py/docs/nonblocking.html) runs analysis in a background thread so the reactive session can process other input.

A separate R Shiny front end would require a second runtime, package environment and service boundary. R was unavailable on the build machine. Using Python throughout keeps the analytical rules in one place and lets the [launcher](../run.sh) install from the [uv lock](https://docs.astral.sh/uv/concepts/projects/sync/). This choice also puts the UI and computation in the same failure domain.

R users can run `Rscript replay.R` inside an extracted research bundle to check the included sample size and [Pearson and Spearman correlations](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/cor.html) using standard R packages. Both default and common-year exports reproduced Python correlations to within 4 × 10⁻¹⁶ in local webR 0.6.1 (R 4.6.0). Native Rscript was unavailable. Full numerical replay uses `python reproduce.py` with the pinned Python environment.

## ADR 02 · Local charts and portable data

[Apache ECharts](https://echarts.apache.org/handbook/en/get-started/) renders the charts in the browser. The [asset build](../scripts/assets.cjs) bundles scripts, fonts and a simplified [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) map via [world-atlas](https://github.com/topojson/world-atlas). This avoids runtime requests to a CDN or map server. The map provides geographic orientation. Its boundaries cannot resolve historical changes.

| To reproduce | Open the exported files |
| --- | --- |
| Paired analysis in Tableau Desktop | Use the [Text File connector](https://help.tableau.com/current/pro/desktop/en-us/examples_text.htm) on `pairs.csv`. Filter `included` to true, keep country and year as dimensions, and check `y_year` for lagged results. Read axis definitions in `manifest.json`. |
| Source rows in DuckDB | Run `query.sql` from the extracted directory. It reads [Parquet](https://duckdb.org/docs/2.0/data/parquet/overview) from `observations.parquet`. The file holds the selected observations before pairing. |

Tableau import is a manual handoff. No Tableau account, embedded view, cloud publication or proprietary extract is part of this release.

## ADR 03 · Pin inputs and preserve revisions

[Indicator adapters](sources.md) record official response bytes and metadata digests. [The local store](../atlas/store.py) validates rows, hashes the normalized content, writes a Parquet snapshot and registers the file checksum in SQLite. A revised release gets its own snapshot when its contents change. The run manifest records the plan, source queries, bound parameters, snapshot, versions, seed, engine digest and result digest. Keep the manifest alongside any extract.

The ZIP contains enough selected data to rerun the statistics. Retain the original release or local cache separately to audit the source responses. Digests detect changes relative to a trusted copy. They cannot authenticate a publisher. For legal evidence, [SQLite FTS5](https://www.sqlite.org/fts5.html) indexes curated excerpts and metadata. The [legal register](law.md) distinguishes PDF anchors, printed pages, version and date. A changed official PDF requires review.

## ADR 04 · Accept filters through a closed schema

Manual selections, the built-in parser and the optional local model share a [strict Pydantic](https://docs.pydantic.dev/latest/concepts/strict_mode/) plan. Only catalog measures, permitted jurisdictions, bounded years, lag and the coverage rule enter the analysis. The application binds values to a fixed query against an in-memory Arrow table. DuckDB external access is disabled. This design avoids executing user or model SQL, which [DuckDB treats as code](https://duckdb.org/docs/2.0/operations_manual/securing_duckdb/overview).

[The model adapter](../atlas/copilot.py) requires explicit opt-in and a configured revision. It sends the request and filter context to a fixed loopback endpoint. No weights ship with Atlas. The revision is operator-declared and the adapter was tested with a mock. Verify the actual model, licence and local server logging before use. Review proposed filters because validation cannot determine analytical intent.

## ADR 05 · Limit inference and disclosure

The [methods guide](methods.md) documents missingness, common coverage, unequal observation counts and uncertainty assumptions. A legal marker establishes chronology. Correlations and fixed-effects estimates cannot establish causality. Country selection reflects coverage and researcher choice. There is no political scoring or individual profiling.

Keep the service on loopback. Origin checks do not authenticate local users. Local snapshots, manifests and exports reveal research choices even though bundles omit prompt text. Live refresh sends selected filters to official providers. Canadian catalogue search sends its keywords. Use public terms only and check [provider permissions](../data/registry.json) before redistributing an extract.

## Deferred decisions

A licensed Tableau workflow could add a [Hyper API](https://www.tableau.com/developer/tools/hyper-api) writer or [authenticated embedding](https://help.tableau.com/current/api/embedding_api/en-us/docs/embedding_api_auth.html). Shared deployment would need authentication, access controls, isolated jobs and retention policies. Broader document indexing needs source-specific permissions and retrieval evaluation. None of these capabilities ships here.
