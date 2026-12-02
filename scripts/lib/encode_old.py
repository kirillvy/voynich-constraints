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
"""Шифр «диск с омофонами»: латинский текст -> текст в духе Войнича.

Устройство XV века:
  * внешний обод — 20 букв латиницы;
  * внутренний обод — по 4 слога-омофона на каждую букву;
  * указатель сдвигается на каждом шаге (шестерёнка), поэтому одна и та же
    буква на разных позициях зашифрована по-разному;
  * пробелы ставятся по счёту (как в строке каталога), а не по словам.

Варианты сдвига: детерминированный (+1), по значению буквы, случайный.

Проверяем: получается ли из настоящего текста статистика рукописи —
h2, связь внутри слова, связь через пробел, доля гапаксов.

Запуск: python3 encode_old.py
"""
import json, math, random, re, collections, statistics as st

# ---------------------------------------------------------------- шифр
SILL = ["a", "ai", "aiin", "ar", "al", "am", "ar", "chal", "chel", "char",
        "chedy", "chey", "chol", "chor", "chy", "daiin", "dal", "dar", "dam",
        "dol", "dor", "dy", "edy", "eedy", "iin", "kaiin", "kchy", "l", "laiin",
        "ldy", "ly", "o", "okaiin", "okeedy", "okey", "ol", "or", "otaiin",
        "otedy", "paiin", "qaiin", "qo", "qokaiin", "qoky", "qotedy", "r",
        "raiin", "saiin", "shaiin", "shedy", "shey", "shody", "sor", "taiin",
        "tedy", "tol", "y", "ydy", "ytedy"]
AL = "abcdefghilmnopqrstuvx"          # 20 букв латиницы (j/w нет)

def build_table(seed=2):
    rnd = random.Random(seed)
    pool = SILL[:]
    rnd.shuffle(pool)
    H = {}
    for i, ch in enumerate(AL):
        H[ch] = pool[(i * 4) % len(pool):(i * 4) % len(pool) + 4]
        while len(H[ch]) < 4:                   # обёртка, если срез короткий
            H[ch].append(pool[(i * 4 + len(H[ch])) % len(pool)])
    return H

def norm(t):
    t = t.lower().replace("v", "u").replace("j", "i")
    return re.sub(r"[^a-z]", "", t)

def encode(text, H, mode="letter", seed=3, word_len=(1, 2)):
    rnd = random.Random(seed)
    pos = 0
    out = []
    n_word = 0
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
            if mode == "random":
                pos = rnd.randrange(0, 8)   # рука сбивает указатель на слове
    return "".join(out)

# ---------------------------------------------------------------- метрики
def clean(tok):
    t = re.sub(r"<[^>]*>", "", tok)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]

def load_voynich():
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    recs = [r for r in recs if r.get("line_type") == "paragraph"]
    lines = [[w for w in clean(r.get("text_clean") or "") if w] for r in recs]
    return [l for l in lines if len(l) >= 2]

def mi(ps, nulls=3):
    n = len(ps)
    if not n:
        return 0.0
    ax = collections.Counter(a for a, b in ps)
    by = collections.Counter(b for a, b in ps)
    ab = collections.Counter(ps)
    real = sum(c / n * math.log2(c * n / (ax[a] * by[b]))
               for (a, b), c in ab.items())
    out = []
    for _ in range(nulls):
        ys = [b for a, b in ps]
        random.shuffle(ys)
        c = collections.Counter(zip([a for a, b in ps], ys))
        out.append(sum(q / n * math.log2(q * n / (ax[a] * by[b]))
                       for (a, b), q in c.items()))
    return real - st.mean(out)

def report(name, lines):
    toks = [w for l in lines for w in l]
    if not toks:
        print("%-14s —" % name)
        return
    c = collections.Counter(toks)
    cur = collections.Counter()
    bi = collections.Counter()
    for s in ["".join(l) for l in lines]:
        for a, b in zip(s, s[1:]):
            cur[a] += 1
            bi[(a, b)] += 1
    hs = []
    for g, n in cur.items():
        if n < 30:
            continue
        row = [q for (a, b), q in bi.items() if a == g]
        ss = sum(row)
        hs.append((n, -sum(q / ss * math.log2(q / ss) for q in row)))
    W = sum(n for n, h in hs) or 1
    succ = sum(n * 2 ** h for n, h in hs) / W
    tot = sum(bi.values())
    top = sum(q for _, q in bi.most_common(10)) / tot * 100
    bnd = mi([(a[-1], b[0]) for l in lines for a, b in zip(l, l[1:]) if a and b])
    inn = mi([(x, y) for l in lines for w in l for x, y in zip(w, w[1:])])
    print("%-14s типов %5d  гапакс %3.0f%%  длина %4.2f  продолж %4.2f  "
          "топ10 %3.0f%%  |  стык %+.3f  внутри %.2f"
          % (name, len(c),
             100 * sum(1 for w, q in c.items() if q == 1) / len(c),
             st.mean([len(w) for w in toks]), succ, top, bnd, inn))

PATER = ("Pater noster qui es in caelis sanctificetur nomen tuum adveniat "
         "regnum tuum fiat voluntas tua sicut in caelo et in terra panem "
         "nostrum cotidianum da nobis hodie et dimitte nobis debita nostra "
         "sicut et nos dimittimus debitoribus nostris et ne nos inducas in "
         "temptationem sed libera nos a malo amen")

if __name__ == "__main__":
    random.seed(1)
    H = build_table()
    show = encode(PATER, H, mode="letter")
    print("Отче наш, закодированный диском (вариант «по букве»):\n")
    for i, w in enumerate(show.split()):
        if i % 9 == 0:
            print("\nP.%d   " % (i // 9 + 1), end="")
        print(w + " ", end="")
    print("\n")

    print("Сравнение статистики (латынь Плиния, ~6000 букв):\n")
    report("РУКОПИСЬ", load_voynich())
    lp = [l.strip() for l in open(corpus.path("pliny.txt"), errors="ignore")
          if l.strip()]
    src = " ".join(lp[:400])
    for mode in ("plus1", "letter", "random"):
        txt = encode(src, H, mode=mode)
        lines = [l.split() for l in txt.split("P.")[0].split("\n") if l.strip()]
        # режем на строки по ~8 слов
        words = txt.split()
        lines = [words[i:i + 8] for i in range(0, len(words), 8)]
        report("диск " + mode, lines)
