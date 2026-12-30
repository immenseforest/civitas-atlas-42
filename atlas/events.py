"""Bounded local marker studies and portable evidence."""

import io
import zipfile
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import event_math, law, sources, store
from .report import csv_data, versions


class EventPlan(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    focal: str
    peers: list[str] = Field(min_length=1, max_length=4)
    outcome: str
    marker: str | None = Field(default=None, max_length=80)
    hypothetical: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    before: int = Field(ge=1, le=6)
    after: int = Field(ge=1, le=6)

    @model_validator(mode="after")
    def bounds(self):
        countries = [self.focal, *self.peers]
        if (
            len(set(countries)) != len(countries)
            or not set(countries) <= sources.COUNTRIES.keys()
        ):
            raise ValueError("Choose a focal country and distinct peers.")
        if store.measures().get(self.outcome, {}).get("source") != "World Bank WDI":
            raise ValueError("Choose a pinned WDI indicator.")
        if (self.marker is None) == (self.hypothetical is None):
            raise ValueError("Choose one official marker or one hypothetical date.")
        self.record()
        return self

    def record(self):
        if self.hypothetical is not None:
            if not 2000 <= date.fromisoformat(self.hypothetical).year <= 2024:
                raise ValueError("Hypothetical date must fall in 2000–2024.")
            return {
                "title": "Hypothetical date",
                "date": self.hypothetical,
                "date_kind": "Hypothetical",
            }
        for item in law.search():
            if (
                item["id"] == self.marker
                and item["country"] == "USA"
                and item["date_kind"] in ("Enactment", "Decision")
            ):
                return item
        raise ValueError("Unknown official marker.")


REPLAY = """import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
meta=json.loads((root/'manifest.json').read_bytes())
digest=lambda b:hashlib.sha256(b).hexdigest()
identity=meta.pop('id')
if digest(json.dumps(meta,sort_keys=True,separators=(',',':'),allow_nan=False).encode())!=identity:
    raise ValueError('Manifest changed')
for name in ['observations.json','result.json','annual.csv','event_math.py','replay.py']:
    if digest((root/name).read_bytes())!=meta['digests'][name]:
        raise ValueError('Changed file: '+name)
from event_math import compare
rows=json.loads((root/'observations.json').read_bytes())
result=compare(rows,meta['plan'],int(meta['marker']['date'][:4]),meta['indicator']['unit'])
if result!=json.loads((root/'result.json').read_bytes()):
    raise ValueError('Recalculation differs. Check Python version.')
print('Verified event-time study',identity)
"""


def calculate(plan: EventPlan, expected_id=None):
    marker = plan.record()
    year = date.fromisoformat(marker["date"]).year
    spec = store.measures()[plan.outcome]
    scope = store.Plan(
        x=plan.outcome,
        y=plan.outcome,
        countries=[plan.focal, *plan.peers],
        start=max(2000, year - plan.before),
        end=min(2024, year + plan.after),
    )
    snapshot = store.bundled()
    table, params = store.query(scope, snapshot)
    rows = table.to_pylist()
    settings = plan.model_dump()
    result = event_math.compare(rows, settings, year, spec["unit"])
    annual = [
        {
            "year": b["year"],
            "bin": b["bin"],
            "status": b["status"],
            **b["values"],
            "peer_mean": b["peer_mean"],
            "gap": b["gap"],
            "relative_gap": b["relative_gap"],
        }
        for b in result["bins"]
    ]
    files = {
        "annual.csv": csv_data(annual).encode(),
        "event_math.py": Path(event_math.__file__).read_bytes(),
        "replay.py": REPLAY.encode(),
        "observations.json": store.encode(rows),
        "result.json": store.encode(result),
    }
    meta = {
        "format": "event-time-1",
        "plan": settings,
        "marker": marker,
        "indicator": spec,
        "snapshot": snapshot,
        "versions": versions(),
        "query": store.SQL,
        "parameters": params,
        "countries": {c: sources.COUNTRIES[c] for c in scope.countries},
        "source": {
            k: rows[0][k]
            for k in (
                "source",
                "url",
                "sha256",
                "metadata_sha256",
                "metadata_url",
                "release",
                "retrieved",
                "attribution",
                "license",
                "frequency",
                "base",
                "scale",
                "currency",
            )
        },
        "methods": [
            "Descriptive only. No causal effect inferred. A date is not evidence of exposure. No treatment or control status assigned.",
            "Annual bin = year minus marker year. Exclude bin zero and every incomplete year. Each peer and each included year has equal weight within its respective mean.",
            "Gap = focal minus fixed peer mean. Relative gap subtracts the gap at bin -1 only if complete. Change = after mean minus before mean in original units.",
            "Pretrend = ordinary least squares slope of the gap against actual year with an intercept, requiring at least three common pre-years. No parallel trends assumption established.",
            "Placebo = mean gap in bins -2 and -1 minus mean gap in bins -5 and -4. Requires all four bins. The pseudo-marker at -3 is excluded from this diagnostic.",
            "Annual values, prior trends, other shocks, reporting gaps and selection of peers or windows can change the comparison.",
        ],
        "digests": {n: store.digest(b) for n, b in files.items()},
    }
    identity = store.digest(store.encode(meta))
    meta["id"] = identity
    if expected_id is None:
        return {"manifest": meta, "result": result}
    if expected_id != identity:
        raise ValueError(
            "The release or calculation changed. Run the comparison again."
        )
    files["manifest.json"] = store.encode(meta)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in files.items():
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()
