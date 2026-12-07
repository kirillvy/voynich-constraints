"""Криб подписей: согласованность источников и длины.

Проверяем не «правы ли эксперты», а два следствия гипотезы «подпись = название
растения», устойчивые к ошибкам отдельных идентификаций:

1. Таблица «буква названия → глиф» по парам равной длины должна совпадать
   у разных источников (Tucker / Vatne / botanical list).
2. Длина глифовой записи подписи должна расти с длиной названия (ранговая
   корреляция на всех парах, а не только на «уверенных»).

Предсказание (записано до прогона):
- (2) rho(длина рода, длина подписи) ≥ 0,2 при p < 0,01;
- (1) хотя бы у одной пары источников ≥5 общих букв, и таблицы совпадают
  на ≥70% общих букв.

Провал: rho < 0,1 → подписи не имена (или сокращены до неузнаваемости);
у пар источников <5 общих букв или совпадение ≤50% → общего кода нет.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from scripts.lib.core import target as T

REPO = Path(__file__).resolve().parents[4]
IDS = REPO / "data/external/plant_identifications.tsv"
LABELS = REPO / "data/images/labels.tsv"
MERGED = REPO / "data/external/merged_identifications.tsv"
SHUFFLES = 2000
SEED = 17


def pairs() -> list[tuple[str, str]]:
    """(глифовая подпись, название) по всем страницам с идентификациями."""
    source = MERGED if MERGED.exists() else IDS
    ids = list(csv.DictReader(source.open(encoding="utf-8"), delimiter="\t"))
    by_page: dict[str, list[str]] = defaultdict(list)
    for row in csv.DictReader(LABELS.open(encoding="utf-8"), delimiter="\t"):
        by_page[row["page"]].append(row["label"])
    out: list[tuple[str, str]] = []
    for row in ids:
        taxon = (row.get("taxon") or "").strip()
        folklore = (row.get("folio") or "").strip()
        if not taxon or folklore not in by_page:
            continue
        name = taxon.split()[0]
        if not name.isalpha():
            continue
        for label in by_page[folklore]:
            if label and glyph_len(label) > 0:
                out.append((label, name))
    return out


def glyphs(label: str) -> list[str]:
    return list(T.to_glyphs(" ".join(label.split())))


def glyph_len(label: str) -> int:
    return len(glyphs(label))


def rank(xs: list[float]) -> np.ndarray:
    order = np.argsort(np.asarray(xs), kind="stable")
    ranks = np.empty(len(xs))
    ranks[order] = np.arange(len(xs))
    for value in set(xs):
        idx = [i for i, x in enumerate(xs) if x == value]
        ranks[idx] = np.mean([ranks[i] for i in idx])
    return ranks


def spearman(a: list[int], b: list[int]) -> float:
    ra, rb = rank([float(x) for x in a]), rank([float(x) for x in b])
    ra -= ra.mean()
    rb -= rb.mean()
    return float((ra * rb).sum() / np.sqrt((ra * ra).sum() * (rb * rb).sum()))


def table(pairs_: list[tuple[str, str]]) -> dict[str, str]:
    """Буква названия → глиф по парам равной длины."""
    mapping: dict[str, str] = {}
    for label, name in pairs_:
        glyph = glyphs(label)
        if len(glyph) != len(name):
            continue
        for letter, sign in zip(name.lower(), glyph, strict=True):
            mapping.setdefault(letter, sign)
    return mapping


def sources() -> dict[str, list[tuple[str, str]]]:
    merged = MERGED if MERGED.exists() else IDS
    ids = list(csv.DictReader(merged.open(encoding="utf-8"), delimiter="\t"))
    by_page: dict[str, list[str]] = defaultdict(list)
    for row in csv.DictReader(LABELS.open(encoding="utf-8"), delimiter="\t"):
        by_page[row["page"]].append(row["label"])
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for row in ids:
        name = (row.get("taxon") or "").split()
        folklore = (row.get("folio") or "").strip()
        if not name or not folklore or folklore not in by_page:
            continue
        for label in by_page[folklore]:
            out[row["source"]].append((label, name[0]))
    return dict(out)


def main() -> None:
    ps = pairs()
    labels = [glyph_len(l) for l, _ in ps]
    names = [len(n) for _, n in ps]
    rho = spearman(labels, names)
    rng = np.random.default_rng(SEED)
    null = []
    for _ in range(SHUFFLES):
        perm = rng.permutation(len(names))
        null.append(spearman(labels, [names[i] for i in perm]))
    p = (sum(1 for x in null if abs(x) >= abs(rho)) + 1) / (SHUFFLES + 1)
    print(f"пар: {len(ps)}; rho={rho:+.3f}; p={p:.4f}; null 95% |rho|<={np.quantile(np.abs(null), 0.95):.3f}")

    tables = {name: table(rows) for name, rows in sources().items()}
    keys = sorted(tables)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = tables[keys[i]], tables[keys[j]]
            shared = set(a) & set(b)
            agree = sum(1 for k in shared if a[k] == b[k])
            print(f"{keys[i][:20]} vs {keys[j][:20]}: общих букв {len(shared)}, "
                  f"согласны {agree}/{len(shared)}")
    print("таблицы:", {k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
