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
"""Одна выгрузка: четыре уцелевших утверждения о рукописи против контролей.
A adjMI  B внутрисловная/стыковая MI  C новизна словаря  D числовой слой
Запуск из корня репозитория: python3 claims.py
"""
import json, re, math, collections


def clean_v(t):
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if x]


def load_ms():
    recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
    L = [[w for w in clean_v(r.get("text_clean") or "") if w]
         for r in recs if r.get("line_type") == "paragraph"]
    return [l for l in L if l]


def load_plain(path):
    raw = open(path, encoding="utf-8").read()
    return [w.lower() for w in re.findall(r"[A-Za-z]+", raw)]


def lineify(words, lo=6, hi=12):
    out, i, n = [], 0, len(words)
    while i < n:
        k = lo + (i % (hi - lo + 1))
        out.append(words[i:i + k])
        i += k
    return out


def mi(xs, ys):
    n = len(xs)
    if n < 50:
        return 0.0
    c = collections.Counter(zip(xs, ys))
    cx = collections.Counter(xs)
    cy = collections.Counter(ys)
    m = 0.0
    for (a, b), v in c.items():
        p = v / n
        m += p * math.log2(p / ((cx[a] / n) * (cy[b] / n)))
    return m


def compute(name, lines):
    gx, gy = [], []
    for l in lines:
        for w in l:
            for a, b in zip(w, w[1:]):
                gx.append(a)
                gy.append(b)
    wmi = mi(gx, gy)
    bx, by = [], []
    for l in lines:
        for i in range(len(l) - 1):
            a, b = l[i], l[i + 1]
            if a and b:
                bx.append(a[-1])
                by.append(b[0])
    bmi = mi(bx, by)
    words = [w for l in lines for w in l]
    seen = set()
    nov = []
    for i in range(0, len(words), 170):
        ch = words[i:i + 170]
        if len(ch) < 102:
            break
        new = sum(1 for w in ch if w not in seen)
        seen.update(ch)
        nov.append(100 * new / len(ch))
    # числовой слой: только многосимвольные последовательности римских цифр
    roman = sum(1 for w in words if re.fullmatch(r"[ivxlcdm]{2,}", w))
    return dict(name=name, tok=len(words), types=len(set(words)), wmi=wmi, bmi=bmi,
                nov_avg=(sum(nov) / len(nov) if nov else 0),
                nov_end=(sum(nov[-10:]) / min(10, len(nov)) if nov else 0),
                roman=1000 * roman / len(words))


def predictive(lines, lam=0.6, K=1.0):
    tr = [l for i, l in enumerate(lines) if i % 5]
    te = [l for i, l in enumerate(lines) if i % 5 == 0]
    uni = collections.Counter(w for l in tr for w in l)
    bi = collections.Counter((l[i], l[i + 1]) for l in tr for i in range(len(l) - 1))
    V = len(uni)
    N = sum(uni.values())

    def pu(w):
        return (uni[w] + 0.5) / (N + 0.5 * V)

    def p(a, w):
        pb = (bi[(a, w)] + K * pu(w)) / (uni[a] + K)
        return lam * pb + (1 - lam) * pu(w)

    b = sum(-math.log2(p(l[i - 1], l[i])) for l in te for i in range(1, len(l)))
    bn = sum(len(l) - 1 for l in te)
    u = sum(-math.log2(pu(w)) for l in te for w in l)
    un = sum(len(l) for l in te)
    return b / bn, u / un, ((u / un) - (b / bn)) / (u / un)


def main():
    ms = load_ms()
    corpora = [("рукопись", ms)]
    for f, name in (("data/pliny.txt", "Плиний"), ("data/cucina.txt", "Cucina"),
                    ("data/martino_epub.txt", "Martino"), ("data/latin.txt", "Цезарь")):
        try:
            corpora.append((name, lineify(load_plain(f))))
        except FileNotFoundError:
            pass

    print("| корпус | токенов | типов | внутри, бит | стык, бит | новизна ср | новизна конец | рим.‰ |")
    print("|---|---|---|---|---|---|---|---|")
    for name, lines in corpora:
        r = compute(name, lines)
        print("| %s | %d | %d | %.3f | %.3f | %.1f%% | %.1f%% | %.1f |" % (
            r["name"], r["tok"], r["types"], r["wmi"], r["bmi"],
            r["nov_avg"], r["nov_end"], r["roman"]))

    print()
    print("| корпус | биграмма, бит/слово | униграмма | выигрыш, бит | выигрыш, % |")
    print("|---|---|---|---|---|")
    for name, lines in corpora:
        b, u, g = predictive(lines)
        print("| %s | %.3f | %.3f | %+.3f | %+.1f%% |" % (name, b, u, u - b, 100 * g))


if __name__ == "__main__":
    main()
