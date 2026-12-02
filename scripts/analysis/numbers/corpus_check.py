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
"""Прогон любого корпуса той же батареей, что и рукопись.
Использование: python3 corpus_check.py data/файл.txt [...]
Печатает семь чисел + слоговой профиль + орфографические флажки эпохи."""
import collections, sys
import metrics as C
import corpus
import syllables as S

REF = dict(types=7045, hapax=68.0, length=4.98, h2=2.32, succ=12.78,
           top10=35.6, within=1.67, boundary=0.164)  # канон: docs/INDEX.md

def text_of(path):
    t = open(path, encoding="utf-8", errors="ignore").read()
    for mark in ("*** START OF", "INCOMINCIASI IL LIBRO DE LA COCINA"):
        i = t.find(mark)
        if i >= 0:
            t = t[t.find("\n", i) + 1:]
    for mark in ("*** END OF", "End of Project Gutenberg", "End of the Project Gutenberg"):
        i = t.find(mark)
        if i >= 0:
            t = t[:i]
            break
    return t

def orthography(t):
    low = t.lower()
    n = max(1, len(low))
    feats = {
        "ct (octo, lacte)": low.count("ct") / n * 1000,
        "ti+гласная (gratia)": sum(low.count("ti" + v) for v in "aeiou") / n * 1000,
        "gn": low.count("gn") / n * 1000,
        "ch+e/i (14 в.)": sum(low.count("ch" + v) for v in "ei") / n * 1000,
        "gh+e/i": sum(low.count("gh" + v) for v in "ei") / n * 1000,
        "уúдвоения (ll, tt)": sum(low.count(c * 2) for c in "bcdfglmnprstv") / n * 1000,
        "j": low.count("j") / n * 1000,
        "z": low.count("z") / n * 1000,
        "x": low.count("x") / n * 1000,
        "k": low.count("k") / n * 1000,
        "w": low.count("w") / n * 1000,
        "апострофы": t.count("'") / n * 1000,
    }
    return feats

def show(path):
    t = text_of(path)
    words = [C.norm(w) for w in t.split() if C.norm(w)]
    print("=== %s: %d слов" % (path, len(words)))
    C.show("  рукопись", REF)
    C.show("  " + path.split("/")[-1], C.metrics(words))
    syl = collections.Counter(s for w in words for s in S.syllabify(w))
    top = sum(c for _, c in syl.most_common(50)) / max(1, sum(syl.values())) * 100
    print("  слогов %d, на слово %.2f, топ-50 = %.1f%%" % (len(syl), sum(syl.values()) / max(1, len(words)), top))
    f = orthography(t)
    print("  орфография на 1000 знаков: " + ", ".join("%s %.2f" % (k, v) for k, v in f.items()))

if __name__ == "__main__":
    for p in sys.argv[1:]:
        show(p)
