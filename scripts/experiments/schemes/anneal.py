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
"""Отжиг по матрице «слог рукописи → слог открытого текста».

Задача: подобрать отображение так, чтобы расшифрованный поток букв получил
наивысшую оценку по языковой модели итальянского (триграммы по буквам) и
чтобы слова попадали в словарь. Если оптимум даёт «итальянский», но слова
не образуются — статистический путь закрыт.

Запуск: python3 anneal.py [restarts]
"""
import json, math, random, re, sys, collections
import syllables as S

AL = "abcdefghilmnopqrstuvz"


def load_words(path):
    out = []
    for w in open(path, encoding="utf-8", errors="ignore").read().split():
        w = re.sub(r"[^a-z]", "", w.lower())
        if w:
            out.append(w)
    return out


def syllabify(w):
    try:
        return S.syllabify(w)
    except Exception:
        return [w]


def build_lm(words):
    tri = collections.Counter()
    for w in words:
        s = "^" + w + "$"
        for i in range(len(s) - 2):
            tri[s[i:i + 3]] += 1
    tot = sum(tri.values())
    logp, unk = {}, math.log(1e-4)
    for k, c in tri.items():
        logp[k] = math.log(c / tot)
    return logp, unk


def score(mapping, toks_syl, logp, unk):
    s = 0.0
    for syls in toks_syl:
        out = "".join(mapping.get(syl, "") for syl in syls)
        s += out_score(out, logp, unk)
    return s


def out_score(w, logp, unk):
    s = "^" + w + "$"
    tot = 0.0
    for i in range(len(s) - 2):
        tot += logp.get(s[i:i + 3], unk)
    return tot


def main():
    restarts = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    pages = S.load_manuscript()
    toks = [w for p in pages.values() for w in p]
    cnt = collections.Counter()
    for w in toks:
        for syl in syllabify(w):
            cnt[syl] += 1
    top = [s for s, _ in cnt.most_common(300)]
    cover = sum(cnt[s] for s in top) / sum(cnt.values())
    print(f"слогов в рукописи: {len(cnt)}, топ-300 покрывают {cover:.1%}")

    it = load_words("data/cucina.txt") + load_words("data/dante.txt")
    logp, unk = build_lm(it)
    dict_ = set(it)
    # пул слогов итальянского
    psyl = collections.Counter()
    for w in it[:60000]:
        for syl in syllabify(w):
            psyl[syl] += 1
    pool = [s for s, _ in psyl.most_common(300)]
    print(f"пул итальянских слогов: {len(pool)}")

    sample = random.Random(1).sample(toks, 6000)
    sample_syl = [syllabify(w) for w in sample]
    best_all = None
    for r in range(restarts):
        rnd = random.Random(100 + r)
        mapping = {s: rnd.choice(pool) for s in top}
        cur = score(mapping, sample_syl, logp, unk)
        best = (cur, dict(mapping))
        t0, t1 = 2.0, 0.05
        for step in range(4000):
            T = t0 * (t1 / t0) ** (step / 4000)
            s = rnd.choice(top)
            old = mapping[s]
            mapping[s] = rnd.choice(pool)
            new = score(mapping, sample_syl, logp, unk)
            if new >= cur or rnd.random() < math.exp((new - cur) / T):
                cur = new
                if new > best[0]:
                    best = (new, dict(mapping))
            else:
                mapping[s] = old
        print(f"рестарт {r}: лучший счёт {best[0]:.0f}", flush=True)
        if best_all is None or best[0] > best_all[0]:
            best_all = best

    mapping = best_all[1]
    dec = [("".join(mapping.get(syl, "") for syl in syllabify(w))) for w in toks]
    hits = sum(1 for w in dec if w in dict_)
    print(f"\nдоля слов в словаре после отжига: {hits}/{len(dec)} = {100*hits/len(dec):.1f}%")
    plain = [w for w in it if w]
    ph = sum(1 for w in plain if w in dict_)
    print(f"контроль (итальянский оригинал): {100*ph/len(plain):.1f}%")
    rnd2 = random.Random(5)
    rm = {s: rnd2.choice(pool) for s in top}
    rdec = [("".join(rm.get(syl, "") for syl in syllabify(w))) for w in toks]
    rh = sum(1 for w in rdec if w in dict_)
    print(f"контроль (случайное отображение): {100*rh/len(rdec):.1f}%")
    print("\nчто получилось (первые 300 знаков):")
    print(" ".join(dec)[:300])
    with open("results/raw/anneal.txt", "w", encoding="utf-8") as f:
        f.write(f"слогов {len(cnt)}, топ-300 покрывают {cover:.1%}\n")
        f.write(f"словарь после отжига: {100*hits/len(dec):.1f}%\n")
        f.write(f"итальянский оригинал: {100*ph/len(plain):.1f}%\n")
        f.write("случайное отображение: %.1f%%\n" % (100*rh/len(rdec)))
        f.write("\nсэмпл:\n" + " ".join(dec)[:2000] + "\n")


if __name__ == "__main__":
    main()
