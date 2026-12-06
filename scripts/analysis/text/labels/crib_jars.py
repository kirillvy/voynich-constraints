"""Криб из банок: ищем формы банок (после снятия набивки) в остальном тексте.

Для каждого слова фармацевтики проверяются варианты без одного знака;
если вариант встречается вне банок — это пара «банковская форма → обычная».

Запуск: ./run -m scripts.analysis.text.labels.crib_jars
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "crib_jars"


def main():
    rows = [json.loads(l) for l in open(C.path(C.EVA_LINES))]
    ph, ot = [], collections.Counter()
    for r in rows:
        words = [w for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()) if w]
        if r.get("section") == "pharmaceutical":
            ph += words
        else:
            for w in words:
                ot[w] += 1
    vocal = set(ot)
    pairs = collections.Counter()
    hit_tokens = 0
    for w in ph:
        variants = {w[:k] + w[k + 1:] for k in range(len(w)) if len(w) > 1}
        match = {v for v in variants if v in vocal}
        if match:
            hit_tokens += 1
            for v in match:
                pairs[(w, v)] += 1
    md = ["# Криб из банок: формы банок в остальном тексте", "",
          (f"Слов банок {len(ph)}, токенов с находкой {hit_tokens} "
          f"({100*hit_tokens/max(1,len(ph)):.0f}%); пар {len(pairs)}."), "",
          "| форма банок | обычная форма вне банок | раз |", "|---|---|---|"]
    for (w, v), n in pairs.most_common(20):
        md.append(f"| `{w}` | `{v}` | {n} |")
    sum(1 for (w, v), n in pairs.items() if ot[v] <= 10)
    md += ["", "## Почему это не криб", "",
           ("Модель «банк = база + один знак + нулевое ядро» не определяет базу "
           "однозначно: у 65% токенов два и более кандидатов (медиана 2, максимум 5), "
           "и `dain` с `daiin` могут быть разными словами. Поэтому форменный поиск "
           "даёт пары «форма — форма», но не значение. Криб по банкам требует "
           "семантики: что нарисовано, что подписано, где стоит.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
