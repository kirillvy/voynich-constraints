"""Три механизма, доступных алхимику XV века, под слоем нулевых ядер.

1. gomosub  — гомофоническая подстановка (буква → до 4 кодов, как в трактатах).
2. nomenclator — кодовая книга: частые слова → код, редкие — по буквам.
3. ligature  — слог/лигатура → пара знаков (ch, cth, sh...).

Прогон: ./run -m scripts.mechanisms.nullable_cypher.top3
"""
from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.lib.text.inventory import EVA_ALPHABET as AL
from scripts.mechanisms.nullable_cypher.null_core import NullCore

N = 30000
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")


def gomosub(words, k=4):
    out = []
    for w in words:
        s = []
        for i, ch in enumerate(w):
            if not ("a" <= ch <= "z"):
                continue
            base = ord(ch) % len(AL)
            s.append(AL[(base + (i % k) * 7) % len(AL)])
        out.append("".join(s))
    return out


def nomenclator(words, size=300):
    from collections import Counter
    freq = [w for w, _ in Counter(words).most_common(size)]
    book = {w: AL[(i * 7) % len(AL)] + AL[(i * 13) % len(AL)] for i, w in enumerate(freq)}
    out = []
    for w in words:
        if w in book:
            out.append(book[w])
        else:
            out.append("".join(AL[(ord(c) * 3) % len(AL)] for c in w if "a" <= c <= "z"))
    return out


def ligature(words):
    pairs = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
             "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly"]
    out = []
    for w in words:
        out.append("".join(pairs[sum(ord(c) * (i + 1) for i, c in enumerate(s)) % len(pairs)]
                           for s in SY.syllabify(w)))
    return out


MECHS = {"гомофония": gomosub, "номенклатор": nomenclator, "лигатуры": ligature}


def main():
    words = latin_words(N)
    md = ["# Три механизма алхимика XV века", "",
          "Канон: 7 045 / 68,0 / 4,98 / 2,32 / 8,23 / 35,6 / 1,67 / 0,164.", "",
          "| механизм | слой | " + " | ".join(KEYS) + " |",
          "|---|---|" + "---|" * len(KEYS)]
    for name, fn in MECHS.items():
        raw = fn(words)
        for layer in (NullCore(p_null=0, p_e=0, p_chain=0), NullCore()):
            m = M.metrics(layer.apply(raw))
            md.append(f"| {name} | {'вкл' if layer.p_null else 'выкл'} | " +
                      " | ".join(f"{m[k]:.3f}" if k != "types" else f"{m[k]}" for k in KEYS) + " |")
    R.write(R.MECHANISMS, "generators/nullable_cypher/top3.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
