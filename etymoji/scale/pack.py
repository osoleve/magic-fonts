"""Create the Atlas offline specimen, source ledger and coverage report."""
from collections import Counter
from hashlib import sha256
import re
from shutil import copyfile
from urllib.parse import quote
from zipfile import ZipFile, ZIP_DEFLATED
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from compile_large import ROOT, OUT, WORK, json, design, FLAGS, group, SNAPSHOT

PROJECT=ROOT/"etymoji"
TITLES={11:"Alice's Adventures in Wonderland",1661:"The Adventures of Sherlock Holmes",1342:"Pride and Prejudice"}


def check_routes(font, body, routes):
    """Compare every label and position, including punctuation and unmarked words."""
    count = 0
    for line in body.splitlines():
        if not line.strip():
            continue
        buf=hb.Buffer()
        buf.add_str(line)
        buf.guess_segment_properties()
        hb.shape(font,buf,{'ss02':1})
        expected=[(m.start(),routes[m.group().lower()])
                  for m in re.finditer(r"(?<!\w)[^\W\d_]+(?!\w)",line)
                  if m.group().lower() in routes]
        marks=[(g.cluster,g.codepoint) for g,p in zip(buf.glyph_infos,buf.glyph_positions)
               if p.x_advance==0]
        assert marks==expected,(line,marks,expected)
        count+=len(marks)
    return count


def coverage(rows,layout):
    if not any((WORK/f"pg{n}.txt").exists() for n in TITLES):
        return {}
    ttf=OUT/"Etymoji-Regular.ttf"
    font=hb.Font(hb.Face(ttf.read_bytes()))
    with TTFont(ttf,lazy=True) as f:
        keys,_,_=group(rows,f.getBestCmap(),f['hmtx'].metrics,layout['widths'])
    tags=json.loads((WORK/"expected.json").read_bytes())
    routes={w:tags[idx][2] for w,idx in keys.items()}
    heads={r["word"]:r for r in rows}
    spellings={w:r for r in rows for w in [r["word"],*r.get("forms",())]}
    results={}
    for n,title in TITLES.items():
        path=WORK/f"pg{n}.txt"
        if not path.exists():continue
        body=re.split(r"(?m)^\*\*\* (?:START|END) OF .*?$",path.read_text(encoding="utf8"))[1]
        words=Counter(re.findall(r"[^\W\d_]+",body.lower()))
        stat=Counter()
        for key,count in words.items():
            stat['tokens']+=count
            if key not in spellings:continue
            r=spellings[key]
            stat['matches']+=count
            stat['head_only']+=count*(key in heads)
            stat['borrowings']+=count*bool(design(r)[0])
            stat['flags']+=count*(design(r)[0] in FLAGS)
            stat['old']+=count*bool(r.get('oe'))
        stat['types']=len(words)
        stat['type_matches']=len(set(words)&spellings.keys())
        stat['shaped_routes_raw']=check_routes(font,body,routes)
        stat['shaped_routes_without_underscores']=check_routes(font,body.replace('_',' '),routes)
        results[title]=dict(stat,url=f"https://www.gutenberg.org/ebooks/{n}",
            sha256=sha256(path.read_bytes()).hexdigest(),development_sample=n!=1342)
        print(title,stat,round(100*stat['head_only']/stat['tokens'],2),round(100*stat['matches']/stat['tokens'],2))
    return results


def build():
    rows=json.loads((WORK/'words.json').read_bytes())
    codes=json.loads((WORK/'codes.json').read_bytes())
    counts=json.loads((WORK/'counts.json').read_bytes())
    layout=json.loads((OUT/'layout.json').read_bytes())
    stats=json.loads((WORK/'source.json').read_bytes())
    if stats["sha256"]!=SNAPSHOT:
        raise ValueError("Different input. Review snapshot dates and credits before packaging.")
    stats.update(dump_date="2026-10-01",extraction_date="2026-10-30")
    mode=Counter()
    for item in rows:
        width=1+len(item.get("forms",()))
        sig=design(item)
        for name,value in zip(("donor_marks","earlier","route","language","old_english"),sig):
            mode[name]+=bool(value)*width
        mode['flag_emblems']+=(sig[0] in FLAGS)*width
        mode['forms_'+item['kind']]+=width
    print(mode)
    report=dict(source=stats,counts=counts,language_codes=len(codes),
                visible_by_mode=mode,layout=layout,books=coverage(rows,layout))
    (OUT/"coverage.json").write_bytes(json.dumps(report,option=json.OPT_INDENT_2))
    text=(PROJECT/"specimen.html").read_text(encoding="utf8")
    text=text.replace("{{WORDS}}",json.dumps(rows).decode().replace("<","\\u003c"))
    text=text.replace("{{LANGS}}",json.dumps(codes).decode().replace("<","\\u003c"))
    text=text.replace("Etymoji 0.1","Atlas 0.2")
    (OUT/"Specimen.html").write_text(text,encoding="utf8",newline="\n")
    for name in ("Apache-2.0.txt","CC-BY-SA-4.0.txt"):
        copyfile(PROJECT/"dist"/name,OUT/name)
    credits=(PROJECT/"credits.txt").read_text(encoding="utf8")
    credits=credits.split("Snapshot consulted")[0].replace("Etymoji Regular     0.1 study","Etymoji Atlas     0.2 study")
    credits=credits.replace("Each entry below links to its contributors through the page history.","")
    credits+=("The Atlas study uses the October 1, 2026 English Wiktionary dump extracted\n"
              "on October 30 via Kaikki / Wiktextract, plus the 169-entry pilot.\n"
              "https://kaikki.org/dictionary/rawdata.html\n"
              "Contributors for each entry can be found via its page history in Sources.tsv.\n"
              "Changes include filtering senses, selecting one history per spelling,\n"
              "following English morphology, assigning codes and designing emblems.\n"
              "See coverage.json for the input checksum. Some entries refer to earlier\n"
              "Middle English forms. Contributor histories are linked from those entries.\n")
    (OUT/"CREDITS.txt").write_text(credits,encoding="utf8",newline="\n")
    with (OUT/"Sources.tsv").open("w",encoding="utf8",newline="\n") as file:
        file.write("headword\tclass\tstem\tselected_codes\told_english\tsection\tinflections\tsource\n")
        for r in rows:
            w=r["word"] if r["word"]!="i" else "I"
            file.write("\t".join([w,r["kind"],r.get("stem","")," ".join(r["route"]),r.get("oe",""),
                r.get("section","")," ".join(r.get("forms",())),
                "https://en.wiktionary.org/wiki/"+quote(w)+"#English"])+"\n")
    (OUT/"Languages.tsv").write_text("".join(f"{code}\t{name}\n" for code,name in codes.items()),encoding="utf8",newline="\n")
    copyfile(PROJECT/"scale"/"GUIDE.md",OUT/"README.md")
    with ZipFile(PROJECT/"Etymoji-Atlas-0.2.zip","w",compression=ZIP_DEFLATED) as archive:
        for name in ("README.md","Specimen.html","Etymoji-Regular.ttf","Etymoji-Regular.woff2",
                     "Apache-2.0.txt","CC-BY-SA-4.0.txt","CREDITS.txt","Sources.tsv","Languages.tsv","coverage.json"):
            archive.write(OUT/name,"Etymoji Atlas/"+name)

if __name__=="__main__":build()
