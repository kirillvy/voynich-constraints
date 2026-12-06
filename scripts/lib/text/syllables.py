
from scripts.lib.out import corpus  # пути к данным (data/third_party и т.д.)
from scripts.lib.text import inventory as _inv  # единый инвентарь
from scripts.lib.text import layout as _m_layout

"""Слоговой тест: разложить слова на слоги по позиционной статистике и посмотреть,
получается ли замкнутый инвентарь (силлабарий) или открытый набор (фонетическая запись).

Слог = (начало) + гласная + (хвост), начало максимальное: согласные перед гласной
относятся к следующему слогу. Гласные EVA: a e i o y (y ведёт себя как гласная:
dy, ly, ry — это C+V).

Запуск: ./run -m scripts.lib.text.syllables
"""
import collections
import itertools
import math
import random
import re
import statistics

from scripts.lib.text.regexes import (  # именованные регулярки
    NOT_LOWER_PLUS,
)

MULTI, VOW = _inv.MULTI, _inv.VOWELS

# Слоги, утверждённые вручную и не выводимые из частей словаря:
# `ee` — `okeeo = o·ee·o`; `eey` — суффикс `qokeeey`; `ky` — окончание
# `sheeky = she·e·ky`; `eky` — `cheeky = che·eky`, `cheky = ch·eky`,
# `sheeky = she·eky`, `sheky = sh·eky`.
EXTRA_UNITS = frozenset({"ee", "eey", "ky", "eky"})


def learned_parts(voc=None):
    """Счётчик непустых частей статей словаря (prefix/core/ending)."""
    voc = voc if voc is not None else corpus.vocabulary()
    cnt = collections.Counter()
    for e in voc.values():
        for key in ("prefix", "core", "ending"):
            part = (e.get(key) or "").strip().lower()
            if part:
                cnt[part] += 1
    return cnt


def learned_units(voc=None):
    """Размеченные слоги плюс вручную утверждённые (`EXTRA_UNITS`).

    Пока словарь пуст, ручные слоги не включаются: иначе пустой словарь
    находил бы полные разборы.
    """
    parts = set(learned_parts(voc))
    return parts | (set(EXTRA_UNITS) if parts else set())


_MULTI = tuple(sorted(_inv.MULTI, key=len, reverse=True))


def glyph_units(word):
    """Слово как последовательность глифов: ``chol`` → ``["ch", "o", "l"]``.

    ``ch/sh/cth/ckh/cfh/cph`` — один глиф, а не два знака: резать слово между
    ``c`` и ``h`` нельзя, иначе разбор уезжает в другую единицу.
    """
    word = (word or "").lower()
    units, i = [], 0
    while i < len(word):
        for g in _MULTI:
            if word.startswith(g, i):
                units.append(g)
                i += len(g)
                break
        else:
            units.append(word[i])
            i += 1
    return units


def decompose(word, units):
    """Жадно разложить слово на известные слоги; None — не выходит.

    На каждом шаге берётся самый длинный слог; если он заводит в тупик,
    пробуется следующий по длине. Это и есть «жадность с возвратом»:
    длинный `iin` предпочитается короткому `in`, но разбор не сдаётся.
    """
    word = (word or "").lower()
    # сортировка полностью детерминирована (длина, затем алфавит): иначе
    # порядок равных по длине слогов зависел бы от хеш-порядка множества
    units = sorted((u for u in units if u), key=lambda u: (-len(u), u))
    if not word:
        return []
    if not units:
        return None

    memo = {}

    def rec(pos):
        if pos == len(word):
            return []
        if pos in memo:
            return memo[pos]
        for u in units:
            if word.startswith(u, pos):
                rest = rec(pos + len(u))
                if rest is not None:
                    memo[pos] = [u] + rest
                    return memo[pos]
        memo[pos] = None
        return None

    return rec(0)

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
    pages = collections.defaultdict(list)
    for r in corpus.manuscript_records():
        if r["line_type"] != "paragraph":
            continue
        pages[r["page_id"]].extend(r["tokens"])
    return pages

def load_latin(path=None):
    path = path or corpus.path(corpus.PLINY)
    with open(path, encoding="utf-8", errors="ignore") as f:
        txt = f.read().lower()
    txt = txt.replace("æ", "e").replace("œ", "oe").replace("j", "i").replace("u", "v")
    ws = [w for w in re.split(NOT_LOWER_PLUS, txt) if w]
    return {"latin": ws}

def fit(words):
    syl = collections.Counter()
    per = []
    for w in words:
        s = syllabify(w)
        syl.update(s); per.append(s)
    return syl, per

def report(name, words, holed=None):
    syl, _per = fit(words)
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
             "" if oov is None else f"  новых слогов {oov:4.1f}%"))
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
        L = _m_layout
        gen = [x for p in L.gen_wrap(1) for l in p for x in l.split()]
        report("наш генератор", gen)
    except (ImportError, AttributeError, ValueError) as e:
        print("генератор не прогнан:", e)
    # слоговые пары и легальность
    pairs = collections.Counter()
    starts = collections.Counter()
    for w in allw:
        s = syllabify(w)
        if len(s) >= 2:
            for a, b in itertools.pairwise(s): pairs[(a, b)] += 1
            starts[s[0]] += 1
    print("слоговых пар (тип) %d, токенов пар %d; начальных слогов %d (топ-5: %s)"
          % (len(pairs), sum(pairs.values()), len(starts),
             ", ".join("%s %d" % (a, q) for a, q in starts.most_common(5))))
    print("топ слогов: {}".format(", ".join("%s(%d)" % (s, q) for s, q in m.most_common(15))))
    print("примеры разбора: {}".format("; ".join(
        "{} → {}".format(w, "-".join(syllabify(w)))
        for w in ["qokeedy", "daiin", "chedy", "okeol", "otar", "qokaiin", "shedy", "chol"])))
