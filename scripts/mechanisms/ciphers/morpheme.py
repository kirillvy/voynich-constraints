#!/usr/bin/env python3
"""Морфемный код: частые начала и концы слова получают отдельный знак.

Кодирование (одна буква исходника -> один или два знака):
  * частое 2-буквенное начало  -> заглавная буква A..Z;
  * частый 2-буквенный конец   -> цифра 0..9;
  * середина: M самых частых букв -> 1 знак (сама буква),
    остальные -> 2 знака (буква дважды);
  * опционально первая буква середины заменяется onset-знаком из набора 10.

Параметры P (начал), S (концов), M (букв в один знак), ONSET (да/нет).
Модуль импортируется: from morpheme import encode_corpus, SYM.
"""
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
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))

import collections
import metrics as C

ALPHA = "abcdefghilmnopqrstuvx"
PREFIX_CODES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SUFFIX_CODES = "0123456789"
import inventory as _inv  # единый инвентарь
ONSETS = _inv.ONS_MORPH
ONSET_CODE = "!@#$%^&*()"


def _drop(w):
    """оставить только буквы алфавита"""
    w = "".join(ch for ch in w.lower() if ch in ALPHA)
    return w


def build_table(toks, P=5, S=5, M=11):
    cnt = collections.Counter(toks)
    pref = collections.Counter()
    suff = collections.Counter()
    letters = collections.Counter()
    for w, c in cnt.items():
        if len(w) >= 5:
            pref[w[:2]] += c
            suff[w[-2:]] += c
    for w, c in cnt.items():
        for ch in w:
            letters[ch] += c
    prefixes = {p: PREFIX_CODES[i] for i, (p, _) in enumerate(pref.most_common(P))}
    suffixes = {s: SUFFIX_CODES[i] for i, (s, _) in enumerate(suff.most_common(S))}
    ones = {ch for ch, _ in letters.most_common(M)}
    return prefixes, suffixes, ones


def encode_word(w, prefixes, suffixes, ones, onset=False):
    out = ""
    if w:
        for p, code in prefixes.items():
            if w.startswith(p) and len(w) - len(p) >= 2:
                out += code
                w = w[len(p):]
                break
    suf = ""
    for s, code in suffixes.items():
        if w.endswith(s) and len(w) - len(s) >= 2:
            suf = code
            w = w[:-len(s)]
            break
    body = ""
    for i, ch in enumerate(w):
        if onset and i == 0:
            for k, o in enumerate(ONSETS):
                if o and w.startswith(o, i):
                    body += ONSET_CODE[k]
                    break
            else:
                body += ch if ch in ones else ch + ch
            continue
        body += ch if ch in ones else ch + ch
    if onset and w:
        # снимаем дубль первого символа, если он уже закодирован onset-знаком
        pass
    return out + body + suf


def encode_corpus(toks, P=5, S=5, M=11, onset=False):
    toks = [_drop(w) for w in toks]
    toks = [w for w in toks if len(w) >= 2]
    prefixes, suffixes, ones = build_table(toks, P, S, M)
    return [encode_word(w, prefixes, suffixes, ones, onset) for w in toks if w]


if __name__ == "__main__":
    import syllables as S_
    toks = [w for p in S_.load_manuscript().values() for w in p]
    enc = encode_corpus(toks, 5, 5, 11)
    m = C.metrics(enc)
    print("рукопись, морфемный код 5/5/11: типы %d гапакс %.1f%% длина %.2f h2 %.2f "
          "продолж %.2f топ-10 %.1f%% внутри %.2f стык %.3f" % (
              m["types"], m["hapax"], m["length"], m["h2"], m["succ"],
              m["top10"], m["within"], m["boundary"]))
