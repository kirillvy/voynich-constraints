"""Словарный шифр: латинское слово → EVA-слово из таблиц рукописи.

Кодовая книга строится детерминированно: слово получает кандидата из
P/C/E-таблиц травника (по хешу слова и попытке), первый свободный —
назначается. Обратно — по обратному словарю. Восемь мер шифртекста
сравниваются с травником и целой рукописью.

Запуск: ./run -m scripts.experiments.cribs.word_cipher
"""
import collections
import hashlib
import json
import random
import re

from scripts.lib.out import corpus as C, results as R
from scripts.lib.core import metrics as M
from scripts.lib.core import canon as CA
from scripts.lib.out import tables as T

P = ["ch", "sh", "qo", "d", "q", "k", "t", "p", "f", "s", "y", "o", "a", "e", "i", "l", "r", "m", "n", "c", "cth"]
E = ["dy", "in", "ol", "or", "ar", "al", "am", "n", "r", "l", "y", "m", "s", "ky", "ly", "ed", "es"]
N = 30000


def herbal_lines():
    out = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            ws = [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
            if ws:
                out.append(ws)
    return out


def split(t):
    for p in sorted(P, key=len, reverse=True):
        if t.startswith(p) and len(t) > len(p):
            rest = t[len(p):]
            for e in sorted(E, key=len, reverse=True):
                if rest.endswith(e):
                    return p, (rest[:-len(e)] if rest != e else ""), e
    return None


def pick(cnt, rng):
    tot = sum(cnt.values())
    r = rng.random() * tot
    for k, v in cnt.items():
        r -= v
        if r <= 0:
            return k
    return next(iter(cnt))


def learn():
    Pc, Cc, Ec = (collections.Counter() for _ in range(3))
    T1, T2, T4 = (collections.defaultdict(collections.Counter) for _ in range(3))
    for ws in herbal_lines():
        for w in ws:
            s = split(w)
            if not s:
                continue
            p, c, e = s
            Pc[p] += 1
            Ec[e] += 1
            if c:
                Cc[c] += 1
                T1[p[-1]][c] += 1
                T2[c[-1]][e] += 1
            else:
                T4[p[-1]][e] += 1
    return Pc, Cc, Ec, T1, T2, T4


def latin_words(n):
    text = open(C.path(C.TRACTATUS), encoding="utf-8", errors="replace").read().lower()
    out = []
    for w in text.split():
        w = "".join(ch for ch in w if "a" <= ch <= "z")
        if len(w) >= 2:
            out.append(w)
    return out[:n]


def build(word, tab, rng):
    Pc, Cc, Ec, T1, T2, T4 = tab
    p = pick(Pc, rng)
    if rng.random() < 0.75:
        c = pick(T1.get(p[-1]) or Cc, rng)
        e = pick(T2.get(c[-1]) or Ec, rng)
        return p + c + e
    return p + pick(T4.get(p[-1]) or Ec, rng)


def main():
    tab = learn()
    words = latin_words(N)
    code, back = {}, {}
    for w in words:
        if w in code:
            continue
        seed = hashlib.md5(w.encode()).hexdigest()
        rng = random.Random(int(seed[:8], 16))
        for _ in range(1000):
            cand = build(w, tab, rng)
            if cand not in back:
                code[w] = cand
                back[cand] = w
                break
    enc = [code[w] for w in words]
    dec = [back[c] for c in enc]
    m = M.metrics(enc)
    ok = sum(1 for a, b in zip(dec, words) if a == b)
    sample_in = words[:24]
    sample_out = [code[w] for w in sample_in]
    md = ["# Словарный шифр: латынь → EVA", "",
          f"Слов: {len(words)}, кодов: {len(code)}, обратимость: {100*ok/len(words):.1f}%.", "",
          "| мера | шифртекст | травник | рукопись |", "|---|---|---|---|"]
    for name, key in [("типы", "types"), ("гапакс", "hapax"), ("длина", "length"),
                      ("h2", "h2"), ("продолжения", "succ"), ("топ-10", "top10"),
                      ("внутри", "within"), ("стык", "boundary")]:
        fmt = "{:.3f}" if key in ("within", "boundary") else "{:.2f}" if key in ("length", "h2", "succ", "hapax") else "{:.1f}" if key == "top10" else "{:.0f}"
        md.append(f"| {name} | {fmt.format(m[key])} | "
                  f"{fmt.format({'types': 3866, 'hapax': 74.2, 'length': 5.21, 'h2': 2.47, 'succ': 7.87, 'top10': 34.8, 'within': 1.65, 'boundary': 0.14}[key])} | "
                  f"{fmt.format(CA.EVA[key])} |")
    md += ["", "Пример:", "",
           "| латынь | EVA |", "|---|---|"]
    for a, b in zip(sample_in, sample_out):
        md.append(f"| {a} | {b} |")
    R.write(R.MECHANISMS, "word_cipher.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
