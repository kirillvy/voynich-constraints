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
"""Атака на настоящую рукопись — сначала как есть, потом с улучшениями.

Тут нет правильного ответа (ключа нет), поэтому мерим не точность, а
правдоподобие: насколько раскодированный поток похож на итальянский текст
по буквенной модели. Случайная привязка кластеров к буквам даёт плохой счёт,
осмысленная — хороший.

FIT(text) = средний лог-шанс буквы по биграммам итальянского (рецептарий).

Запуск: python3 attack_real.py
"""
import json, re, collections, math, random
import syllables as S
import decode as D

N_SYL = 60          # рабочий инвентарь слогов
K = 21              # сколько букв ищем


def load():
    pages = S.load_manuscript()
    toks = [t for p in pages.values() for t in p]
    return pages, toks


def syllabify_all(toks):
    return [[S.syllabify(t) for t in toks]]


def inventory(toks, n=N_SYL):
    c = collections.Counter()
    for t in toks:
        for s in S.syllabify(t):
            c[s] += 1
    return [s for s, _ in c.most_common(n)], c


def build_lm(path):
    t = "".join(ch for ch in open(path, encoding="utf-8").read().lower() if ch.isalpha())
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


def fit(seq, mapping, ctx):
    """Средний лог-шанс буквы после отображения кластер -> буква."""
    letters = [mapping.get(s, "?") for s in seq]
    tot, prev = 0.0, None
    for ch in letters:
        if ch == "?":
            prev = None
            continue
        tot += logp(ctx, prev, ch)
        prev = ch
    return tot / max(1, sum(1 for ch in letters if ch != "?"))


def contexts(seqs, inv, order=2):
    idx = {s: i for i, s in enumerate(inv)}
    n = len(inv)
    X = [[0.0] * (2 * order * n) for _ in range(n)]
    for seq in seqs:
        for k, c in enumerate(seq):
            i = idx.get(c)
            if i is None:
                continue
            for d in range(1, order + 1):
                if k - d >= 0 and seq[k - d] in idx:
                    X[i][(d - 1) * n + idx[seq[k - d]]] += 1
                if k + d < len(seq) and seq[k + d] in idx:
                    X[i][order * n + (d - 1) * n + idx[seq[k + d]]] += 1
    return X, idx


def kmeans_np(X, k, seed=0, iters=100, restarts=10):
    import numpy as np
    X = np.asarray(X)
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


def main():
    pages, toks = load()
    inv, cnt = inventory(toks)
    seqs = []
    for t in toks:
        s = [x if x in inv else None for x in S.syllabify(t)]
        if all(x is not None for x in s) and s:
            seqs.append(s)
    flat = [x for s in seqs for x in s]
    print("токенов %d, разобрано в слоги %d, слогов в потоке %d, инвентарь %d" % (
        len(toks), len(seqs), len(flat), len(inv)))
    ctx = build_lm("data/cucina.txt")

    X, idx = contexts(seqs, inv, order=2)
    lab = kmeans_np(X, K, seed=1)
    sizes = collections.Counter(lab.tolist())
    print("кластеры:", sorted(sizes.values(), reverse=True))

    rnd = random.Random(0)
    letters = list("etaoinshrdlcumwfgypbvkxjqz")
    letters = [c for c in letters if c in D.AL]
    base = {}
    clusters = sorted(set(lab.tolist()))
    for j, ch in zip(clusters, letters):
        base[j] = ch
    print("\n1) КАК ЕСТЬ: привязка по частоте кластеров")
    print("   FIT = %.3f бита/буква" % fit(flat, {s: base[lab[idx[s]]] for s in inv if s in idx}, ctx))
    perm = dict(base)
    vals = list(perm.values())
    rnd.shuffle(vals)
    perm = {k: v for k, v in zip(perm.keys(), vals)}
    print("   случайная привязка: FIT = %.3f" % fit(flat, {s: perm[lab[idx[s]]] for s in inv if s in idx}, ctx))

    print("\n2) УЛУЧШЕНИЕ: подбор привязки под языковую модель (перебор перестановок)")
    def sylmap(cl):
        return {s: cl[lab[idx[s]]] for s in inv if s in idx}
    cl_letters = dict(base)
    best = fit(flat, sylmap(cl_letters), ctx)
    start_fit = best
    rng = random.Random(7)
    keys = list(cl_letters.keys())
    for step in range(600):
        a, b = rng.sample(keys, 2)
        trial = dict(cl_letters)
        trial[a], trial[b] = trial[b], trial[a]
        sc = fit(flat, sylmap(trial), ctx)
        if sc > best:
            best, cl_letters = sc, trial
    print("   FIT = %.3f бита/буква (было %.3f)" % (best, start_fit))
    cur = sylmap(cl_letters)

    text = "".join(cur.get(s, "?") for s in flat)
    print("\n3) ЧТО ПОЛУЧИЛОСЬ (300 букв):")
    print("  ", text[:300])
    print("\n4) СТАБИЛЬНОСТЬ: кластеры на двух половинах страниц")
    half = len(seqs) // 2
    l1 = kmeans_np(contexts(seqs[:half], inv, 2)[0], K, seed=2)
    l2 = kmeans_np(contexts(seqs[half:], inv, 2)[0], K, seed=2)
    # согласие: доля пар слогов, которые вместе в обеих разбивках
    same = tot = 0
    for i in range(len(inv)):
        for j in range(i + 1, len(inv)):
            same += int((l1[i] == l1[j]) == (l2[i] == l2[j]))
            tot += 1
    print("   согласие разбивок: %.1f%% (случайно ~%.1f%%)" % (100 * same / tot, 100 * (1 / K + (1 - 1 / K) * 1.0 / K)))


if __name__ == "__main__":
    main()
