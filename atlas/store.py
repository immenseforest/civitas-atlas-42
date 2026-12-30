"""Immutable validated snapshots and a small read-only query vocabulary."""

import hashlib
import json
import math
import os
import re
import sqlite3
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import sources

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".atlas"
LOCK = threading.RLock()
MAX_ROWS = 40_000
HASH = r"[0-9a-f]{64}"
SQL = """SELECT * FROM observations
WHERE series IN (?, ?) AND country IN (SELECT unnest(?))
AND year BETWEEN ? AND ?
ORDER BY country, year, series"""
DATASET = ROOT / "data" / "registry.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


@lru_cache
def measures():
    return {s["id"]: s for s in sources.series()}


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    x: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,60}$")
    y: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,60}$")
    countries: list[str] = Field(min_length=1, max_length=16)
    start: int = Field(ge=1900, le=2100)
    end: int = Field(ge=1900, le=2100)
    lag: int = Field(default=0, ge=-10, le=10)
    strict: bool = False

    @model_validator(mode="after")
    def bounded(self):
        if self.x not in measures() or self.y not in measures():
            raise ValueError("Choose measures from the catalog.")
        if len(set(self.countries)) != len(self.countries) or not set(
            self.countries
        ) <= set(sources.COUNTRIES):
            raise ValueError("Select distinct catalog countries.")
        if self.end - self.start < abs(self.lag) or self.end - self.start > 80:
            raise ValueError(
                "Choose a valid date range with room for the lag (maximum 81 years)."
            )
        for key in (self.x, self.y):
            if (
                measures()[key]["source"] == "Statistics Canada"
                and "CAN" not in self.countries
            ):
                raise ValueError(
                    "This Statistics Canada series requires Canada in the selection."
                )
        return self


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    plan: Plan
    snapshot: str = Field(pattern=r"^(bundled|[0-9a-f]{64})$", default="bundled")
    event: str | None = Field(None, max_length=120)
    planner: str = Field(default="manual", pattern=r"^(manual|rules|local-model)$")


def validate(rows):
    if not 0 < len(rows) <= MAX_ROWS:
        raise ValueError("No rows or snapshot limit exceeded.")
    seen = set()
    for r in rows:
        key = r["country"], r["year"], r["series"]
        if key in seen:
            raise ValueError("Duplicate observation at country, year and measure.")
        seen.add(key)
        if (
            r["country"] not in sources.COUNTRIES
            or type(r["year"]) is not int
            or not 1900 <= r["year"] <= 2100
            or r["series"] not in measures()
            or not re.fullmatch(HASH, r["sha256"])
            or not r["url"].startswith("https://")
            or not r["retrieved"]
            or r["unit"] != measures()[r["series"]]["unit"]
            or r["source"] != measures()[r["series"]]["source"]
            or r.get("frequency", "annual") != "annual"
        ):
            raise ValueError("Unexpected source schema, unit, frequency or provenance.")
        if r["value"] is not None and (
            type(r["value"]) not in (float, int) or not math.isfinite(r["value"])
        ):
            raise ValueError("Non-numeric or non-finite observation.")
    return sorted(rows, key=lambda r: (r["series"], r["country"], r["year"]))


def immutable(path: Path, payload: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with LOCK:
        if path.exists():
            if path.read_bytes() != payload:
                raise ValueError("Snapshot integrity check failed.")
            return
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(payload)
        os.replace(tmp.name, path)


def persist(rows, origin: str):
    rows = validate(rows)
    # Canonical row hash is independent of the writer's Parquet encoding.
    normalized = [
        {**r, "value": float(r["value"]) if r["value"] is not None else None}
        for r in rows
    ]
    fields = sorted(set().union(*(r.keys() for r in normalized)))
    table = pa.Table.from_pylist([{k: r.get(k) for k in fields} for r in normalized])
    key = digest(encode(table.to_pylist()))
    file = CACHE / "snapshots" / (key + ".parquet")
    with LOCK:
        if not file.exists():
            stream = pa.BufferOutputStream()
            pq.write_table(table, stream, compression="zstd")
            immutable(file, stream.getvalue().to_pybytes())
        elif digest(encode(pq.read_table(file).to_pylist())) != key:
            raise ValueError("Snapshot integrity check failed.")
        with sqlite3.connect(CACHE / "catalog.db") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS snapshots(id TEXT PRIMARY KEY, origin TEXT, n INTEGER, checksum TEXT)"
            )
            db.execute(
                "INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?)",
                (key, origin, len(rows), digest(file.read_bytes())),
            )
    return key


@lru_cache
def bundled():
    return persist(sources.bundled(), "bundled")


def read(key):
    if not re.fullmatch(HASH, key) or not (CACHE / "catalog.db").is_file():
        raise ValueError("Invalid snapshot ID.")
    with sqlite3.connect(CACHE / "catalog.db") as db:
        record = db.execute(
            "SELECT checksum FROM snapshots WHERE id=?", (key,)
        ).fetchone()
    file = CACHE / "snapshots" / (key + ".parquet")
    if not record or not file.is_file():
        raise ValueError("Snapshot unavailable in this installation.")
    data = file.read_bytes()
    if digest(data) != record[0]:
        raise ValueError("Snapshot checksum failed. No analysis was run.")
    table = pq.read_table(pa.BufferReader(data))
    if digest(encode(table.to_pylist())) != key:
        raise ValueError("Snapshot content changed.")
    return table


def query(plan: Plan, key: str):
    """Only application-owned SQL over a single in-memory relation. Values are bound."""
    params = [plan.x, plan.y, plan.countries, plan.start, plan.end]
    table = read(key)
    with duckdb.connect(
        config={
            "enable_external_access": False,
            "threads": 2,
            "memory_limit": "128MB",
            "allow_unsigned_extensions": False,
        }
    ) as db:
        db.register("observations", table)
        filtered = db.sql(SQL, params=params).to_arrow_table()
    return filtered, params


def refresh(plan: Plan):
    rows = []
    for code in dict.fromkeys((plan.x, plan.y)):
        group = sources.live(code, plan.countries, plan.start, plan.end)
        if not group or not any(r["value"] is not None for r in group):
            raise ValueError(f"No live observations returned for {code}.")
        if any(
            r["country"] not in plan.countries
            or r["series"] != code
            or not plan.start <= r["year"] <= plan.end
            for r in group
        ):
            raise ValueError("Live response crossed the requested scope.")
        for sha in {
            r[k] for r in group for k in ("sha256", "metadata_sha256") if k in r
        }:
            evidence = sources.evidence(sha)
            if not evidence or digest(evidence) != sha:
                raise ValueError("Raw source evidence missing or inconsistent.")
            immutable(CACHE / "raw" / sha, evidence)
        rows.extend(group)
    try:
        return persist(rows, "live")
    except (ValueError, KeyError, pa.ArrowException) as exc:
        record = encode(
            {
                "hashes": sorted({r.get("sha256") for r in rows}),
                "error": type(exc).__name__,
            }
        )
        immutable(CACHE / "quarantine" / (digest(record) + ".json"), record)
        raise ValueError("Live schema mismatch. Batch quarantined.") from exc
