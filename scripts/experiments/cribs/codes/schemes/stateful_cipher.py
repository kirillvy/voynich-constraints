"""Шифр с памятью на границе слова: даёт ли он стык рукописи.

Идея: буква латинского слова кодируется буквой EVA, но выбор для ПЕРВОЙ
буквы сдвигается на k, где k — индекс последней буквы предыдущего слова.
Так шифр сам создаёт связь «конец слова → начало следующего».

Проверяем на Tractatus: восемь чисел против рукописи. Если стык
поднимается к 0,15–0,17 без подгонки под рукопись — это свойство шифра.

Запуск: ./run -m scripts.experiments.cribs.codes.schemes.stateful_cipher
"""

from scripts.lib.core import metrics as M
from scripts.lib.core.canon import EVA
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

AL = "abcdefghilmnopqrstuvx"
ORDER = "".join(sorted(set(AL)))
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = ("типы", "гапакс %", "длина", "h2", "продолж.", "топ-10 %", "внутри", "стык")
NAME = "stateful_cipher"


def encode(words, m=4):
    out, prev = [], 0
    for w in words:
        res = []
        for i, ch in enumerate(w):
            if ch not in ORDER:
                continue
            k = prev % m if not res else 0
            res.append(ORDER[(ORDER.index(ch) + k) % len(ORDER)])
        out.append("".join(res))
        prev = ORDER.index(res[-1])
    return out


def main():
    words = [w for w in open(C.path(C.TRACTATUS)).read().lower().split() if w.isalpha()]
    rows = []
    for m in (1, 2, 3, 4, 5, 7):
        enc = encode(words[:30000], m)[:30000]
        mtr = M.metrics(enc)
        rows.append((f"память m={m}", mtr))
    ref = M.metrics([w for w in open(C.path(C.TRACTATUS)).read().lower().split() if w.isalpha()][:30000])
    rows.append(("латынь до шифра", ref))
    rst = EVA
    md = ["# Шифр с памятью на стыке", "",
          "Первая буква слова сдвигается на k = (индекс последней буквы",
          "предыдущего слова) mod m. Ничего не подгонялось под рукопись.",
          "",
          "| текст | " + " | ".join(TITLES) + " |",
          "|---|" + "---|" * len(TITLES)]
    for name, mtr in rows:
        cells = [f"{mtr[k]:.2f}" if isinstance(mtr[k], float) else str(mtr[k]) for k in KEYS]
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    md += ["", "| рукопись | " + " | ".join(
        f"{rst[k]:.2f}" if isinstance(rst[k], float) else str(rst[k]) for k in KEYS) + " |"]
    R.write(R.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
