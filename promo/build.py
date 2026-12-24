"""Build a portable, looping specimen from the shipped artwork and webfont."""
import base64
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DIST = HERE.parent / 'dist'


def build():
    original = (DIST/'Specimen.html').read_text(encoding='utf8')
    def grab(pattern):
        return re.search(pattern, original, re.S)[0]
    parts = {
        'face': base64.b64encode((DIST/'InklingTypePro-Regular.woff2').read_bytes()).decode(),
        'brand': grab(r'<div class="brand">.*?</div>'),
        'spark': grab(r'<path id="spark".*?/>'),
        'wizard': grab(r'<svg class="wizard".*?</svg>'),
    }
    stage = (HERE/'stage.html').read_text(encoding='utf8')
    for key, part in parts.items():
        stage = stage.replace('{{'+key+'}}', part)
    out = HERE/'InklingTypePro-Show.html'
    out.write_text(stage, encoding='utf8')
    print(out.resolve().as_uri())


if __name__ == '__main__':
    build()
