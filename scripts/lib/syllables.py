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
"""Слоговой тест: разложить слова на слоги по позиционной статистике и посмотреть,
получается ли замкнутый инвентарь (силлабарий) или открытый набор (фонетическая запись).

Слог = (начало) + гласная + (хвост), начало максимальное: согласные перед гласной
относятся к следующему слогу. Гласные EVA: a e i o y (y ведёт себя как гласная:
dy, ly, ry — это C+V).

Запуск: python3 syllables.py
"""
import json, re, collections, statistics, random, math

import inventory as _inv  # единый инвентарь
import corpus  # пути к данным (data/third_party и т.д.)
MULTI, VOW = _inv.MULTI, _inv.VOWELS


def glyphs(w):
    out, i = [], 0
    while i < len(w):
        for m in MULTI:
            if w.startswith(m, i):
                out.append(m); i += len(m); break
        else:
            out.append(w[i]); i += 1
    return out


def syllabify(w):
    g = glyphs(w)
    n = len(g)
    if not n: return []
    vpos = [i for i, x in enumerate(g) if x in VOW]
    if not vpos: return [w]
    starts = []
    for k, v in enumerate(vpos):
        s = v
        # начало: согласные перед гласной, но не заходя в предыдущий слог
        lim = (vpos[k - 1] + 1) if k else 0
        j = v
        while j - 1 >= lim and g[j - 1] not in VOW:
            j -= 1
        starts.append(j)
    starts[0] = 0
    out = []
    for a, b in zip(starts, starts[1:] + [n]):
        if b > a: out.append("".join(g[a:b]))
    return out


def load_manuscript():
    _root = _os.path.dirname(_SCRIPTS)
    _p = _os.path.join(_root, "data", "third_party", "eva_lines.jsonl")
    if not _os.path.exists(_p):
        _p = _os.path.join(_root, "data", "eva_lines.jsonl")
    recs = [json.loads(l) for l in open(_p, encoding="utf-8")]
    pages = collections.defaultdict(list)
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        t = re.sub(r"<[^>]*>", " ", r.get("text_clean") or "")
        for tok in re.split(r"[.,;?]", t):
            tok = tok.strip().lower()
            if tok and re.fullmatch(r"[a-z]+", tok): pages[r["page_id"]].append(tok)
    return pages


def load_latin(path=None):
    path = path or corpus.path("pliny.txt")
    txt = open(path, encoding="utf-8", errors="ignore").read().lower()
    txt = txt.replace("æ", "e").replace("œ", "oe").replace("j", "i").replace("u", "v")
    ws = [w for w in re.split(r"[^a-z]+", txt) if w]
    return {"latin": ws}


def fit(words):
    syl = collections.Counter()
    per = []
    for w in words:
        s = syllabify(w)
        syl.update(s); per.append(s)
    return syl, per


def report(name, words, holed=None):
    syl, per = fit(words)
    tot = sum(syl.values())
    rank = [q for _, q in syl.most_common()]
    cov20 = sum(rank[:20]) / tot * 100
    cov50 = sum(rank[:50]) / tot * 100
    covall = sum(rank[:200]) / tot * 100
    xs = [math.log(i + 1) for i in range(min(100, len(rank)))]
    ys = [math.log(q) for q in rank[:100]]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs)
    # доля слогов, которых нет в обучении (для отложенных страниц)
    oov = None
    if holed:
        train = set()
        for p, ws in holed.items():
            if p not in WORDS_OUT: train.update(s for w in ws for s in syllabify(w))
        held = [w for p, ws in holed.items() if p in WORDS_OUT for w in ws]
        hs = [s for w in held for s in syllabify(w)]
        oov = 100 * sum(1 for s in hs if s not in train) / len(hs) if hs else None
    print("%-14s слов %6d  слогов в словаре %5d  на слово %4.2f  топ-20 %4.1f%%  "
          "топ-50 %4.1f%%  топ-200 %4.1f%%  наклон Zipf %+.2f%s"
          % (name, len(words), len(syl), tot / len(words), cov20, cov50, covall, slope,
             "" if oov is None else "  новых слогов %4.1f%%" % oov))
    return syl


WORDS_OUT = set()
if __name__ == "__main__":
    pages = load_manuscript()
    allw = [w for p, ws in pages.items() for w in ws]
    # отложенные 10% страниц
    R = random.Random(11)
    ps = sorted(pages)
    R.shuffle(ps)
    WORDS_OUT.update(ps[: int(len(ps) * 0.1)])
    print("страниц %d, слов %d, отложено страниц %d" % (len(pages), len(allw), len(WORDS_OUT)))
    m = report("рукопись", allw, holed=pages)
    lat = load_latin()
    report("латынь (Плиний)", lat["latin"])
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("L", _repo("layout.py"))
        L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
        gen = [x for p in L.gen_wrap(1) for l in p for x in l.split()]
        report("наш генератор", gen)
    except Exception as e:
        print("генератор не прогнан:", e)
    # слоговые пары и легальность
    pairs = collections.Counter()
    starts = collections.Counter()
    for w in allw:
        s = syllabify(w)
        if len(s) >= 2:
            for a, b in zip(s, s[1:]): pairs[(a, b)] += 1
            starts[s[0]] += 1
    print("слоговых пар (тип) %d, токенов пар %d; начальных слогов %d (топ-5: %s)"
          % (len(pairs), sum(pairs.values()), len(starts),
             ", ".join("%s %d" % (a, q) for a, q in starts.most_common(5))))
    print("топ слогов: %s" % ", ".join("%s(%d)" % (s, q) for s, q in m.most_common(15)))
    print("примеры разбора: %s" % "; ".join(
        "%s → %s" % (w, "-".join(syllabify(w)))
        for w in ["qokeedy", "daiin", "chedy", "okeol", "otar", "qokaiin", "shedy", "chol"]))
