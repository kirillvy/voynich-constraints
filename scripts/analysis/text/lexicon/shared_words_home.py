"""Общие слова: какой раздел «домашний» для типа?

Для типа считаем частоты по разделам; домашний — где частота выше.
Отдельно слова ровно из двух разделов (пара и направление) и из 3–5.

Запуск: ./run -m scripts.analysis.text.lexicon.shared_words_home
"""
import collections
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "shared_words_home"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]


def main():
    freq = collections.Counter()
    tok = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) >= 2:
                freq[(w, sec)] += 1
                tok[sec] += 1
    home = collections.defaultdict(dict)
    for (w, sec), n in freq.items():
        home[w][sec] = n
    pair = collections.Counter()
    tri = collections.Counter()
    for w, d in home.items():
        k = len(d)
        h = max(d, key=d.get)
        if k == 2:
            a, b = sorted(d)
            other = b if h == a else a
            pair[(h, other)] += 1
        elif 3 <= k <= 5:
            tri[(k, h)] += 1
    md = ["# Домашний раздел общих слов", "",
          "## Ровно два раздела: куда слово «тянется»", "",
          "| домашний → второй | типов | на 10 тыс. токенов домашнего |",
          "|---|---|---|"]
    for (a, b), n in pair.most_common(16):
        rate = 10000 * n / tok[a]
        md.append(f"| {a} → {b} | {n} | {rate:.1f} |")
    md += ["", "## Слова из 3–5 разделов", "", "| разделов | домашний раздел | типов |", "|---|---|---|"]
    for (k, h), n in sorted(tri.items()):
        md.append(f"| {k} | {h} | {n} |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
