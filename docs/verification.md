# Verification notes

This release was built and checked in a Linux workspace with Python 3.12, uv, Node 24 and Chromium. The source snapshots record retrieval in UTC on 30 December 2026. The last observation year is 2024. Live APIs may return later revisions or be unavailable.

## Checks performed

| Check | Result |
| --- | --- |
| `CIVITAS_LIVE=1 ./scripts/test.sh` | 98 passed. The separate eight-record legal audit and native Rscript test were skipped in this run. |
| `CIVITAS_LAW_LIVE=1 .venv/bin/python -m pytest -q tests/test_law.py` | 12 passed including fetching all eight official PDFs, validating their digests and confirming the excerpts on the cited pages with Poppler. Eleven of these checks overlap the main suite. |
| R cross-check | Local webR 0.6.1, R 4.6.0 under Node 24. Both actual exported `replay.R` files ran with their own `pairs.csv`. The maximum absolute difference from Python across Pearson and Spearman was below 4 × 10⁻¹⁶. Native Rscript was unavailable. |
| `CIVITAS_LIVE=1 .venv/bin/python scripts/browser.py` | Passed through `run.sh` in headless Chromium. The suite observed reactive WebSocket results, exercised controls, reopened saved work and validated a browser-downloaded ZIP. It also ran the live Canadian catalogue, Court index and indicator refresh workflows. |
| Accessibility | axe-core detected no WCAG 2.0/2.1 A or AA violations in the sampled desktop, chart, law, event, report and mobile views. The viewport checks covered widths from 340 to 1440 pixels. This is an automated screen sample. Full manual assistive-technology certification remains outstanding. |
| Offline and failure handling | Tests covered outages, malformed records, duplicate grain, mismatched units, missing observations, tampered snapshots, changed legal PDFs, invalid plans and hostile model output. Exported SQL and full Python replay matched the selected records. |
| Formatting | Ruff checked the Python source, tests and scripts. Prettier formatted the frontend. |

The system Chromium launcher in the builder pointed at an absent executable and the direct Playwright download returned HTTP 403. The browser suite therefore used the pinned Linux Chromium development package. Shiny's bundled datepicker reported deprecated locale names on reload. No datepicker is used in the workbench.

## Screenshots

[Default comparison](../artifacts/studio.png) · [Scatter and methods](../artifacts/scatter.png) · [Geographic view](../artifacts/map.png) · [Court evidence](../artifacts/law.png) · [Phone layout](../artifacts/mobile.png)

## Rechecking a local archive

With the development environment installed and screenshots present, run `.venv/bin/python scripts/package.py`. This creates `artifacts/CIVITAS-Atlas.zip` plus a SHA-256 sidecar from an allowlist of source files, static assets, evidence, tests, documentation and screenshots. The check extracts that archive into an isolated temporary directory, starts the shipped launcher with a new environment, requests the catalogue and verifies a default analysis. It excludes the working environment, logs, private settings, model files, browser state, caches and local run history.

## Remaining limits

- The app contains a curated sample. Unintegrated providers are official links only. Catalogue discovery does not automatically ingest arbitrary resources.
- The legal index searches metadata and curated excerpts. The 2023 Court term can be queried live. The eight selected records have verified retrieval. No full-corpus legal search, later-treatment network or binding-authority conclusion is offered.
- The assistant can propose filters. It cannot create SQL, summarize a legal holding or impute a missing year. Only mock local-model responses were tested. There is no retrieval-quality benchmark or real machine-specific inference recommendation.
- The country picker and two fields form a bounded analytical join. There is no general-purpose multi-table editor, causal estimation tool, multi-user server, real-time monitoring, Tableau embedding or unlimited live coverage.
- Tableau import, native Rscript, macOS and Windows were not exercised. The CSV handoff was inspected through replay and browser download.


A clean extraction in this workspace installed only the frozen runtime, served the HTML, OpenAPI schema and map assets, and reproduced 57 included pairs from the default catalogue. The corresponding run identifier was `5a46ea3f8f64743dd26fc53904150b1e13a21c0759b97953079006f58383ee5b`. Runtime or analytical source changes can generate a different run identifier.
