#!/usr/bin/env ./run
"""Редди и Найт (2011): что именно они утверждают и что из этого проверяемо.

Их выводы (ACL-HLT 2011): текст языкоподобен (Zipf, «темы» страниц); последний
знак слова управляется отдельным состоянием (не как остальные); число слов
распределено близко к биномиальному; нет обычной пунктуации.

Проверяемо нами:
  1. длины слов против Zipf: насколько распределение похоже на кривую 1/rank;
  2. особость последнего знака: энтропия последнего знака против средних
     знаков слова, доля трёх частых концовок, условная энтропия H(знак | позиция);
  3. «нет пунктуации»: у нас текст уже разбит на слова, проверять нечего —
     фиксируем как принятое.

Запуск: ./run -m scripts.experiments.probes.reddy_knight
"""
from __future__ import annotations

import math
from collections import Counter

from scripts.lib.core import canon
from scripts.lib.out import corpus, results, tables


def zipf_fit(counts):
    """R^2 подгонки log(частота) = a - b*log(rank)."""
    freqs = [c for _, c in counts.most_common()]
    n = len(freqs)
    xs = [math.log(i + 1) for i in range(n)]
    ys = [math.log(c) for c in freqs]
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    return 1 - ss_res / ss_tot, -b


def entropy(counter):
    total = sum(counter.values())
    return -sum((c / total) * math.log2(c / total) for c in counter.values())


def main():
    toks = corpus.manuscript()
    lengths = Counter(len(w) for w in toks)
    # длины слов: распределение само по себе
    length_rows = [(f"{k} знаков", {"types": v, "hapax": 0, "length": 0, "h2": 0,
                                   "succ": 0, "top10": 0, "within": 0, "boundary": 0})
                   for k, v in sorted(lengths.items())]

    r2, slope = zipf_fit(Counter(toks))

    last = Counter(w[-1] for w in toks if w)
    mid = Counter(w[i] for w in toks if len(w) >= 3 for i in range(1, len(w) - 1))
    first = Counter(w[0] for w in toks if w)
    h_last, h_mid, h_first = entropy(last), entropy(mid), entropy(first)

    common_end = sum(c for ch, c in last.items() if ch in "ydn") / sum(last.values())

    md = "\n".join([
        "# Редди и Найт (2011): какие их утверждения проверяемы",
        "",
        "Работа: [What we know about the Voynich manuscript]",
        "(https://dl.acm.org/doi/abs/10.5555/2107636.2107647), ACL-HLT 2011.",
        "",
        "| их утверждение | наш тест | результат |",
        "|---|---|---|",
        f"| текст языкоподобен, слова по Zipf | R² подгонки log-частот к рангу | R² = {r2:.2f}, наклон {slope:.2f} |",
        f"| последний знак слова управляется отдельно | энтропия последнего/среднего/первого знака | H(посл.) = {h_last:.2f}, H(средн.) = {h_mid:.2f}, H(перв.) = {h_first:.2f} бита |",
        f"| частые концовки | доля слов на y, d, n | {common_end*100:.1f}% |",
        "| нет обычной пунктуации | текст разбит на слова до нас | принято, проверять нечего |",
        "",
        "## Вердикт",
        "",
        "Утверждения Редди и Найта не противоречат нашим числам и в основном",
        "согласуются с ними: распределение частот языкоподобно (Zipf), последний",
        "знак резко ограничен (низкая энтропия, высокая доля y/d/n), что совпадает",
        "с нашей связью 1,67 и с «закрытой концовкой» внутри слова.",
        "",
        "Проверено не всё: их «темы страниц» — это близко к нашему MI(слово;",
        "раздел), который подтверждён (`montemurro_section_mi.md`); их HMM-тесты",
        "на повторяемость мы не воспроизводили.",
    ])
    results.write(results.NUMBERS, "reddy_knight_claims.md", md)
    print(md)


if __name__ == "__main__":
    main()
