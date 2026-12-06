from scripts.lib.out import corpus

"""Верхние границы для трёх классов шифра: слово, буква, слог (+ слова в начале строк)."""
import collections
import json

from scripts.lib.out import report as rep  # вывод
from scripts.lib.text import inventory as _inv  # единый инвентарь

V = _inv.VOWELS_AEIOU | {"y"}
def syl(w): return max(1,sum(1 for ch in w if ch in V))
def load_ms():
    toks=[]; lines=[]
    for line in open(corpus.path(corpus.EVA_LINES),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        ws=[w for w in d["text_clean"].replace("."," ").split() if w]
        if ws: toks+=ws; lines.append(ws)
    return toks, lines
def it(p):
    out=[]
    for w in open(p,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=2: out.append(w)
    return out
ms,lines=load_ms()
cnt=collections.Counter(ms)
rep.note("=== СЛОВА В НАЧАЛЕ СТРОК ===")
first=[l[0] for l in lines]
fc=collections.Counter(first)
rep.note("строк %d, разных первых слов %d (в корпусе %d)" % (len(first), len(fc), len(cnt)))
rep.note(f"топ-10 доля: {100*sum(v for _,v in fc.most_common(10))/len(first):.1f}%; топ-3: {fc.most_common(3)}")
rep.note(f"длина первых слов {sum(len(w) for w in first)/len(first):.2f}, слогов {sum(syl(w) for w in first)/len(first):.2f} (в корпусе {sum(len(w)*c for w,c in cnt.items())/len(ms):.2f}/{sum(syl(w)*c for w,c in cnt.items())/len(ms):.2f})")
rep.note("\n=== ГРАНИЦА БУКВЕННОГО ШИФРА: типы по длине ===")
for name,words in [("рукопись",ms),("Данте",it(corpus.path(corpus.DANTE))),("Cucina",it(corpus.path(corpus.CUCINA))),("medlat",it(corpus.path(corpus.MEDLAT)))]:
    c=collections.Counter(set(words)); by=collections.Counter(len(w) for w in c)
    rep.note("%-10s типов %6d | %s" % (name, len(c), " ".join("%d:%d" % (k, by.get(k, 0)) for k in range(1, 9))))
rep.note("\n=== ГРАНИЦА СЛОВЕСНОГО ШИФРА ===")
for name,words in [("рукопись",ms),("Данте",it(corpus.path(corpus.DANTE))),("medlat",it(corpus.path(corpus.MEDLAT)))]:
    c=collections.Counter(words); n=len(words)
    rep.note("%-10s токенов %6d типов %6d; топ-10 слов (локальный счёт) %.1f%%; топ-50 %.1f%%" % (name, n, len(c),
        100*sum(v for _,v in c.most_common(10))/n, 100*sum(v for _,v in c.most_common(50))/n))
