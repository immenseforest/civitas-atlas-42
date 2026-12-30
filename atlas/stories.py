"""Bounded public-indicator scans, exact evidence and portable deterministic replay."""

from __future__ import annotations

import io
import zipfile
from typing import Literal

import duckdb
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import sources, store
from .report import csv_data, versions

QUERY = """SELECT * FROM observations
 WHERE country IN (SELECT unnest(?)) AND series IN (SELECT unnest(?))
 AND year BETWEEN ? AND ? ORDER BY country, year, series"""
REPLAY = """import hashlib, json
from pathlib import Path
from discovery import run

root = Path(__file__).parent
info = json.loads((root/'manifest.json').read_bytes())
for name, sha in info['digests'].items():
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=sha:
        raise ValueError('Evidence changed: '+name)
rows = json.loads((root/'observations.json').read_bytes())
result = run(rows,info['plan'])
if result!=json.loads((root/'result.json').read_bytes()):
    raise ValueError('Output differs. Check package versions and numeric precision.')
print('Verified study',info['study_id'],result['chosen']['n'],'included pairs')
"""


class Study(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    mode: Literal["mix", "patterns"]
    x: str
    y: str
    a: str
    b: str
    countries: list[str] = Field(min_length=1, max_length=12)
    fields: list[str] = Field(min_length=1, max_length=6)
    start: int = Field(ge=2000, le=2024)
    end: int = Field(ge=2000, le=2024)
    lag: int = Field(default=0, ge=-3, le=3)
    strict: bool = False
    snapshot: str = Field(default="bundled", pattern=r"^(bundled|[0-9a-f]{64})$")

    @model_validator(mode="after")
    def scope(self):
        fields = set(self.fields)
        countries = set(self.countries)
        if (
            len(fields) != len(self.fields)
            or not fields <= store.measures().keys()
            or not {self.x, self.y} <= fields
            or len(countries) != len(self.countries)
            or not countries <= sources.COUNTRIES.keys()
            or not {self.a, self.b} <= countries
        ):
            raise ValueError("Select distinct supported countries and fields.")
        if self.end - self.start < abs(self.lag):
            raise ValueError("The lag must fit the date window.")
        if self.mode == "mix":
            if (
                countries != {self.a, self.b}
                or fields != {self.x, self.y}
                or self.strict
            ):
                raise ValueError("Mix mode accepts only the two declared slots.")
        elif len(fields) < 2 or self.x == self.y or self.a != self.b:
            raise ValueError("Select two different measures for the focal country.")
        if self.snapshot != "bundled" and self.snapshot != store.bundled():
            raise ValueError(
                "The saved release differs from this installation. Use the exported replay."
            )
        return self


def study(request: Study, export=False):
    from . import discovery

    key = store.bundled()
    table = store.read(key)
    params = [request.countries, request.fields, request.start, request.end]
    with duckdb.connect(
        config={
            "enable_external_access": False,
            "threads": 2,
            "memory_limit": "128MB",
            "allow_unsigned_extensions": False,
        }
    ) as db:
        db.register("observations", table)
        rows = db.sql(QUERY, params=params).to_arrow_table().to_pylist()
    plan = request.model_dump(exclude={"snapshot"})
    if request.mode == "mix":
        slots = {(request.a, request.x), (request.b, request.y)}
        rows = [r for r in rows if (r["country"], r["series"]) in slots]
    if not rows:
        raise ValueError(
            "No observations available. Check the country scope of each field."
        )
    # Keep the complete native slice including explicit nulls and provider flags.
    evidence = {}
    for r in rows:
        if r["series"] not in evidence:
            evidence[r["series"]] = {
                k: r.get(k)
                for k in (
                    "source",
                    "series",
                    "unit",
                    "url",
                    "sha256",
                    "metadata_url",
                    "metadata_sha256",
                    "retrieved",
                    "license",
                    "attribution",
                )
            }
    if sources.CPI in evidence:
        evidence[sources.CPI]["attribution"] = (
            f"Adapted from Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, {request.start}–{request.end}. This does not constitute an endorsement by Statistics Canada of this product."
        )
    result = discovery.run(rows, plan)
    files = {
        "observations.json": store.encode(rows),
        "result.json": store.encode(result),
        "discovery.py": (store.ROOT / "atlas/discovery.py").read_bytes(),
        "analysis.py": (store.ROOT / "atlas/analysis.py").read_bytes(),
        "pairs.csv": csv_data(result["pairs"]).encode(),
        "replay.py": REPLAY.encode(),
    }
    meta = {
        "format": 2,
        "plan": plan,
        "snapshot": key,
        "sources": list(evidence.values()),
        "definitions": [store.measures()[k] for k in request.fields],
        "versions": versions(),
        "query": QUERY,
        "parameters": params,
        "postfilter": "exact country-series slots"
        if request.mode == "mix"
        else "all requested rows",
        "digests": {n: store.digest(v) for n, v in files.items()},
    }
    key = store.digest(store.encode(meta))
    meta["study_id"] = key
    store.immutable(store.CACHE / "studies" / (key + ".json"), store.encode(meta))
    if not export:
        return {"manifest": meta, "result": result, "id": key}
    chosen = result["chosen"]
    lines = [
        "# civitas-atlas-42 · Data story",
        "",
        f"{request.a} / {request.x} and {request.b} / {request.y}, {request.start}–{request.end}.",
        "",
        "## Observation",
        chosen["observation"],
        "",
        "## Hypothesis to investigate",
        chosen["hypothesis"],
        "",
        "## Other explanations",
        *chosen["alternatives"],
        "",
        "## Evidence to seek",
        *chosen["needed"],
        "",
        "## Methods and limits",
        *result["methods"],
        *result["warnings"],
        "",
        "## Evidence",
        *[
            f"- [{r['source']} · {r['series']}]({r['url']}) · {r['attribution']}"
            for r in meta["sources"]
        ],
        "",
        "This exploratory comparison does not establish causality. Review provider rights before sharing.",
        "Run python replay.py in the studio environment. See result.json for every candidate, peers and lag window.",
    ]
    files.update(
        {"story.md": "\n\n".join(lines).encode(), "manifest.json": store.encode(meta)}
    )
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in files.items():
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()
