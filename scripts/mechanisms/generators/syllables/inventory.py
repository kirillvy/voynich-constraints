"""Инвентарь: чтения, части словаря, колесо и обучающие слова с весами.

Единицы берутся из трёх источников (`Config.model`): чтения
`data/annotations/decompositions.tsv`, части `data/annotations/vocabulary.tsv`
или колесо `scripts/lib/text/inventory.py`. Вес статьи — частота типа в
рукописи (`weights="tokens"`) или 1 (`weights="types"`).
"""
from __future__ import annotations

import collections
import csv
import functools
import itertools
import re
from dataclasses import dataclass, replace

from scripts.lib.out import corpus
from scripts.lib.text import inventory

from .config import BUFFERS


@dataclass(frozen=True)
class Training:
    """Одно обучающее слово: слоги, стыки с буфером, тип и вес."""
    units: tuple[str, ...]
    buffers: frozenset[int]
    type: str | None
    weight: int = 1


def _rows(name):
    with open(corpus.path(name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _parse(segs):
    """Сегменты разбора → (единицы, стыки с буфером).

    Буфер бывает отдельным сегментом (`qo·(k)·a`), вписанным внутрь слога
    (`e(k)y` — чтение `ey`, один слог) или в начале слова (`(k)·y`). В
    единицы он не попадает; стык — только между двумя единицами, поэтому
    буфер в начале или в конце опускается.
    """
    units, points = [], []
    for seg in segs:
        if seg in BUFFERS:
            points.append(len(units))
            continue
        inner = re.sub(r"\([kt]\)", "", seg)
        if inner:
            units.append(inner)
    buffers = frozenset(p - 1 for p in points if 1 <= p <= len(units) - 1)
    return tuple(units), buffers


def readings(name="decompositions.tsv"):
    """Чтения: `qo·(k)·a·iin` → units=(qo, a, iin), buffers={0}."""
    out = []
    for row in _rows(name):
        typ = (row.get("type") or "").strip().lower()
        segs = [s.strip().lower() for s in (row.get("decomposition") or "").split("·")]
        units, buffers = _parse(segs)
        if units:
            out.append(Training(units, buffers, typ or None))
    return out


def articles(name="vocabulary.tsv"):
    """Части словаря: prefix/core/ending как единицы (пустые поля опущены)."""
    out = []
    for row in _rows(name):
        typ = (row.get("type") or "").strip().lower()
        units = tuple((row.get(k) or "").strip().lower()
                      for k in ("prefix", "core", "ending"))
        units = tuple(u for u in units if u)
        if units:
            out.append(Training(units, frozenset(), typ or None))
    return out


def wheel():
    """Стартовый запас колеса: все сочетания PRE × CORE × SUF."""
    out = []
    for p, c, s in itertools.product(inventory.PRE_WHEEL,
                                     inventory.CORE_WHEEL,
                                     inventory.SUF_WHEEL):
        units = tuple(u for u in (p, c, s) if u)
        if units:
            out.append(Training(units, frozenset(), None))
    return out


@functools.lru_cache(maxsize=1)
def _frequencies():
    """Частота типа в рукописи — вес статьи при weights="tokens"."""
    return collections.Counter(corpus.manuscript())


def _training(cfg):
    if cfg.model == "decompositions":
        items = readings()
    elif cfg.model == "vocabulary":
        items = articles()
    else:
        items = wheel()
    if cfg.weights == "types":
        return [replace(t, weight=1) for t in items]
    freq = _frequencies()
    return [replace(t, weight=max(1, freq.get(t.type or "", 1))) for t in items]
