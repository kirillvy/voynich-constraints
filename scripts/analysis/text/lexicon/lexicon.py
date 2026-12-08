from scripts.lib.out import corpus

"""Словарный дешифратор: сколько в тексте разных «имён» и замыкается ли список.

Три оценки объёма словаря по одному и тому же корпусу:
  наблюдаемые типы V;
  Good-Turing: сколько новых типов даст ещё столько же текста (≈ число гапаксов);
  Chao1: S + f1^2/(2 f2) — оценка полного словаря.
Если рукопись — закрытый перечень веществ, словарь должен насыщаться: при
удвоении текста новых типов почти не будет. Если это запись речи/поток — не будет.

Запуск: ./run -m scripts.analysis.text.lexicon.lexicon
"""
import collections
import json
import random
import re

from scripts.lib.out import report as rep  # вывод
from scripts.lib.text import ivtff
from scripts.lib.text import layout as _m_layout
from scripts.lib.text.regexes import (  # именованные регулярки
    NOT_LOWER_PLUS,
    PUNCT,
)


def load_manuscript():
    recs = [json.loads(l) for l in open(corpus.path(corpus.EVA_LINES))]
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        t = " ".join(ivtff.tokens(r.get("text_raw") or ""))
        pages[r["page_id"]].extend(tok for tok in re.split(PUNCT, t)
                                   if tok.strip() and re.fullmatch(r"[a-z]+", tok.strip()))
    return pages

def stats(name, words):
    c = collections.Counter(words)
    V = len(c)
    f1 = sum(1 for q in c.values() if q == 1)
    f2 = sum(1 for q in c.values() if q == 2)
    chao = V + (f1 * f1 / (2 * f2)) if f2 else float("inf")
    # Heap: сколько типов при удвоении текста (выборка с возвращением, 20 прогонов)
    R = random.Random(0)
    grow = []
    for _ in range(20):
        half = [R.choice(words) for _ in range(len(words))]
        grow.append(len(set(half)))
    rep.note("%-16s токенов %6d  типов %5d  гапаксов %5d  дублей %4d  "
             "Chao1 %6.0f  при том же объёме новых типов %5.0f (%.0f%%)"
             % (name, len(words), V, f1, f2, chao,
                len(set(words)) - sum(grow) / len(grow),
                100 * (1 - sum(grow) / len(grow) / V)))
    return V, chao

def load_latin(path=None):
    path = path or corpus.path(corpus.PLINY)
    txt = open(path, encoding="utf-8", errors="ignore").read().lower()
    txt = txt.replace("æ", "e").replace("œ", "oe").replace("j", "i").replace("u", "v")
    return [w for w in re.split(NOT_LOWER_PLUS, txt) if w]


if __name__ == "__main__":
    pages = load_manuscript()
    mw = [w for p, ws in pages.items() for w in ws]
    stats("рукопись", mw)
    lat = load_latin()
    stats("латынь (Плиний)", lat)
    cato = [w for w in re.split(NOT_LOWER_PLUS, open(corpus.path(corpus.LATIN), encoding="utf-8").read().lower()) if w]
    stats("латынь (Цезарь)", cato)
    L = _m_layout
    gen = [x for p in L.gen_wrap(1) for l in p for x in l.split()]
    stats("наш генератор", gen)
