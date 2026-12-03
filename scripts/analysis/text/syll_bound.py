import os as _os
from repo import SCRIPTS as _SCRIPTS, find_file as _repo  # пути к файлам scripts/
import corpus
"""Верхняя граница для слоговой подстановки: хватает ли итальянских слов по слогам."""
import json, collections, importlib.util
import inventory as _inv  # единый инвентарь
V = _inv.VOWELS_AEIOU | {"y"}
def syl(w):
    n=0
    for ch in w:
        if ch in V: n+=1
    return max(1,n)
def ms():
    t=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        t += [w for w in d["text_clean"].replace("."," ").split() if w]
    return t
def it(p):
    out=[]
    for w in open(p,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=3: out.append(w)
    return out
for name,words in [("рукопись",ms()),("Cucina",it(corpus.path("cucina.txt"))),("Martino",it(corpus.path("martino_clean.txt")))]:
    cnt=collections.Counter(words)
    by=collections.Counter(syl(w) for w in cnt)
    print("%-10s типов %5d; по слогам: %s"%(name,len(cnt),
          " ".join("%d:%d"%(k,v) for k,v in sorted(by.items()) if k<=5)))
# необходимое условие биекции: для каждого k типов рукописи <= типов итальянского
cms=collections.Counter(syl(w) for w in collections.Counter(ms()))
cit=collections.Counter(syl(w) for w in collections.Counter(it(corpus.path("cucina.txt"))))
print("\nнеобходимое условие слоговой биекции (рукопись <= итал):")
ok=True
for k in sorted(set(cms)|set(cit)):
    if k>6: continue
    good=cms.get(k,0)<=cit.get(k,0)
    ok&=good
    print("  %d слога: рукопись %d, Cucina %d %s"%(k,cms.get(k,0),cit.get(k,0),"ок" if good else "НЕВОЗМОЖНО"))
print("\nвывод: биекция по слогам %s"%("возможна" if ok else "невозможна — у рукописи больше слов данной длины, чем есть в итальянском"))
