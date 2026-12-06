"""Нулевые модели для `внутри`: какую часть связи букв даёт инвентарь, а какую — строй.

Четыре контроля к ADR-0020, по 30 000 слов, глифы, seed 1:

    uniform   равномерная выборка из слогового инвентаря рукописи (порядок и частоты
              слогов не сохраняются;
    shuffle   слоги каждого обучающего слова перемешаны, частоты сохранены;
    bigram    цепь «слог → следующий слог», выученная на 237 чтениях разбора;
    skeleton  чередование согласная/гласная с длинами слов как в рукописи; буквы
              берутся из маргиналов рукописи по чётности позиции — ни одной
              настоящей пары «буква → буква» не сохраняется.

    ./run -m scripts.experiments.nulls.within_nulls

Запись: results/mechanisms/generators/syllables/within_nulls.md.
"""
import collections
import itertools
import os
import random

from scripts import REPO
from scripts.lib.core import canon
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.mechanisms.generators.syllables import Config, generate, readings

COUNT = 30_000
SEED = 1
NAME = "within_nulls"


def glyph(word):
    return "".join(T.to_glyphs(word))


def uniform_words():
    return [w.text for w in generate(Config(model="learned", control="uniform",
                                            buffer=0.0, count=COUNT, seed=SEED))]


def shuffle_words():
    return [w.text for w in generate(Config(model="learned", control="shuffle",
                                            buffer=0.0, count=COUNT, seed=SEED))]


def bigram_words():
    """Цепь по слогам: P(следующий | текущий) из 237 чтений, плюс конец слова."""
    rows = readings()
    seqs = [[glyph(u) for u in r.units] for r in rows if r.units]
    rng = random.Random(SEED)
    start = collections.Counter(s[0] for s in seqs)
    table = collections.defaultdict(collections.Counter)
    end = collections.Counter()
    for s in seqs:
        for a, b in itertools.pairwise(s):
            table[a][b] += 1
        end[s[-1]] += 1
    lengths = [len(s) for s in seqs]
    out = []
    for _ in range(COUNT):
        n = rng.choice(lengths)
        first = rng.choices(list(start), [start[k] for k in start])[0]
        parts = [first]
        while len(parts) < n:
            row = table.get(parts[-1])
            if not row or rng.random() < 0.10:
                cur = rng.choices(list(start), [start[k] for k in start])[0]
            else:
                cur = rng.choices(list(row), [row[k] for k in row])[0]
            parts.append(cur)
        out.append("".join(parts))
    return out


def skeleton_words():
    """C/V-скелет: длины слов и маргиналы букв по чётности позиции, без пар."""
    words = [glyph(w) for w in corpus.manuscript()]
    rng = random.Random(SEED)
    even, odd = collections.Counter(), collections.Counter()
    for w in words:
        for i, ch in enumerate(w):
            (even if i % 2 == 0 else odd)[ch] += 1
    e, o = list(even), list(odd)
    ew = [even[k] for k in e]
    ow = [odd[k] for k in o]
    lengths = [len(w) for w in words]
    out = []
    for _ in range(COUNT):
        n = rng.choice(lengths)
        out.append("".join(rng.choices(e if i % 2 == 0 else o,
                                       ew if i % 2 == 0 else ow)[0] for i in range(n)))
    return out


def in_core(m):
    return sum(1 for k in canon.CORE_BAND
               if canon.CORE_BAND[k][0] <= m[k] <= canon.CORE_BAND[k][1])


def main():
    controls = [("равномерные слоги", uniform_words()),
                ("перемешанные слоги", shuffle_words()),
                ("слоговая биграмма", bigram_words()),
                ("скелет C/V", skeleton_words())]
    rows = []
    for name, words in controls:
        m = M.metrics(words)
        rows.append((name, m, in_core(m)))
        print(f"\n{name}: пример — {' '.join(words[:8])}")
        print("  " + ", ".join(f"{k} {m[k]:.3f}" for k in
                               ("types", "hapax", "length", "h2", "succ", "top10",
                                "within", "boundary")))
    print("\nядро:", f"{in_core(M.metrics([w.text for w in generate(Config(count=COUNT))]))}"
          " (генератор 237 чтений, для сравнения)")
    print("запись:", os.path.join(REPO, "results", "mechanisms", "within_nulls.md"))


if __name__ == "__main__":
    main()
