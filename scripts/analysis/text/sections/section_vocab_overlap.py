"""Как делятся общие слова между разделами?

Для каждого типа считаем набор разделов, где он встречается (носитель).
Смотрим: сколько типов с каждым носителем, матрицу парных пересечений
(Jaccard), распределение размера носителя; кластеризуем разделы по
пересечению словарей.

Запуск: ./run -m scripts.analysis.text.sections.section_vocab_overlap
"""
import collections
import itertools
import json

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "section_vocab_overlap"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]


def main():
    vocab = collections.defaultdict(set)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) >= 2:
                vocab[sec].add(w)
    secs = [s for s in ORDER if s in vocab]
    carrier = collections.Counter()
    for w in set().union(*vocab.values()):
        sig = tuple(sorted(s for s in secs if w in vocab[s]))
        carrier[sig] += 1
    md = ["# Пересечение словарей разделов", "",
          "| раздел | типов |", "|---|---|"]
    for s in secs:
        md.append(f"| {s} | {len(vocab[s])} |")
    md += ["", "## Сколько разделов делят тип", "", "| носителей | типов |", "|---|---|"]
    by_size = collections.Counter()
    for sig, n in carrier.items():
        by_size[len(sig)] += n
    for k in sorted(by_size):
        md.append(f"| {k} | {by_size[k]} |")
    md += ["", "## Парные пересечения (Jaccard)", "",
           "| | " + " | ".join(secs) + " |",
           "|---|" + "---|" * len(secs)]
    for a in secs:
        row = []
        for b in secs:
            j = len(vocab[a] & vocab[b]) / len(vocab[a] | vocab[b])
            row.append(f"{j:.3f}")
        md.append(f"| {a} | " + " | ".join(row) + " |")
    pair = []
    for a, b in itertools.combinations(secs, 2):
        pair.append((len(vocab[a] & vocab[b]), a, b))
    pair.sort(reverse=True)
    md += ["", "## Общие типы по парам, топ", "", "| типов | пара |", "|---|---|"]
    for n, a, b in pair[:10]:
        md.append(f"| {n} | {a} — {b} |")
    md += ["", "## Самые частые носители", "", "| носители | типов |", "|---|---|"]
    for sig, n in carrier.most_common(10):
        md.append(f"| {', '.join(sig)} | {n} |")
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
