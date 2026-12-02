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
"""Статистика внутри отдельного рецепта (абзаца) против всего корпуса.
Абзацы размечены маркерами <%> ... <$> в поле text."""
import json, re, math, collections, statistics as st

def clean(t):
    t = re.sub(r"<[^>]*>", "", t); t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if x]

recs = [json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
recs = [r for r in recs if r.get("line_type") == "paragraph"]

# сборка абзацев по маркерам
paras, cur = [], None
for r in recs:
    raw = r.get("text") or ""
    words = clean(raw)
    if "<%>" in raw:
        if cur: paras.append(cur)
        cur = {"section": r.get("section"), "page": r.get("page_id"), "words": list(words)}
    elif cur is not None:
        cur["words"] += words
    if "<$>" in raw and cur is not None:
        paras.append(cur); cur = None
if cur: paras.append(cur)
paras = [p for p in paras if 3 <= len(p["words"]) <= 200]

allw = [w for p in paras for w in p["words"]]
N = len(allw); C = collections.Counter(allw); V = len(C)
print("абзацев: %d, слов: %d, словарь: %d" % (len(paras), N, V))
lens = [len(p["words"]) for p in paras]
print("слов в абзаце: медиана %.0f, среднее %.1f, диапазон %d–%d" % (st.median(lens), st.mean(lens), min(lens), max(lens)))

def distinct_obs(p):
    return len(set(p["words"]))
def distinct_exp(p):
    n = len(p["words"])
    return sum(1 - (1 - C[w]/N)**n for w in C)

obs = [distinct_obs(p) for p in paras]
exp = [distinct_exp(p) for p in paras]
print("\nразных слов в абзаце (наблюдаемое против ожидаемого при случайном выборе из словаря):")
print("  наблюдаемое: %.2f" % st.mean(obs))
print("  ожидаемое:   %.2f" % st.mean(exp))
print("  отношение:   %.3f" % (st.mean(obs)/st.mean(exp)))
print("  доля повторов: наблюдаемая %.1f%%, ожидаемая %.1f%%" % (
    100*(1 - sum(obs)/sum(len(p['words']) for p in paras)),
    100*(1 - sum(exp)/sum(len(p['words']) for p in paras))))

print("\nпо разделам (наблюд./ожид. разных слов на абзац):")
by = collections.defaultdict(list)
for p in paras: by[p["section"]].append(p)
for s, ps in sorted(by.items(), key=lambda x: -len(x[1])):
    o = st.mean([distinct_obs(p) for p in ps]); e = st.mean([distinct_exp(p) for p in ps])
    print("  %-14s абзацев %4d, слов %5d, набл %.2f, ожид %.2f, отн %.3f" % (
        s, len(ps), sum(len(p['words']) for p in ps), o, e, o/e))

# перекрытие словаря соседних абзацев на одной странице
ov = []
for i in range(1, len(paras)):
    if paras[i]["page"] == paras[i-1]["page"]:
        a, b = set(paras[i-1]["words"]), set(paras[i]["words"])
        if a and b: ov.append(len(a & b)/len(a | b))
print("\nперекрытие словаря соседних абзацев одной страницы (Jaccard): %.3f" % st.mean(ov) if ov else "")
