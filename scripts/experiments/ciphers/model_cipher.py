"""Шифр под модель слогов: текст → биты → арифметическое декодирование по таблицам.

Символы модели — 70 слогов и EOW; распределения берутся из `boundary.tsv`
(что может идти после слога, включая конец слова). Обратимо: слова → биты → текст.

    ./run -m scripts.experiments.ciphers.model_cipher
    ./run -m scripts.experiments.ciphers.model_cipher --write

Запись — results/mechanisms/ciphers/model_cipher.md.
"""
from __future__ import annotations

import argparse
import csv
import pathlib

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora, device

BITS = 32
TOP = (1 << BITS) - 1
Q1 = TOP // 4 + 1
HALF = 2 * Q1
Q3 = 3 * Q1
END = "#"
ALPHABET = "abcdefghijklmnopqrstuvwxyz "


def tables() -> tuple[list[str], dict[str, list[tuple[str, int]]]]:
    rows: dict[str, list[tuple[str, int]]] = {}
    with pathlib.Path(device.path("device/syllables/inner.tsv")).open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        cols = [c for c in reader.fieldnames or [] if c != "unit"]
        for r in reader:
            rows["@" + r["unit"]] = [(u, int(r[u])) for u in cols if int(r[u])]
    with pathlib.Path(device.path("device/syllables/start.tsv")).open(encoding="utf-8") as fh:
        rows["@"] = [(r["unit"], int(r["count"])) for r in csv.DictReader(fh, delimiter="\t")]
    with pathlib.Path(device.path("device/syllables/end.tsv")).open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            rows.setdefault("@" + r["unit"], []).append(("EOW", int(r["count"])))
    for ops_row in rows.values():
        if not any(u == "EOW" for u, _ in ops_row):
            ops_row.append(("EOW", 1))  # слог без продолжений: слово кончается
    return [u[1:] for u in rows if u != "@"], rows


class Enc:
    def __init__(self) -> None:
        self.low, self.high, self.pending = 0, TOP, 0
        self.out: list[int] = []

    def _bit(self, b: int) -> None:
        self.out.append(b)
        self.out.extend([1 - b] * self.pending)
        self.pending = 0

    def put(self, lo: int, hi: int, total: int) -> None:
        r = self.high - self.low + 1
        self.high = self.low + (r * hi // total) - 1
        self.low = self.low + (r * lo // total)
        while True:
            if self.high < HALF:
                self._bit(0)
            elif self.low >= HALF:
                self._bit(1)
                self.low -= HALF
                self.high -= HALF
            elif self.low >= Q1 and self.high < Q3:
                self.pending += 1
                self.low -= Q1
                self.high -= Q1
            else:
                break
            self.low *= 2
            self.high = self.high * 2 + 1

    def finish(self) -> str:
        self.pending += 1
        self._bit(0 if self.low < Q1 else 1)
        return "".join(map(str, self.out))


class Dec:
    def __init__(self, bits: str) -> None:
        self.bits = [int(b) for b in bits]
        self.pos = 0
        self.low, self.high, self.value = 0, TOP, 0
        for _ in range(BITS):
            self.value = (self.value << 1) | self._next()

    def _next(self) -> int:
        b = self.bits[self.pos] if self.pos < len(self.bits) else 0
        self.pos += 1
        return b

    def target(self, total: int) -> int:
        return ((self.value - self.low + 1) * total - 1) // (self.high - self.low + 1)

    def put(self, lo: int, hi: int, total: int) -> None:
        r = self.high - self.low + 1
        self.high = self.low + (r * hi // total) - 1
        self.low = self.low + (r * lo // total)
        while True:
            if self.high < HALF:
                pass
            elif self.low >= HALF:
                self.low -= HALF
                self.high -= HALF
                self.value -= HALF
            elif self.low >= Q1 and self.high < Q3:
                self.low -= Q1
                self.high -= Q1
                self.value -= Q1
            else:
                break
            self.low *= 2
            self.high = self.high * 2 + 1
            self.value = (self.value << 1) | self._next()


ALL_UNITS: list[str] = []


def boundaries(model: dict[str, list[tuple[str, int]]], state: str):
    # счётчики ×100, чтобы сглаживание весило на порядки меньше эмпирики
    ops = [(n, c * 100) for n, c in (model.get(state) or [("EOW", 1)])]
    have = {n for n, _ in ops}
    ops += [(u, 1) for u in ALL_UNITS if u not in have]  # пара не встречалась — крошечный вес
    if not any(n == "EOW" for n, _ in ops):
        ops.append(("EOW", 1))
    spans, cum = [], 0
    for unit, c in ops:
        spans.append((cum, cum + c, unit))
        cum += c
    return spans, cum


def text_bits(text: str) -> str:
    text = "".join(ch for ch in text.lower() if ch in ALPHABET) + END
    enc = Enc()
    for ch in text:
        i = ALPHABET.index(ch) if ch != END else 27
        enc.put(i * 1, i + 1, 28)
    return enc.finish()


def bits_text(bits: str) -> str:
    dec = Dec(bits)
    out: list[str] = []
    while True:
        t = dec.target(28)
        for i in range(28):
            if t == i:
                break
        dec.put(i, i + 1, 28)
        if i == 27:
            break
        out.append(ALPHABET[i])
    return "".join(out)


def split_word(word: str) -> list[str]:
    """Разбиение слова на слоги из набора (динамическое программирование).

    Жадный «самый длинный слог» ошибается на стыках (например, `ch|ef|daiin`
    против `che|f...`), поэтому перебор по позициям с запоминанием.
    """
    order = sorted(ALL_UNITS, key=len, reverse=True)
    n = len(word)
    dp: dict[int, list[str]] = {0: []}
    for i in range(n):
        if i not in dp:
            continue
        for unit in order:
            if word.startswith(unit, i):
                dp.setdefault(i + len(unit), dp[i] + [unit])
    if n not in dp:
        raise ValueError(f"не слог: {word!r}")
    return dp[n]


def encode_words(words: list[str], model) -> str:
    enc = Enc()
    for word in words:
        state = "@"
        parts = split_word(word)
        for unit in parts:
            prev = state
            spans, total = boundaries(model, prev)
            for lo, hi, nxt in spans:
                if nxt == unit:
                    enc.put(lo, hi, total)
                    break
            state = "@" + unit
        if len(parts) < 14:  # на 14 слогах декодер обрывает слово, не читая EOW
            spans, total = boundaries(model, state)
            for lo, hi, nxt in spans:
                if nxt == "EOW":
                    enc.put(lo, hi, total)
                    break
    return enc.finish()


def decode_words(bits: str, model, count: int | None, max_syl: int = 14) -> list[str]:
    dec = Dec(bits)
    words: list[str] = []
    while (count is None and dec.pos < len(dec.bits)) or (count is not None and len(words) < count):
        state, word = "@", []
        while True:
            if len(word) >= max_syl:
                break
            spans, total = boundaries(model, state)
            t = dec.target(total)
            lo, hi, nxt = next((s for s in spans if s[1] > t), spans[-1])
            dec.put(lo, hi, total)
            if nxt == "EOW":
                break
            word.append(nxt)
            state = "@" + nxt
        if word:
            words.append("".join(word))
    return words


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--chars", type=int, default=2500)
    ap.add_argument("--words", type=int, default=30000)
    args = ap.parse_args(argv)

    _, model = tables()
    ALL_UNITS[:] = sorted({u for ops in model.values() for u, _ in ops} | {u for u, _ in model["@"]})
    latin = " ".join(corpora.load("medlat", n=30000))[: args.chars]
    bits = text_bits(latin)
    words = decode_words(bits, model, args.words)
    bits2 = encode_words(words, model)
    back = bits_text(bits2)
    again = decode_words(bits2, model, len(words))
    ok = again == words
    tail = back.rstrip("#") == latin
    m = M.metrics([T.to_glyphs(w) for w in words])
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
    print(f"текст {len(latin)} знаков → {len(bits)} бит → {len(words)} слов; "
          f"слова обратимы: {ok}; текст целиком: {tail}")
    print(f"попаданий {len(hits)}/7: {hits}")
    print(f"длина {m['length']:.2f}, h2 {m['h2']:.3f}, продолжения {m['succ']:.2f}, "
          f"топ-10 {m['top10']:.1f}%, внутри {m['within']:.3f}, стык {m['boundary']:.3f}, гапакс {m['hapax']:.1f}%, типы {m['types']:.0f}")
    print("образец:", " ".join(words[:20]))
    if args.write:
        rows = "\n".join(
            f"| {k} | {m[k]:.3f} | {C.CORE_BAND[k][0]}–{C.CORE_BAND[k][1]} | "
            f"{'✓' if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1] else '✗'} |" for k in C.CORE_BAND)
        from scripts.lib.out import results
        results.write("mechanisms", "ciphers/model_cipher.md",
                      "# Шифр под модель слогов (арифметическое кодирование)\n\n"
                      f"Текст {len(latin)} знаков → {len(bits)} бит → {len(words)} слов; "
                      f"обратимо: {'да' if ok else 'нет'}; попаданий {len(hits)}/7.\n\n"
                      "| мера | глифы | коридор | |\n|---|---|---|---|\n" + rows + "\n")


if __name__ == "__main__":
    main()
