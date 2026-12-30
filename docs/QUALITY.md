# M1 · Coverage and lineage

In the local studio choose **Reset demo → Indicators → Gini index → Coverage & lineage**. The panel reads the applied country set and both endpoints of the annual window. Use the Study context controls to change either, then reopen Indicators. It profiles a single pinned field before joining with another indicator. A live chart and a catalogue preview can have different vintages. Only a matching chart snapshot and axis get the current pairing count and run-manifest shortcut.

For 2000–2024 Canada reports 23 Gini values, Australia 9 and the US 25. Canada’s latest value is 31.5 in 2022. These 57 observations can all pair with GDP per person. Common coverage leaves 9 shared years × 3 countries = 27 rows. Changing pairing rules never changes the source inventory. Add New Zealand and its 25 eligible Gini slots are all empty. No latest year or value can be reported there. This does not establish why those observations are unavailable.

## Contract boundaries

- WDI source 2 covers the 12 catalogue countries. Observed numeric zero counts as reported. Explicit missing, suppressed or withheld observations count as gaps. Raw status codes and frequencies remain distinguishable in Coverage JSON. A provider flag can warrant investigation even when a value is present.
- Statistics Canada CPI is national and Canada-only. Other countries contribute zero eligible slots and appear as exclusions. Restriction flags are preserved. Its scale and release dates differ from the World Bank panel.
- Eurostat EU-SILC uses its [separate housing contract](eurostat.md). Open Housing costs in Indicators for the fixed four-country 2015–24 view and its own missing and break flags. It is never silently joined to the annual panel.
- Bad units, invalid status/value combinations, duplicate keys, absent annual records and checksum failures stop verification. Those failures are distinct from an explicitly reported null. Passing the checks does not establish comparability across survey methods or releases.
- In Sources, Live verified records a prior endpoint check. Link-out means provider navigation only. The catalogue profile itself makes no network calls to providers.

## Replay and audit

With the launcher running, open the following path on the loopback server.

```
/api/v1/quality?series=SI.POV.GINI&countries=CAN,AUS,USA&start=2000&end=2024
```

The same selection on this release returns deterministic JSON. Save Coverage JSON and the pinned source manifest. Compare the SHA-256 of the manifest with manifest_sha256. Its entry for the selected series carries separate raw data and metadata digests. Provider URLs may now return a later revision. Use the files named by those hashes in data/indicators for the original bytes. The snapshot ID hashes the canonical normalized records. It is different from the raw bytes, catalogue manifest and analysis run digests.

The catalogue reuses the bounded Plan and parameterized DuckDB query with both measure slots set to the same indicator. Each annual record appears once. Input goes through the existing source validators, immutable Parquet snapshot and full checksum verification, then the in-memory Arrow relation and DuckDB scope filter. The studio pairs two distinct axes as specified in its run manifest. Inspect pairs.csv in a research export for actual inclusion. The profile download records single-field coverage and does not replace the research export.

No new service or external data access is needed. The web edition has its own WDI-only data guide and lacks the native Parquet verifier. The only change to the static build is the same range check for observed World Bank Gini values. The accepted range includes both 0 and 100. A value such as 150 raises a scale error without clipping. Nulls remain missing. The original public data digest is unchanged. The small local snapshot is fully verified before filtering. This design does not claim disk-level Parquet pushdown.

Design references include OpenMetadata [data contracts](https://docs.open-metadata.org/v2.1.x/how-to-guides/data-contracts), [lineage](https://docs.open-metadata.org/v2.1.x/features/lineage), and the [UK RAP maturity guidance](https://github.com/best-practice-and-impact/rap_mvp_maturity_guidance). The [DuckDB Parquet overview](https://duckdb.org/docs/data/parquet/overview) returned HTTP 403 during this review. The read path was checked in atlas/store.py.

## Checks

With the frozen development environment active, run `python -m pytest -q`, `ruff check atlas scripts tests`, `python scripts/browser.py` and `python scripts/web_edition.py --check`. The browser test verifies values and downloads the selected manifest through the actual launcher. The focused cases are in tests/test_quality.py and tests/test_http.py. The screenshot palette check in scripts/ux_review.py now covers the modal too.
