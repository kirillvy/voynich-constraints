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
"""Два опыта: длинный текст с ключом и атака без ключа.

A) Ключ известен. Берём всё больше текста и смотрим, растут ли буквы и слова.
   Важно: границы слов по позициям считать нельзя — одна пропавшая буква
   сдвигает весь хвост, и F1 рушится. Считаем слова через выравнивание.

B) Ключа нет. Кодируем со случайным выбором омофона и пытаемся восстановить,
   какие слоги обозначают одну букву, только по контексту их появления
   (кто стоит до и после). Кластеры 21 = буквы; чистота = доля кодов,
   попавших в кластер своей буквы.

Запуск: python3 attack.py
"""
import difflib, collections, random
import numpy as np
import decode as D
import roundtrip as R


def metrics(plain, orig, n):
    H = D.build_table(2)
    inv = D.inverse(H)
    enc = D.encode(plain, H, mode="letter")
    ctx = R.train_letter_lm("data/pliny.txt")
    dec, multi = R.decode_with_lm(enc, inv, ctx)
    sm = difflib.SequenceMatcher(None, plain, dec, autojunk=False)
    letters = sum(b.size for b in sm.get_matching_blocks())
    lex = R.build_lexicon("data/cato.txt", 1)
    got = R.segment(dec, lex)
    sm2 = difflib.SequenceMatcher(None, orig, got, autojunk=False)
    words = sum(b.size for b in sm2.get_matching_blocks())
    return 100 * letters / len(plain), 100 * words / len(orig), multi, len(enc.split())


def part_a():
    print("A) С КЛЮЧОМ — растёт ли точность с длиной")
    print("   %6s %8s %8s %8s %10s" % ("букв", "буквы%", "слова%", "токенов", "неоднозн."))
    for n in (800, 4000, 15000, 40000):
        orig = R.take(R.norm_words("data/cato.txt"), n)
        plain = "".join(orig)
        lp, wp, multi, ntok = metrics(plain, orig, n)
        print("   %6d %8.2f %8.1f %8d %6d (%d%%)" % (
            len(plain), lp, wp, ntok, multi, 100 * multi / ntok))


def encode_with_codes(text, H, seed=5):
    rnd = random.Random(seed)
    toks, nw, cur = [], 0, []
    for ch in D.norm(text):
        hs = H.get(ch)
        if not hs:
            continue
        cur.append(hs[rnd.randrange(4)])
        nw += 1
        if nw >= rnd.choice((1, 2)):
            toks.append((list(cur), "".join(cur)))
            cur, nw = [], 0
    if cur:
        toks.append((list(cur), "".join(cur)))
    return toks


def longest_match(tok, codes):
    out, i = [], 0
    while i < len(tok):
        for code in codes:
            if tok.startswith(code, i):
                out.append(code)
                i += len(code)
                break
        else:
            return None
    return out


def build_contexts(seqs, idx, n):
    X = np.zeros((len(idx), 2 * n))
    cnt = np.zeros((len(idx), 2 * n))
    for seq in seqs:
        for k, c in enumerate(seq):
            i = idx.get(c)
            if i is None:
                continue
            if k > 0 and seq[k - 1] in idx:
                X[i, idx[seq[k - 1]]] += 1
                cnt[i, idx[seq[k - 1]]] += 1
            if k + 1 < len(seq) and seq[k + 1] in idx:
                X[i, n + idx[seq[k + 1]]] += 1
                cnt[i, n + idx[seq[k + 1]]] += 1
    return X / np.maximum(cnt, 1)


def kmeans(X, k, seed=0, iters=100, restarts=15):
    rng = np.random.default_rng(seed)
    best = (1e18, None)
    for _ in range(restarts):
        C = X[rng.choice(len(X), k, replace=False)]
        for _ in range(iters):
            d = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1)
            lab = d.argmin(1)
            newC = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
            if np.allclose(newC, C):
                break
            C = newC
        inertia = ((X - C[lab]) ** 2).sum()
        if inertia < best[0]:
            best = (inertia, lab)
    return best[1]


def part_b():
    print("\nB) БЕЗ КЛЮЧА — восстановление таблицы по контексту")
    plain = "".join(R.norm_words("data/cato.txt"))
    print("   %6s %12s %12s %10s" % ("букв", "сегментация%", "чистота%", "декод%"))
    for n in (4000, 10000, 25000, 50000):
        text = plain[:n]
        H = D.build_table(2)
        toks = encode_with_codes(text, H)
        codes = sorted(D.CODES, key=len, reverse=True)
        seqs, ok = [], 0
        for tc, s in toks:
            g = longest_match(s, codes)
            seqs.append(g if g else [])
            ok += int(g == tc)
        allc = {c for hs in H.values() for c in hs}
        idx = {c: i for i, c in enumerate(sorted(allc))}
        lab = kmeans(build_contexts(seqs, idx, len(idx)), len(D.AL), seed=1)
        pur = 0
        for j in range(len(D.AL)):
            mem = [c for c, l in idx.items() if lab[l] == j]
            if not mem:
                continue
            tl = collections.Counter()
            for c in mem:
                for ch, hs in H.items():
                    if c in hs:
                        tl[ch] += 1
            pur += tl.most_common(1)[0][1]
        # декод: кластер -> буква по частоте
        freq = collections.Counter(c for s in seqs for c in s)
        cf = collections.Counter()
        for c, f in freq.items():
            if c in idx:
                cf[lab[idx[c]]] += f
        latin = [c for c in "etaoinshrdlcumwfgypbvkxjqz" if c in D.AL]
        latin += [c for c in D.AL if c not in latin]
        mapping = {j: ch for j, ch in zip([j for j, _ in cf.most_common()], latin)}
        dec = "".join(mapping.get(lab[idx[c]], "?") for s in seqs for c in s if c in idx)
        hit = sum(b.size for b in difflib.SequenceMatcher(None, text, dec, autojunk=False).get_matching_blocks())
        print("   %6d %12.1f %12.1f %10.1f" % (
            n, 100 * ok / len(toks), 100 * pur / len(idx), 100 * hit / len(text)))


if __name__ == "__main__":
    part_a()
    part_b()
