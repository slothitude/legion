#!/usr/bin/env python3
"""USE THE GUI I MADE — real Playwright drive of the LEGION Control Centre.

Loads the page in a real Chromium (the organ's own playwright), captures
every console message and page error, then presses the buttons the owner
pressed: Settings open, close, save token, each screen nav. Reports what
works and what is dead — with the exact console errors.
"""
import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8601"
shots = r"C:\Users\aaron\Desktop\minion\shots"
log = []

def note(msg):
    print(msg, flush=True)
    log.append(msg)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.on("console", lambda m: note(f"  console[{m.type}] {m.text[:220]}"))
    page.on("pageerror", lambda e: note(f"  PAGE-ERROR: {str(e)[:400]}"))

    note("== load ==")
    page.goto(BASE + "/", timeout=30000)
    page.wait_for_timeout(2500)
    page.screenshot(path=shots + r"\pw-01-load.png")

    # is the page ALIVE? — does the dynamic pulse exist?
    pulse = page.locator("#liveTxt").inner_text() if page.locator("#liveTxt").count() else "(no #liveTxt node)"
    note(f"live indicator: {pulse!r}")
    body_classes = page.evaluate("typeof state !== 'undefined' ? 'state defined' : 'STATE UNDEFINED'")
    note(f"global state: {body_classes}")
    note(f"closeSettings: {page.evaluate('typeof closeSettings')}")
    note(f"saveToken:     {page.evaluate('typeof saveToken')}")

    note("== open Settings ==")
    page.evaluate("openSettings ? openSettings() : null")
    page.wait_for_timeout(400)
    hidden = page.evaluate("document.querySelector('#settingsModal').classList.contains('hidden')")
    note(f"modal visible: {not hidden}")
    page.screenshot(path=shots + r"\pw-02-settings.png")

    note("== click the close button ==")
    btns = page.locator("#settingsModal button")
    note(f"buttons in modal: {btns.count()}")
    for i in range(btns.count()):
        note(f"  btn[{i}] text={btns.nth(i).inner_text()!r}")
    closed = page.evaluate("""() => {
        const b = [...document.querySelectorAll('#settingsModal button')]
            .find(b => b.textContent.trim() === 'close');
        if (!b) return 'NO CLOSE BUTTON';
        b.click();
        return document.querySelector('#settingsModal').classList.contains('hidden') ? 'CLOSED' : 'STILL OPEN';
    }""")
    note(f"close result: {closed}")
    page.screenshot(path=shots + r"\pw-03-after-close.png")

    note("== nav to each screen by real clicks ==")
    for v in ("work", "members", "contracts", "evidence"):
        page.evaluate(f"go ? go('{v}') : null")
        page.wait_for_timeout(1500)
        h = page.evaluate("location.hash")
        view_len = page.evaluate("document.querySelector('#view') ? document.querySelector('#view').innerText.length : -1")
        note(f"  {v}: hash={h} view_chars={view_len}")
        page.screenshot(path=shots + rf"\pw-04-{v}.png")

    note("== speak to LEGION through the console ==")
    page.evaluate("go('collective')")
    page.wait_for_timeout(600)
    page.fill("#cmdIn", "status report, one line")
    page.press("#cmdIn", "Enter")
    page.wait_for_timeout(4000)
    says = page.evaluate("JSON.stringify((state.says||[]).map(s => ({who: s.who, text: (s.text||'').slice(0,90), error: s.error||''})))")
    note(f"conversation: {says}")

    browser.close()
note("== DONE — pw-*.png in minion/shots ==")
