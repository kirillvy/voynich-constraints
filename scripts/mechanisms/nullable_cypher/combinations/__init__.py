"""Сборка: глифы × шифр × нулевые ядра × тюн."""
from scripts.mechanisms.nullable_cypher.cyphers import CIPHERS
from scripts.mechanisms.nullable_cypher.glyphs import UNITS
from scripts.mechanisms.nullable_cypher.null_markers import NULLS
from scripts.mechanisms.nullable_cypher.tunes import TUNES


def render(words, unit, cipher, null, tune):
    units_of = UNITS[unit]
    c, n, t = CIPHERS[cipher](), NULLS[null](), TUNES[tune]()
    codes = []
    for i, w in enumerate(words):
        codes.append(c.encode(units_of(w), i))
    return t.apply(n.apply(codes))
