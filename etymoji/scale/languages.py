"""Read the release's language codebook and independently count its records."""
from collections import Counter
import orjson as json
from extract import WORK,DUMP,gzip

if __name__=="__main__":
    codes={}
    totals=Counter()
    with gzip.open(DUMP,"rb") as stream:
        for line in stream:
            e=json.loads(line)
            code=e.get("lang_code")
            if code:
                codes[code]=e['lang']
                totals[code]+=1
    (WORK/"languages.json").write_bytes(json.dumps(codes,option=json.OPT_SORT_KEYS))
    meta=json.loads((WORK/"source.json").read_bytes())
    assert (totals["en"],totals["enm"])==(meta["en"],meta["enm"])
    print(len(codes),totals.most_common(4))
