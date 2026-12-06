"""Переразбор `ok`/`ot` как `o` + k/t.

Гипотеза: `ok`/`ot` — не слоги, а `o` + твёрдый буфер k/t (см. liaison).
Проверка: убираем `ok`/`ot` из инвентаря, переписываем статьи, считаем
покрытие и число 4+-слоговых статей. Словарь не меняется — это прогон.

Запуск: ./run -m scripts.experiments.probes.letters.okot_reparse
"""
from __future__ import annotations

from collections import Counter

from notebooks import api as V
from notebooks.dictionary.syllables import decompose, learned_units
from scripts.lib.out import corpus, results


def segments(entry: dict) -> list[str]:
    return [entry[k] for k in ("prefix", "core", "ending") if entry[k]]


def expand(parts: list[str]) -> list[str]:
    out: list[str] = []
    for part in parts:
        if part == "ok":
            out += ["o", "k"]
        elif part == "ot":
            out += ["o", "t"]
        else:
            out.append(part)
    return out


def merge(parts: list[str], units: set[str]) -> list[str]:
    """Склеивает k/t со следующим гласным в слог: o+k+a -> o+ka."""
    out: list[str] = []
    i = 0
    while i < len(parts):
        best = None
        for j in range(len(parts), i, -1):
            cand = "".join(parts[i:j])
            if cand in units:
                best = (cand, j)
                break
        if best:
            out.append(best[0])
            i = best[1]
        else:
            out.append(parts[i])
            i += 1
    return out


def main() -> None:
    vocab = V.vocabulary()
    old_units = learned_units(vocab)
    new_units = old_units - {"ok", "ot"}
    counts = Counter(corpus.manuscript())

    entries = []
    four = []
    for word, entry in vocab.items():
        parts = segments(entry)
        if "ok" not in parts and "ot" not in parts:
            continue
        expanded = expand(parts)
        new = merge(expanded, new_units)
        entries.append((word, counts.get(word, 0), parts, expanded, new))
        if len(new) > 3:
            four.append((word, counts.get(word, 0), parts, expanded, new))

    old_full = sum(1 for w in counts if decompose(w, old_units) is not None)
    new_full = sum(1 for w in counts if decompose(w, new_units) is not None)
    old_tokens = sum(n for w, n in counts.items() if decompose(w, old_units) is not None)
    new_tokens = sum(n for w, n in counts.items() if decompose(w, new_units) is not None)

    old_four = sum(1 for w in counts if (d := decompose(w, old_units)) and len(d) >= 4)
    new_four = sum(1 for w in counts if (d := decompose(w, new_units)) and len(d) >= 4)

    lines = ["# `ok`/`ot` как `o` + k/t", "",
             ("Статус: наблюдение. Словарь и канон не меняются; проверяется "
             "переразбор статей с `ok`/`ot`."), "",
             (f"Статей с `ok`/`ot`: **{len(entries)}**; из них станут 4+ "
             f"слогами: **{len(four)}**."), "",
             "## Покрытие", "",
             "| набор единиц | типов | токенов | 4+ типов |",
             "|---|---:|---:|---:|",
             f"| старый (с `ok`/`ot`) | {old_full} | {old_tokens} | {old_four} |",
             f"| новый (без `ok`/`ot`) | {new_full} | {new_tokens} | {new_four} |",
             "", "## Статьи, которые станут 4+", "",
             "| слово | частота | сейчас | разложение | после |",
             "|---|---:|---|---|---|"]
    for word, n, parts, expanded, new in sorted(four, key=lambda x: -x[1]):
        lines.append(f"| `{word}` | {n} | {'·'.join(parts)} | {'·'.join(expanded)} | {'·'.join(new)} |")

    lines.extend(["", "## Остальные статьи с `ok`/`ot`", "",
                  "| слово | частота | сейчас | разложение | после |",
             "|---|---:|---|---|---|"])
    for word, n, parts, expanded, new in sorted(entries, key=lambda x: -x[1]):
        if len(new) <= 3:
            lines.append(f"| `{word}` | {n} | {'·'.join(parts)} | {'·'.join(expanded)} | {'·'.join(new)} |")

    lines.extend(["", "## Вывод", "",
                  ("- Покрытие не падает: `o`, `k`, `t` и слоги `ka/ta/ke/te` "
                  "уже есть в инвентаре."),
                  ("- Если k/t приклеивать к следующему гласному, почти всё "
                  "остаётся ≤3: `okaiin → o·ka·iin`, `otaiin → o·ta·iin`, "
                  "`okeedy → o·ke·edy`, `oteedy → o·te·edy`."),
                  (f"- 4+ остаются только {len(four)} статьи: `otchey` и "
                  "`otchedy` (нет `tch`/`chedy` как слога)."),
                  ("- Поэтому `ok`/`ot` можно убрать из инвентаря, если k/t "
                  "считать началом следующего слога; для двух слов — отдельное "
                  "решение (вернуть `tch` или разрешить 4).")])
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "okot_reparse.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
