"""Единицы по чередованию только из не-гапаксов, гапаксы — length-first (ADR-0023).

Идея: гапаксы (68% типов, 13,7% токенов) почти не участвуют в чередовании —
у них нет второго вхождения, значит и слоты с ними шумят. Сначала берём
чередование только на словах с частотой ≥2, потом накладываем набор на
гапаксы жадно, от длинной единицы к короткой (length-first), без ДП.

Запуск:
    ./run -m scripts.experiments.syllables.paradigm_hapax
"""
from __future__ import annotations

import collections
import re
import sys

from scripts.experiments.syllables import paradigm as P
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.mechanisms.generators.syllables import Word, readings

MIN_TYPES = 3


def slot_table(types):
    return P.slot_table(types)


def unit_type_counts(types):
    counts = collections.Counter()
    for t in types:
        for u in {t[i:j] for i in range(len(t))
                  for j in range(i + 1, min(len(t), P.MAXLEN) + 1)}:
            counts[u] += 1
    return counts


def longest_first(word, units):
    """Жадно, от длинной единицы к короткой; None, если споткнулись."""
    n = len(word)
    parts, i = [], 0
    while i < n:
        for ln in range(min(P.MAXLEN, n - i), 0, -1):
            u = word[i:i + ln]
            if u in units:
                parts.append(u)
                i += ln
                break
        else:
            return None
    return parts


def boundary_precision(units):
    """Доля наших границ, совпавших с ручными (recall сам по себе обманывает буквами)."""
    hit = cut = 0
    for t in readings():
        typ = Word(t.units).text
        manual, pos = set(), 0
        for u in t.units:
            pos += len(re.sub(r"\([kt]\)", "", u))
            manual.add(pos)
        manual.discard(len(typ))
        ours = P.segment(typ, units)
        if ours is None:
            continue
        pos, cuts = 0, set()
        for u in ours:
            pos += len(u)
            cuts.add(pos)
        cuts.discard(len(typ))
        hit += len(manual & cuts)
        cut += len(cuts)
    return hit / max(1, cut)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    toks = corpus.manuscript()
    freq = collections.Counter(toks)
    types = sorted(freq)
    common = [t for t in types if freq[t] >= 2]
    hapax = [t for t in types if freq[t] == 1]

    table = slot_table(common)
    scores_ = P.scores(table, unit_type_counts(common))
    order = P.ranked(scores_)
    units = {u: scores_[u] for u in P.smallest_prefix(common, order)}

    cov_common = sum(1 for t in common if P.segment(t, units))
    cov_hapax = sum(1 for t in hapax if longest_first(t, units))
    parts_hapax = [len(longest_first(t, units)) for t in hapax if longest_first(t, units)]
    letters = sum(1 for u in units if len(u) == 1)
    avg = sum(map(len, units)) / max(1, len(units))
    hit, total, rate = P.recall(units)
    ok, missing = P.expressible(units)

    hit, total, rate = P.recall(units)
    precision = boundary_precision(units)
    print(f"не-гапаксов: {len(common)}, гапаксов: {len(hapax)}")
    print(f"единиц: {len(units)} (букв {letters}), средняя длина {avg:.2f}")
    print(f"не-гапаксы разобраны: {cov_common}/{len(common)} ({cov_common / len(common):.1%})")
    print(f"гапаксы разобраны length-first: {cov_hapax}/{len(hapax)} "
          f"({cov_hapax / len(hapax):.1%}), в среднем единиц "
          f"{sum(parts_hapax) / max(1, len(parts_hapax)):.2f}")
    print(f"recall ручных границ: {hit}/{total} = {rate:.3f}; "
          f"делений из набора: {ok}/{len(readings())}")
    print(f"precision границ: {precision:.3f}")
    print("недостающие ручные слоги:", missing.most_common(8))
    print("топ единиц: " + ", ".join(f"{u}×{s}" for u, s in
                                     sorted(units.items(), key=lambda kv: -kv[1])[:12]))

    if "--write" not in args:
        return
    md = [
        "# Единицы из не-гапаксов, гапаксы — length-first (ADR-0023)",
        "",
        "Статус: опыт. Чередование учится только на словах частоты ≥2;",
        "гапаксы делятся жадно от длинной единицы к короткой.",
        "",
        "| величина | значение |",
        "|---|---|",
        f"| не-гапаксов | {len(common)} |",
        f"| гапаксов | {len(hapax)} |",
        f"| единиц | {len(units)} |",
        f"| средняя длина | {avg:.2f} |",
        f"| не-гапаксов разобрано | {cov_common}/{len(common)} ({cov_common / len(common):.1%}) |",
        f"| гапаксов разобрано | {cov_hapax}/{len(hapax)} ({cov_hapax / len(hapax):.1%}) |",
        f"| recall ручных границ | {hit}/{total} = {rate:.3f} |",
        f"| precision границ | {precision:.3f} |",
        f"| ручных делений из набора | {ok}/{len(readings())} |",
        "",
        "| единица | очки |",
        "|---|---|",
        *[f"| `{u}` | {s} |" for u, s in sorted(units.items(), key=lambda kv: -kv[1])[:20]],
    ]
    R.write(R.MECHANISMS, "generators/syllables/syllable_paradigm_hapax.md", "\n".join(md))
    print("записано results/mechanisms/generators/syllables/syllable_paradigm_hapax.md")


if __name__ == "__main__":
    main()
