from scripts.lib.core.canon import MAP
from scripts.lib.core.target import to_glyphs  # noqa: F401
from scripts.lib.out import corpus
from scripts.lib.out import tables as T  # эталон и таблицы

"""Генератор-дерево: слово — путь по префиксному дереву рукописи (глифы ZL).
Корень берётся таблицей стыка (шум eps), дальше ветви выбираются по весам,
остановка — по доле токенов, кончающихся в узле."""
import collections
import itertools
import json
import random

from scripts.lib.core import metrics as C
from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    NOT_LETTER_DOT,
    TAGS,
)


def glyphs(t):
    t=t.lower(); out=[]; i=0
    while i<len(t):
        for a,b in MAP:
            if t.startswith(a,i): out.append(b); i+=len(a); break
        else: out.append(t[i]); i+=1
    return out
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
def cleanv(t):
    t=TAGS.sub("",t); t=BRACKETS.sub("",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".",t).split(".") if x]
L=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs if r.get('line_type')=='paragraph']
tok=[glyphs(w) for l in L for w in l]
CNT=collections.Counter(tuple(w) for w in tok)
class N:
    __slots__=("desc", "kids", "term")
    def __init__(self): self.term=0; self.desc=0; self.kids={}
ROOT=N()
for w,c in CNT.items():
    node=ROOT; node.desc+=c
    for g in w:
        node=node.kids.get(g)
        if node is None:
            node=N(); 
            # переустановить: нужно знать родителя
# аккуратная сборка через рекурсивный проход
ROOT=N()
for w,c in CNT.items():
    node=ROOT
    for g in w:
        if g not in node.kids: node.kids[g]=N()
        node=node.kids[g]; node.desc+=c
    node.term+=c
TR=collections.defaultdict(dict)
for l in L:
    for a,b in itertools.pairwise(l): TR[a[-1]][b[0]]=TR[a[-1]].get(b[0],0)+1
TR={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in TR.items()}
LENL=[len(l) for l in L]
WLEN=[len(w) for w in tok]
def walk(R,first,target,alpha=1.0):
    for _ in range(8):
        node=ROOT; out=[]; g=first; dead=False
        while len(out)<target:
            if g not in node.kids: dead=True; break
            node=node.kids[g]; out.append(g)
            if len(out)>=target: break
            if not node.kids: dead=True; break
            labs=list(node.kids)
            wts=[max(1e-9,node.kids[k].desc)**alpha for k in labs]
            g=R.choices(labs,weights=wts)[0]
        if not dead: return out
    return out
def gen(seed=1,eps=0.0,nlines=4100,alpha=1.0):
    R=random.Random(seed); out=[]; prev="a"
    for _ in range(nlines):
        k=R.choice(LENL); ws=[]
        for _ in range(k):
            d=TR.get(prev)
            if d and R.random()>=eps:
                labs=list(d); wts=list(d.values()); ch=R.choices(labs,weights=wts)[0]
            else:
                ch=R.choice(list(ROOT.kids))
            w=walk(R,ch,R.choice(WLEN),alpha=alpha)
            if not w: w=[ch]
            ws.append("".join(w)); prev=w[-1]
        out.append(ws)
    return out
if __name__=="__main__":
    print(T.ref_line())
    for alpha in (0.0,0.3,0.5,0.7,1.0):
        Lg=gen(1,0.1,alpha=alpha); flat=[w for l in Lg for w in l]; m=C.metrics(flat)
        print("alpha=%.1f типы %d гапакс %.1f%% длина %.2f h2 %.3f продолж %.2f топ10 %.1f%% внутри %.3f стык %.3f"%(
            alpha,m['types'],m['hapax'],m['length'],m['h2'],m['succ'],m['top10'],m['within'],m['boundary']))
