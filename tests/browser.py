"""Check the offline specimen or a published site without changing the clipboard."""
import argparse
from zipfile import ZipFile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(page, site=None):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
        value: {writeText: async s => { window.copied = s; }}});""")
    url = site.rstrip("/") + "/" if site else (ROOT / "dist/Specimen.html").as_uri()
    page.goto(url)
    assert page.evaluate("document.fonts.ready.then(() => [...document.fonts].every(f => f.status==='loaded'))")
    assert page.locator("#bundle").is_visible() == bool(site)
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    editor = page.locator("#editor")
    before = editor.input_value()
    for width in (320, 390, 600, 605, 768, 960, 1280, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(70)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert page.evaluate("[...document.querySelectorAll('.bar')].every(b=>b.scrollWidth<=b.clientWidth)"), width
        assert page.evaluate("document.querySelector('h1 em').getBoundingClientRect().right <= document.querySelector('svg.wizard').getBoundingClientRect().left + 16"), width
    if not site:
        page.screenshot(path=ROOT / "Preview.png", full_page=True)
    annotated = editor.screenshot()
    page.click('[data-mode="lines"]')
    boundaries = editor.screenshot()
    page.click('[data-mode="plain"]')
    assert len({annotated, boundaries, editor.screenshot()}) == 3
    page.click('[data-mode="all"]')
    page.check("#spaces")
    assert editor.screenshot() != annotated
    page.uncheck("#spaces")
    assert editor.input_value() == before
    page.select_option("#samples", "emoji")
    compact = editor.screenshot()
    sample = editor.input_value()
    assert "🧙‍♂️" in sample and "👩🏽‍💻" in sample
    assert page.locator("#ghost .gap").all_text_contents() == ["漢"]
    page.check("#expand")
    assert editor.screenshot() != compact
    if not site:
        page.locator(".desk").screenshot(path=ROOT / "Emoji.png", animations="disabled")
    page.check("#spaces")
    assert page.is_visible("#proof")
    assert editor.input_value() == sample
    page.click("#copyText")
    assert page.evaluate("window.copied") == sample
    page.select_option("#samples", "breaks")
    raw = editor.input_value()
    assert "\n\n" in raw and "\t" in raw
    assert page.locator("#inline").text_content() == raw.replace("\n","\ue10a").replace("\t","\ue109")
    page.click("#copyText")
    assert page.evaluate("window.copied") == raw
    page.uncheck("#spaces")
    page.uncheck("#expand")
    assert not page.is_visible("#proof")
    page.click("#about")
    assert page.is_visible("#info")
    page.keyboard.press("Escape")
    assert not page.is_visible("#info")
    for sample in ("words", "code", "langs", "inkling"):
        page.select_option("#samples", sample)
        assert editor.input_value()
    saved = editor.input_value()
    page.click("#replay")
    assert editor.input_value().startswith("The") and editor.input_value() != saved
    page.wait_for_function("document.querySelector('#replay').getAttribute('aria-label')==='Replay tokens'")
    assert editor.input_value() == saved
    text = "First a word.\n  Then a whole world!\nΚαλημέρα"
    editor.fill(text)
    page.click("#replay")
    page.click("#replay")
    assert editor.input_value() == text
    page.click("#copyText")
    assert page.evaluate("window.copied") == text
    page.click("#resetText")
    assert editor.input_value() == saved
    # In a wrapping textarea Chrome can split the initial space off the word.
    # Compare the actual ink with the same short text shaped without wrapping.
    for width in (390, 1280):
        page.set_viewport_size({"width": width, "height": 844})
        for example in (" cat", "cat\n cat"):
            editor.fill(example)
            actual = editor.screenshot()
            reference = editor.screenshot(style="#editor{white-space:pre!important}")
            assert actual == reference, (width, example)
        editor.fill(" cat" * 30)
        assert editor.evaluate("e => e.scrollWidth <= e.clientWidth"), width
    page.click("#resetText")
    assert not requests, requests
    if site:
        for selector, name in (("nav a.action", "InklingTypePro-Regular.ttf"),
                               ('footer a[download][href="InklingTypePro-Regular.woff2"]', "InklingTypePro-Regular.woff2"),
                               ("#bundle", "InklingTypePro-0.2.zip")):
            with page.expect_download() as pending:
                page.click(selector)
            download = pending.value
            assert download.suggested_filename == name
            if name.endswith(".zip"):
                with ZipFile(download.path()) as kit:
                    assert kit.testzip() is None
                    for f in (ROOT / "dist").iterdir():
                        if f.is_file() and not f.name.startswith("."):
                            assert kit.read(f"InklingTypePro/{f.name}") == f.read_bytes(), f.name
            else:
                assert download.path().read_bytes() == (ROOT / "dist" / name).read_bytes()
        print("TTF, WOFF2 and offline kit match the local distribution")
    for key in ("tricks", "breaks", "inkling"):
        page.goto("about:blank")
        page.goto(url + "#" + key)
        assert page.locator("#samples").input_value() == key
        if key == "tricks":
            assert editor.input_value() == "🤠🧙‍♂️\nabracadabra\ncat\n cat"
            assert page.is_checked("#expand")
        elif key == "breaks":
            assert page.is_visible("#proof")
        else:
            assert editor.input_value() == saved
    assert not errors, errors
    print("Font, 8 widths, styles, emoji, controls, fallback, dialog, samples, replays, copy, reset and sample links OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", help="Test a hosted site without updating the offline screenshots")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(offline=not args.site)
        check(context.new_page(), args.site)
        browser.close()
