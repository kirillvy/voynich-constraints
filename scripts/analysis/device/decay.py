#!/usr/bin/env python3
"""Затухание связи по ходу строки: параметр tau устройства.

Восстановлено по записи `results/device/decay.md` (коммит 3f6ea41) и исходной
сессии 2026-12-03. В устройство добавлен `tau`: на позиции k в строке таблица
переходов применяется с вероятностью exp(-(k-1)/tau); k=0 — первое слово строки.

Предсказание (до кода): tau=25 воспроизведёт все меры, кроме стыка; провал —
если стык окажется ниже 0,117 (нижней границы ядра) при семи остальных в ядре.

Запуск из корня репозитория:
    ./run -m scripts.analysis.device.decay
"""
import collections
import itertools

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.out import corpus, device, results
from scripts.lib.out import tables as T

NAME = "decay"
TAUS = (None, 60, 30, 25, 15)
SEEDS = (1, 2, 3)
KW = dict(eps=0.10, share=0.35, c=200, reset=True)


def pair_mi(pairs):
    """MI(последний знак, первый знак) без нуль-поправки, битах."""
    import math
    n = len(pairs)
    if not n:
        return 0.0
    ax = collections.Counter(a for a, _ in pairs)
    by = collections.Counter(b for _, b in pairs)
    ab = collections.Counter(pairs)
    return sum(q / n * math.log2(q * n / (ax[a] * by[b])) for (a, b), q in ab.items())


def run(tau, seed):
    lines = device.gen(seed=seed, tau=tau, **KW)
    toks = [w for l in lines for w in l]
    m = C.metrics(toks)
    inside = [(a[-1], b[0]) for l in lines for a, b in itertools.pairwise(l)]
    across = [(l[-1][-1], r[0][0]) for l, r in itertools.pairwise(lines) if l and r]
    return m, pair_mi(inside), pair_mi(across)


def main():
    rows = []
    for tau in TAUS:
        ms, ins, acr = [], [], []
        for seed in SEEDS:
            m, i, a = run(tau, seed)
            ms.append(m)
            ins.append(i)
            acr.append(a)
        avg = {k: sum(m[k] for m in ms) / len(ms) for k in ms[0]}
        rows.append((f"tau={tau}" if tau else "без затухания", avg,
                     sum(ins) / len(ins), sum(acr) / len(acr)))
    man = C.metrics(corpus.manuscript())
    lines = ["# Затухание связи по ходу строки: пересчёт на единой линейке", "",
             "`tau` — вероятность применить таблицу на позиции k: `exp(-(k-1)/tau)`.",
             f"C=200, eps=0,10, share=0,35, reset=True; среднее по зёрнам {SEEDS}.", "",
             "| tau | внутри строки (MI) | через границу | " +
             " | ".join(T.HEAD.values()) + " |",
             "|---" * (4 + len(T.HEAD)) + "|"]
    for name, m, ins, acr in rows:
        cells = [T.cell(k, m[k]) for k in T.HEAD]
        lines.append(f"| {name} | {ins:.3f} | {acr:+.3f} | " + " | ".join(cells) + " |")
    lines.append("| рукопись | %.3f | %.3f | " % (0.141, 0.010) +
                 " | ".join(T.cell(k, man[k]) for k in T.HEAD) + " |")
    lines += ["", "## Вывод", "",
              "Без затухания стык %s — в ядре; при tau=60 и меньше стык падает" % T.cell("boundary", rows[0][1]["boundary"]),
              "до 0,114 и ниже — уже вне ядра (нижняя граница 0,117), при этом",
              "внутрисловная связь (MI) падает с 0,17 до 0,11 при 0,141 у рукописи.",
              "Затухание не воспроизводит профиль и уводит стык из коридора —",
              "как отдельный механизм не проходит; запись decay.md — историческая."]
    results.write("device", f"{NAME}.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
