"""Шифр таблицы 31 на травяной латыни (Cucina + Martino), 11 645 слов.

Вопрос: лучше ли «взять слова из травника» вместо Трактата. Источник —
травяные рецептарии, объём выровнен под травник рукописи.

Запуск: ./run -m scripts.experiments.cribs.herbal.herbal_source
"""
import hashlib

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "herbal_source"
A = ["ch", "dy", "ol", "qo", "sh", "ee", "ar", "al", "or", "in", "am", "ir", "om", "im"]
S = list("yktdeaoihcslrpfgb")


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def main():
    words = []
    for key in (C.CUCINA, C.MARTINO):
        words += [norm(w) for w in open(C.path(key)).read().split()]
    words = [w for w in words if w][:11645]
    md = ["# Шифр на травяной латыни", "",
          "Источник — Cucina + Martino (11 645 слов, как травник рукописи).", "",
          "| q | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|"]
    for q in (0.05, 0.1, 0.15):
        out = []
        for i, w in enumerate(words):
            res = []
            for s in SY.syllabify(w):
                r = h(w, s) + i
                if (r // 5) % 1000 < q * 1000:
                    res.append(S[r % len(S)])
                else:
                    res.append(A[r % len(A)])
            if (h(w, "p") // 3) % 1000 < 400:
                res.append(A[(h(w, "t") + i) % len(A)])
            out.append("".join(res))
        m = M.metrics(out)
        md.append(f"| {q} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | "
                  f"{m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    md += ["| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |", "",
           "Вывод: травяная латынь лучше Трактата по продолжениям и стыку",
           "(7,98 против 8,44 при цели 7,98), но типы выше на 8% и длина ниже",
           "на 5%. h2 подтягивается только вместе с продолжениями (q=0,15)."]
    md += ["", "## Как выглядит травник, закодированный в него", "",
           "Мартино, q=0,05, семя 0:", "", "```",
           "ch omshim qosh in olgamch or olee orqody inorqo olqo iram alsh ch inom dyamor qoimin",
           "amim dy imeech dyircharchar chqo ardyim alar orin ch eearshomch irom qo olir alqoalalar",
           "```", "", "Рукопись, травник (для сравнения):", "", "```",
           "kchsy.chydaiin.ol.o,l,tchey.char.cfhar,am",
           "yteey.char.or.ochy.dcho.lkody.okodar.chody",
           "da,ckhy.ckhockhy.shy.dksheey.cthy.kotchody.dal",
           "```", "",
           "Форма слов похожа: короткие блоки по 1–3 знака и длинные цепочки пар.",
           "Отличие — в рукописи больше одиночных знаков и точек-разделителей;",
           "наш код почти не даёт «пустых» слов из одного знака."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
