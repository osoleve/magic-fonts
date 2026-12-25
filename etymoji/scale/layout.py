"""Compile whole-word matches to OpenType lookups, without per-word glyphs.

The input is one invisible state inserted before each word and a temporary
copy of its final letter. A small trie routes that state to a bucket. One
chained class rule selects a shared result; all text letters stay intact.
Binary assembly keeps the memory cost bounded at dictionary scale.
"""
from collections import defaultdict
from struct import pack


def u(*values):
    return pack('>'+str(len(values))+'H',*values)


def counted(items):
    return u(len(items),*items)


def offsets(start,items):
    out=[]
    for item in items:
        out.append(start if item else 0)
        start+=len(item)
    return u(*out)


def indexed(items,base=0):
    return u(len(items))+offsets(base+2+2*len(items),items)+b''.join(items)


def coverage(gids):
    return u(1)+counted(sorted(gids))


def classdef(values):
    keys=sorted(values)
    a,b=keys[0],keys[-1]
    if b-a+1>3*len(keys):
        return u(2,len(keys))+b''.join(u(k,k,values[k]) for k in keys)
    return u(1,a,b-a+1)+u(*(values.get(i,0) for i in range(a,b+1)))


def single(items):
    ids=sorted(items)
    return u(2,6+2*len(ids),len(ids))+u(*(items[i] for i in ids))+coverage(ids)


def multiple(items):
    ids=sorted(items)
    body=indexed([counted(items[i]) for i in ids],4)
    return u(1,4+len(body))+body+coverage(ids)


def contextual(back,cur,ahead,action):
    # Chaining contextual format 3, used only at word boundaries.
    tables=[coverage(row) for row in back+[cur]+ahead]
    begin=10+2*len(tables)+(4 if action is not None else 0)
    locations=iter([begin+sum(map(len,tables[:i])) for i in range(len(tables))])
    buf=u(3,len(back),*(next(locations) for _ in back))+u(1,next(locations))
    buf+=u(len(ahead),*(next(locations) for _ in ahead))
    buf+=u(0) if action is None else u(1,0,action)
    assert len(buf)==begin
    return buf+b''.join(tables)


def chains(block,alphabet):
    """ChainContext format 2. The only consumed input is the state glyph."""
    gids=sorted(block)
    classes=[coverage(gids),classdef({0:0}),classdef({g:i+1 for i,g in enumerate(gids)}),alphabet]
    start=14+2*len(gids)
    sets=[block[g] for g in gids]
    header=u(2)+offsets(start,classes)+u(len(gids)+1,0)
    buf=header+offsets(start+sum(map(len,classes)),sets)+b''.join(classes+sets)
    assert len(buf)<65536,len(buf)
    return buf


def records(named):
    parts=[v for k,v in named]
    start=2+6*len(named)
    result=u(len(named))
    for k,v in named:
        result+=k.encode('ascii')+u(start)
        start+=len(v)
    return result+b''.join(parts)


class Layout:
    def __init__(self):
        self.lookups=[]
        self.features=defaultdict(list)

    def add(self,kind,tables,feature="calt"):
        index=len(self.lookups)
        if feature:
            self.features[feature].append(index)
        assert all(len(t)<65536 for t in tables)
        self.lookups.append((kind,tables))
        return index

    def mapping(self,d,feature='calt'):
        items=sorted(d.items())
        if items:
            self.add(1,[single(dict(items[i:i+14000])) for i in range(0,len(items),14000)],feature)

    def routing(self,rules,alphabet):
        # All bucket states share action columns. Each column can map each
        # state to a different target, reusing lookup IDs across the trie.
        columns=[]
        blocks=[]
        block={}
        size=0
        first=len(self.lookups)
        for state,edges in sorted(rules.items()):
            rows=[]
            actions={}
            for lookahead,result in edges:
                idx=actions.setdefault(result,len(actions))
                if idx==len(columns):columns.append({})
                columns[idx][state]=result
                rows.append(u(0,1,len(lookahead),*lookahead,1,0,first+idx))
            data=indexed(rows)
            if size+len(data)>51000:
                blocks.append(chains(block,alphabet))
                size=0
                block={}
            block[state]=data
            size+=len(data)+6
        if block:blocks.append(chains(block,alphabet))
        for col in columns:self.add(1,[single(col)],None)
        self.add(6,blocks)

    def encode(self):
        # Each actual table can be megabytes away from the lookup header.
        # Keep all short offsets within 16 bits by using extension lookups.
        chunks=[]
        header_len=2+2*len(self.lookups)+sum(6+10*len(t) for k,t in self.lookups)
        assert header_len<65536,header_len
        p=2+2*len(self.lookups)
        q=header_len
        heads=[]
        for k,ts in self.lookups:
            n=len(ts)
            start=6+2*n
            h=u(7,0,n,*(start+i*8 for i in range(n)))
            for i,t in enumerate(ts):
                h+=u(1,k)+pack('>I',q-(p+start+i*8))
                chunks.append(t)
                if len(t)%2:chunks.append(b'\0')
                q+=len(t)+len(t)%2
            heads.append(h)
            p+=len(h)
        assert p==header_len
        feature_list=[]
        for tag,ids in sorted(self.features.items()):
            params=u(0,255+int(tag[-1])) if tag.startswith('ss') else b''
            feature_list.append((tag,u(4+2*len(ids) if params else 0)+counted(ids)+params))
        script=u(4,0,0,65535)+counted(range(len(feature_list)))
        scripts=records([('DFLT',script),('latn',script)])
        features=records(feature_list)
        return u(1,0,10,10+len(scripts),10+len(scripts)+len(features))+scripts+features+indexed(heads)+b''.join(chunks)


def dictionary(layout,keys,classes,initial,allocate,limit=400):
    """Partition by whole prefix, up to a fixed maximum leaf size."""
    levels=[]
    final=defaultdict(list)
    ids={name:i+1 for i,name in enumerate(sorted(classes))}
    n=len(ids)
    lookup={g:ids[ch]+extra*n for ch,pairs in classes.items()
            for extra,gs in enumerate(pairs) for g in gs}
    alpha=classdef(lookup)

    def visit(state,words,depth):
        if len(words)<=limit:
            final[state]=[(tuple(ids[c] for c in w[:-1])+(ids[w[-1]]+n,),keys[w]) for w in words]
            return
        groups=defaultdict(list)
        for word in words:
            groups[word[:depth+1]].append(word)
        if depth==len(levels):levels.append(defaultdict(list))
        for prefix,group in sorted(groups.items()):
            mid=tuple(ids[c] for c in prefix)
            if len(group[0])==len(prefix):
                # Sorted words put the exact prefix before longer matches.
                final[state].append((mid[:-1]+(mid[-1]+n,),keys[group[0]]))
                group=group[1:]
            if group:
                child=allocate()
                levels[depth][state].append((mid,child))
                visit(child,group,depth+1)
    visit(initial,sorted(keys),0)
    for level in levels:
        if level:layout.routing(level,alpha)
    layout.routing(final,alpha)
    return len(levels)
