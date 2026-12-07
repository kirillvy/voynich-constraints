"""Буквенный Марков порядка k: слово — отрезок между границами.

Вопрос: нужно ли вообще «слово» как единица, или рукопись объясняется
локальной буквенной зависимостью с границей слова как состоянием?

Модель: символы = глифы + "^" (начало слова) + "$" (конец слова). Контекст —
ровно k предыдущих символов, слово дополняется k символами "^" слева.
Сглаживание add-0.1. Обучение — на B без каждой пятой строки, оценка —
кросс-энтропия на отложенных строках (бит/глиф), генерация — той же моделью.

Предсказание (до прогона): k=1 даст слишком жёсткий текст (h2 ниже коридора),
k≥3 подойдёт к свободному уровню (2.54). Если какое-то k попадает в коридор
B по h2, продолж. и стыку — «слово» как единица не нужно; если CE падает
с k и выходит на плато — запоминать длиннее k символов нечего.
"""
from __future__ import annotations

import collections
import math
import random

from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.mechanisms.generators import dialect_bands as DB

KEYS = DB.KEYS
K_GRID = (1, 2, 3, 4)
COUNT = 30000
SEED = 1
SMOOTH = 0.1


def table(lines, k):
    """Переходы p(символ | контекст ровно k) по строкам."""
    counts: dict[tuple[str, ...], collections.Counter] = collections.defaultdict(collections.Counter)
    alphabet: set[str] = set()
    for line in lines:
        for w in line["toks"]:
            sym = "^" * k + w + "$"
            for i in range(k, len(sym)):
                counts[tuple(sym[i - k:i])][sym[i]] += 1
                alphabet.add(sym[i])
    return counts, alphabet


def prob(row, n, alphabet):
    total = sum(row.values()) if row else 0
    return (n + SMOOTH) / (total + SMOOTH * len(alphabet))


def cross_entropy(counts, alphabet, lines, k):
    bits = 0.0
    glyphs = 0
    for line in lines:
        for w in line["toks"]:
            sym = "^" * k + w + "$"
            for i in range(k, len(sym)):
                row = counts.get(tuple(sym[i - k:i]))
                bits -= math.log2(prob(row, (row or {}).get(sym[i], 0), alphabet))
                glyphs += 1
    return bits, glyphs


def draw(row, alphabet, rng):
    letters = [g for g in sorted(alphabet) if g not in "^$"]
    entries = [(s, n + SMOOTH) for s, n in row.items()] if row else [(g, 1.0) for g in letters]
    entries.append(("$", SMOOTH))
    r = rng.random() * sum(p for _, p in entries)
    for s, p in entries:
        r -= p
        if r < 0:
            return s
    return entries[-1][0]


def sample(counts, alphabet, k, count, seed):
    rng = random.Random(seed)
    out: list[str] = []
    while len(out) < count:
        ctx = ["^"] * k
        symbols = []
        for _ in range(12):
            s = draw(counts.get(tuple(ctx), collections.Counter()), alphabet, rng)
            if s == "$":
                break
            symbols.append(s)
            ctx = (ctx + [s])[-k:]
        if symbols:
            out.append("".join(symbols))
    return out


def main():
    part = [line for line in DB.load_lines() if line["currier"] == "B"]
    train = [line for i, line in enumerate(part) if i % 5]
    hold = [line for i, line in enumerate(part) if i % 5 == 0]
    by: dict[str, list[str]] = {}
    for line in part:
        by.setdefault(line["section"], []).extend(line["toks"])
    band = DB.corridor(by)

    rows = []
    best = None
    for k in K_GRID:
        counts, alphabet = table(train, k)
        bits, glyphs = cross_entropy(counts, alphabet, hold, k)
        words = sample(counts, alphabet, k, COUNT, SEED)
        gen = M.metrics(words)
        hits = [name for name in KEYS if band[name]["lo"] <= gen[name] <= band[name]["hi"]]
        rows.append((k, bits / glyphs, len(hits), hits, gen))
        if best is None or (len(hits), -bits / glyphs) > (best[2], -best[1]):
            best = rows[-1]

    k, ce, n_hits, hits, gen = best
    print(f"B: буквенный Марков, лучшее k={k}: {n_hits}/7 {hits} | CE {ce:.3f} бит/глиф")
    for name in KEYS:
        mark = " в коридоре" if band[name]["lo"] <= gen[name] <= band[name]["hi"] else ""
        print(f"  {name:8s} {gen[name]:8.3f}{mark}")

    lines_out = [
        "## Как считалось", "",
        ("Буквенный Марков: контекст — ровно k предыдущих символов, слово дополняется k символами "
         "`^` слева, конец — `$`; сглаживание add-0.1. Обучение на B без каждой пятой строки, "
         "оценка — кросс-энтропия на отложенных строках (бит/глиф)."),
        "", "## Кросс-энтропия и число мер в коридоре по k", "",
        "| k | CE, бит/глиф | мер в коридоре |", "|---|---|---|",
    ]
    for kk, cce, nn, _, _ in rows:
        lines_out.append(f"| {kk} | {cce:.3f} | {nn}/7 |")
    lines_out += ["", "## Меры лучшего k", "", "| мера | генератор | коридор B |", "|---|---|---|"]
    for name in KEYS:
        lines_out.append(f"| {name} | {gen[name]:.3f} | {band[name]['lo']:.2f}..{band[name]['hi']:.2f} |")

    text = "\n".join([
        "**Вопрос.** Нужно ли слово как единица, или рукопись объясняется буквенной зависимостью с границей слова как состоянием?",
        "",
        "**Предсказание (до кода).** k=1 даст слишком жёсткий текст (h2 ниже коридора), k≥3 подойдёт к свободному уровню (2.54). Если какое-то k попадает в коридор B по h2, продолж. и стыку — «слово» как единица не нужно.",
        "",
        "**Статус.** опыт.",
        "",
        f"**Числа.** Лучшее k={k} ({n_hits} из 7 мер в коридоре слоя).",
        "",
        *lines_out,
        "",
        "**Итог.** " + ("Коридор не достигается: буквенная зависимость фиксированного порядка не воспроизводит рукопись — слово как единица нужно." if n_hits < 7 else "Коридор достигается: слово как единица не требуется."),
    ])
    R.write("mechanisms", "generators/letter_markov.md", text)


if __name__ == "__main__":
    main()
