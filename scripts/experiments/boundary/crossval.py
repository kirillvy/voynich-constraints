"""Нейтральный boundary: кросс-валидация по категориям разбиения.

Стык предсказывается таблицей переходов, обученной на *другой* части
материала, и сравнивается с настоящим — без генерации 30 000 слов.

Категории:
  half   — одна половина текста учит, другая проверяется (в обе стороны);
  book   — одна книга EMLAP учит, другая проверяется (равные объёмы);
  large  — половина крупной книги учит, вторая половина проверяется.

Предсказание: во всех категориях |Δ| ≤ 0,02, если стык задаётся парной
таблицей; рост |Δ| от half к book/large означал бы, что переход зависит
от автора/труда. In-sample T3 (таблица из самого проверяемого текста)
даёт положительный перекос и служит контролем «сколько даёт шум».

Запуск:
    ./run -m scripts.experiments.boundary.crossval --write
"""
from __future__ import annotations

import glob
import itertools
import os
import random
import re
import statistics
import sys
from collections import defaultdict

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, corpus
from scripts.lib.out import results as R

EMLAP = os.path.join(os.path.dirname(corpus.__file__), "..", "..", "..", "..",
                     "corpora", "EMLAP_ETL", "data", "emlap_corpus_public", "emlap_txts")
KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat", "summa", "tractatus")
N = 15_000
BOOK_N = 5_000
BOOKS = 8
SEED = 1
PREDICTION = """|Δ| ≤ 0,02 во всех категориях: стык задаётся парной таблицей, а не
автором. Если книга-книга хуже половины-половины — переход зависит от труда."""


def pairs_of(words):
    return [(a[-1], b[0]) for a, b in itertools.pairwise(words)]


def table_of(words: list[str], alphabet: set[str], alpha: float = 1.0) -> dict[str, dict[str, float]]:
    rows: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for a, b in pairs_of(words):
        rows[a][b] += 1.0
    out = {}
    for a, row in rows.items():
        s = sum(row.values()) + alpha * len(alphabet)
        out[a] = {c: (row.get(c, 0.0) + alpha) / s for c in alphabet}
    return out


def predict(t3: dict[str, dict[str, float]], words: list[str], rng, pi: dict[str, float]):
    """Пары (последняя буква слова из words, первая из T3) — стык без слов."""
    letters = list(pi)
    pairs = []
    for x in (w[-1] for w in words[:-1]):
        row = t3.get(x)
        if row is None:
            r = rng.random()
            acc = 0.0
            y = letters[-1]
            for c in letters:
                acc += pi[c]
                if r <= acc:
                    y = c
                    break
        else:
            r = rng.random()
            acc = 0.0
            y = letters[-1]
            for c in letters:
                acc += row[c]
                if r <= acc:
                    y = c
                    break
        pairs.append((x, y))
    return pairs


def glyphs(key):
    return [T.to_glyphs(w) for w in corpora.load(key)]


def pi_of(words: list[str]) -> dict[str, float]:
    cnt = defaultdict(float)
    for w in words:
        cnt[w[0]] += 1.0
    total = sum(cnt.values())
    return {c: n / total for c, n in cnt.items()}


def emlap_book(name):
    path = os.path.join(EMLAP, name)
    with open(path, encoding="utf-8", errors="replace") as fh:
        words = [M.norm(w) for w in re.split(r"\s+", fh.read())]
    return [T.to_glyphs(w) for w in words if w]


def run_half(words):
    """(Δ первая→вторая, Δ вторая→первая, Δ in-sample на второй)."""
    h = len(words) // 2
    a, b = words[:h], words[h:]
    alphabet = {c for w in a + b for c in w}
    rng = random.Random(SEED)
    real_a = M.boundary_pairs(pairs_of(a))
    real_b = M.boundary_pairs(pairs_of(b))
    d1 = M.boundary_pairs(predict(table_of(a, alphabet), b, rng, pi_of(b))) - real_b
    d2 = M.boundary_pairs(predict(table_of(b, alphabet), a, rng, pi_of(a))) - real_a
    ins = M.boundary_pairs(predict(table_of(b, alphabet), b, rng, pi_of(b))) - real_b
    return d1, d2, ins


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    rows = []
    print("half vs half:")
    mw = [T.to_glyphs(w) for w in corpus.manuscript()]
    d1, d2, ins = run_half(mw)
    rows.append(("half", "manuscript", d1, d2, ins))
    print(f"  manuscript {d1:+.3f} {d2:+.3f}  (in-sample {ins:+.3f})")
    for key in KEYS:
        words = glyphs(key)
        if len(words) < 4000:
            continue
        d1, d2, ins = run_half(words)
        rows.append(("half", key, d1, d2, ins))
        print(f"  {key:8s} {d1:+.3f} {d2:+.3f}  (in-sample {ins:+.3f})")

    names = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(EMLAP, "*.txt")))]
    books = []
    for name in names:
        w = emlap_book(name)[:BOOK_N]
        if len(w) == BOOK_N:
            books.append((name, w))
        if len(books) >= BOOKS:
            break
    print(f"book vs book ({BOOK_N}):", ", ".join(n for n, _ in books))
    rng = random.Random(SEED)
    ins_book = {}
    for na, wa in books:
        real_a = M.boundary_pairs(pairs_of(wa))
        ins_book[na] = M.boundary_pairs(predict(table_of(wa, {c for w in wa for c in w}), wa, rng,
                                                 pi_of(wa))) - real_a
    for i, (na, wa) in enumerate(books):
        for nb, wb in books:
            if na == nb:
                continue
            real = M.boundary_pairs(pairs_of(wb))
            alphabet = {c for w in wa + wb for c in w}
            d = M.boundary_pairs(predict(table_of(wa, alphabet), wb, rng, pi_of(wb))) - real
            rows.append(("book", f"{na}->{nb}", d, None, ins_book[nb]))
    for i, (na, wa) in enumerate(books):
        d1, d2, ins = run_half(emlap_book(na)[:2 * BOOK_N])
        rows.append(("large", na, d1, d2, ins))
        print(f"  large {na}: {d1:+.3f} {d2:+.3f} (in-sample {ins:+.3f})")

    def summ(cat, name):
        vals = []
        for r in rows:
            if r[0] != cat:
                continue
            if name == "d1":
                vals.append(r[2])
            elif name == "d2" and r[3] is not None:
                vals.append(r[3])
            elif name == "ins" and r[4] is not None:
                vals.append(r[4])
        if not vals:
            return 0.0, 0.0, 0
        return statistics.mean(vals), statistics.median(vals), len(vals)

    print("сводка:")
    for cat in ("half", "book", "large"):
        for field in ("d1", "d2", "ins"):
            mean, med, n = summ(cat, field)
            if n:
                print(f"  {cat:5s} {field:3s} mean {mean:+.3f} median {med:+.3f} n={n}")

    if "--write" in argv:
        tbl = "\n".join(
            f"| {cat} | {name} | {d1:+.3f} | {'—' if d2 is None else f'{d2:+.3f}'} | {'—' if ins is None else f'{ins:+.3f}'} |"
            for cat, name, d1, d2, ins in rows)
        summary = "\n".join(
            f"| {cat} | {field} | {summ(cat, field)[0]:+.3f} | {summ(cat, field)[1]:+.3f} | {summ(cat, field)[2]} |"
            for cat in ("half", "book", "large") for field in ("d1", "d2", "ins") if summ(cat, field)[2])
        R.write("mechanisms", "boundary/crossval.md", f"""# Нейтральный boundary: кросс-валидация по категориям

**Статус:** наблюдение. **ADR:** 0026.
**Команда:** `./run -m scripts.experiments.boundary.crossval --write`.
**Скрипт:** `scripts/experiments/boundary/crossval.py`.

## Вопрос

Сколько стыка предсказывает таблица переходов, обученная на другой части
материала (без генерации слов), и зависит ли ошибка от категории разбиения:
половина-половина, книга-книга, половина крупной книги-вторая половина.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| категория | текст | Δ A→B | Δ B→A | in-sample |
|---|---|---:|---:|---:|
{tbl}

## Сводка

| категория | поле | среднее | медиана | n |
|---|---|---:|---:|---:|
{summary}

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/boundary/crossval.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
