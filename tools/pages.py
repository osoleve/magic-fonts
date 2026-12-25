"""Stage both specimens and standalone offline kits with the standard library."""
from hashlib import sha256
import json
import re
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / ".work" / "pages"
FILES = (
    "Specimen.html", "InklingTypePro-Regular.ttf", "InklingTypePro-Regular.woff2",
    "Readme.txt", "OFL.txt", "NotoEmoji-OFL.txt", "UNICODE-LICENSE.txt", "Apache-2.0.txt",
)
ATLAS = ROOT / "etymoji" / "large"
ATLAS_FILES = (
    "README.md", "Specimen.html", "Etymoji-Regular.ttf", "Etymoji-Regular.woff2",
    "Apache-2.0.txt", "CC-BY-SA-4.0.txt", "CREDITS.txt", "Sources.tsv",
    "Languages.tsv", "coverage.json",
)


def build_atlas():
    dest = SITE / "etymoji"
    dest.mkdir(exist_ok=True)
    with ZipFile(dest / "Etymoji-Atlas-0.2.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name in ATLAS_FILES:
            archive.write(ATLAS / name, f"Etymoji Atlas/{name}")
            if name != "Specimen.html":
                copyfile(ATLAS / name, dest / name)
    copyfile(ROOT / "etymoji" / "Preview.png", dest / "Preview.png")

    # Render the samples immediately. Load the full notes separately from
    # the webfont, while the ZIP keeps the index embedded for file:// use.
    html = (ATLAS / "Specimen.html").read_text(encoding="utf8")
    tag = '<script id="lexicon" type="application/json"'
    before, payload = html.split(tag + ">", 1)
    payload, after = payload.split("</script>", 1)
    data = payload.encode("utf8")
    filename = "words-" + sha256(data).hexdigest()[:12] + ".json"
    (dest / filename).write_bytes(data)
    rows = json.loads(payload)
    if len(rows) != json.loads((ATLAS / "coverage.json").read_bytes())["counts"]["lemmas"]:
        raise ValueError("Atlas index and coverage report disagree")
    # Include the small pilot and any additional words in the sample sentences.
    sample_text = after.split("const samples=", 1)[1].split("const editor=", 1)[0]
    tokens = set(re.findall(r"[a-z]+", sample_text.replace("\\n"," ").lower()))
    sample = [r for r in rows if r["kind"] == "pilot" or r["word"] in tokens
              or any(f in tokens for f in r.get("forms", ()))]
    notes = json.dumps(sample, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    before = before.replace("<title>", '<link rel="preload" href="Etymoji-Regular.woff2" '
                            'as="font" type="font/woff2" crossorigin>\n<title>')
    page = before + tag + f' data-src="{filename}">' + notes + "</script>" + after
    (dest / "index.html").write_text(page, encoding="utf8")


def build():
    SITE.mkdir(parents=True, exist_ok=True)
    bundle = SITE / "InklingTypePro-0.2.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        for name in FILES:
            src = ROOT / "dist" / name
            archive.write(src, f"InklingTypePro/{name}")
            copyfile(src, SITE / ("index.html" if name == "Specimen.html" else name))
    copyfile(ROOT / "Preview.png", SITE / "Preview.png")
    build_atlas()
    print(f"Site and both offline kits ready in {SITE}")


if __name__ == "__main__":
    build()
