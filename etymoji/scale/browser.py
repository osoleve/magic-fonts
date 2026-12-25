"""Test the offline ZIP, or check a staged or live --site anonymously."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

PROJECT = Path(__file__).resolve().parents[1]


def test(page, url, site=False):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)[:250]))
    page.on("console", lambda m: errors.append(m.text[:250]) if m.type in ("error", "warning") else None)
    page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:s=>window.copied=s}})")
    page.goto(url)
    assert page.evaluate("document.fonts.ready.then(()=>[...document.fonts].map(f=>f.status))") == ["loaded"],errors
    if site:
        page.wait_for_function("document.querySelector('#summary').innerText.includes('257,177')")
    assert page.locator("#bundle").is_visible()==site
    print(page.title(),page.inner_text("#summary"))
    if not site:
        page.screenshot(path=PROJECT/"Preview.png",clip={"x":80,"y":68,"width":1200,"height":630})
    assert page.locator('[data-view]').count()==5
    screenshots=set()
    for i in (0,1,2,3,5):
        page.click(f'[data-view="{i}"]')
        assert page.get_attribute(f'[data-view="{i}"]',"aria-pressed")=="true"
        assert page.inner_text("#guide")
        screenshots.add(page.locator('#editor').screenshot())
    assert len(screenshots)==5
    page.select_option("#sample",index=1)
    assert page.get_attribute('[data-view="5"]',"aria-pressed")=="true"
    if not site:
        page.screenshot(path=PROJECT/"Atlas.png",full_page=True)
    page.select_option("#sample",index=2)
    assert page.get_attribute('[data-view="2"]',"aria-pressed")=="true"
    text=page.input_value("#editor")
    page.click("#replay")
    assert len(page.input_value("#editor"))<len(text)
    page.click("#replay")
    page.click("#copy")
    assert page.evaluate("window.copied")==text
    for search,head in (("computers","computer"),("went","go"),("sang","sing"),("I","I")):
        page.click("#index")
        page.fill("#search",search)
        page.locator("#list button").first.click()
        assert page.inner_text("#focus")==head
        assert page.input_value("#editor")==text
        print(search, head, page.inner_text("#history"),page.inner_text("#note"),page.get_attribute("#source","href"))
    page.click("#index")
    page.click("#more")
    assert page.locator("#list button").count()>100
    page.keyboard.press("Escape")
    for w in (320,360,375,390,620,650,651,760,768,890,915,1080,1360):
        page.set_viewport_size({"width":w,"height":875})
        assert page.evaluate("""document.documentElement.scrollWidth<=innerWidth &&
            [...document.querySelectorAll('.tools,.switch,.sheet,.bar,.info,header')].every(e=>e.scrollWidth<=e.clientWidth)"""),w
    page.set_viewport_size({"width":375,"height":812})
    page.fill("#editor","She went swimming")
    assert page.inner_text("#focus")=="swim"
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for fragment,idx,feature in (("routes",2,2),("inflections",1,5),("feast",4,2),("table",0,0)):
        page.goto(url+"#"+fragment)
        page.wait_for_function(f"document.querySelector('#sample').selectedIndex=={idx}")
        assert page.get_attribute(f'[data-view="{feature}"]',"aria-pressed")=="true"
    if site:
        for name in ("Etymoji-Regular.ttf","Etymoji-Regular.woff2","Etymoji-Atlas-0.2.zip"):
            with page.expect_download(timeout=60000) as event:
                page.locator(f'[download][href="{name}"]').click()
            download=event.value
            assert download.suggested_filename==name
            if name.endswith(".zip"):
                with ZipFile(download.path()) as kit:
                    assert kit.testzip() is None
                    assert len(kit.namelist())==10
                    for entry in kit.namelist():
                        assert kit.read(entry)==(PROJECT/"large"/Path(entry).name).read_bytes(),entry
            else:
                assert download.path().read_bytes()==(PROJECT/"large"/name).read_bytes()
        print("Both font downloads and all ten ZIP files verified.")
    assert not errors,errors


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",help="Absolute URL of the Etymoji page")
    args=parser.parse_args()
    if args.site:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True)
            test(browser.new_page(viewport={"width":1360,"height":940}),args.site.rstrip("/")+"/",True)
            browser.close()
            print("Hosted specimen verified.")
        raise SystemExit()
    (PROJECT.parent/".work").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=PROJECT.parent/".work") as dest:
        with ZipFile(PROJECT/"Etymoji-Atlas-0.2.zip") as z:
            assert z.testzip() is None
            z.extractall(dest)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True)
            page=browser.new_page(offline=True,viewport={"width":1360,"height":940})
            test(page,(Path(dest)/"Etymoji Atlas"/"Specimen.html").resolve().as_uri())
            browser.close()
            print("Offline ZIP verified.")
