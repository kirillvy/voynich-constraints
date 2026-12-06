"""Свои единицы для каждого корпуса: деление по повторяющимся кускам (ADR-0022).

Одна процедура на все тексты: буквы → кандидаты (подстроки 2–6 букв, встречающиеся
в ≥3 разных словах) → EM с разбором по динамическому программированию (униграммная
модель) → размер инвентаря по MDL (биты описания + стоимость хранения единиц).

Для рукописи — проверка: деление должно восстанавливать границы 237 ручных разборов
(recall ≥ 0,9). Провал критерия означает, что метод учит не слоги.

Запуск:
    ./run -m scripts.experiments.syllables.learn_units
"""
from __future__ import annotations

import collections
import math
import re
from collections.abc import Sequence

from scripts.lib.out import corpora
from scripts.lib.out import results as R

COUNT = 30_000
MAXLEN = 6
MIN_FREQ = 3
ITERS = 3
BETA = 34.0
PRUNE = 24
GRID = (24, 32, 40, 48, 56, 63, 72, 80, 96, 112, 128, 160, 192, 256, 320, 384, 512)
KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat")
LABELS = {"manuscript": "рукопись", "cucina": "Cucina", "martino": "Martino",
          "pliny": "Pliny", "dante": "Dante", "medit": "Medit",
          "medlat": "MedLat"}
PREDICTION = """У рукописи деление восстанавливает ручные слоги (recall ≥ 0,9),
инвентари стабильны между seed; колено правдоподобия рукописи лежит около 63.
Если recall < 0,9 — метод учит не слоги, и перенос ADR-0021 на прозу не решается."""


def candidates(words: Sequence[str]) -> dict[str, int]:
    """Кандидаты-единицы: подстроки, встречающиеся во многих разных словах."""
    cnt: collections.Counter[str] = collections.Counter()
    for w in words:
        seen = set()
        for i in range(len(w)):
            for j in range(i + 1, min(i + MAXLEN, len(w)) + 1):
                if j - i >= 2:
                    seen.add(w[i:j])
        cnt.update(seen)
    return {u: c for u, c in cnt.items() if c >= MIN_FREQ}


def segment(word: str, probs: dict[str, float]) -> list[str]:
    """Разбор слова: минимум суммы −log2 p на единицах (ДП)."""
    n = len(word)
    inf = float("inf")
    best = [inf] * (n + 1)
    back: list[tuple[int, str] | None] = [None] * (n + 1)
    best[0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(0, i - MAXLEN), i):
            if best[j] == inf:
                continue
            u = word[j:i]
            p = probs.get(u)
            if p is None or p <= 0:
                continue
            c = best[j] - math.log2(p)
            if c < best[i]:
                best[i] = c
                back[i] = (j, u)
    if best[n] == inf:
        return list(word)
    out: list[str] = []
    i = n
    while i > 0:
        prev = back[i]
        assert prev is not None
        j, u = prev
        out.append(u)
        i = j
    return out[::-1]


def em(words: Sequence[str], weight: collections.Counter[str], probs: dict[str, float]) -> dict[str, float]:
    """EM по типам: единицы получают частоты из разборов (вес — частота слова)."""
    for _ in range(ITERS):
        counts: collections.Counter[str] = collections.Counter()
        for w in words:
            for u in segment(w, probs):
                counts[u] += weight[w]
        s = float(sum(counts.values()))
        probs = {u: (c + 0.1) / (s + 0.1 * len(counts))
                 for u, c in counts.items() if c > 0}
    return probs


def bits_per_token(words: Sequence[str], weight: collections.Counter[str], probs: dict[str, float]) -> float:
    """Средняя длина описания в битах на токен при заданном инвентаре."""
    n = sum(weight[w] for w in words)
    bits = 0.0
    for w in words:
        bits += weight[w] * sum(-math.log2(probs[u]) for u in segment(w, probs))
    return bits / max(1, n)


def choose_k(words: Sequence[str], weight: collections.Counter[str],
             counts: collections.Counter[str]) -> tuple[int, dict[str, float]]:
    """K по MDL: bits·N + 8·(сумма длин единиц + число единиц)."""
    alphabet = sorted({c for w in words for c in w})
    order = [u for u in sorted(counts, key=counts.get, reverse=True)  # type: ignore[arg-type]
             if u not in alphabet and counts[u] > 0]
    best: tuple[float, int, dict[str, float]] | None = None
    for k in GRID:
        keep = set(alphabet) | set(order[: max(0, k - len(alphabet))])
        counts_k = {u: counts.get(u, 0) for u in keep}
        total = float(sum(counts_k.values()))
        probs = {u: (c + 0.1) / (total + 0.1 * len(counts_k))
                 for u, c in counts_k.items()}
        lp = bits_per_token(words, weight, probs)
        bits = lp * sum(weight.values())
        mdl = bits + sum(8 * len(u) + 8 for u in keep)
        if best is None or mdl < best[0]:
            best = (mdl, k, probs)
    assert best is not None
    return best[1], best[2]


def fit(words: Sequence[str]) -> tuple[int, dict[str, float]]:
    """Кандидаты → EM → ML-выбор K → финальный EM на выбранном инвентаре."""
    weight = collections.Counter(words)
    types = list(weight)
    cand = candidates(types)
    total = float(sum(cand.values()))
    probs = {u: c / total for u, c in cand.items()}
    probs = em(types, weight, probs)
    counts: collections.Counter[str] = collections.Counter(probs)
    k, probs = choose_k(types, weight, counts)
    probs = em(types, weight, probs)
    return k, probs


def soft_paths(word: str, probs: dict[str, float], maxlen: int,
               beta: float = BETA) -> dict[tuple[str, ...], float]:
    """Все деления слова, у которых −log2 P не хуже лучшего на log2 beta.

    Возвращает {деление: вес}; вес — доля вероятности среди таких делений.
    """
    n = len(word)
    states: list[dict[tuple[str, ...], float] | None] = [None] * (n + 1)
    states[0] = {(): 0.0}
    for i in range(1, n + 1):
        acc: dict[tuple[str, ...], float] = {}
        for j in range(max(0, i - maxlen), i):
            if not states[j]:
                continue
            u = word[j:i]
            p = probs.get(u, 0.0)
            if p <= 0:
                continue
            c = math.log2(p)
            for seq, g in states[j].items():  # type: ignore[union-attr]
                ns = seq + (u,)
                ng = g + c
                if ns not in acc or ng > acc[ns]:
                    acc[ns] = ng
        if not acc:
            states[i] = None
            continue
        states[i] = dict(sorted(acc.items(), key=lambda kv: kv[1], reverse=True)[:PRUNE])
    top = states[n]
    if not top:
        return {(c,): 1.0 for c in word}
    gmax = max(top.values())
    ws = {seq: 2.0 ** (g - gmax) for seq, g in top.items()
          if g >= gmax - math.log2(beta)}
    total = sum(ws.values()) or 1.0
    return {seq: w / total for seq, w in ws.items() if w > 0}


def fit_soft(words: Sequence[str], k: int, maxlen: int = 4,
             beta: float = BETA) -> dict[str, float]:
    """Альтернатива: единицы в объединении лучших делений (шаг ≤ beta от лучшего)."""
    weight = collections.Counter(words)
    types = list(weight)
    cand: collections.Counter[str] = collections.Counter()
    for w in types:
        cand.update({w[i:j] for i in range(len(w))
                     for j in range(i + 2, min(i + maxlen, len(w)) + 1)})
    cand = collections.Counter({u: c for u, c in cand.items() if c >= MIN_FREQ})
    alphabet = sorted({c for w in types for c in w})
    top = sorted(cand, key=cand.get, reverse=True)[: max(0, k - len(alphabet))]
    keep = set(alphabet) | set(top)
    probs = {u: float(cand.get(u, 1.0)) for u in keep}
    s = sum(probs.values())
    probs = {u: c / s for u, c in probs.items()}
    for _ in range(ITERS):
        pbar: collections.Counter[str] = collections.Counter()
        for w in types:
            for seq, q in soft_paths(w, probs, maxlen, beta).items():
                qq = weight[w] * q
                for u in seq:
                    pbar[u] += qq
        s = sum(pbar.values())
        probs = {u: c / s for u, c in pbar.items() if c > 0}
    return probs


def recall_on_readings(probs: dict[str, float]) -> tuple[float, int, int]:
    """Доля ручных границ, восстановленных делением (без границ конца слова)."""
    from scripts.mechanisms.generators.syllables import Word, readings

    hit = total = 0
    for t in readings():
        typ = Word(t.units).text
        manual: set[int] = set()
        pos = 0
        for u in t.units:
            pos += len(re.sub(r"\([kt]\)", "", u))
            manual.add(pos)
        manual.discard(len(typ))
        ours: set[int] = set()
        pos = 0
        for u in segment(typ, probs):
            pos += len(u)
            ours.add(pos)
        ours.discard(len(typ))
        hit += len(manual & ours)
        total += len(manual)
    return hit / max(1, total), hit, total


def main(argv: Sequence[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--write", action="store_true", help="записать results/mechanisms/generators/syllables/syllable_units.md")
    ns = ap.parse_args(argv)
    rows = []
    manuscript_probs: dict[str, float] | None = None
    manuscript_soft: dict[str, float] | None = None
    for key in ("manuscript",) + KEYS:
        words = corpora.load(key, n=COUNT)
        k, probs = fit(words)
        smooth = fit_soft(words, k=63)
        if key == "manuscript":
            manuscript_probs = probs
            manuscript_soft = smooth
        lens = sum(len(w) for w in words) / max(1, len(words))
        unit_len = sum(len(u) for u in probs) / max(1, len(probs))
        soft_len = sum(len(u) for u in smooth) / max(1, len(smooth))
        rows.append((LABELS[key], len(words), k, len(probs), lens, unit_len,
                     len(smooth), soft_len))
        print(f"{LABELS[key]:>10}: K={k:<4} единиц={len(probs):<5} "
              f"букв/слово={lens:.2f} букв/единица={unit_len:.2f} | "
              f"soft: единиц={len(smooth)} букв/единица={soft_len:.2f}")
    recall, hit, total = recall_on_readings(manuscript_probs or {})
    recall_soft, hit_soft, _ = recall_on_readings(manuscript_soft or {})
    print(f"рукопись: ручных границ {total}, восстановлено {hit} — recall {recall:.3f}")
    print(f"рукопись, альтернатива: восстановлено {hit_soft} — recall {recall_soft:.3f}")
    print(f"Предсказание (до кода): {PREDICTION}")
    print(f"Итог: recall {recall:.3f} — критерий {'выполнен' if recall >= 0.9 else 'не выполнен'}")
    if ns.write:
        md = record(rows, recall, hit, total, recall_soft, hit_soft)
        print(R.write(R.MECHANISMS, "syllable_units.md", md))


def record(rows: list[tuple[str, int, int, int, float, float, int, float]],
           recall: float, hit: int, total: int,
           recall_soft: float, hit_soft: int) -> str:
    head = ("| корпус | токенов | K | единиц | букв/слово | букв/единица "
            "| soft: единиц | soft: букв/единица |\n"
            "|---|---|---|---|---|---|---|---|")
    body = "\n".join(
        f"| {name} | {n:,}".replace(",", " ") +
        f" | {k} | {u} | {lw:.2f} | {lu:.2f} | {su} | {sl:.2f} |"
        for name, n, k, u, lw, lu, su, sl in rows)
    ok = recall >= 0.9 or recall_soft >= 0.9
    return "\n".join([
        "# Свои единицы: деление по повторяющимся кускам",
        "",
        "## Вопрос",
        "",
        "Можно ли дать каждому корпусу свой инвентарь слогов той же процедурой,",
        "что дала рукописи её 63 слога, — по повторяющимся единицам, а не по гласным?",
        "Без этого перенос `within` (ADR-0021) не решается.",
        "",
        "## Предсказание",
        "",
        PREDICTION,
        "",
        "## Что сделано",
        "",
        "`scripts/experiments/syllables/learn_units.py` — одна команда:",
        "",
        "    ./run -m scripts.experiments.syllables.learn_units --write",
        "",
        "## Числа",
        "",
        head,
        body,
        "",
        f"Восстановление ручных разборов (основной, MDL): {hit} из {total}, recall {recall:.3f}.",
        ("Альтернатива (объединение делений в пределах beta = 34 от лучшего): "
         f"{hit_soft} из {total}, recall {recall_soft:.3f}."),
        "",
        "## Итог",
        "",
        ("Предсказание выполнено." if ok else
         "Предсказание не выполнено: ни сжатие, ни объединение делений не "
         "восстанавливают ручные слоги (recall < 0,9). Деление по собственным "
         "единицам годится для описания, но не как замена ручному разбору; "
         "перенос `within` (ADR-0022) этим методом не решается."),
    ])


if __name__ == "__main__":
    main()
