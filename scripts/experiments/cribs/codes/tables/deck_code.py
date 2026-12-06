"""Механизм «колода»: знаки берутся из перетасованной на слово колоды.

31 знак (14 пар + 17 одиночных). Для слова w колода пересобирается
детерминированно (сортировка карт по h(w, карта) + номер слова), затем
каждый слог берёт верхнюю карту. Внутри слова карты не повторяются.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.deck_code
"""
import hashlib

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "deck_code"
A = ["ch", "dy", "ol", "qo", "sh", "ee", "ar", "al", "or", "in", "am", "ir", "om", "im"]
S = list("yktdeaoihcslrpfgb")
CARDS = A + S


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def main():
    words = [norm(w) for w in open(C.path(C.TRACTATUS)).read().split()]
    words = [w for w in words if w][:10813]
    out = []
    for i, w in enumerate(words):
        deck = sorted(CARDS, key=lambda c: h(w, c, i))
        res = []
        for s in SY.syllabify(w):
            res.append(deck.pop(0))
        out.append("".join(res))
    m = M.metrics(out)
    # второй механизм: две таблицы по чётности слога
    A1 = A[:7]
    A2 = A[7:]
    out2 = []
    for i, w in enumerate(words):
        res = []
        for k, s in enumerate(SY.syllabify(w)):
            r = h(w, s) + i
            a = A1 if k % 2 == 0 else A2
            if (r // 5) % 1000 < 200:
                res.append(S[r % len(S)])
            else:
                res.append(a[r % len(a)])
        if (h(w, "p") // 3) % 1000 < 400:
            res.append(A1[(h(w, "t") + i) % len(A1)])
        out2.append("".join(res))
    m2 = M.metrics(out2)
    md = ["# Механизм «колода»", "",
          "Для каждого слова колода из 31 карты перетасовывается детерминированно,",
          "и слоги берут по карте сверху; внутри слова карты не повторяются.", "",
          "| | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|",
          (f"| колода | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | {m['h2']:.2f} | "
          f"{m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |"),
          (f"| две таблицы по чётности | {m2['types']} | {m2['hapax']:.1f} | {m2['length']:.2f} | "
          f"{m2['h2']:.2f} | {m2['succ']:.2f} | {m2['top10']:.1f} | {m2['within']:.2f} |"),
          "| травник | 3 324 | 68,7 | 4,77 | 2,40 | 7,98 | 35,66 | 1,60 |", "",
          "Колода даёт другую геометрию: короткие слова не повторяют карту, поэтому",
          "внутрисловная связь ниже, а словарь шире. Смотрим числа."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
