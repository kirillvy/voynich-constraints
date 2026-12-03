"""Два колеса по Фанти: счётное (сколько слогов в слове) + подстановочное (слог → код).

Счётное колесо задаёт число слогов независимо от открытого текста; подстановочное
переводит слог в код, с омофонами по позиции колеса.
"""
import random

from scripts.lib.core import metrics as C
from scripts.lib.out import corpus  # пути к данным
from scripts.lib.text import inventory as _inv  # единый инвентарь

V = _inv.VOWELS_AEIOU
CODES=["ch","sh","ct","ck","ok","ot","qo","dy","ai","ol","in","ar","or","al","ey","ee"]
def syllables(w):
    out,cur=[],""
    for ch in w:
        cur+=ch
        if ch in V: out.append(cur); cur=""
    if cur:
        if out: out[-1]+=cur
        else: out.append(cur)
    return [s for s in out if any(c in V for c in s)]
def build_codes(syls, homophones=1):
    rng=random.Random(5); tab={}
    for i,s in enumerate(sorted(syls)):
        if homophones==1:
            tab[s]=[CODES[i%len(CODES)]+CODES[(i*3+1)%len(CODES)]]
        else:
            tab[s]=[CODES[(i+k)%len(CODES)]+CODES[(i*3+k+1)%len(CODES)] for k in range(homophones)]
    return tab
def run(path, count_mode="cycle", homophones=3, seed=1):
    txt=open(path,encoding="utf-8").read()
    words=[w.lower() for w in LETTER_RUN.findall(txt)][:40000]
    syll_lists=[syllables(w) for w in words if syllables(w)]
    allsyl=sorted({s for ss in syll_lists for s in ss})
    tab=build_codes(allsyl,homophones)
    out=[]; k=0
    for ss in syll_lists:
        if count_mode=="cycle": n=[1,2,2,3][k%4]
        elif count_mode=="square": n=2
        else: n=len(ss)
        take=ss[:n] if len(ss)>=n else ss+[ss[-1]]*(n-len(ss))
        w="".join(tab[s][k%len(tab[s])] for s in take)
        out.append(w); k+=1
    m=C.metrics(out)
    return m
from scripts.lib.core.canon import (
    EVA as MAN,  # единственный источник (scripts/lib/canon.py)
)
from scripts.lib.out import report as rep  # вывод
from scripts.lib.text.regexes import LETTER_RUN  # именованные регулярки

rep.header("корпус", pre_head=("счёт", "омо")); rep.line("рукопись", MAN, pre=("-", "-"))
for p in (corpus.path(corpus.CUCINA),corpus.path(corpus.MEDIT),corpus.path(corpus.MARTINO)):
    for cm in ("cycle","plain","square"):
        for h in (1,3):
            try: m=run(p,cm,h)
            except FileNotFoundError: continue
            rep.line(p.split("/")[-1][:10], m, pre=(cm, h))
