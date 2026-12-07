"""Генератор на слоговых таблицах: слово — цепочка слогов по разрешённым парам.

Таблицы четырёх видов: с чего слово начинается, чем кончается, какие слоги
внутри переходят друг в друга и какие — на стыке слов. Это в разы меньше
полного квадрата (1 653 внутренних пар из 4 900), и, в отличие от буквенной
таблицы, слоговый стык одновременно широкий и перекошенный.

Диалекты не смешиваются: у A и B свои таблицы (`--hand`).
"""

import argparse
import collections
import itertools
import random

from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.text import syllables as S

from . import dialect_bands as DB
from .encoder import hand_tokens

LEAK = 0.4  # доля слов, где первая пара не берётся из стыковой таблицы
CHAINS = 0.7  # доля составленных цепочек; остальное — настоящие слова с этим началом

# калибровка по диалектам: у A стык слабее, у B — сильнее;
# shorten — доля слов, у которых длина берётся на слог меньше
DIALECT = {"A": (0.40, 0.85, 0.00), "B": (0.20, 0.85, 0.15)}


class Tables:
    """Счётчики четырёх таблиц и репертуар слов диалекта."""

    def __init__(self, words: list[str], min_pairs: int = 1) -> None:
        units = S.learned_units()
        self.first = collections.Counter()
        self.last = collections.Counter()
        self.inner = collections.Counter()
        self.bound = collections.Counter()
        self.lens = collections.Counter()
        self.words = collections.Counter()
        self.by_start = collections.defaultdict(collections.Counter)
        seqs = []
        for w in words:
            parts = S.decompose(w, units)
            if not parts or "".join(parts) != w:
                continue
            seqs.append(parts)
            self.words[w] += 1
            self.by_start[parts[0]][w] += 1
            self.first[parts[0]] += 1
            self.last[parts[-1]] += 1
            self.lens[len(parts)] += 1
            for a, b in itertools.pairwise(parts):
                self.inner[(a, b)] += 1
        for a, b in itertools.pairwise(seqs):
            self.bound[(a[-1], b[0])] += 1
        if min_pairs > 1:
            self.inner = collections.Counter({k: n for k, n in self.inner.items() if n >= min_pairs})


def pick(counter, rng):
    """Случайный ключ по весам."""
    items = list(counter.items())
    r = rng.randrange(sum(counter.values()))
    for key, n in items:
        r -= n
        if r < 0:
            return key
    return items[-1][0]


def row(counter, key):
    """Строка таблицы: что может идти после `key`."""
    return {b: n for (a, b), n in counter.items() if a == key}


def sample(tables: Tables, count: int, seed: int = 1, leak: float = LEAK, chains: float = CHAINS, shorten: float = 0.0) -> list[str]:
    """Поток слов: стык из таблицы, внутри — цепочки слогов."""
    rng = random.Random(seed)
    out = []
    prev = None
    for _ in range(count):
        if prev is None or rng.random() < leak:
            unit = pick(tables.first, rng)
        else:
            table = row(tables.bound, prev)
            unit = pick(table, rng) if table else pick(tables.first, rng)
        if rng.random() >= chains and tables.by_start.get(unit):
            word = pick(tables.by_start[unit], rng)
            parts = S.decompose(word, S.learned_units())
            prev = parts[-1] if parts else None
            out.append(word)
            continue
        size = pick(tables.lens, rng)
        if rng.random() < shorten:
            size = max(1, size - 1)
        parts = [unit]
        for _ in range(size - 1):
            table = row(tables.inner, parts[-1])
            if not table:
                break
            parts.append(pick(table, rng))
        prev = parts[-1]
        out.append("".join(parts))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hand", choices=("A", "B"), default=None)
    ap.add_argument("--count", type=int, default=None, help="по умолчанию — объём слоя, как в каноне")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--leak", type=float, default=None)
    ap.add_argument("--chains", type=float, default=None)
    ap.add_argument("--min-pairs", type=int, default=1, help="отсев внутренних пар реже этого")
    ap.add_argument("--shorten", type=float, default=None, help="доля укороченных слов")
    args = ap.parse_args(argv)

    words = hand_tokens(args.hand)
    lines = DB.load_lines()
    part = [ln for ln in lines if args.hand is None or ln["currier"] == args.hand]
    real = M.metrics([tok for ln in part for tok in ln["toks"]])
    by_section: dict[str, list[str]] = {}
    for ln in part:
        by_section.setdefault(ln["section"], []).extend(ln["toks"])
    band = DB.corridor(by_section)
    leak, chains, shorten = DIALECT.get(args.hand or "", (LEAK, CHAINS, 0.0))
    leak = args.leak if args.leak is not None else leak
    chains = args.chains if args.chains is not None else chains
    shorten = args.shorten if args.shorten is not None else shorten
    tables = Tables(words, args.min_pairs)
    count = args.count if args.count is not None else sum(len(ln["toks"]) for ln in part)
    gen = M.metrics([T.to_glyphs(w) for w in sample(tables, count, args.seed, leak, chains, shorten)])
    hits = [k for k in DB.KEYS if k in band and band[k]["lo"] <= gen[k] <= band[k]["hi"]]
    print(f"слой {args.hand or 'A+B'}: слов {len(words)}, внутренних пар {len(tables.inner)}, стыковых {len(tables.bound)}, leak {leak}, chains {chains}, shorten {shorten}")
    print(f"  {len(hits)}/{len(band)} по коридору слоя {hits}")
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        cor = band.get(k)
        if not cor:
            marker = ""
        elif cor["lo"] <= gen[k] <= cor["hi"]:
            marker = " в коридоре слоя"
        else:
            marker = f" (коридор {cor['lo']:.2f}..{cor['hi']:.2f})"
        print(f"  {k:8s} {gen[k]:8.3f}  настоящее {real[k]:8.3f}{marker}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
