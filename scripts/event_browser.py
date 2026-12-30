"""Local Chromium tests through run.sh. Reuse the native launcher and no external data."""

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile

import browser
from playwright.sync_api import expect


def exercise(page):
    errors = []
    page.set_default_timeout(12000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(browser.BASE)
    page.locator("#plot svg").wait_for(timeout=20000)
    page.add_script_tag(path=str(browser.ROOT / "node_modules/axe-core/axe.min.js"))

    def click(action, value=""):
        selector = f'[data-action="{action}"]'
        if value:
            selector += f'[data-value="{value}"]'
        page.locator(selector).first.click()

    def apply():
        click("event-run")
        expect(page.locator("#event-state")).to_contain_text("Applied ·")
        expect(page.locator("#event-summary")).to_be_focused()

    def audit(label):
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth+1"
        )
        assert page.evaluate(
            "document.querySelector('#event-input').scrollWidth <= document.querySelector('#event-input').clientWidth+1"
        )
        issues = page.evaluate(
            """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(x=>[x.id,x.nodes.map(n=>n.target)])"""
        )
        print(label, "axe", issues, flush=True)
        page.screenshot(path=browser.OUT / (label + ".png"), full_page=True)
        assert not issues

    expect(page.locator("body")).to_contain_text("57 of 75")
    click("nav", "law")
    click("law", "govinfo-111publ5")
    click("event-use")
    expect(page.locator("#event-marker")).to_have_value("govinfo-111publ5")
    page.select_option("#event-marker", "govinfo-117publ58")
    apply()
    result = page.locator("#event-summary")
    expect(result).to_contain_text("US Enactment · 2021-11-15")
    expect(result).to_contain_text("5 / 5 before · 3 / 3 after")
    expect(result).to_contain_text("+4,147.31")
    expect(result).to_contain_text("No causal effect inferred")
    expect(page.locator(".top [data-action=export]")).to_be_hidden()
    page.locator("[name=event-peer][value=AUS]").uncheck()
    page.select_option("#event-before", "3")
    page.select_option("#event-after", "2")
    expect(page.locator("#event-state")).to_contain_text("Unapplied")
    expect(result).to_contain_text("+4,147.31")
    apply()
    expect(result).to_contain_text("3 / 3 before · 2 / 2 after")
    expect(result).to_contain_text("+3,297.06")
    expect(result).not_to_contain_text("Australia")
    expect(page.locator("#event-table tbody tr")).to_have_count(6)
    expect(page.locator("#event-table tbody tr").nth(3)).to_contain_text("marker year")
    document_link = page.locator('#event-result a[href*="govinfo.gov"]')
    expect(document_link).to_have_attribute("href", re.compile(".*#page=1$"))
    document_link.locator("xpath=ancestor::details/summary").click()
    expect(document_link).to_be_visible()
    document_link.locator("xpath=ancestor::details/summary").click()
    page.mouse.move(0, 0)
    page.wait_for_timeout(250)
    page.evaluate("window.scrollTo(0,0)")
    audit("event-time")
    page.locator("[name=event-peer][value=CAN]").uncheck()
    click("event-run")
    expect(page.locator("#event-state")).to_contain_text("Previous results")
    with page.expect_download() as dl:
        click("event-export")
    with (
        zipfile.ZipFile(dl.value.path()) as archive,
        tempfile.TemporaryDirectory() as tmp,
    ):
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["plan"]["peers"] == ["CAN"] and manifest["plan"]["before"] == 3
        assert manifest["marker"]["date_kind"] == "Enactment"
        for path, sha in manifest["digests"].items():
            assert hashlib.sha256(archive.read(path)).hexdigest() == sha
        rows = list(csv.DictReader(io.StringIO(archive.read("annual.csv").decode())))
        assert (
            len(rows) == 6
            and rows[3]["gap"] == ""
            and rows[3]["USA"]
            and rows[3]["year"] == "2021"
        )
        archive.extractall(tmp)
        subprocess.run([sys.executable, "replay.py"], cwd=tmp, check=True)
    page.locator("[name=event-peer][value=CAN]").check()
    page.select_option("#event-focal", "JPN")
    page.select_option("#event-outcome", "SI.POV.GINI")
    page.select_option("#event-marker", "scotus-22-1008")
    apply()
    expect(result).to_contain_text("Japan")
    expect(result).to_contain_text("US Decision · 2024")
    expect(result).to_contain_text("0 / 2 after")
    expect(page.locator("#event-table")).to_contain_text("outside release")
    expect(page.locator("#event-baseline")).to_contain_text("unavailable")
    page.select_option("#event-marker", "")
    page.fill("#event-date", "2019-02-01")
    page.select_option("#event-outcome", "NY.GDP.PCAP.KD")
    page.set_viewport_size({"width": 320, "height": 844})
    apply()
    expect(result).to_contain_text("Hypothetical · 2019-02-01")
    expect(result).not_to_contain_text("US Decision")
    page.wait_for_timeout(250)
    audit("event-mobile")
    page.set_viewport_size({"width": 1440, "height": 1000})
    click("nav", "studio")
    expect(page.locator("body")).to_contain_text("57 of 75")
    expect(page.locator(".top [data-action=export]")).to_be_visible()
    assert not errors, errors
    print(
        "EVENT BROWSER PASSED · US and Canada 3/3 before, 2/2 after, gap change +3,297.06 · hypothetical and outside-release checks passed"
    )


if __name__ == "__main__":
    browser.accept = exercise
    browser.main()
