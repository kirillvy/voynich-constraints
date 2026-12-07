"""Кодировщик: произвольный текст → войничеподобный поток и обратно.

Текст едет не в буквах, а в битах, которые читает арифметический декодер:
символы (слоги) порождаются ровно по модели рукописи, а последовательность
символов — это код сжатия исходного текста под эту модель. Поэтому поток
распределён так же, как свободный генератор, и при этом однозначно несёт
исходный текст: арифметическое кодирование обратимо.

Модель — слоги ручных чтений: частоты, переходы слог → слог, длина слова
и начало слова после предыдущего. О кодируемом тексте она не знает.
"""
from __future__ import annotations

import argparse
import collections
import itertools
import sys
import zlib
from dataclasses import dataclass

from scripts.lib.text import syllables as LIB
from scripts.mechanisms.generators.syllables import inventory as INV

TOP = 1 << 32
HALF = TOP >> 1
Q1 = TOP >> 2
Q3 = Q1 * 3


class Encoder:
    """Символы с кумулятивными частотами → биты (обратимо)."""

    def __init__(self) -> None:
        self.low = 0
        self.high = TOP - 1
        self.pending = 0
        self.bits: list[int] = []

    def _emit(self, bit: int) -> None:
        self.bits.append(bit)
        while self.pending:
            self.bits.append(1 - bit)
            self.pending -= 1

    def encode(self, low: int, high: int, total: int) -> None:
        rng = self.high - self.low + 1
        self.high = self.low + (rng * high) // total - 1
        self.low = self.low + (rng * low) // total
        while True:
            if self.high < HALF:
                self._emit(0)
            elif self.low >= HALF:
                self._emit(1)
                self.low -= HALF
                self.high -= HALF
            elif self.low >= Q1 and self.high < Q3:
                self.pending += 1
                self.low -= Q1
                self.high -= Q1
            else:
                return
            self.low <<= 1
            self.high = (self.high << 1) + 1

    def finish(self) -> list[int]:
        self.pending += 1
        self._emit(0 if self.low < Q1 else 1)
        return self.bits


class Decoder:
    """Биты исходника → символы по модели (обратная операция)."""

    def __init__(self, bits: list[int]) -> None:
        self.bits = bits
        self.pos = 0
        self.low = 0
        self.high = TOP - 1
        self.code = 0
        for _ in range(32):
            self.code = (self.code << 1) | self._bit()

    def _bit(self) -> int:
        bit = self.bits[self.pos] if self.pos < len(self.bits) else 0
        self.pos += 1
        return bit

    def value(self, total: int) -> int:
        rng = self.high - self.low + 1
        return ((self.code - self.low + 1) * total - 1) // rng

    def update(self, low: int, high: int, total: int) -> None:
        rng = self.high - self.low + 1
        self.high = self.low + (rng * high) // total - 1
        self.low = self.low + (rng * low) // total
        while True:
            if self.high < HALF:
                pass
            elif self.low >= HALF:
                self.low -= HALF
                self.high -= HALF
                self.code -= HALF
            elif self.low >= Q1 and self.high < Q3:
                self.low -= Q1
                self.high -= Q1
                self.code -= Q1
            else:
                return
            self.low <<= 1
            self.high = (self.high << 1) + 1
            self.code = (self.code << 1) | self._bit()


@dataclass
class Table:
    """Кумулятивные частоты одного контекста."""

    symbols: list[str]
    cum: list[int]

    @property
    def total(self) -> int:
        return self.cum[-1]

    def pick(self, value: int) -> str:
        lo, hi = 0, len(self.cum) - 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if value < self.cum[mid]:
                hi = mid
            else:
                lo = mid
        return self.symbols[lo]

    def interval(self, symbol: str) -> tuple[int, int]:
        i = self.symbols.index(symbol)
        return self.cum[i], self.cum[i + 1]


def _table(counts: collections.Counter[str]) -> Table:
    symbols = sorted(counts)
    cum = [0]
    for s in symbols:
        cum.append(cum[-1] + counts[s])
    return Table(symbols, cum)


def _width(table: Table, i: int) -> int:
    return table.cum[i + 1] - table.cum[i]


def _rank(table: Table) -> list[int]:
    """Индексы символов по убыванию частоты (для пары «0/1»)."""
    return sorted(range(len(table.symbols)), key=lambda i: (-_width(table, i), table.symbols[i]))


@dataclass
class Model:
    """Слоги, переходы, длины слов и начало слова после предыдущего."""

    starts: Table
    trans: dict[str, Table]
    after: dict[str, Table]
    letters: dict[str, Table]
    lengths: Table
    digits: Table
    words: Table
    by_letter: dict[str, Table]
    letter_after: dict[str, Table]


def _digits() -> Table:
    return _table(collections.Counter({d: 1 for d in "0123456789"}))


def load(name="decompositions.tsv") -> Model:
    """Модель по ручным чтениям + цепочке рукописи (для начала слова)."""
    starts: collections.Counter[str] = collections.Counter()
    trans: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    lengths: collections.Counter[str] = collections.Counter()
    readings_list = INV.readings(name)
    for r in readings_list:
        starts[r.units[0]] += 1
        lengths[str(len(r.units))] += 1
        for a, b in zip(r.units, r.units[1:]):
            trans[a][b] += 1
    manual = sorted({u for r in readings_list for u in r.units})
    after: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    prev_final = None
    letters: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    prev_letter = None
    for words in LIB.load_manuscript().values():
        for word in words:
            seg = LIB.decompose(word, manual)
            if not seg:
                continue
            if prev_final is not None:
                after[prev_final][seg[0]] += 1
            if prev_letter is not None:
                letters[prev_letter][seg[0]] += 1
            prev_final = seg[-1]
            prev_letter = seg[-1][-1]
    starts_table = _table(starts)
    st_sum = max(1, starts_table.total)
    mixed = {}
    for key, row in after.items():
        r = dict(row)
        w = 0.15 * sum(r.values()) / st_sum
        for sym, n in starts.items():
            r[sym] = r.get(sym, 0) + max(1, int(n * w))
        mixed[key] = _table(collections.Counter(r))
    all_words = collections.Counter()
    word_letter: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    letter_counts: collections.defaultdict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter
    )
    prev_word_letter = None
    for words in LIB.load_manuscript().values():
        for word in words:
            all_words[word] += 1
            word_letter[word[0]][word] += 1
            if prev_word_letter is not None:
                letter_counts[prev_word_letter][word[0]] += 1
            prev_word_letter = word[-1]
    return Model(
        starts=starts_table,
        trans={a: _table(row) for a, row in trans.items()},
        after=mixed,
        letters={a: _table(row) for a, row in letters.items()},
        lengths=_table(lengths),
        digits=_digits(),
        words=_table(all_words),
        by_letter={k: _table(v) for k, v in word_letter.items()},
        letter_after={k: _table(v) for k, v in letter_counts.items()},
    )


def _context(model: Model, prev: str, first: bool) -> Table:
    if first:
        return model.after.get(prev) or model.starts
    return model.trans.get(prev) or model.starts


def _bits_of(data: bytes) -> list[int]:
    return [int(b) for b in "".join(f"{x:08b}" for x in data)]


def _bytes_of(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits) - 7, 8):
        out.append(int("".join(map(str, bits[i:i + 8])), 2))
    return bytes(out)


def _pair(table: Table, threshold: float) -> tuple[str, str] | None:
    """Два самых частых продолжения, если второе >= threshold от первого."""
    rank = _rank(table)
    if len(rank) < 2:
        return None
    w1, w2 = _width(table, rank[0]), _width(table, rank[1])
    if w1 <= 0 or w2 / w1 < threshold:
        return None
    return table.symbols[rank[0]], table.symbols[rank[1]]


def _sample(table: Table, rng) -> str:
    total = table.total
    x = rng.randrange(total)
    i = 0
    while table.cum[i + 1] <= x:
        i += 1
    return table.symbols[i]


def _kind_pair() -> tuple[str, str]:
    return "T", "G"


def encode(
    text: str,
    model: Model,
    threshold: float = 0.9,
    seed: int = 1,
    share: float = 0.5,
    zeros: float = 0.0,
    defects: float = 0.0,
    rare_end: float = 0.0,
    entropy: float = 0.0,
) -> str:
    """Текст → слова; биты едут в выборе «первый/второй» там, где модель не решила.

    Слова двух слоёв: табличные (без `·`) и собранные из слогов (с `·`).
    `share` — доля слоговых слов; слой виден по `·`, поэтому бита не стоит.
    """
    import random
    rng = random.Random(seed)
    raw = text.encode("utf-8")
    bits = _bits_of(len(raw).to_bytes(4, "big") + raw)
    pos = 0
    out: list[str] = []
    prev = None
    while pos < len(bits):
        kind = "G" if rng.random() < share else "T"
        if kind == "T":
            lt = model.letter_after.get(prev[-1:] if prev else "", model.starts)
            if _coin(prev or "", entropy):
                lt = _flat(model)
            letter = _sample(lt, rng)[:1]
            wt = model.by_letter.get(letter) or model.words
            pair = _pair(wt, threshold) if pos < len(bits) else None
            if pair is not None:
                w = pair[bits[pos]]
                pos += 1
            else:
                w = _sample(wt, rng)
            token = _spoil(w, rng) if defects and rng.random() < defects else w
            out.append(token)
            chance = zeros
            if zeros:
                chance *= min(1.0, (_pdf_value(model.words, token) / 0.03) ** 0.5)
            if zeros and rng.random() < min(1.0, chance):
                out.append(_zero(token, rng) + "'")
            prev = w[-1:]
            continue
        size = int(model.lengths.pick(rng.randrange(model.lengths.total)))
        units: list[str] = []
        first = True
        for _ in range(size):
            table = _context(model, prev or "", first)
            if _coin(prev or "", entropy):
                table = _flat(model)
            pair = _pair(table, threshold) if pos < len(bits) else None
            if pair is not None:
                u = pair[bits[pos]]
                pos += 1
            else:
                u = _sample(table, rng)
            units.append(u)
            prev = u
            first = False
        if rare_end and rng.random() < rare_end:
            units[-1] = _sample(_rare_table(model), rng)
        word = "·".join(units) + ("·" if len(units) == 1 else "")
        token = _spoil(word, rng) if defects and rng.random() < defects else word
        out.append(token)
        if zeros and rng.random() < zeros:
            out.append(_zero(token, rng) + "'")
    return " ".join(out)


def decode(stream: str, model: Model, threshold: float = 0.9, entropy: float = 0.0) -> bytes:
    """Слова → биты; `·` отличает собранное слово от табличного."""
    bits: list[str] = []
    prev = None
    for word in stream.split():
        if word.endswith("'"):
            continue
        if "·" not in word:
            wt = model.by_letter.get(word[0]) or model.words
            pair = _pair(wt, threshold)
            if pair is not None:
                bits.append("1" if word == pair[1] else "0")
            prev = word[-1:]
            continue
        units = [u for u in word.split("·") if u]
        first = True
        for u in units:
            table = _context(model, prev or "", first)
            if _coin(prev or "", entropy):
                table = _flat(model)
            pair = _pair(table, threshold)
            if pair is not None:
                bits.append("1" if u == pair[1] else "0")
            prev = u
            first = False
    raw = _bytes_of([int(b) for b in bits])
    size = int.from_bytes(raw[:4], "big")
    return raw[4:4 + size]


def render(stream: str) -> str:
    """Поток без разделителей слогов: так он «выглядит как рукопись»."""
    return stream.replace("·", "")


def hand_tokens(hand: str | None = None, section: str | None = None) -> list[str]:
    """Слова слоя: рука и/или раздел; None — все."""
    import json

    from scripts.lib.out import corpus

    out: list[str] = []
    with open(corpus.path(corpus.EVA_LINES), encoding="utf-8") as f:
        for raw in f:
            r = json.loads(raw)
            if r.get("line_type") != "paragraph":
                continue
            if hand is not None and r.get("currier_language") != hand:
                continue
            if section is not None and r.get("section") != section:
                continue
            out.extend(t for t in r["text_clean"].split(".") if t)
    return out


def load_hand(hand: str, name: str = "decompositions.tsv") -> Model:
    """Модель одной руки: слоги, переходы, концы, таблица слов — только её."""
    return load_stratum(hand=hand, name=name)


def load_stratum(
    hand: str | None = None,
    section: str | None = None,
    name: str = "decompositions.tsv",
) -> Model:
    """Модель слоя «раздел × рука»: таблицы только из его слов."""
    readings_list = INV.readings(name)
    manual = sorted({u for r in readings_list for u in r.units})
    starts: collections.Counter[str] = collections.Counter()
    trans: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    lengths: collections.Counter[str] = collections.Counter()
    after: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    words: collections.Counter[str] = collections.Counter()
    word_letter: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    letter_counts: collections.defaultdict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter
    )
    prev_final = None
    prev_letter = None
    for word in hand_tokens(hand, section):
        seg = LIB.decompose(word, manual)
        if not seg:
            continue
        words[word] += 1
        word_letter[word[0]][word] += 1
        if prev_letter is not None:
            letter_counts[prev_letter][word[0]] += 1
        prev_letter = word[-1]
        starts[seg[0]] += 1
        lengths[str(len(seg))] += 1
        for a, b in itertools.pairwise(seg):
            trans[a][b] += 1
        if prev_final is not None:
            after[prev_final][seg[0]] += 1
        prev_final = seg[-1]
    return Model(
        starts=_table(starts),
        trans={a: _table(row) for a, row in trans.items()},
        after={a: _table(row) for a, row in after.items()},
        letters={},
        lengths=_table(lengths),
        digits=_digits(),
        words=_table(words),
        by_letter={k: _table(v) for k, v in word_letter.items()},
        letter_after={k: _table(v) for k, v in letter_counts.items()},
    )


FLAT = 0.0


def _flat(model: Model) -> Table:
    """Стёртое распределение стартов: редкие продолжения почти равновероятны."""
    return _reweight(model.starts, FLAT)


def _coin(prev: str, entropy: float) -> bool:
    """Детерминированная монета «мимо таблицы» по предыдущей единице.

    Обе стороны видят одно и то же слово, поэтому решение восстанавливается
    без бита: crc32(prev) сравним с порогом.
    """
    if not entropy:
        return False
    return zlib.crc32(prev.encode("utf-8")) % 1000 < int(entropy * 1000)


def _rare_table(model: Model) -> Table:
    """Пул слогов с весами, обратными частоте: редкие концовки слов."""
    cached = model.__dict__.get("_rare")
    if cached is not None:
        return cached
    t = model.starts
    pdf = {}
    prev = 0
    for sym, cum in zip(t.symbols, t.cum):
        pdf[sym] = (cum - prev) / t.cum[-1]
        prev = cum
    units = set(t.symbols)
    for t in model.trans.values():
        units.update(t.symbols)
    weights = {u: max(1, int(1000.0 / (1.0 + pdf.get(u, 0.0) * 2000.0))) for u in units}
    table = _table(collections.Counter(weights))
    model.__dict__["_rare"] = table
    return table


def _pdf_value(table: Table, symbol: str) -> float:
    idx = table.symbols.index(symbol) if symbol in table.symbols else -1
    if idx < 0:
        return 0.0
    lo = table.cum[idx - 1] if idx else 0
    return (table.cum[idx] - lo) / table.cum[-1]


def _zero(word: str, rng) -> str:
    """Вставить нулевой знак (k или t) в настоящее слово — так рождается редкая форма."""
    if not word:
        return "k"
    pos = [i for i, ch in enumerate(word) if ch in "aeiouy"]
    if pos:
        i = rng.choice(pos) + 1
    else:
        i = rng.randrange(len(word) + 1)
    letter = "k" if rng.random() < 0.65 else "t"
    return word[:i] + letter + word[i:]


def _spoil(word: str, rng) -> str:
    """Испортить слово молча: дефект, который мы не узнаём, — без метки.

    Дефект — не обязательно лишний знак: знак может потеряться (qo → q),
    замениться или удвоиться. Позиция любая, последствия неизвестны.
    """
    letters = "aeiouycktlrshnpd"
    if not word:
        return rng.choice(letters)
    i = rng.randrange(len(word))
    kind = rng.random()
    if kind < 0.45 and len(word) > 1:
        return word[:i] + word[i + 1 :]
    if kind < 0.8:
        return word[:i] + rng.choice(letters) + word[i + 1 :]
    return word[:i] + word[i] + word[i:]


def _invent(model: Model, rng) -> str:
    """Редкое слово из слогового запаса модели: правдоподобная, но новая форма."""
    pool = [u for u in model.trans if u and "k" not in u or u in ("k",)]
    if not pool:
        return "y"
    size = rng.choice((2, 3, 4))
    return "".join(rng.choice(pool) for _ in range(size)).replace("·", "")


def _spoil(word: str, rng) -> str:
    """Один знак слова заменяется на соседний в алфавите: редкая форма-дефект."""
    if not word:
        return "y"
    i = rng.randrange(len(word))
    ch = word[i]
    pool = "aeiouy" if ch in "aeiouy" else "kltchshdy"
    repl = rng.choice(pool)
    return word[:i] + repl + word[i + 1:]


def _reweight(table: Table, alpha: float) -> Table:
    """Вес символа ∝ f^alpha: alpha < 1 вытягивает редкие слова."""
    weights = [table.cum[i + 1] - table.cum[i] for i in range(len(table.symbols))]
    scaled = [w**alpha for w in weights]
    cum: list[int] = [0]
    for w in scaled:
        cum.append(cum[-1] + max(1, round(w * 1000)))
    return Table(symbols=list(table.symbols), cum=cum)


def _main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Закодировать текст в войничеподобный поток.")
    ap.add_argument("--text", help="файл с текстом; не нужен при --decode")
    ap.add_argument("--out")
    ap.add_argument("--decode", metavar="FILE")
    ap.add_argument("--threshold", type=float, default=0.9)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hand", choices=("A", "B"))
    ap.add_argument("--section")
    ap.add_argument("--alpha", type=float, default=1.0, help="вес слова ∝ f^alpha")
    ap.add_argument("--share", type=float, default=0.5, help="доля слоговых слов")
    ap.add_argument("--zeros", type=float, default=0.0, help="доля слов с нулём (k/t, метка ')")
    ap.add_argument("--defects", type=float, default=0.0, help="доля молча испорченных слов")
    ap.add_argument("--rare-end", type=float, default=0.0, help="доля слов с редкой концовкой")
    ap.add_argument("--entropy", type=float, default=0.0, help="доля шагов мимо таблицы стыка")
    args = ap.parse_args(argv)
    if not args.decode and not args.text:
        ap.error("нужен --text (или --decode FILE)")
    model = (
        load_stratum(hand=args.hand, section=args.section)
        if (args.hand or args.section)
        else load()
    )
    if args.alpha != 1.0:
        model.words = _reweight(model.words, args.alpha)
        model.by_letter = {k: _reweight(v, args.alpha) for k, v in model.by_letter.items()}
    if args.decode:
        data = decode(
            open(args.decode, encoding="utf-8").read(), model, args.threshold, args.entropy
        )
        sys.stdout.write(data.decode("utf-8", "replace"))
        return 0
    text = open(args.text, encoding="utf-8").read()
    stream = encode(
        text, model, args.threshold, args.seed, args.share, args.zeros, args.defects, args.entropy, args.rare_end
    )
    print(f"слов: {len(stream.split())}, знаков: {len(render(stream))}")
    print(render(stream)[:300])
    if args.out:
        open(args.out, "w", encoding="utf-8").write(stream)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
