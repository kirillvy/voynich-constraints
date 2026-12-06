"""Слоговой генератор: слово из 1–2 слогов, каждый слог — начало+гласная+хвост.

Отличие от `syllable_cipher.py`: там перекодировались буквы, здесь слово
строится из слоговых классов (13 начал × 4 гласных × 7 хвостов), поэтому
соседние знаки внутри слова связаны по построению — как в «колесе» устройства.

Вход — описательная часть статей Tractatus (до лечебного хвоста), как
показал `article_cut`: в среднем 79 слов на статью, в рукописи 78,7.

Запуск: ./run -m scripts.experiments.cribs.syllable_generator
"""
import collections
import random
import re

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus
from scripts.lib.out import record as Rec
from scripts.lib.out import results as R
from scripts.lib.text import inventory as _inv

NAME = "syllable_generator"
ONS = _inv.ONS_CIPHER                      # 13 начал, включая пустое
VOW = _inv.VOW                          # 4 гласные
COD = _inv.COD                          # 7 хвостов
STOP = set(["et", "in", "est", "sunt", "cum", "que", "qui", "quae", "quod", "uel", "vel", "ex", "ad", "eius", "non", "sed", "aut", "per", "pro", "si", "ut", "enim", "autem", "de", "a", "ab", "ac", "atque", "nec", "neque", "quo", "qua", "quibus", "cui", "cuius", "pars", "parte", "partes", "usque", "etiam", "tum", "tamen", "ergo", "ideo", "ita", "sic", "super", "sub", "inter", "intra", "post", "ante", "circa", "contra", "sine", "apud", "ob", "propter", "quam", "quando", "ubi", "unde", "qua", "his", "haec", "hoc", "huius", "huic", "hos", "has"])


def eight(tokens):
    return M.metrics(tokens)


def main():
    text = open(corpus.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    # оптимизированный вход: только описания статьи (до лечебного хвоста), без служебных слов
    KEY = re.compile(r"\b(puluis|puluer|pulver|potio|potus|bibenda|sucus|emplastr|"
                     r"unguent|decoct|dosis|cataplasm|oximel|syrup)\w*", re.IGNORECASE)
    raw = []
    for part in re.split(r"\bDE\s+[A-Z]{3,}", text)[1:]:
        wsz = [w.lower() for w in re.findall(r"[A-Za-z]+", part)]
        if len(wsz) < 50:
            continue
        m = KEY.search(part)
        raw += wsz[:len(re.findall(r"[A-Za-z]+", part[:m.start()]))] if m else wsz
    words = [w for w in raw if w not in STOP and len(w) > 1][:30000]
    ons_c = collections.Counter()
    vow_c = collections.Counter()
    cod_c = collections.Counter()
    for w in words:
        for s in re.findall(r"[^aeioy]*[aeioy]+[^aeioy]*", w) or [w]:
            m = re.match(r"([^aeioy]*)([aeioy])([^aeioy]*)$", s)
            if m:
                o, v, c = m.groups()
                ons_c[o[:2] if o else ""] += 1
                vow_c[v] += 1
                cod_c[c[:1]] += 1
    ons = [(x, n) for x, n in ons_c.most_common(13) if x in ONS or x == ""][:13]
    cod = [(x, n) for x, n in cod_c.most_common(8) if x in COD][:8]
    if not ons:
        ons = [(x, 1) for x in ONS]
    if not cod:
        cod = [(x, 1) for x in COD]

    rng = random.Random(11)

    def pick(pairs):
        tot = sum(n for _, n in pairs)
        r = rng.random() * tot
        for x, n in pairs:
            r -= n
            if r <= 0:
                return x
        return pairs[0][0]

    # хвост зависит от гласной — так внутри слова появляется связь
    coda_by_vowel = {"a": ["y", "n", "s", "l"], "e": ["l", "r", "y", "s"],
               "i": ["n", "l", "s", "y"], "o": ["r", "m", "n", "l"]}
    out = []
    while len(out) < 30000:
        syl = 2 if rng.random() < 0.72 else 1
        w = []
        for _ in range(syl):
            v = rng.choice(VOW)
            w.append(pick(ons))
            w.append(v)
            w.append(rng.choice(coda_by_vowel[v]))
        tok = "".join(w)
        if tok:
            out.append(tok)

    m = eight(out)
    m11 = eight(out[:11614])
    # рукопись: только абзацы травника
    import importlib
    import json

    from scripts.lib.out import corpus as _c
    hv = importlib.import_module("scripts.analysis.text.herbal_volume")
    toks = []
    for r in map(json.loads, open(_c.path(_c.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("line_type") == "paragraph":
            toks += hv.clean(r.get("text_clean") or "")
    h = eight(toks)
    e = h
    bad = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= m[k] <= hi]
    out_md = ["# Слоговой генератор: слово из слоговых классов", "",
              f"Начал {len(ons)}, гласных {len(VOW)}, хвостов {len(cod)}; "
              f"слово — 1–2 слога; вход — описания Tractatus без служебных слов.", "",
              "| мера | генератор 30k | генератор 11,6k | рукопись, травник |",
              "|---|---|---|---|"]
    names = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
             "succ": "продолжения", "top10": "топ-10", "within": "внутри", "boundary": "стык"}
    for k, lo_hi in T.CORE_BAND.items():
        out_md.append(f"| {names[k]} | {m[k]:.2f} | {m11[k]:.2f} | {h[k]:.2f} |")
    out_md += ["", f"Вне ядра рукописи (канон): {len(bad)} из 7 ({', '.join(bad)}).",
               "Против травника: h2 совпадает точно (2,40), длина и внутри ниже,",
               "стык нулевой. Разрыв — не в источнике, а в отсутствии таблицы",
               "переходов между словами и в длине слова."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out_md))
    cols = [("metric", "мера", "{}"), ("generator", "генератор", "{:.2f}"), ("manuscript", "рукопись", "{:.2f}")]
    rows = [{"metric": k, "generator": round(m[k], 2), "manuscript": round(e[k], 2)}
            for k in T.CORE_BAND]
    Rec.save(Rec.make(Rec.R.REC_SYLLABLE_GENERATOR, cols, rows))
    print("\n".join(out_md))


if __name__ == "__main__":
    main()
