"""Из чего сделаны уникальные слова травника.

Для каждого слова с частотой 1 ищем ближайшее слово с частотой ≥5
(расстояние Левенштейна) и отдельно проверяем, получается ли оно вставкой
null-ядра (1–2 знака) в частое слово.

Запуск: ./run -m scripts.analysis.text.lexicon.hapax_origin
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

CORES = ["a", "e", "i", "o", "ai", "aii", "ee", "t", "d", "p", "k", "s", "y"]


def lev(a, b, cap=4):
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def insertion_of(w, base):
    if len(w) <= len(base) or len(w) - len(base) > 2:
        return False
    for core in CORES:
        if len(core) != len(w) - len(base):
            continue
        pos = w.find(core)
        while pos >= 0:
            if w[:pos] + w[pos + len(core):] == base:
                return True
            pos = w.find(core, pos + 1)
    return False


def main():
    cnt = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            for w in re.split(r"[.\s,]+", r.get("text_clean") or ""):
                if len(w) >= 2:
                    cnt[w.lower()] += 1
    hapax = [w for w, c in cnt.items() if c == 1]
    freq = [w for w, c in cnt.items() if c >= 5]
    dist = collections.Counter()
    ins = 0
    for w in hapax:
        d = min((lev(w, f) for f in freq), default=9)
        dist[d] += 1
        if d <= 2 and any(insertion_of(w, f) for f in freq if abs(len(f) - len(w)) <= 2):
            ins += 1
    n = len(hapax)
    md = ["# Из чего сделаны уникальные слова травника", "",
          f"Гапаксов {n}; частых слов (≥5) {len(freq)}.", "",
          "| расстояние до ближайшего частого | слов | доля |", "|---|---|---|"]
    for d in sorted(dist):
        md.append(f"| {d} | {dist[d]} | {100*dist[d]/n:.1f}% |")
    md += ["", (f"Получаются вставкой 1–2 знаков в частое слово: **{ins}** "
               f"({100*ins/n:.1f}%)."), "",
           "Опровергло бы: если большинство гапаксов — точные варианты частых слов,",
           "это орфография; если расстояние ≥3 — это новые имена."]
    R.write(R.STRUCTURE, "hapax_origin.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
