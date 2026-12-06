"""Ротатор на односимвольных кодах: слоги + таблица переходов через стык.

Чего не хватало слоговому генератору — стыка (0,00 против 0,140). Здесь
добавлена таблица «последний хвост → первое начало», оценённая по стыкам
слов оптимизированного Tractatus (описания без лечебного хвоста и служебных
слов). Слово строится из слогов, но первое начало каждого следующего слова
выбирается по состоянию предыдущего — это и есть наложение ротатора.

Предсказание до опыта: стык вырастет до ~0,10–0,15, длина останется ~4,5.
Подбор: доля переходов против маргинала и сглаживание частот (grid search
по трём осям, ориентир — семь мер травника рукописи).

Запуск: ./run -m scripts.experiments.cribs.herbal.herbal_rotator
"""
import collections
import itertools
import json
import random
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import record as Rec
from scripts.lib.out import results as R
from scripts.lib.text import inventory as _inv

NAME = "herbal_rotator"
STOP = {"et", "in", "est", "sunt", "cum", "que", "qui", "quae", "quod", "uel", "vel", "ex", "ad", "eius", "non", "sed", "aut", "per", "pro", "si", "ut", "enim", "autem", "de", "a", "ab", "ac", "atque", "nec", "neque", "quo", "qua", "quibus", "cui", "cuius", "pars", "parte", "partes", "usque", "etiam", "tum", "tamen", "ergo", "ideo", "ita", "sic", "super", "sub", "inter", "intra", "post", "ante", "circa", "contra", "sine", "apud", "ob", "propter", "quam", "quando", "ubi", "unde", "his", "haec", "hoc", "huius", "huic", "hos", "has"}
KEY = re.compile(r"\b(puluis|puluer|pulver|potio|potus|bibenda|sucus|emplastr|"
                 r"unguent|decoct|dosis|cataplasm|oximel|syrup)\w*", re.IGNORECASE)
ONSET = _inv.ONS_CIPHER
VOWEL = _inv.VOW
CODA = [""] + _inv.COD
GLYPH = {i: ch for i, ch in enumerate("abcdefghijklmnopqrstuvxyz")}
G = len(ONSET) + len(VOWEL)


def onset(w):
    m = re.match(r"[^aeioy]*", w)
    o = m.group(0)[:2]
    return o if o in ONSET else (o[:1] if o[:1] in ONSET else "")


def coda(w):
    m = re.search(r"[^aeioy]*$", w)
    c = m.group(0)[:1]
    return c if c in CODA else ""


def source(words):
    table = collections.defaultdict(collections.Counter)
    for a, b in itertools.pairwise(words):
        table[coda(a)][onset(b)] += 1
    return table


def build(words, p_table, alpha, p_vc, seed=5, n=11614):
    table = source(words)
    onc = collections.Counter(onset(w) for w in words)
    coc = collections.Counter(coda(w) for w in words)
    vov = collections.Counter(v for w in words for v in re.findall(r"[aeioy]", w) if v in VOWEL)
    vc = collections.defaultdict(collections.Counter)
    for w in words:
        v = next((x for x in re.findall(r"[aeioy]", w) if x in VOWEL), None)
        if v:
            vc[v][coda(w)] += 1

    def draw_nonempty(counter, power):
        pool = [(k, v ** power) for k, v in counter.items() if k]
        return rng.choices([k for k, _ in pool], weights=[v for _, v in pool])[0] if pool else ""

    def draw(counter, power):
        pool = [(k, v ** power) for k, v in counter.items()]
        return rng.choices([k for k, _ in pool], weights=[v for _, v in pool])[0]

    rng = random.Random(seed)
    out, state = [], ""
    while len(out) < n:
        glyphs, last_v = [], state
        for _ in range(2 if rng.random() < 0.6 else 1):
            if rng.random() < p_table and table.get(last_v):
                row = table[last_v]
                o = rng.choices(list(row), weights=list(row.values()))[0]
            else:
                o = draw(onc, alpha)
            v = draw(vov, alpha)
            c = (draw_nonempty(vc[v], alpha) if rng.random() < p_vc
                 else draw_nonempty(coc, alpha))
            glyphs += [GLYPH[ONSET.index(o)], GLYPH[len(ONSET) + VOWEL.index(v)], GLYPH[G + CODA.index(c)]]
            last_v = c
        out.append("".join(glyphs))
        state = last_v
    return out


def load_words():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    raw = []
    for part in re.split(r"\bDE\s+[A-Z]{3,}", text)[1:]:
        wsz = [w.lower() for w in re.findall(r"[A-Za-z]+", part)]
        if len(wsz) < 50:
            continue
        m = KEY.search(part)
        raw += wsz[:len(re.findall(r"[A-Za-z]+", part[:m.start()]))] if m else wsz
    return [w for w in raw if w not in STOP and len(w) > 1]


def main():
    words = load_words()

    hv = __import__("importlib").import_module("scripts.analysis.text.labels.herbal_volume")
    mtoks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph":
            mtoks += hv.clean(r.get("text_clean") or "")
    man = M.metrics(mtoks)

    best = None
    for pt in (0.7, 1.0):
        for al in (0.0, 0.3, 0.5):
            for pv in (0.3, 0.5):
                toks = build(words, pt, al, pv)
                m = M.metrics(toks)
                score = sum(abs(m[k] - man[k]) / (man[k] or 1) for k in T.CORE_BAND)
                if best is None or score < best[0]:
                    best = (score, pt, al, pv, m, toks)
    score, pt, al, pv, m, toks = best
    base = M.metrics(build(words, 1.0, 1.0, 0.9))

    names = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
             "succ": "продолжения", "top10": "топ-10", "within": "внутри", "boundary": "стык"}
    out_md = ["# Ротатор на односимвольных кодах: слоги + таблица стыка", "",
              (f"Таблица оценена по {len(words)} словам оптимизированного Tractatus. "
              f"Подобрано: доля переходов {pt}, сглаживание {al}, голос хвоста {pv}."), "",
              "| мера | ротатор | рукопись, травник |", "|---|---|---|"]
    for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        out_md.append(f"| {names[k]} | {m[k]:.2f} | {man[k]:.2f} |")
    bad = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= m[k] <= hi]
    bad_base = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= base[k] <= hi]
    out_md += ["", "Без подбора (частоты источника как есть, p_table=1,0, голос хвоста 0,9):",
               "| мера | без подбора | рукопись |", "|---|---|---|"]
    for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        out_md.append(f"| {names[k]} | {base[k]:.2f} | {man[k]:.2f} |")
    out_md += ["", f"Вне коридора канона: подобрано — {len(bad)} из 7, без подбора — {len(bad_base)} из 7."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out_md))
    cols = [("metric", "мера", "{}"), ("rotator", "ротатор", "{:.2f}"),
            ("manuscript", "рукопись", "{:.2f}")]
    rows = [{"metric": k, "rotator": round(m[k], 2), "manuscript": round(man[k], 2)}
            for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")]
    Rec.save(Rec.make(R.REC_HERBAL_ROTATOR, cols, rows,
                      params={"input": "tractatus descriptions", "state": "last coda",
                              "p_table": pt, "alpha": al, "p_vc": pv}))
    print("\n".join(out_md))


if __name__ == "__main__":
    main()
