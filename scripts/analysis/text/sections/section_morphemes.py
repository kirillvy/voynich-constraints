"""Самые характерные префиксы, ядра и постфиксы по разделам.

Для каждой пары знаков внутри слова считаем, стоит ли она в начале (префикс),
в конце (постфикс) или в середине (ядро). Показываем 2-граммы с наибольшим
превышением над остальными разделами (lift) при не менее 10 вхождениях.

Запуск: ./run -m scripts.analysis.text.sections.section_morphemes
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "section_morphemes"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]


def split_words(raw):
    for part in re.split(r"[.,;:]+", raw or ""):
        s = "".join(c for c in part.lower() if "a" <= c <= "z")
        if s:
            yield s


def main():
    cnt = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    sec_tot = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in split_words(r.get("text_clean")):
            sec_tot[sec] += 1
            for i in range(len(s) - 2):
                pos = "pre" if i == 0 else ("suf" if i == len(s) - 3 else "core")
                g = s[i:i + (3 if pos != "core" else 2)]
                cnt[(sec, pos)][g] += 1
                tot[(pos, g)] += 1
    N = sum(sec_tot.values())
    md = ["# Характерные морфемы по разделам", "",
          ("2-граммы с наибольшим lift над остальными разделами "
          "(не менее 10 вхождений); в скобках — число вхождений."), "",
          "| раздел | префиксы | ядра | постфиксы |", "|---|---|---|---|"]
    for sec in ORDER:
        cells = []
        for pos in ("pre", "core", "suf"):
            best = []
            for g, v in cnt[(sec, pos)].items():
                if v < 10:
                    continue
                rest = tot[(pos, g)] - v
                nrest = N - sec_tot[sec]
                lift = (v / sec_tot[sec]) / (rest / nrest) if rest else 0
                best.append((lift, g, v))
            best.sort(reverse=True)
            cells.append(" · ".join(f"{g} ({v}, ×{l:.1f})" for l, g, v in best[:3]))
        md.append(f"| {sec} | {cells[0]} | {cells[1]} | {cells[2]} |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
