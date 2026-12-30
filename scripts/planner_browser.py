"""Focused Chromium check via the project launcher."""

import browser
from playwright.sync_api import expect


def check(page):
    page.goto(browser.BASE)
    page.locator("#plot svg").wait_for(timeout=25000)

    def act(name):
        page.locator(f"[data-action={name}]").first.click(timeout=7000)

    x = page.locator("[data-axis=x]")
    expect(x).to_contain_text("GDP")
    act("copilot")
    act("example")
    act("plan")
    preview = page.locator("#proposal")
    expect(preview).to_contain_text("Preview · Rules")
    expect(preview).to_contain_text("CAN · 2005–2021")
    expect(x).to_contain_text("GDP")
    page.screenshot(path=browser.OUT / "planner.png")
    page.locator("#question").fill("GDP vs rent Canada")
    expect(page.locator("[data-action=applyplan]")).to_have_count(0)
    act("plan")
    expect(page.locator("#moderror")).to_contain_text("Unsupported")
    expect(x).to_contain_text("GDP")
    act("example")
    act("plan")
    act("applyplan")
    expect(x).to_contain_text("Education")
    expect(page.locator("[data-action=pickfocus]")).to_contain_text("Canada")
    print(
        "Planner passed · rules preview, invalidation, rejection, explicit Canada apply"
    )


if __name__ == "__main__":
    browser.accept = check
    browser.main()
