"""Portable, replayable research bundle. No prompts, local paths or private notes."""

import csv
import io
import platform
import zipfile
from functools import lru_cache
from importlib.metadata import version

import pyarrow.parquet as pq

from . import analysis, law, store
from .copilot import MODEL_ON, MODEL_REV
from .store import SQL, Request, bundled, digest, encode, immutable, measures, query


@lru_cache
def versions():
    return {
        "python": platform.python_version(),
        **{
            p: version(p)
            for p in [
                "shiny",
                "duckdb",
                "scipy",
                "numpy",
                "pyarrow",
                "fastapi",
                "pydantic",
                "httpx",
            ]
        },
    }


def compute(req: Request, export=False):
    plan = req.plan
    snapshot = bundled() if req.snapshot == "bundled" else req.snapshot
    table, params = query(plan, snapshot)
    rows = table.to_pylist()
    if not rows:
        raise ValueError("No observations in this snapshot for the requested scope.")
    event = next((r for r in law.search("") if r["id"] == req.event), None)
    if req.event and not event:
        raise ValueError("Event must be a pinned official record.")
    result = analysis.analyze(rows, **plan.model_dump())
    evidence = {}
    for row in rows:
        key = (row["series"], row["sha256"])
        if key not in evidence:
            evidence[key] = {
                k: row[k]
                for k in [
                    "series",
                    "source",
                    "url",
                    "sha256",
                    "retrieved",
                    "license",
                    "metadata_url",
                    "metadata_sha256",
                    "metadata_retrieved",
                    "attribution",
                    "release",
                    "unit",
                    "base",
                    "scale",
                    "currency",
                    "geo_vintage",
                    "dimensions",
                    "frequency",
                ]
                if k in row
            }
    for ev in evidence.values():
        if ev["source"] == "Statistics Canada":
            subset = [r for r in rows if r["series"] == ev["series"]]
            years = [r["year"] for r in subset]
            ev["release"] = sorted({r["release"] for r in subset if r.get("release")})
            ev["attribution"] = (
                f"Adapted from Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, {min(years)}–{max(years)}. This does not constitute an endorsement by Statistics Canada of this product."
            )
    model = MODEL_REV if req.planner == "local-model" and MODEL_ON else None
    manifest = {
        "format": 1,
        "snapshot": snapshot,
        "origin": "bundled" if snapshot == bundled() else "live",
        "plan": plan.model_dump(),
        "sql": SQL,
        "parameters": params,
        "series": [measures()[k] for k in dict.fromkeys((plan.x, plan.y))],
        "sources": list(evidence.values()),
        "event": event,
        "versions": versions(),
        "seed": analysis.BOOTSTRAP_SEED,
        "planner": req.planner,
        "model_configured": model,
        "row_count": len(rows),
        "engine_sha256": digest((store.ROOT / "atlas/analysis.py").read_bytes()),
        "result_sha256": digest(encode(result)),
    }
    run = digest(encode(manifest))
    immutable(store.CACHE / "runs" / (run + ".json"), encode(manifest))
    payload = {"manifest": manifest, "result": result, "id": run}
    return bundle(payload, table) if export else payload


R_SCRIPT = """# In the unzipped directory, run Rscript replay.R. No packages required.
p <- read.csv("pairs.csv", na.strings=c("", "NA"))
d <- p[tolower(as.character(p$included)) == "true", , drop=FALSE]
print(nrow(d))
if (nrow(d) >= 3) {
  print(c(pearson=cor(d$x,d$y), spearman=cor(d$x,d$y,method="spearman")))
}
# The rows form an observational panel. No independence or causal claim.
"""
PY_SCRIPT = """# Run from the extracted directory with the Python standard library.
import csv, statistics, json
with open("pairs.csv",newline="",encoding="utf8") as stream:
    pairs=[p for p in csv.DictReader(stream) if p["included"]=="True"]
print("Complete pairs:",len(pairs))
if len(pairs)>=3:
    x=[float(p["x"]) for p in pairs]
    y=[float(p["y"]) for p in pairs]
    if len(set(x))>1 and len(set(y))>1:
        print("Pearson:",statistics.correlation(x,y))
print("Published summary:",json.load(open("result.json"))["summary"])
"""


def csv_data(records):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(records)
    return stream.getvalue()


def bundle(payload, table):
    m = payload["manifest"]
    results = payload["result"]
    summary = results["summary"]
    plan = m["plan"]
    output = io.BytesIO()
    arrow = io.BytesIO()
    pq.write_table(table, arrow, compression="zstd")
    queries = "-- Local DuckDB replay from the extracted directory.\nCREATE VIEW observations AS SELECT * FROM 'observations.parquet';\n"
    sql = m["sql"]
    # Only validated IDs, ISO3 codes and integers enter this downloadable script.
    for p in m["parameters"]:
        sql = sql.replace("?", repr(p), 1)
    queries += sql + ";\n"
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": PY_SCRIPT.splitlines(True),
            }
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    report = [
        "# civitas-atlas-42 · Comparative brief",
        "",
        f"{plan['x']} vs {plan['y']} · {plan['start']}–{plan['end']}",
        f"Countries {', '.join(plan['countries'])} · Y lag {plan['lag']} · strict common years {plan['strict']}",
        "",
        f"{summary['n']} of {summary['total']} pairs included. Pearson r = {summary['pearson']}. Spearman ρ = {summary['spearman']}.",
        "Descriptive association only. A policy marker supplies chronology and does not identify effects.",
        "",
        *["- " + w for w in results["warnings"]],
        "",
        "## Sources",
        *[
            f"- [{e['source']} · {e['series']}]({e['url']}) · retrieved {e['retrieved']}"
            for e in m["sources"]
        ],
    ]
    report.extend(e.get("attribution", "") for e in m["sources"])
    if m["event"]:
        e = m["event"]
        report.append(
            f"- [{e['title']}]({e['url']}) · {e['date']} · {e['version']} · page {e['page']}"
        )
    report.extend(
        [
            "",
            "Review the provider terms in manifest.json before sharing. No legal advice.",
            "Run replay.R or replay.py to check the paired estimate. For full results, run python reproduce.py in the pinned environment, with this directory as the working directory.",
        ]
    )
    full_replay = """import json, pyarrow.parquet as pq
from analysis import analyze
m=json.load(open('manifest.json'))
result=analyze(pq.read_table('observations.parquet').to_pylist(), **m['plan'])
if result!=json.load(open('result.json')):
    raise ValueError('Mismatch. Check the versions in manifest.json.')
print('All analysis outputs match.')
"""
    files = {
        "manifest.json": encode(m),
        "result.json": encode(results),
        "pairs.csv": csv_data(results["pairs"]),
        "observations.parquet": arrow.getvalue(),
        "query.sql": queries,
        "replay.R": R_SCRIPT,
        "replay.py": PY_SCRIPT,
        "analysis.py": (store.ROOT / "atlas/analysis.py").read_bytes(),
        "reproduce.py": full_replay,
        "analysis.ipynb": encode(notebook),
        "brief.md": "\n".join(report),
    }
    with zipfile.ZipFile(output, "w") as z:
        for name, data in files.items():
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()
