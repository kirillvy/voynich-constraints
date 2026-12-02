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
"""Проверка устройства на отложенных страницах: 80% страниц — обучение, 20% — проверка.
Вопрос: предсказывает ли машина то, чего в ней нет, или только пересчитывает виденное.
"""
import collections, importlib.util, json, random, re


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def clean_v(t):
    t = re.sub(r"<[^>]*>", "", t); t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if x]


def manuscript_lines():
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    out = []
    for r in recs:
        if r.get("line_type") != "paragraph":
            continue
        ws = [w for w in clean_v(r.get("text_clean") or "") if w]
        if ws:
            out.append((r["page_id"], ws))
    return out


def build(lines):
    lex = collections.Counter(w for _, l in lines for w in l)
    lex_sorted = [(w, c) for w, c in lex.most_common()]
    tr_raw = collections.defaultdict(collections.Counter)
    for _, l in lines:
        for a, b in zip(l, l[1:]):
            tr_raw[a[-1]][b[0]] += 1
    tr = {}
    for a, d in tr_raw.items():
        s = sum(d.values())
        tr[a] = {b: v / s for b, v in d.items()}
    lens = [len(l) for _, l in lines]
    return lex_sorted, tr, lens


def gen(lex, tr, lens, Cc=200, r=0.30, eps=0.10, share=0.35, seed=1, nlines=4100):
    R = random.Random(seed)
    closed = [w for w, _ in lex[:Cc]]
    openq = [w for w, _ in lex[Cc:]]
    R.shuffle(openq)
    byf = collections.defaultdict(list)
    for w in openq:
        byf[w[0]].append(w)
    out, prev = [], "a"
    while len(out) < nlines:
        n = R.choice(lens); ws = []
        for _ in range(n):
            d = tr.get(prev); ch = None
            if d and R.random() >= eps:
                rr = R.random(); acc = 0.0
                for y, p in d.items():
                    acc += p
                    if rr <= acc: ch = y; break
            if ch is None:
                live = [k for k, v in byf.items() if v]
                if live:
                    ch = R.choices(live, weights=[len(byf[k]) for k in live])[0]
                else:
                    ch = R.choice(closed)[0]
            pool = [x for x in closed if x[0] == ch]
            if pool and R.random() < share:
                ws.append(R.choice(pool)); prev = ws[-1][-1]
            else:
                avail = byf.get(ch, [])
                if avail:
                    w = avail.pop(); ws.append(w); prev = w[-1]
                    if R.random() < r: byf[ch].append(w)
                else:
                    w = R.choice(pool or closed); ws.append(w); prev = w[-1]
        out.append(ws)
    return [w for l in out for w in l]


def report(name, train, test):
    lex, tr, lens = build(train)
    LEX = set(w for w, _ in lex)
    gen_toks = gen(lex, tr, lens)
    GEN = collections.Counter(gen_toks)
    tt = [w for _, l in test for w in l]
    cov = 100 * sum(1 for w in tt if w in LEX) / len(tt)
    unseen = collections.Counter(w for w in tt if w not in LEX)
    unseen_tok = sum(unseen.values())
    hit = sum(1 for w in unseen if w in GEN)
    hit_tok = sum(v for w, v in unseen.items() if w in GEN)
    print("%-22s обучение: %d типов | тест: %d токенов, покрытие словарём %.1f%% | невиданных типов %d (%d токенов), из них предсказано %d (%.1f%% типов, %.1f%% токенов)" % (
        name, len(lex), len(tt), cov, len(unseen), unseen_tok, hit, 100 * hit / max(1, len(unseen)), 100 * hit_tok / max(1, unseen_tok)))
    return dict(cover=cov, unseen=len(unseen), unseen_tok=unseen_tok, hit=hit, hit_tok=hit_tok)


def main():
    lines = manuscript_lines()
    pages = sorted({p for p, _ in lines})
    test_pages = set(pages[::5])
    train = [(p, l) for p, l in lines if p not in test_pages]
    test = [(p, l) for p, l in lines if p in test_pages]
    print("страниц всего %d, тест %d" % (len(pages), len(test_pages)))
    a = report("рукопись (80/20)", train, test)
    # контроль: устройство из Cucina против тех же тестовых страниц
    raw = open(corpus.path("cucina.txt"), encoding="utf-8").read()
    w = [x.lower() for x in re.findall(r"[A-Za-z]+", raw)]
    lines2, i = [], 0
    while i < len(w):
        k = 6 + (i % 7); lines2.append(("p", w[i:i + k])); i += k
    b = report("Cucina против тех же", lines2, test)
    json.dump({"ms": a, "cucina": b}, open("results/raw/holdout.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
