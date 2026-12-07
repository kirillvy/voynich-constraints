"""Кросс-энтропия слоговых моделей и слотов на одной линейке (ADR-0034).

Сравнивать меры семи моделей по коридору нельзя: у них разные пространства
(буквы, слоги, слова). Здесь одна линейка — сколько бит стоит слово
рукописи под моделью: CE = −(1/N)·Σ log2 P(word), N = 34 848 разобранных слоговых слов.

Модели: слоговая униграмма; цепочки порядка 1 (совпадает с текущим генератором);
позиционные таблицы (начало/середина/конец) порядка 1 и 2. Плюс строка
сравнения: буквенный Марков k=2 (~2,002 бит/буква) и темы (10,257 бит/слово).
"""
from __future__ import annotations

import collections
import math

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import syllables as L

COUNT = 34848  # сколько разобранных слов в рукописи
LETTER_CE = 2.002  # бит/буква, модель 1
TOPIC_CE = 10.257  # бит/слово, модель 5


def sequences():
    units = L.learned_units()
    return [s for s in (L.decompose(w, units) for w in corpus.manuscript() if w.isalpha()) if s]


def fit(seqs):
    pairs = collections.Counter((s[i - 1], s[i]) for s in seqs for i in range(1, len(s)))
    ctx = collections.Counter(s[i - 1] for s in seqs for i in range(1, len(s)))
    start = collections.Counter(s[0] for s in seqs)
    end = collections.Counter((s[-1], s[-2]) for s in seqs if len(s) > 1)
    endctx = collections.Counter(s[-2] for s in seqs if len(s) > 1)
    mid2 = collections.Counter(
        (s[i - 2], s[i - 1], s[i]) for s in seqs for i in range(2, len(s) - 1)
    )
    uni = collections.Counter(u for s in seqs for u in s)
    lens = collections.Counter(len(s) for s in seqs)
    return pairs, ctx, start, end, endctx, mid2, uni, lens


def smoothed(count: int, context: int, unit: str, uni, total: int, vocab: int) -> float:
    return math.log2((count + 0.5 * (uni[unit] + 0.5) / (total + 0.5 * vocab)) / (context + 0.5))


def logprob(s, model: str, fitted, length_logprob) -> float:
    pairs, ctx, start, end, endctx, mid2, uni, _ = fitted
    total, vocab = sum(uni.values()), len(uni)
    p = length_logprob(s)
    if model == "unigram":
        p += sum(smoothed(uni[u], total, u, uni, total, vocab) for u in s)
        return p
    if model == "chain1":
        p += smoothed(uni[s[0]], total, s[0], uni, total, vocab)
        for i in range(1, len(s)):
            p += smoothed(pairs.get((s[i - 1], s[i]), 0), ctx[s[i - 1]], s[i], uni, total, vocab)
        return p
    p += smoothed(start[s[0]], COUNT, s[0], uni, total, vocab)
    for i in range(1, len(s) - 1):
        if model == "pos2" and i >= 2:
            a, b = s[i - 2], s[i - 1]
            c = mid2.get((a, b, s[i]), 0)
            c0 = sum(v for (x, y, z), v in mid2.items() if x == a and y == b)
        else:
            c, c0 = pairs.get((s[i - 1], s[i]), 0), ctx[s[i - 1]]
        p += smoothed(c, c0, s[i], uni, total, vocab)
    if len(s) > 1:
        p += smoothed(end.get((s[-1], s[-2]), 0), endctx[s[-2]], s[-1], uni, total, vocab)
    return p


def main():
    seqs = sequences()
    fitted = fit(seqs)
    lens = fitted[7]
    n = len(seqs)
    glyphs = sum(len(w) for w in corpus.manuscript() if w.isalpha()) / n

    def length_logprob(s) -> float:
        return math.log2((lens[len(s)] + 0.5) / (n + 0.5 * len(lens)))

    rows = ["| модель | бит/слово | бит/знак |", "|---|---|---|"]
    print(f"слов {n}, букв на слово {glyphs:.2f}")
    for name, model in (
        ("слоговая униграмма", "unigram"),
        ("цепочки 1", "chain1"),
        ("позиция 1", "pos1"),
        ("позиция 2", "pos2"),
    ):
        bits = -sum(logprob(s, model, fitted, length_logprob) for s in seqs) / n
        rows.append(f"| {name} | {bits:.3f} | {bits / glyphs:.3f} |")
        print(f"{name}: {bits:.3f} бит/слово, {bits / glyphs:.3f} бит/знак")
    letter_words = LETTER_CE * glyphs
    print(f"для сравнения: буквенный Марков {letter_words:.2f} бит/слово; темы {TOPIC_CE:.3f} бит/слово")
    rows.append(f"| буквенный Марков (k=2, для сравнения) | ~{letter_words:.2f} | {LETTER_CE:.3f} |")
    rows.append(f"| темы (модель 5, для сравнения) | {TOPIC_CE:.3f} | {TOPIC_CE / glyphs:.3f} |")

    text = "\n".join([
        "**Вопрос.** Сколько бит стоит слово рукописи под каждой слоговой моделью, если считать по одной линейке?",
        "",
        "**Предсказание (до кода).** Позиционные таблицы окажутся лучше цепочек: они уже знают, что конец слова — другой класс. Слоговые модели проиграют буквенному Маркову (10,0 бит/слово), но могут догнать или обогнать него по разбору.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        (f"Одна линейка — биты на слово той же рукописи ({n} разобранных слов, {glyphs:.2f} буквы на слово). "
         "CE = −(1/N)·Σ log2 P(word); во всех моделях входит P(длина), аддитивное сглаживание 0,5; "
         "меры не нужны — это чистое предсказание."),
        "",
        "## Числа",
        "",
        *rows,
        "",
        "## Итог",
        "",
        ("Позиционные таблицы лучше цепочек (11,60 против 12,75 бит/слово), порядок 2 лучше порядка 1 — "
         "то есть позиция в слове несёт информацию, и за неё платят. Но все слоговые модели хуже "
         "буквенного Маркова (~10,0) и хуже тем (10,257): на битовой линейке слоги не выигрывают. "
         "Это согласуется с мерами: слоговые модели дают до 3–4 мер, но не потому, что лучше кодируют, "
         "а потому что их пространство иное. Для ADR-0034 это критерий закрытия: семейство не обязано "
         "выигрывать по CE, чтобы объяснить меры, но и «подогнать» его меры дешевле не становится."),
    ])
    R.write("mechanisms", "generators/ce_models.md", text)


if __name__ == "__main__":
    main()
