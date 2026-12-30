# Beta release quality and transparent limitations

**Scope.** The repository contains the verified 0.2.0 native implementation, its pinned public data and development tests. The public hosted edition is a distinct sanitized browser-only WDI release. The native application runs on localhost; it is not a production multi-tenant service.

## Development checks

| Native milestone | Offline suite | Key browser or independent checks |
|---|---:|---|
| Core interaction and race handling | 132 passed / 8 skipped | Source fidelity, direct API validation, independent reference comparison, browser and clean local startup |
| Source coverage/lineage | 140 / 8 | Country-level gaps, source identity, Gini boundary parity |
| Descriptive event time | 164 / 8 | Independent arithmetic, fixed peer support, marker exclusion, incomplete periods, tamper detection and export replay |
| UK original legal provisions and retrieval | 168 / 8 | Exact XML citations, original US records unchanged, independently reproduced retrieval metrics |
| Deterministic planner | 170 / 8 | Explicit preview, refusal and apply, mocked local inference |
| Country alias correction | 193 / 8 | 25 focused regressions passed; independent ISO/pronoun retest |

These are successive runs, not additive counts. Independent checks on the original beta matched all 7,500 WDI cells to raw provider files, including 518 missing values. 2,974 reference numerical assertions (not 2,974 separate end-to-end scenarios) matched within 4e-15 for correlations. Sampled browser and axe WCAG A/AA checks passed in headless Chromium and the hosted UI reproduced 57 matched pairs with r=0.709 and strict 27 pairs with r=0.530. The hosted assets were verified by unauthenticated HTTP. Tests are not accessibility certification, human participant testing, legal advice, or security penetration testing.

## Reproduce

Follow the README and the Windows guide. For development: install the frozen environment including dev dependencies with `uv sync --frozen`; run `python -m pytest -q` using its Python; use `npm ci` for browser test assets. The scripts in scripts/ exercise native/browser acceptance, data integrity and focused evaluation. Explicit live-provider checks are separate and can change as official releases are revised.

## Known limitations

- Sample only: 26 native series, 12 countries; a separate Eurostat housing slice; ten curated legal records/provisions rather than a full corpus.
- Gini definitions and survey gaps vary; no causal claim from a descriptive comparison. Legal enactment/opinion dates are not treatment exposure or current-law statements.
- Retrieval benchmark is small, non-held-out, and deterministic. Two paraphrases were missed. The planner's invalid inherited-lag case is refused. Optional local inference is mocked, not a measured live model integration.
- Native Windows execution, native R, Tableau import, physical mobile devices, assistive-technology and additional browser engines remain unverified.
- Hosted browser has no local/native legal search, persistence/export, live refresh or local AI. The native service is not configured for public multi-user deployment.
- Data-provider terms, dates, units and attribution must be preserved. No private profiles or individual-level record linking.

See the detailed source/method/architecture documents for precise definitions.


## Public repository packaging

GitHub's secret-scanning policy flagged identifier strings in the publisher's original UK XML (public effect IDs whose format resembles credentials). The raw files are deliberately excluded from tracking. They are not re-encoded or redacted to bypass protection. The public repository provides a bounded, explicit restoration script for the two exact official XML endpoints; it accepts only the original reviewed SHA-256 and never overwrites existing evidence. If the publisher's bytes changed, obtain a trusted copy of the reviewed version or use the US collection. The UK UI reports unavailable evidence explicitly until hydrated. See [UK evidence setup](UK-RETRIEVAL.md).

The Windows command launcher has been statically reviewed, including Python 3.12 x64 wheel hashes, but not executed on Windows. The prior 193-pass/8-skip suite refers to the verified beta before these public packaging adjustments. A clean frozen Linux environment for this public repository passed **196 tests, 12 skipped** without the optional UK files, and **200 passed, 8 skipped** after restoring both exact reviewed XMLs locally. Those restored files remain gitignored. The hydration command verified the installed originals without network access. A direct live fetch from the build environment could not resolve the provider hostname; mocked transport tests exercise exact hash and size checks. Native Windows execution remains unverified.
