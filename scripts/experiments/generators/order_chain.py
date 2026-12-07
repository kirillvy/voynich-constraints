"""Порядок слоговой цепи: таблица первого порядка или грамматика (ADR-0028).

Δ_k = H(слог) − H(слог | предыдущие k слогов), в битах.

Предсказание (до кода): у рукописи Δ1 > 0,5 и Δ2 < 0,05 — достаточно пары
слогов, дальнего контекста нет. У прозы Δ2 ≥ 0,05 — порядок выше первого.
"""
from __future__ import annotations

import collections
import math
import random

from scripts.lib.core import canon as C  # noqa: F401  (линейка импортируется для единообразия)
from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as RR
from scripts.lib.text import syllables as S

COUNT = 30000
KEYS = ("cucina", "martino", "pliny")
SEP = "·"


def stream(words, units):
    """Поток единиц: слово разложено жадным разбором, между словами — разделитель."""
    out = []
    for w in words:
        d = S.decompose(w, units)
        if d:
            out.extend(d)
            out.append(SEP)
    return out


def model(train, k, vocab):
    """P(единица | контекст) с интерполяцией к униграмме (λ=0,5)."""
    uni = collections.Counter(train)
    ut = sum(uni.values())
    ctx = collections.Counter()
    joint = collections.Counter()
    for i in range(k, len(train)):
        key = tuple(train[i - k : i])
        ctx[key] += 1
        joint[(key, train[i])] += 1
    return uni, ut, ctx, joint, vocab


def nll(train, test, k, vocab):
    uni, ut, ctx, joint, _ = model(train, k, vocab)
    total = 0.0
    for i in range(k, len(test)):
        key = tuple(test[i - k : i])
        x = test[i]
        n = ctx.get(key, 0)
        p_ctx = joint.get((key, x), 0) / n if n else 0.0
        p_uni = uni.get(x, 0) / ut
        ALPHA = 1.0
        p = (n * p_ctx + ALPHA * p_uni) / (n + ALPHA) if n else p_uni
        total -= math.log2(p) if p > 0 else -10.0
    return total / max(1, len(test) - k)


def main():
    units = S.learned_units()
    vocab = set(units) | {SEP}
    rows = ["| корпус | слогов/слово | Δ1 | Δ2 |", "|---|---|---|---|"]
    results = {}
    def measure(st):
        mid = len(st) // 2
        train, test = st[:mid], st[mid:]
        h0 = nll(train, test, 0, vocab)
        h1 = nll(train, test, 1, vocab)
        h2 = nll(train, test, 2, vocab)
        return h0 - h1, h1 - h2
    man = stream(corpus.manuscript(), units)
    d1, d2 = measure(man)
    results["рукопись"] = (len(man), d1, d2)
    rows.append(f"| рукопись | {len(man) / 34960:.2f} | {d1:.3f} | {d2:.3f} |")
    for key in KEYS:
        words = corpora.load(key, n=COUNT)
        st = stream(words, units)
        d1, d2 = measure(st)
        results[key] = (len(st), d1, d2)
        rows.append(f"| {key} | {len(st) / len(words):.2f} | {d1:.3f} | {d2:.3f} |")
    rng = random.Random(1)
    shuffled = list(man)
    rng.shuffle(shuffled)
    sd1, sd2 = measure(shuffled)
    rows.append(f"| рукопись, перемешано | — | {sd1:.3f} | {sd2:.3f} |")
    pred = results["рукопись"][1] > 0.5 and results["рукопись"][2] < 0.05
    prose = [k for k in KEYS if results[k][2] >= 0.05]
    text = "\n".join([
        "**Вопрос.** Достаточно ли пары слогов (таблица первого порядка), чтобы описать цепь, — или нужен дальний контекст/грамматика?",
        "",
        "**Предсказание (до кода).** У рукописи Δ1 > 0,5 и Δ2 < 0,05; у прозы Δ2 ≥ 0,05.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        ("Слова разложены жадным разбором по живым слогам (`learned_units()`, 70 единиц), между словами — разделитель. "
         "Δ_k = H(единица) − H(единица | предыдущие k) по наблюдаемым контекстам, биты. "
         "30 000 слов у чужих корпусов, рукопись — полная."),
        "",
        "## Числа",
        "",
        *rows,
        "",
        "## Итог",
        "",
        f"{'Предсказание подтвердилось' if pred else 'Предсказание не подтвердилось'}: "
        f"у рукописи Δ1 = {results['рукопись'][1]:.2f}, Δ2 = {results['рукопись'][2]:.2f}. "
        f"У прозы Δ2 ≥ 0,05 у {len(prose)} корпусов из {len(KEYS)} ("
        + ", ".join(f"{k} {results[k][2]:.2f}" for k in KEYS) + f"); перемешанный контроль Δ2 = {sd2:.2f}. "
        + ("Таблица первого порядка описывает цепь: дальний контекст не нужен, грамматика для порядка не требуется."
           if pred else
           "Цепь требует контекста выше первого порядка либо грамматики — задача остаётся открытой."),
    ])
    for line in rows[2:]:
        print(line)
    RR.write("mechanisms", "generators/order_chain.md", text)
    print("запись: results/mechanisms/generators/order_chain.md")


if __name__ == "__main__":
    main()
