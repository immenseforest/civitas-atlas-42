"""Offline interaction checks and zoom-equivalent reflow for the local studio."""

import base64
import os
import subprocess
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts"
BASE = "http://127.0.0.1:8979"
FAIL = []


def shot(page, tag):
    page.screenshot(path=OUT / f"ux-{tag}.png", animations="disabled")


def via_key(page, selector, key="Tab"):
    for _ in range(70):
        if page.evaluate("s=>document.activeElement.matches(s)", selector):
            return
        page.keyboard.press(key)
    raise RuntimeError(f"Could not reach {selector}")


def check(p, label, touch):
    p.wait_for_timeout(140)
    info = p.evaluate(
        """touch=>{
       const overflow=[document.documentElement,...document.querySelectorAll(
        '#modal[open],.top,.panel,.modebar,.storygrid,.window,.switch,.studybar,.slot,.slotfigure')]
          .filter(n=>n.scrollWidth>n.clientWidth+2)
          .map(n=>[n.id||n.className,n.clientWidth,n.scrollWidth]);
       const small=touch?[...document.querySelectorAll('button,select,.check')]
         .filter(b=>b.offsetWidth&&b.offsetHeight&&(b.offsetWidth<44||b.offsetHeight<44))
         .map(b=>[b.dataset.action||b.id||b.className,b.offsetWidth,b.offsetHeight]):[];
       return {overflow,small}
    }""",
        touch,
    )
    print(label, info, flush=True)
    if info["overflow"] or info["small"]:
        FAIL.append((label, info))


def open_app(browser, width, height, scale, touch):
    p = browser.new_page(
        viewport={"width": width, "height": height},
        device_scale_factor=scale,
        has_touch=touch,
        service_workers="block",
        reduced_motion="reduce",
    )
    p.set_default_timeout(6000)
    p.route(
        "**/*",
        lambda r: r.continue_() if r.request.url.startswith(BASE + "/") else r.abort(),
    )
    p.on("pageerror", lambda e: FAIL.append(str(e)))
    p.goto(BASE)
    p.locator("#plot svg").wait_for(timeout=15000)
    p.evaluate("document.fonts.ready")
    return p


def reflow(browser, width, height, scale, touch):
    p = open_app(browser, width, height, scale, touch)
    label = f"{width}x{height}@{scale}"

    def choose(action):
        button = p.locator(f"[data-action={action}]").first
        if touch:
            button.tap()
        else:
            button.click()

    if touch:
        p.locator("#help-mode").tap()
        choose("patterns")
        expect(p.locator("#atlas-hint")).to_be_visible()
        expect(p.locator(".recipebar")).to_have_count(0)
        p.keyboard.press("Escape")
    for view in ("compare", "mix", "patterns"):
        if view != "compare":
            choose(view)
        expect(p.locator(f".modebar [data-action={view}]")).to_have_attribute(
            "aria-pressed", "true"
        )
        p.mouse.move(0, 0)
        p.keyboard.press("Escape")
        check(p, label + " " + view, touch)
        if width == 320 and view == "compare":
            shot(p, "touch")
        if scale == 2 and view == "mix":
            shot(p, "zoom")
    choose("custom-fields")
    p.locator(".fieldlist").wait_for()
    check(p, label + " fields", touch)
    p.close()


def keyboard(browser):
    p = open_app(browser, 1440, 900, 1, False)
    key = p.keyboard.press
    hint = p.locator("#atlas-hint")
    key("Tab")
    key("Enter")
    via_key(p, "[data-action=focus]")
    expect(hint).to_be_visible()
    shot(p, "focus")
    key("Escape")
    key("Enter")
    expect(p.locator("#countryq")).to_be_focused()
    p.keyboard.type("AUS")
    key("ArrowDown")
    key("Enter")
    expect(p.locator("[data-action=pickfocus]")).to_contain_text("Australia")
    via_key(p, ".modebar [data-action=compare]")
    key("Enter")
    expect(p.locator(".countrytag")).to_have_count(3)
    via_key(p, ".modebar [data-action=mix]")
    key("Enter")
    p.locator("#study-lag").wait_for()
    via_key(p, "#study-lag")
    key("ArrowDown")
    via_key(p, "[data-action=scan]")
    key("Enter")
    expect(p.locator("#observation .eyebrow")).to_contain_text("lag 1")
    via_key(p, ".modebar [data-action=patterns]", "Shift+Tab")
    key("Enter")
    p.locator(".recipebar").wait_for()
    via_key(p, "[data-action=custom-fields]")
    key("Enter")
    p.locator(".fieldlist").wait_for()
    via_key(p, ".fieldlist input")
    key("Escape")
    expect(p.locator("#modal")).to_be_hidden()
    via_key(p, "[data-action=candidate]")
    key("Enter")
    expect(p.locator("#observation")).to_be_focused()
    via_key(p, "[data-action=evidence]")
    key("Enter")
    expect(p.locator("#study-evidence summary")).to_be_focused()
    print("Keyboard-only selection, lag, scan and evidence passed", flush=True)
    p.locator("[data-action=countries]").first.click()
    button = p.locator("[data-action=applycountries]")
    button.hover()
    expect(p.locator("dialog #atlas-hint")).to_be_visible()
    expect(button).to_have_attribute("aria-describedby", "atlas-hint")
    hint.hover()
    p.wait_for_timeout(460)
    expect(hint).to_be_visible()
    shot(p, "modal-hover")
    key("Escape")
    expect(hint).to_be_hidden()
    expect(p.locator("dialog")).to_be_visible()
    key("Escape")
    expect(p.locator("dialog")).to_be_hidden()
    print("Dialog hover, pointer entry and Escape passed", flush=True)
    p.close()


def audit_palette(browser):
    """Scan final PNG pixels only. No network, canvas editing or model inference."""
    page = browser.new_page()
    names = [
        "studio",
        "quality",
        "event-time",
        "event-mobile",
        "mix",
        "patterns",
        "mobile",
        "scatter",
        "map",
        "law",
        "uk-law",
        "ux-touch",
        "ux-focus",
        "ux-zoom",
        "ux-modal-hover",
        "web-studio",
        "web-patterns",
        "web-mobile",
    ]
    total = 0
    for name in names:
        path = OUT / f"{name}.png"
        if not path.is_file():
            print("No screenshot available:", name)
            continue
        counts = page.evaluate(
            """async url=>{
          const img=new Image();img.src=url;await img.decode()
          const canvas=document.createElement('canvas')
          canvas.width=img.naturalWidth;canvas.height=img.naturalHeight
          const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0)
          const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data
          let flagged=0
          for(let i=0;i<pixels.length;i+=4){
            const r=pixels[i],g=pixels[i+1],b=pixels[i+2]
            if(r>g || r>b || pixels[i+3]===0) continue
            const max=Math.max(g,b),delta=max-r
            if(max<70 || delta<0.3*max)continue
            const hue=g>=b ? 120+60*(b-r)/delta : 240+60*(r-g)/delta
            if(hue>=155 && hue<=195)flagged++
          }
          return [pixels.length/4,flagged]
        }""",
            "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode(),
        )
        print(name, "pixels / flagged", counts, flush=True)
        total += counts[0]
        if counts[1]:
            FAIL.append((name, counts))
    page.close()
    print("Palette audit:", total, "pixels", flush=True)


def main():
    os.chdir(ROOT)
    os.environ["NO_PROXY"] = "localhost,127.0.0.1"
    chrome = (
        os.getenv("CHROMIUM")
        or subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                'import chromium from "@sparticuz/chromium";console.log(await chromium.executablePath())',
            ],
            text=True,
        ).strip()
    )
    server = subprocess.Popen(
        ["./run.sh"],
        env={**os.environ, "PORT": "8979", "PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(125):
            if server.poll() is not None:
                raise RuntimeError("Local app exited")
            try:
                with urllib.request.urlopen(BASE, timeout=1) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(0.15)
        else:
            raise RuntimeError("Launcher unavailable")
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=chrome, headless=True)
            try:
                for width in (320, 340, 390, 768):
                    reflow(b, width, 844, 1, True)
                # Equivalent CSS layout to 200% zoom on a 1440x900 monitor.
                reflow(b, 720, 450, 2, False)
                keyboard(b)
                audit_palette(b)
            finally:
                b.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    assert not FAIL, FAIL
    print("Interaction checks passed")


if __name__ == "__main__":
    main()
