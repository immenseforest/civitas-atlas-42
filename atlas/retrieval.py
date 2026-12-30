"""Deterministic retrieval over the eight reviewed local records, with no model or network."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing

from . import law

# Pin the metadata, PDF digests and reviewed excerpt/page pairs as a unit. A new
# corpus requires an explicit citation review before updating this identifier.
CORPUS_SHA256 = "b4db1dae2648cddd1f04a3583b78308369694775b17b658d7349a29d8cf37e9b"
_FIELDS = ("title", "docket", "citation", "quote", "tags", "note", "date")
_STOP = frozenset(
    {
        "and",
        "are",
        "but",
        "case",
        "did",
        "does",
        "for",
        "from",
        "had",
        "has",
        "have",
        "how",
        "into",
        "its",
        "may",
        "not",
        "our",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "this",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)
# One preassigned target per question. These are known-item diagnostics, not
# training examples. No string from this list is used in search or indexing.
BENCHMARK = (
    ("When does the right to assert a claim in court arise?", "scotus-22-1008"),
    ("States working together with federal government on air quality", "scotus-23A349"),
    ("Which mountains contain the Rio Grande headwaters?", "scotus-141"),
    ("How often does Congress provide agency funding?", "scotus-22-448"),
    ("State emissions rules for existing power plants", "scotus-20-1530"),
    ("Federal aid for highway safety and transit", "govinfo-117publ58"),
    ("Which department houses the Census Bureau?", "scotus-18-966"),
    ("Appropriations for job preservation and energy efficiency", "govinfo-111publ5"),
)


def _corpus():
    records = sorted(law.search(), key=lambda r: r["id"])
    canonical = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(canonical).hexdigest() != CORPUS_SHA256:
        raise ValueError("Legal evidence changed. Verify citations before reindexing.")
    return records


def _words(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return [
        token
        for token in re.findall("[a-z0-9]+", normalized)
        if (len(token) >= 3 or token.isdigit()) and token not in _STOP
    ]


def _bm25(records, terms):
    # Quoted literal operands built from alphanumeric tokens only. Parameters
    # carry the MATCH expression and every document field.
    match = " OR ".join(f'"{t}"' for t in terms)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE VIRTUAL TABLE docs USING fts5(title,docket,citation,quote,tags,note,date)"
        )
        db.executemany(
            "INSERT INTO docs(rowid,title,docket,citation,quote,tags,note,date) VALUES (?,?,?,?,?,?,?,?)",
            ((i, *(r[field] for field in _FIELDS)) for i, r in enumerate(records, 1)),
        )
        return [
            rowid - 1
            for (rowid,) in db.execute(
                "SELECT rowid FROM docs WHERE docs MATCH ? ORDER BY bm25(docs,5,6,5,3,2,1,1),rowid",
                (match,),
            )
        ]


def _tfidf(documents, terms):
    df = Counter(token for doc in documents for token in set(doc))

    def vector(words):
        counts = Counter(words)
        weights = {
            word: (1 + math.log(n))
            * (1 + math.log((len(documents) + 1) / (df[word] + 1)))
            for word, n in counts.items()
        }
        norm = math.sqrt(math.fsum(w * w for w in weights.values()))
        return {k: w / norm for k, w in weights.items()}

    query = vector(terms)
    for doc in documents:
        normal = vector(doc)
        yield math.fsum(weight * normal.get(k, 0) for k, weight in query.items())


def _grams(word):
    padded = "^" + word + "$"
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def _trigrams(documents, terms):
    # Token-level Dice overlap tolerates minor spelling errors. Avoid fuzzy
    # matching numbers, where a typo can identify a different docket.
    targets = [_grams(t) for t in terms if t.isalpha() and len(t) >= 4]
    for doc in documents:
        grams = [_grams(t) for t in sorted(set(doc)) if t.isalpha() and len(t) >= 4]
        best = (
            max((2 * len(a & b) / (len(a) + len(b)) for b in grams), default=0)
            for a in targets
        )
        yield math.fsum(score for score in best if score >= 0.6)


def _order(scores):
    ranked = sorted(enumerate(scores), key=lambda item: (-item[1], item[0]))
    return [i for i, score in ranked if score > 0]


def search(q: str) -> list[dict]:
    """Return up to five original records with rank, fusion score and match methods."""
    if not isinstance(q, str) or len(q) > 120:
        raise ValueError("Enter up to 120 characters for ranked legal search.")
    terms = sorted(set(_words(q)))
    if not terms:
        return []
    records = _corpus()
    docs = [_words(" ".join(r[k] for k in _FIELDS)) for r in records]
    rankings = {
        "BM25": _bm25(records, terms),
        "TF-IDF": _order(_tfidf(docs, terms)),
        "Trigram": _order(_trigrams(docs, terms)),
    }
    total = Counter()
    methods = [[] for _ in records]
    for name, ordering in rankings.items():
        for rank, i in enumerate(ordering, 1):
            total[i] += 1 / (60 + rank)
            methods[i].append(name)
    ordered = sorted(total, key=lambda i: (-total[i], records[i]["id"]))[:5]
    return [
        {**records[i], "rank": rank, "score": total[i], "matched_by": methods[i]}
        for rank, i in enumerate(ordered, 1)
    ]


def evaluate() -> dict:
    """Mean recall and normalized DCG for a single relevant record per query."""
    ranks = []
    for question, expected in BENCHMARK:
        hits = search(question)
        ranks.append(next((hit["rank"] for hit in hits if hit["id"] == expected), None))
    result = {
        "queries": len(ranks),
        "target_ranks": ranks,
        "corpus_sha256": CORPUS_SHA256,
    }
    for k in (1, 3, 5):
        valid = [rank for rank in ranks if rank and rank <= k]
        result[f"recall@{k}"] = len(valid) / len(ranks)
        result[f"ndcg@{k}"] = math.fsum(
            1 / math.log2(rank + 1) for rank in valid
        ) / len(ranks)
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
