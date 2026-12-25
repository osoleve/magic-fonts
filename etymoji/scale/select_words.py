"""Choose one supported history per spelling. Keep the pilot's hand-reviewed exceptions."""
from collections import Counter,defaultdict
import re
from unicodedata import normalize
from fontTools.ttLib import TTFont
import orjson as json

from extract import WORK,ROOT
from build import LANGS, SOURCE

PILOT=ROOT/"etymoji"
allowed=TTFont(SOURCE).getBestCmap()
LETTERS={chr(c) for c in allowed if chr(c).islower() and chr(c).isalpha() and
         len(chr(c).upper())==1 and ord(chr(c).upper()) in allowed and c<0x250 and
         chr(c).upper().lower()==chr(c)}
OESET=LETTERS|set("ȳǣ")
POS={'noun','adj','verb','adv','intj','pron','prep','num','det','conj','particle','article','postp'}
BOR={'bor','borrowing','borrowed','lbor','slbor','ubor','learned borrowing','semi-learned borrowing','unadapted borrowing','smlbor'}
INH={'inh','inherited'}
DER={'der','derived'}
AFFIX={'af','affix','suf','suffix','pre','prefix'}
UNKNOWN={'unc','uncertain','unk','unknown','unclear','onoma','onomatopoeic'}
SHORT=dict(zip('ang enm non fr fro frm xno it roa-oit es pt de nl fi ja cs la la-med la-vul grc ar fa tr ota zh nci sa hi en nan-hbl tnq la-lat gml pal pgd dum ltc'.split(),
               'OE ME ON FR OF MF AN IT OI ES PT DE NL FI JA CS LA ML VL GR AR FA TR OT ZH NA SA HI EN HK TN LL MLG MP GA MD MC'.split()))
EXTRA={'la-new':'New Latin','la-lat':'Late Latin','la-med':'Medieval Latin','la-vul':'Vulgar Latin',
       'es-MX':'Mexican Spanish','pt-BR':'Brazilian Portuguese','nan-hbl':'Hokkien','fa-cls':'Classical Persian',
       'inc-hnd':'Hindustani','roa-oit':'Old Italian','es-ear':'Early Modern Spanish','ang-ang':'Anglian Old English',
       'ang-wsx':'West Saxon Old English','ang-nor':'Northumbrian Old English'}

def eligible(w):
    return 2<=len(w)<=28 and set(w)<=LETTERS

def clean(t):
    return normalize("NFC", t.split('<')[0].split(',')[0].strip())

def usable_old(t):
    t=clean(t)
    return t if 1<len(t)<=18 and set(t)<=OESET else None

def direct(ts,lang):
    """First relevant relationship only. A derived-from tag is weaker evidence than bor."""
    middle=None
    for n,k,a,b,c,unc in ts:
        n=n.rstrip('+')
        if n in UNKNOWN:
            return None
        if k!=lang:continue
        if n in ('ety','etymon'):
            if '<unc' in a+b or '<conj:' in a or c and not c.startswith(':') and ':' in c:
                return None
            if a==':af':return None
            if a in (':bor',':ubor',':lbor',':slbor',':inh',':der') and ':' in b:
                n=a[1:]
                a,b=b.split(':',1)
                unc=''
            elif a and a.startswith(':') and a not in (':from',':uder'):
                return None
            else:continue
        if n in AFFIX | {'com','compound','confix','blend','calque','clq','cal'} and not middle:
            return None
        if n not in BOR|INH|DER:continue
        if unc or '<unc' in a+b or ',' in a:return None
        if n in INH and a.split('-')[0]=='ang':
            return ('old','ang',usable_old(b))
        if a.split('-')[0]=='enm':
            middle=middle or clean(b)
            if '<ety:inh<ang:' in b:
                root=b.split('<ety:inh<ang:')[1].split('>')[0]
                return ('old','ang',usable_old(root))
            continue
        if a in ('en','mul','und','-','ang') or a.endswith('-pro') or n in INH:
            break
        return ('loan' if n in BOR else 'source',a,None)
    return ('middle','enm',middle) if middle else None

def stem(ts,w):
    """Accept a single explicit English affix attached to an attested stem."""
    for n,k,a,b,c,_ in ts:
        if n in UNKNOWN:return
        if k!='en':continue
        if n in ('ety','etymon') and a==':af':
            n,a,b,c='af',b,c,''
        if n in BOR|INH|DER|{'com','compound','blend','confix'}:return
        if n not in AFFIX:continue
        a,b=clean(a),clean(b)
        if not a or not b or c or ':' in a+b:return
        if n in ('pre','prefix') or a.endswith('-'):
            src=b
        elif n in ('suf','suffix') or b.startswith('-'):
            src=a
        else:return
        joined=a.rstrip('-')+b.lstrip('-')
        suffix=b.lstrip('-')
        if eligible(src) and len(src)>=3 and len(src)<len(w) and (
             joined==w or (src==a and a.endswith('y') and w==a[:-1]+'i'+suffix)
             or (src==a and a.endswith('e') and suffix[:1] in 'aeiou' and w==a[:-1]+suffix)
             or (src==a and suffix[:1] in 'aeiou' and a[-1] not in 'aeiou' and w==a+a[-1]+suffix)):
            return src
        return

def read():
    with (WORK/'entries.jsonl').open('rb') as file:
        for line in file:yield json.loads(line)

def only(d,key,value):
    if key not in d:d[key]=value
    elif d[key]!=value:d[key]=None

def main():
    languages=json.loads((WORK/'languages.json').read_bytes())|EXTRA
    codes=LANGS.copy()
    def code(lang):
        if lang in SHORT:return SHORT[lang]
        if lang not in languages or not re.fullmatch('[a-zA-Z-]{2,9}',lang):return None
        abbreviation=lang.upper()
        if abbreviation in codes and codes[abbreviation]!=languages[lang]:
            abbreviation=lang.lower()
        codes[abbreviation]=languages[lang]
        return abbreviation
    counts=Counter()
    middle={}
    for lang,w,pos,num,st,lem,forms,bases,ts,txt,d in read():
        if lang!='enm' or not lem:continue
        relation=direct(ts,'enm')
        if relation and relation[0]!='middle':
            only(middle,w,relation)
    print("Middle English",len(middle),flush=True)
    modern=set()
    archaic=set()
    base_words=set()
    references={}
    explicit=set()
    candidates={}
    derived={}
    for lang,w,pos,num,st,lem,forms,bases,ts,txt,mixed in read():
        if lang!='en':continue
        if pos not in POS:
            counts['other_pos_rows']+=1
            continue
        if not eligible(w) and w not in ('I','a'):
            counts['other_spelling_rows']+=1
            continue
        w=w.lower()
        if st:
            archaic.add(w)
            counts['archaic_only_rows']+=1
            continue
        counts['mixed_sense_rows']+=int(mixed)
        modern.add(w)
        for b in bases:
            if eligible(b) and b!=w:
                only(references,w,b)
                explicit.add(w)
        if not lem:continue
        base_words.add(w)
        for form in forms:
            if eligible(form):only(references,form,w)
        if not ts:continue
        if re.search(r'(?i)^(?:perhaps |possibly |probably |of (?:unknown|uncertain) origin|origin (?:unknown|uncertain))',txt):
            continue
        r=direct(ts,'en')
        if r and r[0]=='middle':
            r=middle.get(r[2])
        if not r:
            src=stem(ts,w)
            if src:
                if w not in derived:derived[w]=(src,num)
                elif derived[w] and derived[w][0]!=src:derived[w]=None
            continue
        kind,langid,oe=r
        c=code(langid)
        if not c or (kind=='old' and not oe):continue
        if kind=='loan':
            competing={a for n,k,a,b,_,_ in ts if n.rstrip('+') in BOR and k=='en'}
            if competing-{langid}:continue
        sig=(kind,c,oe)
        if w not in candidates:
            candidates[w]=(sig,num)
        elif candidates[w]:
            prev,section=candidates[w]
            if prev[1:]!=sig[1:]:
                candidates[w]=None
    obsolete=archaic-modern
    counts.update(current_spellings=len(modern),current_lemmas=len(base_words),archaic_only_spellings=len(obsolete),
                  ambiguous_histories=sum(x is None for x in candidates.values()),
                  competing_lemmas=sum(x is None for x in references.values()))
    items={}
    for w,v in candidates.items():
        if v:
            (kind,c,oe),num=v
            items[w]=dict(word=w,kind=kind,route=['OE','ME'] if oe else [c],oe=oe,section=num)
    reviewed={}
    for item in json.loads((PILOT/'words.json').read_bytes()):
        w=item['word']
        if w in obsolete:continue
        for f in item.pop('forms',[]):reviewed[f]=w
        item.pop('source')
        item['kind']='pilot'
        items[w]=item
    # Prefer the common verb readings over competing noun etymologies.
    for w,oe,forms in [
        ('be','bēon','am is are was were been being'),('go','gān','goes going gone went'),
        ('do','dōn','did does doing done'), ('have','habban','has had having'),
        ('run','rinnan','runs running ran'), ('swim','swimman','swims swimming swam swum'),
        ('read','rǣdan','reads reading'), ('how','hū',''), ('can','cann',''),
        ('a','ān',''),('an','ān',''),('i','ic',''),('as','eallswā',''),('so','swā',''),
        ('no','nān',''),('or','āþor',''),('more','māra',''),('well','wel',''),
        ('man','mann','men'),('room','rūm','rooms'),('will','willan',''),('may','magan',''),
        ('might','meahte',''),('down','dūne',''),('must','mōste',''),('still','stille',''),
        ('yet','ġīet',''),('right','reht',''),('long','long','longer longest'),
        ('think','þenċan','thinking thinks thought'),('say','seċġan','says saying said'),
        ('tell','tellan','tells telling told'),('come','cuman','came coming comes'),
        ('ask','āscian','asks asking asked'),('look','lōcian','looks looking looked'),
        ('side','sīde','sides'),('bring','bringan','brought bringing brings')]:
        if w in items and items[w]['kind']=='pilot':continue
        items[w]=dict(word=w,kind='old',oe=oe,route=['OE','ME'],section='1')
        if w in ('a','might'):items[w]['section']='2'
        if w in ('look',):items[w].pop('section')
        if w=='i':items[w]['note']='First-person pronoun. Capitals and lowercase share a lookup.'
        for f in forms.split():reviewed[f]=w
    for w,c,forms in [('get','ON','got getting gets gotten'),('just','OF',''),('people','AN','peoples')]:
        items[w]=dict(word=w,kind='source',route=[c],section='1')
        for f in forms.split():reviewed[f]=w
    blocked={'bank','punch','banana','thee','thou','thine','thy','ye','hath','doth','saweth','runned'}
    for w in blocked:
        items.pop(w,None)
    # Do not let a manual inflection override invalidate a downstream stem.
    for f in reviewed:items.pop(f,None)
    counts['unextended_lemmas']=len(items)
    for w in sorted(derived,key=lambda s:(len(s),s)):
        if not derived[w] or w in items or w in candidates or w in reviewed:continue
        b,section=derived[w]
        if b not in items or w in blocked:continue
        base=items[b]
        # A modern English formation is never labelled as borrowed or inherited.
        origin=base['route'][0] if base.get('oe') or base['kind']=='stem' else base['route'][-1]
        items[w]=dict(word=w,kind="stem",stem=b,section=section,route=[origin,'EN'])
    refs=defaultdict(list)
    curated_verbs={'be','go','read','run','swim','get','do','have','think','bring','say','ask','sing','write','see','eat','drink','come','can'}
    for form,w in (references|reviewed).items():
        if form in obsolete or form in blocked or w not in items or (form in items and form not in reviewed):continue
        if w in curated_verbs and form not in reviewed:continue
        if form.endswith('eth') and form not in ('teeth','twentieth'):continue
        if w in reviewed:continue
        if form in reviewed:items.pop(form,None)
        if form in candidates and candidates[form] is None and form not in reviewed:continue
        if form in base_words and form not in reviewed and form not in explicit:
            counts['headword_collisions']+=1
            continue
        refs[w].append(form)
    for w,row in items.items():
        if refs.get(w):row['forms']=sorted(refs[w])
    rows=[{k:v for k,v in row.items() if v} for w,row in sorted(items.items())]
    counts.update(lemmas=len(items),spellings=sum(1+len(row.get("forms",[])) for row in rows),
                  old_heads=sum(1 for r in rows if r.get('oe')))
    counts.update(Counter(r['kind'] for r in rows))
    used={s for r in rows for s in r['route']}
    for name,value in [('words',rows),('codes',{k:codes[k] for k in sorted(used)}),('counts',counts)]:
        (WORK/(name+'.json')).write_bytes(json.dumps(value,option=0 if name=='words' else json.OPT_INDENT_2))
    print(counts,len(used),'codes')

if __name__=='__main__':main()
