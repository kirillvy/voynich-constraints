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
"""Нейрo-зонд на MLX: есть ли структура дальше n-грамм?

Сравниваем три корпуса одинакового объёма при одинаковой ёмкости модели
и двух длинах контекста: 32 символа (~одна строка) и 128 (~три строки).

  * если 128 не лучше 32 — структуры длиннее строки нет;
  * если имитация учится так же легко, как рукопись, — локальная структура
    рукописи не богаче синтетической.

Запуск:
  PYTHONPATH=.pylibs /opt/homebrew/bin/python3.12 nn_probe.py
"""
import json
import re
import math
import random
import collections

import os
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten

random.seed(7)
mx.random.seed(7)


# ---------------------------------------------------------------- данные
def clean(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]


pages = collections.defaultdict(list)
for ln in open(corpus.path("eva_lines.jsonl")):
    d = json.loads(ln)
    ws = clean(d.get("text_clean") or d.get("text_raw") or "")
    if len(ws) >= 2:
        pages[d["page_id"]].append(ws)
voy_lines = [ws for p in pages.values() for ws in p]
N_TOK = sum(len(ws) for ws in voy_lines)
lens = [len(ws) for ws in voy_lines]

# имитация тем же генератором, что и раньше
ONSETS = ["ch", "sh", "qo", "ok", "ot", "d", "s", "y", "p", "t"]
NUCLEI = ["o", "e", "a", "i"]
CODAS = ["l", "r", "n", "dy", "ol", "ar", "al", "ey"]
lat_txt = open(corpus.path("antidot.txt"), encoding="utf-8", errors="ignore").read().lower()
lat_txt = re.sub(r"[^a-z ]", " ", lat_txt)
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
enc = lambda w: "".join(random.choice(CODES[c]) for c in w if c in CODES)
imi_toks = []
while len(imi_toks) < N_TOK:
    w = random.choice(lat_words)
    chars = [c for c in w if c in CODES]
    i = 0
    while i < len(chars):
        k = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
        imi_toks.append("".join(enc(c) for c in chars[i:i + k]))
        i += k
imi_toks = imi_toks[:N_TOK]
imi_lines, i = [], 0
while i < len(imi_toks):
    n = random.choice(lens)
    ch = imi_toks[i:i + n]
    if len(ch) >= 2:
        imi_lines.append(ch)
    i += n

caesar = re.findall(r"[a-z]+", re.sub(r"[^a-z ]", " ", open(corpus.path("latin.txt"), encoding="utf-8", errors="ignore").read().lower()))
all_lat = lat_words + caesar
lat_lines, i = [], 0
while i < len(all_lat) and sum(len(x) for x in lat_lines) < N_TOK:
    n = random.choice(lens)
    ch = all_lat[i:i + n]
    if len(ch) >= 2:
        lat_lines.append(ch)
    i += n


def text_of(lines):
    return "\n".join(" ".join(ws) for ws in lines)


def split_pages(lines, pages_map=None):
    ids = sorted(pages)
    random.shuffle(ids)
    cut = int(0.8 * len(ids))
    tr = [ws for p in ids[:cut] for ws in pages[p]]
    va = [ws for p in ids[cut:] for ws in pages[p]]
    return tr, va


def split_blocks(lines, size=20):
    blocks = [lines[i:i + size] for i in range(0, len(lines), size)]
    idx = list(range(len(blocks)))
    random.shuffle(idx)
    cut = int(0.8 * len(idx))
    return ([l for j in idx[:cut] for l in blocks[j]],
            [l for j in idx[cut:] for l in blocks[j]])


voy_tr, voy_va = split_pages(None)
imi_tr, imi_va = split_blocks(imi_lines)
lat_tr, lat_va = split_blocks(lat_lines)

CORP = {"ВОЙНИЧ": (text_of(voy_tr), text_of(voy_va)),
        "ИМИТАЦИЯ": (text_of(imi_tr), text_of(imi_va)),
        "ЛАТЫНЬ": (text_of(lat_tr), text_of(lat_va))}

ALPHABET = sorted(set("".join(t for a, b in CORP.values() for t in (a, b))))
STOI = {c: i for i, c in enumerate(ALPHABET)}
V = len(ALPHABET)
print("алфавит: %d символов" % V)
for k, (a, b) in CORP.items():
    print("  %-9s обучение %6d симв., валидация %6d" % (k, len(a), len(b)))


# ---------------------------------------------------------------- модель
class Attn(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.h = h
        self.qkv = nn.Linear(d, 3 * d, bias=False)
        self.out = nn.Linear(d, d, bias=False)

    def __call__(self, x, mask):
        B, T, D = x.shape
        qkv = self.qkv(x).reshape(B, T, 3, self.h, D // self.h)
        q = qkv[:, :, 0].transpose(0, 2, 1, 3)
        k = qkv[:, :, 1].transpose(0, 2, 1, 3)
        v = qkv[:, :, 2].transpose(0, 2, 1, 3)
        s = (q @ k.transpose(0, 1, 3, 2)) / math.sqrt(D // self.h)
        a = mx.softmax(s + mask, axis=-1)
        o = (a @ v).transpose(0, 2, 1, 3).reshape(B, T, D)
        return self.out(o)


class Block(nn.Module):
    def __init__(self, d, h, drop=0.1):
        super().__init__()
        self.ln1 = nn.LayerNorm(d)
        self.ln2 = nn.LayerNorm(d)
        self.attn = Attn(d, h)
        self.fc1 = nn.Linear(d, 4 * d)
        self.fc2 = nn.Linear(4 * d, d)
        self.drop = nn.Dropout(drop)

    def __call__(self, x, mask):
        x = x + self.drop(self.attn(self.ln1(x), mask))
        x = x + self.drop(self.fc2(nn.gelu(self.fc1(self.ln2(x)))))
        return x


class LM(nn.Module):
    def __init__(self, vocab, d, h, nlayer, ctx):
        super().__init__()
        self.tok = nn.Embedding(vocab, d)
        self.pos = nn.Embedding(ctx, d)
        self.blocks = [Block(d, h) for _ in range(nlayer)]
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab, bias=False)

    def __call__(self, x, mask):
        T = x.shape[1]
        h = self.tok(x) + self.pos(mx.arange(T)[None, :])
        for b in self.blocks:
            h = b(h, mask)
        return self.head(self.ln(h))


def causal_mask(T):
    m = mx.full((1, 1, T, T), -1e9)
    return mx.triu(m, k=1)


def batches(ids, T, bs):
    n = len(ids) - T - 1
    while True:
        off = [random.randrange(n) for _ in range(bs)]
        x = mx.array([[ids[o + j] for j in range(T)] for o in off])
        y = mx.array([[ids[o + j + 1] for j in range(T)] for o in off])
        yield x, y


def run(name, T, steps=700, d=128, h=4, L=2, bs=32, lr=3e-4, seed=0):
    mx.random.seed(seed)
    tr_txt, va_txt = CORP[name]
    tr = [STOI[c] for c in tr_txt if c in STOI]
    va_ids = [STOI[c] for c in va_txt if c in STOI]
    model = LM(V, d, h, L, T)
    nparam = sum(x.size for _, x in tree_flatten(model.parameters()))
    mask = causal_mask(T)
    opt = optim.AdamW(learning_rate=lr, weight_decay=0.01)

    def loss_fn(m, x, y):
        logits = m(x, mask)
        return nn.losses.cross_entropy(logits.reshape(-1, V), y.reshape(-1)).mean()

    lg = nn.value_and_grad(model, loss_fn)
    gen = batches(tr, T, bs)
    best = 1e9
    for step in range(steps):
        x, y = next(gen)
        loss, grads = lg(model, x, y)
        opt.update(model, grads)
        mx.eval(model.parameters(), opt.state)
        if step % 100 == 99 or step == steps - 1:
            # валидация: нечётные окна
            tot, n = 0.0, 0
            for o in range(0, len(va_ids) - T - 1, T):
                xb = mx.array([va_ids[o:o + T]])
                yb = mx.array([va_ids[o + 1:o + T + 1]])
                tot += loss_fn(model, xb, yb).item() * T
                n += T
            bpch = tot / n / math.log(2)
            best = min(best, bpch)
            print("    %s T=%3d шаг %4d  val %.2f бит/симв" % (name, T, step + 1, bpch))
    print("  %-9s T=%3d  params %6d  итог %.2f бит/симв (лучший %.2f)" %
          (name, T, nparam, bpch, best))
    return best


print("\n=== обучение ===")
res = {}
for name in CORP:
    for T in (32, 128):
        res[(name, T)] = run(name, T, steps=int(os.environ.get('STEPS','700')), seed=hash((name, T)) % 1000)

print("\n=== сводка: бит на символ на валидации ===")
print("%-10s %10s %10s %10s" % ("", "T=32", "T=128", "выигрыш"))
for name in CORP:
    a = res[(name, 32)]
    b = res[(name, 128)]
    print("%-10s %10.2f %10.2f %10.2f" % (name, a, b, a - b))
