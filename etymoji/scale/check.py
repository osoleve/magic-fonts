"""Round-trip the complete compiled spelling set and compare the two font formats."""
from collections import Counter
from io import BytesIO
from time import monotonic
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from compile_large import group,OUT,WORK,json,FEATURES


def verify():
    t=monotonic()
    rows=json.loads((WORK/'words.json').read_bytes())
    info=json.loads((OUT/'layout.json').read_bytes())
    expected=json.loads((WORK/'expected.json').read_bytes())
    ttf=TTFont(OUT/'Etymoji-Regular.ttf',lazy=True)
    woff=TTFont(OUT/'Etymoji-Regular.woff2',lazy=True)
    cm=ttf.getBestCmap()
    keys,_,_=group(rows,cm,ttf['hmtx'].metrics,info['widths'])
    assert len(expected)==info['states']
    assert len(keys)==sum(1+len(r.get('forms',())) for r in rows)
    assert cm==woff.getBestCmap()
    for table in ('GSUB','GPOS','COLR','CPAL','hmtx'):
        assert ttf.getTableData(table)==woff.getTableData(table),table
    suffixes=['ttf','woff2']
    for variant,f in enumerate([ttf,woff]):
        if variant:
            output=BytesIO()
            f.flavor=None
            f.save(output)
            binary=output.getvalue()
        else:
            binary=(OUT/'Etymoji-Regular.ttf').read_bytes()
        font=hb.Font(hb.Face(binary))
        gid={chr(c):f.getGlyphID(n) for c,n in cm.items()}
        empty=f.getGlyphID('unmarked')
        ink=Counter()
        def shape(text,mode):
            buf=hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(font,buf,mode)
            return [g.codepoint for g in buf.glyph_infos]
        for script in (0,1):
            assert hb.Face(binary).get_language_feature_tags('GSUB',script,65535)==['calt',*FEATURES]
        for i,tag in enumerate(('calt',*FEATURES)):
            mode={} if not i else {tag:1}
            for w,idx in keys.items():
                result=shape(w,mode)
                want=expected[idx][i]
                assert result==[want]+[gid[c] for c in w],(w,i,idx,result,want)
                ink[i]+=want!=empty
            print(suffixes[variant],i,len(keys),'matched',ink[i],'visible',round(monotonic()-t,1),'s',flush=True)
        for w in list(keys)[::71]:
            for s in (w.upper(),w.title(),w.swapcase()):
                assert shape(s,{})==[expected[keys[w]][0]]+[gid[c] for c in s],s
            for s in ('7'+w,w+'_',w+'zzz','zz'+w):
                if s not in keys:
                    assert shape(s,{})==[gid[c] for c in s],s
        for w in ('sang','went','swimming','feet','mice','sushi','algebraic','karaoke'):
            assert shape(w,{'calt':0})==[gid[c] for c in w]
        for w in ('thou','hath','thy','saweth','bank','banana','punch','zzqyyrzz','xtea','tea123'):
            assert shape(w,{})==[gid[c] for c in w],w
    print('OK. Both fonts, complete matches and unchanged letters. Sampled case, unknowns and boundaries.')


if __name__=='__main__':verify()
