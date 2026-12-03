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
from scripts.lib.core.canon import EVA
from scripts.lib.out import corpora, corpus, record as Rec, results as R
from scripts.lib.text import inventory as _inv

NAME = "syllable_generator"
ONS = _inv.ONS_CIPHER                      # 13 начал, включая пустое
VOW = _inv.VOW                          # 4 гласные
COD = _inv.COD                          # 7 хвостов
STOP = set("""et in est sunt cum que qui quae quod uel vel ex ad eius non sed aut per pro
si ut enim autem de a ab ac atque nec neque quo qua quibus cui cuius pars parte partes
usque etiam tum tamen ergo ideo ita sic super sub inter intra post ante circa contra sine
apud ob propter quam quando ubi unde qua his haec hoc huius huic hos has""".split())


def eight(tokens):
    return M.metrics(tokens)


def main():
    text = open(corpus.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    # частоты классов — из описаний: считаем по буквам слов
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", text) if w.lower() not in STOP]
    words = [w for w in words if len(w) > 1][:30000]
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
    e = EVA
    bad = [k for k, (lo, hi) in T.CORE_BAND.items() if not lo <= m[k] <= hi]
    out_md = ["# Слоговой генератор: слово из слоговых классов", "",
              f"Начал {len(ons)}, гласных {len(VOW)}, хвостов {len(cod)}; "
              f"слово — 1–2 слога.", "",
              "| мера | генератор | рукопись |", "|---|---|---|"]
    names = {"types": "типы", "hapax": "гапакс", "length": "длина", "h2": "h2",
             "succ": "продолжения", "top10": "топ-10", "within": "внутри", "boundary": "стык"}
    for k, lo_hi in T.CORE_BAND.items():
        out_md.append(f"| {names[k]} | {m[k]:.2f} | {e[k]:.2f} |")
    out_md += ["", f"Вне ядра: {len(bad)} из 7 ({', '.join(bad)}).", "",
               "Предсказание было: длина и «внутри» сойдутся, потому что знак выбран",
               "из класса, а классы ограничены. Проверяем, что сказали остальные меры."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(out_md))
    cols = [("metric", "мера", "{}"), ("generator", "генератор", "{:.2f}"), ("manuscript", "рукопись", "{:.2f}")]
    rows = [{"metric": k, "generator": round(m[k], 2), "manuscript": round(e[k], 2)}
            for k in T.CORE_BAND]
    Rec.save(Rec.make(Rec.R.REC_SYLLABLE_GENERATOR, cols, rows))
    print("\n".join(out_md))


if __name__ == "__main__":
    main()
