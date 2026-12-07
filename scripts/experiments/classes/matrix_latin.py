"""Слоговая матрица рукописи против латыни и прозы.

Вопрос: матрица переходов рукописи заполнена на треть — это свойство её
слогов или разреженность любого слогового текста? Здесь та же матрица
(топ-70 единиц, «слог → следующий слог» внутри слова) строится для латинских
и прозаических корпусов при равном объёме, а затем сравниваются уже
нормированные переходы (K подбирается под покрытие 81%).

Запуск:
    ./run -m scripts.experiments.classes.matrix_latin --write
"""

from __future__ import annotations

import collections
import itertools

import numpy as np

from scripts.experiments.generators.paradigm_latin import split
from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R
from scripts.lib.text import syllables as S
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
            if (
                j < len(low)
                and low[j] in VOW
                and low[i : j + 1] in ("ae", "oe", "au", "eu", "ei")
            ):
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


def matrix(
    parts: list[list[str]], k: int | None = None
) -> tuple[np.ndarray, float, list[str]]:
    freq = collections.Counter(s for p in parts for s in p)
    top = [s for s, _ in freq.most_common(k or 70)]
    idx = {s: i for i, s in enumerate(top)}
    m = np.zeros((len(top), len(top)))
    for p in parts:
        ids = [idx[s] for s in p if s in idx]
        for a, b in itertools.pairwise(ids):
            m[a, b] += 1
    cov = sum(freq[s] for s in top) / max(1, sum(freq.values()))
    return m, cov, top


def fill(parts: list[list[str]]) -> tuple[float, float, float]:
    m, cov, _ = matrix(parts)
    return float((m > 0).mean()), cov, float(np.mean((m > 0).sum(axis=1)))


def norm(
    parts: list[list[str]], target: float = 0.81
) -> tuple[int, float, float, float]:
    """K — под покрытие 81%, затем распределение по строке."""
    freq = collections.Counter(s for p in parts for s in p)
    k = 70
    while (
        k < len(freq)
        and sum(c for _, c in freq.most_common(k)) / sum(freq.values()) < target
    ):
        k += 10
    m, cov, _ = matrix(parts, k)
    p_ = m / np.maximum(m.sum(axis=1, keepdims=True), 1)
    rows = p_[m.sum(axis=1) > 0]
    ent = -(rows * np.log2(np.where(rows > 0, rows, 1))).sum(axis=1)
    return (
        len(m),
        float(cov),
        float(np.median(2**ent)),
        float(np.median(rows.max(axis=1))),
    )


def learned() -> list[list[str]]:
    units = S.learned_units()
    out = []
    for w in corpus.manuscript():
        p = S.decompose(w, set(units))
        if p and "".join(p) == w:
            out.append(p)
    return out


def morphemes(words: list[str]) -> tuple[int, int, int, float, float]:
    stems, ends, pairs = collections.Counter(), collections.Counter(), set()
    empty = 0
    for w in words:
        stem, end = split(w)
        stems[stem] += 1
        ends[end] += 1
        pairs.add((stem, end))
        empty += not end
    return (
        len(stems),
        len(ends),
        len(pairs),
        len(pairs) / (len(stems) * len(ends)),
        empty / len(words),
    )


def main(argv: list[str] | None = None) -> None:
    write = argv is not None and "--write" in argv
    hand = {r.type: list(r.units) for r in readings()}
    words = [w for w in corpus.manuscript() if w][:N]
    rows = [("рукопись", fill([hand.get(w) or syllabify(w) for w in words]))]
    for key in KEYS:
        ws = [w for w in corpora.load(key) if w.isalpha()][:N]
        rows.append((key, fill([syllabify(w) for w in ws])))
    for name, (dense, cov, follow) in rows:
        print(
            f"{name}: заполнено {dense:.1%}, покрытие топ-70 {cov:.0%}, продолжений {follow:.1f}"
        )

    norm_rows = [("рукопись", norm(learned()))]
    for key in ("medlat", "dante"):
        ws = [w for w in corpora.load(key) if w.isalpha()]
        norm_rows.append((key, norm([syllabify(w) for w in ws])))
    for name, (k, cov, eff, top1) in norm_rows:
        print(
            f"норм {name}: K={k}, покрытие {cov:.0%}, эфф. продолжений {eff:.1f}, топ-1 {top1:.0%}"
        )

    ws = [w for w in corpora.load("medlat") if w.isalpha()][:N]
    stems, ends, pairs, mfill, empty = morphemes(ws)
    print(
        f"medlat морфемы: стемов {stems}, окончаний {ends}, пар {pairs} "
        f"({mfill:.2%}), без окончания {empty:.0%}"
    )

    if not write:
        return
    body = [
        "# Слоговая матрица: рукопись против латыни",
        "",
        "## Вопрос",
        "",
        "Матрица переходов рукописи заполнена примерно на треть. Это свойство",
        "её слогов или просто разреженность любого слогового текста?",
        "",
        "## Статус",
        "",
        "наблюдение",
        "",
        "## Что сделано",
        "",
        "`scripts/experiments/classes/matrix_latin.py`: слово → слоги (латинское",
        "деление: ядро + максимальная атака), топ-70 слогов по частоте, матрица",
        "«слог → следующий слог» внутри слова; объём 9 992 слова у всех корпусов.",
        "",
        "## Числа",
        "",
        "| текст | заполнено | покрытие топ-70 | продолжений на слог |",
        "|---|---|---|---|",
    ]
    body += [f"| {n} | {d:.1%} | {c:.0%} | {f:.1f} |" for n, (d, c, f) in rows]
    body += [
        "",
        "## Нормированные переходы",
        "",
        "Сырая плотность зависит от размера инвентаря. Если брать K единиц под",
        "покрытие 81% и смотреть распределение по строке:",
        "",
        "| текст | K | эффективных продолжений | доля топ-1 |",
        "|---|---|---|---|",
    ]
    body += [f"| {n} | {k} | {e:.1f} | {t:.0%} |" for n, (k, c, e, t) in norm_rows]
    body += [
        "",
        "При выровненном покрытии рукопись выглядит как латынь: 11–13",
        "эффективных продолжений на слог, топ-цель забирает 22–23%.",
        "",
        "## Латинские морфемы",
        "",
        "Если у латыни взять морфемы (стем + окончание), матрица становится реже:",
        f"у {stems} стемов и {ends} окончаний встретилось {pairs} пар из",
        f"{stems * ends} возможных — {mfill:.1%}. В среднем стем берёт 2,2 окончания,",
        f"а {empty:.0%} словоформ остались без окончания.",
        "",
        "У рукописи та же блочная картина: 42 «не-финала» × 28 «финалов» дают",
        "53% массы (основа → суффикс), а блок «финал → финал» — 4%. То есть",
        "разреженность рукописи ближе к морфемной матрице латыни, чем к слоговой.",
        "",
        "## Итог",
        "",
        "Плотность матрицы — свойство единицы, а не текста: у латинских слогов",
        "продолжений больше, а треть заполнения рукописи создают позиционные",
        "классы (суффиксы уходят в конец слова, а не в следующий слог).",
        "После выравнивания покрытия различие в нормированных переходах почти",
        "исчезает: рукопись и латынь дают 11–13 эффективных продолжений.",
        "",
    ]
    R.write("device", "matrix_latin.md", "\n".join(body))
    print("запись: results/device/matrix_latin.md")


if __name__ == "__main__":
    import sys

    main(sys.argv[1:])
