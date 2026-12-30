# UK original legislation and retrieval checks

The local Law Library initially shows the eight US records. Select United Kingdom or Both jurisdictions for two reviewed UK excerpts. Record narrows the query to one ID. The global workspace picker, court search, PDF retrieval and date markers retain the US collection. No UK effective date, exposure, subsequent treatment or current legal text is inferred. This is historical research material only.

## Optional setup in a public checkout

The public source repository does not track the two raw UK XML files. The eight US legal records, indicators and other local features work without them. United Kingdom and Both jurisdictions fail explicitly until the reviewed UK evidence is installed; a missing file is never reported as an empty search result.

After setting up the local Python environment, use an explicit, one-time command from the project root. Linux/macOS:

```sh
.venv/bin/python scripts/fetch_uk_evidence.py
```

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe scripts/fetch_uk_evidence.py
```

This command requests only the two official fixed HTTPS XML endpoints named below. It rejects redirects, oversized responses and unreviewed bytes; exact SHA-256, reviewed licensing and provision identity must match before a missing local file is written. Existing files are never overwritten. If the publisher changes the payload, restore the exact original XMLs from a trusted copy of the reviewed release to `data/law/` (same filenames as local record IDs plus `.xml`), or stop and use the US collection. Do not edit the pins. A fresh source checkout does not auto-download anything when you browse or search.

The UK-specific tests and retrieval diagnostic require both reviewed local XML files. The default offline test suite skips UK-evidence-dependent checks when absent while testing explicit setup errors; the browser checks test the missing-evidence state or the full hydrated UK view.

## Source review · 30 December 2026 UTC

The [legislation API](https://www.legislation.gov.uk/openapi) and [National Archives data guidance](https://cdn.nationalarchives.gov.uk/documents/cas-82049-legislation-date.pdf) describe CLML and the enacted version. Both section endpoints below returned HTTP 200. The XML identifies the King's Printer of Acts of Parliament, UK Public General Act 2008 c. 27, enacted 26 November 2008. The publisher's [contributors page](https://www.legislation.gov.uk/contributors) explicitly permits reuse of UK legislation under [OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The licence URL returned HTTP 403 directly. The official indexed licence text and the publisher’s terms were reviewed. The licence is external to the XML. The review covers these exact original section payloads. No third-party commentary, images or UK judgments were sought. UK Find Case Law remains link-only.

© Crown copyright and database right. Contains public sector information licensed under the Open Government Licence v3.0. Source: legislation.gov.uk. Excerpts selected for indexing. No endorsement implied.

| Local record | Official original text and XML | Source SHA-256 |
|---|---|---|
| ukpga-2008-27-s1 | [s. 1(1)](https://www.legislation.gov.uk/ukpga/2008/27/section/1/enacted#section-1-1) · [CLML](https://www.legislation.gov.uk/ukpga/2008/27/section/1/enacted/data.xml) | 29bd58c74a9698e1cb05025c9fad6a3b8dd60afbb837d1d4b6921bdf13aa01bc |
| ukpga-2008-27-s4 | [s. 4(1)(a)](https://www.legislation.gov.uk/ukpga/2008/27/section/4/enacted#section-4-1-a) · [CLML](https://www.legislation.gov.uk/ukpga/2008/27/section/4/enacted/data.xml) | f96bdcf79b0b0b64ff4192976d186a659600bf6c364c4b511f0d3d3b384a80a9 |

The section 4 fragment continues from the introductory duty in subsection (1). Read the full provision for context. Section 1's 80% figure is historical. The statute text and publisher metadata may change. The browser downloads the stored section and links separately to the official server. The local reader accepts only two IDs, the reviewed licence and the exact reviewed SHA-256 values, with a 32 KiB per-entity ceiling before parsing. Any other bytes require a fresh rights and schema review. The namespace, document URI, section and paragraph IDs, title and enactment date link each excerpt to its parent record. No user-controlled URL or path is opened.

## Diagnostic evaluation

From the project root in the frozen environment run `python scripts/legal_eval.py --baseline` and `python scripts/legal_eval.py`. See CASES in that script for all 18 predeclared query strings and binary relevance sets. The checkpoint includes both runs with ranked IDs. Both use the same combined ten-entry collection. Five identifier queries, three topics, six paraphrases and four empty-answer probes were manually selected. This is a development diagnostic on known material. It is too small to estimate real-world retrieval quality.

SQLite FTS5 ranks required literal token prefixes using BM25. The baseline searches titles, dockets, citations, tags and excerpt metadata. The final version also restricts UK hits by an explicit section number or simple subsection citation. This prevents the 1 in section 4(1)(a) outranking section 1 for “2008 c 27 s 1”. It is a limited citation rule. It does not interpret legal questions, expand synonyms or search the entire XML.

At depth 3, recall divides the number of relevant returned IDs by the number of relevant IDs. Reciprocal rank is 1 divided by the first relevant rank or zero on a miss. DCG sums 1/log2(rank+1) at relevant ranks. Its ideal denominator puts up to three relevant IDs first. Each metric is averaged equally over the 14 answerable queries. Empty-answer queries are evaluated separately.

| Run | Recall@3 | MRR@3 | nDCG@3 | Correct empty |
|---|---:|---:|---:|---:|
| Literal prefixes | 0.8571 | 0.8214 | 0.8308 | 4/4 |
| Section constraint | 0.8571 | 0.8571 | 0.8571 | 4/4 |

The unanswered paraphrases were “deadline for agency challenges” and “cut emissions by 2050”. Try “Corner Post” and “1990 baseline”. An empty result says only that no indexed excerpt met the filter. The ranking change was developed against this diagnostic set, with no independent held-out benchmark.

