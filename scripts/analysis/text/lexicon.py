#!/usr/bin/env python3
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
import corpus
"""Словарный дешифратор: сколько в тексте разных «имён» и замыкается ли список.

Три оценки объёма словаря по одному и тому же корпусу:
  наблюдаемые типы V;
  Good-Turing: сколько новых типов даст ещё столько же текста (≈ число гапаксов);
  Chao1: S + f1^2/(2 f2) — оценка полного словаря.
Если рукопись — закрытый перечень веществ, словарь должен насыщаться: при
удвоении текста новых типов почти не будет. Если это запись речи/поток — не будет.

Запуск: python3 lexicon.py
"""
import json, re, collections, random, importlib.util


def load_manuscript():
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        t = re.sub(r"<[^>]*>", " ", r.get("text_clean") or "")
        pages[r["page_id"]].extend(tok for tok in re.split(r"[.,;?]", t)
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
    print("%-16s токенов %6d  типов %5d  гапаксов %5d  дублей %4d  "
          "Chao1 %6.0f  при том же объёме новых типов %5.0f (%.0f%%)"
          % (name, len(words), V, f1, f2, chao,
             len(set(words)) - sum(grow) / len(grow),
             100 * (1 - sum(grow) / len(grow) / V)))
    return V, chao


def load_latin(path="data/pliny.txt"):
    txt = open(path, encoding="utf-8", errors="ignore").read().lower()
    txt = txt.replace("æ", "e").replace("œ", "oe").replace("j", "i").replace("u", "v")
    return [w for w in re.split(r"[^a-z]+", txt) if w]


if __name__ == "__main__":
    pages = load_manuscript()
    mw = [w for p, ws in pages.items() for w in ws]
    stats("рукопись", mw)
    lat = load_latin()
    stats("латынь (Плиний)", lat)
    cato = [w for w in re.split(r"[^a-z]+", open(corpus.path("latin.txt"), encoding="utf-8").read().lower()) if w]
    stats("латынь (Цезарь)", cato)
    spec = importlib.util.spec_from_file_location("L", _repo("layout.py"))
    L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
    gen = [x for p in L.gen_wrap(1) for l in p for x in l.split()]
    stats("наш генератор", gen)
