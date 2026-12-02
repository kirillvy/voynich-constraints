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
"""Проверка гипотезы «слово, распластанное по строке».

Строим вербозный гомофонический шифр по латинскому источнику и варьируем
ТОЛЬКО одно: где падают пробелы внутри потока глифов.

  V1 «внутри кода»  — пробелы ставятся в случайные позиции потока глифов,
                      в том числе внутрь кода одной буквы (буквальная версия);
  V2 «по буквам»    — пробелы только на границах кодов, токен = 1-3 буквы.

Метрики считаются тем же кодом, что и для рукописи, и сравниваются с целями,
которые даёт Rozanova & Temerev (2026) и мои собственные замеры.
"""
import json
import sys
import re
import random
import collections
import math

random.seed(20261201)

# ---------------- метрики ----------------
def entropy(xs):
    n = len(xs)
    c = collections.Counter(xs)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def h2_char(letters):
    s = "".join(letters)
    ctx = collections.defaultdict(collections.Counter)
    for a, b in zip(s[1:], s[2:]):
        ctx[a][b] += 1
    tot = sum(sum(c.values()) for c in ctx.values())
    if not tot:
        return 0.0
    return sum(m / tot * (-sum(v / m * math.log2(v / m) for v in c.values()))
               for c, m in [(c, sum(c.values())) for c in ctx.values()])


def mi_pairs(ps):
    n = len(ps)
    c = collections.Counter(ps)
    ca = collections.Counter(x for x, _ in ps)
    cb = collections.Counter(y for _, y in ps)
    return sum(v / n * math.log2((v / n) / ((ca[x] / n) * (cb[y] / n)))
               for (x, y), v in c.items())


def capped_mi(lines, cap=2000, reps=8):
    """Нулевая модель той же длины, что и реальная выборка, усредняется по reps."""
    cnt = collections.Counter(t for ws in lines for t in ws)
    keep = {t for t, _ in cnt.most_common(cap)}
    def f(t):
        return t if t in keep else "<other>"
    real = [(f(a), f(b)) for ws in lines for a, b in zip(ws, ws[1:])]
    base = mi_pairs(real)
    acc = 0.0
    for _ in range(reps):
        null = []
        for ws in lines:
            p = [f(x) for x in ws]
            random.shuffle(p)
            null += list(zip(p, p[1:]))
        acc += mi_pairs(null)
    return base - acc / reps, entropy([f(t) for ws in lines for t in ws])


def edge_mi(lines, reps=8):
    real = [(a[-1], b[0]) for ws in lines for a, b in zip(ws, ws[1:])]
    base = mi_pairs(real)
    acc = 0.0
    for _ in range(reps):
        null = []
        for ws in lines:
            p = ws[:]
            random.shuffle(p)
            null += [(a[-1], b[0]) for a, b in zip(p, p[1:])]
        acc += mi_pairs(null)
    return base - acc / reps


def battery(lines, name):
    toks = [t for ws in lines for t in ws]
    types = collections.Counter(toks)
    hap = sum(1 for v in types.values() if v == 1)
    adj, H = capped_mi(lines)
    return {
        "name": name,
        "lines": len(lines),
        "tokens": len(toks),
        "types": len(types),
        "hapax_pct": 100 * hap / len(types),
        "mean_len": sum(map(len, toks)) / len(toks),
        "tok_per_line": len(toks) / len(lines),
        "h2": h2_char(toks),
        "adj_mi_pct": 100 * adj / H if H else 0,
        "edge_mi": edge_mi(lines),
    }


def show(b):
    print("%-12s строк %5d | токенов %6d | типов %5d | гапаксов %4.0f%% | "
          "дл. %.2f | ток/стр %4.1f | h2 %.2f | adjMI %4.2f%% | edgeMI %.3f"
          % (b["name"], b["lines"], b["tokens"], b["types"], b["hapax_pct"],
             b["mean_len"], b["tok_per_line"], b["h2"], b["adj_mi_pct"], b["edge_mi"]))


# ---------------- рукопись ----------------
def clean(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]


corpus = []
for ln in open(corpus.path("eva_lines.jsonl")):
    d = json.loads(ln)
    ws = clean(d.get("text_clean") or d.get("text_raw") or "")
    if len(ws) >= 2:
        corpus.append(ws)

# ---------------- генератор ----------------
GLYPHS = list("abcdefghiklmnopqrstvxy")          # 22 глифа
SRC = sys.argv[1] if len(sys.argv) > 1 else "data/latin.txt"
print("источник:", SRC)
latin = open(SRC, encoding="utf-8", errors="ignore").read().lower()
latin = re.sub(r"[^a-z ]", " ", latin)
latin = re.sub(r"\s+", " ", latin)
LETTERS = sorted(set(latin.replace(" ", "")))
print("алфавит источника: %d букв; глифов: %d" % (len(LETTERS), len(GLYPHS)))


def make_codes(n_homophones=3, minlen=2, maxlen=3):
    codes = {}
    for ch in LETTERS:
        L = random.choice([minlen, minlen, maxlen])
        variants = set()
        while len(variants) < n_homophones:
            variants.add("".join(random.choice(GLYPHS) for _ in range(L)))
        codes[ch] = list(variants)
    return codes


CODES = make_codes()

# структурные коды: onset + гласная + coda из маленьких инвентарей
ONSETS = ["ch", "sh", "qo", "ok", "ot", "d", "s", "y", "p", "t"]
NUCLEI = ["o", "e", "a", "i"]
CODAS = ["l", "r", "n", "dy", "ol", "ar", "al", "ey"]


def make_structured(n_homophones=3):
    codes = {}
    for ch in LETTERS:
        v = []
        while len(v) < n_homophones:
            c = (random.choice(ONSETS) + random.choice(NUCLEI) + random.choice(CODAS))
            if c not in v:
                v.append(c)
        codes[ch] = v
    return codes


CODES_S = make_structured()


def encode_word(w):
    return "".join(random.choice(CODES[c]) for c in w if c in CODES)


def gen_inside(words, target_tokens):
    """V1: пробелы в случайных позициях потока глифов, в том числе внутри кода."""
    out = []
    for w in words:
        g = encode_word(w)
        if len(g) < 4:
            continue
        k = max(2, round(len(g) / 5.0))
        pts = sorted(random.sample(range(1, len(g)), min(k - 1, len(g) - 1)))
        prev = 0
        for p in pts + [len(g)]:
            piece = g[prev:p]
            if piece:
                out.append(piece)
            prev = p
        if len(out) >= target_tokens:
            break
    return out[:target_tokens]


def encode_word_s(w):
    return "".join(random.choice(CODES_S[c]) for c in w if c in CODES_S)


def gen_structured(words, target_tokens):
    """V3: структурные коды, пробелы только на границах кодов."""
    out = []
    for w in words:
        i = 0
        while i < len(w):
            k = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
            chunk = w[i:i + k]
            i += k
            t = "".join(encode_word_s(c) for c in chunk)
            if t:
                out.append(t)
            if len(out) >= target_tokens:
                return out[:target_tokens]
    return out[:target_tokens]


def gen_byletters(words, target_tokens):
    """V2: пробелы только на границах кодов; токен = 1-3 буквы."""
    out = []
    for w in words:
        i = 0
        while i < len(w):
            k = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
            chunk = w[i:i + k]
            i += k
            t = "".join(encode_word(c) for c in chunk)
            if t:
                out.append(t)
            if len(out) >= target_tokens:
                return out[:target_tokens]
    return out[:target_tokens]


def wrap(tokens, lens):
    lines, i = [], 0
    while i < len(tokens):
        n = random.choice(lens)
        chunk = tokens[i:i + n]
        if len(chunk) >= 2:
            lines.append(chunk)
        i += n
    return lines


# ---------------- прогон ----------------
words = [w for w in latin.split(" ") if w]
TARGET = len([t for ws in corpus for t in ws])
lens = [len(ws) for ws in corpus]

print("\n--- цели по рукописи и контролю ---")
show(battery(corpus, "VOYNICH"))

for name, gen in (("V1 внутри", gen_inside), ("V2 по буквам", gen_byletters),
                  ("V3 структурные", gen_structured)):
    toks = gen(words, TARGET)
    lines = wrap(toks, lens)
    show(battery(lines, name))


# ---------------- V4: смешанное разбиение ----------------
def gen_mixed(words, q, target_tokens, mean_len=4.95):
    """q — доля пробелов, притянутых к границе кода; остальные падают внутрь кода."""
    out = []
    for w in words:
        chars = [c for c in w if c in CODES_S]
        if not chars:
            continue
        codes = [random.choice(CODES_S[c]) for c in chars]
        g = "".join(codes)
        if len(g) < 5:
            continue
        bounds, acc = set(), 0
        for c in codes:
            acc += len(c)
            bounds.add(acc)
        k = max(2, round(len(g) / mean_len))
        pts = sorted(random.sample(range(1, len(g)), min(k - 1, len(g) - 1)))
        snapped = []
        for p in pts:
            if random.random() < q:
                p = min(bounds, key=lambda b: abs(b - p))
            snapped.append(max(1, min(len(g) - 1, p)))
        prev = 0
        for p in sorted(set(snapped)) + [len(g)]:
            if p > prev:
                out.append(g[prev:p])
            prev = p
        if len(out) >= target_tokens:
            break
    return out[:target_tokens]


print("\n--- смешанная модель: q = доля пробелов, притянутых к границе кода ---")
print("%-6s %7s %8s %8s %7s %8s %8s" % ("q", "типов", "гапак%", "дл.", "h2", "adjMI", "edgeMI"))
for q in (1.0, 0.98, 0.95, 0.90, 0.80, 0.60, 0.40, 0.20, 0.0):
    t = gen_mixed(words, q, TARGET)
    L2 = wrap(t, lens)
    b = battery(L2, "q=%.2f" % q)
    print("%-6.2f %7d %7.0f%% %8.2f %7.2f %7.2f%% %8.3f" % (
        q, b["types"], b["hapax_pct"], b["mean_len"], b["h2"], b["adj_mi_pct"], b["edge_mi"]))
