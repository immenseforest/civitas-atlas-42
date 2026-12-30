# M4 · Local planner evaluation

Before changing the rules we froze ten requested patches and sixteen rejection cases in scripts/planner_eval.py. Each case starts from the same nondefault plan with strict coverage and lag 1. Run .venv/bin/python scripts/planner_eval.py from the source root. The private kit includes baseline and final synthetic rows. To reproduce baseline run the same script against M3.

| Gate | M3 | M4 |
|---|---:|---:|
| Exact equality of all fields including country order | 5/10 | 9/10 |
| Rejection by ValueError including typed validation | 2/16 | 16/16 |
| Combined | 7/26 | 25/26 |

The first all-green assertion failed. “South Korea 2017” asks for a single year with inherited lag 1. The gold label itself violates Plan. Both releases refused it. We retained the original denominator and tested refusal plus the valid explicit lag 0 alternative. These are development examples used to tune rules. They cannot estimate accuracy on new questions.

Rules consume known aliases, country names, dates, coverage and lag. Unrecognized words and conflicting filters stop planning. The parser still accepts some loose punctuation and filler words and rejects many ordinary paraphrases. Added Internet users, youth unemployment and renewable energy share. GDP means total real GDP. Use GDP per capita explicitly. Check actual units, dates and coverage in Sources. A valid filter does not guarantee observations.

The former mixed SQL test accepted its filter fragment. It now requires rejection, with the original valid filter assertion retained separately. Mock tests cover loopback success, malformed plans, injected fields and timeout. No weights or live inference were tested. Optional loopback uses the configured revision label and fixed address. Schema validation cannot attest the loaded weights or guarantee a semantically correct plan. No automatic fallback. Preview edits and route changes discard earlier proposals.

Run .venv/bin/python -m pytest -q and .venv/bin/python scripts/planner_browser.py with the existing development environment and Chromium. The latter opens the actual launcher and verifies preview, editing, rejection and explicit application. Browser scope is local Chromium only. Static files are checked by byte comparison.

## M4.1 country regression

Use uppercase three-letter catalogue codes or US. “Show us Canada” selects only Canada. Ambiguous lowercase “us” alone is rejected. Country names remain case-insensitive. The evaluator marks impossible lag labels with invalid_label and preserves all original scores. Run python -m pytest tests/test_planner.py -q for the focused cases.
