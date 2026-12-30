"""Fixed, manually judged diagnostic queries for the combined local index."""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas import law

ONE = "ukpga-2008-27-s1"
FOUR = "ukpga-2008-27-s4"
CASES = [
    ("identifier", "22-1008", ["scotus-22-1008"]),
    ("identifier", "Pub L 117-58", ["govinfo-117publ58"]),
    ("identifier", "2008 c 27 s 1", [ONE]),
    ("identifier", "Climate Change Act 2008 section 4", [FOUR]),
    ("identifier", "ukpga-2008-27-s1", [ONE]),
    ("topic", "clean air", ["scotus-23A349", "scotus-20-1530"]),
    ("topic", "carbon account", [ONE, FOUR]),
    ("topic", "Climate Change Act 2008", [ONE, FOUR]),
    ("paraphrase", "financial crisis stimulus", ["govinfo-111publ5"]),
    ("paraphrase", "census citizenship question", ["scotus-18-966"]),
    ("paraphrase", "deadline for agency challenges", ["scotus-22-1008"]),
    ("paraphrase", "cut emissions by 2050", [ONE]),
    ("paraphrase", "1990 baseline", [ONE]),
    ("paraphrase", "five year carbon budget", [FOUR]),
    ("absent", "Canada Fisheries Act", []),
    ("absent", "UK Climate Change Act section 99", []),
    ("absent", "copyright licensing music", []),
    ("absent", "US patent eligibility", []),
]


def scores(gold, ranked, k=3):
    ranks = [i for i, v in enumerate(ranked[:k], 1) if v in gold]
    dcg = lambda r: sum(1 / math.log2(i + 1) for i in r)
    return [
        len(ranks) / len(gold),
        1 / ranks[0] if ranks else 0,
        dcg(ranks) / dcg(range(1, min(k, len(gold)) + 1)),
    ]


def evaluate(baseline=False):
    corpus = law.search(jurisdiction="all")
    results = []
    for kind, q, gold in CASES:
        hits = law._match(corpus, q) if baseline else law.search(q, jurisdiction="all")
        ranked = [r["id"] for r in hits]
        results.append(
            {
                "kind": kind,
                "query": q,
                "gold": gold,
                "ranked": ranked,
                "scores": scores(gold, ranked) if gold else None,
            }
        )
    answered = [r["scores"] for r in results if r["gold"]]
    absent = [r for r in results if not r["gold"]]
    return {
        "metrics": ["Recall@3", "MRR@3", "nDCG@3"],
        "macro": [sum(x) / len(x) for x in zip(*answered, strict=True)],
        "correct_empty": sum(not r["ranked"] for r in absent),
        "absent": len(absent),
        "results": results,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(baseline="--baseline" in sys.argv), indent=2))
