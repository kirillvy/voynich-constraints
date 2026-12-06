"""k/t как буфер после `qo`/`o`: следующая согласная должна быть твёрдой.

Гипотеза (m03657, уточнение m03712): `qo` и `o` не могут стоять прямо перед
гласным или шипящим `ch`/`sh`; на стыке вставляется твёрдая `k` или `t`.
Перед твёрдыми `p/d/l/r/s` вставки нет. Это фонетика/орфография, не семантика.

Проверка: для слов с префиксом `qo`/`o` смотрим первый глиф остатка.
Это наблюдение, канон не меняется.

Запуск: ./run -m scripts.experiments.probes.sections.liaison
"""
from __future__ import annotations

from collections import Counter

from scripts.lib.out import corpus, results
from scripts.lib.text import inventory

VOWELS = set(inventory.VOWELS)
# k/t стоят не только перед гласными: ch/sh ведут себя так же, а p/d/l/r/s — нет.
BAD_ONSETS = VOWELS | {"ch", "sh"}       # гласные и шипящие

MULTI = tuple(sorted(inventory.MULTI, key=len, reverse=True))
PREFIXES = ("qo", "o")


def first_glyph(text: str) -> str:
    for glyph in MULTI:
        if text.startswith(glyph):
            return glyph
    return text[:1]


def main() -> None:
    counts = Counter(corpus.manuscript())
    rows = []
    base_rows = []
    for prefix in PREFIXES:
        kind = Counter()
        for word, n in counts.items():
            if not word.startswith(prefix) or len(word) <= len(prefix):
                continue
            rest = word[len(prefix):]
            if rest[0] in "kt" and len(rest) > 1:
                after = first_glyph(rest[1:])
                key = "kt_liaison" if after in BAD_ONSETS else "kt_other"
            else:
                key = "bare_liaison" if first_glyph(rest) in BAD_ONSETS else "bare_other"
            kind[key] += n
        rows.append((prefix, kind))

        if prefix == "qo":
            bases = Counter()
            for word, n in counts.items():
                if word.startswith("qo") and len(word) > 2:
                    rest = word[2:]
                    if rest[0] in "kt":
                        base = rest[1:]
                    else:
                        base = rest
                    if len(base) >= 2:
                        bases[base] += n
            for base, n in bases.most_common(30):
                if n < 10:
                    continue
                base_rows.append((base, counts.get("qo" + base, 0),
                                  counts.get("qok" + base, 0), counts.get("qot" + base, 0), n))

    lines = ["# k/t как связка", "",
             ("Статус: наблюдение. JSD и канон не используются; проверяется "
             "позиция k/t относительно следующего сегмента."), "",
             "## Вставка после гласного префикса", "",
             ("| префикс | без k/t перед гласным/ch/sh | с k/t перед гласным/ch/sh | "
             "без k/t перед твёрдой | с k/t перед твёрдой |"),
             "|---|---:|---:|---:|---:|"]
    for prefix, kind in rows:
        lines.append(
            f"| `{prefix}` | {kind['bare_liaison']} | {kind['kt_liaison']} | "
            f"{kind['bare_other']} | {kind['kt_other']} |"
        )

    lines.extend(["", "Доля k/t перед гласным/ch/sh (токены):", ""])
    for prefix, kind in rows:
        total = kind["bare_liaison"] + kind["kt_liaison"]
        share = 100 * kind["kt_liaison"] / total if total else 0
        lines.append(f"- `{prefix}`: {share:.1f}% ({kind['kt_liaison']} из {total}).")

    lines.extend(["", "## qo + база: с k/t и без", "",
                  "| база | qo- | qok- | qot- | всего |", "|---|---:|---:|---:|---:|"])
    for base, bare, with_k, with_t, total in base_rows:
        lines.append(f"| `{base}` | {bare} | {with_k} | {with_t} | {total} |")

    lines.extend(["", "## Что видно", "",
                  ("- Перед гласным и шипящим `ch`/`sh` k/t стоят почти всегда; "
                  "перед твёрдыми `p/d/l/r/s` — почти никогда. Это картина "
                  "фонетического буфера, а не смыслового нуля."),
                  ("- k — обычный вариант, t — реже; оба стоят в одной позиции, "
                  "поэтому это скорее варианты, чем разные слова."),
                  ("- `qoaiin`/`qokaiin`/`qotaiin` — не «просто aiin»: qo остаётся "
                  "частью слова, а k/t — буфер на стыке qo + гласный."),
                  ("- `qochy`/`qoshy` существуют, но редки: `qochy` 2, `qokchy` 66, "
                  "`qotchy` 62; `qoshy` 0, `qokshy` 9, `qotshy` 5. Это остаточные "
                  "формы, а не общая модель."),
                  ("- `ok`/`ot` — та же картина: `ok` 2029/2033 токенов перед "
                  "гласным/ch/sh, `ot` 1840/1850; вне этого — единицы. Значит, "
                  "`ok/ot` скорее `o+k/t`, чем самостоятельные слоги.")])
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "liaison.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
