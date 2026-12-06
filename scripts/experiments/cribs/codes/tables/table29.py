"""Таблица 29 знаков (14 пар + 15 одиночных) с семенем-счётчиком.

Одиночные: y k t d e a o i h c s l r p f. Знак слога — A[r mod 14] или
S[r mod 15] (редкий слой q), r = h(w,s) + i; после слова — позиционный
слой. Цель — трактат, 10 813 слов.

Запуск: ./run -m scripts.experiments.cribs.codes.tables.table29
"""
import hashlib

from scripts.experiments.cribs.codes.schemes.mixed_code2 import norm
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

NAME = "table29"
A = ["ch", "dy", "ol", "qo", "sh", "ee", "ar", "al", "or", "in", "am", "ir", "om", "im"]
S = list("yktdeaoihcslrpf")


def h(*xs):
    return int(hashlib.md5("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


def main():
    lines = [l for l in open(C.path(C.TRACTATUS)) if len(l.strip()) > 150]
    words = [norm(w) for w in " ".join(lines).split()]
    words = [w for w in words if w][:10813]
    md = ["# Таблица 29 знаков", "",
          "14 пар + 15 одиночных (`y k t d e a o i h c s l r p f`), счётчик",
          "вместо монеты, позиционный слой 40%. Трактат: 10 813 слов.", "",
          "| q | типы | гапакс | длина | h2 | продолж. | топ-10 | внутри |",
          "|---|---|---|---|---|---|---|---|"]
    for q in (0.0, 0.05, 0.1):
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
        if q == 0.05:
            m05 = m
        md.append(f"| {q} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | "
                  f"{m['h2']:.2f} | {m['succ']:.2f} | {m['top10']:.1f} | {m['within']:.2f} |")
    target = {"types": 3324, "hapax": 68.7, "length": 4.77, "h2": 2.40,
              "succ": 7.98, "top10": 35.66, "within": 1.60}
    keys = ("types", "hapax", "length", "h2", "succ", "top10", "within")
    ok = {k for k in keys if abs(m05[k] - target[k]) / target[k] <= 0.05}
    md += ["", "Травник рукописи: 3 324 / 68,7 / 4,77 / 2,40 / 7,98 / 35,66 / 1,60.",
           "", (f"При q=0,05 в пределах 5% от травника {len(ok)} мер из 7 "
           f"({', '.join(sorted(ok))}). Алфавит 29 знаков — это 6×5 или 5×6."),
           "Шифр при этом остаётся необратимым без ключа: знак не содержит слога."]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
