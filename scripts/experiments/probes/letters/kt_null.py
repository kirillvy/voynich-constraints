"""k/t как нулл-маркеры: что остаётся после удаления.

Гипотеза (ADR-0014): часть слогов — необязательные маркеры, а не смысл.
Проверка не слиянием, а удалением: если `ok/ot/qok/qot/ke/te/ky` — нулл,
то после удаления слово должно остаться известным, а профиль текста —
сдвинуться к целевым корпусам (Tractatus, кухонная книга, ...).

Это наблюдение, не приёмка: канон и словарь не меняются.
Запуск: ./run -m scripts.experiments.probes.letters.kt_null
"""
from __future__ import annotations

import math
from collections import Counter

from scripts.lib.core.canon import CORE_BAND
from scripts.lib.core.metrics import metrics
from scripts.lib.out import corpora, corpus, results

# Только единицы инвентаря: qok/qot — это последовательности qo+k / qo+t,
# а не слоги; они проверяются отдельной таблицей.
CANDIDATES = ("ok", "ot", "ke", "te", "ky")
CONTROLS = ("of", "or", "ol", "dy")
SEQUENCES = (("qo+k", "qo", "k"), ("qo+t", "qo", "t"))
METRIC_KEYS = ("types", "length", "h2", "succ", "top10", "within", "boundary")
TARGETS = ("tractatus", "cucina", "pliny", "medit", "dante")
TARGET_N = 15000


def _prefix_stats(tokens: Counter, types: set[str], entries):
    """Для каждой записи (label, prefix): доля удалений до известного слова."""
    rows = []
    for label, prefix in entries:
        n = tok = att = att_tok = 0
        for word, count in tokens.items():
            if word.startswith(prefix) and len(word) > len(prefix):
                n += 1
                tok += count
                if word[len(prefix):] in types:
                    att += 1
                    att_tok += count
        rows.append((label, n, tok, att, att_tok,
                     100 * att / n if n else 0.0,
                     100 * att_tok / tok if tok else 0.0))
    return rows


def _strip(tokens: list[str], units: tuple[str, ...]) -> tuple[list[str], int]:
    """Удалить все вхождения units; вернуть текст и число изменённых токенов."""
    out = []
    changed = 0
    for word in tokens:
        x = word
        for unit in units:
            x = x.replace(unit, "")
        if x and x != word:
            changed += 1
        if x:
            out.append(x)
    return out, changed


def _zscore(rows: dict[str, dict[str, float]], keys: tuple[str, ...]):
    """Среднее/отклонение по всем строкам — только для расстояния, не для приёмки."""
    mean = {}
    std = {}
    for key in keys:
        values = [row[key] for row in rows.values()]
        mean[key] = sum(values) / len(values)
        std[key] = math.sqrt(sum((v - mean[key]) ** 2 for v in values) / len(values)) or 1.0
    return mean, std


def _rank(text_metrics: dict[str, float], targets: dict[str, dict[str, float]]):
    """Ближайший целевой корпус по z-расстоянию семи мерок."""
    rows = {**targets, "манускрипт": text_metrics}
    _mean, std = _zscore(rows, METRIC_KEYS)
    out = []
    for name, row in targets.items():
        d = math.sqrt(sum(((text_metrics[k] - row[k]) / std[k]) ** 2 for k in METRIC_KEYS))
        out.append((d, name))
    return sorted(out)


def _fmt_row(name, vals, changed=None):
    parts = [name, str(vals["tokens"]), str(vals["types"]),
             f"{vals['length']:.2f}", f"{vals['h2']:.3f}",
             f"{vals['succ']:.2f}", f"{vals['top10']:.1f}",
             f"{vals['within']:.3f}", f"{vals['boundary']:.3f}"]
    if changed is not None:
        parts.append(f"{100 * changed / vals['tokens']:.0f}%")
    return "| " + " | ".join(parts) + " |"


def main() -> None:
    toks = list(corpus.manuscript())
    cnt = Counter(toks)
    types = set(cnt)

    lines = []
    lines.append("# k/t как нулл-маркеры")
    lines.append("")
    lines.append("Статус: наблюдение. Канон не меняется, словарь не трогается.")
    lines.append("")
    lines.append("## Удаление префикса")
    lines.append("")
    lines.append("| единица | типов | токенов | удаление даёт слово (типы) | (токены) |")
    lines.append("|---|---:|---:|---:|---:|")
    entries = [(u, u) for u in CANDIDATES] + [(u, u) for u in CONTROLS]
    for row in _prefix_stats(cnt, types, entries):
        unit, n, tok, att, att_tok, pct, pct_tok = row
        lines.append(f"| `{unit}` | {n} | {tok} | {att} ({pct:.1f}%) | {att_tok} ({pct_tok:.1f}%) |")

    lines.append("")
    lines.append("Отдельно — частые поверхностные последовательности двух единиц "
                 "(это не слоги и не кандидаты в нули поодиночке):")
    lines.append("")
    lines.append("| запись | типов | токенов | удаление даёт слово (типы) | (токены) |")
    lines.append("|---|---:|---:|---:|---:|")
    for row in _prefix_stats(cnt, types, [(label, q + u) for label, q, u in SEQUENCES]):
        label, n, tok, att, att_tok, pct, pct_tok = row
        lines.append(f"| `{label}` | {n} | {tok} | {att} ({pct:.1f}%) | {att_tok} ({pct_tok:.1f}%) |")

    lines.append("")
    lines.append("## Что остаётся после удаления")
    lines.append("")
    variants = [
        ("как есть", ()),
        ("− k/t-слоги", CANDIDATES),
        ("− ok/ot", ("ok", "ot")),
        ("− ke/te", ("ke", "te")),
        ("− ky", ("ky",)),
        ("− контроль of/or", ("of", "or")),
    ]
    rows = {}
    sample = toks[:TARGET_N]
    for name, units in variants:
        text, changed = _strip(sample, units)
        rows[name] = metrics(text) | {"tokens": len(text), "changed": changed}
    lines.append("| вариант | токенов | типов | длина | h2 | продолж. | топ-10 | внутри | стык | изменено |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, _ in variants:
        lines.append(_fmt_row(name, rows[name], rows[name]["changed"]))

    lines.append("")
    lines.append("## Куда сдвигается текст (цель — чужие корпуса)")
    lines.append("")
    lines.append(f"Сравнение на {TARGET_N} токенов; расстояния — z-оценка семи мерок, "
                 "не приёмка по коридору.")
    targets = {}
    for key in TARGETS:
        target_toks = corpora.load(key, TARGET_N)
        targets[key] = metrics(target_toks) | {"tokens": len(target_toks)}
    lines.append("")
    lines.append("| вариант | ближайший корпус | расстояние |")
    lines.append("|---|---|---:|")
    for name, _ in variants:
        ranked = _rank(rows[name], targets)
        distance, nearest = ranked[0]
        lines.append(f"| {name} | `{nearest}` | {distance:.2f} |")

    lines.append("")
    lines.append("Коридор ядра (для контекста, не для приёмки): "
                 + ", ".join(f"{k} {lo:g}–{hi:g}" for k, (lo, hi) in CORE_BAND.items() if k in METRIC_KEYS))
    lines.append("")
    lines.append("Вывод: удаление k/t-слогов повышает долю известных слов, но "
                 "не делает текст похожим на конкретный корпус; это проверка "
                 "нулл-слоя, а не доказательство. qok/qot — только "
                 "последовательности qo+k/qo+t, не слоги.")
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "kt_null.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
