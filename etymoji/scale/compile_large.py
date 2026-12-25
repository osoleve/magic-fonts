"""Build the large, self-contained font from select_words.py's dictionary."""
from collections import Counter
from pathlib import Path
import sys
import unicodedata as ud
from time import monotonic
import orjson as json
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from extract import ROOT,WORK,SNAPSHOT
from build import base_font, Marks, FLAGS, FEATURES
from layout import Layout, single, multiple, contextual, dictionary

OUT=ROOT/"etymoji"/"large"
NOTICE="""Etymoji 0.2 study. Modified from Roboto Slab by Magic Fonts. The new marks,
shaping and data adaptation use CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/
English Wiktionary contributors via Kaikki / Wiktextract, dump of 2026-10-01.
Selected readings, added inflections and simplified etymological routes.
See CREDITS.txt and Sources.tsv for contributors and source links.
Underlying Roboto Slab remains Apache 2.0.
"""


def design(r):
    # A general derivation is weaker evidence than an explicit borrowing.
    # A derived English word can display its stem's history, never its flag.
    route=r['route']
    kind=r['kind']
    stem=kind=='stem'
    old=r.get('oe','')
    code='' if old else route[-1]
    flag='' if stem or kind=='source' else code
    return (flag,route[0],('+' if stem else '›').join(route),code,old)


def group(rows,cm,metrics,widths):
    keys={}
    sigs={}
    marks=set()
    advance={chr(cp):metrics[g][0] for cp,g in cm.items()}
    bins=[0]*31001
    for i in range(len(bins)):
        bins[i]=min(widths,key=lambda x:abs(x-i))
    for r in rows:
        spec=design(r)
        for w in [r['word'],*r.get('forms',[])]:
            width=bins[min(sum(advance[c] for c in w),31000)] if len(w)>1 else 800
            sig=(width,spec)
            assert w not in keys,w
            keys[w]=sigs.setdefault(sig,len(sigs))
    for width,spec in sigs:
        for i,label in enumerate(spec):
            if label:
                marks.add((label,width,'flag' if i==0 and label in FLAGS else
                    ('brown','purple','purple','brown','green')[i]))
    cost=sum((6 if col=='flag' else 2) for l,w,col in marks)+len(sigs)
    return keys,list(sigs),cost


def compile_large(rows,dest):
    start=monotonic()
    def report(*args):print(round(monotonic()-start,1),*args,flush=True)
    dest.mkdir(parents=True,exist_ok=True)
    font=base_font(NOTICE+(ROOT/'etymoji/dist/Apache-2.0.txt').read_text(encoding='utf8'))
    font["head"].fontRevision=.2
    for i,s in {1:'Etymoji Atlas',3:"0.200;MGFT;EtymojiAtlas-Regular",
                4:"Etymoji Atlas Regular",5:"Version 0.200",6:"EtymojiAtlas-Regular"}.items():
        font['name'].setName(s,i,3,1,0x409)
    for tag,name in FEATURES.items():
        font['name'].setName(name,255+int(tag[2:]),3,1,0x409)
    cmap=font.getBestCmap()
    metrics=font['hmtx'].metrics
    marks=Marks(font)
    order=font['glyf'].glyphOrder
    ids={name:i for i,name in enumerate(order)}
    def slot(prefix):
        i=len(order)
        marks.put(prefix+str(i),TTGlyphPen(None))
        return i
    guard={ids[g] for cp,g in cmap.items() if ud.category(chr(cp))[0] in 'LMN' or cp==95}
    bins=[list(range(1550,20100,625))+[22000,25800],
          [1700,3250,5050,6950,8900,10900,13100,16100],
          [1750,3500,5500,7600,9900,12600,15800],
          [1850,3900,6100,8400,11100,14400],
          [1900,4100,6600,9600,13600],
          [2050,4900,8100,12300]]
    for widths in bins:
        keys,sigs,cost=group(rows,cmap,metrics,widths)
        report(len(keys),'keys',len(sigs),'states',cost,'state/ink estimate',widths)
        if cost<56500:break
    alpha=sorted(set(''.join(keys)))
    classes={}
    end={}
    for ch in alpha:
        pair=[ids[cmap[ord(c)]] for c in (ch,ch.upper())]
        finals=[slot("fin") for c in pair]
        end.update(zip(pair,finals))
        classes[ch]=(pair,finals)
    assert len(end)==2*len(alpha)
    def state():
        x=slot("st")
        pending.append(x)
        return x
    pending=[]
    initial=state()
    layout=Layout()
    letters=sorted(end)
    # One marker per initial letter, then mark terminal letters. Encoding the
    # terminal in lookahead prevents a prefix matching inside a longer word.
    ins=layout.add(2,[multiple({i:(initial,i) for i in letters})],None)
    layout.add(6,[contextual([guard],letters,[],None),contextual([],letters,[],ins)])
    fin=layout.add(1,[single(end)],None)
    layout.add(6,[contextual([],letters,[guard],None),contextual([],letters,[],fin)])
    tagids=[slot("key") for _ in sigs]
    bound={k:tagids[idx] for k,idx in keys.items()}
    depth=dictionary(layout,bound,classes,initial,state)
    report('trie',len(pending),'prefixes',depth,'layers',len(order),'glyphs before marks')
    layout.mapping({v:k for k,v in end.items()})
    # Erase the unused scratch glyphs before GPOS. Layout engines which suppress
    # zero-length substitutions leave a blank, zero-advance glyph here.
    layout.add(2,[multiple({p:() for p in pending})])
    maps=[{} for _ in range(1+len(FEATURES))]
    colors=['98502b','79438a','79438a','98502b','007561']
    cache={}
    for i,(width,spec) in enumerate(sigs):
        for j,label in enumerate(spec):
            signature=(label,width,colors[j],j==0 and label in FLAGS)
            if not label:
                target=ids[marks.empty]
            elif signature in cache:
                target=cache[signature]
            else:
                target=len(order)
                glyph=marks.draw(*signature)
                assert order[target]==glyph
                cache[signature]=target
            maps[j][tagids[i]]=target
    assert len(order)<65535,len(order)
    for tag,mapping in zip(FEATURES,maps[1:]):layout.mapping(mapping,tag)
    layout.mapping(maps[0])
    marks.finish()
    font.setGlyphOrder(list(order))
    font.getReverseGlyphMap(rebuild=True)
    gs=DefaultTable('GSUB')
    gs.data=layout.encode()
    font['GSUB']=gs
    font['OS/2'].usMaxContext=max(map(len,keys))+1
    report('layout',len(order),'glyphs',len(gs.data),'bytes',len(layout.lookups),'lookups')
    path=dest/'Etymoji-Regular.ttf'
    font.save(path)
    report('ttf',path.stat().st_size)
    web=TTFont(path,recalcTimestamp=False,lazy=True)
    web.flavor="woff2"
    web.save(path.with_suffix('.woff2'))
    report('woff2',path.with_suffix('.woff2').stat().st_size)
    stats=dict(glyphs=len(order),prefixes=len(pending),layers=depth,states=len(sigs),
               marks=len(cache),GSUB=len(gs.data),lookups=len(layout.lookups),
               widths=widths,ttf=path.stat().st_size,woff2=path.with_suffix('.woff2').stat().st_size)
    (dest/'layout.json').write_bytes(json.dumps(stats,option=json.OPT_INDENT_2))
    # A temporary inspection map for round-trip tests, never read at display time.
    cache_dir=WORK if dest==OUT else dest
    (cache_dir/'expected.json').write_bytes(json.dumps([[m[t] for m in maps] for t in tagids]))

if __name__=='__main__':
    if json.loads((WORK/"source.json").read_bytes())["sha256"]!=SNAPSHOT:
        raise ValueError("Different dump. Update the provenance in extract.py, compile_large.py and pack.py first.")
    data=json.loads((WORK/"words.json").read_bytes())
    if '--small' in sys.argv:
        data=[r for r in data if r['kind']=='pilot']+data[:1500]
        compile_large(list({i['word']:i for i in data}.values()),WORK/'small')
    else:compile_large(data,OUT)
