"""One loopback ASGI process. REST and Shiny use the same typed computation."""

import asyncio
import json

from fastapi import FastAPI, Query, Response
from fastapi import Request as HttpRequest
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from shiny import App, reactive, ui
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import copilot, eurostat, events, law, quality, sources, store, stories, uk
from .report import compute
from .store import ROOT, Request, bundled, refresh

app = FastAPI(title="civitas-atlas-42", version="1.0", docs_url=None, redoc_url=None)
WEB = ROOT / "web"
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


class LocalOrigin:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] in {"http", "websocket"}:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin", b"")
            host = headers.get(b"host", b"")
            if origin and origin != b"http://" + host:
                if scope["type"] == "websocket":
                    return await send({"type": "websocket.close", "code": 1008})
                return await Response("Cross-origin requests disabled", 403)(
                    scope, receive, send
                )
            if scope["type"] == "http" and scope["method"] == "POST":
                if not headers.get(b"content-type", b"").startswith(
                    b"application/json"
                ):
                    return await Response("Send JSON", 415)(scope, receive, send)
                if (
                    int(headers.get(b"content-length", b"0")) > 16384
                    or b"transfer-encoding" in headers
                ):
                    return await Response("Body too large", 413)(scope, receive, send)
        await self.app(scope, receive, send)


app.add_middleware(LocalOrigin)


@app.middleware("http")
async def headers(req: HttpRequest, call_next):
    res = await call_next(req)
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Referrer-Policy"] = "no-referrer"
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; connect-src 'self' ws://127.0.0.1:* ws://localhost:*; "
        "base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'self'"
    )
    if req.url.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    return res


def explain(exc):
    if isinstance(exc, ValidationError):
        return "Invalid request. Check the series, countries and years."
    if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError):
        return str(exc)[:240]
    return (
        "Operation unavailable. Check the local setup or try the official source later."
    )


@app.exception_handler(ValueError)
def invalid(req, exc):
    return JSONResponse({"detail": explain(exc)}, status_code=422)


@app.get("/font.css", include_in_schema=False)
def local_font():
    # Also resolve Shiny Bootstrap's relative font import for CSS clients.
    return Response(
        '@font-face{font-family:Manrope;src:url(/assets/vendor/manrope.woff2) format("woff2");font-weight:200 800;font-display:swap}',
        media_type="text/css",
    )


@app.get("/api/v1/quality")
def indicator_quality(
    series: str = Query(max_length=60),
    countries: str = Query(max_length=47),
    start: int = Query(ge=2000),
    end: int = Query(le=2024),
):
    return quality.inspect(series, countries.split(","), start, end)


@app.get("/api/v1/quality/manifest")
def pinned_manifest(sha256: str = Query(pattern="^[0-9a-f]{64}$")):
    data = (sources.DATA / "manifest.json").read_bytes()
    if store.digest(data) != sha256:
        raise ValueError("Pinned manifest changed. Check the installed release.")
    return Response(data, media_type="application/json")


@app.get("/api/v1/catalog")
def catalog():
    key = bundled()
    table = store.read(key)
    years = table["year"].to_pylist()
    return {
        "series": sources.series(),
        "countries": sources.COUNTRIES,
        "registry": json.loads(store.DATASET.read_text()),
        "laws": law.search(""),
        "model": copilot.MODEL_ON,
        "snapshot": key,
        "start": min(years),
        "end": max(years),
        "count": table.num_rows,
        "missing": table["value"].null_count,
    }


@app.post("/api/v1/analyze")
def analyze(req: Request):
    return compute(req)


@app.post("/api/v1/export")
def export(req: Request):
    return Response(
        compute(req, True),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="civitas-research.zip"'},
    )


def external(fn, *args):
    try:
        return fn(*args)
    except Exception as exc:
        raise ValueError(explain(exc)) from exc


@app.post("/api/v1/refresh")
def live(req: Request):
    key = external(refresh, req.plan)
    return compute(req.model_copy(update={"snapshot": key}))


@app.get("/api/v1/eurostat")
def housing():
    return eurostat.rows()


@app.post("/api/v1/eurostat")
def housing_live():
    return external(eurostat.live)


@app.get("/api/v1/eurostat/evidence")
def housing_raw(sha256: str = Query(pattern="^[0-9a-f]{64}$")):
    return Response(
        eurostat.evidence(sha256),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="eurostat-ilc_lvho07a.json"'
        },
    )


@app.post("/api/v1/event-time")
def event_time(plan: events.EventPlan):
    return events.calculate(plan)


@app.post("/api/v1/event-time/export")
def export_event(
    plan: events.EventPlan, study_id: str = Query(pattern="^[0-9a-f]{64}$")
):
    return Response(
        events.calculate(plan, study_id),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="event-time.zip"'},
    )


@app.post("/api/v1/study")
def study(req: stories.Study):
    return stories.study(req)


@app.post("/api/v1/study/export")
def export_study(req: stories.Study):
    return Response(
        stories.study(req, True),
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="civitas-atlas-42-study.zip"'
        },
    )


@app.get("/favicon.ico", include_in_schema=False)
def no_favicon():
    return Response(status_code=204)


@app.post("/api/v1/plan")
def plan(prompt: copilot.Prompt):
    return external(copilot.propose, prompt)


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(default="", max_length=120)


@app.post("/api/v1/discover/canada")
def discover(search: Search):
    return external(sources.discover, search.query)


@app.get("/api/v1/law")
def find(
    q: str = Query(default="", max_length=120),
    jurisdiction: str = Query(default="USA", pattern="^(USA|GBR|all)$"),
    record: str = Query(default="", max_length=64),
):
    return law.search(q, jurisdiction, record)


@app.get("/api/v1/law/uk/{key}")
def uk_document(key: str):
    item, raw = uk.load(key)
    return Response(
        raw,
        media_type="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{item["id"]}.xml"'},
    )


@app.post("/api/v1/discover/scotus")
def discover_law(search: Search):
    return external(law.discover, search.query)


@app.post("/api/v1/law/pdf")
def document(search: Search):
    return Response(
        external(law.retrieve, search.query),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="official-record.pdf"'},
    )


def server(input, output, session):
    @reactive.extended_task
    async def analyze_task(payload):
        seq = payload.get("seq")
        try:
            req = Request.model_validate_json(json.dumps(payload["request"]))
            return {"seq": seq, "data": await asyncio.to_thread(compute, req)}
        except (ValueError, TypeError, KeyError, RuntimeError, OSError) as exc:
            return {"seq": seq, "error": explain(exc)}

    @reactive.effect
    @reactive.event(input.analysis_request)
    def run():
        analyze_task(input.analysis_request())

    @reactive.effect
    async def deliver():
        await session.send_custom_message("atlas_result", analyze_task.result())


def interface():
    head = ui.tags.head(
        ui.tags.meta(name="viewport", content="width=device-width, initial-scale=1"),
        ui.tags.link(rel="stylesheet", href="/assets/context.css"),
        ui.tags.link(rel="stylesheet", href="/assets/style.css"),
        ui.tags.link(rel="stylesheet", href="/assets/event_time.css"),
        ui.tags.script(src="/assets/vendor/echarts.min.js", defer=True),
        ui.tags.script(src="/assets/vendor/lucide.min.js", defer=True),
        ui.tags.script(src="/assets/main.js", type="module"),
    )
    return ui.page_bootstrap(
        head,
        ui.HTML((WEB / "shell.html").read_text()),
        title="civitas-atlas-42",
        lang="en",
    )


app.mount("/assets", StaticFiles(directory=WEB), name="assets")
app.mount("/", App(interface(), server))
