"""Проекция набора из не-гапаксов на весь текст (ADR-0023, продолжение).

Набор учится на чередовании не-гапаксов (как в paradigm_hapax), затем
накладывается на все 7 045 типов: сначала length-first, при провале — ДП
по 1/очки. Гапаксы дополнительно не отсекаются: 1–2% самых «диких»
(не делятся или делятся на ≥5 единиц) разрешено списать как дефекты.

Запуск:
    ./run -m scripts.experiments.syllables.projection --write
"""
from __future__ import annotations

import collections
import sys

from scripts.experiments.syllables import paradigm as P
from scripts.experiments.syllables.paradigm_hapax import (
    longest_first,
    slot_table,
    unit_type_counts,
)
from scripts.lib.out import corpus
from scripts.lib.out import results as R

WILD_UNITS = 5

# Слоги, засвидетельствованные в ручном инвентаре (readings()), но не выученные
# чередованием: все они кончаются на n/m. Не «доработка на глаз» — перенос строк
# из ручной разметки, поэтому вариант помечается как «attested».
ATTESTED = frozenset({"in", "ir", "im", "am", "an", "iin", "m"})


def learn_units(types, attested=False):
    """Набор из чередования не-гапаксов (частота ≥2); attested — +ATTESTED."""
    common = [t for t in types if types[t] >= 2] if isinstance(types, dict) else types
    table = slot_table(common)
    scores = P.scores(table, unit_type_counts(common))
    order = P.ranked(scores)
    units = {u: scores[u] for u in P.smallest_prefix(common, order)}
    if attested:
        units.update({u: 1.0 for u in ATTESTED})
    return units


def decompose(word, units):
    """length-first, при провале — ДП; None, если не делится вовсе."""
    parts = longest_first(word, units)
    if parts is None:
        parts = P.segment(word, units)
    return parts


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    freq = collections.Counter(corpus.manuscript())
    attested = "--attested" in args
    units = learn_units(freq, attested=attested)

    total_tokens = sum(freq.values())
    segments, failed = {}, []
    for t in sorted(freq):
        parts = decompose(t, units)
        if parts is None:
            failed.append((t, freq[t]))
        else:
            segments[t] = parts

    cov_tokens = sum(freq[t] for t in segments)
    wild = [(t, freq[t], len(p)) for t, p in segments.items() if len(p) >= WILD_UNITS]
    wild_tokens = sum(f for _, f, _ in wild)
    unit_counts = collections.Counter()
    for t, parts in segments.items():
        for u in parts:
            unit_counts[u] += freq[t]
    all_parts = sum(len(p) * freq[t] for t, p in segments.items())
    print(f"единиц: {len(units)}")
    print(f"токенов разобрано: {cov_tokens}/{total_tokens} = {cov_tokens / total_tokens:.3f}")
    print(f"не разобрано: {len(failed)} типов, {sum(f for _, f in failed)} токенов "
          f"({sum(f for _, f in failed) / total_tokens:.3%})")
    print(f"«диких» (≥{WILD_UNITS} единиц): {len(wild)} типов, {wild_tokens} токенов "
          f"({wild_tokens / total_tokens:.3%})")
    causes = collections.Counter()
    for t, f in failed:
        if "iii" in t:
            causes["повтор iii"] += f
        elif "m" in t:
            causes["буква m"] += f
        elif "g" in t:
            causes["буква g"] += f
        else:
            causes["прочее (n, iir…)"] += f
    print(f"единиц на слово: {all_parts / max(1, cov_tokens):.2f}")
    print("неразобранные по причинам:",
          ", ".join(f"{k} {v} ({v / total_tokens:.2%})" for k, v in causes.most_common()))
    print("топ единиц: " + ", ".join(f"{u}×{c}" for u, c in unit_counts.most_common(15)))
    print("неразобранные (топ):", [(t, f) for t, f in
                                    sorted(failed, key=lambda x: -x[1])[:8]])

    if "--write" not in args:
        return
    md = [
        "# Проекция силлабария из не-гапаксов на весь текст (ADR-0023)",
        "",
        "Статус: опыт. Набор учится только на чередовании слов частоты ≥2;",
        "гапаксы делятся тем же набором (length-first, при провале — ДП).",
        "1–2% самых «диких» слов разрешено списать как дефекты.",
        "",
        "| величина | значение |",
        "|---|---|",
        f"| единиц | {len(units)} |",
        f"| добавлено вручную (attested) | {len(ATTESTED) if attested else 0} |",
        f"| токенов разобрано | {cov_tokens}/{total_tokens} ({cov_tokens / total_tokens:.1%}) |",
        (f"| не разобрано | {len(failed)} типов, {sum(f for _, f in failed)} токенов "
         f"({sum(f for _, f in failed) / total_tokens:.2%}) |"),
        (f"| «диких» (≥{WILD_UNITS} единиц) | {len(wild)} типов, {wild_tokens} токенов "
         f"({wild_tokens / total_tokens:.2%}) |"),
        f"| единиц на слово | {all_parts / max(1, cov_tokens):.2f} |",
        "",
        "Неразобранные по причинам:",
        "",
        "| причина | токенов | доля |",
        "|---|---|---|",
        *[f"| {k} | {v} | {v / total_tokens:.2%} |" for k, v in causes.most_common()],
        "",
        "| единица | токенов |",
        "|---|---|",
        *[f"| `{u}` | {c} |" for u, c in unit_counts.most_common(30)],
        "",
        "Неразобранные типы (топ-20):",
        "",
        "| тип | токенов |",
        "|---|---|",
        *[f"| `{t}` | {f} |" for t, f in sorted(failed, key=lambda x: -x[1])[:20]],
    ]
    name = "syllable_projection_attested.md" if attested else "syllable_projection.md"
    R.write(R.MECHANISMS, f"generators/syllables/{name}", "\n".join(md))
    rows = ["type\tdecomposition\ttokens\tn_units"]
    for t, parts in sorted(segments.items()):
        rows.append(f"{t}\t{'·'.join(parts)}\t{freq[t]}\t{len(parts)}")
    for t, f in sorted(failed):
        rows.append(f"{t}\t—\t{f}\t0")
    tsv = "syllable_projection_attested.tsv" if attested else "syllable_projection.tsv"
    path = R.path(R.MECHANISMS, f"generators/syllables/{tsv}")
    from pathlib import Path
    Path(path).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"записано results/mechanisms/generators/{name} и {tsv}")


if __name__ == "__main__":
    main()
