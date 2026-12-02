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
"""Скоропись и сокращения: три эксперимента, на которых держится один тезис.

1. Дипломатическая запись против раскрытой (cremma-medieval-lat).
2. Порча обычными сокращениями по уровням L0..L4.
3. Лигатуры: частая триграмма заменяется одним знаком (20/50/100 знаков).

Печатает таблицу и сохраняет results/mechanisms/shorthand.md.
"""
import re, glob, collections, math, random, sys
import xml.etree.ElementTree as ET

def load_cremma():
    dipp, expp = [], []
    for f in sorted(glob.glob("corpora/cremma-medieval-lat/data/*/*.xml")):
        if f.endswith(".chocomufin.xml"): continue
        try: root = ET.parse(f).getroot()
        except Exception: continue
        for el in root.iter():
            if not el.tag.endswith("String"): continue
            t = el.get("CONTENT") or ""
            if not t: continue
            dipp.extend(t.split())
            keep = set("abcdefghijklmnopqrstuvwxyz")
            w = "".join(ch for ch in t.lower() if ch in keep)
            expp.extend(w.split())
    return dipp, expp

def h2(words):
    c = collections.Counter()
    for w in words:
        s = " " + w + " "
        for a, b in zip(s, s[1:]): c[(a, b)] += 1
    tot = sum(c.values()); prev = collections.Counter()
    for (a, b), n in c.items(): prev[a] += n
    return -sum(n/tot*math.log2(n/prev[a]) for (a, b), n in c.items())

def within(words):
    c1 = collections.Counter(); c2 = collections.Counter(); cn = collections.Counter()
    for w in words:
        for i, g in enumerate(w):
            c1[g] += 1
            if i: c2[g] += 1; cn[(w[i-1], g)] += 1
    n = sum(c2.values()); N = sum(c1.values())
    return sum(k/n*math.log2((k/n)/((c1[a]/N)*(c2[b]/n))) for (a, b), k in cn.items())

def bound(words):
    c1 = collections.Counter(); c2 = collections.Counter(); cn = collections.Counter()
    for a, b in zip(words, words[1:]):
        if not a or not b: continue
        c1[a[-1]] += 1; c2[b[0]] += 1; cn[(a[-1], b[0])] += 1
    n = sum(cn.values())
    if not n: return 0.0
    return sum(k/n*math.log2((k/n)/((c1[a]/n)*(c2[b]/n))) for (a, b), k in cn.items())

def row(name, ws):
    return "| %s | %d | %d | %.2f | %.2f | %.3f |" % (name, len(ws), len(set(ws)), h2(ws), within(ws), bound(ws))

def abbrev(w, level, R):
    if level == 0: return w
    if level == 1: return w  # предлоги слиты (обрабатывается на уровне потока)
    if level == 2 and len(w) > 3 and w[-1] in "aeiou": return w[:-1]
    if level == 3 and len(w) > 4 and w.endswith(("us","um","am","em","is","ae","os")): return w[:-2]
    if level == 4 and len(w) > 5: return w[0] + w[1] + w[3:]   # выпадение внутренней гласной
    return w

def main():
    dipl, exp = load_cremma()
    if not dipl:
        print("cremma не найдена — беру Плиния с синтетическими сокращениями"); dipl = exp = []
    R = random.Random(3)
    out = ["# Скоропись: три эксперимента", "",
           "| вариант | токенов | типов | h2 | внутри | стык |", "|---|---|---|---|---|---|"]
    if dipl:
        out.append(row("дипломатическая запись", dipl))
        out.append(row("раскрытая запись", exp))
        base = exp
    else:
        base = [w.lower() for w in re.findall(r"[a-z]+", open(corpus.path("pliny.txt"),encoding="utf-8").read().lower())][:20000]
        out.append(row("латынь как есть", base))
    # уровни порчи
    for lvl in range(1, 5):
        out.append(row("порча L%d" % lvl, [abbrev(w, lvl, R) for w in base if abbrev(w, lvl, R)]))
    # лигатуры
    tri = collections.Counter()
    for w in base:
        s = " " + w + " "
        for i in range(len(s)-2): tri[s[i:i+3]] += 1
    for k in (20, 50, 100):
        top = [t for t, _ in tri.most_common(k)]
        m = {t: chr(0x400 + i) for i, t in enumerate(top)}
        conv = []
        for w in base:
            s = w
            for t, sym in m.items(): s = s.replace(t, sym)
            conv.append(s)
        out.append(row("лигатуры, %d знаков" % k, conv))
    out += ["", "Рукопись: 35 201 токен / 7 109 типов / h2 2,32 / внутри 1,67 / стык 0,171."]
    txt = "\n".join(out)
    open("results/mechanisms/shorthand.md", "w", encoding="utf-8").write(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
