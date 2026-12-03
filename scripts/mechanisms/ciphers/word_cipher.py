from scripts.lib.out import corpus

"""Шифр на уровне слова: слово = 1–2 кода из таблицы 84 двухзнаковых кодов.

Идея: алфавит 31 знак не даёт 84 однознаковых кода, но 84 ДВУХзнаковых кода —
даёт. Тогда слово из 1–2 кодов имеет длину 2–6, набор возможных слов —
84 + 84² = 7140 — примерно словарь рукописи (см. canon.EVA).
"""
import collections
import itertools

from scripts.lib.core import metrics as C
from scripts.lib.out import report as rep  # вывод
from scripts.lib.out import tables as T  # эталон и таблицы
from scripts.lib.text.regexes import LETTER_RUN  # именованные регулярки

VOW = set("aeiou")

def codes_from_manuscript():
    words = []
    for ln in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        import json
        o = json.loads(ln)
        if o.get("line_type") != "paragraph": continue
        words += [w for w in o["text_clean"].split(".") if w]
    bg = collections.Counter()
    for w in words:
        for a, b in itertools.pairwise(w): bg[a + b] += 1
    return [b for b, _ in bg.most_common(84)]

def syllabify(w):
    out, cur = [], ""
    for ch in w:
        cur += ch
        if ch in VOW: out.append(cur); cur = ""
    if cur: out.append(cur)
    return out

def make_map(codes):
    """слог по рангу частоты -> код"""
    words = [w.lower() for w in LETTER_RUN.findall(open(corpus.path(corpus.CUCINA), encoding="utf-8").read())]
    cnt = collections.Counter(s for w in words for s in syllabify(w))
    table = {}
    for i, (s, _) in enumerate(cnt.most_common(400)):
        table[s] = codes[i % len(codes)]
    return table, [s for s, _ in cnt.most_common(400)]

def encode(words, smap, codes, rotor=True):
    out, prev = [], codes[0]
    for w in words:
        sylls = [s for s in syllabify(w.lower()) if s in smap]
        if not sylls: continue
        parts = sylls[:2] if len(sylls) > 1 else sylls
        shift = codes.index(prev) % len(codes) if rotor else 0
        code_words = []
        for s in parts:
            c = smap[s]
            code_words.append(codes[(codes.index(c) + shift) % len(codes)])
        word = "".join(code_words)
        out.append(word); prev = word[-2:] if len(word) >= 2 else word
    return out

def main(path=None, rotor=True):
    path = path or corpus.path(corpus.CUCINA)
    codes = codes_from_manuscript()
    smap, _ = make_map(codes)
    words = [w for w in LETTER_RUN.findall(open(path, encoding="utf-8").read())]
    enc = encode(words[:40000], smap, codes, rotor)
    m = C.metrics(enc)
    rep.line(path.split("/")[-1][:16], m, pre=(f"rotor={rotor}",))
    return m

if __name__ == "__main__":
    print(T.ref_line())
    for c in (corpus.path(corpus.CUCINA), corpus.path(corpus.MEDIT), corpus.path(corpus.MARTINO)):
        try: main(c, True); main(c, False)
        except FileNotFoundError: pass
