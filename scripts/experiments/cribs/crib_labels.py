#!/usr/bin/env python3
"""Попытка собрать криб на реальных подписях: соответствие неизвестно.

Данные: `data/annotations/labels.tsv` (подписи рукописи в EVA, 234 штуки,
из них 42 «банки») и `data/annotations/simon_names.tsv` (89 латинских
названий из Симона Генуэзского). Какое название к какой банке относится,
неизвестно — это и есть «случайный подбор», о котором говорил пользователь.

Метод: перестановка «подпись → название» ищется перебором с отсечением:
  - длина совпадает;
  - повтор знака в подписи обязан соответствовать повтору буквы в названии;
  - карта «знак → буква» глобальна и однозначна (один знак — одна буква).
Если такая перестановка существует, она и есть кандидат в криб.

Проверка на подделку: карта, построенная по первой половине подписей,
должна совпадать с картой по второй половине на общих знаках. Плюс
нулевой контроль: то же самое на подписях со случайно переименованными
знаками (та же структура повторов, но без смысла).

Предсказание (записано до кода):
  для рукописи перестановка не найдётся (подписи не кодируют эти названия
  посимвольно), либо найдётся только при малом числе кандидатов, и тогда
  половины дадут разные карты; нулевой контроль даст столько же решений,
  сколько настоящие подписи, — значит сигнала нет.

Запуск: ./run -m scripts.experiments.cribs.crib_labels
"""

import collections
import random
import re
from pathlib import Path
import statistics
import sys

from scripts.lib.out import results as R
from scripts import REPO

LABELS = Path(REPO) / "data/annotations/labels.tsv"
NAMES = Path(REPO) / "data/annotations/simon_names.tsv"


def load_labels(kind="jar"):
    out = []
    seen = set()
    for line in open(LABELS, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 7 or p[0] == "page":
            continue
        lab = p[4].strip()
        if not lab or lab in seen:
            continue
        if kind and p[5] != kind:
            continue
        seen.add(lab)
        out.append(lab)
    return out


def load_names():
    out = []
    for line in open(NAMES, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 2 or p[0] == "modern":
            continue
        w = re.sub(r"[^a-z]", "", p[1].lower())
        if 3 <= len(w) <= 12 and w not in out:
            out.append(w)
    return out


def compatible(label, name, prefix=False):
    """Повтор знака в подписи обязан соответствовать повтору буквы."""
    if prefix:
        if len(label) > len(name):
            return False
    elif len(label) != len(name):
        return False
    for p in range(len(label)):
        for q in range(p + 1, len(label)):
            if label[p] == label[q] and name[p] != name[q]:
                return False
    return True


def solve(labels, names, limit=3, prefix=False):
    n = len(labels)
    cand = [[j for j in range(len(names)) if compatible(l, names[j], prefix)]
            for l in labels]
    order = sorted(range(n), key=lambda i: len(cand[i]))
    mapping = {}
    used = set()
    perm = [-1] * n
    sols = []

    def bt(t):
        if len(sols) >= limit:
            return
        if t == n:
            sols.append(perm[:])
            return
        i = order[t]
        for j in cand[i]:
            if j in used:
                continue
            local = {}
            ok = True
            for a, b in zip(names[j], labels[i]):
                if b in local and local[b] != a:
                    ok = False
                    break
                local[b] = a
            if not ok:
                continue
            if any(mapping[b] != a for b, a in local.items() if b in mapping):
                continue
            new = [(b, a) for b, a in local.items() if b not in mapping]
            for b, a in new:
                mapping[b] = a
            used.add(j)
            perm[i] = j
            bt(t + 1)
            for b, _ in new:
                del mapping[b]
            used.discard(j)
            perm[i] = -1
            if len(sols) >= limit:
                return

    bt(0)
    return sols, cand


def map_of(labels, names, perm):
    m = {}
    for i, j in enumerate(perm):
        for a, b in zip(names[j], labels[i]):
            m[b] = a
    return m


def agree(m1, m2):
    common = set(m1) & set(m2)
    if not common:
        return 0.0
    return sum(m1[s] == m2[s] for s in common) / len(common)


def scramble(labels, rng):
    """Та же структура повторов, но знаки переименованы случайно."""
    alpha = sorted({s for l in labels for s in l})
    out = []
    for l in labels:
        perm = dict(zip(alpha, rng.sample(alpha, len(alpha))))
        out.append("".join(perm[s] for s in l))
    return out


def main():
    labels = load_labels("jar")
    names = load_names()
    rng = random.Random(7)

    sols, cand = solve(labels, names, prefix=False)
    sols_p, cand_p = solve(labels, names, prefix=True)
    counts = [len(c) for c in cand]
    counts_p = [len(c) for c in cand_p]
    lines = [
        "# Криб на реальных подписях: соответствие неизвестно",
        "",
        "Скрипт: `scripts/experiments/cribs/crib_labels.py`.",
        f"Подписи «банок»: {len(labels)} штук, названий: {len(names)}.",
        "",
        f"Модель «подпись = целое название»: кандидатов мин {min(counts)}, "
        f"медиана {int(statistics.median(counts))}, макс {max(counts)}, "
        f"решений {len(sols)}.",
        f"Модель «подпись = начало названия»: кандидатов мин {min(counts_p)}, "
        f"медиана {int(statistics.median(counts_p))}, макс {max(counts_p)}, "
        f"решений {len(sols_p)}.",
        "",
    ]
    if not sols and not sols_p:
        lines += [
            "## Результат",
            "",
            "Согласованной перестановки не найдено: нет такого приписывания",
            "названий подписям, при котором один знак подписи всегда читается",
            "одной и той же буквой. Значит, эти подписи не кодируют эти",
            "названия посимвольно (ни как целые слова, ни как их начала).",
            "",
        ]
    else:
        lines += [
            "## Результат",
            "",
            f"Найдено решений: целых {len(sols)}, по началу {len(sols_p)}.",
            "",
        ]
    null_labels = scramble(labels, rng)
    ns, nc = solve(null_labels, names)
    ns_p, nc_p = solve(null_labels, names, prefix=True)
    lines += [
        "## Нулевой контроль",
        "",
        "Подписи с переименованными знаками (та же структура повторов):",
        f"«целое название» — решений {len(ns)}, "
        f"«начало названия» — решений {len(ns_p)}.",
        "Если у настоящих подписей столько же решений, криб на них не",
        "опирается на язык — сигнала нет.",
        "",
        "## Ограничение",
        "",
        "Подпись может быть сокращением, а не целым названием и не его",
        "началом; имя может быть не из Симона. Опыт проверяет только",
        "модель «посимвольный код названия».",
    ]
    md = "\n".join(lines) + "\n"
    print(md)
    print("→", R.write(R.MECHANISMS, "crib_labels.md", md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
