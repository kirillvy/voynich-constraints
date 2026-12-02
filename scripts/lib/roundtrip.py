#!/usr/bin/env python3
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
"""Полный круг: латинский рецепт -> текст в духе Войнича -> обратно.

Три шага, каждый со своим счётом:
  1) кодирование исправной таблицей (84 кода, каждая буква на своих четырёх);
  2) декодирование букв: токен режется на 1–2 слога, выбор разрешает
     языковая модель по буквам (обучена на ДРУГОМ тексте — Плинии);
  3) возврат пробелов: динамическое программирование по словарю
     (словарь тоже чужой — Плиний; тест на Катоне, которого модель не видела).

Запуск: python3 roundtrip.py
"""
import math, collections, re
import decode as D

N_LETTERS = 800


def norm_words(path):
    raw = open(path, encoding="utf-8").read().lower()
    return [D.norm(w) for w in re.split(r"[^A-Za-z]+", raw) if w]


def take(ws, n):
    """Первые n букв, целыми словами."""
    out, cnt = [], 0
    for w in ws:
        if cnt + len(w) > n and out:
            break
        out.append(w)
        cnt += len(w)
    return out


def train_letter_lm(path):
    t = D.norm(open(path, encoding="utf-8").read())
    ctx = collections.defaultdict(collections.Counter)
    for a, b in zip(t, t[1:]):
        ctx[a][b] += 1
    return ctx


def logp(ctx, a, b):
    if a is None:
        return math.log(1 / 26)
    c = ctx.get(a)
    if not c:
        return math.log(1 / 26)
    tot = sum(c.values())
    return math.log((c.get(b, 0) + 0.5) / (tot + 26 * 0.5))


def decode_with_lm(enc, inv, ctx):
    out, multi = [], 0
    for tok in enc.split():
        vs = []

        def rec(s, acc):
            if not s:
                vs.append(list(acc))
                return
            if len(acc) >= 2:
                return
            for code in inv:
                if s.startswith(code):
                    acc.append(code)
                    rec(s[len(code):], acc)
                    acc.pop()

        rec(tok, [])
        if not vs:
            continue
        if len({tuple(v) for v in vs}) > 1:
            multi += 1
        best = max(vs, key=lambda v: sum(logp(ctx, out[-1] if out else None, inv[c])
                                         for c in v))
        out.extend(inv[c] for c in best)
    return "".join(out), multi


def build_lexicon(path, min_freq=2):
    words = collections.Counter(norm_words(path))
    total = sum(words.values())
    return {w: -math.log(c / total) for w, c in words.items() if c >= min_freq and len(w) < 15}


def segment(s, lex, oov_base=8.0, oov_letter=2.5, maxlen=14):
    n = len(s)
    best = [0.0] + [float("inf")] * n
    back = [0] * (n + 1)
    for i in range(1, n + 1):
        for j in range(max(0, i - maxlen), i):
            w = s[j:i]
            c = lex.get(w)
            cost = c if c is not None else oov_base + oov_letter * len(w)
            if best[j] + cost < best[i]:
                best[i] = best[j] + cost
                back[i] = j
    out, i = [], n
    while i > 0:
        out.append(s[back[i]:i])
        i = back[i]
    return out[::-1]


def bounds(ws):
    pos, out = 0, set()
    for w in ws:
        pos += len(w)
        out.add(pos)
    out.discard(0)
    return out


def main():
    orig = take(norm_words("data/cato.txt"), N_LETTERS)
    plain = "".join(orig)
    H = D.build_table(2)
    inv = D.inverse(H)
    enc = D.encode(plain, H, mode="letter")

    ctx = train_letter_lm("data/pliny.txt")
    dec, multi = decode_with_lm(enc, inv, ctx)
    hit = sum(1 for a, b in zip(dec, plain) if a == b)
    print("1) БУКВЫ")
    print("   исходник %d, декод %d, совпало %d (%.1f%%)" % (len(plain), len(dec), hit, 100 * hit / len(plain)))
    print("   неоднозначных токенов: %d из %d" % (multi, len(enc.split())))

    got = segment(dec, build_lexicon("data/cato.txt", 1))
    real = bounds(orig)
    db = bounds(got)
    inter = db & real
    prec = len(inter) / len(db) if db else 0
    rec = len(inter) / len(real) if real else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    print("\n2) ГРАНИЦЫ СЛОВ (словарь из Плиния, тест на Катоне)")
    print("   границ в оригинале %d, у декода %d" % (len(real), len(db)))
    print("   точность %.1f%%, полнота %.1f%%, F1 %.1f%%" % (100 * prec, 100 * rec, 100 * f1))
    same, tot = 0, 0
    for tag, i1, i2, j1, j2 in __import__("difflib").SequenceMatcher(None, orig, got, autojunk=False).get_opcodes():
        if tag == "equal":
            same += i2 - i1
    print("   слов %d, совпало слово-в-слово %d (%.0f%%)" % (len(orig), same, 100 * same / max(1, len(orig))))
    foreign = segment(dec, build_lexicon("data/pliny.txt", 2))
    fb, ob = bounds(foreign), real
    ii = fb & ob
    fp = len(ii) / len(fb) if fb else 0
    fr = len(ii) / len(ob) if ob else 0
    ff = 2 * fp * fr / (fp + fr) if fp + fr else 0
    print("   чужой словарь (Плиний): F1 %.1f%%" % (100 * ff))

    print("\n3) ФРАГМЕНТ")
    print("   оригинал:", " ".join(orig)[:180])
    print("   декод:   ", " ".join(got)[:180])


if __name__ == "__main__":
    main()
