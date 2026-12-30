# Public law evidence

[UK original provisions and measured retrieval](UK-RETRIEVAL.md) are available in Law Library. The default US collection covers six institutional US Supreme Court opinions and two US public laws. It is a hand-selected set of dated references for comparing indicators. It does not establish whether a precedent is binding, still in force or subsequently distinguished. Consult the official text and later authorities before relying on a proposition. This tool provides no legal advice.

## Try a comparison

Search for **census** to find *Department of Commerce v. New York*. Compare the 2019 decision with the US population series. Census methods matter to the interpretation of a count. The event marker alone cannot establish whether the ruling affected population measurements.

Search for **infrastructure** and choose Public Law 117-58. The 2021 marker is the enactment date. Appropriations, spending, completion and economic effects can occur at different times. Annual aggregates cannot isolate any one of these stages.

## Evidence register

Each link opens the verified PDF page. The printed page is the page in the reporter or statute book. Browser PDF page numbers can differ substantially, especially when a file contains an entire part of a volume.

| Official record | Decision or enactment | Printed pinpoint | PDF page |
| --- | --- | --- | --- |
| [Corner Post, Inc. v. Board of Governors](https://www.supremecourt.gov/opinions/23pdf/603us1r59_7ji4.pdf#page=7) · 22-1008 | 2024-07-01 | 603 U.S. 799, p. 804 | 7 |
| [Ohio v. Environmental Protection Agency](https://www.supremecourt.gov/opinions/23pdf/603us1r52_2co3.pdf#page=6) · 23A349 | 2024-06-27 | 603 U.S. 279, p. 283 | 6 |
| [Texas v. New Mexico](https://www.supremecourt.gov/opinions/23pdf/602us1r47_c07d.pdf#page=7) · 141, Orig. | 2024-06-21 | 602 U.S. 943, p. 948 | 7 |
| [Consumer Financial Protection Bureau v. Community Financial Services Assn. of America, Ltd.](https://www.supremecourt.gov/opinions/23pdf/601us2r21_7648.pdf#page=7) · 22-448 | 2024-05-16 | 601 U.S. 416, p. 421 | 7 |
| [West Virginia v. EPA](https://www.supremecourt.gov/opinions/21pdf/597us2r65_5iel.pdf#page=11) · 20-1530 | 2022-06-30 | 597 U.S. 697, p. 706 | 11 |
| [Infrastructure Investment and Jobs Act](https://www.govinfo.gov/content/pkg/PLAW-117publ58/pdf/PLAW-117publ58.pdf#page=1) · Pub. L. 117-58 | 2021-11-15 | 135 Stat. 429, p. 429 | 1 |
| [Department of Commerce v. New York](https://www.supremecourt.gov/opinions/preliminaryprint/588US2PP_final.pdf#page=421) · 18-966 | 2019-06-27 | 588 U.S. 752, p. 759 | 421 |
| [American Recovery and Reinvestment Act of 2009](https://www.govinfo.gov/content/pkg/PLAW-111publ5/pdf/PLAW-111publ5.pdf#page=1) · Pub. L. 111-5 | 2009-02-17 | 123 Stat. 115, p. 115 | 1 |

Each entry in [records.json](../data/law/records.json) includes a SHA-256 digest of the complete PDF, official URL, retrieval timestamp, excerpt, attribution and version. Each quoted passage is contiguous text from the named section with whitespace normalized. Editorial topic notes and keywords are separate from quoted text. The Court excerpts are from the opinion of the Court. Syllabi, concurrences and dissents were excluded. For *Department of Commerce* the hash covers the entire preliminary print, part 2 of volume 588.

The [Court’s publication guide](https://www.supremecourt.gov/opinions/usreports.aspx) distinguishes page proofs, preliminary prints and bound volumes. The pinned excerpts include five preliminary page proofs and one preliminary print. The official links may change or point to revised files. Verified retrieval rejects any changed hash. A revision requires a fresh manual review including its section, page and citation before a replacement can be pinned. The offline collection preserves only short excerpts and provenance. It cannot reconstruct a superseded PDF.

The two public laws are GovInfo copies as enacted. An entry’s date is the Court’s decision date or Congress’s enactment date. Unknown publication, effect and repeal dates remain null. No later statutory amendments or treatment history are inferred.

## Local and live use

- `law.search("clean air")` searches the local index, including docket, citation, date, excerpts and editorial topics. SQLite FTS5 ranks matches with BM25. Each token is a required literal prefix. An empty query in the default US scope returns all eight US records. Full documents are not indexed.
- `law.discover("Ohio", term=2023)` fetches a single [official October Term index](https://www.supremecourt.gov/opinions/slipopinion/23). The default term is 2023. The Python interface accepts terms from 2018 through the current calendar year where available. Search terms stay local. Results may contain public case captions with individual names, so keep live results out of public demos. The response includes the index digest. Its PDF version and excerpt remain unverified.
- `law.retrieve("scotus-23A349")` returns bytes only after an approved host, PDF header and full hash match. Retrieval accepts pinned IDs only. No redirect, arbitrary URL, external inference or automatic file storage is enabled.
- Each live operation checks the provider’s crawler rules, cached for one hour. The term index is cached in memory for ten minutes. Access is serialized with at least one second between requests. A denial, rate limit, schema change or network failure leaves offline search intact.

From the project root, run the offline tests with `.venv/bin/python -m pytest -q tests/test_law.py`. For opt-in verification against all eight official PDFs, install Poppler’s `pdftotext` and use the following command. This checks the PDF hashes, printed and digital pages, quoted text and court index metadata. It involves external requests only to the two official hosts.

```sh
CIVITAS_LAW_LIVE=1 .venv/bin/python -m pytest -q tests/test_law.py
```

## Rights and coverage

Official federal text is governed in the United States by [17 USC § 105](https://www.copyright.gov/title17/92chap1.html#105). [GovInfo’s policies](https://www.govinfo.gov/about/policies) describe additional considerations for included material. Check third-party content, local law and any restrictions before redistribution.

The [source registry](../data/registry.json) describes application access, cache, index and AI settings. These flags describe this build, without granting additional rights. “Live verified” records a successful check on the specified date and gives no uptime guarantee. “Snapshot” describes selected offline evidence with individual document checks. “Link-out” opens the publisher’s website only. [UK Find Case Law](https://caselaw.nationalarchives.gov.uk/when-you-need-permission) remains link-only because computational analysis requires a licence. The [Supreme Court of Canada](https://scc-csc.ca/cases-dossiers/search-recherche/) and [EUR-Lex](https://eur-lex.europa.eu/) are also link-only.

