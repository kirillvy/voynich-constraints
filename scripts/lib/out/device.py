import os as _os

"""Генерация только из файлов устройства (`data/device_v1/`), без обращения к корпусу.

Правило: закрытый класс (C самых частых слов) берётся свободно; остальной
список проходится очередью — слово забирается один раз и с вероятностью r
возвращается в очередь. Первая буква берётся из таблицы переходов по последней
букве предыдущего слова. C=100, r=0.30.

reset=True — на первом слове строки таблица не применяется (слово берётся
свободно): так рукопись ведёт себя на границе строк (см. results/device/reset.md).

Запуск: ./run -m scripts.lib.out.device [seed]
"""
import collections
import random
import sys

from scripts.mechanisms.wheels import wheel_final as w

# Имена файлов устройства. Скрипты передают эти константы, а не строки.
LEXICON = "device_v1/lexicon.tsv"
TRANSITIONS = "device_v1/transitions.tsv"
LENGTHS = "device_v1/lengths.tsv"
WIDTHS = "device_v1/widths.tsv"
WHEEL = "device_v1/wheel.tsv"
PARAGRAPH_LINES = "device_v1/paragraph_lines.tsv"

def path(name):
    """Путь к файлу устройства по имени (`data/` считается от корня репозитория)."""
    from scripts import REPO
    root = _os.path.join(REPO, "data")
    return _os.path.join(root, name)

def load(path):
    with open(path, encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        return [dict(zip(head, l.rstrip("\n").split("\t"))) for l in f]

LEX = [(r["word"], int(r["count"])) for r in load(path(LEXICON))]
TR = collections.defaultdict(dict)
for r in load(path(TRANSITIONS)):
    TR[r["last_glyph"]][r["first_glyph"]] = float(r["p"])
LEN = [int(r["words_per_line"]) for r in load(path(LENGTHS))
       for _ in range(int(r["lines"]))]

C_CLOSED = 100
RETURN = 0.30

# Алфавит устройства: все знаки, встречающиеся в его списке. Ротация
# сдвигает знак по этому кольцу, поэтому порядок должен быть стабильным.
ALPHA = sorted({c for wd, _q in LEX for c in wd})
IDX = {c: i for i, c in enumerate(ALPHA)}


def _rotate(wd, shift, kind):
    """Сдвиг знаков слова по кольцу ALPHA.

    kind: "word"  — всё слово на один сдвиг;
          "pos"   — сдвиг растёт с позицией знака;
          "first" — только первый знак (стык таблицы при этом ломается);
          "inner" — всё, кроме первого (стык сохраняется).
    """
    out = []
    for i, c in enumerate(wd):
        if kind == "pos":
            sh = shift + i
        elif kind == "first":
            sh = shift if i == 0 else 0
        elif kind == "inner":
            sh = shift if i else 0
        else:
            sh = shift
        out.append(ALPHA[(IDX[c] + sh) % len(ALPHA)])
    return "".join(out)


def gen(seed=1, nlines=4100, eps=0.0, mix=0.0, share=0.55, reset=False, tau=None,
        rot=0, rot_kind="word", rot_step=1, c=C_CLOSED, qcap=0, lex=None, tr=None,
        key=None):
    R = random.Random(seed)
    lex = lex if lex is not None else LEX
    tr = tr if tr is not None else TR
    byfirst = collections.defaultdict(list)
    for wd, q in lex: byfirst[wd[0]].append(wd)
    lex_sorted = sorted(lex, key=lambda x: -x[1])
    closed = [wd for wd, q in lex_sorted[:c]]
    openq = [wd for wd, q in lex_sorted[c:]]
    R.shuffle(openq)
    byf_open = collections.defaultdict(list)
    for wd in openq: byf_open[wd[0]].append(wd)
    closed_w = {wd: q for wd, q in lex}
    out, prev, _used = [], "a", 0
    state = 0
    while len(out) < nlines:
        n = R.choice(LEN); ws = []
        if reset: prev = None
        for pos in range(n):
            use = 1.0
            if tau is not None and pos >= 1:
                use = __import__("math").exp(-(pos - 1) / float(tau))
            d = tr.get(prev) if (prev is not None and R.random() < use) else None; ch = None
            if d and R.random() >= eps:
                r = R.random(); acc = 0.0
                for y, p in d.items():
                    acc += p
                    if r <= acc: ch = y; break
            if ch is None or R.random() < mix:
                ch = R.choices(list(byfirst), weights=[sum(1 for _ in byfirst[k]) or 1 for k in byfirst])[0]
            pool = [x for x in closed if x[0] == ch]
            if pool and R.random() < share:
                wd = R.choices(pool, weights=[closed_w[x] for x in pool])[0]
            else:
                avail = byf_open.get(ch, [])
                if avail:
                    wd = avail.pop()
                    if R.random() < RETURN:
                        q = byf_open[ch]
                        if qcap and len(q) >= qcap: q.pop(0)
                        q.append(wd)
                else:
                    wd = R.choice(pool or closed)
            if rot:
                wd = _rotate(wd, state % len(ALPHA), rot_kind)
                state += rot_step
            ws.append(wd); prev = key(wd) if key else wd[-1]
        out.append(ws)
    return out

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    L = gen(seed)
    for i, l in enumerate(L[:6]): print("P.%d    %s" % (i + 1, " ".join(l)))
    print()
    for s in (1, 2):
        w.report("из файлов %d" % s, gen(s))
