"""Перенос нулевой модели `внутри`: воспроизводит ли слоговая биграмма `внутри` чужого текста?

Вопрос (ADR-0021): `внутри` — дешёвая мера, описываемая собственной слоговой
таблицей текста, или она различает классы текстов?

Устройство: слово режется на слоги по гласным (maximal onset) в глифах; на
слогах учится биграмма `P(следующий | текущий)`, распределение числа слогов в
слове и распределение первых слогов. Генерируется столько слов, сколько
токенов в корпусе. Контроль — те же слоги выбираются равномерно.

Предсказание (записано в docs/adr/0021-within-transfer.md до прогона):
|Δ| ≤ 0,15 у всех корпусов → `внутри` описывается слоговой таблицей;
|Δ| > 0,15 у прозы → у прозы есть структура выше биграммы.

Запуск:
    ./run -m scripts.experiments.nulls.within_transfer
"""
from __future__ import annotations

import argparse
import collections
import itertools
import random
from collections.abc import Iterable, Sequence

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import results as R
from scripts.lib.out import tables as TB

NAME = "перенос: слоговая биграмма и внутри"
SIZE = 30_000
SEED = 1
DEFAULT_KEYS: tuple[str, ...] = ("cucina", "martino", "pliny", "dante", "medit", "medlat")
LABELS = {"manuscript": "рукопись", "cucina": "Cucina", "martino": "Martino",
          "pliny": "Pliny", "dante": "Dante", "medit": "Medit", "medlat": "MedLat"}
TOLERANCE = 0.15
PREDICTION = """|Δ| ≤ 0,15 у всех корпусов — `внутри` любого текста описывается
его собственной слоговой таблицей, мера дешёвая; |Δ| > 0,15 у прозы — проза
несёт структуру выше слоговой биграммы, и мера различает классы текстов."""

VOWELS = frozenset("aeioy")


def syllabify(word: str) -> list[str]:
    """Делит слово в глифах на слоги: VCV → V·CV (onset — по возможности)."""
    parts: list[str] = []
    cur = ""
    for i, ch in enumerate(word):
        if ch in VOWELS and cur and any(c in VOWELS for c in cur):
            j = i
            while j > 0 and word[j - 1] not in VOWELS:
                j -= 1
            rel = j - (i - len(cur))
            if 0 < rel < len(cur):
                parts.append(cur[:rel])
                cur = cur[rel:]
        cur += ch
    if cur:
        parts.append(cur)
    return parts


class Device:
    """Слоговая биграмма, длины слов и первые слоги корпуса."""

    def __init__(self, words: Sequence[str]) -> None:
        self.words = [syllabify(w) for w in words]
        self.words = [w for w in self.words if w]
        self.pairs: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        self.starts: collections.Counter = collections.Counter()
        self.lengths: collections.Counter = collections.Counter()
        for word in self.words:
            self.starts[word[0]] += 1
            self.lengths[len(word)] += 1
            for a, b in itertools.pairwise(word):
                self.pairs[a][b] += 1
        self.units = sorted({u for w in self.words for u in w})

    def generate(self, n: int, seed: int, order: bool = True) -> list[str]:
        rng = random.Random(seed)
        lengths = list(self.lengths)
        lw = [self.lengths[k] for k in lengths]
        starts = list(self.starts)
        sw = [self.starts[k] for k in starts]
        out: list[str] = []
        for _ in range(n):
            count = rng.choices(lengths, weights=lw, k=1)[0]
            first = rng.choices(starts, weights=sw, k=1)[0]
            units = [first]
            while len(units) < count:
                row = self.pairs.get(units[-1]) if order else None
                if row:
                    cand = list(row)
                    units.append(rng.choices(cand, weights=[row[c] for c in cand], k=1)[0])
                else:
                    units.append(rng.choice(self.units))
            out.append("".join(units))
        return out


def glyphs(words: Iterable[str]) -> list[str]:
    return [T.to_glyphs(w) for w in words]


def within(words: Sequence[str]) -> float:
    return M.metrics(list(words))["within"]


def parse(argv: Sequence[str] | None = None) -> tuple[list[str], str]:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--keys", default=",".join(DEFAULT_KEYS),
                    help="корпуса через запятую (ключи corpora.CORPORA)")
    ap.add_argument("--out", default="within_transfer.md",
                    help="имя записи в results/mechanisms/")
    ns = ap.parse_args(argv)
    return [k.strip() for k in ns.keys.split(",") if k.strip()], ns.out


def main(argv: Sequence[str] | None = None) -> None:
    keys, out = parse(argv)
    rows = []
    checks = []
    for key in ("manuscript",) + tuple(keys):
        toks = glyphs(corpora.load(key, n=SIZE))
        n = len(toks)
        device = Device(toks)
        real = M.metrics(toks)
        bigram = within(device.generate(n, SEED, order=True))
        uniform = within(device.generate(n, SEED, order=False))
        delta = bigram - real["within"]
        rows.append((LABELS.get(key, key), n, real, bigram, uniform, delta))
        checks.append((LABELS.get(key, key), abs(delta) <= TOLERANCE))
    table = "\n".join([
        TB.header("корпус", pre_head=("токенов",),
                  extra_head=("внутри, биграмма", "внутри, равномерно", "Δ")),
        *(TB.row(name, real, pre=(f"{n:,}".replace(",", " "),),
                 extra=(f"{b:.3f}", f"{u:.3f}", f"{d:+.3f}"))
          for name, n, real, b, u, d in rows),
    ])
    bad = [f"{name} {d:+.3f}" for (name, n, r, b, u, d), (_, ok) in zip(rows, checks) if not ok]
    ok = all(good for _, good in checks)
    if ok:
        verdict = ("Предсказание выполнено: у всех корпусов |Δ| ≤ 0,15 "
                   f"({', '.join(f'{n} {d:+.3f}' for n, _, _, _, _, d in rows)}). "
                   "`Внутри` любого текста описывается его слоговой биграммой — "
                   "мера дешёвая, как стык; высокая связь рукописи — свойство её "
                   "таблицы слогов, а не независимый факт.")
    else:
        verdict = ("Предсказание не выполнено: вне допуска 0,15 — " + ", ".join(bad) +
                   ". У прозы `внутри` несёт структуру выше слоговой биграммы; "
                   "мера различает классы текстов.")
    md = "\n".join([
        "# Перенос: слоговая биграмма и `внутри`",
        "",
        "## Вопрос",
        "",
        "`Внутри` (связь букв внутри слова) — дешёвая мера, описываемая слоговой",
        "биграммой самого текста, или она различает классы текстов?",
        "",
        "## Предсказание",
        "",
        PREDICTION,
        "",
        "Записано до прогона.",
        "",
        "## Что сделано",
        "",
        "Слова в глифах, деление на слоги по гласным (maximal onset), слоговая",
        "биграмма и распределение длин — из самого корпуса; генерируется столько",
        f"слов, сколько токенов (не больше {SIZE:,}".replace(",", " ") + "). Контроль —",
        "равномерный выбор слогов. Мерки — только `metrics()`.",
        "",
        "## Числа",
        "",
        table,
        "",
        "Δ = `внутри` биграммы минус `внутри` корпуса.",
        "",
        "## Итог",
        "",
        verdict,
        "",
        "## Что это опровергнет",
        "",
        "Если у прозы слоговая биграмма не воспроизводит её `внутри`, мера",
        "различает тексты, и вывод ADR-0020 «дешёвая» относится только к",
        "рукописи. Если воспроизводит у всех — `внутри` окончательно уходит в",
        "класс описательных мер, как стык.",
    ])
    print(table)
    print()
    print(verdict)
    print(R.write(R.MECHANISMS, out, md))


if __name__ == "__main__":
    main()
