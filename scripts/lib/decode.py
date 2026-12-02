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
import corpus
"""Обратный ход: текст в духе Войнича -> латинские буквы.

Зачем это здесь. У шифра из encode_old.py есть необратимая беда:
21 буква × 4 омофона = 84 слота, а слогов в наборе 59. Шесть букв
делят слоги с другими, и по тексту нельзя сказать, какая из них имелась
в виду. Поэтому сначала строим таблицу, в которой кодов ровно 84
(14 начал × 6 концовок) и каждая буква сидит на своих четырёх.

Декодер делает две вещи:
  1) режет каждый токен на 1–2 кода (пробел в шифре стоит по счёту, а
     не по словам, поэтому токен — это 1 или 2 кода, а не слово);
  2) переводит код обратно в букву.

Границы слов при этом НЕ восстанавливаются: шифр их не хранит. Это
отдельная задача (см. report()).

Запуск: python3 decode.py
"""
import re, random, collections

ONSETS = ["", "ch", "sh", "qo", "ok", "ot", "d", "k", "t", "l", "r", "p", "s", "y"]
RHYMES = ["a", "o", "iin", "edy", "ey", "ol"]
CODES = [o + r for o in ONSETS for r in RHYMES]          # 84 штуки
AL = "abcdefghilmnopqrstuvx"                              # 21 буква


def build_table(seed=2):
    rnd = random.Random(seed)
    pool = CODES[:]
    rnd.shuffle(pool)
    assert len(pool) == len(AL) * 4, (len(pool), len(AL))
    return {ch: pool[i * 4:(i + 1) * 4] for i, ch in enumerate(AL)}


def norm(t):
    t = t.lower().replace("v", "u").replace("j", "i")
    return re.sub(r"[^a-z]", "", t)


def encode(text, H, mode="letter", seed=3, word_len=(1, 2)):
    rnd = random.Random(seed)
    pos, n_word, out = 0, 0, []
    for ch in norm(text):
        hs = H.get(ch)
        if not hs:
            continue
        out.append(hs[pos % len(hs)])
        n_word += 1
        if mode == "plus1":
            pos += 1
        elif mode == "letter":
            pos += AL.index(ch) + 1
        else:
            pos += rnd.randrange(0, 4)
        if n_word >= rnd.choice(word_len):
            out.append(" ")
            n_word = 0
    return "".join(out)


def inverse(H):
    inv = {}
    for ch, hs in H.items():
        for h in hs:
            assert h not in inv, "таблица не инъективна: %s" % h
            inv[h] = ch
    return inv


def decode(encoded, inv, max_codes=2):
    """Токен -> все варианты разбиения на 1..max_codes кодов -> буквы."""
    letters, ambiguous, fails = [], 0, 0
    for tok in encoded.split():
        variants = []

        def rec(s, acc):
            if not s:
                variants.append(list(acc))
                return
            if len(acc) >= max_codes:
                return
            for code in inv:
                if s.startswith(code):
                    acc.append(code)
                    rec(s[len(code):], acc)
                    acc.pop()

        rec(tok, [])
        if not variants:
            fails += 1
            continue
        if len(variants) > 1:
            ambiguous += 1
        letters.extend(inv[c] for c in variants[0])
    return "".join(letters), ambiguous, fails


def report():
    plain = norm(open(corpus.path("pliny.txt"), encoding="utf-8").read())[:2000]
    H = build_table(2)
    inv = inverse(H)
    enc = encode(plain, H, mode="letter")
    dec, amb, fails = decode(enc, inv)
    print("букв в исходнике: %d, кодов: %d" % (len(plain), len(enc.replace(" ", ""))))
    print("восстановлено букв: %d; совпало: %d (%.1f%%)" % (
        len(dec), sum(1 for a, b in zip(dec, plain) if a == b), 100 * sum(1 for a, b in zip(dec, plain) if a == b) / len(plain)))
    print("токенов с неоднозначным разбиением: %d, не разобрано: %d" % (amb, fails))
    print("\nпервые 160 букв исходника:  ", plain[:160])
    print("первые 160 букв восстановленных:", dec[:160])
    print("\nГраницы слов: шифр их не хранит (пробел ставится по счёту баллов),")
    print("поэтому восстановленный поток — сплошные буквы. Возврат пробелов —")
    print("отдельная задача: динамическое программирование по словарю.")


if __name__ == "__main__":
    report()
