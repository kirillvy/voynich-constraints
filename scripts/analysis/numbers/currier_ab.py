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
"""Currier A vs B: язык или жанр?

В рукописи A почти целиком ботаника, B — звёзды и «биологический» раздел.
Поэтому сравнивать A с B напрямую нельзя: различие может быть тематическим.

Чистое сравнение — на одном жанре: ботаника в A против ботаники в B.
И контроль на жанр внутри одного языка: ботаника B против биологии B.
"""
import json
import re
import math
import random
import collections

random.seed(3)


def clean(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]


rows = []
for ln in open(corpus.path("eva_lines.jsonl")):
    d = json.loads(ln)
    ws = clean(d.get("text_clean") or d.get("text_raw") or "")
    if len(ws) >= 2:
        rows.append((d["page_id"], d.get("currier_language") or "?",
                     d.get("section") or "?", ws))

groups = collections.defaultdict(lambda: collections.defaultdict(list))
for page, cur, sec, ws in rows:
    if cur in ("A", "B"):
        groups[(cur, sec)][page].append(ws)

print("доступные группы (язык, раздел): строки / страницы")
for k in sorted(groups, key=lambda x: -sum(len(v) for v in groups[x].values())):
    n = sum(len(v) for v in groups[k].values())
    print("  %-1s %-14s %5d строк  %3d стр." % (k[0], k[1], n, len(groups[k])))


class CharLM:
    def __init__(self, order=6, D=0.75):
        self.order = order
        self.D = D
        self.c = [collections.Counter() for _ in range(order + 1)]
        self.ctx = [collections.Counter() for _ in range(order + 1)]
        self.dist = [collections.Counter() for _ in range(order + 1)]

    def train(self, seqs):
        o = self.order
        for s in seqs:
            s = "\x00" * o + s
            for i in range(o, len(s)):
                for k in range(o + 1):
                    self.c[k][s[i - k:i + 1]] += 1
                    self.ctx[k][s[i - k:i]] += 1
        for k in range(o + 1):
            for g in self.c[k]:
                self.dist[k][g[:-1]] += 1
        self.uni = self.c[0]
        self.N = sum(self.uni.values())
        self.V = len(self.uni)

    def bits(self, seqs, o):
        O = self.order
        tot, n = 0.0, 0
        for s in seqs:
            s = "\x00" * O + s
            for i in range(O, len(s)):
                hist = s[max(0, i - o):i]
                p = (self.uni[s[i]] + 0.5) / (self.N + 0.5 * self.V)
                for k in range(1, o + 1):
                    ctx = hist[-k:]
                    ck = self.ctx[k].get(ctx, 0)
                    if not ck:
                        continue
                    cwk = self.c[k].get(ctx + s[i], 0)
                    p = max(cwk - self.D, 0) / ck + (self.D * self.dist[k].get(ctx, 1) / ck) * p
                tot -= math.log2(max(p, 1e-12))
                n += 1
        return tot / n


def texts(pages, test_frac=0.5):
    ids = sorted(pages)
    random.shuffle(ids)
    cut = max(1, int((1 - test_frac) * len(ids)))
    tr = [" ".join(ws) for p in ids[:cut] for ws in pages[p]]
    te = [" ".join(ws) for p in ids[cut:] for ws in pages[p]]
    return tr, te


def show(target, sources, k=5):
    tr, te = texts(groups[target])
    print("\nцель: %s %s — тест %d строк" % (target[0], target[1], len(te)))
    for src in sources:
        m = CharLM()
        m.train(texts(groups[src])[0])
        tag = "тот же язык" if src[0] == target[0] else "другой язык"
        tag2 = "тот же жанр" if src[1] == target[1] else "другой жанр"
        print("   обучена на %s %-14s (%s, %s): %.2f бит/симв" %
              (src[0], src[1], tag, tag2, m.bits(te, k)))


show(("B", "herbal"), [("B", "herbal"), ("A", "herbal"), ("B", "biological")])
show(("A", "herbal"), [("A", "herbal"), ("B", "herbal"), ("A", "stars")])
show(("B", "biological"), [("B", "biological"), ("B", "stars"), ("A", "herbal")])

print("\n=== глобально: кривые A и B ===")


def all_text(pages):
    return [" ".join(ws) for p in pages for ws in pages[p]]


Apage = collections.defaultdict(list)
Bpage = collections.defaultdict(list)
for page, cur, sec, ws in rows:
    if cur == "A":
        Apage[page].append(ws)
    elif cur == "B":
        Bpage[page].append(ws)
Atr, Ate = texts(Apage, 0.2)
Btr, Bte = texts(Bpage, 0.2)
for name, tr, te in (("A→A", Atr, Ate), ("B→B", Btr, Bte),
                     ("A→B", Atr, Bte), ("B→A", Btr, Ate)):
    m = CharLM()
    m.train(tr)
    print("  %-5s " % name + " ".join("%.2f" % m.bits(te, kk) for kk in range(1, 7)))
