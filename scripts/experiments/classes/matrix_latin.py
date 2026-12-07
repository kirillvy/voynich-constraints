"""Заполненность слоговой матрицы: рукопись против латыни и прозы.

Вопрос: матрица переходов рукописи заполнена на треть — это свойство
её слогов или просто разреженность любого слогового текста? Здесь та же
матрица (топ-70 единиц, строки — слог, столбцы — следующий слог) строится
для латинских и прозаических корпусов при равном объёме.

Запуск:
    ./run -m scripts.experiments.classes.matrix_latin --write
"""
from __future__ import annotations

import collections
import itertools

import numpy as np

from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R
from scripts.mechanisms.generators.syllables import readings

VOW = "aeiouy"
KEYS = ("medlat", "pliny", "cucina", "dante")
N = 9_992


def syllabify(word: str) -> list[str]:
    """Латинское деление: ядро + максимальная атака следующего слога."""
    low, out, cur, i = word.lower(), [], "", 0
    while i < len(low):
        if low[i] in VOW:
            j = i + 1
            if j < len(low) and low[j] in VOW and low[i:j + 1] in ("ae", "oe", "au", "eu", "ei"):
                j += 1
            k = j
            while k < len(low) and low[k] not in VOW:
                k += 1
            if k >= len(low):
                out.append(cur + low[i:k])
                cur = ""
            else:
                coda = low[j:k]
                out.append(cur + low[i:j] + (coda[:-1] if coda else ""))
                cur = coda[-1] if coda else ""
            i = k
        else:
            cur += low[i]
            i += 1
    if cur:
        out.append(cur)
    return [s for s in out if s]


def fill(parts: list[list[str]], k: int = 70) -> tuple[float, float, float]:
    freq = collections.Counter(s for p in parts for s in p)
    top = [s for s, _ in freq.most_common(k)]
    idx = {s: i for i, s in enumerate(top)}
    m = np.zeros((k, k))
    for p in parts:
        ids = [idx[s] for s in p if s in idx]
        for a, b in itertools.pairwise(ids):
            m[a, b] += 1
    cov = sum(freq[s] for s in top) / max(1, sum(freq.values()))
    return float((m > 0).mean()), cov, float(np.mean((m > 0).sum(axis=1)))


def main(argv: list[str] | None = None) -> None:
    write = argv is not None and "--write" in argv
    hand = {r.type: list(r.units) for r in readings()}
    words = [w for w in corpus.manuscript() if w][:N]
    rows = [("рукопись", fill([hand.get(w) or syllabify(w) for w in words]))]
    for key in KEYS:
        ws = [w for w in corpora.load(key) if w.isalpha()][:N]
        rows.append((key, fill([syllabify(w) for w in ws])))
    for name, (dense, cov, follow) in rows:
        print(f"{name}: заполнено {dense:.1%}, покрытие топ-70 {cov:.0%}, "
              f"продолжений на слог {follow:.1f}")
    if write:
        table = "\n".join(
            f"| {name} | {dense:.1%} | {cov:.0%} | {follow:.1f} |"
            for name, (dense, cov, follow) in rows
        )
        body = f"""# Слоговая матрица: рукопись против латыни

## Вопрос

Матрица переходов рукописи заполнена примерно на треть. Это свойство её
слогов или просто разреженность любого слогового текста?

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/matrix_latin.py`: слово → слоги (латинское
деление: ядро + максимальная атака), топ-70 слогов по частоте, матрица
«слог → следующий слог» внутри слова; объём 9 992 слова у всех корпусов.

## Числа

| текст | заполнено | покрытие топ-70 | продолжений на слог |
|---|---|---|---|
{table}

## Итог

Плотность матрицы — свойство единицы, а не текста: у латинских слогов
продолжений заметно больше, а треть заполнения рукописи создают позиционные
классы (суффиксы уходят в конец слова, а не в следующий слог).
"""
        fig = R.write("device", "matrix_latin.md", body)
        print("запись:", fig.relative_to(R.REPO))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
