"""Таблица переходов и сборка слов: порядок 0/1, k/t-буфер, контроли."""
from __future__ import annotations

import collections
import itertools
import random
from dataclasses import dataclass

from .config import END, VOWELS, Config
from .inventory import _training


@dataclass(frozen=True)
class Word:
    """Слово как последовательность частей; `(k)`/`(t)` остаются в `parts`."""
    parts: tuple[str, ...]

    @property
    def text(self):
        """Написание: буферы без скобок, как в корпусе."""
        return "".join(p.replace("(", "").replace(")", "") for p in self.parts)

    @property
    def reading(self):
        """Чтение: слоги без буферов, в том числе вписанных внутрь слога."""
        out = (p.replace("(k)", "").replace("(t)", "") for p in self.parts)
        return tuple(p for p in out if p)

    @property
    def split(self):
        return "·".join(self.parts)

    @property
    def reading_split(self):
        return "·".join(self.reading)


@dataclass
class Table:
    trans: dict
    start: collections.Counter
    end: collections.Counter
    lengths: collections.Counter
    first: collections.Counter
    middle: collections.Counter
    last: collections.Counter


def _table(cfg, training, rng):
    trans = collections.defaultdict(collections.Counter)
    start, end = collections.Counter(), collections.Counter()
    lengths = collections.Counter()
    first, middle, last = (collections.Counter() for _ in range(3))
    for t in training:
        seq = list(t.units)
        if cfg.control == "shuffle":
            rng.shuffle(seq)
        w = t.weight
        start[seq[0]] += w
        end[seq[-1]] += w
        lengths[len(seq)] += w
        first[seq[0]] += w
        last[seq[-1]] += w
        for u in seq[1:-1]:
            middle[u] += w
        for a, b in itertools.pairwise(seq):
            trans[a][b] += w
        trans[seq[-1]][END] += w
    return Table(trans, start, end, lengths, first, middle, last)


def _pick(counter, rng):
    if not counter:
        raise ValueError("пустой инвентарь: нет обучающих слов")
    keys = list(counter)
    return rng.choices(keys, weights=[counter[k] for k in keys], k=1)[0]


def _draw_length(cfg, lengths, rng):
    lo, hi = cfg.length
    allowed = {n: w for n, w in lengths.items() if lo <= n <= hi}
    if not allowed:
        return rng.randint(lo, hi)
    keys = list(allowed)
    return rng.choices(keys, weights=[allowed[k] for k in keys], k=1)[0]


def _sample_positions(cfg, table, rng):
    """Порядок 0: длина и слог на каждой позиции, без переходов."""
    n = _draw_length(cfg, table.lengths, rng)
    if n <= 1:
        return [_pick(table.first or table.last, rng)]
    seq = [_pick(table.first, rng)]
    for _ in range(n - 2):
        seq.append(_pick(table.middle or table.first or table.last, rng))
    seq.append(_pick(table.last, rng))
    return seq


def _sample_chain(cfg, table, rng):
    """Порядок 1: шаг по таблице переходов, конец — END или предел длины."""
    lo, hi = cfg.length
    if not table.start:
        raise ValueError("нет обучающих слов")
    for _ in range(500):
        seq = [_pick(table.start, rng)]
        while len(seq) < hi:
            row = dict(table.trans.get(seq[-1], {}))
            if len(seq) >= lo:
                stop = row.pop(END, 0)
            else:
                row.pop(END, None)
                stop = 0
            total = sum(row.values()) + stop
            if total <= 0:
                break
            r = rng.random() * total
            if r < stop:
                break
            for unit, w in row.items():
                r -= w
                if r <= 0:
                    seq.append(unit)
                    break
        if lo <= len(seq) <= hi:
            return seq
    return _fallback(cfg, table, rng)


def _fallback(cfg, table, rng):
    """Если цепочка не попала в длину — собрать её по позициям."""
    lo, hi = cfg.length
    n = max(lo, min(hi, _draw_length(cfg, table.lengths, rng)))
    if n <= 1:
        return [_pick(table.first or table.last, rng)]
    seq = [_pick(table.first, rng)]
    for _ in range(n - 2):
        seq.append(_pick(table.middle or table.first or table.last, rng))
    seq.append(_pick(table.last, rng))
    return seq


def _junction(prev, cur):
    """Стык, на котором в рукописи встречается (k)/(t)."""
    return prev.endswith("o") and (cur[0] in VOWELS or cur.startswith(("ch", "sh")))


def _bufferize(units, cfg, rng):
    """Вставить (k)/(t) на подходящий стык с вероятностью `buffer`."""
    if cfg.buffer <= 0 or not units:
        return tuple(units)
    out = [units[0]]
    for prev, cur in itertools.pairwise(units):
        if _junction(prev, cur) and rng.random() < cfg.buffer:
            out.append("(k)" if rng.random() < cfg.kt else "(t)")
        out.append(cur)
    return tuple(out)


def generate(cfg=None):
    """Выборка слов по `Config`. Один и тот же seed даёт тот же результат."""
    cfg = cfg or Config()
    training = _training(cfg)
    rng = random.Random(cfg.seed)
    if cfg.control == "uniform":
        return _uniform(cfg, training, rng)
    table = _table(cfg, training, rng)
    out = []
    for _ in range(cfg.count):
        units = (_sample_positions(cfg, table, rng) if cfg.order == 0
                 else _sample_chain(cfg, table, rng))
        parts = (_bufferize(units, cfg, rng) if cfg.control == "none"
                 else tuple(units))
        out.append(Word(parts))
    return out


def _uniform(cfg, training, rng):
    """Контроль: слоги равномерно из инвентаря, порядок не учится."""
    units = sorted({u for t in training for u in t.units})
    lengths = collections.Counter(len(t.units) for t in training)
    out = []
    for _ in range(cfg.count):
        n = _draw_length(cfg, lengths, rng)
        out.append(Word(tuple(rng.choice(units) for _ in range(n))))
    return out
