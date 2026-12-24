"""Stage the public specimen and build its offline kit with the standard library."""
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / ".work" / "pages"
FILES = (
    "Specimen.html", "InklingTypePro-Regular.ttf", "InklingTypePro-Regular.woff2",
    "Readme.txt", "OFL.txt", "NotoEmoji-OFL.txt", "UNICODE-LICENSE.txt", "Apache-2.0.txt",
)


def build():
    SITE.mkdir(parents=True, exist_ok=True)
    bundle = SITE / "InklingTypePro-0.2.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        for name in FILES:
            src = ROOT / "dist" / name
            archive.write(src, f"InklingTypePro/{name}")
            copyfile(src, SITE / ("index.html" if name == "Specimen.html" else name))
    copyfile(ROOT / "Preview.png", SITE / "Preview.png")
    print(f"Site and offline kit ready in {SITE}")


if __name__ == "__main__":
    build()
