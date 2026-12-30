"""Delay delivery of real computed results in the browser. No production test hooks."""

import threading
from functools import partial
from http.server import ThreadingHTTPServer

import browser
import test_web
from playwright.sync_api import expect


def exercise(page, url, edition):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(9000)
    page.add_init_script("window.held=[];window.hold=false")

    def delay(route):
        res = route.fetch()
        code = res.text()
        marker = "const response=await study(plan);"
        assert code.count(marker) == 1
        route.fulfill(
            response=res,
            body=code.replace(
                marker,
                marker
                + "if(window.hold) await new Promise(resolve=>window.held.push(resolve));",
            ),
        )

    page.route("**/workbench.js", delay)
    page.goto(url)

    def act(action):
        page.locator(f'[data-action="{action}"]').first.click()

    def wait(count):
        page.wait_for_function("n=>window.held.length===n", arg=count)

    def release(index):
        page.evaluate("i=>window.held[i]()", index)
        page.evaluate("()=>new Promise(requestAnimationFrame)")

    page.locator("#plot svg").wait_for(timeout=20000)
    act("patterns")
    expect(page.locator("#study-lag")).to_have_value("0")
    scope = page.locator(".studybar .selection")
    original = scope.inner_text()
    page.evaluate("window.hold=true")
    for i, mode in enumerate(["close", "backdrop", "escape"]):
        act("countries")
        page.locator('[name="country"][value="USA"]').uncheck()
        act("applycountries")
        wait(i + 1)
        if mode == "close":
            act("close")
        elif mode == "backdrop":
            page.mouse.click(4, 4)
        else:
            page.keyboard.press("Escape")
        expect(page.locator("#modal")).not_to_be_visible()
        release(i)
        assert scope.inner_text() == original, (edition, mode, scope.inner_text())
        print(edition, mode, "preserved original countries", flush=True)
    for i, year in enumerate(["2002", "2005"]):
        page.select_option("#study-start", year)
        expect(page.locator("#draft-status")).to_contain_text("Unapplied")
        act("scan")
        wait(4 + i)
    release(4)
    expect(scope).to_contain_text("2005–2024")
    release(3)
    expect(scope).to_contain_text("2005–2024")
    expect(page.locator("#observation")).to_contain_text("2005–2024")
    act("mix")
    wait(6)
    act("reset")
    expect(page.locator("#plot svg")).to_be_visible()
    release(5)
    expect(page.locator("#observation")).to_have_count(0)
    expect(page.locator("body")).to_contain_text("+0.709")
    assert not errors, errors
    print(edition, "reverse delivery and reset passed")


def checks(page):
    exercise(page, browser.BASE, "local")
    test_web._check_files()
    handler = partial(test_web.StaticFiles, directory=str(test_web.DIST))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            exercise(
                page.context.browser.new_page(
                    viewport={"width": 1440, "height": 1000}, reduced_motion="reduce"
                ),
                f"http://127.0.0.1:{http.server_port}",
                "web",
            )
        finally:
            http.shutdown()
            thread.join()


if __name__ == "__main__":
    browser.accept = checks
    browser.main()
