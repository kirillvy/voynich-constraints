#!/usr/bin/env python3
import os as _os
"""Генерация только из файлов устройства (device/), без обращения к корпусу.

Правило: закрытый класс (C самых частых слов) берётся свободно; остальной
список проходится очередью — слово забирается один раз и с вероятностью r
возвращается в очередь. Первая буква берётся из таблицы переходов по последней
букве предыдущего слова. C=100, r=0.30.

reset=True — на первом слове строки таблица не применяется (слово берётся
свободно): так рукопись ведёт себя на границе строк (см. results/device/reset.md).

Запуск: python3 device.py [seed]
"""
import sys, random, collections, importlib.util
from repo import find_file as _repo  # пути к файлам scripts/

spec = importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

# Имена файлов устройства. Скрипты передают эти константы, а не строки.
LEXICON = "device/lexicon.tsv"
TRANSITIONS = "device/transitions.tsv"
LENGTHS = "device/lengths.tsv"
WIDTHS = "device/widths.tsv"
WHEEL = "device/wheel.tsv"
PARAGRAPH_LINES = "device/paragraph_lines.tsv"

def path(name):
    """Путь к файлу устройства по имени (корень репозитория считается от этого файла)."""
    root = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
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

def gen(seed=1, nlines=4100, eps=0.0, mix=0.0, share=0.55, reset=False, tau=None):
    R = random.Random(seed)
    byfirst = collections.defaultdict(list)
    for wd, q in LEX: byfirst[wd[0]].append(wd)
    lex_sorted = sorted(LEX, key=lambda x: -x[1])
    closed = [wd for wd, q in lex_sorted[:C_CLOSED]]
    openq = [wd for wd, q in lex_sorted[C_CLOSED:]]
    R.shuffle(openq)
    byf_open = collections.defaultdict(list)
    for wd in openq: byf_open[wd[0]].append(wd)
    closed_w = {wd: q for wd, q in LEX}
    out, prev, used = [], "a", 0
    while len(out) < nlines:
        n = R.choice(LEN); ws = []
        if reset: prev = None
        for pos in range(n):
            use = 1.0
            if tau is not None and pos >= 1:
                use = __import__("math").exp(-(pos - 1) / float(tau))
            d = TR.get(prev) if (prev is not None and R.random() < use) else None; ch = None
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
                ws.append(wd); prev = wd[-1]
            else:
                avail = byf_open.get(ch, [])
                if avail:
                    wd = avail.pop(); ws.append(wd); prev = wd[-1]
                    if R.random() < RETURN: byf_open[ch].append(wd)
                else:
                    wd = R.choice(pool or closed); ws.append(wd); prev = wd[-1]
        out.append(ws)
    return out

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    L = gen(seed)
    for i, l in enumerate(L[:6]): print("P.%d    %s" % (i + 1, " ".join(l)))
    print()
    for s in (1, 2):
        w.report("из файлов %d" % s, gen(s))
