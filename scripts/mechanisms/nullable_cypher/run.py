"""Прогон композиции «шифратор + нулевые ядра» против канона.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.run [имя_шифратора]
"""
import sys

from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import results as R
from scripts.mechanisms.nullable_cypher.cipher_base import CIPHERS
from scripts.mechanisms.nullable_cypher.null_core import NullCore

N = 30000


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "syllable_pairs"
    cipher = CIPHERS[name]()
    words = cipher.encode(latin_words(N))
    enc = NullCore().apply(words)
    m = M.metrics(enc)
    r = T.check(enc)
    lines = [f"# Композиция: {name} + нулевые ядра", "",
             "| мера | шифр | канон | коридор |", "|---|---|---|---|"]
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        band = C.CORE_BAND.get(k)
        tail = f"{band[0]}–{band[1]}" if band else "—"
        lines.append(f"| {k} | {m[k]:.3f} | {C.EVA[k]:.3f} | {tail} |")
    lines.append("")
    lines.append("Вердикт: " + ("в коридоре ядра" if r["ok"] else
                                "вне ядра: " + ", ".join(r["failed"])))
    R.write(R.MECHANISMS, "generators/nullable_cypher/example.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
