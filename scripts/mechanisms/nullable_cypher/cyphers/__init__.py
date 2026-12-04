"""Шифровальные аппараты: единица текста → код."""
from scripts.mechanisms.nullable_cypher.glyphs import PAIRS

AL = "abcdefghilmnopqrstuvx"


class Cipher:
    name = "base"
    def encode(self, units, i=0, prev=0): raise NotImplementedError


class Table(Cipher):
    name = "table"
    def encode(self, units, i=0, prev=0):
        return "".join(PAIRS[sum(map(ord, u)) % len(PAIRS)] for u in units)


class Rotate(Cipher):
    name = "rotate"
    def encode(self, units, i=0, prev=0):
        return "".join(PAIRS[(sum(map(ord, u)) + i) % len(PAIRS)] for u in units)


class Markov(Cipher):
    name = "markov"
    def encode(self, units, i=0, prev=0):
        parts = []
        for u in units:
            code = PAIRS[(sum(map(ord, u)) + 13 * prev) % len(PAIRS)]
            parts.append(code)
            prev = ord(code[0])
        return "".join(parts)


class Letters(Cipher):
    name = "letters"
    def encode(self, units, i=0, prev=0):
        return "".join(AL[(ord(u) + i) % len(AL)] for u in units)


CIPHERS = {c.name: c for c in (Table, Rotate, Markov, Letters)}
