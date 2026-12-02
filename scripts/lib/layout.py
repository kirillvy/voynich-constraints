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
"""Раскладка: строка кончается не по распределению длин, а по ширине абзаца.

Рукопись писалась в прямоугольник, который задаёт рисунок: ширина абзаца —
медиана 63 знака (10–90%: 42–76), строки заполнены на 84%, край неровный,
поэтому ширина строки гуляет вокруг ширины абзаца; последняя строка абзаца
короткая (в среднем 35 знаков против 52).

Запуск: python3 layout.py [seed]
"""
import json, re, random, collections, statistics, importlib.util

spec = importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)


def clean(t):
    t = re.sub(r"<[^>]*>", "", t); t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if x]


def load(p):
    rows = [l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8")]
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def manuscript():
    """Абзацы рукописи: список абзацев, в каждом список строк (строк)."""
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    out, cur = [], []
    for r in recs:
        if r.get("line_type") != "paragraph": continue
        if "<%>" in (r.get("markers") or []) and cur: out.append(cur); cur = []
        ws = [x for x in clean(r.get("text_clean") or "") if x]
        if ws: cur.append(" ".join(ws))
    if cur: out.append(cur)
    return [p for p in out if len(p) >= 2]


LEX = [(r["word"], int(r["count"])) for r in load("device/lexicon.tsv")]
TR = collections.defaultdict(dict)
for r in load("device/transitions.tsv"):
    TR[r["last_glyph"]][r["first_glyph"]] = float(r["p"])
WIDTHS = [int(r["paragraph_width_chars"]) for r in load("device/widths.tsv")
          for _ in range(int(r["paragraphs"]))]
PLINES = [int(r["lines_in_paragraph"]) for r in load("device/paragraph_lines.tsv")
          for _ in range(int(r["paragraphs"]))]
LEN = [int(r["words_per_line"]) for r in load("device/lengths.tsv")
       for _ in range(int(r["lines"]))]
BY = collections.defaultdict(list)
for wd, q in LEX: BY[wd[0]].append(wd)


def _next(R, prev, queue):
    d = TR.get(prev); ch = None
    if d:
        r = R.random(); acc = 0.0
        for y, p in d.items():
            acc += p
            if r <= acc: ch = y; break
    if ch is None: ch = R.choice(list(BY))
    for i, wd in enumerate(queue):
        if wd[0] == ch: queue.pop(i); return wd
    return R.choice(BY[ch])


def gen_wrap(seed=1, npar=740, scale=0.88, soft=0.08, first=1.17, last=0.72):
    R = random.Random(seed)
    queue = [wd for wd, q in LEX for _ in range(q)]
    R.shuffle(queue)
    prev, out = "a", []
    for _ in range(npar):
        W, n = R.choice(WIDTHS), R.choice(PLINES)
        par = []
        for k in range(n):
            f = R.gauss(1.0, soft)
            if k == 0: f *= first
            if k == n - 1 and n > 2: f *= last
            target = max(10, int(round(W * scale * max(0.5, min(1.4, f)))))
            ws, ln = [], 0
            while True:
                wd = _next(R, prev, queue)
                if ws and ln + len(wd) + len(ws) > target:
                    queue.insert(R.randrange(len(queue)), wd)  # вернуть в список
                    break
                ws.append(wd); ln += len(wd); prev = wd[-1]
            par.append(" ".join(ws))
        out.append(par)
    return out


def gen_global(seed=1, npar=740):
    """Как раньше: длина строки из общего распределения, не из абзаца."""
    R = random.Random(seed)
    queue = [wd for wd, q in LEX for _ in range(q)]
    R.shuffle(queue)
    prev, out = "a", []
    for _ in range(npar):
        par = []
        for _ in range(R.choice(PLINES)):
            ws = []
            for _ in range(R.choice(LEN)):
                wd = _next(R, prev, queue); ws.append(wd); prev = wd[-1]
            par.append(" ".join(ws))
        out.append(par)
    return out


def layout_stats(pars):
    cvs, fills, nws = [], [], []
    for p in pars:
        L = [len(x) for x in p]
        if len(L) >= 3: cvs.append(statistics.stdev(L) / statistics.mean(L))
        for x in L: fills.append(x / max(L))
        nws.extend(len(x.split()) for x in p)
    return statistics.mean(cvs), statistics.mean(fills), statistics.mean(nws)


def main(seed=1):
    ms = manuscript()
    c1, f1, n1 = layout_stats(ms)
    print("рукопись:  CV внутри абзаца %.3f  заполн %.3f  слов/стр %.2f" % (c1, f1, n1))
    w.report("РУКОПИСЬ", [x.split() for p in ms for x in p])
    for name, gen in (("длины из общего распределения", gen_global),
                      ("перенос по ширине абзаца", gen_wrap)):
        pars = gen(seed)
        w.report("ГЕНЕРАТОР " + name, [x.split() for p in pars for x in p])
        c, f, n = layout_stats(pars)
        print("   раскладка: CV %.3f  заполн %.3f  слов/стр %.2f" % (c, f, n))


if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
