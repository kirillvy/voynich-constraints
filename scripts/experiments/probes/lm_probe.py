from scripts.lib.out import corpus
from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    LOWER_RUN,
    NOT_LETTER_DOT,
    NOT_LOWER_SPACE,
    TAGS,
)

"""Зонд сложности: сколько бит на символ остаётся после модели заданной ёмкости.

Аналог «модель запомнила дорожные работы»: большая модель запоминает строки, и её
перплексия ничего не говорит о структуре. Поэтому ёмкость задаётся порядком n-граммы
(её видно и можно сравнивать), обучение — на 80% строк, оценка — на 20%
(для рукописи сплит по страницам, а не по строкам).

Главное — перекрёстная матрица: сколько стоит настоящий текст под моделью,
обученной на имитации. Если не дороже, чем под моделью, обученной на самом тексте,
значит локальной структуры сверх имитации в рукописи нет.
"""
import collections
import json
import math
import random
import re

random.seed(20261201)


# ---------------------------------------------------------------- данные
def clean(t):
    t = TAGS.sub("", t)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in NOT_LETTER_DOT.sub(".", t).split(".") if w]


pages = collections.defaultdict(list)
for ln in open(corpus.path(corpus.EVA_LINES)):
    d = json.loads(ln)
    ws = clean(d.get("text_clean") or d.get("text_raw") or "")
    if len(ws) >= 2:
        pages[d["page_id"]].append(ws)
voy = [ws for p in pages.values() for ws in p]
N_TOK = sum(len(ws) for ws in voy)
lens = [len(ws) for ws in voy]

# ---------------------------------------------------------------- имитация
from scripts.lib.out import report as rep  # вывод
from scripts.lib.text import inventory as _inv  # единый инвентарь

ONSETS = _inv.ONS_BASE
NUCLEI = _inv.NUCLEI
CODAS = _inv.COD_BASE

lat_txt = open(corpus.path(corpus.ANTIDOT), encoding="utf-8", errors="ignore").read().lower()
lat_txt = NOT_LOWER_SPACE.sub(" ", lat_txt)
lat_words = lat_txt.split()
LETTERS = sorted(set("".join(lat_words)))


def make_codes(n=3):
    out = {}
    for ch in LETTERS:
        v = []
        while len(v) < n:
            c = random.choice(ONSETS) + random.choice(NUCLEI) + random.choice(CODAS)
            if c not in v:
                v.append(c)
        out[ch] = v
    return out


CODES = make_codes()


def encode(w):
    return "".join(random.choice(CODES[c]) for c in w if c in CODES)


def gen_lines(n_tokens):
    toks = []
    while len(toks) < n_tokens:
        w = random.choice(lat_words)
        chars = [c for c in w if c in CODES]
        if not chars:
            continue
        i = 0
        while i < len(chars):
            k = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
            toks.append("".join(encode(c) for c in chars[i:i + k]))
            i += k
    toks = toks[:n_tokens]
    out, i = [], 0
    while i < len(toks):
        n = random.choice(lens)
        ch = toks[i:i + n]
        if len(ch) >= 2:
            out.append(ch)
        i += n
    return out


imi = gen_lines(N_TOK)

caesar = re.findall(LOWER_RUN, NOT_LOWER_SPACE.sub(" ", open(corpus.path(corpus.LATIN), encoding="utf-8", errors="ignore").read().lower()))
lat_words = lat_words + caesar
lat, i = [], 0
while i < len(lat_words) and sum(len(x) for x in lat) < N_TOK:
    n = random.choice(lens)
    ch = lat_words[i:i + n]
    if len(ch) >= 2:
        lat.append(ch)
    i += n

# ---------------------------------------------------------------- сплиты
def split_pages():
    ids = sorted(pages)
    random.shuffle(ids)
    cut = int(0.8 * len(ids))
    return ([ws for p in ids[:cut] for ws in pages[p]],
            [ws for p in ids[cut:] for ws in pages[p]])


def split_lines(lines, size=20):
    blocks = [lines[i:i + size] for i in range(0, len(lines), size)]
    idx = list(range(len(blocks)))
    random.shuffle(idx)
    cut = int(0.8 * len(idx))
    return ([l for j in idx[:cut] for l in blocks[j]],
            [l for j in idx[cut:] for l in blocks[j]])


# ---------------------------------------------------------------- модель
class CharLM:
    def __init__(self, order=6, D=0.75):
        self.order = order
        self.D = D
        self.c = [collections.Counter() for _ in range(order + 1)]
        self.ctx = [collections.Counter() for _ in range(order + 1)]
        self.dist = [collections.Counter() for _ in range(order + 1)]

    def train(self, seqs):
        o = self.order
        for s in seqs:
            s = "\x00" * o + s
            for i in range(o, len(s)):
                for k in range(o + 1):
                    self.c[k][s[i - k:i + 1]] += 1
                    self.ctx[k][s[i - k:i]] += 1
        for k in range(o + 1):
            for g in self.c[k]:
                self.dist[k][g[:-1]] += 1
        self.uni = self.c[0]
        self.N = sum(self.uni.values())
        self.V = len(self.uni)

    def logp(self, ch, hist, o):
        p = (self.uni[ch] + 0.5) / (self.N + 0.5 * self.V)
        for k in range(1, o + 1):
            ctx = hist[-k:]
            ck = self.ctx[k].get(ctx, 0)
            if not ck:
                continue
            cwk = self.c[k].get(ctx + ch, 0)
            p = max(cwk - self.D, 0) / ck + (self.D * self.dist[k].get(ctx, 1) / ck) * p
        return math.log2(max(p, 1e-12))

    def bits(self, seqs, o):
        O = self.order
        tot, n = 0.0, 0
        for s in seqs:
            s = "\x00" * O + s
            for i in range(O, len(s)):
                tot -= self.logp(s[i], s[max(0, i - o):i], o)
                n += 1
        return tot / n


def stream(lines):
    return [" ".join(ws) for ws in lines]


tr_v, te_v = split_pages()
tr_i, te_i = split_lines(imi)
tr_l, te_l = split_lines(lat)
S = {"ВОЙНИЧ": (stream(tr_v), stream(te_v)),
     "ИМИТАЦИЯ": (stream(tr_i), stream(te_i)),
     "ЛАТЫНЬ": (stream(tr_l), stream(te_l))}

print("строк обучение/тест: рукопись %d/%d, имитация %d/%d, латынь %d/%d" % (
    len(tr_v), len(te_v), len(tr_i), len(te_i), len(tr_l), len(te_l)))

rep.note("\n=== бит на символ: сколько объясняет модель порядка k ===")
print("%-10s" % "" + "".join("%7s" % ("k=%d" % k) for k in range(1, 7)))
M = {}
for name, (trn, tst) in S.items():
    m = CharLM(order=6)
    m.train(trn)
    M[name] = m
    print("%-10s" % name + "".join("%7.2f" % m.bits(tst, k) for k in range(1, 7)))

rep.note("\n=== почему кривая ломается: доля n-грамм теста, не виденных в обучении ===")
print("%-10s" % "" + "".join("%7s" % ("k=%d" % k) for k in range(1, 7)))
for name, (trn, tst) in S.items():
    m = M[name]
    row = []
    for k in range(1, 7):
        unseen = tot = 0
        for s0 in tst:
            s0 = "\x00" * 6 + s0
            for i in range(6, len(s0)):
                if m.ctx[k].get(s0[i - k:i], 0) == 0 or m.c[k].get(s0[i - k:i + 1], 0) == 0:
                    unseen += 1
                tot += 1
        row.append(100 * unseen / tot)
    print("%-10s" % name + "".join("%6.0f%%" % x for x in row))
