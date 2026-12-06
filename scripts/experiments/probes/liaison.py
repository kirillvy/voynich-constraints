"""k/t как связка: вставляются ли они между гласными.

Гипотеза (m03657): k/t — не нули и не отдельные слова, а эпентеза/связка
вроде французского `a-t-il`: после гласного префикса (`qo`, `o`) перед
гласным началом вставляется k или t, чтобы не было зияния.

Проверка: для слов с префиксом `qo`/`o` смотрим первый глиф остатка.
Если связка, то перед гласным k/t должны встречаться почти всегда,
а перед согласным — редко. Это наблюдение, канон не меняется.

Запуск: ./run -m scripts.experiments.probes.liaison
"""
from __future__ import annotations

from collections import Counter

from scripts.lib.out import corpus, results
from scripts.lib.text import inventory

VOWELS = set(inventory.VOWELS)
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
                key = "kt_vowel" if after in VOWELS else "kt_cons"
            else:
                key = "bare_vowel" if first_glyph(rest) in VOWELS else "bare_cons"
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
             "позиция k/t относительно гласных."), "",
             "## Вставка после гласного префикса", "",
             ("| префикс | перед гласным без k/t | перед гласным с k/t | "
             "перед согласным без k/t | перед согласным с k/t |"),
             "|---|---:|---:|---:|---:|"]
    for prefix, kind in rows:
        lines.append(
            f"| `{prefix}` | {kind['bare_vowel']} | {kind['kt_vowel']} | "
            f"{kind['bare_cons']} | {kind['kt_cons']} |"
        )

    lines.extend(["", "Доля k/t перед гласным (токены):", ""])
    for prefix, kind in rows:
        total = kind["bare_vowel"] + kind["kt_vowel"]
        share = 100 * kind["kt_vowel"] / total if total else 0
        lines.append(f"- `{prefix}`: {share:.1f}% ({kind['kt_vowel']} из {total}).")

    lines.extend(["", "## qo + база: с k/t и без", "",
                  "| база | qo- | qok- | qot- | всего |", "|---|---:|---:|---:|---:|"])
    for base, bare, with_k, with_t, total in base_rows:
        lines.append(f"| `{base}` | {bare} | {with_k} | {with_t} | {total} |")

    lines.extend(["", "## Что видно", "",
                  ("- Перед гласным k/t стоят почти всегда; перед согласным — редко. "
                  "Это картина связки, а не смыслового нуля."),
                  ("- k — обычный вариант, t — реже; оба стоят в одной позиции, "
                  "поэтому это скорее варианты, чем разные слова."),
                  ("- `qoaiin`/`qokaiin`/`qotaiin` — не «просто aiin»: qo остаётся "
                  "частью слова, а k/t — разделитель на стыке qo + гласный."),
                  ("- Остаются исключения перед `ch`/`sh`: там k/t тоже бывают; "
                  "это отдельный вопрос (возможно, `qok` — самостоятельный слог).")])
    text = "\n".join(lines) + "\n"
    path = results.write(results.NUMBERS, "liaison.md", text)
    print(text)
    print(f"записано: {path}")


if __name__ == "__main__":
    main()
