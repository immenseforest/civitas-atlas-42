"""Exercise the actual public directory over a temporary allowlisted loopback HTTP service."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

if __package__:
    from . import web_edition
else:
    import web_edition

ROOT = Path(__file__).resolve().parents[1]
DIST = web_edition.DIST
OUT = ROOT / "artifacts"


class StaticFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def _check_files():
    files = web_edition.release()
    web_edition.verify(DIST, files)
    data = json.loads(files["data.json"])
    assert len(data["catalog"]["series"]) == 25
    assert all(m["license_type"] == "CC BY-4.0" for m in data["catalog"]["series"])
    assert len(data["rows"]) == 7500
    assert sum(r["value"] is None for r in data["rows"]) == 518
    assert all(
        set(r) == {"country", "series", "year", "unit", "status", "value"}
        for r in data["rows"]
    )
    assert all("CC BY 4.0" in ref["attribution"] for ref in data["sources"])
    assert all(
        urlsplit(ref["url"]).hostname == "api.worldbank.org" for ref in data["sources"]
    )
    for unavailable in (
        b"/api/v1",
        b"localStorage",
        b"file://",
        b"mark.svg",
        b"favicon",
        b"copilot",
        b"prompt",
        b"/workspace/",
    ):
        sample = files.copy()
        sample["public.js"] += b"\n//" + unavailable
        try:
            web_edition.review(sample)
        except ValueError:
            continue
        raise AssertionError("Release guard missed " + repr(unavailable))
    return files


def _browser(pw):
    chrome = os.getenv("CHROMIUM")
    if (
        not chrome
        and sys.platform.startswith("linux")
        and (ROOT / "node_modules/@sparticuz/chromium").is_dir()
    ):
        chrome = subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                'import chromium from "@sparticuz/chromium";console.log(await chromium.executablePath())',
            ],
            text=True,
            cwd=ROOT,
        ).strip()
    return pw.chromium.launch(headless=True, executable_path=chrome)


def accept(page, base, allowed):
    errors = []
    requested = set()

    def intercept(route):
        u = urlsplit(route.request.url)
        if (
            u.scheme + "://" + u.netloc != base
            or u.path not in allowed
            or u.query
            or route.request.method != "GET"
        ):
            errors.append("Unexpected request to " + u.netloc + u.path)
            return route.abort()
        requested.add(u.path)
        route.continue_()

    page.context.route("**/*", intercept)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "console",
        lambda msg: errors.append(msg.text[:320]) if msg.type == "error" else None,
    )
    page.on("websocket", lambda ws: errors.append("Unexpected socket"))
    page.on("requestfailed", lambda req: errors.append("Failed request " + req.url))
    page.on(
        "response",
        lambda res: (
            errors.append(str(res.status) + " " + res.url)
            if res.status >= 400
            else None
        ),
    )
    page.set_default_timeout(7000)
    page.goto(base + "/")
    page.locator("#plot svg").wait_for(timeout=15000)
    page.evaluate("document.fonts.ready")
    page.evaluate(
        (ROOT / "node_modules/axe-core/axe.min.js").read_text(encoding="utf-8")
        + "\n;void 0;"
    )
    main = page.locator("main")

    def act(action, value=None):
        sel = f'[data-action="{action}"]'
        if value is not None:
            sel += f'[data-value="{value}"]'
        page.locator(sel).first.click()

    def check(label, shot=False):
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(240)
        overflow = page.evaluate(
            "document.documentElement.scrollWidth-window.innerWidth"
        )
        assert overflow <= 1, (label, overflow)
        if shot:
            page.screenshot(
                path=OUT / f"web-{label}.png", full_page=True, animations="disabled"
            )
        issues = page.evaluate("""async()=> (await axe.run(document,{
            runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}
        })).violations.map(v=>[v.id,v.nodes.slice(0,3).map(n=>[n.target,n.failureSummary])])""")
        if issues:
            errors.append((label, issues))
        print(label, "axe", issues, flush=True)

    def summary(n, r):
        expect(main).to_contain_text(f"{n} of 75 country-years included")
        expect(page.locator(".kpi")).to_have_text(r)

    summary(57, "+0.709")
    expect(page.locator('link[rel*="icon"]')).to_have_count(0)
    expect(page.locator("footer")).to_contain_text("CC BY 4.0")
    assert page.evaluate("document.fonts.check('14px Manrope')")
    def australia_trace():
        page.locator("#plot svg").wait_for()
        return page.evaluate("""() => {
            const view = window.echarts.getInstanceByDom(document.querySelector('#plot'))
            const s = view.getOption().series.find(x=>x.name==='Australia')
            return [s.symbol, s.itemStyle.color]
        }""")

    check("studio", True)
    trace = australia_trace()
    assert trace[0] == "diamond" and trace[1].lower() == "#8799d6", trace
    act("remove-country","CAN")
    expect(page.locator(".countrytag")).to_have_count(2)
    assert australia_trace() == trace
    act("reset")
    act("about")
    expect(page.locator("#modbody")).to_contain_text("file exports are unavailable")
    act("close")
    page.locator("#help-mode").click()
    act("dates")
    expect(page.locator("#atlas-hint")).to_be_visible()
    expect(page.locator("#modal")).not_to_be_visible()
    page.keyboard.press("Escape")
    act("dates")
    page.locator("#strict").check()
    act("applydates")
    summary(27, "+0.530")
    act("chart", "table")
    rows = main.locator("table").first.locator("tbody tr")
    assert rows.count() == 75
    assert (
        rows.evaluate_all(
            "rows=>rows.filter(r=>r.lastChild.textContent==='Yes').length"
        )
        == 27
    )
    act("reset")
    act("use-split")
    expect(page.locator("#modbody")).to_contain_text("Australia")
    act("close")
    act("focus")
    page.fill("#countryq", "Japan")
    act("single", "JPN")
    expect(main).to_contain_text("Country profile")
    expect(page.locator("[data-action=legend]")).to_have_count(1)
    check("focus")
    act("compare")
    summary(57, "+0.709")
    act("legend", "CAN")
    summary(57, "+0.709")
    act("countries")
    act("group", "CAN,AUS,USA")
    act("applycountries")
    act("measure", "y")
    page.fill("#measureq", "life expectancy")
    act("sety", "SP.DYN.LE00.IN")
    expect(main).to_contain_text("Life expectancy")
    for kind in ("scatter", "bars", "heat", "trend"):
        act("chart", kind)
        expect(page.locator("#plot svg")).to_be_visible()
    act("inspect", "Evidence")
    act("lineage")
    expect(page.locator("#modbody")).to_contain_text("api.worldbank.org")
    act("close")
    act("reset")
    act("mix")
    expect(page.locator("#study-b")).to_have_value("AUS")
    page.select_option("#study-y", "SI.POV.GINI")
    page.select_option("#study-lag", "1")
    expect(page.locator("#draft-status")).to_contain_text("Unapplied")
    act("scan")
    act("evidence")
    evidence = page.locator("#study-evidence")
    expect(evidence).to_be_visible()
    aligned = evidence.locator("tbody tr")
    assert aligned.count() == 24
    assert aligned.evaluate_all(
        "rows=>rows.every(r=>Number(r.cells[3].textContent)-Number(r.cells[0].textContent)===1)"
    )
    expect(evidence).to_contain_text("SHA-256")
    assert evidence.locator('a[href^="https://api.worldbank.org/"]').count() >= 2
    check("mix")
    act("patterns")
    act("recipe", "0")
    expect(page.locator("[data-action=recipe].active")).to_have_count(1)
    expect(main).to_contain_text("Pattern candidates")
    check("patterns", True)
    act("candidate", "0")
    act("lead", "2")
    expect(page.locator("#study-lag")).to_have_value("-1")
    act("countries")
    page.locator('[name="country"][value="USA"]').uncheck()
    act("applycountries")
    expect(page.locator("[data-action=patterns]")).to_have_attribute(
        "aria-pressed", "true"
    )
    expect(page.locator(".countrytag")).to_have_count(2)
    act("remove-country", "AUS")
    expect(page.locator("[data-action=patterns]")).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".countrytag")).to_have_count(1)
    expect(main).to_contain_text("Pattern candidates")
    act("custom-fields")
    act("apply-fields")
    page.set_viewport_size({"width": 375, "height": 844})
    check("narrow patterns")
    act("mix")
    check("narrow mix")
    act("reset")
    summary(57, "+0.709")
    for width in [340, 390, 768, 1024]:
        page.set_viewport_size({"width": width, "height": 850})
        page.wait_for_timeout(150)
        assert page.evaluate(
            "document.documentElement.scrollWidth<=window.innerWidth+1"
        ), width
        if width == 390:
            check("mobile", True)
    assert {
        "/vendor/manrope.woff2",
        "/vendor/echarts.min.js",
        "/data.json",
    } <= requested
    assert page.evaluate(
        "!localStorage.length && !sessionStorage.length && !document.cookie"
    )
    assert not errors, errors
    print(
        "Passed four study modes, 57→27 pairs, lags and evidence.",
        len(requested),
        "static paths, no external requests.",
    )


def main():
    assets = _check_files()
    OUT.mkdir(exist_ok=True)
    handler = partial(StaticFiles, directory=str(DIST))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = _browser(pw)
                try:
                    page = browser.new_page(
                        viewport={"width": 1440, "height": 1024},
                        service_workers="block",
                        reduced_motion="reduce",
                    )
                    accept(
                        page,
                        "http://127.0.0.1:" + str(http.server_port),
                        {"/"} | {"/" + name for name in assets},
                    )
                finally:
                    browser.close()
        finally:
            http.shutdown()
            thread.join(timeout=3)


if __name__ == "__main__":
    main()
