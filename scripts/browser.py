"""Browser acceptance suite. Launch through run.sh in an isolated process group."""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ["NO_PROXY"] = "localhost,127.0.0.1"
BASE = "http://127.0.0.1:8976"
OUT = ROOT / "artifacts"
OUT.mkdir(exist_ok=True)
ERRORS = []


def accept(page):
    page.set_default_timeout(6000)
    page.on("pageerror", lambda error: ERRORS.append(str(error)))
    page.on(
        "console",
        lambda msg: (
            print(msg.type, msg.text[:350])
            if msg.type in ["error", "warning"]
            else None
        ),
    )
    page.on("requestfailed", lambda req: print("FAILED", req.url[:200]))
    page.on(
        "response",
        lambda r: print("HTTP", r.status, r.url) if r.status >= 400 else None,
    )
    frames = []
    page.on(
        "websocket",
        lambda ws: ws.on(
            "framereceived", lambda frame: frames.append(str(frame)[:200])
        ),
    )
    page.goto(BASE)
    page.locator("#plot svg").wait_for(timeout=15000)
    page.evaluate("document.fonts.ready")
    print(page.locator("body").inner_text()[:560])
    page.screenshot(path=OUT / "studio.png", full_page=True)
    print("Errors", ERRORS)
    expect(page.locator("#plot svg")).to_be_visible()
    page.add_script_tag(path=str(ROOT / "node_modules/axe-core/axe.min.js"))
    issues = page.evaluate(
        """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(x=>[x.id,x.nodes.map(n=>n.target)])"""
    )
    print("Accessibility issues", issues)
    assert not issues, issues
    print("WebSocket", len(frames))
    if os.environ.get("PREVIEW"):
        return
    exercise(page, frames)


def exercise(page, frames):
    import zipfile

    def act(a, v=None):
        target = f'[data-action="{a}"]'
        if v is not None:
            target += f'[data-value="{v}"]'
        page.locator(target).first.click()

    def wait(text):
        expect(page.locator("body")).to_contain_text(text)

    def check(name, shot=True):
        page.mouse.move(1, 1)
        page.wait_for_timeout(250)
        overflow = page.evaluate(
            "document.documentElement.scrollWidth - window.innerWidth"
        )
        assert overflow <= 1, (name, overflow)
        if page.locator("#mini").count():
            assert page.locator("#mini").evaluate(
                "e=>e.getBoundingClientRect().right<=window.innerWidth"
            ), name
        if shot:
            page.screenshot(path=OUT / (name + ".png"), full_page=True)
        if name in {"1180", "1024", "870", "740", "340"}:
            return
        issues = page.evaluate(
            """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(x=>[x.id,x.nodes.map(n=>n.target)])"""
        )
        print(name, "axe", issues)
        if issues:
            ERRORS.append(str(issues))

    # Buttons are reached using only keyboard navigation from the skip link.
    page.keyboard.press("Tab")
    expect(page.locator(".skip")).to_be_focused()
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    expect(page.locator(".studybar .atlas-help").first).to_be_focused()
    expect(page.locator("#atlas-hint")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#atlas-hint")).to_be_hidden()
    page.keyboard.press("Tab")
    expect(page.locator(".modebar [data-action=focus]")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#countryq")).to_be_focused()
    page.keyboard.type("AUS")
    page.keyboard.press("ArrowDown")
    expect(page.locator("[data-action=single][data-value=AUS]")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("[data-action=pickfocus]")).to_contain_text("Australia")
    act("compare")
    expect(page.locator(".countrytag")).to_have_count(3)
    wait("57 of 75")
    act("dates", "")
    page.locator("#strict").check()
    act("applydates")
    wait("27 of 75")
    assert any("atlas_result" in f for f in frames), "Missing Shiny reactive result"
    act("undo")
    wait("57 of 75")
    act("redo")
    wait("27 of 75")
    act("undo")
    wait("57 of 75")
    act("chart", "scatter")
    wait("Complete pairs")
    act("inspect", "Methods")
    wait("Two-way fixed effects")
    await_plot = page.locator("#plot svg")
    expect(await_plot).to_be_visible()
    check("scatter")
    act("inspect", "Evidence")
    act("lineage")
    expect(page.locator("#modbody pre")).to_contain_text("sha256")
    act("close")
    act("inspect", "Overview")
    for t in ["bars", "heat", "map", "table", "trend"]:
        act("chart", t)
        if t == "table":
            wait("Paired observations")
            expect(page.locator("tbody").first.locator("tr")).to_have_count(75)
        else:
            expect(await_plot).to_be_visible()
        if t == "map":
            page.locator("#mapyear").select_option("2020")
            expect(page.locator("#plot svg path").first).to_be_visible()
            check("map")
    act("growth")
    wait("Year-over-year")
    act("growth")
    act("legend", "CAN")
    wait("Hidden countries")
    act("legend", "CAN")
    page.locator('[data-axis="x"]').drag_to(page.locator('[data-axis="y"]'))
    expect(page.locator('[data-axis="x"]')).to_contain_text("Gini")
    act("swap")
    expect(page.locator('[data-axis="x"]')).to_contain_text("GDP")
    act("nav", "law")
    page.locator("#lawq").fill("Corner Post")
    expect(page.locator("#lawlist button")).to_have_count(1)
    page.locator("#lawlist button").click()
    wait("603 U.S. 799")
    expect(page.locator(".document a").first).to_have_attribute(
        "href", __import__("re").compile(r"^https://www\.supremecourt\.gov/.+#page=7$")
    )
    page.locator("#lawq").fill("")
    expect(page.locator("#lawlist button")).to_have_count(8)
    check("law")
    if all((ROOT / "data/law" / (key + ".xml")).is_file() for key in ("ukpga-2008-27-s1", "ukpga-2008-27-s4")):
        page.select_option("#law-scope", "GBR")
        expect(page.locator("#lawlist button")).to_have_count(2)
        page.locator("#lawq").fill("2008 c 27 s 1")
        expect(page.locator("#lawlist button")).to_have_count(1)
        expect(page.locator("#reader")).to_contain_text("at least 80% lower")
        expect(page.locator("#reader")).to_contain_text("Enactment · 2008-11-26")
        expect(page.locator("#reader [data-action=pin]")).to_have_count(0)
        check("uk-law")
        with page.expect_download() as xml:
            page.locator("#reader a[download]").click()
        assert (
            xml.value.path().read_bytes()
            == (ROOT / "data/law/ukpga-2008-27-s1.xml").read_bytes()
        )
        page.select_option("#law-record", "ukpga-2008-27-s4")
        expect(page.locator("#reader")).to_contain_text("No matching evidence")
        page.locator("#lawq").fill("carbon")
        expect(page.locator("#reader")).to_contain_text("five years")
        page.locator("#lawq").fill("")
        page.select_option("#law-scope", "USA")
        expect(page.locator("#lawlist button")).to_have_count(8)
        print("UK provision, no-match, filter, XML and US return passed")
    else:
        page.select_option("#law-scope", "GBR")
        expect(page.locator("#lawlist")).to_contain_text("fetch_uk_evidence.py")
        page.select_option("#law-scope", "USA")
        expect(page.locator("#lawlist button")).to_have_count(8)
        print("Optional UK evidence absent; explicit setup message and US return passed")
    act("law", "govinfo-117publ58")
    act("pin", "govinfo-117publ58")
    wait("No effect inferred")
    check("event", False)
    act("save")
    page.locator("#viewname").fill("Infrastructure and living standards")
    act("savego")
    expect(page.locator("#recent")).to_contain_text("Infrastructure")
    act("nav", "reports")
    check("reports", False)
    act("restore", "0")
    wait("No effect inferred")
    act("export")
    with page.expect_download() as item:
        act("download")
    with zipfile.ZipFile(item.value.path()) as bundle:
        assert "observations.parquet" in bundle.namelist()
        assert (
            json.loads(bundle.read("manifest.json"))["event"]["id"]
            == "govinfo-117publ58"
        )
        assert "Infrastructure and living standards" not in str(
            bundle.read("manifest.json")
        )
    print("ZIP downloaded and checked")
    act("copilot")
    act("example")
    act("plan")
    act("applyplan")
    expect(page.locator('[data-axis="x"]')).to_contain_text("Education")
    wait("2005 – 2021")
    expect(page.locator("[data-action=pickfocus]")).to_contain_text("Canada")
    act("compare")
    if not page.locator("#modal").is_visible():
        page.locator(".countrytag").first.wait_for()
        act("countries")
    act("group", "")
    page.locator('input[value="CAN"]').check()
    page.locator('input[value="AUS"]').check()
    act("applycountries")
    expect(page.locator(".countrytag")).to_have_count(2)
    expect(page.locator(".selection")).to_contain_text("Australia")
    act("nav", "discover")
    act("reset")
    wait("57 of 75")
    act("nav", "discover")
    act("quality", "SI.POV.GINI")
    profile = page.locator("#quality-summary")
    expect(profile).to_contain_text("57 / 75 reported · 18 missing")
    expect(profile.locator("tr").filter(has_text="Canada")).to_contain_text(
        "2022 · 31.5"
    )
    expect(profile).to_contain_text("57 paired rows")
    href = page.locator("#pinned-source").get_attribute("href")
    import hashlib

    raw = page.request.get(BASE + href).body()
    assert hashlib.sha256(raw).hexdigest() == href.split("=")[1]
    assert any(item["series"] == "SI.POV.GINI" for item in json.loads(raw))
    check("quality")
    act("close")
    page.locator("#filter").fill("CPI")
    act("setx", "v41693271")
    wait("Adapted from Statistics Canada")
    act("nav", "sources")
    page.locator("#filter").fill("Eurostat")
    expect(page.locator(".cards article:visible").first).to_contain_text("Eurostat")
    page.keyboard.press("Control+k")
    page.locator("#globalq").fill("Corner Post")
    page.keyboard.press("Enter")
    wait("603 U.S. 799")
    page.reload()
    page.add_script_tag(path=str(ROOT / "node_modules/axe-core/axe.min.js"))
    wait("57 of 75")
    expect(page.locator("#recent")).to_contain_text("Infrastructure")
    # Align two countries, edit a lag, inspect a ranked pair, persist and replay.
    act("mix")
    expect(page.locator("#study-b")).to_be_visible()
    page.locator("#study-b").select_option("USA")
    page.locator("#study-lag").select_option("1")
    expect(page.locator("#draft-status")).to_contain_text("Unapplied")
    act("scan")
    expect(page.locator("#observation .eyebrow")).to_contain_text("lag 1")
    expect(page.locator("#observation h2").first).to_contain_text("United States")
    check("mix")
    act("patterns")
    page.locator(".recipebar").wait_for()
    act("recipe", "0")
    expect(page.locator(".recipebar [data-value='0']")).to_have_class(
        __import__("re").compile("active")
    )
    page.locator("[data-action=candidate]").first.wait_for()
    check("patterns")
    act("candidate", "0")
    expect(page.locator("#observation")).to_be_focused()
    act("evidence")
    expect(page.locator("#study-evidence summary")).to_be_focused()
    expect(page.locator("#study-evidence tbody tr").first).to_be_visible()
    heading = page.locator("#observation h2").first.inner_text()
    act("add-story")
    act("nav", "reports")
    expect(page.locator("[data-action=restore-study]").first).to_be_visible()
    page.reload()
    page.locator("#plot svg").wait_for()
    page.add_script_tag(path=str(ROOT / "node_modules/axe-core/axe.min.js"))
    act("nav", "reports")
    act("restore-study", "0")
    expect(page.locator("#observation h2").first).to_have_text(heading)
    with page.expect_download() as report:
        act("story-export")
    with (
        zipfile.ZipFile(report.value.path()) as study,
        tempfile.TemporaryDirectory() as temp,
    ):
        meta = json.loads(study.read("manifest.json"))
        assert meta["plan"]["mode"] == "patterns" and meta["sources"]
        # Compare executable files to this checkout before running exported code.
        from atlas.stories import REPLAY

        files = {
            "replay.py": REPLAY.encode(),
            "discovery.py": (ROOT / "atlas/discovery.py").read_bytes(),
            "analysis.py": (ROOT / "atlas/analysis.py").read_bytes(),
        }
        for name, data in files.items():
            assert study.read(name) == data
        for name in (
            *files,
            "manifest.json",
            "observations.json",
            "result.json",
            "pairs.csv",
        ):
            (Path(temp) / name).write_bytes(study.read(name))
        result = subprocess.run(
            [sys.executable, "-B", "replay.py"],
            cwd=temp,
            capture_output=True,
            text=True,
            check=True,
            timeout=40,
        )
        assert meta["study_id"] in result.stdout
        print(result.stdout.strip())
    act("reset")
    wait("57 of 75")
    for width in [1180, 1024, 870, 768, 740, 390, 340, 320]:
        page.set_viewport_size({"width": width, "height": 844})
        check("mobile" if width == 390 else str(width), width == 390)
    act("menu")
    act("nav", "discover")
    wait("Search Open Canada")
    page.set_viewport_size({"width": 1440, "height": 1000})
    if os.environ.get("CIVITAS_LIVE") == "1":
        page.set_default_timeout(60000)
        act("canada")
        page.locator("#remoteq").fill("population")
        act("remotego")
        page.locator("#external a").first.wait_for()
        act("close")
        act("nav", "law")
        act("court")
        page.locator("#remoteq").fill("Corner Post")
        act("remotego")
        page.locator("#external a").first.wait_for()
        act("close")
        act("nav", "studio")
        act("refresh")
        act("fetchlive")
        page.get_by_text("Live snapshot", exact=True).wait_for()
        print("Live smoke passed")
    assert not ERRORS, ERRORS
    print("BROWSER ACCEPTANCE PASSED")


def main():
    chrome = os.environ.get("CHROMIUM")
    if not chrome and (ROOT / "node_modules/@sparticuz/chromium").is_dir():
        chrome = subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                'import chromium from "@sparticuz/chromium"; console.log(await chromium.executablePath())',
            ],
            text=True,
        ).strip()
    with open(OUT / "browser-server.log", "w") as out:
        server = subprocess.Popen(
            ["./run.sh"], env={**os.environ, "PORT": "8976"}, stdout=out, stderr=out
        )
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(BASE, timeout=1) as res:
                        if res.status == 200:
                            break
                except OSError:
                    time.sleep(0.15)
            else:
                raise RuntimeError(
                    "Launcher unavailable. Check artifacts/browser-server.log."
                )
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=chrome, headless=True)
                page = browser.new_page(
                    viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
                )
                accept(page)
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=8)


if __name__ == "__main__":
    main()
