"""One streaming pass over the multilingual raw Wiktextract dump."""
from collections import Counter
from hashlib import file_digest
from pathlib import Path
import sys
import time
import orjson as json
try:
    from isal import igzip as gzip
except ImportError:
    import gzip

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"etymoji"))
WORK = ROOT/".work"/"kaikki"
DUMP = WORK/"raw-wiktextract-data.jsonl.gz"
SOURCE = "https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"
SNAPSHOT = "5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291"
ENGLISH = ("en", "enm")
NEEDLES = [b'"lang_code": "' + lang.encode() + b'"' for lang in ENGLISH]
OLD = {"archaic","obsolete","obsolete-or-archaic","archaic-or-obsolete"}
INFLECT = {"plural","past","participle","third-person","comparative","superlative","gerund"}


def slim(e):
    word = e['word']
    senses = e.get("senses", [])
    current = [s for s in senses if not OLD.intersection(s.get('tags',()))]
    if OLD.intersection(e.get("tags",())):
        current = []
    stale = bool(senses) and not current
    has_lemma = False
    bases, forms = set(), set()
    for s in current:
        if s.get('form_of'):
            bases.update(f['word'] for f in s['form_of'] if 'word' in f)
        elif not s.get('alt_of') and not {'form-of','alt-of'}.intersection(s.get('tags',())):
            has_lemma = True
    for f in e.get('forms',()):
        tags = f.get("tags",())
        if INFLECT.intersection(tags) and not (OLD|{'alternative','nonstandard','misspelling','rare','dialectal'}).intersection(tags):
            if f.get("form") and f["form"]!=word:
                forms.add(f["form"])
    templates = []
    for t in e.get("etymology_templates",()):
        n,a=t["name"],t["args"]
        # Keep explicit relation arguments, including alternatives and uncertainty.
        if n in ('etymon','ety'):
            v=[n, a.get('1',''),a.get('2',''),a.get('3',''),a.get('4',''),a.get('id','')]
        else:
            v=[n,a.get("1",""),a.get("2",""),a.get("3",""),a.get("4",""),a.get("unc","")]
        if v not in templates[:50]:
            templates.append(v)
    return [e['lang_code'],word,e['pos'],str(e.get('etymology_number','')),stale,
            has_lemma,sorted(forms),sorted(bases),templates,
            (e.get("etymology_text") or "")[-700:],len(current)!=len(senses)]


def extract(path):
    WORK.mkdir(exist_ok=True,parents=True)
    counts=Counter()
    start=time.monotonic()
    temp=WORK/"entries.part"
    with gzip.open(path,'rb') as file,temp.open('wb',buffering=2**20) as out:
        for n,line in enumerate(file,1):
            if n%1000000==0:
                print(n,dict(counts),round(time.monotonic()-start,1),'s',flush=True)
            # The release uses one fixed separator. Parse compact or unfamiliar
            # JSON formats too, rather than relying on field order.
            if NEEDLES[0] not in line and NEEDLES[1] not in line and b'"lang_code": "' in line:
                continue
            obj=json.loads(line)
            lang=obj.get('lang_code')
            if lang not in ENGLISH:
                continue
            counts[lang]+=1
            out.write(json.dumps(slim(obj),option=json.OPT_APPEND_NEWLINE))
    with path.open('rb') as f:
        digest=file_digest(f,'sha256').hexdigest()
    info=dict(url=SOURCE,bytes=path.stat().st_size,sha256=digest,lines=n,**counts)
    temp.replace(WORK/"entries.jsonl")
    (WORK/"source.json").write_bytes(json.dumps(info,option=json.OPT_INDENT_2))
    print(info,round(time.monotonic()-start,1),'s')


if __name__=="__main__":
    extract(Path(sys.argv[1]) if len(sys.argv)>1 else DUMP)
