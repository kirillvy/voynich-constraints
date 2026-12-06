"""Итальянский золотой разбор: выравнивание PhoneSyll на буквы (ADR-0026).

Фонологическое деление STReSyl (`ac.cin.ge.rem.mo`, телефоны с точками)
выравнивается на орфографию простым ДП; границы слогов переносятся в позиции
между буквами. Полученный «золотой» разбор используется для обучения единиц
на половине словоформ и проверки на другой — второй языковой контроль.

Запуск:
    ./run -m scripts.experiments.syllables.italian_align --write
"""
from __future__ import annotations

import collections
import hashlib
import math
import sys

from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import inventory as I

ZIP = corpus.path("stresyl.zip")
TSV = "/tmp/italian_stresyl.tsv"
PREDICTION = """Выравнивание переносит границы на буквы у ≥90% словоформ; обучение на
половине даёт precision/recall ≥0,9 на другой половине (как латинский
эталон, 0,95). Если переносить удаётся реже или качество ниже — итальянское
деление нельзя сравнивать с латинским напрямую."""
VOW = set("aeiou")
SUB = {"c": "k", "g": "G", "s": "S", "z": "Z", "n": "N", "l": "L",
       "e": "E", "o": "O", "i": "j", "u": "w"}


def sub_cost(l: str, p: str) -> float:
    if l == p:
        return 0.0
    if l in VOW and p in "AEIOUjwiu":
        return 0.5
    if SUB.get(l) == p or SUB.get(l) == p.upper():
        return 0.5
    if l == p.lower():
        return 0.5
    return 1.5


def align(letters: str, phones: str) -> list[tuple[int, int]] | None:
    """Возвращает пары (буква, телефон) монотонного выравнивания или None."""
    n, m = len(letters), len(phones)
    inf = math.inf
    cost = [[inf] * (m + 1) for _ in range(n + 1)]
    back: list[list[tuple[int, int] | None]] = [[None] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            c = cost[i][j]
            if c == inf:
                continue
            if i < n and j < m:
                v = c + sub_cost(letters[i], phones[j])
                if v < cost[i + 1][j + 1]:
                    cost[i + 1][j + 1] = v
                    back[i + 1][j + 1] = (i, j)
            if i < n:
                v = c + (1.0 if letters[i] == "h" else 2.0)
                if v < cost[i + 1][j]:
                    cost[i + 1][j] = v
                    back[i + 1][j] = (i, j)
            if j < m:
                v = c + 1.0
                if v < cost[i][j + 1]:
                    cost[i][j + 1] = v
                    back[i][j + 1] = (i, j)
    # обратный ход: последний телефон каждой буквы и первой буквы каждого телефона
    pairs: list[tuple[int, int]] = []
    i, j = n, m
    while (i, j) != (0, 0):
        pi, pj = back[i][j]  # type: ignore[misc]
        if i - pi == 1 and j - pj == 1:
            pairs.append((pi, pj))
        i, j = pi, pj
    pairs.reverse()
    if len(pairs) < min(n, m) * 0.6:
        return None
    return pairs


def syllables(letters: str, phone_syll: str) -> list[str] | None:
    phones = phone_syll.replace(".", "")
    pairs = align(letters, phones)
    if not pairs:
        return None
    # позиция телефона -> номер буквы после неё
    after: dict[int, int] = {}
    for li, pi in pairs:
        after[pi] = li + 1
    bounds: list[int] = []
    acc = 0
    for part in phone_syll.split("."):
        acc += len(part)
        if acc < len(phones):
            b = after.get(acc - 1)
            if b is None:
                return None
            bounds.append(b)
    out: list[str] = []
    prev = 0
    for b in bounds:
        if b <= prev or b >= len(letters):
            return None
        out.append(letters[prev:b])
        prev = b
    out.append(letters[prev:])
    if "".join(out) != letters:
        return None
    return out


def load_rows():
    import pandas as pd
    with __import__("zipfile").ZipFile(ZIP) as z, z.open("StreSyl/STRESYL_DB.xls") as f:
        df = pd.read_excel(f, sheet_name="database")
    df = df.dropna(subset=["word", "PhoneSyll", "SumSylls"])
    df["orth"] = df["word"].str.lower().str.replace(r"[^a-z]", "", regex=True)
    return df[df["orth"].str.len() > 0]


def learn_probs() -> dict[str, float]:
    """Инвентарь итальянских слогов по train-половине выровненных словоформ."""
    df = load_rows()
    gold: dict[str, list[str]] = {}
    for w, ph in zip(df["orth"], df["PhoneSyll"]):
        if w in gold:
            continue
        s = syllables(w, ph)
        if s:
            gold[w] = s
    cnt: collections.Counter[str] = collections.Counter()
    for w, s in gold.items():
        if index(w) < 50:
            cnt.update(s)
    total = float(sum(cnt.values()))
    probs = {u: (c + 0.1) / (total + 0.1 * len(cnt)) for u, c in cnt.items() if c >= 2}
    probs.update({c: 1e-4 for c in I.LETTERS})
    return probs


def index(w: str) -> int:
    return int(hashlib.md5(w.encode()).hexdigest(), 16) % 100


def segment(word: str, probs: dict[str, float], maxlen: int = 8) -> list[str] | None:
    n = len(word)
    best = [math.inf] * (n + 1)
    back: list[tuple[int, str] | None] = [None] * (n + 1)
    best[0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(0, i - maxlen), i):
            u = word[j:i]
            p = probs.get(u)
            if p is None or p <= 0 or best[j] == math.inf:
                continue
            c = best[j] - math.log2(p)
            if c < best[i]:
                best[i] = c
                back[i] = (j, u)
    if best[n] == math.inf:
        return None
    out: list[str] = []
    i = n
    while i > 0:
        j, u = back[i]
        out.append(u)
        i = j
    return out[::-1]


def measure(pairs: list[tuple[str, list[str]]], probs) -> tuple[float, float, float]:
    hit = ours = man = 0
    for w, gold in pairs:
        parts = segment(w, probs)
        if not parts:
            continue
        ob = set()
        pos = 0
        for u in parts[:-1]:
            pos += len(u)
            ob.add(pos)
        gb = set()
        pos = 0
        for s in gold[:-1]:
            pos += len(s)
            gb.add(pos)
        hit += len(ob & gb)
        ours += len(ob)
        man += len(gb)
    p = hit / max(1, ours)
    r = hit / max(1, man)
    return p, r, 2 * p * r / max(1e-9, p + r)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    df = load_rows()
    gold: dict[str, list[str]] = {}
    bad = 0
    for w, ph in zip(df["orth"], df["PhoneSyll"]):
        if w in gold:
            continue
        s = syllables(w, ph)
        if s is None:
            bad += 1
            gold[w] = []
        else:
            gold[w] = s
    ok = sum(1 for s in gold.values() if s)
    print(f"слов {len(gold)}, выровнено {ok} ({ok / len(gold):.1%}), провалов {bad}")
    words = [w for w, s in gold.items() if s]
    train = {w: gold[w] for w in words if index(w) < 50}
    test = {w: gold[w] for w in words if index(w) >= 50}
    cnt: collections.Counter[str] = collections.Counter()
    for s in train.values():
        cnt.update(s)
    total = sum(cnt.values())
    probs = {u: (c + 0.1) / (total + 0.1 * len(cnt)) for u, c in cnt.items() if c >= 2}
    p, r, f = measure(sorted(test.items()), probs)
    print(f"train {len(train)}, test {len(test)}: precision {p:.3f} recall {r:.3f} F1 {f:.3f}")
    print("инвентарь:", len(probs))
    if "--write" in argv:
        R.write("mechanisms", "generators/italian_aligned.md", f"""# Итальянский золотой разбор: выравнивание STReSyl на буквы

**Статус:** наблюдение. **ADR:** 0026.
**Источник:** `data/third_party/stresyl.zip` (Sulpizio, Spinelli, Burani 2017).
**Команда:** `./run -m scripts.experiments.syllables.italian_align --write`.
**Скрипт:** `scripts/experiments/syllables/italian_align.py`.

## Вопрос

Можно ли перенести фонологическое деление STReSyl на буквы и выучить
итальянские слоговые единицы так же, как латинские.

## Предсказание (до прогона)

{PREDICTION}

## Числа

- словоформ: {len(gold)}, выровнено: {ok} ({ok / len(gold):.1%}), провалов: {bad};
- train {len(train)} / test {len(test)}; единиц {len(probs)};
- test: precision **{p:.3f}**, recall **{r:.3f}**, F1 {f:.3f}.

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/generators/italian_aligned.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
